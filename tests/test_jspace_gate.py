"""The no-manufactured-chatter guard: calibration battery + per-rule mutation coverage.

Every rule W1..W7 gets a message that trips *exactly* that rule. If any single rule is
deleted from `check_manufactured_chatter`, the matching test here goes red — that is what
makes the guard's green non-vacuous (charter §IV: calibrate the instrument).
"""
import pytest

from asymptote.jspace.schema import (
    BROADCAST,
    ChatterViolation,
    Message,
    MessageKind,
    check_manufactured_chatter,
    validate,
)


def _baseline(**kw) -> Message:
    """A known-WARRANTED message; override one field to trip one rule."""
    base = dict(sender="agy", recipient="codex", body="a real, concrete note", salience=1,
                kind=MessageKind.NOTE, in_reply_to=None)
    base.update(kw)
    return Message(**base)


# --- calibration: the instrument must accept the good and reject the bad ---

def test_calibration_known_good_is_clean():
    assert check_manufactured_chatter(_baseline()) == []


def test_calibration_known_bad_is_flagged():
    assert check_manufactured_chatter(_baseline(sender="", body=" ")) != []


def test_valid_broadcast_is_clean():
    m = Message(sender="agy", recipient=BROADCAST, body="found a real defect", salience=2,
                kind=MessageKind.FINDING)
    assert check_manufactured_chatter(m) == []


# --- per-rule mutation coverage (one failing message per rule) ---

def test_W1_empty_sender():
    assert any("sender" in p for p in check_manufactured_chatter(_baseline(sender="")))


def test_W2_empty_recipient():
    assert any("recipient" in p for p in check_manufactured_chatter(_baseline(recipient="")))


def test_W3_sender_cannot_impersonate_broadcast():
    # The reformed W3: you cannot speak AS the broadcast channel (identity validity). Deleting
    # the rule turns this green→red, keeping the guard non-vacuous.
    problems = check_manufactured_chatter(_baseline(sender=BROADCAST, recipient="codex"))
    assert any("real employee identity" in p for p in problems)


def test_W3_sender_cannot_be_a_role_address():
    # An agent may not be NAMED like a role (@auditor) — else its private scratchpad would leak
    # to every holder of that role via role resolution (namespace collision). Evil-morty F2.
    problems = check_manufactured_chatter(_baseline(sender="@auditor", recipient="@auditor"))
    assert any("real employee identity" in p for p in problems)


def test_role_address_is_floored_like_a_broadcast():
    # W6 scales with blast radius: a @role message reaches every holder, so it must clear the
    # floor exactly like a broadcast. Evil-morty F3.
    ambient = Message(sender="agy", recipient="@staff", body="ambient role ping", salience=0)
    assert any("role-addressed" in p for p in check_manufactured_chatter(ambient))
    salient = Message(sender="agy", recipient="@staff", body="real role ping", salience=1)
    assert check_manufactured_chatter(salient) == []


def test_addresses_are_canonicalized_at_construction():
    # The root fix (evil-morty F1 + dead-letters): sender/recipient strip at construction, so
    # every layer agrees on address identity. A padded broadcast IS a broadcast; a padded
    # self-address IS a scratchpad — no divergence, no invisible dead letters.
    pad_bcast = Message(sender="agy", recipient="  *  ", body="padded broadcast", salience=0)
    assert pad_bcast.recipient == BROADCAST and pad_bcast.is_broadcast
    assert check_manufactured_chatter(pad_bcast) != []          # floored, not a dead letter
    pad_scratch = Message(sender="agy ", recipient=" agy", body="padded self note")
    assert pad_scratch.is_scratch and check_manufactured_chatter(pad_scratch) == []


def test_scratchpad_self_talk_is_allowed():
    # Reform (the operator 2026-08-20): a note to yourself is the free SCRATCHPAD lane, not chatter —
    # "give the agents a free space to think unmolested." Self-talk is no longer forbidden.
    m = Message(sender="agy", recipient="agy", body="thinking out loud, unmolested",
                salience=0, kind=MessageKind.SCRATCH)
    assert check_manufactured_chatter(m) == []
    assert m.is_scratch


def test_scratchpad_still_needs_real_prose():
    # Minimal constraint, not zero: even the free lane must carry a real thought (the W4 floor
    # is the *only* thing that governs a scratchpad — a real author + a real thought).
    m = Message(sender="agy", recipient="agy", body="  ", kind=MessageKind.SCRATCH)
    assert any("body must be real prose" in p for p in check_manufactured_chatter(m))


def test_scratchpad_bypasses_the_broadcast_floor():
    # Constraint scales with blast radius: ambient (salience 0) to yourself is free; the same
    # ambient content broadcast to everyone is rejected.
    to_self = Message(sender="agy", recipient="agy", body="ambient private musing", salience=0)
    assert check_manufactured_chatter(to_self) == []
    to_all = Message(sender="agy", recipient=BROADCAST, body="ambient private musing", salience=0)
    assert check_manufactured_chatter(to_all) != []


def test_W4_empty_body_is_not_communication():
    assert any("body must be real prose" in p for p in check_manufactured_chatter(_baseline(body="  ")))


def test_W4_too_short_body():
    assert any("body must be real prose" in p for p in check_manufactured_chatter(_baseline(body="hi")))


def test_W5_salience_out_of_range():
    assert any("salience" in p for p in check_manufactured_chatter(_baseline(salience=5)))


def test_W6_ambient_broadcast_rejected():
    m = Message(sender="agy", recipient=BROADCAST, body="just noise", salience=0)
    assert any("BROADCAST" in p for p in check_manufactured_chatter(m))


def test_W6_direct_ambient_is_fine():
    # An ambient DIRECT message is allowed — only the shared workspace is floored.
    m = Message(sender="agy", recipient="codex", body="fyi, minor thing", salience=0)
    assert check_manufactured_chatter(m) == []


def test_W7_reply_kind_needs_a_parent():
    m = _baseline(kind=MessageKind.ANSWER, in_reply_to=None)
    assert any("reply" in p for p in check_manufactured_chatter(m))


def test_W7_ack_needs_a_parent():
    m = _baseline(kind=MessageKind.ACK, in_reply_to=None)
    assert any("reply" in p for p in check_manufactured_chatter(m))


def test_W7_reply_kind_with_parent_is_fine():
    assert check_manufactured_chatter(_baseline(kind=MessageKind.ANSWER, in_reply_to=3)) == []


# --- validate() raises on any violation ---

def test_validate_raises():
    with pytest.raises(ChatterViolation):
        validate(_baseline(sender=""))


def test_validate_passes_clean():
    validate(_baseline())  # no raise
