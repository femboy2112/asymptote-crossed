"""`asymptote init` — reconstruct the company's shape, tailored to the installing operator.

This is the public instance's answer to the operator's requirement: *the public instance needs to be
able to meaningfully reconstruct the shape of what we have privately instantiated for the user
on install, tailored to that user.* You do not clone the founder's instance and scrub it — you
run the loom. It weaves the operator a complete company from the shipped organs plus their own
profile: a tailored charter, roster, backlog, and a first project with a Frozen Acceptance Spec.

Two tailoring front-ends:
- ``--profile my.json`` — deterministic, from a saved :class:`OperatorProfile` (CI-friendly).
- interactive — no profile given → an onboarding interview derives one from the operator's
  answers. (A future front-end could *derive* the profile from the operator's own history, the
  way the founder's was — see the honest boundary in the shop README. Not built yet; not faked.)
"""
from __future__ import annotations

import argparse
import sys
from datetime import date as _date
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from .autonomy import (
    AutonomyConfig,
    Level,
    Window,
    current_deputy,
    default_config_path,
    degrade_for_succession,
    permits,
)
from .profile import KNOWN_WORKERS, OperatorProfile, ProfileError, example_profile
from .render import materialize, render_company

_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _parse_days(spec: str) -> tuple[int, ...]:
    """Parse '--days Mon-Fri' (a range) or '--days Mon,Wed,Fri' (a list) into weekday ints."""
    idx = {d.lower(): i for i, d in enumerate(_DAYS)}
    spec = spec.strip()
    if "-" in spec and "," not in spec:
        a, b = (p.strip().lower()[:3] for p in spec.split("-", 1))
        return tuple(range(idx[a], idx[b] + 1))
    return tuple(idx[p.strip().lower()[:3]] for p in spec.split(",") if p.strip())


def bootstrap(
    profile: OperatorProfile,
    dest: str | Path,
    *,
    date: Optional[str] = None,
    overwrite: bool = False,
) -> list[Path]:
    """Render ``profile`` and write the tailored company tree under ``dest``. Returns the paths."""
    d = date or _date.today().isoformat()
    files = render_company(profile.validate(), date=d)
    return materialize(files, dest, overwrite=overwrite)


