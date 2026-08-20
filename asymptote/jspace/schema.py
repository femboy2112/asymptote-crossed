"""Message schema + the no-manufactured-chatter guard.

The heart of the **J-Space** — Asymptote's company-level *global workspace*.

The name is load-bearing, not decorative. Anthropic's July-2026 interpretability work
(the "J-space" / J-lens) found a small, silent, *shared* representational space inside
Claude where cross-domain concepts converge and become **globally available** for
deliberate, multi-step reasoning; everything else runs on autopilot underneath, and only
salient content wins access and is *broadcast* to the whole system. (See
``company/JSPACE.md`` and Global Workspace Theory.)

Transplanted as an org: the employees (agy/codex/haiku/openclaw + the persona lenses) are
the subsystems on autopilot; the J-Space is the small privileged channel where an
employee's local finding — **when it is salient enough** — is broadcast so the *whole
company* can reason with it. That selectivity is the point: an unbounded firehose does not
scale and is not a workspace, it is noise.

So this module enforces the direct analog of the dissent pilot's covenant
(INTELLIGENCE_CHARTER §VI / §XI): **NO MANUFACTURED CHATTER.** A broadcast is *warranted* or
it does not enter the shared workspace. The workspace has an **access bottleneck** (you must
clear a salience bar to broadcast) — that is the "constrained"; the ``body`` is unstructured
natural prose in the agent's own voice — that is the "free". Communication is **reactive**
(a reply-kind must actually be in response to a real message).

**Constraint scales with blast radius** (2026-08-20 — "we shouldn't so much control
the J-Space as constrain it minimally... give the agents a free space/scratchpad to think
unmolested before adhering to the work as prompted"). The gate is a governor on how many
others you impose on, nothing more:

* **Scratchpad** (a note to *yourself*, ``recipient == sender``) — the free space. An agent
  thinks unmolested: no salience floor, no reactivity anchor, no "must reach someone else".
  It imposes on nobody, so nothing constrains it but the bare floor of *being a real thought
  by a real author*. This is the uncompressed lane — where the free, natural (roasting,
  §XII-compressed) voice runs loose *before* the disciplined work. It lands only in the
  author's own workspace; it is never pushed at anyone.
* **Direct** (to one named employee) — lightly constrained: real parties, real prose, replies
  anchored. May be ambient; never touches the shared workspace.
* **Broadcast** (to everyone, ``recipient == BROADCAST``) — the one lane the salience floor
  bites, because a claim on the *whole company's* attention is the only message that imposes
  on everyone. This is the compressed lane: you distil the load-bearing bit up out of the
  scratchpad and only *that* clears the floor.

Boundary (per the ledger): this guard proves a message is STRUCTURALLY warranted — a real
author, real prose, a reply anchored to a prior message, and a broadcast that cleared the
floor. It does NOT prove the message is *worth sending* (salience is the sender's honest
call, gradable by a reader — see the advisory ``verify.salience_audit``) nor that its prose
is *true* (the Iron Rule — "surgeon in the facts" — is a discipline, not a machine check).
Referential integrity of ``in_reply_to`` (does the parent actually exist?) is enforced by
the store on post, not here — the pure guard has no store to ask.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# A message body must carry at least this many non-space chars to count as real prose
# (the analog of dissent's MIN_CITE_CHARS — an empty ping is not communication).
MIN_BODY_CHARS = 3

# The recipient sentinel meaning "broadcast into the shared workspace, visible to all".
BROADCAST = "*"

# The well-known recipient for the human DIRECTOR. Some truth needs a direct route to
# the source of the ask — a dissent aimed at the decision itself, a blocking question only the
# director can answer. It is a normal direct recipient (one party → light constraint, no floor),
# addressable by any agent; the director reads their inbox as this identity.
DIRECTOR = "director"

# The salience floor a BROADCAST must clear to enter the shared workspace (the Global
# Workspace competition bottleneck — ambient noise stays local, it is never broadcast).
BROADCAST_FLOOR = 1

SALIENCE_WORDS = {0: "ambient", 1: "notable", 2: "urgent", 3: "critical"}

# Role addressing (JS-next-2): a recipient beginning with ROLE_PREFIX addresses a *role*
# (every employee holding it), not one name — "@adversary", "@auditor". Reader-side: it
# widens who a message reaches; it constrains no writer. A role-addressed message is directed
# (to the holders), so it is NOT floored like a broadcast.
ROLE_PREFIX = "@"

# Provenance families (JS-next-4, charter §III): the author family behind an identity, so a
# thread's N_eff collapses echoes — three Claude-family agents agreeing is ONE independent
# bearing, not three. Pure metadata: it LABELS a message, it never gates one.
PROVENANCE_FAMILIES = {
    "agy": "google",
    "codex": "openai",
    "haiku": "anthropic",
    "openclaw": "deepseek",
    "claude": "anthropic",       # the orchestrator / persona lenses
    "orchestrator": "anthropic",
}
UNKNOWN_FAMILY = "unknown"


def provenance_of(agent: str) -> str:
    """The provider family behind an employee identity (UNKNOWN_FAMILY if unmapped). Used to
    count independent bearings honestly (§III: factor shared provenance before counting)."""
    return PROVENANCE_FAMILIES.get((agent or "").strip().lower(), UNKNOWN_FAMILY)


def is_role_address(recipient: str) -> bool:
    """True if ``recipient`` addresses a role (``@role``) rather than a single employee."""
    r = (recipient or "").strip()
    return len(r) > len(ROLE_PREFIX) and r.startswith(ROLE_PREFIX) and r != BROADCAST


class MessageKind(str, Enum):
    """The communicative intent. Small controlled vocabulary (the 'constrained')."""

    NOTE = "note"          # an unprompted FYI / observation
    QUESTION = "question"  # asks for input
    ANSWER = "answer"      # responds to a QUESTION/NOTE  (reply-kind → needs in_reply_to)
    FINDING = "finding"    # a salient discovery worth the whole company reasoning with
    DISSENT = "dissent"    # a loyal-opposition flag surfaced into the workspace (→ §VI)
    HANDOFF = "handoff"    # passes a piece of work to a named employee
    ACK = "ack"            # acknowledges receipt (reply-kind → needs in_reply_to)
    SCRATCH = "scratch"    # private thinking to self (the free scratchpad lane)


# Kinds that are, by definition, responses — they cannot exist without a message to answer.
REPLY_KINDS = frozenset({MessageKind.ANSWER, MessageKind.ACK})


class ChatterViolation(ValueError):
    """Raised when a Message violates the no-manufactured-chatter covenant."""


@dataclass(frozen=True)
class Message:
    """One unit of company communication (a mail into the J-Space).

    ``id``, ``thread_id`` and ``ts`` are assigned by the store on ``post`` and are ``None``
    on a freshly-constructed, not-yet-posted message.
    """

    sender: str
    recipient: str                       # an agent name, or BROADCAST ("*")
    body: str                            # free natural prose (the 'free')
    subject: str = ""
    salience: int = 1                    # 0..3 (ambient/notable/urgent/critical)
    kind: MessageKind = MessageKind.NOTE
    topic: Optional[str] = None          # optional tag for topical routing/subscription
    in_reply_to: Optional[int] = None    # id of the message this responds to
    provenance: Optional[str] = None     # author family (§III) — stamped by the write layer
    id: Optional[int] = None             # store-assigned
    thread_id: Optional[int] = None      # store-assigned (root message id of the thread)
    ts: Optional[str] = None             # store-assigned (ISO 8601)

    def __post_init__(self) -> None:
        # Coerce str → enum so Message(..., kind="finding") also works.
        if not isinstance(self.kind, MessageKind):
            object.__setattr__(self, "kind", MessageKind(self.kind))
        # Canonicalize addresses at the source (ONE place), so every layer — guard, oracle,
        # is_broadcast/is_scratch, the store's delivery WHERE — agrees on address identity.
        # Without this, validation stripped, storage kept raw, and delivery matched exact:
        # a "  * " read as scratch-not-broadcast by one layer and broadcast by another
        # (two-path divergence), and shapes like "a " round-tripped into invisible dead
        # letters. Strip once here and the whole stack is consistent.
        object.__setattr__(self, "sender", (self.sender or "").strip())
        object.__setattr__(self, "recipient", (self.recipient or "").strip())

    @property
    def is_broadcast(self) -> bool:
        return self.recipient == BROADCAST

    @property
    def is_scratch(self) -> bool:
        """A note to self — the free scratchpad lane. Imposes on nobody; lands only in the
        author's own workspace; the one lane the salience floor never touches."""
        return bool(self.sender) and self.sender == self.recipient

    # --- serialization (JSON round-trippable) ---
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "sender": self.sender,
            "recipient": self.recipient,
            "subject": self.subject,
            "body": self.body,
            "salience": self.salience,
            "kind": self.kind.value,
            "topic": self.topic,
            "in_reply_to": self.in_reply_to,
            "provenance": self.provenance,
            "thread_id": self.thread_id,
            "ts": self.ts,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Message":
        return cls(
            sender=str(d["sender"]),
            recipient=str(d["recipient"]),
            body=d.get("body", "") or "",
            subject=d.get("subject", "") or "",
            salience=int(d.get("salience", 1)),
            kind=MessageKind(d.get("kind", "note")),
            topic=d.get("topic"),
            in_reply_to=d.get("in_reply_to"),
            provenance=d.get("provenance"),
            id=d.get("id"),
            thread_id=d.get("thread_id"),
            ts=d.get("ts"),
        )

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)

    @classmethod
    def from_json(cls, s: str) -> "Message":
        return cls.from_dict(json.loads(s))


