"""`dissent` — the loyal-opposition organ (Asymptote's first pilot).

A worker does the job as specified AND — only when genuinely warranted — tells you,
bluntly and in good faith, where the *ask* is wrong (a roast + the spirit-correct path).
Never manufactured, never malicious. See ``company/INTELLIGENCE_CHARTER.md`` §VI.

Public API:
    DissentRecord, Adherence, Verdict            — the schema
    check_manufactured_dissent, validate, GuardViolation  — the guard
    render_prose, extract_quoted_spans           — rendering / citation
"""
from .schema import (
    Adherence,
    Verdict,
    DissentRecord,
    GuardViolation,
    check_manufactured_dissent,
    validate,
    render_prose,
    extract_quoted_spans,
    SEVERITY_WORDS,
)

__all__ = [
    "Adherence",
    "Verdict",
    "DissentRecord",
    "GuardViolation",
    "check_manufactured_dissent",
    "validate",
    "render_prose",
    "extract_quoted_spans",
    "SEVERITY_WORDS",
]
