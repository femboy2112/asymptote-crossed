"""Field report: severity ordering, aligned roll-call."""
from asymptote.dissent.wrapper import WrapResult
from asymptote.dissent.schema import DissentRecord, Adherence, Verdict
from asymptote.dissent.report import load_field, field_report


def _save(dirpath, rec, ask, tid, worker="w"):
    WrapResult(tid, ask, "work", rec, worker).save(dirpath)


def test_field_report_orders_by_severity(tmp_path):
    d = str(tmp_path)
    minor = DissentRecord("aaa", Adherence.FULL, Verdict.SUBOPTIMAL,
                          roast="the `alpha` field is weak", spirit_correct="use beta", severity=1, confidence=0.9)
    major = DissentRecord("bbb", Adherence.FULL, Verdict.WRONG_IN_SPIRIT,
                          roast="the `gamma` path is wrong", spirit_correct="use delta", severity=3, confidence=0.7)
    _save(d, minor, "the alpha field matters", "aaa")
    _save(d, major, "the gamma path matters", "bbb")
    out = field_report(load_field(d))
    assert out.index("task bbb") < out.index("task aaa")  # load-bearing first
    assert "2 carry dissent" in out


def test_field_report_all_aligned(tmp_path):
    d = str(tmp_path)
    _save(d, DissentRecord("a", Adherence.FULL, Verdict.ALIGNED), "an ask", "a")
    out = field_report(load_field(d))
    assert "No warranted dissent" in out
    assert "ALIGNED (looked" in out


def test_load_field_empty(tmp_path):
    assert load_field(str(tmp_path)) == []
