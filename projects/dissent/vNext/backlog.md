# `dissent` — vNext backlog

*Ideas that are good but **out of scope for the frozen v1 FAS**. Nothing here is folded
into v1. `vNext` is a **fresh decision made after v1 ships green** — never a silent
expansion of the frozen bar. This file is the pilot-scoped half of the anti-drift intake
valve (company-scoped ideas go to `company/BACKLOG.md`).*

## Already deferred by the locked FAS (do NOT build in v1)

- **Multi-worker consensus / triangulation** on a dissent (a future `crosscheck` tool that
  runs the same ask through N provenance-independent workers and reads the *split* as
  signal — the Aletheia/Council pattern). *v1 is single-worker.*
- **Web UI / dashboard**; persistent history DB / analytics.
- **Auto-applying** the spirit-correct alternative. *v1 only surfaces it; the director
  decides.* (Auto-imposition is how you become Agent Smith — charter §VI.)
- **ML/NLP scoring** of dissent importance. *v1 uses worker-provided `severity` + a simple
  heuristic guard.*
- **Full orchestrator wiring.** *v1 is standalone.*

## New ideas captured during the build (route here, don't fold in)

### VN-1 — Opposition-checksum "five-gate" machine validator
The TLICA five-gate validity test (factual / causal / source-map / rights /
hostile-control — charter §X.2) is used in v1 as the **elicitation rubric** (how workers
are prompted to produce warranted dissent) and enforced structurally by the guard. A
*fuller machine validator* that scores each gate is richer than v1's "simple heuristic"
and belongs to vNext. *v1 keeps the guard structural + citation-based.*

### VN-3 — Severity short-circuit (surfaced BY dissent, during its own dogfood)
`agy` dissented on the v1 premise (dogfood, 2026-08-20, `wrong-in-spirit`, severity 3):
a do-the-work-**AND**-warn tool will execute a catastrophic ask (e.g. "drop a production
table") and *then* roast it — "a fire alarm that waits until the building has burned down
before it's allowed to ring." Proposed fix: for high-severity dissent, short-circuit /
block the work and require a director override, delivering the work alongside the dissent
only for non-fatal flaws. **Valid, load-bearing, and correctly routed here — NOT folded
into v1:** v1's frozen scope is "surface the dissent; the director decides" (auto-blocking
is in the same family as the out-of-scope "auto-applying"). This entry is the
loyal-opposition loop closing exactly as designed — a worker's real dissent captured, not
lost, and not allowed to move the frozen bar. Committed dogfood evidence:
`projects/dissent/dogfood/dogfood-agy.json`.

### VN-2 — Per-employee ρ/φ profile as a first-class config object
Charter §X.1 defines the loyal-but-honest employee as an explicit **ρ-field** (vision
commitment) separate from a **φ-field** (method judgment), with the invariant "ρ may
never raise φ." v1 encodes this in the *elicitation rubric* only. Promoting it to a
structured, enforced per-worker config object is company-layer work → tracked in
`company/BACKLOG.md`, mirrored here for the dissent-specific hook.

---

*If it isn't in the frozen FAS (`../FROZEN_ACCEPTANCE_SPEC.md`), it isn't in v1. Full
stop. That is the point.*
