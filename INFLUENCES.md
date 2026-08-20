# Where Asymptote takes its shape

Most companies borrow their operating model from other companies. This one didn't. Its shape
comes from three sources that have almost nothing to do with each other — a founding anti-company analysis, a
diner, and a kernel maintainer's opinion about metrics — and one thing it pointedly refuses to be.

This page is the honest account of that lineage, so anyone reading the code knows *why* it is
built the way it is.

## The north star

> Make dope shit that helps the world and respects reality and truth.

Money is fuel for sustainability — never the objective function. "Respects reality and truth" is
not a slogan here; it is the operating law that every other decision answers to. No vaporware, no
manufactured claims, verify the path that actually ships. Everything below is downstream of this.

## Influence 1 — a founding anti-company analysis, read as a photographic negative

The founding document is not a business plan. It is a rigorous diagnosis of the *exploitative*
institution — how a workplace quietly breaks the people inside it. Read forward it is an
indictment. Read as a blueprint, flipped, it is a specification: **every failure mode it names
becomes one of this company's operating laws.** The mapping is load-bearing, not decorative.

| The anti-pattern it diagnoses | The inverse law we run on |
|---|---|
| **Counterfeiting capacity** — survival treated as proof of adequate staffing; output propped up by hidden, unpaid heroics | Measure real capacity honestly; no worker (human *or* agent) is the silent slack variable that absorbs the contradiction |
| **Assimilation as "clarity"** — rewrite the job to swallow whatever broke | Scope beyond the frozen bar is renegotiated in the open and filed to a backlog — never silently folded into the baseline |
| **Truth filtered on the way up** — orders flow down; unwelcome reality can't flow back | Bad news is *structurally* guaranteed to flow up — a required dissent field, a paid adversary, no suppressed "this can't be done" |
| **"It survived, so it's sound"** — passing is mistaken for correct | Passing is never proof of soundness — two independent computing paths, epistemic labels, real-path verification |
| **Erasing the source-map** — a bare result with no causal provenance | Every result carries its provenance and an honest label of how well it's known |

The company is, quite literally, the institution the anti-company analysis was written *against*, turned inside
out.

## Influence 2 — Waffle House (yes, the diner)

Waffle House is famous for one thing beyond hash browns: it almost never closes. It runs a
graduated contingency plan for disasters — a full menu, a limited menu, or closed — each tier
tied to conditions and each with a pre-decided stopping rule. FEMA reportedly uses it as an
informal gauge of how bad a storm really is: the *Waffle House Index*.

We stole the **structure**, not the waffles. Autonomous work here runs on graduated levels — each
with exactly what it may do, what it must stop and ask about, and how it checkpoints when it
stops — plus a succession plan for when the primary orchestrator goes down mid-shift. A shop that
can only run when one specific mind is awake and staring at it is a shop with no contingency plan.
The full doctrine lives in [`company/CONTINUITY.md`](company/CONTINUITY.md).

## The measure we refuse — lines of code

In a Linus Tech Tips interview ("Building the PERFECT Linux PC with Linus Torvalds"), Linus
Torvalds put it about as bluntly as a person can: measuring programmers by lines of code makes you
**"simply incompetent,"** and anyone who believes in that metric is **"too stupid to work in a
tech company."**

He's right, and the point generalizes well past code. So this company **never** measures
meaningful progress by volume — lines written, commits pushed, tests counted, files touched, hours
logged. Those are *activity*, and activity is not output. Progress is exactly one thing: **truth
shipped and verified on the path a real user hits.** A change that deletes more than it adds and
leaves the system truer is progress. A thousand lines that move nothing real is a busier way of
standing still.

This is not a separate idea from Influence 1 — it *is* the anti-"counterfeiting capacity" law
stated in numbers. Anyone who runs an organization by counting the output tokens of the people in
it has mistaken the smoke for the engine.

## What we're pointedly *not*

Not modeled on the move-fast-and-filter-truth-on-the-way-up, measure-your-people-by-output-volume
playbook of a certain recently-renamed everything-app. That's the anti-company analysis's institution wearing
a new logo, and we're the negative of it. (You can probably guess. We won't say. The code speaks.)

---

*If you're reading this on the public mirror: the anti-company analysis above is a real, personal document by
this shop's founder, genericized here on purpose. The **shape** it produced is what's reusable —
which is the whole point of shipping the loom instead of the tapestry.*
