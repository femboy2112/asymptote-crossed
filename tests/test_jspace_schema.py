"""Message schema: coercion, properties, JSON round-trip."""
from asymptote.jspace.schema import BROADCAST, Message, MessageKind


def test_kind_str_is_coerced():
    m = Message(sender="agy", recipient="codex", body="a real body", kind="finding")
    assert m.kind is MessageKind.FINDING


def test_is_broadcast():
    assert Message(sender="agy", recipient=BROADCAST, body="hello world").is_broadcast
    assert not Message(sender="agy", recipient="codex", body="hello world").is_broadcast


def test_json_round_trip_preserves_every_field():
    m = Message(
        sender="codex", recipient="agy", body="line one\nline two", subject="re: plan",
        salience=2, kind=MessageKind.ANSWER, topic="build", in_reply_to=4,
        id=9, thread_id=3, ts="2026-08-20T00:00:00+00:00",
    )
    back = Message.from_json(m.to_json())
    assert back.to_dict() == m.to_dict()
    assert back.kind is MessageKind.ANSWER


def test_defaults():
    m = Message(sender="agy", recipient="codex", body="the body")
    assert m.salience == 1 and m.kind is MessageKind.NOTE
    assert m.id is None and m.thread_id is None and m.ts is None
