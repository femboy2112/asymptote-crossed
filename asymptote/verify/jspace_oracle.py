"""Second, independent computing path for the no-manufactured-chatter covenant.

Shares NO logic with ``asymptote.jspace.schema`` except the ``Message`` container and the
spec constants. Where ``schema.check_manufactured_chatter`` accumulates a LIST OF VIOLATIONS
imperatively (rule by rule), this path restates the spec as a single boolean built from
independent predicates, with its OWN body-length measure. Two paths that each COMPUTE
(charter §II): any record on which they disagree localizes a spec ambiguity or a bug in one
path — a finding, never something to average away.

Provenance (charter §III): same author family (Anthropic) as the primary path — genuine
*method* independence, not full *provenance* independence. A cross-provider bearing is a
stronger, separately-recorded check.

Scope: like the pure guard, this covers STRUCTURAL warrant only. Referential integrity of
``in_reply_to`` (does the parent exist?) is the store's job and is out of scope here.
"""
from __future__ import annotations

from asymptote.jspace.schema import (
    BROADCAST,
    BROADCAST_FLOOR,
    MIN_BODY_CHARS,
    Message,
    REPLY_KINDS,
    ROLE_PREFIX,
    is_role_address,
)


def _body_weight(text: str) -> int:
    """Own measure: count non-whitespace characters by summing token lengths."""
    return sum(len(tok) for tok in (text or "").split())


def is_deliverable(msg: Message) -> bool:
    """True iff the message is warranted. Computed from predicates, independently."""
    sender = (msg.sender or "").strip()
    recipient = (msg.recipient or "").strip()

    checks = [
        bool(sender),                                   # W1
        bool(recipient),                                # W2
        sender != BROADCAST and not sender.startswith(ROLE_PREFIX),  # W3 — real employee id
        _body_weight(msg.body) >= MIN_BODY_CHARS,       # W4  (not broadcast/role sentinel;
        isinstance(msg.salience, int) and 0 <= msg.salience <= 3,  # W5   self-talk IS allowed)
    ]
    # W6 — the floor scales with blast radius: a broadcast OR a role address must clear it. Only
    # meaningful once salience is a valid int (matches the guard's elif: an out-of-range salience
    # is reported as the range error, not the floor error).
    if checks[4] and (recipient == BROADCAST or is_role_address(recipient)):
        checks.append(msg.salience >= BROADCAST_FLOOR)
    # W7 — reactivity
    checks.append(not (msg.kind in REPLY_KINDS and msg.in_reply_to is None))

    return all(checks)
