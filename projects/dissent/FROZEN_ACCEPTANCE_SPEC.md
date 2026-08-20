# `dissent` v1.0 — Frozen Acceptance Spec — **LOCKED 2026-08-20**

> LOCKED. This file is read-only. Any new idea → `vNext/backlog.md`, never folded into v1.
> The bar does not move; we ship v1, then vNext is a *new* decision. Pilot for Asymptote.
> Working name `dissent` (rename is cosmetic, not a scope change).

## Mission (frozen)
A tool + protocol that makes an AI-agent worker deliver work **as specified** AND — *only when
it genuinely sees a materially better, spirit-aligned path* — a blunt, lossless, funny **dissent
addendum** (the roast + the spirit-correct alternative) that flows **up** to the director
uncompressed. Do-the-job **and** tell-the-truth. Never manufacture dissent; never silently
assimilate a bad ask; never silently sabotage. The loyal opposition, as a company organ.

This is the anti-company analysis made executable: *"bad news must flow up, uncompressed"* + *"reward early
warning, distinguish a boundary from insubordination."*

## In scope — v1 (ALL must be DONE for the gate to go green)
1. **Dissent record schema** — `{task_id, adherence: full|partial|blocked, verdict: aligned|suboptimal|wrong-in-spirit, roast: <lossless prose, may be empty>, spirit_correct: <alternative or null>, severity: 0-3, confidence}`. JSON-serializable + a human/roast prose rendering.
2. **The wrapper** — wraps a worker call: run the asked task, then elicit the dissent addendum under a fixed rubric; return `{work_result, dissent_record}`.
3. **No-manufactured-dissent guard** — if `verdict == aligned`, `roast` and `spirit_correct` MUST be empty/null; a non-empty `roast` MUST cite a specific, concrete defect in the ask. Enforced by schema + an explicit check, **mutation-tested** (a test that FAILS if the guard is removed).
4. **Field report** — aggregate N dissent records into a ranked, **uncompressed** prose report to the director, ordered by `severity` (load-bearing dissent first), roast intact.
5. **Adherence record** — capture whether delivered work matches the spec, so "I did exactly what you asked AND I think it's wrong" is fully legible (adherence and dissent are orthogonal axes).
6. **CLI** — `dissent run "<task>" --worker <agy|codex|openclaw|haiku>` → prints work + dissent; `dissent report <dir>` → the aggregated field report.
7. **Tests** — golden fixtures (ask → expected dissent shape); the no-manufactured-dissent guard test; schema validation; adherence recording. Real `pytest` green on the shipping path.
8. **Docs** — README (what / why / ethos + usage) + a short PHILOSOPHY note tying it to the loyal-opposition / Ethical-Quiet-Quitting idea.
9. **Packaging + CI** — installable (`pyproject.toml`); CI runs the gate green.
10. **Dogfood proof** — `dissent` was used ≥once during its own build to critique its own spec, and that real dissent record is committed to the repo as evidence.

## Explicitly OUT of scope — v1 (→ `vNext/backlog.md`, NOT folded in)
- Multi-worker *consensus/triangulation* on the dissent (a future `crosscheck` tool).
- Web UI / dashboard; persistent history DB / analytics.
- **Auto-applying** the spirit-correct alternative — v1 only *surfaces* it; the director decides.
- ML/NLP scoring of dissent importance — v1 uses worker-provided `severity` + a simple heuristic.
- Wiring into a full orchestrator — v1 is standalone; harness integration is a later project.

## Definition of Done (the hard-locked gate — every item must hold)
- [ ] `pytest` green on the real shipping path (not a proxy).
- [ ] No-manufactured-dissent guard has **teeth**: a test fails if a roast is emitted for an `aligned` verdict, and fails if the guard code is removed (mutation-checked).
- [ ] **Two independent computing paths** confirm the schema + guard behavior — the worker's say-so is NOT the gate.
- [ ] CLI runs end-to-end on a real example.
- [ ] README + PHILOSOPHY note present and accurate.
- [ ] CI green.
- [ ] Dogfood record committed.
- [ ] **[GATED to the operator]** public GitHub repo (`femboy2112`) + tagged `v1.0.0` release. (Outward/irreversible — requires explicit go.)

## Ship target
Public GitHub (`femboy2112`) + tagged `v1.0.0`. PyPI optional (gated separately).
