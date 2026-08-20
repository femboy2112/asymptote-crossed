"""The SQLite J-Space store: threading, broadcast visibility, cursors, referential integrity.

Uses a deterministic fake clock so timestamps are stable and assertable.
"""
import itertools

import pytest

from asymptote.jspace.schema import BROADCAST, ChatterViolation, Message, MessageKind
from asymptote.jspace.store import JSpaceStore


def _clock():
    counter = itertools.count(1)
    return lambda: f"2026-08-20T00:00:{next(counter):02d}+00:00"


def _store():
    return JSpaceStore(":memory:", clock=_clock())


def test_post_assigns_id_thread_and_ts():
    s = _store()
    m = s.post(Message(sender="agy", recipient="codex", body="a real message"))
    assert m.id == 1 and m.thread_id == 1  # a root threads under itself
    assert m.ts == "2026-08-20T00:00:01+00:00"


def test_store_reruns_the_guard():
    s = _store()
    with pytest.raises(ChatterViolation):
        s.post(Message(sender="agy", recipient="codex", body="  "))  # empty ping, unwarranted


def test_store_accepts_a_scratchpad_note():
    # A note to self is the free lane — the store must NOT reject it (it once did, pre-reform).
    s = _store()
    m = s.post(Message(sender="agy", recipient="agy", body="thinking, unmolested",
                       kind=MessageKind.SCRATCH))
    assert m.is_scratch
    assert len(s.scratchpad("agy")) == 1
    assert len(s.workspace("codex")) == 0  # nobody else sees my scratchpad


def test_broadcast_is_visible_to_everyone():
    s = _store()
    s.post(Message(sender="agy", recipient=BROADCAST, body="company-wide finding", salience=2,
                   kind=MessageKind.FINDING))
    assert len(s.workspace("codex")) == 1
    assert len(s.workspace("haiku")) == 1
    assert len(s.workspace("openclaw")) == 1


def test_direct_message_is_private_to_recipient():
    s = _store()
    s.post(Message(sender="agy", recipient="codex", body="just for you"))
    assert len(s.workspace("codex")) == 1
    assert len(s.workspace("haiku")) == 0  # not a broadcast → nobody else sees it


def test_reply_threads_under_the_root():
    s = _store()
    q = s.post(Message(sender="agy", recipient="codex", body="what codec should we use?",
                       kind=MessageKind.QUESTION))
    a = s.post(Message(sender="codex", recipient="agy", body="use utf-8, obviously",
                       kind=MessageKind.ANSWER, in_reply_to=q.id))
    a2 = s.post(Message(sender="agy", recipient="codex", body="agreed, thanks",
                        kind=MessageKind.ACK, in_reply_to=a.id))
    thread = s.thread(a2.id)  # any member id → whole thread
    assert [m.id for m in thread] == [q.id, a.id, a2.id]
    assert all(m.thread_id == q.id for m in thread)


def test_reply_to_nonexistent_is_rejected():
    s = _store()
    with pytest.raises(ValueError):
        s.post(Message(sender="agy", recipient="codex", body="answering the void",
                       kind=MessageKind.ANSWER, in_reply_to=999))


def test_cursor_unread_tracking():
    s = _store()
    s.post(Message(sender="agy", recipient=BROADCAST, body="finding one", salience=2))
    s.post(Message(sender="agy", recipient=BROADCAST, body="finding two", salience=2))
    assert s.unread_count("codex") == 2
    s.mark_seen("codex")               # advance to newest
    assert s.unread_count("codex") == 0
    s.post(Message(sender="haiku", recipient=BROADCAST, body="finding three", salience=2))
    assert s.unread_count("codex") == 1  # only the new one


def test_mark_seen_never_moves_backwards():
    s = _store()
    s.post(Message(sender="agy", recipient=BROADCAST, body="one", salience=2))
    s.post(Message(sender="agy", recipient=BROADCAST, body="two", salience=2))
    s.mark_seen("codex", 2)
    s.mark_seen("codex", 1)             # older → ignored
    assert s.unread_count("codex") == 0


def test_min_salience_filter():
    s = _store()
    s.post(Message(sender="agy", recipient="codex", body="ambient chatter", salience=0))
    s.post(Message(sender="agy", recipient=BROADCAST, body="urgent finding", salience=2))
    assert len(s.workspace("codex", min_salience=2)) == 1
    assert len(s.workspace("codex", min_salience=0)) == 2


def test_workspace_combines_direct_and_broadcast_ordered():
    s = _store()
    a = s.post(Message(sender="x", recipient="codex", body="direct to codex"))
    b = s.post(Message(sender="y", recipient=BROADCAST, body="to everyone", salience=2))
    ws = s.workspace("codex")
    assert [m.id for m in ws] == [a.id, b.id]  # oldest → newest


def test_tail_returns_recent_oldest_first():
    s = _store()
    for i in range(5):
        s.post(Message(sender="agy", recipient=BROADCAST, body=f"finding {i}", salience=1))
    tail = s.tail(3)
    assert [m.body for m in tail] == ["finding 2", "finding 3", "finding 4"]
