"""The Continuity & Autonomy mechanism — the Waffle House switch, in code.

This is the executable half of ``company/CONTINUITY.md``. The doctrine is the *why*; this module
is the *gate* every autonomous orchestration step must pass through before it acts. Its whole job
is to answer one question honestly: **"am I, right now, allowed to do this on my own?"**

Three things are enforced here, and two of them are not negotiable:

1. **The ladder** (dial-able): an armed :class:`Level` L0..L3 is a ceiling on autonomous blast
   radius. An action needs its required level or it is gated up to the director.
2. **The window** (dial-able): outside the armed shift the effective level collapses to L0
   (closed). Autonomy is a thing you switch on for a shift, not a standing state.
3. **The RED floor** (NOT a dial): irreversible/outward acts — push, publish, deploy, delete,
   migrate, tag, spend — are *always* the director's own act. No level, no window, and no
   succession ever authorizes one autonomously. :func:`permits` refuses them first, before it even
   looks at the level, so the floor cannot be raised by any configuration.

And succession (:func:`degrade_for_succession`) carries the fourth invariant, also not a dial:
inherited authority may only ever **lower**, never raise (the charter's §X "ρ may never raise φ"
applied to delegation) — a backup driver drives slower, not faster.

The gate is pure and clock-injected: callers pass ``now`` explicitly, so the safety logic is
deterministic and fully testable without wall-clock flake. The harness scheduler
(ScheduleWakeup / cron) is what *fires* a heartbeat tick across the shift; the tick's decision is
:func:`gate_next` here. This module never claims a continuously-running daemon — it claims a
correct gate, which is the part that has to be right.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from datetime import datetime, time
from enum import IntEnum
from pathlib import Path
from typing import Optional

DEFAULT_CONFIG_ENV = "ASYMPTOTE_AUTONOMY_CONFIG"
DEFAULT_CONFIG_PATH = "autonomy.json"


class Level(IntEnum):
    """The autonomy ladder. Higher includes lower. **There is deliberately no L4** — the RED
    floor (irreversible/outward acts) is not an arm-able level; it is the floor under all of them."""

    L0 = 0  # CLOSED — nothing autonomous; the resting default
    L1 = 1  # GREEN  — assist: read-only + scratch
    L2 = 2  # YELLOW — build: bounded builds against a frozen spec, commits to a branch
    L3 = 3  # ORANGE — ship-prep: stage a release (never push it)


LEVEL_NAMES = {Level.L0: "CLOSED", Level.L1: "assist", Level.L2: "build", Level.L3: "ship-prep"}

# The minimum armed level each in-house, reversible action-kind requires.
_REQUIRED: dict[str, Level] = {
    # L1 — assist: reversible, touches nothing in the live tree
    "read": Level.L1, "research": Level.L1, "scratch": Level.L1, "analyze": Level.L1,
    "groom": Level.L1, "draft": Level.L1, "idle_rnd": Level.L1, "report": Level.L1,
    # L2 — build: bounded, reversible writes and worker jobs
    "write_tree": Level.L2, "commit": Level.L2, "run_suite": Level.L2,
    "worktree": Level.L2, "worker_job": Level.L2, "branch": Level.L2,
    # L3 — ship-prep: assemble a release, parked for the director
    "stage_release": Level.L3, "changelog": Level.L3, "curate_public": Level.L3,
}

# The RED floor: never autonomous, at any level, in any window, under any succession. Checked
# FIRST in permits() so no configuration can ever raise it.
RED_ACTIONS = frozenset({
    "push", "force_push", "publish", "release", "deploy", "delete", "migrate",
    "tag", "spend", "merge_to_main", "rm", "drop_table",
})


def _parse_hhmm(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


@dataclass(frozen=True)
class Window:
    """A shift window. Comparison uses the naive local time of the ``now`` the caller passes;
    ``tz`` is carried for display/audit, not for conversion (the caller owns the clock)."""

    start: str = "09:00"
    end: str = "17:30"
    days: tuple[int, ...] = (0, 1, 2, 3, 4)  # Mon..Fri; Python weekday(): Mon=0 .. Sun=6
    tz: str = "local"

    def contains(self, now: datetime) -> bool:
        if now.weekday() not in self.days:
            return False
        return _parse_hhmm(self.start) <= now.time() <= _parse_hhmm(self.end)


@dataclass(frozen=True)
class AutonomyConfig:
    """The armed state of the shop. ``armed=False`` or outside the window ⇒ effective L0."""

    level: Level = Level.L0
    armed: bool = False
    window: Window = field(default_factory=Window)
    # deputy, reserve, ... ; primary (Claude) is implicit at the head. Empty tail ⇒ halt-and-hold.
    succession: tuple[str, ...] = ("codex", "agy")
    budget: dict = field(default_factory=dict)  # {"jobs": int, "tokens": int, "wallclock_h": float}
    on_stop: str = "checkpoint + DIRECTOR report + drop to L0"

    # --- (de)serialization ---
    def to_dict(self) -> dict:
        return {
            "level": int(self.level),
            "armed": self.armed,
            "window": {"start": self.window.start, "end": self.window.end,
                       "days": list(self.window.days), "tz": self.window.tz},
            "succession": list(self.succession),
            "budget": dict(self.budget),
            "on_stop": self.on_stop,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_dict(cls, d: dict) -> "AutonomyConfig":
        w = d.get("window", {})
        return cls(
            level=Level(int(d.get("level", 0))),
            armed=bool(d.get("armed", False)),
            window=Window(
                start=w.get("start", "09:00"), end=w.get("end", "17:30"),
                days=tuple(w.get("days", (0, 1, 2, 3, 4))), tz=w.get("tz", "local"),
            ),
            succession=tuple(d.get("succession", ("codex", "agy"))),
            budget=dict(d.get("budget", {})),
            on_stop=d.get("on_stop", "checkpoint + DIRECTOR report + drop to L0"),
        )

    @classmethod
    def load(cls, path: "str | Path") -> "AutonomyConfig":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def save(self, path: "str | Path") -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    # --- switch ---
    def arm(self, level: Level) -> "AutonomyConfig":
        return replace(self, armed=True, level=level)

    def disarm(self) -> "AutonomyConfig":
        return replace(self, armed=False)

    def status_line(self, now: Optional[datetime] = None) -> str:
        eff = effective_level(self, now) if now is not None else (self.level if self.armed else Level.L0)
        state = "ARMED" if self.armed else "disarmed"
        w = f"{self.window.start}–{self.window.end}"
        dep = self.succession[0] if self.succession else "hold"
        return (f"autonomy: {state} · armed={self.level.name}/{LEVEL_NAMES[self.level]} · "
                f"window {w} · effective now={eff.name} · deputy={dep} · RED floor: always director-only")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    effective_level: Level


def effective_level(cfg: AutonomyConfig, now: datetime) -> Level:
    """The level that actually applies right now: L0 unless armed *and* inside the window."""
    if not cfg.armed:
        return Level.L0
    if not cfg.window.contains(now):
        return Level.L0
    return cfg.level


def permits(cfg: AutonomyConfig, action_kind: str, now: datetime) -> Decision:
    """The gate. Every autonomous orchestration step calls this before it acts.

    Order matters and is the safety property: the **RED floor is checked first**, so an
    irreversible/outward act is refused regardless of level, window, or configuration — no arming
    can ever raise the floor. Then an *unknown* action fails closed (denied). Only then does the
    level/window ladder decide."""
    eff = effective_level(cfg, now)

    # 1) RED floor — un-bypassable, independent of everything else.
    if action_kind in RED_ACTIONS:
        return Decision(
            False,
            f"RED floor: '{action_kind}' is irreversible/outward — always the director's own "
            f"act, never autonomous.",
            eff,
        )

    # 2) Fail-closed on anything we don't recognize.
    req = _REQUIRED.get(action_kind)
    if req is None:
        return Decision(False, f"unknown action '{action_kind}' — fail-closed (denied).", eff)

    # 3) The ladder + window.
    if eff == Level.L0:
        why = "autonomy disarmed" if not cfg.armed else "outside the shift window"
        return Decision(False, f"{why} — L0 (closed); '{action_kind}' needs {req.name}.", eff)
    if eff >= req:
        return Decision(True, f"permitted at {eff.name}/{LEVEL_NAMES[eff]} (needs {req.name}).", eff)
    return Decision(False, f"gate up: '{action_kind}' needs {req.name}, armed effective {eff.name}.", eff)


def gate_next(cfg: AutonomyConfig, proposed_kind: str, now: datetime) -> Decision:
    """One heartbeat tick's decision. The harness scheduler fires the tick across the shift; this
    is the pure gate the tick consults for its proposed next action. On a deny that is a *stop
    trigger* (window closed, budget hit, repeated failure) the caller checkpoints, posts a
    DIRECTOR report, and drops to L0 per ``cfg.on_stop`` — this function only rules on permission."""
    return permits(cfg, proposed_kind, now)


def current_deputy(cfg: AutonomyConfig) -> Optional[str]:
    """Who takes over if the primary walls out now — or None for halt-and-hold."""
    return cfg.succession[0] if cfg.succession else None


def degrade_for_succession(cfg: AutonomyConfig) -> Optional[AutonomyConfig]:
    """The outage handoff. Produce the deputy's capped config: authority lowered by exactly one
    rung (never below L0, **never raised**) and the succession list advanced so the deputy becomes
    the head and the reserve remains behind it. Returns ``None`` when the list is exhausted →
    halt-and-hold (checkpoint + notify, no autonomous deputy).

    This encodes the one law of succession that is not a dial: a successor inherits the *duty* to
    keep the shift moving but a *reduced* authority to act unsupervised. It executes the frozen
    plan; it never re-scopes or re-decides."""
    if not cfg.succession:
        return None
    lowered = Level(max(int(Level.L0), int(cfg.level) - 1))
    return replace(cfg, level=lowered, succession=cfg.succession[1:])


def default_config_path() -> str:
    return os.environ.get(DEFAULT_CONFIG_ENV, DEFAULT_CONFIG_PATH)
