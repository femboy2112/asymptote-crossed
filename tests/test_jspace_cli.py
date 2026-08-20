"""`jspace` CLI end-to-end against a temp SQLite db."""
from asymptote.jspace import cli


def _db(tmp_path):
    return str(tmp_path / "jspace.db")


def test_post_broadcast_and_read(tmp_path, capsys):
    db = _db(tmp_path)
    rc = cli.main(["--db", db, "post", "--from", "agy", "--broadcast",
                   "--body", "found a real defect in the spec", "--salience", "2",
                   "--kind", "finding"])
    assert rc == 0
    assert "#1" in capsys.readouterr().out

    rc = cli.main(["--db", db, "read", "--agent", "codex"])
    out = capsys.readouterr().out
    assert rc == 0 and "found a real defect" in out and "broadcast" in out


def test_post_direct_is_private(tmp_path, capsys):
    db = _db(tmp_path)
    cli.main(["--db", db, "post", "--from", "agy", "--to", "codex", "--body", "just for you"])
    capsys.readouterr()
    cli.main(["--db", db, "read", "--agent", "haiku"])
    assert "just for you" not in capsys.readouterr().out
    cli.main(["--db", db, "read", "--agent", "codex"])
    assert "just for you" in capsys.readouterr().out


def test_reply_and_thread(tmp_path, capsys):
    db = _db(tmp_path)
    cli.main(["--db", db, "post", "--from", "agy", "--to", "codex",
              "--body", "which codec?", "--kind", "question"])
    capsys.readouterr()
    cli.main(["--db", db, "post", "--from", "codex", "--to", "agy",
              "--body", "utf-8, always", "--kind", "answer", "--reply-to", "1"])
    capsys.readouterr()
    rc = cli.main(["--db", db, "thread", "1"])
    out = capsys.readouterr().out
    assert rc == 0 and "which codec?" in out and "utf-8, always" in out and "2 message(s)" in out


def test_unwarranted_post_is_rejected(tmp_path, capsys):
    db = _db(tmp_path)
    rc = cli.main(["--db", db, "post", "--from", "agy", "--broadcast",
                   "--body", "ambient noise", "--salience", "0"])
    assert rc == 1
    assert "REJECTED" in capsys.readouterr().err


def test_tail(tmp_path, capsys):
    db = _db(tmp_path)
    for i in range(3):
        cli.main(["--db", db, "post", "--from", "agy", "--broadcast",
                  "--body", f"finding number {i}", "--salience", "1", "--kind", "finding"])
    capsys.readouterr()
    rc = cli.main(["--db", db, "tail", "2"])
    out = capsys.readouterr().out
    assert rc == 0 and "finding number 2" in out


# --- JS-next surface via the CLI ---

def test_scratch_is_private_to_author(tmp_path, capsys):
    db = _db(tmp_path)
    rc = cli.main(["--db", db, "scratch", "--agent", "agy",
                   "--body", "messy private thinking in my own voice"])
    assert rc == 0 and "scratchpad" in capsys.readouterr().out
    cli.main(["--db", db, "read", "--agent", "codex"])           # nobody else sees it
    assert "messy private thinking" not in capsys.readouterr().out
    cli.main(["--db", db, "read", "--agent", "agy"])             # the author does
    assert "messy private thinking" in capsys.readouterr().out


def test_role_addressing_via_cli(tmp_path, capsys):
    db = _db(tmp_path)
    cli.main(["--db", db, "role", "assign", "--agent", "codex", "--role", "adversary"])
    capsys.readouterr()
    cli.main(["--db", db, "post", "--from", "haiku", "--to", "@adversary",
              "--body", "red-team the importer", "--salience", "2", "--kind", "handoff"])
    capsys.readouterr()
    cli.main(["--db", db, "read", "--agent", "codex"])           # holder receives it
    assert "red-team the importer" in capsys.readouterr().out
    cli.main(["--db", db, "read", "--agent", "openclaw"])        # non-holder does not
    assert "red-team the importer" not in capsys.readouterr().out


def test_subscription_narrows_broadcasts_via_cli(tmp_path, capsys):
    db = _db(tmp_path)
    cli.main(["--db", db, "post", "--from", "agy", "--broadcast", "--body",
              "exporter finding here", "--salience", "2", "--kind", "finding", "--topic", "exporter"])
    cli.main(["--db", db, "post", "--from", "agy", "--broadcast", "--body",
              "router finding here", "--salience", "2", "--kind", "finding", "--topic", "router"])
    cli.main(["--db", db, "sub", "add", "--agent", "codex", "--topic", "exporter"])
    capsys.readouterr()
    cli.main(["--db", db, "read", "--agent", "codex", "--only-subscribed"])
    out = capsys.readouterr().out
    assert "exporter finding here" in out and "router finding here" not in out


def test_audit_reports_over_claim(tmp_path, capsys):
    db = _db(tmp_path)
    cli.main(["--db", db, "post", "--from", "agy", "--broadcast",
              "--body", "just a cosmetic whitespace nit", "--salience", "3", "--kind", "note"])
    capsys.readouterr()
    rc = cli.main(["--db", db, "audit", "1"])
    out = capsys.readouterr().out
    assert rc == 0 and "over-claimed" in out and "advisory" in out
