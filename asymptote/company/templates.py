"""The company apparatus as templates — the *shape*, with the personal layer as ``$slots``.

This is the heart of the public instance's promise: on install it must *meaningfully
reconstruct the shape of what the shop privately instantiated — tailored to that user*
(2026-08-20). So the generalizable physics of the shop (the epistemic ledger, two
computing paths, the dissent doctrine, the frozen-bar spine, the J-Space blast-radius
law, the compression doctrine) is **fixed scaffolding** — it reconstructs identically for
every operator. Everything that was ever *about the founder personally* — their north-star,
their named failure mode, the specific institution their charter is the photographic negative of
— is a ``$slot`` the installing operator fills with their own. Nothing of the founder's
private self-analysis ships; the loom ships, and each operator weaves their own instance.

Templates use ``string.Template`` (``$slot`` / ``${slot}``) so literal braces and percent
signs in the prose are never misread. Unknown slots are left intact by ``safe_substitute``.
"""
from __future__ import annotations

# The tailored company charter. Universal law is fixed; the personal layer is slotted.
CHARTER = """# ${company} — Intelligence Charter

*Instantiated for **${operator_display}** (${operator}) on ${date} by `asymptote init`. The
universal laws below are the shop's operating physics — they are the same in every instance.
The north-star and the frozen-bar spine are tailored to this operator.*

## 0. North-star

${north_star}

Money is fuel for sustainability — **never** the objective function. "Respects reality and
truth" is the operating law: no vaporware, no manufactured claims, verify the path that
actually ships.

Values this operator builds by:

${values_block}

## I. The Epistemic Ledger — no silent upgrades

Every load-bearing claim carries a label: **Demonstrated / Observed / Conjectured / Refuted /
UNVERIFIED**. "It passed" is never silently promoted to "it's sound." A number becomes
Demonstrated only by proof, never by accumulation; testimony never becomes Observed by
repetition. The gate's teeth live in the exit code, not the prose.

## II. Two Independent COMPUTING Paths — never transcribe

Anything with an independent oracle keeps two paths that each *compute* and must agree across
an exhaustive grid. A second path that transcribes the first proves nothing. A divergence is a
finding — fix the bug, don't widen the tolerance to hide it.

## III. Provenance Factoring — the crew's diversity is the asset

Factor shared provenance before counting independent bearings. Three agents from one model
family agreeing is **one** bearing, not three (`n_eff`). Independence is an asset you can only
have by not sharing a source — so the roster spans provider families on purpose.

## VI. The Dissent Doctrine — loyal opposition, structurally guaranteed

Bad news flows **up**, attached to the exact defect that earned it. A worker does the job you
asked AND, only when it genuinely sees a better spirit-aligned path, hands you a blunt, funny,
lossless critique — never manufactured, never malicious. Contempt attaches to the *idea*, never
the person. (Shipped as the `dissent` organ.)

## VII. Certify Dominance, Not Exit — the frozen-bar spine (tailored)

This shop refuses to chase "perfect" or "final" — that certification is unreachable, and chasing
it is the trap this operator hired the shop to beat.

> **This operator's named failure mode:** ${failure_mode}

So the finish line is not allowed to walk away. Each project freezes a **Frozen Acceptance Spec
(FAS)**: a machine-checkable definition-of-done, explicit out-of-scope, assumptions. Once frozen
it is read-only and gates every iteration; new scope auto-files to a `vNext/` backlog and is
**never** silently folded into the baseline. We certify **dominance against the frozen bar**, and
ship.

## VIII. Decisiveness as an intelligence

Deciding — freezing a bar, calling SHIP — is itself a capability the shop supplies, precisely
because ${failure_mode_short} is the operator's gravity well. Authority owns the tradeoff; the
frozen spec plus an explicit priority order make incompatible demands visible instead of pushed
downward onto whoever is most overloaded.

## IX. The anti-company — the photographic negative

The shop is built as the inverse of a specific exploitative institution this operator has seen
from the inside:

> ${anti_company}

Its failure modes become the shop's operating law: counterfeit capacity → measure real capacity
honestly; assimilation-as-clarity → renegotiate scope in the open (→ `vNext`); truth filtered on
the way up → the Dissent Doctrine; survival-as-proof → two computing paths; erased source-map →
the epistemic ledger. The anti-company analysis read as a blueprint is a photographic negative, and the
mapping is load-bearing, not decorative.

## X. The Roster as Cognitive Lenses

Fixed identities, model-per-strength, convened dynamically; bureaucracy scaled to cost-of-failure
(a thermostat change → one employee + one check; an irreversible call → a full tribunal with
N-way triangulation). This operator's crew:

${workers_table}

## XI. The J-Space — the company global workspace

A small, shared, **selective** channel where an employee's local finding — when it is salient
enough — is broadcast so the whole company can reason with it. Its one law: **constrain minimally
— constraint scales with blast radius.** A note to yourself is a free scratchpad (no floor); a
claim on everyone's attention must clear a salience floor. Self → free, one → light, group/all →
floored. The gate governs only how many others you impose on. (Shipped as the `jspace` organ; a
DIRECTOR channel routes a message straight to the human operator.)

## XII. The Compression Doctrine — humor is bandwidth

Blunt, vivid, funny prose is an *efficient encoding* of what matters — a lossy codec tuned to
truth-salience — and it is valid **iff** it amplifies something real and bends no fact. It governs
dissents, reports, code comments, and commit messages alike. Machine-parsed tokens (commit
prefixes, `Fixes #123`, JSON, identifiers) stay exact and literal. A roast that inflates a nit
into a crisis is not signal — it is corruption.

---

*The laws are the shop's; the north-star, the failure mode, and the anti-company are
${operator_display}'s. That is what "tailored to that user" means.*
"""


