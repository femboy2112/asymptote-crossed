"""``jspace`` — exercise the company J-Space from the shell.

    jspace post --from agy --broadcast --body "..." --salience 2 --kind finding
    jspace post --from codex --to agy --body "..." --reply-to 3
    jspace read --agent agy [--unread] [--min-salience 1]
    jspace thread 3
    jspace tail [N]

The store defaults to ``$ASYMPTOTE_JSPACE_DB`` or ``./jspace.db`` (``:memory:`` is
accepted for a throwaway workspace).
"""
from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from .render import render_feed, render_message, render_thread
from .schema import BROADCAST, ChatterViolation, MessageKind
from .store import JSpaceStore
from .workspace import JSpace


def _default_db() -> str:
    return os.environ.get("ASYMPTOTE_JSPACE_DB", "jspace.db")


def _open(db: Optional[str]) -> JSpace:
    return JSpace(JSpaceStore(db or _default_db()))


def _cmd_post(args: argparse.Namespace) -> int:
    js = _open(args.db)
    try:
        if args.broadcast:
            msg = js.broadcast(
                args.sender, args.body, subject=args.subject, salience=args.salience,
                kind=MessageKind(args.kind), topic=args.topic, in_reply_to=args.reply_to,
            )
        elif args.director:
            msg = js.to_director(
                args.sender, args.body, subject=args.subject, salience=args.salience,
                kind=MessageKind(args.kind), topic=args.topic, in_reply_to=args.reply_to,
            )
        else:
            if not args.to:
                print("error: give --to <agent>, --broadcast, or --director", file=sys.stderr)
                return 2
            msg = js.send(
                args.sender, args.to, args.body, subject=args.subject, salience=args.salience,
                kind=MessageKind(args.kind), topic=args.topic, in_reply_to=args.reply_to,
            )
    except (ChatterViolation, ValueError) as e:
        print(f"REJECTED (unwarranted): {e}", file=sys.stderr)
        return 1
    print(render_message(msg))
    return 0


def _cmd_read(args: argparse.Namespace) -> int:
    js = _open(args.db)
    msgs = js.read(
        args.agent, unread_only=args.unread, min_salience=args.min_salience,
        only_subscribed=args.only_subscribed, fresh=args.fresh, mark=args.mark,
    )
    extra = "".join(f" · {t}" for t, on in
                    (("unread", args.unread), ("subscribed", args.only_subscribed),
                     ("fresh", args.fresh)) if on)
    print(render_feed(msgs, title=f"J-Space · {args.agent}{extra}"))
    return 0


def _cmd_scratch(args: argparse.Namespace) -> int:
    js = _open(args.db)
    msg = js.scratch(args.agent, args.body, subject=args.subject, salience=args.salience,
                     topic=args.topic)
    print(render_message(msg))
    return 0


def _cmd_role(args: argparse.Namespace) -> int:
    js = _open(args.db)
    if args.action == "assign":
        js.assign_role(args.agent, args.role)
    elif args.action == "revoke":
        js.revoke_role(args.agent, args.role)
    roles = sorted(js.roles_of(args.agent))
    print(f"{args.agent} roles: {', '.join(roles) if roles else '(none)'}")
    return 0


def _cmd_sub(args: argparse.Namespace) -> int:
    js = _open(args.db)
    if args.action == "add":
        js.subscribe(args.agent, args.topic)
    elif args.action == "remove":
        js.unsubscribe(args.agent, args.topic)
    subs = sorted(js.subscriptions_of(args.agent))
    print(f"{args.agent} subscriptions: {', '.join(subs) if subs else '(none)'}")
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    from ..verify.salience_audit import salience_audit
    js = _open(args.db)
    msg = js.store.get(args.id)
    if msg is None:
        print(f"no message #{args.id}", file=sys.stderr)
        return 1
    a = salience_audit(msg)
    mark = {"over-claimed": "▲", "under-claimed": "▼", "calibrated": "•"}[a.verdict]
    print(render_message(msg))
    print(f"\n  {mark} salience audit (advisory, not a gate): {a.verdict}")
    print(f"    {a.reason}")
    if not a.calibrated:
        print(f"    n_eff over its thread: {js.n_eff(msg)} independent bearing(s)")
    return 0


def _cmd_director_bridge(args: argparse.Namespace) -> int:
    from .director_bridge import DirectorBridge
    from .notify import TelegramNotifier
    js = _open(args.db)
    notifier = TelegramNotifier(chat_id=args.chat_id)
    if not notifier.enabled:
        print(
            "director-bridge: notifier not configured — set TELEGRAM_BOT_KEY and "
            "TELEGRAM_DIRECTOR_CHAT_ID (or pass --chat-id). Nothing forwarded.",
            file=sys.stderr,
        )
        return 1
    bridge = DirectorBridge(js.store, notifier, state_path=args.state)
    if args.once:
        n = bridge.pump()
        print(f"director-bridge: forwarded {n} message(s); high-water-mark #{bridge.high_water_mark}")
        return 0
    print(f"director-bridge: polling every {args.interval}s (Ctrl+C to stop) — "
          f"forwarding DIRECTOR mail from {js.store.path} to Telegram", file=sys.stderr)
    total = bridge.run_forever(interval=args.interval, iterations=args.iterations)
    print(f"director-bridge: forwarded {total} message(s) total; "
          f"high-water-mark #{bridge.high_water_mark}")
    return 0


