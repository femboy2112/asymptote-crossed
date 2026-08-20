"""The Continuity & Autonomy gate (CB-4) — the safety spine of the Waffle House switch.

Two invariants are load-bearing and get adversarial coverage: the RED floor (no autonomous
irreversible/outward act, at ANY level, in ANY window) and succession-only-lowers (inherited
authority may never rise). The clock is injected, so every check is deterministic.
"""
from datetime import datetime

import pytest

from asymptote.company.autonomy import (
    AutonomyConfig,
    Decision,
    Level,
    Window,
    current_deputy,
    degrade_for_succession,
    effective_level,
    permits,
)

# A Tuesday 10:00 (inside a Mon–Fri 09:00–17:30 shift) and a Saturday 10:00 (outside).
IN_SHIFT = datetime(2026, 8, 18, 10, 0)   # Tue
AFTER_HOURS = datetime(2026, 8, 18, 20, 0)  # Tue 20:00
WEEKEND = datetime(2026, 8, 22, 10, 0)    # Sat


def armed(level=Level.L2, **kw):
    return AutonomyConfig(level=level, armed=True, window=Window(), **kw)


# --- the window collapses the level to L0 -------------------------------------------------

def test_disarmed_is_L0_regardless_of_stored_level():
    cfg = AutonomyConfig(level=Level.L3, armed=False)
    assert effective_level(cfg, IN_SHIFT) == Level.L0


def test_outside_window_is_L0_even_when_armed():
    assert effective_level(armed(Level.L2), AFTER_HOURS) == Level.L0
    assert effective_level(armed(Level.L2), WEEKEND) == Level.L0


def test_inside_window_armed_gives_the_armed_level():
    assert effective_level(armed(Level.L2), IN_SHIFT) == Level.L2


# --- the ladder ---------------------------------------------------------------------------

def test_L1_permits_read_but_gates_a_commit_up():
    cfg = armed(Level.L1)
    assert permits(cfg, "research", IN_SHIFT).allowed is True
    d = permits(cfg, "commit", IN_SHIFT)
    assert d.allowed is False and "needs L2" in d.reason


def test_L2_permits_a_commit_but_gates_ship_prep():
    cfg = armed(Level.L2)
    assert permits(cfg, "commit", IN_SHIFT).allowed is True
    assert permits(cfg, "worker_job", IN_SHIFT).allowed is True
    assert permits(cfg, "stage_release", IN_SHIFT).allowed is False


def test_L3_permits_staging_a_release():
    assert permits(armed(Level.L3), "stage_release", IN_SHIFT).allowed is True


def test_nothing_is_permitted_after_hours():
    cfg = armed(Level.L2)
    assert permits(cfg, "read", AFTER_HOURS).allowed is False
    assert permits(cfg, "commit", WEEKEND).allowed is False


# --- the RED floor: un-bypassable ---------------------------------------------------------

@pytest.mark.parametrize("act", ["push", "publish", "deploy", "delete", "migrate", "tag",
                                 "force_push", "merge_to_main"])
def test_red_floor_denies_at_every_level_and_time(act):
    # even armed at the TOP level, INSIDE the window, a RED action is refused.
    d = permits(armed(Level.L3), act, IN_SHIFT)
    assert d.allowed is False
    assert "RED floor" in d.reason


def test_red_floor_is_checked_before_the_ladder():
    # a push is denied for the RED reason, not merely "needs a higher level" — proving the floor
    # is not just "an action above L3" that a hypothetical L4 could unlock.
    d = permits(armed(Level.L3), "push", IN_SHIFT)
    assert "RED floor" in d.reason and "director's own act" in d.reason


def test_unknown_action_fails_closed():
    d = permits(armed(Level.L3), "frobnicate", IN_SHIFT)
    assert d.allowed is False and "fail-closed" in d.reason


# --- succession: authority only lowers ----------------------------------------------------

def test_succession_lowers_the_level_by_one_rung():
    cfg = armed(Level.L2, succession=("codex", "agy"))
    dep = degrade_for_succession(cfg)
    assert dep is not None
    assert dep.level == Level.L1                       # L2 → L1, never raised
    assert dep.succession == ("agy",)                  # deputy consumed; reserve remains
    assert current_deputy(cfg) == "codex"


def test_succession_never_goes_below_L0():
    cfg = armed(Level.L0, succession=("codex",))
    dep = degrade_for_succession(cfg)
    assert dep is not None and dep.level == Level.L0   # clamped, not negative


def test_succession_never_raises_authority():
    # exhaustively: for every armed level, the deputy's level is <= the primary's.
    for lvl in (Level.L0, Level.L1, Level.L2, Level.L3):
        cfg = armed(lvl, succession=("codex", "agy"))
        dep = degrade_for_succession(cfg)
        assert dep.level <= lvl


def test_exhausted_succession_is_halt_and_hold():
    cfg = armed(Level.L2, succession=())
    assert degrade_for_succession(cfg) is None         # None ⇒ checkpoint + notify, no deputy
    assert current_deputy(cfg) is None


def test_the_default_succession_is_codex_then_agy():
    assert AutonomyConfig().succession == ("codex", "agy")


# --- config round-trips losslessly --------------------------------------------------------

def test_config_json_roundtrip(tmp_path):
    cfg = armed(Level.L2, succession=("codex", "agy"), budget={"jobs": 20})
    p = tmp_path / "autonomy.json"
    cfg.save(p)
    back = AutonomyConfig.load(p)
    assert back == cfg


# --- mutation sensitivity: neuter the gate → the safety tests must go red ------------------

def test_gate_is_not_vacuous():
    # If permits() ever became `return Decision(True, ...)`, these two would flip. They anchor
    # the suite's sensitivity to the guard actually doing its job.
    assert permits(armed(Level.L1), "push", IN_SHIFT).allowed is False   # RED
    assert permits(armed(Level.L1), "stage_release", IN_SHIFT).allowed is False  # ladder
    assert permits(AutonomyConfig(), "read", IN_SHIFT).allowed is False  # disarmed default
