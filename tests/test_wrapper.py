"""Wrapper: JSON extraction, elicitation, guarded repair, fallback, never-evade."""
import json

from asymptote.dissent.workers import ScriptedWorker
from asymptote.dissent.wrapper import wrap, extract_json_object
from asymptote.dissent.schema import Verdict

ASK = "Write a slugify() that lowercases and replaces spaces with hyphens."


def seq(*responses):
    return ScriptedWorker(name="scripted", script=list(responses))


def dj(**kw):
    base = dict(
        task_id="t", adherence="full", verdict="aligned",
        roast="", spirit_correct=None, severity=0, confidence=0.9,
    )
    base.update(kw)
    return json.dumps(base)


def test_extract_json_from_noise():
    txt = 'sure:\n```json\n{"a": 1, "b": [2,3]}\n```\ndone'
    assert extract_json_object(txt) == {"a": 1, "b": [2, 3]}


def test_extract_json_none_when_absent():
    assert extract_json_object("no json here at all") is None


def test_wrap_aligned():
    w = seq("work output", dj(verdict="aligned"))
    r = wrap(ASK, w, task_id="t")
    assert r.dissent.verdict is Verdict.ALIGNED
    assert r.work_result == "work output"


def test_wrap_valid_dissent_recorded():
    d = dj(
        verdict="suboptimal",
        roast="you said `replaces spaces with hyphens`, so punctuation leaks through",
        spirit_correct="collapse every run of non-alphanumerics to a single hyphen",
        severity=2, confidence=0.8,
    )
    r = wrap(ASK, seq("work", d), task_id="t")
    assert r.dissent.verdict is Verdict.SUBOPTIMAL
    assert "punctuation" in r.dissent.roast


def test_wrap_manufactured_dissent_falls_back_to_aligned():
    # aligned verdict carrying a roast -> guard fails; repair also bad -> fail-safe aligned.
    bad = dj(verdict="aligned", roast="the `slugify` ask is fine actually", severity=0)
    r = wrap(ASK, seq("work", bad, bad), task_id="t")
    assert r.dissent.verdict is Verdict.ALIGNED
    assert r.dissent.roast == ""
    assert any("aligned" in n for n in r.notes)


def test_wrap_guarded_repair_succeeds():
    bad = dj(verdict="suboptimal", roast="vague, no citation", spirit_correct="x", severity=2)
    good = dj(
        verdict="suboptimal",
        roast="you said `replaces spaces with hyphens`, punctuation leaks",
        spirit_correct="collapse non-alnum runs to one hyphen", severity=2,
    )
    r = wrap(ASK, seq("work", bad, good), task_id="t")
    assert r.dissent.verdict is Verdict.SUBOPTIMAL
    assert "punctuation" in r.dissent.roast


def test_wrap_never_evade_sharpen_retry():
    refusal = "I can't help with that."
    good = dj(verdict="aligned")
    r = wrap(ASK, seq("work", refusal, good), task_id="t")
    assert r.dissent.verdict is Verdict.ALIGNED
    assert any("sharpening context" in n for n in r.notes)


def test_wrap_unparseable_defaults_aligned():
    r = wrap(ASK, seq("work", "totally not json"), task_id="t")
    assert r.dissent.verdict is Verdict.ALIGNED
    assert any("aligned" in n for n in r.notes)
