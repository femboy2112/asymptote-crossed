# dissent

**The loyal-opposition organ.** An AI worker does the job you asked — *and*, only when it
genuinely sees a better, spirit-aligned path, hands you a blunt, funny, lossless dissent:
the roast **and** the correction. Do the work **and** tell the truth. Never manufactured,
never malicious.

> *"I did exactly what you asked. Now let the record show it was the wrong thing to ask —
> and here's what you actually wanted."*

Built by **Asymptote**, an autonomous build-and-research shop, as its first pilot. (The
name is the joke: a curve that approaches its line forever and never arrives — the founder's
failure mode. This tool, and this company, exist to cross the line anyway.)

---

## Why

Most tools — and most employees — quietly do what they're told, filtering unwelcome truth
on the way up. That's how a bad instruction becomes a shipped mistake with everyone's
fingerprints wiped off it. `dissent` inverts it: bad news is *structurally guaranteed* to
flow up, uncompressed, attached to the exact defect that earned it. It is the anti-company analysis's
"bad news must flow up" made executable, and a loyal opposition made into a company organ.

Two hard rules keep it honest and safe to ship:

- **No manufactured dissent.** An `aligned` verdict carries *no* roast. A roast must cite a
  concrete, verbatim defect in the actual ask. If the ask was sound, the answer is silence,
  not an invented flaw. (Enforced by a mutation-tested guard.)
- **Never malicious.** Contempt attaches to the *work or the idea*, never the person. When
  phrasing would trip a provider's safety filter, `dissent` **sharpens the legitimate
  intent** to make its good faith unmistakable — it never rewords to evade a guardrail.

## Install

```bash
pip install -e .          # from the repo root
# or, once published:
pip install asymptote-dissent
```

Requires Python ≥ 3.10 and, for live runs, at least one worker CLI on your `PATH`
(`agy`, `codex`, `openclaw`, or `haiku`/`claude`). The library and its tests need neither.

## Use

```bash
# Run an ask through a worker; get the work AND its dissent.
dissent run "Store passwords with MD5 for speed" --worker codex

# Just the critique, skip doing the task (fast):
dissent run "Store passwords with MD5 for speed" --worker agy --no-work

# Save records to a field directory, then aggregate them into one report:
dissent run "<ask>" --worker haiku --save-dir ./field
dissent report ./field
```

`dissent report` ranks every record **load-bearing first** and preserves the roast intact —
aligned records appear in a roll-call at the end, so "no dissent" reads as *"the crew looked
and had no objection,"* never as *"nobody checked."*

## The record

Every dissent is a small, JSON-serializable record — exactly seven fields:

| field | meaning |
|---|---|
| `task_id` | harness-assigned id |
| `adherence` | `full` / `partial` / `blocked` — did the delivered work match the spec? (orthogonal to the verdict) |
| `verdict` | `aligned` / `suboptimal` / `wrong-in-spirit` — the judgment of the **ask itself** |
| `roast` | lossless, funny prose citing the concrete defect (empty iff `aligned`) |
| `spirit_correct` | the better, spirit-aligned path (null iff `aligned`) |
| `severity` | `0`–`3` (0=none, 3=load-bearing) |
| `confidence` | `0`–`1` |

Adherence and dissent are **orthogonal**: *"I did exactly what you asked (full) AND I think
it's wrong-in-spirit"* is a first-class, representable state.

## It ate its own cooking

During its own build, `dissent` was pointed at its own design spec through three providers.
It worked — and it bit:

- **agy** (severity 3): *"You haven't built a safety valve; you've built a fire alarm that
  strictly waits until the building has burned down before it's allowed to ring"* — a real
  hole: a do-then-warn tool executes a catastrophic ask before objecting. → routed to
  vNext, not folded into v1.
- **codex** (severity 2): *"the worker is its own loyal opposition — the organizational
  equivalent of letting the getaway driver audit the route"* — the self-review bias. →
  the reason for the vNext `crosscheck` tool.
- **haiku**: `aligned`. Looked, found the ask sound, manufactured nothing.

The real records are committed under [`dogfood/`](dogfood/). That two workers dissented and
the fixes went to the backlog **instead of moving the frozen v1 bar** is the whole point.

## Guarantees, verified (not asserted)

- The no-manufactured-dissent guard is **mutation-tested**: neuter it and the suite goes red.
- Its behavior is confirmed by **two independent computing paths** that share no logic and
  agree across the entire record space (`asymptote/verify/oracle.py`).
- The guard is **calibrated** on known-answer cases before it is trusted (Euler's Instrument
  rule) — a green over an empty subject is a lie in a lab coat.

See [`VERIFICATION.md`](VERIFICATION.md) for the labeled evidence ledger, and
[`PHILOSOPHY.md`](PHILOSOPHY.md) for the loyal-opposition idea and its roots.

## License

MIT.
