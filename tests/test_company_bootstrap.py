"""The generalized bootstrap: reconstruct the shop's shape, tailored to an operator, no leaks.

Covers the pure render (profile → file map), the personal-slots-vs-universal-law split, the
interview front-end, the on-disk materialize (with its no-clobber guard), and — load-bearing —
that the shipped EXAMPLE profile carries none of the founder's personal content.
"""
import json

import pytest

from asymptote.company import (
    OperatorProfile,
    ProfileError,
    bootstrap,
    example_profile,
    interview,
    materialize,
    render_company,
)
from asymptote.company.bootstrap import main


def _profile(**over) -> OperatorProfile:
    base = dict(
        operator="tester", operator_display="Test Operator", company="TestCo",
        north_star="Make honest tools.", values=["verify the real path", "label your claims"],
        failure_mode="I rewrite forever instead of shipping.", failure_mode_short="rewrite",
        anti_company="A shop that filtered bad news on the way up.",
        workers=["codex", "agy", "claude"], first_project="proto",
        first_project_goal="A tiny end-to-end proof.",
    )
    base.update(over)
    return OperatorProfile(**base)


# --- profile validation ------------------------------------------------------------------

def test_missing_required_field_raises():
    with pytest.raises(ProfileError):
        _profile(north_star="").validate()


def test_unknown_worker_raises():
    with pytest.raises(ProfileError):
        _profile(workers=["codex", "not-a-worker"]).validate()


def test_values_block_and_short_tag_derived():
    p = _profile(failure_mode_short="", failure_mode="Bikeshedding the edges endlessly.").validate()
    assert p.failure_mode_short == "bikeshedding"
    assert "- verify the real path" in p.values_block


# --- pure render: shape reconstructs, personal slots are filled ---------------------------

def test_render_fills_personal_slots_and_keeps_universal_law():
    files = render_company(_profile(), date="2026-08-20")
    charter = files["CHARTER.md"]
    # tailored (personal slots)
    assert "Make honest tools." in charter
    assert "I rewrite forever instead of shipping." in charter
    assert "filtered bad news on the way up" in charter
    assert "Test Operator" in charter
    # universal law present as fixed scaffolding
    assert "Epistemic Ledger" in charter
    assert "Two Independent COMPUTING Paths" in charter
    assert "Dissent Doctrine" in charter
    assert "constraint scales with blast radius" in charter
    assert "Compression Doctrine" in charter
    # no unresolved slots left behind
    assert "${" not in charter and "$north_star" not in charter


def test_render_emits_the_whole_tree():
    files = render_company(_profile(), date="2026-08-20")
    assert set(files) == {
        "CHARTER.md", "README.md", "ROSTER.md", "BACKLOG.md", "operator_profile.json",
        "projects/proto/README.md",
        "projects/proto/FROZEN_ACCEPTANCE_SPEC.md",
        "projects/proto/vNext/backlog.md",
    }
    # the roster carries only the operator's chosen workers
    roster = files["ROSTER.md"]
    assert "`codex`" in roster and "`agy`" in roster
    assert "`openclaw`" not in roster  # not selected


def test_operator_profile_json_roundtrips():
    files = render_company(_profile(), date="2026-08-20")
    loaded = OperatorProfile.from_dict(json.loads(files["operator_profile.json"]))
    assert loaded.slots(date="2026-08-20") == _profile().slots(date="2026-08-20")


# --- leak safety: the shipped example carries none of the founder's self ------------------

def test_example_profile_is_generic():
    # The shipped example is a generic placeholder operator — it carries no real identity.
    ex = example_profile()
    assert ex.operator == "your-handle"
    assert ex.operator_display == "Your Name"
    # a set of sentinel identity tokens must appear in NEITHER the example nor its rendered company
    blob = ex.to_json().lower()
    rendered = "\n".join(render_company(ex, date="2026-08-20").values()).lower()
    for sentinel in ("private-founder-name", "private-codename", "personal-analysis-doc"):
        assert sentinel not in blob and sentinel not in rendered


# --- materialize: writes, refuses to clobber ----------------------------------------------

def test_bootstrap_writes_tree(tmp_path):
    written = bootstrap(_profile(), tmp_path, date="2026-08-20")
    assert (tmp_path / "CHARTER.md").exists()
    assert (tmp_path / "projects/proto/FROZEN_ACCEPTANCE_SPEC.md").exists()
    assert len(written) == 8


def test_materialize_refuses_to_clobber(tmp_path):
    bootstrap(_profile(), tmp_path, date="2026-08-20")
    with pytest.raises(FileExistsError):
        bootstrap(_profile(), tmp_path, date="2026-08-20")
    # nothing partial; --force overwrites cleanly
    written = bootstrap(_profile(), tmp_path, date="2026-08-20", overwrite=True)
    assert len(written) == 8


def test_materialize_is_all_or_nothing_on_collision(tmp_path):
    (tmp_path / "CHARTER.md").write_text("preexisting")
    files = render_company(_profile(), date="2026-08-20")
    with pytest.raises(FileExistsError):
        materialize(files, tmp_path)
    # the collision check ran BEFORE any write — no other file was created
    assert not (tmp_path / "ROSTER.md").exists()


# --- interview front-end (injectable IO) --------------------------------------------------

def test_interview_accepts_defaults_on_empty_input():
    prof = interview(input_fn=lambda prompt: "", output_fn=lambda *_: None)
    prof.validate()
    assert prof.operator == example_profile().operator  # empty → default


def test_interview_takes_answers():
    answers = iter([
        "neo", "Neo", "ZionWorks", "free the minds", "truth; rigor",
        "I chase white rabbits forever", "rabbit-holing",
        "a company that treated survival as proof of adequacy",
        "codex, claude", "red-pill", "prove one real thing",
    ])
    prof = interview(input_fn=lambda prompt: next(answers), output_fn=lambda *_: None)
    assert prof.operator == "neo" and prof.company == "ZionWorks"
    assert prof.workers == ["codex", "claude"]
    assert prof.failure_mode_short == "rabbit-holing"


# --- CLI ---------------------------------------------------------------------------------

def test_cli_example_writes_a_tree(tmp_path, capsys):
    rc = main(["init", "--example", "--dest", str(tmp_path), "--date", "2026-08-20"])
    assert rc == 0
    assert (tmp_path / "CHARTER.md").exists()


def test_cli_example_profile_prints_json(capsys):
    rc = main(["example-profile"])
    assert rc == 0
    out = capsys.readouterr().out
    assert json.loads(out)["operator"] == "your-handle"
