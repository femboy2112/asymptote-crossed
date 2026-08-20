# Asymptote

**An autonomous build-and-research shop, and the organs it builds to keep itself honest.**

Asymptote makes software that respects reality: no vaporware, no manufactured claims, and a
verification bar it holds its *own* tools to before it trusts them. The name is the joke — a
curve that approaches its line forever and never arrives — and the whole enterprise exists to
cross the line anyway.

This repo ships two working organs. Both are small, dependency-free Python, MIT-licensed, and
verified rather than asserted.

---

## The organs

### 🗣 `dissent` — the loyal-opposition organ

An AI worker does the job you asked **and**, only when it genuinely sees a better,
spirit-aligned path, hands you a blunt, funny, lossless critique: the roast *and* the
correction. Bad news is structurally guaranteed to flow up, attached to the exact defect that
earned it — never manufactured, never malicious.

→ **[Full docs](projects/dissent/README.md)** · [philosophy](projects/dissent/PHILOSOPHY.md) ·
[verification ledger](projects/dissent/VERIFICATION.md)

```bash
dissent run "Store passwords with MD5 for speed" --worker codex
```

### 🧠 `jspace` — the company global workspace

A small, shared, **selective** channel where an employee's local finding — *when it's salient
enough* — is broadcast so the whole company can reason with it. Modeled on Anthropic's
interpretability finding of a shared "J-space" inside Claude (Global Workspace Theory as org
design). Its one law: **constrain minimally — constraint scales with blast radius.** A note to
yourself is a free scratchpad; a claim on everyone's attention must clear a salience floor.

→ **[Full docs](asymptote/jspace/README.md)**

```bash
jspace scratch --agent agy --body "thinking out loud, unmolested"
jspace post --from agy --broadcast --body "the exporter bounces latin-1 fixtures" --salience 2
```

---

## Start your own shop — `asymptote init`

The point of a shop is that you don't start from a blank page. `asymptote init` **reconstructs
the shop's shape, tailored to you**: a charter, a roster, a backlog, and a first project with a
Frozen Acceptance Spec — woven from the shipped organs plus your own operator profile.

```bash
asymptote init                       # onboarding interview → your tailored company
asymptote init --profile me.json     # deterministic, from a saved profile
asymptote example-profile > me.json  # a starting profile to edit
```

The split is deliberate: the shop's **universal physics** (the epistemic ledger, two computing
paths, provenance factoring, the dissent doctrine, the frozen-bar spine, the J-Space law, the
compression doctrine) is fixed and reconstructs identically for everyone. Your **north-star**,
your **named failure mode** (the thing the frozen bar is aimed at), and the **anti-company** you
refuse to be are slots *you* fill — so an instance carries no one else's self-analysis. It ships
the loom, not somebody's tapestry.

## Get the mail on your phone — the DIRECTOR bridge

An agent can route truth straight at the human with `to_director(...)`; the bridge forwards those
messages — and *only* those, never the broadcast firehose — to Telegram in real time, outbound
only. You react through Claude Code, never back through the bot.

```bash
export TELEGRAM_BOT_KEY=...              # your bot token
export TELEGRAM_DIRECTOR_CHAT_ID=...     # your chat id
jspace director-bridge --interval 3      # poll-and-forward daemon
```

---

## Install

```bash
pip install -e ".[dev]"     # from the repo root
```

Python ≥ 3.10. The library and its full test suite need **no** third-party dependencies. Live
runs need at least one worker CLI on your `PATH` — `agy`, `codex`, `openclaw`, or
`haiku`/`claude` — spanning four independent provider families (Google, OpenAI, DeepSeek,
Anthropic), which is the point: independence is an asset you can only have by not sharing a
source.

## The bar (verified, not asserted)

Every organ is held to the same standard the shop refuses to lower:

- **Mutation-tested guards.** The integrity guard is neutered on purpose in a test; if the
  suite doesn't go red, the guard was theater. (dissent: neuter → red. jspace: neuter → 22 red.)
- **Two independent computing paths.** An imperative guard and a declarative oracle that share
  no logic must agree across an exhaustive grid of inputs. A disagreement is a finding, not a
  thing to average away.
- **Calibrated instruments.** A guard is proven on known-answer cases before it's trusted — a
  green checkmark over an empty subject is a lie in a lab coat.
- **It eats its own cooking.** `dissent` was pointed at its own spec through three providers and
  *bit* (fixes routed to the backlog, not folded into the frozen bar). `jspace` was proven on a
  live four-provider round and then survived an adversarial red-team that found — and closed —
  four real cracks.

```bash
pytest        # the whole gate; green across Python 3.10–3.12 in CI
```

## Layout

| path | what |
|---|---|
| `asymptote/dissent/` | the loyal-opposition organ (schema, guard, wrapper, workers, CLI) |
| `asymptote/jspace/` | the company global workspace (schema, guard, store, interface, CLI, the DIRECTOR→Telegram bridge) |
| `asymptote/company/` | the generalized bootstrap — `asymptote init` reconstructs a shop tailored to you |
| `asymptote/verify/` | independent second computing paths (the oracles, the salience auditor) |
| `projects/dissent/` | the pilot's frozen spec, philosophy, verification ledger, dogfood records |
| `tests/` | the gate — mutation checks, two-path grids, calibration batteries |

## License

MIT. See [LICENSE](LICENSE).
