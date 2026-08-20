"""Live emission — workers speak into the shared J-Space during real work.

This is the wire that turns the J-Space from a substrate into a *live nervous system*: a
worker, mid-task, decides something warrants the whole company's attention and emits it;
and a warranted **dissent** auto-broadcasts so bad news flows OUT, not just up to the
director. JS-next-1 in `company/BACKLOG.md`.

The trust boundary is absolute (charter §V): a worker's proposed emission is a **claim**.
The harness forces the sender's real identity (a worker cannot spoof a teammate), then
posts every proposed message through the store — which re-runs the no-manufactured-chatter
guard and the referential-integrity check. Only what survives enters the workspace. The
worker never writes to the store directly; it proposes, the harness disposes.

Compression (charter §XII): a dissent's ROAST is the compressed payload — it already
amplifies the load-bearing defect and drops the noise — so the bridge broadcasts the roast
itself, not a flattened restatement of it. The severity IS the salience: how much it
matters is how loudly it enters the workspace.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from .schema import (
    BROADCAST,
    BROADCAST_FLOOR,
    ChatterViolation,
    DIRECTOR,
    Message,
    MessageKind,
)

if TYPE_CHECKING:  # avoid a hard import at module load
    from .workspace import JSpace


@dataclass(frozen=True)
class Emission:
    """A worker's *proposed* message — a claim, not yet in the workspace."""

    sender: str                          # forced by the harness to the real identity
    body: str
    recipient: str = BROADCAST
    subject: str = ""
    salience: int = 2
    kind: MessageKind = MessageKind.FINDING
    topic: Optional[str] = None
    in_reply_to: Optional[int] = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, MessageKind):
            object.__setattr__(self, "kind", MessageKind(self.kind))

    def to_message(self) -> Message:
        return Message(
            sender=self.sender, recipient=self.recipient, body=self.body,
            subject=self.subject, salience=self.salience, kind=self.kind,
            topic=self.topic, in_reply_to=self.in_reply_to,
        )

    @classmethod
    def from_dict(cls, d: dict, *, sender: str) -> "Emission":
        """Build from a worker's proposed dict. ``sender`` is FORCED by the harness — the
        worker does not get to claim someone else's identity. Accepts ``broadcast: true``
        or ``to: "<agent>"`` for the recipient (broadcast wins if both are present).

        ``scratch: true`` (or ``kind: "scratch"``) is the free lane: a note the worker files
        into its OWN scratchpad. Recipient is forced to the author (you cannot scratch into
        someone else's head), the kind is SCRATCH, and it is ambient by default — it clears no
        floor because it imposes on no one."""
        if d.get("scratch") or d.get("kind") == "scratch":
            return cls(
                sender=sender,
                body=str(d.get("body", "") or ""),
                recipient=sender,                    # forced self-address: the scratchpad
                subject=str(d.get("subject", "") or ""),
                salience=int(d.get("salience", 0)),
                kind=MessageKind.SCRATCH,
                topic=d.get("topic"),
            )
        # ``director: true`` routes straight to the human director — a direct line for a
        # dissent on the ask itself or a blocking question only they can settle.
        if d.get("director"):
            recipient = DIRECTOR
        else:
            recipient = BROADCAST if d.get("broadcast") else (d.get("to") or d.get("recipient") or BROADCAST)
        return cls(
            sender=sender,
            body=str(d.get("body", "") or ""),
            recipient=str(recipient),
            subject=str(d.get("subject", "") or ""),
            salience=int(d.get("salience", 2)),
            kind=MessageKind(d.get("kind", "finding")),
            topic=d.get("topic"),
            in_reply_to=d.get("in_reply_to"),
        )


@dataclass
class EmitReport:
    """What actually entered the workspace vs. what the guard turned away."""

    posted: list[Message] = field(default_factory=list)
    rejected: list[tuple[Emission, str]] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.posted)


def emit_all(jspace: "JSpace", emissions: list[Emission]) -> EmitReport:
    """Post each proposed emission through the store's guard. Returns posted vs rejected.

    The store's ``post`` raises on unwarranted chatter (guard) or a reply to a nonexistent
    message (referential integrity); either way the emission is turned away with its reason,
    never silently dropped and never forced through.
    """
    report = EmitReport()
    for e in emissions:
        try:
            report.posted.append(jspace.store.post(e.to_message()))
        except (ChatterViolation, ValueError) as ex:
            report.rejected.append((e, str(ex)))
    return report


def emissions_from_dicts(items, *, sender: str) -> list[Emission]:
    """Coerce a worker's ``emissions`` list (dicts) into Emissions with a forced sender.
    Non-dict entries are ignored (a worker's output is noisy)."""
    if not items:
        return []
    return [Emission.from_dict(d, sender=sender) for d in items if isinstance(d, dict)]


def bridge_dissent(
    jspace: "JSpace",
    result,  # WrapResult (untyped to avoid the import cycle)
    *,
    floor: int = BROADCAST_FLOOR,
) -> Optional[Message]:
    """Broadcast a WARRANTED dissent into the shared workspace; skip an aligned one.

    Bad news flows OUT: a warranted loyal-opposition verdict is the whole company's concern,
    not a private note to the director. Aligned (or below-floor) dissents broadcast nothing
    — structurally, that is the same no-manufactured-chatter law that governs every message
    (an aligned verdict has no roast, and salience 0 cannot clear the broadcast floor).
    """
    d = result.dissent
    from .schema import BROADCAST_FLOOR as _floor  # keep the default honest
    if d.verdict.value == "aligned" or int(d.severity) < max(floor, _floor):
        return None
    salience = min(3, int(d.severity))
    roast = (d.roast or "").strip()
    fix = (str(d.spirit_correct).strip() if d.spirit_correct else "")
    body = roast + (f"\n\nSpirit-correct path: {fix}" if fix else "")
    subject = f"dissent on {result.task_id} ({d.verdict.value})"
    return jspace.broadcast(
        result.worker or "worker", body, subject=subject,
        salience=salience, kind=MessageKind.DISSENT, topic="dissent",
    )


def inbox_briefing(jspace: "JSpace", agent: str, *, min_salience: int = 1) -> str:
    """Render an agent's UNREAD workspace slice as a prompt-injectable briefing (reactive
    context: 'in response to messages when it warrants it'). Empty string if nothing unread
    clears ``min_salience`` — silence means no reactive context, not a blank header."""
    from .render import render_feed
    unread = jspace.store.workspace(agent, unread_only=True, min_salience=min_salience)
    if not unread:
        return ""
    return (
        "COMPANY J-SPACE — unread messages for you (react in your dissent/emissions only if "
        "one genuinely warrants a response; no manufactured chatter):\n\n"
        + render_feed(unread, title=f"unread for {agent}")
    )
