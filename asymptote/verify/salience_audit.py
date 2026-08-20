"""The J-lens salience auditor (JS-next-5) — an ADVISORY calibrator, never a gate.

The no-manufactured-chatter guard proves a broadcast is *structurally* warranted; it cannot
prove the sender's **salience** was honest — that is a graded judgment (charter §X.2:
feeling-heard ≠ causally-influential ≠ correct). This auditor is the J-lens turned on the
J-Space: an independent second path that estimates a message's *warranted* salience from its
CONTENT and compares it to what the sender CLAIMED, then reports the gap.

Crucially — and this is the operator's minimal-constraint law made literal — it **only reports**. It
never rejects a message, never rewrites one, never lowers a stored salience. It is a mirror
held up to a claim, feedback the sender and readers can weigh, exactly the way the dissent
crosscheck calibrates a roast without silencing it. Molesting the workspace is precisely what
it must not do; auditing access-worthiness is all it does.

Compression tie-in (§XII): an *over-claim* is inflating a trivial nit into a crisis — the
compression bug that corrupts signal; an *under-claim* is burying the load-bearing bit below
the fold — a bandwidth loss. Both are miscalibrated codecs, and naming them is how the codec
gets tuned. The estimate is a declared **heuristic** (Observed, not Demonstrated): a lens's
graded read, honestly imprecise, which is why the verdict only fires on a wide gap.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from asymptote.jspace.schema import Message, MessageKind

# Content that argues a message MATTERS (load-bearing — pushes the estimate up).
_HEAVY = (
    "critical", "blocker", "block", "broken", "breaks", "fails", "failing", "data loss",
    "corrupt", "security", "vulnerab", "exploit", "urgent", "crash", "regression", "outage",
    "cannot", "can't ship", "must ", "deadlock", "race condition", "silently",
)
# Content that argues a message is small (de-weights the estimate).
_LIGHT = ("typo", "nit", "minor", "fyi", "whitespace", "cosmetic", "trivial", "just a note")

# A message's KIND carries a base expectation of how much it should matter.
_KIND_BASE = {
    MessageKind.DISSENT: 2,
    MessageKind.FINDING: 1,
    MessageKind.HANDOFF: 1,
    MessageKind.QUESTION: 1,
    MessageKind.NOTE: 0,
    MessageKind.ANSWER: 0,
    MessageKind.ACK: 0,
    MessageKind.SCRATCH: 0,
}

# How far claimed and estimated must diverge (on the 0..3 scale) before the auditor speaks.
# Wide, because the estimate is an honest heuristic — it flags real mismatches, not noise.
GAP = 2


@dataclass(frozen=True)
class SalienceAudit:
    claimed: int
    estimated: int
    verdict: str          # "over-claimed" | "calibrated" | "under-claimed"
    reason: str

    @property
    def calibrated(self) -> bool:
        return self.verdict == "calibrated"


def _count(text: str, needles) -> int:
    low = (text or "").lower()
    return sum(low.count(n) for n in needles)


def estimate_salience(msg: Message) -> int:
    """Independently estimate the salience a message's CONTENT warrants (0..3). A declared
    heuristic — its own scanner, sharing no logic with the sender's own salience call."""
    score = _KIND_BASE.get(msg.kind, 0)
    body = f"{msg.subject}\n{msg.body}"
    # Heavy (crisis) markers can carry a message to the ceiling on content alone; softeners are
    # weaker signals, so they de-weight less — a lone "fyi" must not neutralize a real crisis.
    score += min(3, _count(body, _HEAVY))
    score -= min(1, _count(body, _LIGHT))
    # Concreteness: a specific claim (a `backticked` token or a real number) is worth a nudge.
    if "`" in body or re.search(r"\d", body):
        score += 1 if score < 3 else 0
    return max(0, min(3, score))


def salience_audit(msg: Message) -> SalienceAudit:
    """Grade the sender's CLAIMED salience against a content estimate. Advisory only."""
    claimed = int(msg.salience)
    estimated = estimate_salience(msg)
    delta = claimed - estimated
    if delta >= GAP:
        verdict = "over-claimed"
        reason = (f"claimed {claimed} but the content reads ~{estimated}: an inflated nit is a "
                  "compression bug — it spends the company's attention on noise.")
    elif delta <= -GAP:
        verdict = "under-claimed"
        reason = (f"claimed {claimed} but the content reads ~{estimated}: a buried lede — the "
                  "load-bearing bit is under-weighted and may not clear the floor it deserves.")
    else:
        verdict = "calibrated"
        reason = f"claimed {claimed}, content reads ~{estimated}: within tolerance."
    return SalienceAudit(claimed=claimed, estimated=estimated, verdict=verdict, reason=reason)
