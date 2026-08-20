"""`dissent` command-line interface.

    dissent run "<ask>" --worker <agy|codex|openclaw|haiku> [--save-dir DIR] [--task-id ID]
    dissent report <dir>

`run` sends the ask to a worker, elicits its guarded dissent addendum, prints the work and
the loyal-opposition verdict, and (optionally) saves the record to a field directory.
`report` aggregates a field directory into one uncompressed, load-bearing-first report.
"""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from .workers import build_worker, WORKER_NAMES
from .wrapper import wrap
from .schema import render_prose
from .report import load_field, field_report


def _cmd_run(args: argparse.Namespace) -> int:
    try:
        worker = build_worker(args.worker)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    jspace = None
    if args.jspace_db:
        from ..jspace import JSpace
        jspace = JSpace(path=args.jspace_db)
    result = wrap(
        args.ask, worker, task_id=args.task_id, timeout=args.timeout,
        do_work=not args.no_work, jspace=jspace, as_agent=args.as_agent or (args.worker if jspace else None),
    )

    print("── WORK RESULT " + "─" * 58)
    print(result.work_result.strip() or "(no work captured)")
    print()
    print("── DISSENT " + "─" * 62)
    print(render_prose(result.dissent, result.ask))
    if result.notes:
        print()
        print("── HARNESS NOTES " + "─" * 56)
        for n in result.notes:
            print(f"  · {n}")
    if args.save_dir:
        path = result.save(args.save_dir)
        print()
        print(f"saved → {path}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    entries = load_field(args.dir)
    if not entries:
        print(f"no records found in {args.dir!r}", file=sys.stderr)
        return 1
    print(field_report(entries))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="dissent", description="The loyal-opposition organ.")
    sub = p.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="run an ask through a worker and elicit its dissent")
    run.add_argument("ask", help="the task/ask, in prose")
    run.add_argument("--worker", "-w", required=True, choices=WORKER_NAMES, help="which worker")
    run.add_argument("--save-dir", "-d", default=None, help="directory to save the record")
    run.add_argument("--task-id", default=None, help="explicit task id (default: random)")
    run.add_argument("--timeout", type=int, default=300, help="per-call timeout (s)")
    run.add_argument("--no-work", action="store_true",
                     help="skip doing the task; only elicit the dissent on the ask (fast critique)")
    run.add_argument("--jspace-db", default=None,
                     help="publish warranted dissent + emissions into this company J-Space db (JS-next-1)")
    run.add_argument("--as-agent", default=None,
                     help="the employee identity in the J-Space (default: the worker name)")
    run.set_defaults(func=_cmd_run)

    rep = sub.add_parser("report", help="aggregate a field directory into one report")
    rep.add_argument("dir", help="directory of saved dissent records")
    rep.set_defaults(func=_cmd_report)
    return p


def main(argv: Optional[list] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