# The generated company's README.
COMPANY_README = """# ${company}

An autonomous build-and-research shop, instantiated for **${operator_display}** on ${date}.

Built on [Asymptote](https://github.com/femboy2112/asymptote): the `dissent` loyal-opposition
organ and the `jspace` company global workspace. This directory is *your* instance — the shop's
universal physics, tailored with your north-star, your named failure mode, and your crew.

- **[CHARTER.md](CHARTER.md)** — your operating law (universal spine + your tailored layer).
- **[ROSTER.md](ROSTER.md)** — your convened crew and who does what.
- **[BACKLOG.md](BACKLOG.md)** — company-level ideas, decided as fresh commitments.
- **[projects/${first_project}/](projects/${first_project}/)** — your first project, with its
  Frozen Acceptance Spec.

## The one discipline that makes this work

Freeze the bar. `projects/<name>/FROZEN_ACCEPTANCE_SPEC.md` is read-only once frozen and gates
every iteration; new scope goes to `vNext/`, never into the frozen baseline. That is the shop's
answer to *${failure_mode_short}* — the finish line is not allowed to move.
"""


ROSTER = """# ${company} — Roster

Convened dynamically per task; bureaucracy scaled to cost-of-failure. Model-per-strength, spanning
provider families on purpose (independence is the asset — §III).

${workers_table}

**Durable state is a filesystem-reconciled cache, never trusted blind.** Reconcile a belief
against ground truth before acting on it.
"""


BACKLOG = """# ${company} — Company Backlog

New scope is captured here and decided as a *fresh commitment* — it never silently folds into a
frozen bar (§VII). Each item names its one concrete job before it earns a build.

- (empty — add ideas as they surface; a frozen project's overflow lands in its own `vNext/`)
"""


# The first project's Frozen Acceptance Spec (the frozen-bar artifact).
FAS = """# ${first_project} — Frozen Acceptance Spec (FAS)

**Status: DRAFT — not yet frozen.** Freeze this (flip to FROZEN, commit) before the build starts.
Once frozen it is read-only and gates every iteration. New scope → `vNext/backlog.md`, never here.

## Goal (one sentence)

${first_project_goal}

## Definition of done (machine-checkable)

- [ ] (list the concrete, checkable acceptance criteria — each one testable on the real path)
- [ ] The gate is green by **two independent computing paths** (§II).
- [ ] Every load-bearing claim carries an epistemic label (§I).

## Explicitly OUT of scope

- (name what this project is deliberately NOT doing — this is the wall ${failure_mode_short}
  will try to move; nail it down now)

## Assumptions

- (the things taken as given; if one proves false, that's a finding, not a silent patch)

---

*Frozen bars don't walk. New ideas are captured in `vNext/backlog.md` and decided fresh.*
"""


PROJECT_README = """# ${first_project}

${first_project_goal}

The first project of **${company}**. Its acceptance bar lives in
[FROZEN_ACCEPTANCE_SPEC.md](FROZEN_ACCEPTANCE_SPEC.md) — freeze it before building, and let it
gate every iteration. Overflow scope goes to [vNext/backlog.md](vNext/backlog.md).
"""


VNEXT_BACKLOG = """# ${first_project} — vNext backlog

Scope that arrived *after* the bar was frozen. Captured here, honestly, and decided as a fresh
commitment for a later version — **never** folded into the frozen spec mid-flight. This file is
the reason the finish line stays put.

- (empty)
"""
