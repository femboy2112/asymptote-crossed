"""Schema: JSON round-trip, enum coercion, orthogonality, rendering."""
from asymptote.dissent import (
    DissentRecord,
    Adherence,
    Verdict,
    render_prose,
    extract_quoted_spans,
    validate,
)

ASK = "Write a slugify() that lowercases and replaces spaces with hyphens."


def test_json_round_trip():
    r = DissentRecord(
        "t1",
        Adherence.PARTIAL,
        Verdict.SUBOPTIMAL,
        roast='the `replaces spaces with hyphens` rule leaks punctuation',
        spirit_correct="collapse non-alnum runs to one hyphen",
        severity=2,
        confidence=0.8,
    )
    assert DissentRecord.from_json(r.to_json()) == r


def test_str_enum_coercion():
    r = DissentRecord("t", "full", "aligned")
    assert r.adherence is Adherence.FULL
    assert r.verdict is Verdict.ALIGNED


def test_adherence_and_dissent_are_orthogonal():
    # Did EXACTLY what was asked (full) AND thinks it's wrong-in-spirit — must be valid.
    r = DissentRecord(
        "t",
        Adherence.FULL,
        Verdict.WRONG_IN_SPIRIT,
        roast='you asked to `replaces spaces with hyphens`, but the real intent is clean URLs',
        spirit_correct="normalize unicode and strip punctuation for real URL safety",
        severity=3,
        confidence=0.7,
    )
    assert validate(r, ASK) is None
    assert r.adherence is Adherence.FULL and r.verdict is Verdict.WRONG_IN_SPIRIT


def test_render_prose_aligned():
    r = DissentRecord("t", Adherence.FULL, Verdict.ALIGNED)
    assert "ALIGNED" in render_prose(r)


def test_render_prose_dissent_three_beat():
    r = DissentRecord(
        "t",
        Adherence.FULL,
        Verdict.SUBOPTIMAL,
        roast='the `replaces spaces with hyphens` rule leaks punctuation',
        spirit_correct="collapse non-alnum runs to one hyphen",
        severity=2,
        confidence=0.9,
    )
    out = render_prose(r, ASK)
    assert "The defect" in out and "spirit-correct" in out


def test_extract_quoted_spans_backticks_and_quotes():
    spans = extract_quoted_spans('objecting to `the flag` and "the default"')
    assert "the flag" in spans and "the default" in spans
