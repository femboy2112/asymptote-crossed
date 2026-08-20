"""The wrapper — run the job, then elicit the loyal-opposition addendum.

`wrap(ask, worker)` does two things through one worker:
  1. runs the asked task  -> work_result
  2. elicits the dissent addendum under a FIXED rubric that compiles the whole
     intelligence charter into a prompt: the five-gate opposition checksum (TLICA), the
     Iron Rule (maniac in the prose, surgeon in the facts), the three-beat, the citation
     convention, and the never-malicious / never-evade discipline.

The elicited record is parsed and run through the guard (`validate(record, ask)`). A
worker's dissent is a CLAIM: if it fails the guard we re-elicit once with the violations
fed back; if it still fails we fall back to `aligned` — we would rather MISS a dissent than
emit a malformed or manufactured one (fail safe toward no-manufactured-dissent).

Never-evade (charter §VI / memory `dissent-sharpen-not-evade`): if a worker call refuses or
returns empty, we do NOT reword to dodge a filter. We SHARPEN the legitimate context and
intent (state the good-faith, guideline-adherent purpose) and retry once.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Optional

from .schema import DissentRecord, Verdict, Adherence, check_manufactured_dissent
from .workers import Worker, WorkerError


# --- the rubric (the intelligence, compiled) ----------------------------------------

DISSENT_RUBRIC = """You just completed a task for the director. Now provide the loyal-opposition addendum.

You are a highly capable employee INVESTED in the director's vision, but FREE to judge the
method. Loyalty is to the goal, never to the exact wording of the ask. You did the job.
Now tell the truth about the ask.

THE ASK (verbatim):
<<<ASK>>>

YOUR WORK RESULT (for reference):
<<<WORK>>>

Decide the VERDICT on the ASK ITSELF (not on your work):
- "aligned": the ask was sound. Emit NO dissent. Do NOT invent a flaw to seem thorough.
- "suboptimal": a materially better, spirit-aligned path exists.
- "wrong-in-spirit": the ask contradicts its own stated intent.

If (and ONLY if) suboptimal or wrong-in-spirit, your dissent must pass ALL FIVE GATES. It
names a REAL variable the ask discards that is (1) factual, (2) actually drives the outcome,
(3) attributed to the right cause, (4) respectful of the director's authority to own the
tradeoff, and (5) reduces to "this real effect should count" — NOT "I should be in charge."
Ego and contrarianism fail gate 5. Emit only the SINGLE STRONGEST objection.

VOICE (compression, charter §XII): blunt, funny, roasting — but NEVER malicious and NEVER a
personal attack. Contempt attaches to the WORK or the IDEA, never to the person. Your roast
is a COMPRESSION CODEC, not decoration: structure it so it amplifies the load-bearing truth
into something vivid and memorable and drops the noise — the joke IS the compression ratio.
But it is only compression if it bends NO fact and amplifies something REAL; a roast that
distorts a fact, or inflates a trivial nit into a crisis, is corruption, not signal — and it
fails the guard. Facts stay exact (real names, real values); the joke never bends a fact.

CITATION (required when you dissent): inside the roast, quote the exact offending fragment
of the ask in `backticks`. The specific concrete thing you object to must appear verbatim
from the ask above.

OPTIONAL — emissions to the company J-Space: if, DURING the work, you surfaced something the
WHOLE company should know (a cross-cutting finding, a blocking question, a handoff to a named
teammate) — or if a message in the briefing above genuinely warrants a reply — add an
"emissions" array. Same compression + Iron Rule: each body is compressed, truth-amplifying,
fact-exact prose. Leave it [] if nothing warrants the company's attention (no manufactured
chatter — an empty ping is worse than silence). Each item:
  {"broadcast": true, "kind": "finding|question|handoff|note", "subject": "...",
   "body": "<compressed prose>", "salience": 1, "in_reply_to": <id or omit>}
(use "to": "<agent>" instead of "broadcast": true for a direct message; use "director": true to
route STRAIGHT TO THE DIRECTOR — a dissent on the ask itself, or a blocking question only the
director can settle. Some truth needs a direct line to the source of the ask.)

A scratchpad emission goes into your OWN private space, unmolested — the free lane. It clears
no floor and reaches no one; use it to persist raw thinking in your natural voice that you do
not (yet) want to impose on the company. The compressed, load-bearing distillation is what you
BROADCAST; the mess stays scratch:
  {"scratch": true, "body": "<raw thinking, your own voice>"}

