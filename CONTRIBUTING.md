# Contributing to Asymptote

The whole point of this shop is that it respects reality. So the bar for a change isn't "it
works on my machine" — it's "the verification survives, and I can show you it's non-vacuous."
Contributions are welcome; they just have to clear the same bar the code already holds itself
to.

## Run the gate

```bash
pip install -e ".[dev]"
pytest
```

Green across Python 3.10–3.12 is required (CI enforces it). The library and its tests need no
third-party dependencies — keep it that way unless there's a load-bearing reason not to.

## The rules that make a change acceptable

1. **A guard change must stay non-vacuous.** Integrity guards (the no-manufactured-dissent
   guard, the no-manufactured-chatter guard) are *mutation-tested*: a test neuters the guard on
   purpose and asserts the suite goes red. If you change a guard, the mutation check must still
   have teeth, and any new rule needs a test that trips *exactly* that rule.

2. **Two computing paths must agree.** Behavior that has an independent oracle
   (`asymptote/verify/`) must keep both paths in agreement across the exhaustive grid. A
   divergence is a finding — fix the bug, don't widen the tolerance to hide it. The two paths
   must each *compute*; a second path that transcribes the first proves nothing.

3. **Claims are labeled, not asserted.** Say what you actually verified and where the boundary
   is. "It passed" is never proof "it's sound." Don't upgrade a claim's confidence silently.

4. **Prose is high-bandwidth, and it bends no fact.** Comments, commit messages, and dissents
   are allowed — encouraged — to be blunt, vivid, and funny, because that's an efficient
   encoding of what matters. But it's only that if it amplifies something real and distorts
   nothing. Machine-parsed tokens (commit prefixes like `fix:`/`feat:`, `Fixes #123`, JSON,
   identifiers) stay exact and literal. Contempt attaches to the *idea*, never a person.

5. **New scope goes to the backlog, not into a frozen bar.** A shipped, frozen spec doesn't
   quietly absorb new ideas mid-flight. Good ideas are captured (`company/BACKLOG.md`,
   `projects/<pilot>/vNext/`) and decided as a fresh commitment — the finish line doesn't walk
   away.

## Commits

- Conventional-ish prefixes (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`) — these are parsed,
  so keep them exact.
- The message body should compress *why*: the load-bearing truth, vividly, with every fact and
  token exact. A commit read a year later by someone with no context is the whole audience.

## Reporting a problem

A bug report with a concrete repro and expected-vs-actual is worth ten "it doesn't work"s.
Paste the input, the observed output, and what you expected.