# --- the guard ----------------------------------------------------------------------

def _real_chars(text: str) -> int:
    return len("".join((text or "").split()))


def check_manufactured_chatter(msg: Message) -> list[str]:
    """Return a list of covenant violations (empty == warranted). Pure + deterministic.

    Each numbered rule is independently load-bearing; a mutation test in
    ``tests/test_jspace_gate.py`` fails if any single rule is removed. Referential
    integrity of ``in_reply_to`` is NOT checked here (the store does it on post).
    """
    v: list[str] = []
    sender = (msg.sender or "").strip()
    recipient = (msg.recipient or "").strip()

    # W1/W2 — a message needs a real sender and a real recipient.
    if not sender:
        v.append("sender must be a non-empty agent identity")
    if not recipient:
        v.append("recipient must be a non-empty agent name or BROADCAST ('*')")

    # W3 — identity validity: a sender is a real employee, never the broadcast sentinel and
    # never a role address (@role). (Self-talk is NOT forbidden — a note to yourself is the
    # legitimate *scratchpad* lane.) Barring @-prefixed senders also stops an agent from being
    # NAMED like a role and thereby reading that role's mail — the name and role namespaces
    # must not collide (a scratch's privacy depends on it).
    if sender == BROADCAST or sender.startswith(ROLE_PREFIX):
        v.append(
            f"sender must be a real employee identity, not '{sender}' (not the broadcast "
            f"sentinel '{BROADCAST}', not a role address '{ROLE_PREFIX}…')"
        )

    # W4 — the body must be real prose, not an empty ping (the analog of a cited defect).
    if _real_chars(msg.body) < MIN_BODY_CHARS:
        v.append(
            f"body must be real prose (>= {MIN_BODY_CHARS} non-space chars): an empty ping "
            "is not communication (no manufactured chatter)"
        )

    # W5 — salience range.
    if not isinstance(msg.salience, int) or not (0 <= msg.salience <= 3):
        v.append(f"salience must be an int in 0..3, got {msg.salience!r}")

    # W6 — the access bottleneck, scaled to blast radius. You do NOT push ambient noise at the
    # whole company (a broadcast) OR at a whole role (@role reaches every holder — a group
    # imposition). Both must clear the floor. A direct message to ONE party may be ambient; the
    # scratchpad (to yourself) is free. Self → free, one → light, group/all → floored.
    elif (msg.is_broadcast or is_role_address(recipient)) and msg.salience < BROADCAST_FLOOR:
        target = "BROADCAST" if msg.is_broadcast else "role-addressed message"
        v.append(
            f"a {target} must clear salience >= {BROADCAST_FLOOR} "
            f"({SALIENCE_WORDS[BROADCAST_FLOOR]}); ambient noise stays a direct message or a "
            "scratch note — it does not get pushed at a group"
        )

    # W7 — reactivity: a reply-kind cannot exist without a message it responds to.
    if msg.kind in REPLY_KINDS and msg.in_reply_to is None:
        v.append(
            f"kind '{msg.kind.value}' is a reply — it must set in_reply_to (you cannot "
            "answer or acknowledge nothing)"
        )

    return v


def validate(msg: Message) -> None:
    """Raise :class:`ChatterViolation` if the message breaks the covenant; else None."""
    problems = check_manufactured_chatter(msg)
    if problems:
        raise ChatterViolation("; ".join(problems))
