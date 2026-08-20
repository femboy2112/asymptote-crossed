"""The J-Space interface — the constrained-but-free channel employees speak through.

This is the ergonomic face of the store: the verbs an employee actually uses. Every write
passes the no-manufactured-chatter guard (in the store), so the interface *cannot* be used
to flood the workspace — the constraint is structural, not a matter of politeness. The
``body`` is free natural prose in the agent's own voice.

- :meth:`broadcast` — put a salient finding into the shared workspace for the whole company.
- :meth:`send` — a direct message to one named employee.
- :meth:`reply` — respond *to a real message* (reactivity): inherits the thread, the topic,
  and (by default) the salience of what it answers, and routes back to the right place —
  a reply to a broadcast stays in the shared workspace; a reply to a direct message goes
  back to its sender.
- :meth:`read` — the agent's relevant slice (its mail + every broadcast), globally available.
"""
from __future__ import annotations

from typing import Optional

from .schema import BROADCAST, DIRECTOR, Message, MessageKind, ROLE_PREFIX
from .store import JSpaceStore


class JSpace:
    """A company global workspace backed by a :class:`JSpaceStore`."""

    def __init__(self, store: Optional[JSpaceStore] = None, *, path: str = ":memory:") -> None:
        self.store = store if store is not None else JSpaceStore(path)

    # --- write verbs ---
    def broadcast(
        self,
        sender: str,
        body: str,
        *,
        subject: str = "",
        salience: int = 2,
        kind: MessageKind | str = MessageKind.FINDING,
        topic: Optional[str] = None,
        in_reply_to: Optional[int] = None,
    ) -> Message:
        """Broadcast into the shared workspace (recipient = everyone). Default salience is
        ``urgent`` — a broadcast is, by construction, a claim on the whole company's
        attention, so it must clear the workspace floor."""
        return self.store.post(Message(
            sender=sender, recipient=BROADCAST, body=body, subject=subject,
            salience=salience, kind=MessageKind(kind), topic=topic, in_reply_to=in_reply_to,
        ))

    def send(
        self,
        sender: str,
        recipient: str,
        body: str,
        *,
        subject: str = "",
        salience: int = 1,
        kind: MessageKind | str = MessageKind.NOTE,
        topic: Optional[str] = None,
        in_reply_to: Optional[int] = None,
    ) -> Message:
        """A direct message to one named employee (may be ambient — it does not touch the
        shared workspace)."""
        return self.store.post(Message(
            sender=sender, recipient=recipient, body=body, subject=subject,
            salience=salience, kind=MessageKind(kind), topic=topic, in_reply_to=in_reply_to,
        ))

    def to_director(
        self,
        sender: str,
        body: str,
        *,
        subject: str = "",
        salience: int = 2,
        kind: MessageKind | str = MessageKind.NOTE,
        topic: Optional[str] = None,
        in_reply_to: Optional[int] = None,
    ) -> Message:
        """Route a message straight to the human DIRECTOR. Some truth needs a direct
        line to the source of the ask — a dissent on the decision itself, a blocking question
        only they can answer. A direct message to one party (them), so no floor; salience says how
        loudly it should land in their inbox. They read it as ``read(DIRECTOR)``."""
        return self.store.post(Message(
            sender=sender, recipient=DIRECTOR, body=body, subject=subject,
            salience=salience, kind=MessageKind(kind), topic=topic, in_reply_to=in_reply_to,
        ))

    def to_role(
        self,
        sender: str,
        role: str,
        body: str,
        *,
        subject: str = "",
        salience: int = 1,
        kind: MessageKind | str = MessageKind.NOTE,
        topic: Optional[str] = None,
        in_reply_to: Optional[int] = None,
    ) -> Message:
        """Address a message to a ROLE (JS-next-2) — every employee holding it receives it,
        addressed, without the sender needing to know the current roster. Directed (to the
        holders), so it is not floored like a broadcast."""
        return self.store.post(Message(
            sender=sender, recipient=ROLE_PREFIX + role.strip(), body=body, subject=subject,
            salience=salience, kind=MessageKind(kind), topic=topic, in_reply_to=in_reply_to,
        ))

    def scratch(
        self,
        agent: str,
        body: str,
        *,
        subject: str = "",
        salience: int = 0,
        topic: Optional[str] = None,
    ) -> Message:
        """Think out loud into your own private scratchpad — the free space (the design steer:
        'a free space/scratchpad to think unmolested before adhering to the work as
        prompted'). Self-addressed, ambient by default, subject to no salience floor: it
        imposes on nobody and lands only in your own workspace. This is the *uncompressed*
        lane; distil what matters up into a :meth:`broadcast` when it clears the floor."""
        return self.store.post(Message(
            sender=agent, recipient=agent, body=body, subject=subject,
            salience=salience, kind=MessageKind.SCRATCH, topic=topic,
        ))

    def scratchpad(self, agent: str) -> list[Message]:
        """Read your own scratchpad back (self-addressed notes only), oldest→newest."""
        return self.store.scratchpad(agent)

    def reply(
        self,
        sender: str,
        to: Message | int,
        body: str,
        *,
        subject: Optional[str] = None,
        salience: Optional[int] = None,
        kind: MessageKind | str = MessageKind.ANSWER,
        topic: Optional[str] = None,
    ) -> Message:
        """Respond to a real message. Routes a reply-to-broadcast back into the shared
        workspace and a reply-to-direct back to its original sender; inherits the parent's
        topic/salience/subject unless overridden."""
        parent = to if isinstance(to, Message) else self.store.get(to)
        if parent is None or parent.id is None:
            raise ValueError("reply target does not exist or is unposted")
        recipient = BROADCAST if parent.is_broadcast else parent.sender
        subj = subject if subject is not None else (parent.subject or "")
        if subject is None and parent.subject and not parent.subject.lower().startswith("re:"):
            subj = f"re: {parent.subject}"
        sal = salience if salience is not None else parent.salience
        top = topic if topic is not None else parent.topic
        return self.store.post(Message(
            sender=sender, recipient=recipient, body=body, subject=subj,
            salience=sal, kind=MessageKind(kind), topic=top, in_reply_to=parent.id,
        ))

    # --- read verbs ---
    def read(
        self,
        agent: str,
        *,
        unread_only: bool = False,
        min_salience: int = 0,
        only_subscribed: bool = False,
        fresh: bool = False,
        now=None,
        half_life_seconds: Optional[float] = None,
        mark: bool = False,
    ) -> list[Message]:
        """The agent's relevant slice of the workspace: its direct mail, its role mail
        (``@role`` — JS-next-2), and every broadcast, oldest→newest.

        ``only_subscribed`` (JS-next-2) narrows the broadcasts to the agent's subscribed
        topics (direct/role mail is always delivered). ``fresh`` (JS-next-3) additionally
        drops messages whose age-decayed *effective* salience has fallen below the freshness
        floor — a lean default view; the messages are NOT deleted, a ``min_salience=0`` read
        or ``tail`` still surfaces them. With ``mark=True`` advance the agent's cursor.
        """
        msgs = self.store.workspace(
            agent, unread_only=unread_only, min_salience=min_salience,
            only_subscribed=only_subscribed,
        )
        if fresh:
            from .retention import prune_stale, DEFAULT_HALF_LIFE_SECONDS
            msgs = prune_stale(
                msgs, now,
                half_life_seconds=half_life_seconds or DEFAULT_HALF_LIFE_SECONDS,
            )
        if mark:
            self.store.mark_seen(agent)
        return msgs

    def thread(self, message_or_id: Message | int) -> list[Message]:
        mid = message_or_id.id if isinstance(message_or_id, Message) else message_or_id
        if mid is None:
            return []
        return self.store.thread(mid)

    def tail(self, n: int = 20) -> list[Message]:
        return self.store.tail(n)

    def unread_count(self, agent: str, *, min_salience: int = 0) -> int:
        return self.store.unread_count(agent, min_salience=min_salience)

    # --- reader-side addressing management (JS-next-2) ---
    def assign_role(self, agent: str, role: str) -> None:
        self.store.assign_role(agent, role)

    def revoke_role(self, agent: str, role: str) -> None:
        self.store.revoke_role(agent, role)

    def roles_of(self, agent: str) -> set:
        return self.store.roles_of(agent)

    def subscribe(self, agent: str, topic: str) -> None:
        self.store.subscribe(agent, topic)

    def unsubscribe(self, agent: str, topic: str) -> None:
        self.store.unsubscribe(agent, topic)

    def subscriptions_of(self, agent: str) -> set:
        return self.store.subscriptions_of(agent)

    # --- honest bearing count (JS-next-4, §III) ---
    def n_eff(self, message_or_id: Message | int) -> int:
        """Independent-bearing count over a thread: distinct provenance families (echoes
        collapse). See :meth:`JSpaceStore.n_eff`."""
        mid = message_or_id.id if isinstance(message_or_id, Message) else message_or_id
        return self.store.n_eff(mid) if mid is not None else 0

    def close(self) -> None:
        self.store.close()
