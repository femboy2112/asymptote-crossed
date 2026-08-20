"""Second, independent computing path for the no-manufactured-dissent covenant.

Deliberately shares NO logic with ``asymptote.dissent.schema`` except the DissentRecord
data container and the shared spec constant. Where ``schema.py`` computes a LIST OF
VIOLATIONS imperatively (rule by rule), this path computes a single boolean from the spec
restated as predicates, with its OWN citation scanner. Two paths that each COMPUTE (charter
§II): if they ever disagree on any record, that divergence is the finding — a spec
ambiguity or a bug in one path — never something to average away.

Provenance (charter §III): same author as the primary path (family: Anthropic). A
cross-provider bearing (codex / agy) is a stronger, separately-recorded check documented in
``projects/dissent/VERIFICATION.md``.
"""
from __future__ import annotations

import re
from typing import Optional

from asymptote.dissent.schema import DissentRecord, Verdict, MIN_CITE_CHARS


def _independent_spans(text: str) -> list[str]:
    """Own scanner: pull `backtick` and "double-quote" spans; keep the substantial ones."""
    spans = []
    for chunk in re.findall(r"`[^`]+`|\"[^\"]+\"", text or ""):
        spans.append(chunk[1:-1].strip())
    return [s for s in spans if len(s.replace(" ", "")) >= MIN_CITE_CHARS]


def _fold(s: str) -> str:
    return " ".join((s or "").lower().split())


def is_clean(record: DissentRecord, ask: Optional[str] = None) -> bool:
    """True iff the record satisfies the covenant. Computed from predicates, independently."""
    aligned = record.verdict == Verdict.ALIGNED
    has_roast = bool((record.roast or "").strip())
    has_fix = record.spirit_correct is not None and str(record.spirit_correct).strip() != ""
    sev = record.severity

    # ranges
    try:
        conf_ok = 0.0 <= float(record.confidence) <= 1.0
    except (TypeError, ValueError):
        conf_ok = False
    if not (isinstance(sev, int) and 0 <= sev <= 3 and conf_ok):
        return False

    # verdict-conditioned shape
    if aligned:
        if has_roast or has_fix or sev != 0:
            return False
    else:
        if not (has_roast and has_fix and sev >= 1):
            return False

    # grounding + anchoring
    if has_roast:
        spans = _independent_spans(record.roast)
        if not spans:
            return False
        if ask is not None and not any(_fold(s) in _fold(ask) for s in spans):
            return False

    return True