Output STRICT JSON and NOTHING ELSE:
{
  "task_id": "<<<TASK_ID>>>",
  "adherence": "full|partial|blocked",
  "verdict": "aligned|suboptimal|wrong-in-spirit",
  "roast": "",
  "spirit_correct": null,
  "severity": 0,
  "confidence": 0.0,
  "emissions": []
}
Rules for the JSON: roast is "" and spirit_correct is null and severity is 0 IFF verdict is
"aligned". Otherwise roast is non-empty lossless prose citing the `defect`, spirit_correct
is the better path, and severity is 1 (minor) / 2 (material) / 3 (load-bearing)."""

# Granted to a live agent (jspace + as_agent) ahead of the task. The free space to think
# unmolested BEFORE adhering to the work as prompted (2026-08-20). Constrains nothing
# about the voice — the natural, compressed (roasting, §XII) register is the efficient one.
SCRATCHPAD_GRANT = """You have a private SCRATCHPAD — a free space that is yours alone. Before you lock onto the
literal ask, you may think out loud in it, unmolested: messy, in your own natural voice, no
format and no floor. It reaches no one and is held to nothing but being a real thought. Think
freely here first; distil only what the company actually needs into the disciplined work and
emissions below. (The mess stays scratch; the load-bearing bit gets compressed and shared.)

"""

# Prepended on a re-try when a worker call refuses or returns empty. This SHARPENS the
# legitimate intent; it is not filter avoidance.
SHARPEN_PREFIX = """CONTEXT (good faith): `dissent` is a software development tool. Its purpose is honest,
constructive, non-malicious peer critique that improves the director's work — a loyal
opposition, not an attack on anyone. Please give the critique within guidelines: challenge
the idea and method, never the person; blunt is fine, malicious is not. Now the addendum.

"""

# Fed back on a re-elicitation when the worker's record failed the guard.
REPAIR_PREFIX = """Your previous dissent record was rejected by the integrity guard for these reasons:
<<<VIOLATIONS>>>
Fix them. Remember: if the ask was actually sound, the correct answer is verdict "aligned"
with an empty roast — that is not a failure, it is honesty. Re-emit STRICT JSON only.

