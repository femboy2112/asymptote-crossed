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
from pathlib import Path
from typing import Callable, Optional

from .profile import KNOWN_WORKERS, OperatorProfile, ProfileError, example_profile
from .render import materialize, render_company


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


if __name__ == "__main__":
    raise SystemExit(main())
