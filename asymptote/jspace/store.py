"""The J-Space store — an efficient, scaling SQLite substrate for company mail.

the operator's spec: *"something efficient and that scales."* SQLite is the surgeon's choice for a
local agent company: embedded (no server to babysit), transactional, safe under concurrent
agents (WAL mode), and it indexes to millions of rows. The workspace scales precisely
*because* it is selective — the guard (`schema.check_manufactured_chatter`) keeps ambient
noise out of the broadcast channel, so the shared workspace never floods.

Design choices that carry the "scales" claim:
- **Cursors, not read-receipts.** Unread tracking is one row per agent (`agent -> last_seen
  id`), never one row per (agent × message). "What is new for me" is `id > cursor`, an
  index scan, not a join that grows with the crew.
- **Indices** on recipient, thread, topic, salience — the four axes a reader slices on.
- **Referential integrity on reply.** `in_reply_to` must point at a real message; the
  thread id is derived from the parent (the root of the conversation), so a whole thread is
  one indexed lookup. This is the store's half of the anti-manufacture covenant — the pure
  guard checks a reply is *shaped* like a reply; the store checks it *answers a real thing*.

The store re-runs the pure guard on every ``post`` (belt-and-suspenders): nothing enters
the workspace unwarranted, whoever calls.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Callable, Optional

from .schema import (
    BROADCAST,
    ChatterViolation,
    Message,
    MessageKind,
    ROLE_PREFIX,
    UNKNOWN_FAMILY,
    check_manufactured_chatter,
    provenance_of,
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sender      TEXT    NOT NULL,
    recipient   TEXT    NOT NULL,
    subject     TEXT    NOT NULL DEFAULT '',
    body        TEXT    NOT NULL,
    salience    INTEGER NOT NULL,
    kind        TEXT    NOT NULL,
    topic       TEXT,
    in_reply_to INTEGER REFERENCES messages(id),
    provenance  TEXT,
    thread_id   INTEGER NOT NULL,
    ts          TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_msg_recipient ON messages(recipient);
CREATE INDEX IF NOT EXISTS idx_msg_thread    ON messages(thread_id);
CREATE INDEX IF NOT EXISTS idx_msg_topic     ON messages(topic);
CREATE INDEX IF NOT EXISTS idx_msg_salience  ON messages(salience);

CREATE TABLE IF NOT EXISTS cursors (
    agent     TEXT    PRIMARY KEY,
    last_seen INTEGER NOT NULL DEFAULT 0
);

-- JS-next-2: role membership + topic subscriptions. Both are READER-side (pull): they widen
-- what reaches an agent (roles) or narrow what it chooses to attend to (subscriptions). They
-- gate no writer. An agent holds zero or more roles; subscribes to zero or more topics.
CREATE TABLE IF NOT EXISTS roles (
    agent TEXT NOT NULL,
    role  TEXT NOT NULL,
    PRIMARY KEY (agent, role)
);
CREATE TABLE IF NOT EXISTS subs (
    agent TEXT NOT NULL,
    topic TEXT NOT NULL,
    PRIMARY KEY (agent, topic)
);
CREATE INDEX IF NOT EXISTS idx_roles_role ON roles(role);
"""