def _cmd_push(args: argparse.Namespace) -> int:
    from pathlib import Path

    from .notify import TelegramNotifier, push_file, push_transcript
    notifier = TelegramNotifier(chat_id=args.chat_id)
    if not notifier.enabled:
        print(
            "push: notifier not configured — set TELEGRAM_BOT_KEY and "
            "TELEGRAM_DIRECTOR_CHAT_ID (or pass --chat-id). Nothing sent.",
            file=sys.stderr,
        )
        return 1
    if not Path(args.path).exists():
        print(f"push: no such file: {args.path}", file=sys.stderr)
        return 1
    if args.transcript:
        ok = push_transcript(notifier, args.path, headline=args.headline)
    else:
        ok = push_file(notifier, args.path, caption=args.caption)
    print(f"push: {'delivered' if ok else 'FAILED'} {args.path} to the director's phone")
    return 0 if ok else 1


def _cmd_thread(args: argparse.Namespace) -> int:
    js = _open(args.db)
    print(render_thread(js.thread(args.id)))
    return 0


def _cmd_tail(args: argparse.Namespace) -> int:
    js = _open(args.db)
    print(render_feed(js.tail(args.n), title=f"J-Space · last {args.n}"))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="jspace", description="The Asymptote company global workspace.")
    p.add_argument("--db", help="store path (default $ASYMPTOTE_JSPACE_DB or ./jspace.db)")
    sub = p.add_subparsers(dest="cmd", required=True)

    post = sub.add_parser("post", help="post a message")
    post.add_argument("--from", dest="sender", required=True, help="sending agent")
    g = post.add_mutually_exclusive_group()
    g.add_argument("--to", help="recipient agent (a direct message); use @role to address a role")
    g.add_argument("--broadcast", action="store_true", help="broadcast to the shared workspace")
    g.add_argument("--director", action="store_true", help="route straight to the human director")
    post.add_argument("--body", required=True, help="the message prose")
    post.add_argument("--subject", default="", help="subject line")
    post.add_argument("--salience", type=int, default=1, help="0..3 (ambient/notable/urgent/critical)")
    post.add_argument("--kind", default="note", choices=[k.value for k in MessageKind])
    post.add_argument("--topic", default=None, help="topic tag")
    post.add_argument("--reply-to", dest="reply_to", type=int, default=None, help="id this responds to")
    post.set_defaults(func=_cmd_post)

    read = sub.add_parser("read", help="read an agent's workspace slice")
    read.add_argument("--agent", required=True, help="whose workspace to read")
    read.add_argument("--unread", action="store_true", help="only messages past the cursor")
    read.add_argument("--min-salience", dest="min_salience", type=int, default=0)
    read.add_argument("--only-subscribed", dest="only_subscribed", action="store_true",
                      help="narrow broadcasts to this agent's subscribed topics (JS-next-2)")
    read.add_argument("--fresh", action="store_true",
                      help="drop age-decayed stale messages from the view (JS-next-3)")
    read.add_argument("--mark", action="store_true", help="advance the cursor after reading")
    read.set_defaults(func=_cmd_read)

    scr = sub.add_parser("scratch", help="write to your own private scratchpad (the free lane)")
    scr.add_argument("--agent", required=True, help="whose scratchpad (self-addressed)")
    scr.add_argument("--body", required=True, help="raw thinking, your own voice")
    scr.add_argument("--subject", default="")
    scr.add_argument("--salience", type=int, default=0)
    scr.add_argument("--topic", default=None)
    scr.set_defaults(func=_cmd_scratch)

    role = sub.add_parser("role", help="manage an agent's roles (JS-next-2)")
    role.add_argument("action", choices=["assign", "revoke", "list"])
    role.add_argument("--agent", required=True)
    role.add_argument("--role", default="", help="the role (for assign/revoke)")
    role.set_defaults(func=_cmd_role)

    subc = sub.add_parser("sub", help="manage an agent's topic subscriptions (JS-next-2)")
    subc.add_argument("action", choices=["add", "remove", "list"])
    subc.add_argument("--agent", required=True)
    subc.add_argument("--topic", default="", help="the topic (for add/remove)")
    subc.set_defaults(func=_cmd_sub)

    aud = sub.add_parser("audit", help="advisory salience audit of a message (JS-next-5)")
    aud.add_argument("id", type=int, help="message id to audit")
    aud.set_defaults(func=_cmd_audit)

    db = sub.add_parser("director-bridge",
                        help="forward DIRECTOR mail to Telegram (outbound only)")
    db.add_argument("--once", action="store_true", help="drain pending director mail once and exit")
    db.add_argument("--interval", type=float, default=3.0, help="seconds between polls (daemon mode)")
    db.add_argument("--iterations", type=int, default=None,
                    help="cap the poll loop (mostly for testing); default runs until interrupted")
    db.add_argument("--chat-id", dest="chat_id", default=None,
                    help="override $TELEGRAM_DIRECTOR_CHAT_ID (the director's Telegram chat id)")
    db.add_argument("--state", default=None,
                    help="high-water-mark state file (default: <db>.director-bridge.state.json)")
    db.set_defaults(func=_cmd_director_bridge)

    push = sub.add_parser("push", help="push a file (or meeting transcript) to the director's phone")
    push.add_argument("path", help="the file to send")
    push.add_argument("--transcript", action="store_true",
                      help="send as a meeting transcript: a header text + the full file attached")
    push.add_argument("--headline", default=None, help="one-line verdict for a --transcript push")
    push.add_argument("--caption", default=None, help="caption for a plain file push")
    push.add_argument("--chat-id", dest="chat_id", default=None,
                      help="override $TELEGRAM_DIRECTOR_CHAT_ID (the director's chat id)")
    push.set_defaults(func=_cmd_push)

    thr = sub.add_parser("thread", help="print a whole conversation")
    thr.add_argument("id", type=int, help="any message id in the thread")
    thr.set_defaults(func=_cmd_thread)

    tail = sub.add_parser("tail", help="the most recent messages")
    tail.add_argument("n", type=int, nargs="?", default=20)
    tail.set_defaults(func=_cmd_tail)
    return p


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
