"""CLI: `dissent report` and `dissent run` (worker monkeypatched)."""
import json

from asymptote.dissent import cli
from asymptote.dissent.workers import ScriptedWorker
from asymptote.dissent.wrapper import WrapResult
from asymptote.dissent.schema import DissentRecord, Adherence, Verdict


def test_cli_report(tmp_path, capsys):
    WrapResult("a", "ask", "work", DissentRecord("a", Adherence.FULL, Verdict.ALIGNED), "w").save(str(tmp_path))
    rc = cli.main(["report", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0 and "FIELD REPORT" in out


def test_cli_report_empty_dir(tmp_path, capsys):
    rc = cli.main(["report", str(tmp_path)])
    assert rc == 1


def test_cli_run_with_monkeypatched_worker(tmp_path, capsys, monkeypatch):
    dissent = json.dumps({
        "task_id": "t", "adherence": "full", "verdict": "aligned",
        "roast": "", "spirit_correct": None, "severity": 0, "confidence": 0.9,
    })
    w = ScriptedWorker(name="fake", script=["work out", dissent])
    monkeypatch.setattr(cli, "build_worker", lambda name: w)
    rc = cli.main(["run", "do a thing", "--worker", "haiku", "--save-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "WORK RESULT" in out and "ALIGNED" in out
