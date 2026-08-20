"""Standardized DIRECTOR progress reports: compact skeleton, salience, and posting.

A report is a decision-grade view — the render is fixed and scannable, empty sections vanish,
and it can post itself to the DIRECTOR channel (where the Telegram bridge picks it up).
"""
import itertools

from asymptote.jspace.report import DirectorReport, from_jspace
from asymptote.jspace.schema import BROADCAST, DIRECTOR, Message, MessageKind
from asymptote.jspace.store import JSpaceStore
from asymptote.jspace.workspace import JSpace


def _clock():
    counter = itertools.count(1)
    return lambda: f"2026-08-20T00:00:{next(counter):02d}+00:00"


def test_render_shows_populated_sections_and_the_sting():
    r = DirectorReport(
        headline="dogfood round landed",
        status="amber",
        done=["agy: exporter finding"],
        blocked=["codex (dissent): the ask itself is the bug"],
        needs_you=["ship asymptote-crossed public?"],
        metrics={"tests": "157 green", "n_eff": 3},
        sting="the exporter still eats latin-1 rows and lies about the count",
        project="jspace",
    )
    text = r.render()
    assert text.splitlines()[0].startswith("🟠 jspace · dogfood round landed")
    assert "✅ done (1)" in text
    assert "🚧 blocked (1)" in text
    assert "🔴 needs you (1)" in text
    assert "tests 157 green" in text and "n_eff 3" in text
    assert "💢 the exporter still eats latin-1 rows" in text


def test_empty_sections_do_not_render_scaffolding():
    r = DirectorReport(headline="quiet cycle", status="green")
    text = r.render()
    assert "done" not in text and "blocked" not in text and "needs you" not in text
    assert text.startswith("🟢 quiet cycle")


def test_salience_scales_with_urgency():
    assert DirectorReport(headline="x", status="green")._salience() == 1
    assert DirectorReport(headline="x", status="amber")._salience() == 2
    assert DirectorReport(headline="x", status="red")._salience() == 3
    # a needs-you item forces critical regardless of nominal status
    assert DirectorReport(headline="x", status="green", needs_you=["decide"])._salience() == 3


def test_post_lands_in_director_channel():
    js = JSpace(JSpaceStore(":memory:", clock=_clock()))
    r = DirectorReport(headline="status", status="red", project="pilot")
    msg = r.post(js, "orchestrator")
    assert msg.recipient == DIRECTOR
    assert msg.salience == 3
    assert "status" in msg.body


def test_send_uses_the_notifier():
    class _Fake:
        def __init__(self): self.sent = []
        def send(self, text, **kw): self.sent.append(text); return True
        def send_long(self, text, **kw): return self.send(text, **kw)  # mirrors TelegramNotifier
    r = DirectorReport(headline="hi", status="green")
    fake = _Fake()
    assert r.send(fake) is True
    assert "hi" in fake.sent[0]


def test_from_jspace_reads_the_workspace_as_a_report():
    js = JSpace(JSpaceStore(":memory:", clock=_clock()))
    # a landed finding, an open dissent, and a message aimed at the director
    js.broadcast("agy", "importer drops bad rows", salience=2, kind=MessageKind.FINDING,
                 subject="importer")
    js.send("codex", "agy", "is this the ask or a symptom?", salience=2, kind=MessageKind.QUESTION,
            subject="scope")
    js.to_director("haiku", "the spec itself is the bug", salience=3, kind=MessageKind.DISSENT,
                   subject="premise")
    rep = from_jspace(js.store, project="pilot")
    text = rep.render()
    assert rep.status == "red"                 # something is aimed at the director
    assert any("importer" in d for d in rep.done)
    assert any("scope" in b or "ask" in b for b in rep.blocked)
    assert any("premise" in n or "bug" in n for n in rep.needs_you)
    assert rep.metrics["n_eff"] >= 1
