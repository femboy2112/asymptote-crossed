#!/usr/bin/env python3
"""A live cross-provider MEETING in the J-Space — real agents, one thread, real personality.

This is the flagship dogfood: four independent provider families (agy/google, codex/openai,
haiku/anthropic, openclaw/deepseek) convene on a real decision, reply INTO one shared thread
(so ``n_eff`` counts distinct bearings, not echoes), and the whole exchange is rendered as a
structured transcript — funny, useful, personality-rich, and NOT a wall of prose.

It also demonstrates the **personality-as-compiler** thesis (the operator's 2026-08-20 steer):
each worker is handed an *ethos*, not a checklist. We never tell it "list three risks and rank
them." We tell it who it is; the standards fall out of the character. Rigor as a default of
identity, not an instruction bolted on.

    python company/live_meeting.py [OUT_DIR]

Every message is posted through the real store guard, so this exercises the whole stack live.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from asymptote.jspace import DIRECTOR, JSpace, JSpaceStore, MessageKind  # noqa: E402
from asymptote.jspace.render import render_message  # noqa: E402

# --- the crew, as ETHOS (personality-as-compiler: character, not instructions) -----------
ETHOS = {
    "agy": (
        "You are a battle-scarred shipping engineer. You have watched a hundred 'done' projects "
        "die the week they met a real user. Vaporware and hand-waving make you itch. You respect "
        "exactly one thing: what survives contact with reality."
    ),
    "codex": (
        "You read code the way a prosecutor reads a confession. Every 'it works' is hiding an "
        "unhandled edge until proven otherwise. You don't traffic in vibes — you name the exact "
        "input that breaks it, or you stay quiet."
    ),
    "haiku": (
        "You are fast and merciless with a point. You find the ONE thing that matters and say it "
        "in two sentences. Padding is a character flaw. Blunt-and-right beats polite-and-vague, "
        "every time."
    ),
    "openclaw": (
        "You are the house contrarian. You assume the happy path is a marketing lie and the demo "
        "was cherry-picked. Your instinct is to find the load-bearing assumption everyone leans "
        "on and kick it. When the room agrees, you get suspicious."
    ),
}
FAMILY = {"agy": "google", "codex": "openai", "haiku": "anthropic", "openclaw": "deepseek"}
ORDER = ["agy", "codex", "haiku", "openclaw"]


def _argv(name: str, prompt: str) -> list[str]:
    return {
        "agy": ["agy", "-p", prompt],
        "codex": ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", prompt],
        "haiku": ["claude", "-p", "--model", "haiku", prompt],
        "openclaw": ["openclaw", "agent", "--local", "--agent", "main",
                     "--session-key", f"meeting-{name}-{os.getpid()}", "--message", prompt],
    }[name]


_ANSI = re.compile(r"\x1b\[[0-9;]*[mK]")


def _extract(raw: str) -> str:
    """Pull the agent's spoken reply out of noisy CLI output: prefer the <<< >>> delimiters,
    else strip ANSI and known wrapper cruft."""
    txt = _ANSI.sub("", raw)
    m = re.search(r"<<<(.*?)>>>", txt, re.S)
    if m:
        return m.group(1).strip()
    # fallback: drop obvious wrapper lines (codex/openclaw framing)
    drop = ("reasoning summaries", "tokens used", "session id", "--------", "[agents/",
            "[agent]", "gateway, message", "stopReason")
    keep = [ln for ln in txt.splitlines() if ln.strip() and not any(d in ln for d in drop)]
    return "\n".join(keep).strip()[:1200]


def call(name: str, prompt: str, timeout: int = 220) -> str | None:
    try:
        r = subprocess.run(_argv(name, prompt), capture_output=True, text=True, timeout=timeout)
        out = _extract((r.stdout or "") + "\n" + (r.stderr or ""))
        return out or None
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        return None


def opener(name: str, topic: str, artifact: str) -> str:
    return (
        f"{ETHOS[name]}\n\nYou're in a company meeting. The situation:\n{topic}\n\n"
        f"What you can see:\n{artifact}\n\nReact the way you actually would — your take, your "
        f"voice, specific and honest. If you see the real risk, name it and say whether it's a "
        f"blocker. Under 110 words. Wrap your entire spoken reply between <<< and >>>."
    )


def reaction(name: str, topic: str, mine: str, others: str) -> str:
    return (
        f"{ETHOS[name]}\n\nStill in the meeting on:\n{topic}\n\nYou already said:\n{mine}\n\n"
        f"Your colleagues said:\n{others}\n\nRespond to them — agree, sharpen, or call BS, in "
        f"your voice. Land on whether the room should ship or hold. Under 90 words. Wrap between "
        f"<<< and >>>."
    )


TOPIC = (
    "We are about to publish `asymptote-crossed` as a PUBLIC GitHub repo (MIT). It ships two "
    "organs — `dissent` (loyal-opposition) and `jspace` (a company global workspace) — plus "
    "`asymptote init`, a bootstrap that reconstructs the shop tailored to whoever installs it. "
    "Question: what is the SINGLE thing most likely to embarrass us or bite a first user on day "
    "one — and is it a blocker for shipping today?"
)
ARTIFACT = (
    "Facts: 157 tests green in a clean-venv install; the integrity guards are mutation-tested; "
    "two independent computing paths agree on an exhaustive grid; a live 4-provider round + an "
    "adversarial red-team (4 cracks found and closed) already happened. Public export is "
    "leak-scrubbed of the founder's identity by a fail-closed guard. Dependency-free stdlib. "
    "The Telegram DIRECTOR bridge was verified with a real send. Known soft spots: CI has only "
    "ever run locally (never verified green on GitHub Actions); the bootstrap interview UX is "
    "first-pass; the bridge has no live integration test in CI (unit-tested with a fake transport)."
)


def render_transcript(js: JSpace, thread_id: int, participants: list[str]) -> str:
    msgs = js.thread(thread_id)
    n_eff = js.n_eff(thread_id)
    lines = []
    lines.append("=" * 78)
    lines.append("  ASYMPTOTE — LIVE CROSS-PROVIDER MEETING (real CLIs, one J-Space thread)")
    lines.append("=" * 78)
    lines.append("")
    lines.append("TOPIC")
    for w in _wrap(TOPIC, 74):
        lines.append(f"  {w}")
    lines.append("")
    lines.append(f"PARTICIPANTS: " + ", ".join(f"{p} ({FAMILY.get(p,'?')})" for p in participants))
    lines.append(f"INDEPENDENT BEARINGS (n_eff over the thread): {n_eff}  "
                 f"— {len(msgs)} turns, {n_eff} distinct provider families (echoes collapsed)")
    lines.append("")
    for m in msgs:
        fam = m.provenance or "?"
        tag = f"{m.sender} · {fam} · {m.kind.value}"
        anchor = f"reply → #{m.in_reply_to}" if m.in_reply_to else "opens the thread"
        lines.append("┌" + "─" * 76)
        lines.append(f"│ {tag}  ·  {anchor}  ·  msg #{m.id}  ·  salience {m.salience}")
        lines.append("├" + "─" * 76)
        for para in (m.body or "").splitlines() or [""]:
            for w in _wrap(para, 74):
                lines.append(f"│ {w}")
        lines.append("└" + "─" * 76)
        lines.append("")
    return "\n".join(lines)


def _wrap(text: str, width: int) -> list[str]:
    import textwrap
    return textwrap.wrap(text, width) or [""]


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        Path(__file__).resolve().parents[1] / "projects/dissent/dogfood/jspace"
    )
    db = out_dir / "meeting.jspace.db"
    if db.exists():
        db.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)
    js = JSpace(JSpaceStore(str(db)))

    print("round 1: openers (parallel)...", flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        takes = dict(zip(ORDER, ex.map(lambda n: call(n, opener(n, TOPIC, ARTIFACT)), ORDER)))
    takes = {k: v for k, v in takes.items() if v}
    if not takes:
        print("no worker responded — aborting", flush=True)
        return 1
    participants = [w for w in ORDER if w in takes]

    # thread root = first responder's take (a FINDING broadcast); the rest reply INTO it
    root_name = participants[0]
    root = js.broadcast(root_name, takes[root_name], salience=2, kind=MessageKind.FINDING,
                        subject="ship asymptote-crossed?", topic="release")
    posted = {root_name: root}
    for name in participants[1:]:
        posted[name] = js.reply(name, root, takes[name], salience=2)
        print(f"  posted opener: {name}", flush=True)

    # round 2: reactions (each sees the others) — parallel, posted as further replies
    print("round 2: reactions (parallel)...", flush=True)
    def others_blob(me: str) -> str:
        return "\n\n".join(f"[{n} · {FAMILY[n]}]: {takes[n]}" for n in participants if n != me)
    with ThreadPoolExecutor(max_workers=4) as ex:
        reacts = dict(zip(participants, ex.map(
            lambda n: call(n, reaction(n, TOPIC, takes[n], others_blob(n))), participants)))
    for name in participants:
        if reacts.get(name):
            js.reply(name, root, reacts[name], salience=2, kind=MessageKind.NOTE)
            print(f"  posted reaction: {name}", flush=True)

    # render + persist
    transcript = render_transcript(js, root.id, participants)
    (out_dir / "MEETING_TRANSCRIPT.txt").write_text(transcript, encoding="utf-8")
    msgs = js.thread(root.id)
    import json
    (out_dir / "meeting.messages.json").write_text(
        json.dumps([m.to_dict() for m in msgs], indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + transcript, flush=True)
    print(f"\nn_eff over the thread: {js.n_eff(root.id)}  ·  {len(msgs)} messages", flush=True)
    print(f"written: {out_dir/'MEETING_TRANSCRIPT.txt'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
