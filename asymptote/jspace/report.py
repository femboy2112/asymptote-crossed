"""Standardized DIRECTOR progress reports — decision-grade, compact, contempt intact.

The director asked for *"standardized progress reports ... compact, understandable, with just
enough info to make informed decisions and know what to probe deeper into without being blasted
with information"* — and to *feel the contempt for stupidity* in what the agents send up
(Compression Doctrine, charter §XII: the roast is the efficient register, valid iff it amplifies
something real and bends no fact).

So a report is not prose. It is a fixed skeleton the eye can scan in three seconds:

    🏁 <headline>                     — the whole state in one sentence
    ✅ done · 🔧 wip · 🚧 blocked      — the ledger, salient items only (blocked = probe here)
    🔴 needs you                       — the decisions/roll-calls only the director can make
    🔍 probe                           — what to look harder at (so she knows where to dig)
    ── n_eff k · tests green · <sting> — the metrics, then one contempt-laden truth line

`sting` is where the disdain lands: a blunt, funny, TRUE one-liner about the dumbest real thing
in this cycle. It attaches to the defect, never a person, and it bends no fact — an empty sting
or a fabricated one is a §XII violation, not a joke.

A report can be RENDERED (to a phone) or POSTED to the J-Space DIRECTOR channel (so it is both
logged in the workspace and forwarded by the Telegram bridge). Same object, two exits.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .schema import DIRECTOR, MessageKind

# status glyphs by health — one look tells her whether to relax or reach for the phone
_STATUS = {
    "green": "🟢",
    "amber": "🟠",
    "red": "🔴",
    "shipped": "🏁",
    "blocked": "🚧",
}


@dataclass
class DirectorReport:
    """One standardized progress report. Build it, then render or post it."""

    headline: str                                   # the whole state in one sentence
    status: str = "green"                           # green | amber | red | shipped | blocked
    done: list[str] = field(default_factory=list)   # what shipped this cycle (terse)
    wip: list[str] = field(default_factory=list)    # what is in flight
    blocked: list[str] = field(default_factory=list)  # what is stuck + why (the probe signal)
    needs_you: list[str] = field(default_factory=list)  # decisions/roll-calls only she can make
    probe: list[str] = field(default_factory=list)  # what to look harder at
    metrics: dict = field(default_factory=dict)     # e.g. {"tests": "157 green", "n_eff": 3}
    sting: str = ""                                  # the one contempt-laden TRUE line (§XII)
    project: str = ""                                # optional label

    def render(self) -> str:
        """Compact, phone-shaped text. Sections with no items disappear — no empty scaffolding."""
        glyph = _STATUS.get(self.status, "•")
        head = f"{glyph} {self.project + ' · ' if self.project else ''}{self.headline}".rstrip()
        lines = [head]

        def block(label: str, items: list[str]) -> None:
            if not items:
                return
            lines.append("")
            lines.append(f"{label} ({len(items)})")
            for it in items:
                lines.append(f"  • {it}")

        block("✅ done", self.done)
        block("🔧 wip", self.wip)
        block("🚧 blocked", self.blocked)
        block("🔴 needs you", self.needs_you)
        block("🔍 probe", self.probe)

        footer_bits = []
        for k, v in self.metrics.items():
            footer_bits.append(f"{k} {v}")
        foot = "  ·  ".join(footer_bits)
        if foot or self.sting:
            lines.append("")
            lines.append("──")
            if foot:
                lines.append(foot)
            if self.sting:
                lines.append(f"💢 {self.sting}")
        return "\n".join(lines)

    def _salience(self) -> int:
        """How loudly it should land: red/blocked → critical, amber → urgent, else notable."""
        if self.status in ("red", "blocked") or self.needs_you:
            return 3
        if self.status == "amber":
            return 2
        return 1

    def post(self, jspace, sender: str = "orchestrator", *, kind: MessageKind = MessageKind.FINDING):
        """Post the report to the J-Space DIRECTOR channel. It lands in her inbox AND is picked
        up by the Telegram bridge — one write, logged and forwarded. Returns the stored Message."""
        return jspace.to_director(
            sender, self.render(),
            subject=f"progress · {self.project}".strip(" ·") or "progress report",
            salience=self._salience(), kind=kind,
        )

    def send(self, notifier) -> bool:
        """Send the report straight through a TelegramNotifier (bypassing the store). Uses
        send_long so a report that runs past Telegram's 4096-char cap chunks instead of failing.
        Returns whether it was delivered (False if the notifier is unconfigured)."""
        return notifier.send_long(self.render())


def from_jspace(
    store,
    *,
    project: str = "",
    since_id: int = 0,
    headline: Optional[str] = None,
) -> DirectorReport:
    """Auto-assemble a report from recent J-Space traffic — so a report is a *view* of the real
    workspace, not a hand-typed story that can drift from it.

    - **done**: FINDING/HANDOFF broadcasts since ``since_id`` (salient work that landed).
    - **blocked**: open QUESTION/DISSENT messages (the things waiting on an answer — probe here).
    - **needs you**: anything already addressed to the director (``recipient == DIRECTOR``).
    - **metrics**: message volume + the max n_eff over touched threads (independent bearings).
    The caller can override ``headline`` and add a ``sting``; everything else is read from truth.
    """
    from .schema import BROADCAST, MessageKind as MK

    msgs = [m for m in store.tail(200) if (m.id or 0) > since_id]
    done, blocked, needs_you = [], [], []
    threads: set[int] = set()
    for m in msgs:
        threads.add(m.thread_id or m.id or 0)
        line = (m.subject or m.body or "").strip().splitlines()[0][:80]
        who = m.sender
        if m.recipient == DIRECTOR:
            needs_you.append(f"{who}: {line}")
        elif m.kind in (MK.QUESTION, MK.DISSENT):
            blocked.append(f"{who} ({m.kind.value}): {line}")
        elif m.recipient == BROADCAST and m.kind in (MK.FINDING, MK.HANDOFF):
            done.append(f"{who}: {line}")

    n_eff = max((store.n_eff(t) for t in threads), default=0)
    status = "red" if needs_you else ("amber" if blocked else "green")
    return DirectorReport(
        headline=headline or f"{len(done)} landed, {len(blocked)} open, {len(needs_you)} for you",
        status=status, done=done[:6], blocked=blocked[:6], needs_you=needs_you[:6],
        metrics={"msgs": len(msgs), "n_eff": n_eff}, project=project,
    )
