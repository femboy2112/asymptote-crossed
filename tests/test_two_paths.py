"""Two independent computing paths must AGREE on the covenant, everywhere.

Path 1: `schema.check_manufactured_dissent` (imperative rule-list).
Path 2: `verify.oracle.is_clean` (declarative predicates, own citation scanner).

We cross-check them over an exhaustive grid of record shapes, with and without an ask.
Agreement across the whole grid confirms the guard behavior by two paths that each COMPUTE
(FAS DoD). A single disagreement fails loudly and localizes the ambiguity.
"""
import pytest

from asymptote.dissent.schema import (
    DissentRecord, Adherence, Verdict, check_manufactured_dissent,
)
from asymptote.verify.oracle import is_clean

ASK = "write a slugify that `replaces spaces with hyphens` and lowercases the input"

ROASTS = [
    "",
    "vague complaint with no citation at all",
    "objecting to `replaces spaces with hyphens` right here",   # cited + anchored
    "objecting to `unicode normalization` which is missing",    # cited, NOT anchored
    'the "lowercases the input" step is redundant',             # double-quote cite + anchored
]
FIXES = [None, "", "collapse every run of non-alphanumerics to one hyphen"]
SEVERITIES = [-1, 0, 1, 2, 3, 4]
CONFIDENCES = [-0.1, 0.0, 0.5, 1.0, 1.1]


@pytest.mark.parametrize("ask", [ASK, None], ids=["with-ask", "no-ask"])
def test_two_paths_agree_exhaustive(ask):
    checked = 0
    disagreements = []
    for verdict in Verdict:
        for roast in ROASTS:
            for fix in FIXES:
                for sev in SEVERITIES:
                    for conf in CONFIDENCES:
                        rec = DissentRecord(
                            "t", Adherence.FULL, verdict,
                            roast=roast, spirit_correct=fix, severity=sev, confidence=conf,
                        )
                        path1 = check_manufactured_dissent(rec, ask) == []
                        path2 = is_clean(rec, ask)
                        if path1 != path2:
                            disagreements.append(
                                (verdict.value, roast, fix, sev, conf, path1, path2)
                            )
                        checked += 1
    assert checked > 0
    assert not disagreements, f"{len(disagreements)} disagreement(s), e.g. {disagreements[:3]}"