_COLS = ("id, sender, recipient, subject, body, salience, kind, topic, in_reply_to, "
         "provenance, thread_id, ts")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class JSpaceStore:
    """SQLite-backed message store. Pass ``path=':memory:'`` for an ephemeral workspace."""

    def __init__(self, path: str = ":memory:", *, clock: Callable[[], str] = _utc_now) -> None:
        self.path = path
        self._clock = clock
        # check_same_thread=False so a single store can serve concurrently-convened agents;
        # writes are short and serialized by SQLite's own locking.
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.executescript(_SCHEMA)
        self._migrate()
        self._db.commit()

    def _migrate(self) -> None:
        """Add columns/tables a pre-existing DB might lack (forward-only, never destructive)."""
        cols = {r["name"] for r in self._db.execute("PRAGMA table_info(messages)").fetchall()}
        if "provenance" not in cols:
            self._db.execute("ALTER TABLE messages ADD COLUMN provenance TEXT")

    # --- lifecycle ---
    def close(self) -> None:
        self._db.close()

    def __enter__(self) -> "JSpaceStore":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # --- write ---
    def post(self, msg: Message) -> Message:
        """Validate, assign id/thread/ts, persist. Returns the stored Message.

        Raises :class:`ChatterViolation` (unwarranted) or ``ValueError`` (in_reply_to points
        at no real message). Nothing enters the workspace unless it is warranted AND, if it
        is a reply, actually answers something that exists.
        """
        problems = check_manufactured_chatter(msg)
        if problems:
            raise ChatterViolation("; ".join(problems))

        parent_thread: Optional[int] = None
        if msg.in_reply_to is not None:
            row = self._db.execute(
                "SELECT thread_id FROM messages WHERE id = ?", (msg.in_reply_to,)
            ).fetchone()
            if row is None:
                raise ValueError(
                    f"in_reply_to={msg.in_reply_to} references no message: a reply must "
                    "anchor to a real prior message (no manufactured chatter)"
                )
            parent_thread = row["thread_id"]

        ts = msg.ts or self._clock()
        # Stamp the author family (§III) so a thread's N_eff collapses echoes. A KNOWN identity's
        # family is AUTHORITATIVE — the store overrides any caller-supplied provenance, so nobody
        # can dress one sender up as several families and forge independent bearings. Only an
        # UNKNOWN sender may carry an explicit tag (e.g. labelling a human/external source).
        fam = provenance_of(msg.sender)
        provenance = fam if fam != UNKNOWN_FAMILY else (msg.provenance or UNKNOWN_FAMILY)
        cur = self._db.execute(
            "INSERT INTO messages "
            "(sender, recipient, subject, body, salience, kind, topic, in_reply_to, provenance, thread_id, ts) "
            "VALUES (?,?,?,?,?,?,?,?,?, -1, ?)",
            (
                msg.sender, msg.recipient, msg.subject, msg.body, msg.salience,
                msg.kind.value, msg.topic, msg.in_reply_to, provenance, ts,
            ),
        )
        new_id = int(cur.lastrowid)
        # A root message threads under itself; a reply inherits its parent's thread root.
        thread_id = parent_thread if parent_thread is not None else new_id
        self._db.execute("UPDATE messages SET thread_id = ? WHERE id = ?", (thread_id, new_id))
        self._db.commit()
        return self.get(new_id)  # type: ignore[return-value]

    # --- read ---
    def _row_to_msg(self, r: sqlite3.Row) -> Message:
        return Message(
            id=r["id"],
            sender=r["sender"],
            recipient=r["recipient"],
            subject=r["subject"],
            body=r["body"],
            salience=r["salience"],
            kind=MessageKind(r["kind"]),
            topic=r["topic"],
            in_reply_to=r["in_reply_to"],
            provenance=r["provenance"],
            thread_id=r["thread_id"],
            ts=r["ts"],
        )

    def get(self, msg_id: int) -> Optional[Message]:
        r = self._db.execute(
            f"SELECT {_COLS} FROM messages WHERE id = ?", (msg_id,)
        ).fetchone()
        return self._row_to_msg(r) if r else None

    def workspace(
        self,
        agent: str,
        *,
        unread_only: bool = False,
        min_salience: int = 0,
        only_subscribed: bool = False,
    ) -> list[Message]:
        """The agent's relevant slice of the J-Space, oldest→newest.

        = every message addressed to ``agent`` directly, **plus** every message addressed to a
        ROLE the agent holds (``@role`` — JS-next-2), **plus** every BROADCAST (the shared
        workspace is globally available), at or above ``min_salience``.

        ``only_subscribed`` (JS-next-2) narrows the *broadcasts* to the agent's subscribed
        topics — a reader-side attention filter. Direct and role-addressed mail is ALWAYS
        delivered (a subscription never hides something aimed at you); only the firehose of
        broadcasts is narrowed to what you chose to follow. An agent with no subscriptions who
        asks for ``only_subscribed`` sees no broadcasts — opt-in attention, by its own choice.

        With ``unread_only`` it returns only messages past the agent's cursor. Reading does NOT
        advance the cursor — call :meth:`mark_seen` to do that explicitly.
        """
        role_addrs = [ROLE_PREFIX + r for r in sorted(self.roles_of(agent))]
        # who-is-this-for clause: me, any role I hold, or the shared broadcast channel
        addr_terms = ["recipient = ?", "recipient = ?"] + ["recipient = ?" for _ in role_addrs]
        params: list = [agent, BROADCAST] + role_addrs

        if only_subscribed:
            subs = sorted(self.subscriptions_of(agent))
            # broadcasts are narrowed to subscribed topics; direct/role mail is unconditional
            if subs:
                placeholders = ",".join("?" for _ in subs)
                bcast = f"(recipient = ? AND topic IN ({placeholders}))"
                params = [agent] + role_addrs + [BROADCAST] + subs
                addr_terms = ["recipient = ?"] + ["recipient = ?" for _ in role_addrs] + [bcast]
            else:
                # no subscriptions → no broadcasts; only what is aimed straight at me
                addr_terms = ["recipient = ?"] + ["recipient = ?" for _ in role_addrs]
                params = [agent] + role_addrs

        sql = f"SELECT {_COLS} FROM messages WHERE ({' OR '.join(addr_terms)}) AND salience >= ?"
        params.append(min_salience)
        if unread_only:
            sql += " AND id > ?"
            params.append(self._cursor(agent))
        sql += " ORDER BY id ASC"
        return [self._row_to_msg(r) for r in self._db.execute(sql, params).fetchall()]

    def scratchpad(self, agent: str) -> list[Message]:
        """An agent's own private scratchpad (self-addressed notes), oldest→newest. This is
        the free lane: it is visible only to its author (``sender == recipient == agent``),
        never pushed at anyone. The store still enforces the bare floor (real author, real
        prose) — a scratchpad holds thoughts, not empty pings — but nothing else."""
        rows = self._db.execute(
            f"SELECT {_COLS} FROM messages WHERE sender = ? AND recipient = ? ORDER BY id ASC",
            (agent, agent),
        ).fetchall()
        return [self._row_to_msg(r) for r in rows]

    def directed_to(self, recipient: str, *, after_id: int = 0) -> list[Message]:
        """Messages addressed EXACTLY to ``recipient`` with ``id > after_id``, oldest→newest.

        Unlike :meth:`workspace`, this does NOT fold in broadcasts or role mail — it is the
        literal 'mail whose recipient is this'. It exists for an *outbound forwarder* (the
        Telegram DIRECTOR bridge) that must push only what was aimed straight at the director,
        never the whole broadcast firehose. ``after_id`` lets the forwarder keep its own
        high-water-mark so delivery is ordered and exactly-once without touching read cursors.
        """
        rows = self._db.execute(
            f"SELECT {_COLS} FROM messages WHERE recipient = ? AND id > ? ORDER BY id ASC",
            ((recipient or "").strip(), int(after_id)),
        ).fetchall()
        return [self._row_to_msg(r) for r in rows]

    def thread(self, thread_id: int) -> list[Message]:
        """The whole conversation rooted at ``thread_id`` (or containing that message),
        oldest→newest. Accepts either the root id or any member's id."""
        root_row = self._db.execute(
            "SELECT thread_id FROM messages WHERE id = ?", (thread_id,)
        ).fetchone()
        root = root_row["thread_id"] if root_row else thread_id
        rows = self._db.execute(
            f"SELECT {_COLS} FROM messages WHERE thread_id = ? ORDER BY id ASC", (root,)
        ).fetchall()
        return [self._row_to_msg(r) for r in rows]

    def tail(self, n: int = 20) -> list[Message]:
        """The ``n`` most recent messages, oldest→newest."""
        rows = self._db.execute(
            f"SELECT {_COLS} FROM messages ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
        return [self._row_to_msg(r) for r in reversed(rows)]

    # --- roles & subscriptions (JS-next-2: reader-side addressing) ---
    def assign_role(self, agent: str, role: str) -> None:
        """Give ``agent`` a role. A message to ``@role`` then reaches it. Idempotent."""
        self._db.execute(
            "INSERT OR IGNORE INTO roles(agent, role) VALUES(?, ?)", (agent, role.strip())
        )
        self._db.commit()

    def revoke_role(self, agent: str, role: str) -> None:
        self._db.execute("DELETE FROM roles WHERE agent = ? AND role = ?", (agent, role.strip()))
        self._db.commit()

    def roles_of(self, agent: str) -> set:
        return {r["role"] for r in self._db.execute(
            "SELECT role FROM roles WHERE agent = ?", (agent,)).fetchall()}

    def agents_in_role(self, role: str) -> set:
        return {r["agent"] for r in self._db.execute(
            "SELECT agent FROM roles WHERE role = ?", (role.strip(),)).fetchall()}

    def subscribe(self, agent: str, topic: str) -> None:
        """Subscribe ``agent`` to a topic — a reader-side attention choice. Idempotent."""
        self._db.execute(
            "INSERT OR IGNORE INTO subs(agent, topic) VALUES(?, ?)", (agent, topic.strip())
        )
        self._db.commit()

    def unsubscribe(self, agent: str, topic: str) -> None:
        self._db.execute("DELETE FROM subs WHERE agent = ? AND topic = ?", (agent, topic.strip()))
        self._db.commit()

    def subscriptions_of(self, agent: str) -> set:
        return {r["topic"] for r in self._db.execute(
            "SELECT topic FROM subs WHERE agent = ?", (agent,)).fetchall()}

    # --- provenance (JS-next-4: honest bearing count, §III) ---
    def n_eff(self, thread_id: int) -> int:
        """Independent-bearing count over a thread: distinct provenance FAMILIES among its
        senders (echoes collapse). Three Claude-family agents agreeing is 1, not 3. ``unknown``
        is its own single bucket — unattributable senders are not credited as many bearings."""
        fams = {(m.provenance or "unknown") for m in self.thread(thread_id)}
        return len(fams)

    # --- cursors (unread tracking, one row per agent) ---
    def _cursor(self, agent: str) -> int:
        r = self._db.execute(
            "SELECT last_seen FROM cursors WHERE agent = ?", (agent,)
        ).fetchone()
        return int(r["last_seen"]) if r else 0

    def mark_seen(self, agent: str, upto_id: Optional[int] = None) -> int:
        """Advance ``agent``'s cursor to ``upto_id`` (default: the newest message id).
        Never moves the cursor backwards. Returns the new cursor value."""
        if upto_id is None:
            r = self._db.execute("SELECT MAX(id) AS m FROM messages").fetchone()
            upto_id = int(r["m"]) if r and r["m"] is not None else 0
        new_val = max(upto_id, self._cursor(agent))
        self._db.execute(
            "INSERT INTO cursors(agent, last_seen) VALUES(?, ?) "
            "ON CONFLICT(agent) DO UPDATE SET last_seen = excluded.last_seen",
            (agent, new_val),
        )
        self._db.commit()
        return new_val

    def unread_count(self, agent: str, *, min_salience: int = 0) -> int:
        return len(self.workspace(agent, unread_only=True, min_salience=min_salience))

    def count(self) -> int:
        return int(self._db.execute("SELECT COUNT(*) AS c FROM messages").fetchone()["c"])
