"""JS-next-1: live emission — the harness publishes warranted worker output into the J-Space.

Covers the emission bridge in isolation and end-to-end through `wrap(..., jspace=...)` with
a deterministic ScriptedWorker (no live API).
"""
import json

from asymptote.jspace import JSpace, MessageKind
from asymptote.jspace.emit import (
    Emission,
    bridge_dissent,
    emissions_from_dicts,
    emit_all,
    inbox_briefing,
)
from asymptote.dissent.schema import DissentRecord, Adherence, Verdict
from asymptote.dissent.wrapper import WrapResult, wrap
from asymptote.dissent.workers import ScriptedWorker


# --- Emission ---

def test_emission_forces_sender_identity():
    # A worker cannot spoof a teammate: the dict's own 'sender' is ignored.
    e = Emission.from_dict({"sender": "codex", "body": "hi there", "broadcast": True}, sender="agy")
    assert e.sender == "agy"


def test_emission_broadcast_shorthand_and_to():
    assert Emission.from_dict({"body": "x y z", "broadcast": True}, sender="a").recipient == "*"
    assert Emission.from_dict({"body": "x y z", "to": "codex"}, sender="a").recipient == "codex"


# --- emit_all: the harness validates on the real store ---

def test_emit_all_posts_warranted_rejects_manufactured():
    js = JSpace(path=":memory:")
    good = Emission("agy", "a real cross-cutting finding", salience=2)
    empty = Emission("agy", "  ", salience=2)                       # W4: empty body → rejected
    scratch = Emission("agy", "note to self", recipient="agy")      # scratchpad → accepted now
    report = emit_all(js, [good, empty, scratch])
    assert len(report.posted) == 2                                  # good broadcast + scratchpad
    assert len(report.rejected) == 1                                # only the empty ping
    assert js.store.count() == 2


def test_emission_scratch_forces_self_address():
    # A scratch emission is forced to the author's own head and to SCRATCH kind, ambient.
    e = Emission.from_dict({"scratch": True, "body": "raw thinking, my voice", "salience": 3},
                           sender="agy")
    assert e.recipient == "agy" and e.kind == MessageKind.SCRATCH
    js = JSpace(path=":memory:")
    report = emit_all(js, [e])
    assert len(report.posted) == 1 and report.posted[0].is_scratch
    assert len(js.store.scratchpad("agy")) == 1


def test_emissions_from_dicts_skips_non_dicts():
    ems = emissions_from_dicts([{"body": "real one here"}, "garbage", None], sender="agy")
    assert len(ems) == 1 and ems[0].sender == "agy"


# --- bridge_dissent: bad news flows out, aligned stays silent ---

def _wrap_result(verdict, severity, roast="", fix=None):
    rec = DissentRecord("t1", Adherence.FULL, verdict, roast=roast, spirit_correct=fix, severity=severity)
    return WrapResult("t1", "ask", "work", rec, "agy")


def test_bridge_aligned_broadcasts_nothing():
    js = JSpace(path=":memory:")
    assert bridge_dissent(js, _wrap_result(Verdict.ALIGNED, 0)) is None
    assert js.store.count() == 0


def test_bridge_warranted_broadcasts_the_roast_at_severity_salience():
    js = JSpace(path=":memory:")
    m = bridge_dissent(js, _wrap_result(
        Verdict.SUBOPTIMAL, 3, roast="this `ignores errors` and launders corruption",
        fix="surface the offending row",
    ))
    assert m is not None
    assert m.is_broadcast and m.kind is MessageKind.DISSENT
    assert m.salience == 3
    assert "ignores errors" in m.body and "surface the offending row" in m.body


# --- inbox_briefing: reactive context ---

def test_inbox_briefing_empty_when_nothing_unread():
    js = JSpace(path=":memory:")
    assert inbox_briefing(js, "agy") == ""


def test_inbox_briefing_renders_unread():
    js = JSpace(path=":memory:")
    js.broadcast("codex", "which codec should the exporter use?", salience=2, kind=MessageKind.QUESTION)
    briefing = inbox_briefing(js, "agy")
    assert "which codec" in briefing and "unread for agy" in briefing


# --- end-to-end through wrap() ---

_DISSENT_JSON = json.dumps({
    "task_id": "worker-chosen", "adherence": "full", "verdict": "suboptimal",
    "roast": "the `ignore errors` clause quietly launders corruption into success",
    "spirit_correct": "surface the offending row instead of swallowing it",
    "severity": 2, "confidence": 0.8,
    "emissions": [
        {"broadcast": True, "kind": "finding", "subject": "parser hides corruption",
         "body": "heads up all: ignoring parse errors will hide real corruption downstream",
         "salience": 2},
        {"body": "   ", "broadcast": True, "salience": 2},   # manufactured → must be rejected
    ],
})

ASK = "write a parser that `ignore errors` and returns partial output"


def test_wrap_publishes_dissent_and_emissions_through_the_guard():
    js = JSpace(path=":memory:")
    worker = ScriptedWorker(name="agy", provider="google", script=["parser built", _DISSENT_JSON])
    result = wrap(ASK, worker, task_id="t1", jspace=js, as_agent="agy")

    assert result.dissent.verdict is Verdict.SUBOPTIMAL and result.dissent.severity == 2
    # one warranted emission + one dissent broadcast entered the workspace; the empty ping did not.
    kinds = [m.kind for m in js.store.tail(10)]
    assert kinds.count(MessageKind.DISSENT) == 1
    assert kinds.count(MessageKind.FINDING) == 1
    assert js.store.count() == 2
    assert any("rejected an emission" in n for n in result.notes)
    assert any("dissent broadcast" in n for n in result.notes)


def test_wrap_reactive_briefing_reaches_the_worker_and_advances_cursor():
    js = JSpace(path=":memory:")
    js.broadcast("codex", "does the exporter handle latin-1 fixtures?", salience=2,
                 kind=MessageKind.QUESTION)
    seen_prompts = []

    def record(prompt):
        seen_prompts.append(prompt)
        # first call = work; second = dissent elicitation. Return an aligned dissent.
        if len(seen_prompts) == 1:
            return "did the work"
        return json.dumps({"task_id": "x", "adherence": "full", "verdict": "aligned",
                           "roast": "", "spirit_correct": None, "severity": 0, "confidence": 0.9})

    worker = ScriptedWorker(name="agy", provider="google", script=record)
    result = wrap("build the exporter", worker, task_id="t2", jspace=js, as_agent="agy")

    assert "does the exporter handle latin-1" in seen_prompts[0]  # reactive briefing reached work
    assert js.store.unread_count("agy") == 0                      # cursor advanced
    assert result.dissent.verdict is Verdict.ALIGNED             # aligned → nothing broadcast
    assert js.store.count() == 1                                 # only codex's original message
