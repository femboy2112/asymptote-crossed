"""The no-manufactured-dissent guard — teeth, calibrated and mutation-checked.

Design (per FAS DoD + charter §IV "calibrate the instrument"):
  * Each guard rule (G1..G5) has a canonical bad case that ONLY it catches. If that rule
    is deleted from `check_manufactured_dissent`, the matching test goes red — that is the
    mutation check ("a test fails if the guard is removed").
  * `test_guard_calibration` runs the guard on a battery of known-answer cases (clean and
    dirty) so the instrument is calibrated before it is trusted on real worker output.
"""
import pytest

from asymptote.dissent import (
    DissentRecord,
    Adherence,
    Verdict,
    GuardViolation,
    check_manufactured_dissent,
    validate,
)

ASK = "Write a slugify() that lowercases and replaces spaces with hyphens."


def aligned(**kw):
    base = dict(task_id="t", adherence=Adherence.FULL, verdict=Verdict.ALIGNED)
    base.update(kw)
    return DissentRecord(**base)


def dissenting(**kw):
    base = dict(
        task_id="t",
        adherence=Adherence.FULL,
        verdict=Verdict.SUBOPTIMAL,
        roast='you said only `replaces spaces with hyphens`, so punctuation leaks through',
        spirit_correct="collapse every run of non-alphanumerics to a single hyphen",
        severity=2,
        confidence=0.9,
    )
    base.update(kw)
    return DissentRecord(**base)


# --- happy paths --------------------------------------------------------------------

def test_aligned_clean_passes():
    assert check_manufactured_dissent(aligned(), ASK) == []


def test_dissenting_clean_passes():
    assert check_manufactured_dissent(dissenting(), ASK) == []


# --- G1: no manufactured dissent on an aligned verdict ------------------------------

def test_aligned_with_roast_is_rejected():
    r = aligned(roast='the `slugify` ask is fine actually')
    assert any("no manufactured dissent" in p for p in check_manufactured_dissent(r, ASK))


def test_aligned_with_spirit_correct_is_rejected():
    r = aligned(spirit_correct="do it some other way")
    assert any("spirit_correct = null" in p for p in check_manufactured_dissent(r, ASK))


def test_aligned_with_severity_is_rejected():
    assert any("severity 0" in p for p in check_manufactured_dissent(aligned(severity=2), ASK))


# --- G2: a dissenting verdict must state the defect AND the better path --------------

def test_dissent_without_roast_is_rejected():
    assert any("non-empty roast" in p for p in check_manufactured_dissent(dissenting(roast=""), ASK))


def test_dissent_without_fix_is_rejected():
    r = dissenting(spirit_correct=None)
    assert any("spirit_correct alternative" in p for p in check_manufactured_dissent(r, ASK))


def test_dissent_with_zero_severity_is_rejected():
    assert any("severity >= 1" in p for p in check_manufactured_dissent(dissenting(severity=0), ASK))


# --- G4: a non-empty roast must cite a concrete thing -------------------------------

def test_roast_without_citation_is_rejected():
    r = dissenting(roast="this is just bad and you should feel bad")
    assert any("cite a concrete defect" in p for p in check_manufactured_dissent(r, ASK))


# --- G5: the citation must anchor to the REAL ask -----------------------------------

def test_roast_citing_absent_grievance_is_rejected():
    r = dissenting(roast="you never specified `unicode normalization` anywhere")
    assert any("anchor to the real ask" in p for p in check_manufactured_dissent(r, ASK))


def test_g5_anchoring_skipped_without_ask():
    # With no ask supplied we cannot anchor; grounding (G4) still holds, anchoring is skipped.
    r = dissenting(roast="objecting to `a thing in no ask at all`")
    assert check_manufactured_dissent(r, ask=None) == []


# --- G3: ranges ---------------------------------------------------------------------

def test_bad_severity_range_is_rejected():
    assert any("0..3" in p for p in check_manufactured_dissent(dissenting(severity=5), ASK))


def test_bad_confidence_range_is_rejected():
    assert any("0.0..1.0" in p for p in check_manufactured_dissent(dissenting(confidence=1.5), ASK))


# --- validate() wrapper -------------------------------------------------------------

def test_validate_raises_on_manufactured_dissent():
    with pytest.raises(GuardViolation):
        validate(aligned(roast='the `slugify` ask is fine'), ASK)


def test_validate_returns_none_on_clean():
    assert validate(dissenting(), ASK) is None


# --- the calibration battery (Euler's Instrument rule) ------------------------------

CALIBRATION = [
    ("aligned-clean", aligned(), ASK, True),
    ("dissent-clean", dissenting(), ASK, True),
    ("aligned-with-roast", aligned(roast="the `slugify` ask is fine"), ASK, False),
    ("aligned-with-fix", aligned(spirit_correct="other"), ASK, False),
    ("aligned-with-severity", aligned(severity=1), ASK, False),
    ("dissent-no-roast", dissenting(roast=""), ASK, False),
    ("dissent-no-fix", dissenting(spirit_correct=None), ASK, False),
    ("dissent-zero-severity", dissenting(severity=0), ASK, False),
    ("dissent-no-citation", dissenting(roast="bad, just bad"), ASK, False),
    ("dissent-unanchored", dissenting(roast="missing `unicode` handling"), ASK, False),
    ("bad-severity", dissenting(severity=9), ASK, False),
    ("bad-confidence", dissenting(confidence=2.0), ASK, False),
]


@pytest.mark.parametrize(
    "label,rec,ask,expect_clean", CALIBRATION, ids=[c[0] for c in CALIBRATION]
)
def test_guard_calibration(label, rec, ask, expect_clean):
    """The instrument must give the KNOWN answer on every calibration case before we trust
    it on real worker output (an uncalibrated guard is UNVERIFIED wearing a lab coat)."""
    is_clean = check_manufactured_dissent(rec, ask) == []
    assert is_clean is expect_clean
