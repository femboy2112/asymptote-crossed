"""Live J-Space demo — a warranted, reactive, multi-agent exchange as inter-company mail.

Run: python company/jspace_demo.py

Scene: agy hits something real mid-build and broadcasts it into the shared workspace;
codex reacts (only because it's warranted) with a loyal-opposition answer; haiku acks. A
third employee (openclaw) reads its workspace and sees the broadcast — the finding became
globally available. Then the gate refuses a piece of manufactured chatter, live.
"""
import os
import sys

# Self-locating: the package is at the repo root (one level up from company/), so the demo
# runs regardless of cwd or whether the package is pip-installed.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from asymptote.jspace import JSpace, MessageKind, ChatterViolation
from asymptote.jspace.render import render_thread, render_feed


def main() -> None:
    js = JSpace(path=":memory:")

    # agy is on autopilot doing a build, hits a real cross-cutting issue, and it's salient
    # enough that the WHOLE company should reason with it → broadcast.
    finding = js.broadcast(
        "agy",
        "Heads up, all: the FAS for the exporter says `utf-8 only`, but two of the fixtures "
        "I was handed are latin-1. If we hard-fail on decode we'll bounce real user data. "
        "This crosses everyone's work, not just mine.",
        subject="exporter will bounce latin-1 fixtures",
        salience=2, kind=MessageKind.FINDING, topic="exporter",
    )

    # codex reacts — reactive, in response to a real message, and it warrants a reply.
    ans = js.reply(
        "codex", finding,
        "Confirmed, and I'll push back on the easy fix: silently transcoding latin-1 to "
        "utf-8 hides corruption. The spirit-correct path is decode-with-`errors=strict`, "
        "catch, and surface the offending row to the director — don't launder it. That "
        "keeps `utf-8 only` honest instead of quietly making it a lie.",
        kind=MessageKind.ANSWER, salience=2,
    )

    # haiku acknowledges the thread (reply-kind, anchored to a real message).
    js.reply("haiku", ans, "Ack — I'll add a fixture that asserts the strict-decode bounce.",
             kind=MessageKind.ACK, salience=1)

    # A third employee, never addressed directly, reads its workspace: the broadcast is there.
    print(render_feed(js.read("openclaw"), title="openclaw's workspace (globally available)"))
    print("\n" + "=" * 72 + "\n")
    print(render_thread(js.thread(finding)))
    print("\n" + "=" * 72 + "\n")

    # The gate, live: manufactured chatter (an ambient broadcast to the whole company) is
    # refused before it ever enters the shared workspace.
    try:
        js.broadcast("someone", "lol anyway", salience=0)
    except ChatterViolation as e:
        print(f"GATE (no manufactured chatter): REJECTED — {e}")


if __name__ == "__main__":
    main()
