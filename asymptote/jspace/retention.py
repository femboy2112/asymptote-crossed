"""Retention & salience decay (JS-next-3) — the workspace stays lean *without* censorship.

the operator's law for the J-Space is minimal constraint, and that governs forgetting too: at real
scale a workspace that never forgets drowns the present in the past. But the anti-company
covenant forbids **erasing the source-map** (INTELLIGENCE_CHARTER §I) — a bare present with
its history deleted. So retention here is *decay, never deletion*: a message's **effective**
salience falls with age, so a stale broadcast quietly drops out of the *default* view — yet
the message is still in the store, still on the thread, still there for anyone who looks past
the horizon (``min_salience=0``, ``tail``, ``thread``). Nothing is destroyed; attention just
defaults to what is still live.

This is a read-time *view*, computed by pure functions — the store is never mutated. So the
same history renders lean today and complete on demand, and a test can pin the curve exactly
by passing an explicit ``now``.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional

from .schema import Message

# A message's salience halves every half-life of age. Defaults tuned for a working company:
# a `notable` (1) note goes stale in ~1 week; a `critical` (3) finding stays live for ~18
# days. Nothing here deletes — it only decides what the *default* read surfaces.
DEFAULT_HALF_LIFE_SECONDS = 7 * 24 * 3600
DEFAULT_FRESH_FLOOR = 0.5


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def age_seconds(msg: Message, now: Optional[datetime] = None) -> float:
    """Age of a message in seconds (0.0 if it has no timestamp yet)."""
    stamped = _parse_ts(msg.ts)
    if stamped is None:
        return 0.0
    now = now or _utcnow()
    return max(0.0, (now - stamped).total_seconds())


def effective_salience(
    msg: Message,
    now: Optional[datetime] = None,
    *,
    half_life_seconds: float = DEFAULT_HALF_LIFE_SECONDS,
) -> float:
    """The message's salience decayed by age: ``base * 0.5 ** (age / half_life)``. A fresh
    message reads at its full salience; an old one asymptotes toward 0 without ever hitting
    it (it is de-weighted, not erased)."""
    base = float(msg.salience)
    if base <= 0 or half_life_seconds <= 0:
        return base
    return base * (0.5 ** (age_seconds(msg, now) / half_life_seconds))


def is_fresh(
    msg: Message,
    now: Optional[datetime] = None,
    *,
    half_life_seconds: float = DEFAULT_HALF_LIFE_SECONDS,
    floor: float = DEFAULT_FRESH_FLOOR,
) -> bool:
    """True if the message's *effective* (age-decayed) salience still clears ``floor``."""
    return effective_salience(msg, now, half_life_seconds=half_life_seconds) >= floor


def prune_stale(
    msgs: Iterable[Message],
    now: Optional[datetime] = None,
    *,
    half_life_seconds: float = DEFAULT_HALF_LIFE_SECONDS,
    floor: float = DEFAULT_FRESH_FLOOR,
) -> list[Message]:
    """Return only the still-fresh messages (a lean *view* — the callers' store keeps them
    all). Order is preserved."""
    return [m for m in msgs
            if is_fresh(m, now, half_life_seconds=half_life_seconds, floor=floor)]
