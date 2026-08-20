# The Continuity & Autonomy Doctrine

*Codename: the Waffle House doctrine. Influence and rationale: [`INFLUENCES.md`](../INFLUENCES.md).*

Waffle House is famous for almost never closing. It survives disasters because it decided, *in
advance and in writing*, exactly how it degrades: full menu → limited menu (no power for the
grill, so no waffles, but you can still get eggs) → closed. Each tier is tied to conditions and
each has a pre-decided stopping rule, so the decision is never improvised at 3 a.m. in a storm.
FEMA reportedly reads the tiers backward as a severity gauge — the *Waffle House Index*.

A one-mind shop has the opposite of that. It runs only while one specific orchestrator is awake
and staring at it, and when that mind hits a wall the whole company stops with no plan for who
holds the line. **This doctrine is the contingency plan.** It answers three questions the shop
could not previously answer:

1. **How much is the company allowed to do on its own, and where must it stop?** → the ladder.
2. **How do we run it across a work shift without a human in the loop the whole time?** → the switch.
3. **If the primary orchestrator goes down mid-shift, who takes over, and with what authority?** → succession.

---

## 1. The autonomy ladder (the graduated "menu")

Five levels. Each names exactly what it **may** do on its own, what it must **gate** (stop and ask
the director), and how it **checkpoints** when it stops. Higher levels are supersets — L2 can do
everything L1 can. The level is a ceiling on blast radius, and it is the direct expression of the
charter's one law: **constraint scales with blast radius** (`INTELLIGENCE_CHARTER.md` §XI).

| Level | Name | May do autonomously | Must gate (stop + ask) |
|---|---|---|---|
| **L0** | **CLOSED** | Nothing. Every action waits for the director. This is the default and the resting state. | Everything. |
| **L1** | **GREEN — assist** | Read-only and scratch work: research, reading the tree, drafting, backlog grooming, analysis, idle-time orthogonal R&D (CB-1) in a scratch dir. Emits findings to J-Space. | Any write to the live tree; any commit; any decision with more than one defensible answer. |
| **L2** | **YELLOW — build** | Everything in L1, plus bounded builds against a **frozen** spec: edits in a worktree, running the suite, commits to a working branch. Convenes workers on well-scoped jobs. | `git push`, tags, releases; any scope expansion past the frozen FAS (→ backlog, never folded in); any architectural fork; the ship gate. |
| **L3** | **ORANGE — ship-prep** | Everything in L2, plus *staging* a release: a tag candidate, a changelog, a curated public export — assembled and parked. | The actual push / publish / deploy. Always. A per-item roll-call is assembled and left for the director. |
| **L4** | **RED — never autonomous** | — | **There is no L4 for a machine.** Push, publish, deploy, delete, migrate, spend, or anything irreversible/outward is *always* the director's own act. This is the floor the ladder is built on, not a level you can arm. |

**The RED floor is the load-bearing invariant.** No switch, no time window, no succession, and no
"the shop earned trust" ever authorizes an autonomous irreversible or outward act. The ladder
loosens how much *reversible, in-house* work runs unattended; it never touches the outward line.

### Stopping points and how a stop is handled

A level defines not just a ceiling but the **triggers that force a halt**, and the *method* of
halting (so a stop is a clean checkpoint, never a dropped thread):

- **Gate trigger** — the work reached something above the armed level (an architectural fork, a
  push, an ambiguous decision). *Method:* checkpoint state, write a J-Space DIRECTOR message
  describing the fork and the options, halt that thread, continue other in-scope work.
- **Budget trigger** — a token / wall-clock / job-count cap for the shift is hit. *Method:*
  finish the current bounded step, checkpoint, report the budget stop, drop to L0.
- **Repeated-failure trigger** — N consecutive worker failures on the same job (silence counts as
  failure; a dead-man timer fires). *Method:* stop retrying, stage a revert if the tree was
  touched, report the wall hit, drop to L0. Never grind a failing loop unattended.
- **Window trigger** — the shift's time window closed. *Method:* checkpoint, post an
  end-of-shift DIRECTOR report, drop to L0 until re-armed.
- **Director-interrupt** — the director pings. *Method:* the director always outranks the armed
  state; the shop yields immediately.

---

## 2. The switch (running a shift)

The switch **arms** a level for a **window** — e.g. "run at L2 from 09:00 to 17:30 on weekdays."
It is a small declarative state (a config the shop reads), plus stop-conditions and an on-stop
behavior. Conceptually:

```
autonomy:
  level:  L2                 # the ceiling armed for the shift (never L4 — that rung doesn't exist for the machine)
  window: { start: "09:00", end: "17:30", tz: "...", days: [Mon..Fri] }
  budget: { tokens: ..., jobs: ..., wallclock: "8h" }   # any hit → stop trigger
  on_stop: checkpoint + DIRECTOR report + drop to L0
```