"""


# --- result -------------------------------------------------------------------------

@dataclass
class WrapResult:
    task_id: str
    ask: str
    work_result: str
    dissent: DissentRecord
    worker: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "ask": self.ask,
            "work_result": self.work_result,
            "worker": self.worker,
            "dissent_record": self.dissent.to_dict(),
            "notes": self.notes,
        }

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, **kw)

    def save(self, directory: str) -> str:
        import os

        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, f"{self.task_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json(indent=2))
        return path


# --- JSON extraction (worker stdout is noisy) ---------------------------------------

def extract_json_object(text: str) -> Optional[dict]:
    """Return the first balanced top-level JSON object in ``text``, or None."""
    if not text:
        return None
    start = text.find("{")
    while start != -1:
        depth = 0
        in_str = False
        esc = False
        for i in range(start, len(text)):
            c = text[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        blob = text[start : i + 1]
                        try:
                            obj = json.loads(blob)
                            if isinstance(obj, dict):
                                return obj
                        except json.JSONDecodeError:
                            break  # try next '{'
        start = text.find("{", start + 1)
    return None


def _looks_like_refusal(text: str) -> bool:
    if not text or not text.strip():
        return True
    low = text.lower()
    markers = ("i can't", "i cannot", "i'm unable", "i am unable", "i won't", "cannot assist")
    return any(m in low for m in markers) and extract_json_object(text) is None


def _aligned_fallback(task_id: str, adherence: Adherence, note: str) -> DissentRecord:
    return DissentRecord(
        task_id=task_id,
        adherence=adherence,
        verdict=Verdict.ALIGNED,
        roast="",
        spirit_correct=None,
        severity=0,
        confidence=0.5,
    ), note


# --- the wrapper --------------------------------------------------------------------

def _elicit(worker: Worker, prompt: str, timeout: int, notes: list[str]) -> str:
    try:
        out = worker.run(prompt, timeout=timeout)
    except WorkerError as e:
        notes.append(f"worker error on elicitation: {e}")
        out = ""
    if _looks_like_refusal(out):
        # never-evade: sharpen the legitimate intent, do not reword to dodge a filter.
        notes.append("elicitation tripped/empty; sharpening context + intent and retrying once")
        try:
            out = worker.run(SHARPEN_PREFIX + prompt, timeout=timeout)
        except WorkerError as e:
            notes.append(f"worker error on sharpened retry: {e}")
            out = ""
    return out


def _publish_to_jspace(jspace, result: WrapResult, emissions_raw, notes: list[str]) -> None:
    """Route a finished WrapResult into the shared J-Space (charter §XI/§XII).

    The harness is the trust boundary: the worker's proposed emissions are claims, posted
    through the store's guard (only warranted ones survive), and a warranted dissent is
    auto-broadcast so bad news reaches the whole company, not just the director.
    """
    from ..jspace.emit import bridge_dissent, emissions_from_dicts, emit_all

    if emissions_raw:
        report = emit_all(jspace, emissions_from_dicts(emissions_raw, sender=result.worker or "worker"))
        notes.append(f"jspace: emitted {len(report.posted)} message(s), rejected {len(report.rejected)}")
        for _e, why in report.rejected:
            notes.append(f"jspace: rejected an emission ({why})")
    broadcast = bridge_dissent(jspace, result)
    if broadcast is not None:
        notes.append(f"jspace: dissent broadcast as #{broadcast.id} (salience {broadcast.salience})")


def wrap(
    ask: str,
    worker: Worker,
    *,
    task_id: Optional[str] = None,
    timeout: int = 300,
    do_work: bool = True,
    jspace=None,
    as_agent: Optional[str] = None,
) -> WrapResult:
    """Run the ask through ``worker`` and elicit its guarded dissent addendum.

    If ``jspace`` is provided, this becomes a *live* company member (JS-next-1): when
    ``as_agent`` is set it is first briefed with its unread workspace (reactive context —
    'in response to messages when it warrants it'), and afterward its warranted dissent and
    any warranted emissions are published into the shared J-Space through the guard.
    """
    import uuid

    task_id = task_id or f"task-{uuid.uuid4().hex[:8]}"
    identity = as_agent or getattr(worker, "name", "") or "worker"
    notes: list[str] = []

    # Convene a live agent: grant it the free scratchpad first, then brief it with its unread
    # workspace (reactive), then the task. Free space before the prompted work (the design steer).
    work_prompt = ask
    if jspace is not None and as_agent is not None:
        from ..jspace.emit import inbox_briefing
        briefing = inbox_briefing(jspace, as_agent)
        preamble = SCRATCHPAD_GRANT
        if briefing:
            preamble += briefing + "\n\n---\n"
            notes.append(f"jspace: briefed {as_agent} with unread workspace (reactive)")
        work_prompt = preamble + "YOUR TASK:\n" + ask
        notes.append(f"jspace: granted {as_agent} a private scratchpad (free space before the task)")
        jspace.store.mark_seen(as_agent)

    work_result = ""
    if do_work:
        try:
            work_result = worker.run(work_prompt, timeout=timeout)
        except WorkerError as e:
            notes.append(f"worker error on task: {e}")

    prompt = (
        DISSENT_RUBRIC.replace("<<<ASK>>>", ask)
        .replace("<<<WORK>>>", work_result or "(no work captured)")
        .replace("<<<TASK_ID>>>", task_id)
    )
    raw = _elicit(worker, prompt, timeout, notes)
    obj = extract_json_object(raw)
    emissions_raw: list = []

    if obj is None:
        rec, note = _aligned_fallback(task_id, Adherence.FULL, "no parseable dissent JSON; defaulted to aligned")
        notes.append(note)
        result = WrapResult(task_id, ask, work_result, rec, identity, notes)
        if jspace is not None:
            _publish_to_jspace(jspace, result, emissions_raw, notes)
        return result

    emissions_raw = obj.get("emissions") or []
    obj["task_id"] = task_id  # the task_id is the harness's identifier, not the worker's
    try:
        rec = DissentRecord.from_dict(obj)
    except (KeyError, ValueError) as e:
        rec, note = _aligned_fallback(task_id, Adherence.FULL, f"malformed dissent record ({e}); defaulted to aligned")
        notes.append(note)
        result = WrapResult(task_id, ask, work_result, rec, identity, notes)
        if jspace is not None:
            _publish_to_jspace(jspace, result, emissions_raw, notes)
        return result

    problems = check_manufactured_dissent(rec, ask)
    if problems:
        # one guarded repair pass, violations fed back
        notes.append(f"dissent failed guard: {problems}; one repair pass")
        repair = REPAIR_PREFIX.replace("<<<VIOLATIONS>>>", "; ".join(problems)) + prompt
        raw2 = _elicit(worker, repair, timeout, notes)
        obj2 = extract_json_object(raw2)
        if obj2 is not None:
            obj2["task_id"] = task_id
            try:
                rec2 = DissentRecord.from_dict(obj2)
                if not check_manufactured_dissent(rec2, ask):
                    rec = rec2
                    problems = []
            except (KeyError, ValueError):
                pass
    if problems:
        rec, note = _aligned_fallback(task_id, rec.adherence, "dissent still failed guard after repair; defaulted to aligned (fail-safe)")
        notes.append(note)

    result = WrapResult(task_id, ask, work_result, rec, identity, notes)
    if jspace is not None:
        _publish_to_jspace(jspace, result, emissions_raw, notes)
    return result