def interview(
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> OperatorProfile:
    """Derive an :class:`OperatorProfile` from an onboarding Q&A. IO is injectable for testing."""
    ex = example_profile()

    def ask(prompt: str, default: str) -> str:
        ans = input_fn(f"{prompt}\n  [{default}]\n> ").strip()
        return ans or default

    output_fn("Let's tailor your shop. Press enter to accept the [default] in brackets.\n")
    operator = ask("Your handle (e.g. GitHub username)", ex.operator)
    operator_display = ask("Your display name", ex.operator_display)
    company = ask("What is this shop called?", ex.company)
    north_star = ask("Your north-star — the dope shit you want to make, in your words", ex.north_star)
    values_raw = ask("Values you build by (semicolon-separated)", "; ".join(ex.values))
    values = [v.strip() for v in values_raw.split(";") if v.strip()]
    failure_mode = ask(
        "How do YOUR projects usually fail to finish? (the shop's frozen bar aims here)",
        ex.failure_mode,
    )
    failure_mode_short = ask("One word for that failure mode", ex.failure_mode_short)
    anti_company = ask(
        "The exploitative institution this shop is the inverse of (from the inside)",
        ex.anti_company,
    )
    workers_raw = ask(
        f"Which worker CLIs do you have? (comma-separated from: {', '.join(KNOWN_WORKERS)})",
        ", ".join(ex.workers),
    )
    workers = [w.strip() for w in workers_raw.split(",") if w.strip() in KNOWN_WORKERS]
    first_project = ask("Your first project's name", ex.first_project)
    first_project_goal = ask("Its one-sentence goal", ex.first_project_goal)

    return OperatorProfile(
        operator=operator, operator_display=operator_display, company=company,
        north_star=north_star, values=values, failure_mode=failure_mode,
        failure_mode_short=failure_mode_short, anti_company=anti_company, workers=workers,
        first_project=first_project, first_project_goal=first_project_goal,
    ).validate()


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(
        prog="asymptote",
        description="Instantiate an Asymptote company, tailored to you (init).",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    init = sub.add_parser("init", help="reconstruct a company tailored to you")
    init.add_argument("--dest", default=".", help="where to write the company tree (default: .)")
    init.add_argument("--profile", default=None,
                      help="a saved operator_profile.json (skips the interview)")
    init.add_argument("--example", action="store_true",
                      help="write the generic EXAMPLE profile's company (no interview) — for a look")
    init.add_argument("--force", action="store_true", help="overwrite existing files")
    init.add_argument("--date", default=None, help="override the instantiation date (ISO)")
    init.set_defaults(func=_cmd_init)

    ex = sub.add_parser("example-profile", help="print the generic example operator profile JSON")
    ex.set_defaults(func=_cmd_example_profile)

    au = sub.add_parser("autonomy", help="the Waffle House switch: arm/disarm/status/check (CONTINUITY.md)")
    au.add_argument("action", choices=["status", "arm", "disarm", "check"])
    au.add_argument("--config", default=None,
                    help="config path (default $ASYMPTOTE_AUTONOMY_CONFIG or ./autonomy.json)")
    au.add_argument("--level", default="L2", help="arm at L0/L1/L2/L3 (default L2 — build)")
    au.add_argument("--start", default="09:00", help="shift start HH:MM (arm)")
    au.add_argument("--end", default="17:30", help="shift end HH:MM (arm)")
    au.add_argument("--days", default="Mon-Fri", help="'Mon-Fri' or 'Mon,Wed,Fri' (arm)")
    au.add_argument("--tz", default="local", help="timezone label for the window (arm)")
    au.add_argument("--kind", default="read", help="action kind to test (check), e.g. push/commit/read")
    au.add_argument("--at", default=None, help="ISO datetime to test the gate at (check); default now")
    au.set_defaults(func=_cmd_autonomy)

    args = p.parse_args(argv)
    return args.func(args)


def _cmd_init(args: argparse.Namespace) -> int:
    if args.profile:
        try:
            profile = OperatorProfile.load(args.profile)
        except (OSError, ProfileError, ValueError) as e:
            print(f"error loading profile: {e}", file=sys.stderr)
            return 2
    elif args.example:
        profile = example_profile()
    elif sys.stdin.isatty():
        profile = interview()
    else:
        print("no --profile given and no interactive terminal; pass --profile or --example",
              file=sys.stderr)
        return 2
    try:
        written = bootstrap(profile, args.dest, date=args.date, overwrite=args.force)
    except (FileExistsError, ProfileError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"instantiated '{profile.company}' for {profile.operator_display} "
          f"— {len(written)} files under {args.dest}:")
    for w in written:
        print(f"  {w}")
    print(f"\nnext: freeze projects/{profile.first_project}/FROZEN_ACCEPTANCE_SPEC.md, then build.")
    return 0


def _cmd_example_profile(args: argparse.Namespace) -> int:
    print(example_profile().to_json())
    return 0


def _load_autonomy(path: str) -> AutonomyConfig:
    try:
        return AutonomyConfig.load(path)
    except (OSError, ValueError):
        return AutonomyConfig()  # no config yet ⇒ the safe default: disarmed, L0


def _cmd_autonomy(args: argparse.Namespace) -> int:
    """The Waffle House switch (see company/CONTINUITY.md). Arm a level for a shift, disarm, read
    status, or check whether a given action would be permitted right now (the RED-floor demo)."""
    path = args.config or default_config_path()
    cfg = _load_autonomy(path)

    if args.action == "status":
        print(cfg.status_line(datetime.now()))
        dep = current_deputy(cfg)
        chain = " → ".join(cfg.succession) if cfg.succession else "(none)"
        print(f"  succession: primary → {chain} → halt-and-hold  |  on-stop: {cfg.on_stop}")
        if dep is not None:
            d = degrade_for_succession(cfg)
            print(f"  on primary outage: {dep} takes over, capped to {d.level.name} "
                  f"(authority only lowers, never raises)")
        return 0

    if args.action == "arm":
        window = Window(start=args.start, end=args.end,
                        days=_parse_days(args.days), tz=args.tz)
        cfg = replace_window(cfg, window).arm(Level[args.level.upper()])
        cfg.save(path)
        print(f"armed → {cfg.status_line(datetime.now())}")
        print(f"  (written to {path})")
        return 0

    if args.action == "disarm":
        cfg = cfg.disarm()
        cfg.save(path)
        print(f"disarmed → {cfg.status_line(datetime.now())}")
        return 0

    if args.action == "check":
        now = datetime.fromisoformat(args.at) if args.at else datetime.now()
        d = permits(cfg, args.kind, now)
        mark = "✅ ALLOW" if d.allowed else "⛔ DENY"
        print(f"{mark}  action='{args.kind}'  at={now.isoformat(timespec='minutes')}")
        print(f"  effective level now: {d.effective_level.name}")
        print(f"  {d.reason}")
        return 0 if d.allowed else 3
    return 2


def replace_window(cfg: AutonomyConfig, window: Window) -> AutonomyConfig:
    from dataclasses import replace as _replace
    return _replace(cfg, window=window)


if __name__ == "__main__":
    raise SystemExit(main())
