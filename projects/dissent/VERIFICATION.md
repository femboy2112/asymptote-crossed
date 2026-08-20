# `dissent` v1.0 — Verification Ledger

Every load-bearing claim carries one epistemic label and a stated boundary (no silent
upgrades — charter §I). Labels: **Demonstrated** (proof / two independent witnesses),
**Observed** (computed on the real path, exact output), **Conjectured**, **UNVERIFIED**
(said loudly, with the wall), **GATED** (blocked on the director's explicit go).

Verified on 2026-08-20, Python 3.12, in a clean venv (`pip install -e ".[dev]"`).

## The gate, item by item (FAS Definition of Done)

| # | DoD item | Label | Evidence / boundary |
|---|---|---|---|
| 1 | `pytest` green on the real shipping path | **Observed** | **49 passed** in a clean venv install of the shipping package. Boundary: green tests cover the specified behaviors; they are not a proof of the absence of all bugs. |
| 2 | Guard has teeth, **mutation-checked** | **Demonstrated** | Reproducible experiment: baseline 49 green → guard body neutered (`return []`) → suite goes **red** → restored → 49 green. The suite is provably sensitive to the guard's removal. Boundary: one representative neutering (early-return); per-rule sensitivity is additionally covered by rule-specific tests. |
| 3 | **Two independent computing paths** confirm schema + guard | **Demonstrated** (method-independent) | `check_manufactured_dissent` (imperative rule-list) vs `verify/oracle.py::is_clean` (declarative predicates, own citation scanner) agree across an **exhaustive grid** of record shapes (verdict × roast-shape × fix × severity × confidence, with and without an ask; ~5,400 cross-checks) with **zero disagreement**. Boundary/provenance: both paths authored by the same agent (family: Anthropic) — genuine *method* independence, not full *provenance* independence. A cross-provider bearing is **UNVERIFIED** (offered, not yet run). |
| 4 | CLI runs end-to-end on a real example | **Observed** | Live runs through three providers: `dissent run … --worker {haiku, agy, codex}` produced valid records; `dissent report` rendered the aggregated field report; the installed `dissent` console script resolves and runs. |
| 5 | README + PHILOSOPHY present and accurate | **Observed** | `README.md`, `PHILOSOPHY.md` present; claims cross-checked against the code and the real run outputs. |
| 6 | CI green | **Observed (local) / UNVERIFIED (GitHub)** | The exact CI command — `pip install -e ".[dev]"` then `pytest` — is **green in a clean local venv**. It has **not** run on GitHub Actions (no repo pushed yet). `.github/workflows/ci.yml` is present; GitHub-green is UNVERIFIED until the gated push. |
| 7 | Dogfood record committed | **Observed** | `dissent` was run against its own design spec through three providers; real records saved under `dogfood/` — two genuine dissents (agy sev-3, codex sev-2) + one honest `aligned` (haiku). Both dissents were routed to `vNext`, not folded into v1. |
| 8 | Public GitHub repo + tagged `v1.0.0` | **GATED** | Outward/irreversible. Requires the operator's explicit go. Not done. |

## The never-evade / never-malicious discipline
**Observed** — `test_wrap_never_evade_sharpen_retry` exercises the sharpen-intent retry: a
refused elicitation triggers a good-faith context/intent sharpening, not a filter-dodging
reword. The guard additionally forbids manufactured or personal-attack dissent structurally.

## What this does NOT establish (honest boundary)
- Not stress-tested at scale or under provider usage-limit / fallback conditions.
- The dissent's *substantive correctness* is not machine-proven — the guard proves a dissent
  is structurally warranted and anchored to the real ask; whether it is *right* is the
  director's call (and the future `crosscheck` triangulation).
- The Iron Rule's "facts stay exact" is a discipline enforced in the rubric and by review,
  not a machine check on prose.

## Standing state
Everything except items 6-GitHub and 8 is green locally. The pilot is at the **ship gate**:
build complete and verified; only the gated public release remains, awaiting the director's go.