**The honest boundary — stated loudly, because pretending otherwise would be the exact vaporware
this shop refuses.** The orchestrator is not a persistent daemon that "stays running" for 8.5
hours on its own. The switch is real in exactly one of two honest shapes, and which one we build
is the director's call (see the open dials at the bottom):

- **(A) Armed run-book.** The switch sets durable state. Whenever a session is live inside the
  window, the shop reads the armed level and operates at it *without re-asking per action* —
  and outside the window, or disarmed, it falls back to full gating (L0). The autonomy is real;
  the "continuous presence" is not claimed.
- **(B) Scheduled heartbeat.** The switch also schedules real wake-ups across the window. Each
  tick is a *bounded unit of work*: check window+level, pull the next backlog item, dispatch one
  bounded worker job under the gate, verify, checkpoint, report. This is genuinely closer to
  "runs itself across the shift" — within the honest limit that it is a sequence of bounded
  ticks, not a continuously-attending mind, and every tick still obeys the ladder and the RED floor.

Either shape enforces the *same* ladder. (B) is (A) plus a clock that pokes it.

---

## 3. Succession — the outage plan

*"If the primary orchestrator runs out and can't orchestrate, who takes over?"* This is the
fallback ladder applied to **orchestration itself**, not just to labor.

**Succession order** (a config, `succession: [primary, deputy, reserve]`), e.g.
Claude (primary) → codex (deputy) → agy (reserve). And a fourth, always-valid option:
**halt-and-hold** — no deputy drives; the shop checkpoints and waits, and the director is notified.

**The one law of succession — it may only ever LOWER autonomy, never raise it.** A deputy that
picks up mid-shift inherits a *capped* authority — at least one rung below what the primary was
armed at (primary L2 → deputy runs at L1). A backup driver drives slower, not faster. This is not
an arbitrary caution; it is the charter's TLICA invariant **"ρ may never raise φ"**
(`INTELLIGENCE_CHARTER.md` §X) applied to delegated authority: inheriting the *commitment* to keep
the shift going must never inflate the *judgment* of what one is allowed to do unsupervised. A
successor **executes the frozen plan; it does not re-plan, re-scope, or re-decide** — anything
that needs a new decision is exactly what it must gate up to the director.

**Handoff state (what must be durable for a successor to pick up).** A successor trusts the
*filesystem*, never a departed mind's word (the charter's "reconcile against ground truth"
discipline). The durable handoff is: the frozen FAS, the backlog, the ledger, the armed autonomy
config, and a checkpoint of in-flight work (which worktrees, which jobs, which high-water-marks).
A successor reconciles these against the actual tree before acting on any belief about "what was
in progress."

**Why a different model family is safe here — and where it isn't.** A deputy from another provider
family is a *feature* for truth-seeking (independent bearing, §III) but a *risk* for unattended
authority (it did not make the original plan). The doctrine resolves this by role: a successor's
job is **continuity of execution at reduced authority**, never independent judgment. The judgment
stayed with the primary and the frozen plan; the deputy just keeps the reversible, in-scope work
moving until the primary is back or the director rules.

---

## 4. What this is and is not (the honest ledger)

- **Is, and is now BUILT:** the gate. `asymptote/company/autonomy.py` holds the L0–L3 ladder, the
  window logic, the `permits(cfg, action, now)` gate every autonomous step calls, the
  succession-only-lowers `degrade_for_succession`, and a JSON config. Driven by the
  `asymptote autonomy arm | disarm | status | check` CLI. **24 tests, mutation-checked** (neuter
  the gate → the RED-floor, fail-closed, ladder, and vacuity tests all go red). The RED floor is
  refused *first* in `permits`, before level or window, so no configuration can raise it.
- **Is not built yet — and not faked:** the *scheduled heartbeat firing*. The pure per-tick
  decision (`gate_next`) exists; what remains is wiring a real scheduler (a ScheduleWakeup / cron
  launcher, like `~/tgbot/run_director_bridge.sh`) to fire a bounded tick across the window. Until
  that lands, the switch is the **armed run-book** shape (A): live sessions inside the window
  operate at the armed level; nothing pokes itself.
- **Never claims** continuous unattended presence, or that a machine may cross the outward line.

## 5. The director's dials (set 2026-08-20)

1. **Switch shape:** **run-book + scheduled heartbeat (B).** The run-book + gate are built; the
   heartbeat scheduler is the remaining wiring (above).
2. **Succession:** **codex → agy → halt-and-hold.** codex deputizes one rung down; agy is reserve;
   if both are unavailable the shop checkpoints, posts an outage report to the director, and waits.
3. **Default armed level:** **L2 (build).** Per-project dial; L1 to earn trust first, L3 for a
   ship-prep shift.

The RED floor and the succession-only-lowers law are **not** dials. They hold regardless — and the
tests prove they cannot be configured away.
