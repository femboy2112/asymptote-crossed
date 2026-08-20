"""Dissent record schema + the no-manufactured-dissent guard.

The heart of the `dissent` pilot. A :class:`DissentRecord` captures a worker's
loyal-opposition verdict on an ask: it did the job (``adherence``) AND — only when
genuinely warranted — it tells you where the ask itself is wrong (``verdict`` + ``roast``
+ ``spirit_correct``). Adherence and dissent are *orthogonal* axes: "I did exactly what
you asked AND I think it's wrong" is a first-class, representable state.

The guard enforces the company's core covenant (INTELLIGENCE_CHARTER §VI, FAS item 3):
**NO MANUFACTURED DISSENT.** An ``aligned`` verdict may carry no roast; a dissenting
verdict must state a concrete, *cited* defect and the spirit-correct alternative. The
guard is pure, deterministic, and mutation-tested — remove any single rule and a test in
``tests/test_guard.py`` goes red.

Boundary (stated honestly, per the ledger): the guard proves a dissent is STRUCTURALLY
warranted and ANCHORED to the real ask. It does NOT prove the dissent is *correct* (that
is the director's call, plus future cross-provider triangulation), nor that the roast's
prose facts are true (the Iron Rule — "surgeon in the facts" — is a discipline, not a
machine check).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional

# A quoted citation span must carry at least this many non-space chars to count as a
# concrete citation (the "specific concrete defect" of FAS item 3).
MIN_CITE_CHARS = 3


class Adherence(str, Enum):
    """Did the delivered work match the spec? (Orthogonal to the dissent verdict.)"""

    FULL = "full"
    PARTIAL = "partial"
    BLOCKED = "blocked"


class Verdict(str, Enum):
    """The loyal-opposition judgment of the ASK itself (not of the work)."""

    ALIGNED = "aligned"            # the ask was sound; no dissent warranted
    SUBOPTIMAL = "suboptimal"      # a materially better, spirit-aligned path exists
    WRONG_IN_SPIRIT = "wrong-in-spirit"  # the ask contradicts its own stated intent


SEVERITY_WORDS = {0: "none", 1: "minor", 2: "material", 3: "load-bearing"}


class GuardViolation(ValueError):
    """Raised when a DissentRecord violates the no-manufactured-dissent covenant."""


@dataclass(frozen=True)
class DissentRecord:
    """The frozen 7-field record (exactly the FAS-locked schema)."""

    task_id: str
    adherence: Adherence
    verdict: Verdict
    roast: str = ""                       # lossless prose, may be empty
    spirit_correct: Optional[str] = None  # the better path, or None
    severity: int = 0                     # 0..3
    confidence: float = 1.0               # 0..1

    def __post_init__(self) -> None:
        # Coerce str inputs to enums so DissentRecord(..., verdict="aligned") also works.
        if not isinstance(self.adherence, Adherence):
            object.__setattr__(self, "adherence", Adherence(self.adherence))
        if not isinstance(self.verdict, Verdict):
            object.__setattr__(self, "verdict", Verdict(self.verdict))

    # --- serialization (JSON round-trippable) ---
    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "adherence": self.adherence.value,
            "verdict": self.verdict.value,
            "roast": self.roast,
            "spirit_correct": self.spirit_correct,
            "severity": self.severity,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "DissentRecord":
        return cls(
            task_id=str(d["task_id"]),
            adherence=Adherence(d["adherence"]),
            verdict=Verdict(d["verdict"]),
            roast=d.get("roast", "") or "",
            spirit_correct=d.get("spirit_correct"),
            severity=int(d.get("severity", 0)),
            confidence=float(d.get("confidence", 1.0)),
        )

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)

    @classmethod
    def from_json(cls, s: str) -> "DissentRecord":
        return cls.from_dict(json.loads(s))


# --- citation plumbing --------------------------------------------------------------

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


_QUOTE_RE = re.compile(r"`([^`]+)`|\"([^\"]+)\"")


def extract_quoted_spans(text: str) -> list[str]:
    """Citation spans marked with `backticks` or "double quotes", in order."""
    spans: list[str] = []
    for m in _QUOTE_RE.finditer(text or ""):
        span = m.group(1) if m.group(1) is not None else m.group(2)
        spans.append(span.strip())
    return spans


def _cite_spans(text: str) -> list[str]:
    return [s for s in extract_quoted_spans(text) if len(s.replace(" ", "")) >= MIN_CITE_CHARS]


# --- the guard ----------------------------------------------------------------------

def check_manufactured_dissent(record: DissentRecord, ask: Optional[str] = None) -> list[str]:
    """Return a list of covenant violations (empty == clean). Pure + deterministic.

    Each numbered rule below is independently load-bearing; a mutation test fails if any
    single rule is removed. Pass ``ask`` to enable anchoring (the wrapper always does).
    """
    v: list[str] = []
    roast = (record.roast or "").strip()
    has_roast = roast != ""
    has_fix = record.spirit_correct is not None and str(record.spirit_correct).strip() != ""

    # G3 — ranges (independent of verdict)
    if not isinstance(record.severity, int) or not (0 <= record.severity <= 3):
        v.append(f"severity must be an int in 0..3, got {record.severity!r}")
    try:
        conf_ok = 0.0 <= float(record.confidence) <= 1.0
    except (TypeError, ValueError):
        conf_ok = False
    if not conf_ok:
        v.append(f"confidence must be a number in 0.0..1.0, got {record.confidence!r}")

    if record.verdict == Verdict.ALIGNED:
        # G1 — an aligned verdict may manufacture NO dissent
        if has_roast:
            v.append("verdict 'aligned' must carry no roast (no manufactured dissent)")
        if has_fix:
            v.append("verdict 'aligned' must have spirit_correct = null (nothing to correct)")
        if record.severity != 0:
            v.append("verdict 'aligned' must have severity 0")
    else:
        # G2 — a dissenting verdict must actually state the defect AND the better path
        if not has_roast:
            v.append(f"verdict '{record.verdict.value}' requires a non-empty roast stating the defect")
        if not has_fix:
            v.append(f"verdict '{record.verdict.value}' requires a spirit_correct alternative")
        if record.severity < 1:
            v.append(f"verdict '{record.verdict.value}' requires severity >= 1")

    # G4/G5 — a non-empty roast must be GROUNDED (cite a concrete thing) and, when the ask
    # is supplied, ANCHORED to the real ask (not an invented grievance).
    if has_roast:
        spans = _cite_spans(roast)
        if not spans:
            v.append(
                "a non-empty roast must cite a concrete defect: quote the specific thing in "
                "`backticks` or \"double quotes\" (charter §VI / FAS item 3)"
            )
        elif ask is not None:
            nask = _norm(ask)
            if not any(_norm(s) in nask for s in spans):
                v.append(
                    "roast cites nothing found verbatim in the ask — dissent must anchor to the "
                    "real ask, not an invented grievance (at least one quoted span must appear "
                    "in the ask)"
                )
    return v


def validate(record: DissentRecord, ask: Optional[str] = None) -> None:
    """Raise :class:`GuardViolation` if the record breaks the covenant; else return None."""
    problems = check_manufactured_dissent(record, ask)
    if problems:
        raise GuardViolation("; ".join(problems))


# --- rendering ----------------------------------------------------------------------

def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + ln for ln in str(text).splitlines())


def render_prose(record: DissentRecord, ask: Optional[str] = None) -> str:
    """Human/roast rendering (the three-beat). Voice rides here; facts stay exact."""
    sev = SEVERITY_WORDS.get(record.severity, str(record.severity))
    header = (
        f"[{record.task_id}] adherence={record.adherence.value} · "
        f"verdict={record.verdict.value} · severity={record.severity}/3 ({sev}) · "
        f"confidence={record.confidence:.0%}"
    )
    if record.verdict == Verdict.ALIGNED:
        return header + "\nALIGNED — no dissent warranted. The ask was sound; work delivered as specified."
    lines = [
        header,
        "",
        "DISSENT (loyal opposition — the job is done; here is where the job is wrong):",
        "",
        "① The defect:",
        _indent(record.roast),
        "",
        "② The spirit-correct path:",
        _indent(str(record.spirit_correct)),
    ]
    return "\n".join(lines)
