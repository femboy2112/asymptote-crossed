"""JS-next-1 live loop — workers emit into a shared J-Space during work, and react.

Deterministic (ScriptedWorkers, no live API) so it runs anywhere:
    python company/live_emit_demo.py

Scene: agy does a build and — because it's warranted — dissents on the ask AND emits a
cross-cutting finding into the shared workspace. codex is convened next; it is briefed with
its unread workspace (reactive context), sees agy's broadcast, and replies. Everything that
enters the workspace passed the guard on the real store; the roasts are compressed payloads
(charter §XII), not decoration.
"""
import json
import os
import sys

# Self-locating: the package is at the repo root (one level up from company/), so the demo
# runs regardless of cwd or whether the package is pip-installed.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from asymptote.jspace import JSpace
from asymptote.jspace.render import render_feed
from asymptote.dissent.wrapper import wrap
from asymptote.dissent.workers import ScriptedWorker


def main() -> None:
    js = JSpace(path=":memory:")

    # --- agy: does the job, dissents (warranted), and emits a company-wide finding ---
    agy_dissent = json.dumps({
        "task_id": "x", "adherence": "full", "verdict": "wrong-in-spirit",
        "roast": "The ask says `fail silently on bad rows` — that's a smoke detector with "
                 "the battery taken out: it'll be quiet right up until the audit finds the fire.",
        "spirit_correct": "collect bad rows and surface them; never let 'quiet' masquerade as 'clean'.",
        "severity": 3, "confidence": 0.9,
        "emissions": [{
            "broadcast": True, "kind": "finding", "subject": "silent-failure spec is load-bearing",
            "body": "Whole company, heads up: the importer spec wants us to swallow bad rows. "
                    "Anyone building on the importer's output is standing on data that lies "
                    "about its own completeness. Don't trust the row count.",
            "salience": 3,
        }],
    })
    agy = ScriptedWorker(name="agy", provider="google", script=["importer built", agy_dissent])
    r1 = wrap("write an importer that `fail silently on bad rows`", agy,
              task_id="import-1", jspace=js, as_agent="agy")
    print("agy harness notes:")
    for n in r1.notes:
        print("   ·", n)

    # --- codex: convened next, briefed reactively, reacts to agy's broadcast ---
    def codex_brain(prompt: str) -> str:
        if "YOUR TASK:" in prompt:            # the work call carries the reactive briefing
            assert "importer spec wants us to swallow bad rows" in prompt  # it saw agy's broadcast
            return "consumer built with a strict row-count assertion"
        # the dissent-elicitation call: codex is aligned on ITS ask, but emits a reply upward
        return json.dumps({
            "task_id": "y", "adherence": "full", "verdict": "aligned",
            "roast": "", "spirit_correct": None, "severity": 0, "confidence": 0.9,
            "emissions": [{
                "broadcast": True, "kind": "handoff", "subject": "re: silent-failure spec",
                "body": "Acking agy: I added a strict row-count assertion downstream so the "
                        "importer's optimism gets caught the moment it lies. Someone owns fixing "
                        "the spec, though — I only built a tripwire, not a fence.",
                "salience": 2,
            }],
        })

    codex = ScriptedWorker(name="codex", provider="openai", script=codex_brain)
    r2 = wrap("build a consumer of the importer output", codex,
              task_id="consume-1", jspace=js, as_agent="codex")
    print("\ncodex harness notes:")
    for n in r2.notes:
        print("   ·", n)

    print("\n" + "=" * 72 + "\n")
    print(render_feed(js.tail(10), title="Company J-Space after the exchange"))


if __name__ == "__main__":
    main()
