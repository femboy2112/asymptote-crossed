"""Field report — aggregate N dissent records into one uncompressed report to the director.

Bad news flows UP, lossless, load-bearing first (charter §VI; the anti-company analysis's "bad news
must flow up, uncompressed"). Dissenting records are ranked by severity then confidence;
the full roast prose is preserved intact. Aligned records are shown in a roll-call at the
end so silence is legible: an aligned record means the crew LOOKED and had no material
objection — it is not an empty slot that "didn't look."
"""
from __future__ import annotations

import glob
import json
import os

from .schema import DissentRecord, Verdict, SEVERITY_WORDS, render_prose


def load_field(directory: str) -> list[dict]:
    """Load every saved WrapResult JSON in ``directory`` (sorted by filename)."""
    entries: list[dict] = []
    for path in sorted(glob.glob(os.path.join(directory, "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                entries.append(json.load(f))
        except (json.JSONDecodeError, OSError):
            continue
    return entries


def _parse(entries: list[dict]) -> list[tuple[dict, DissentRecord]]:
    out: list[tuple[dict, DissentRecord]] = []
    for e in entries:
        dr = e.get("dissent_record") or {}
        try:
            out.append((e, DissentRecord.from_dict(dr)))
        except (KeyError, ValueError):
            continue
    return out


def field_report(entries: list[dict]) -> str:
    """Render the ranked, uncompressed prose report."""
    parsed = _parse(entries)
    dissents = [(e, r) for e, r in parsed if r.verdict != Verdict.ALIGNED]
    aligned = [(e, r) for e, r in parsed if r.verdict == Verdict.ALIGNED]
    dissents.sort(key=lambda er: (er[1].severity, er[1].confidence), reverse=True)

    bar = "═" * 72
    lines = [bar, "  DISSENT — FIELD REPORT  (from the trenches, uncompressed)", bar]
    hist = {s: sum(1 for _, r in dissents if r.severity == s) for s in (3, 2, 1)}
    lines.append(
        f"  {len(parsed)} records · {len(dissents)} carry dissent · {len(aligned)} aligned"
    )
    if dissents:
        lines.append(
            f"  by severity — load-bearing: {hist[3]} · material: {hist[2]} · minor: {hist[1]}"
        )
    lines.append("")

    if not dissents:
        lines.append("  No warranted dissent. The crew looked and had no material objection.")
    else:
        lines.append("── LOAD-BEARING FIRST ──────────────────────────────────────────────────")
        for e, r in dissents:
            ask = (e.get("ask") or "").strip()
            lines.append("")
            lines.append(f"▸ task {r.task_id}   [worker: {e.get('worker', '?')}]")
            if ask:
                lines.append(f"  ask: {ask}")
            lines.append("")
            lines.append(render_prose(r, e.get("ask")))
            lines.append("")
            lines.append("·" * 72)

    if aligned:
        lines.append("")
        lines.append("── ALIGNED (looked, no objection) ──────────────────────────────────────")
        for e, r in aligned:
            lines.append(f"  ✓ {r.task_id}  [{e.get('worker', '?')}]  confidence {r.confidence:.0%}")

    return "\n".join(lines)
