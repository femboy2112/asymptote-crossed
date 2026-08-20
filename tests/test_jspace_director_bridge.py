"""The DIRECTOR → Telegram bridge: outbound-only, director-mail-only, at-least-once in order.

No socket is ever opened — a fake transport captures the exact URL and payload the notifier
would send, so we verify the *real* request shape (and prove the token stays out of anything
we log) without touching the network.
"""
import itertools
import json

import pytest

from asymptote.jspace.director_bridge import DirectorBridge
from asymptote.jspace.notify import TelegramNotifier, format_director_message
from asymptote.jspace.schema import BROADCAST, DIRECTOR, Message, MessageKind
from asymptote.jspace.store import JSpaceStore


def _clock():
    counter = itertools.count(1)
    return lambda: f"2026-08-20T00:00:{next(counter):02d}+00:00"


def _store():
    return JSpaceStore(":memory:", clock=_clock())


class _FakeTransport:
    """Records every (url, payload) and returns a scripted Telegram response."""

    def __init__(self, ok=True, status=200):
        self.calls = []
        self._ok = ok
        self._status = status

    def __call__(self, url, data, timeout):
        self.calls.append((url, json.loads(data.decode("utf-8"))))
        return self._status, json.dumps({"ok": self._ok, "result": {"message_id": 1}})


def _notifier(transport, **kw):
    return TelegramNotifier(token="TESTTOKEN:abc", chat_id="6470379493", transport=transport, **kw)


# --- the notifier ------------------------------------------------------------------------

def test_send_hits_the_real_sendmessage_path_with_the_right_payload():
    t = _FakeTransport(ok=True)
    n = _notifier(t)
    assert n.enabled is True
    assert n.send("hello director") is True
    (url, payload), = t.calls
    assert url == "https://api.telegram.org/botTESTTOKEN:abc/sendMessage"
    assert payload["chat_id"] == "6470379493"
    assert payload["text"] == "hello director"


def test_disabled_notifier_is_a_silent_noop():
    # no token, no chat id (and empty env is fine — we pass neither and force them empty)
    n = TelegramNotifier(token="", chat_id="", transport=_FakeTransport())
    assert n.enabled is False
    assert n.send("nobody home") is False


def test_telegram_not_ok_is_a_failed_send():
    n = _notifier(_FakeTransport(ok=False))
    assert n.send("x") is False


def test_http_error_status_is_a_failed_send():
    n = _notifier(_FakeTransport(ok=True, status=429))
    assert n.send("x") is False


def test_token_never_appears_in_repr():
    n = _notifier(_FakeTransport())
    assert "TESTTOKEN" not in repr(n)
    assert "set" in repr(n)  # presence is shown, value is not


# --- director-only selection -------------------------------------------------------------

def test_directed_to_excludes_broadcasts_and_role_mail():
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="a direct director note"))
    s.post(Message(sender="agy", recipient=BROADCAST, body="a broadcast", salience=2,
                   kind=MessageKind.FINDING))
    s.assign_role("codex", "adversary")
    s.post(Message(sender="agy", recipient="@adversary", body="role mail", salience=2))
    s.post(Message(sender="codex", recipient=DIRECTOR, body="second director note"))

    got = s.directed_to(DIRECTOR)
    assert [m.body for m in got] == ["a direct director note", "second director note"]


def test_directed_to_respects_after_id():
    s = _store()
    a = s.post(Message(sender="agy", recipient=DIRECTOR, body="first"))
    s.post(Message(sender="agy", recipient=DIRECTOR, body="second"))
    got = s.directed_to(DIRECTOR, after_id=a.id)
    assert [m.body for m in got] == ["second"]


# --- the bridge --------------------------------------------------------------------------

def test_pump_forwards_only_director_mail_and_advances_hwm(tmp_path):
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="the ask itself is the bug",
                   salience=3, kind=MessageKind.DISSENT))
    s.post(Message(sender="agy", recipient=BROADCAST, body="unrelated broadcast", salience=2))
    d2 = s.post(Message(sender="codex", recipient=DIRECTOR, body="blocking question"))

    t = _FakeTransport(ok=True)
    bridge = DirectorBridge(s, _notifier(t), state_path=tmp_path / "st.json")
    assert bridge.pump() == 2                    # both director notes, not the broadcast
    assert bridge.high_water_mark == d2.id
    assert len(t.calls) == 2
    # the payload carried the agent's real body verbatim
    assert "the ask itself is the bug" in t.calls[0][1]["text"]


def test_pump_is_idempotent_across_restart(tmp_path):
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="only once please"))
    state = tmp_path / "st.json"

    t1 = _FakeTransport(ok=True)
    b1 = DirectorBridge(s, _notifier(t1), state_path=state)
    assert b1.pump() == 1

    # a brand-new bridge (process restart) reloads the mark and does NOT resend
    t2 = _FakeTransport(ok=True)
    b2 = DirectorBridge(s, _notifier(t2), state_path=state)
    assert b2.pump() == 0
    assert len(t2.calls) == 0


def test_failed_send_does_not_advance_and_retries(tmp_path):
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="must not be lost"))
    state = tmp_path / "st.json"

    # first attempt: Telegram says not-ok → nothing delivered, mark not advanced
    b_fail = DirectorBridge(s, _notifier(_FakeTransport(ok=False)), state_path=state)
    assert b_fail.pump() == 0
    assert b_fail.high_water_mark == 0

    # recovery: a working notifier picks up the same message
    t_ok = _FakeTransport(ok=True)
    b_ok = DirectorBridge(s, _notifier(t_ok), state_path=state)
    assert b_ok.pump() == 1
    assert "must not be lost" in t_ok.calls[0][1]["text"]


def test_disabled_notifier_forwards_nothing_and_keeps_mail(tmp_path):
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="waiting for the wire"))
    disabled = TelegramNotifier(token="", chat_id="", transport=_FakeTransport())
    bridge = DirectorBridge(s, disabled, state_path=tmp_path / "st.json")
    assert bridge.pump() == 0
    assert bridge.high_water_mark == 0
    # the message is still pending — nothing was silently dropped
    assert len(bridge.pending()) == 1


def test_run_forever_bounded_by_iterations(tmp_path):
    s = _store()
    s.post(Message(sender="agy", recipient=DIRECTOR, body="tick"))
    t = _FakeTransport(ok=True)
    bridge = DirectorBridge(s, _notifier(t), state_path=tmp_path / "st.json")
    total = bridge.run_forever(interval=0.0, iterations=3)
    assert total == 1           # forwarded once; later iterations find nothing new
    assert len(t.calls) == 1


# --- rendering ---------------------------------------------------------------------------

def test_format_carries_body_and_exact_ids():
    s = _store()
    m = s.post(Message(sender="agy", recipient=DIRECTOR, body="silent data loss is the bug",
                       subject="exporter", salience=3, kind=MessageKind.DISSENT, topic="importer"))
    text = format_director_message(m)
    assert "silent data loss is the bug" in text
    assert "DISSENT" in text
    assert "critical" in text
    assert "agy" in text
    assert f"msg #{m.id}" in text          # machine token, exact
    assert "#importer" in text
