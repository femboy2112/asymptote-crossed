"""Long-message chunking, file attachments, and the bridge poison-message fix.

No socket is opened — fake transports capture the exact request the notifier would send, so we
verify the real chunking math and the real multipart framing without touching the network. The
token never appears in anything asserted here.
"""
import itertools
import json

from asymptote.jspace.director_bridge import DirectorBridge
from asymptote.jspace.notify import (
    TELEGRAM_TEXT_LIMIT,
    TelegramNotifier,
    push_transcript,
    _build_multipart,
    _chunk_text,
)
from asymptote.jspace.schema import DIRECTOR, Message, MessageKind
from asymptote.jspace.store import JSpaceStore


def _clock():
    counter = itertools.count(1)
    return lambda: f"2026-08-20T00:00:{next(counter):02d}+00:00"


class _FakeText:
    """Records each JSON sendMessage payload; can be scripted to fail on the Nth call."""

    def __init__(self, ok=True, status=200, fail_on=None):
        self.calls = []
        self._ok = ok
        self._status = status
        self._fail_on = fail_on

    def __call__(self, url, data, timeout):
        self.calls.append((url, json.loads(data.decode("utf-8"))))
        if self._fail_on is not None and len(self.calls) >= self._fail_on:
            return 200, json.dumps({"ok": False})
        return self._status, json.dumps({"ok": self._ok, "result": {"message_id": len(self.calls)}})


class _FakeDoc:
    """Records each multipart sendDocument body + content-type."""

    def __init__(self, ok=True, status=200):
        self.calls = []
        self._ok = ok
        self._status = status

    def __call__(self, url, data, timeout, content_type):
        self.calls.append((url, data, content_type))
        return self._status, json.dumps({"ok": self._ok, "result": {"message_id": 1}})


def _notifier(text=None, doc=None):
    return TelegramNotifier(
        token="TESTTOKEN:abc", chat_id="6470379493",
        transport=text or _FakeText(), doc_transport=doc or _FakeDoc(),
    )


# --- _chunk_text: the math -----------------------------------------------------------------

def test_short_text_is_a_single_chunk_unmodified():
    assert _chunk_text("hello", TELEGRAM_TEXT_LIMIT) == ["hello"]


def test_long_text_splits_into_chunks_each_within_the_cap():
    text = "\n".join(f"line {i} " + "x" * 80 for i in range(400))  # well over 4096
    chunks = _chunk_text(text, TELEGRAM_TEXT_LIMIT)
    assert len(chunks) > 1
    assert all(len(c) <= TELEGRAM_TEXT_LIMIT for c in chunks)
    # every source line survives somewhere (nothing dropped)
    joined = "\n".join(chunks)
    assert "line 0 " in joined and "line 399 " in joined


def test_a_single_overlong_line_is_hard_sliced():
    text = "z" * (TELEGRAM_TEXT_LIMIT * 2 + 500)  # one line, no newlines
    chunks = _chunk_text(text, TELEGRAM_TEXT_LIMIT)
    assert all(len(c) <= TELEGRAM_TEXT_LIMIT for c in chunks)
    assert "".join(chunks) == text  # lossless


# --- send_long -----------------------------------------------------------------------------

def test_send_long_short_message_is_one_plain_send():
    t = _FakeText()
    assert _notifier(text=t).send_long("just a line") is True
    assert len(t.calls) == 1
    assert t.calls[0][1]["text"] == "just a line"  # no marker on a single piece


def test_send_long_chunks_a_big_message_and_marks_each_piece():
    t = _FakeText()
    big = "\n".join("y" * 100 for _ in range(200))  # ~20k chars
    assert _notifier(text=t).send_long(big) is True
    assert len(t.calls) > 1
    for i, (_, payload) in enumerate(t.calls, 1):
        assert len(payload["text"]) <= TELEGRAM_TEXT_LIMIT
        assert payload["text"].endswith(f"[{i}/{len(t.calls)}]")


def test_send_long_stops_and_reports_failure_without_finishing():
    t = _FakeText(fail_on=2)  # second chunk fails
    big = "\n".join("y" * 100 for _ in range(200))
    assert _notifier(text=t).send_long(big) is False
    assert len(t.calls) == 2  # stopped at the failure, did not blast the rest


def test_send_long_disabled_is_a_noop():
    n = TelegramNotifier(token="", chat_id="", transport=_FakeText())
    assert n.send_long("anything") is False


# --- send_document + multipart framing -----------------------------------------------------

def test_multipart_boundary_never_occurs_in_the_payload():
    content = b"--asymptote and some \r\n boundary-looking bytes"
    ct, body = _build_multipart({"chat_id": "1"}, "document", "t.txt", content, "text/plain")
    boundary = ct.split("boundary=", 1)[1]
    # the boundary marker appears only as framing, never inside the file content region
    assert body.count(("--" + boundary).encode()) == 3  # two part heads + the closing --boundary--
    assert content in body  # the file bytes are present verbatim


def test_send_document_posts_valid_multipart_and_reports_ok():
    d = _FakeDoc(ok=True)
    ok = _notifier(doc=d).send_document("meeting.txt", "the whole transcript", caption="verdict")
    assert ok is True
    (url, body, ct), = d.calls
    assert url.endswith("/sendDocument")
    assert ct.startswith("multipart/form-data; boundary=")
    assert b'name="chat_id"' in body and b"6470379493" in body
    assert b'name="caption"' in body and b"verdict" in body
    assert b'filename="meeting.txt"' in body and b"the whole transcript" in body


def test_send_document_disabled_is_a_noop_no_call():
    d = _FakeDoc()
    n = TelegramNotifier(token="", chat_id="", doc_transport=d)
    assert n.send_document("x.txt", "data") is False
    assert d.calls == []


def test_push_transcript_sends_header_text_then_the_file():
    t, d = _FakeText(), _FakeDoc()
    n = _notifier(text=t, doc=d)
    import tempfile, os
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.write(fd, b"MEETING\n" + b"content line\n" * 50)
    os.close(fd)
    try:
        assert push_transcript(n, path, headline="n_eff=4, ship-with-conditions") is True
    finally:
        os.unlink(path)
    assert len(t.calls) == 1  # the header
    assert "n_eff=4" in t.calls[0][1]["text"]
    assert len(d.calls) == 1  # the attachment
    assert b"MEETING" in d.calls[0][1]


# --- the bridge poison-message fix: a >4096-char director message must chunk, not wedge -----

def test_bridge_chunks_an_oversize_director_message_instead_of_wedging():
    store = JSpaceStore(":memory:", clock=_clock())
    huge = "This is a very long directive. " * 300  # ~9000 chars, over the 4096 cap
    m = store.post(Message(sender="codex", recipient=DIRECTOR, body=huge,
                           kind=MessageKind.FINDING, salience=3))
    t = _FakeText()  # every chunk succeeds
    bridge = DirectorBridge(
        store, TelegramNotifier(token="T:1", chat_id="1", transport=t), state_path=None,
    )
    sent = bridge.pump()
    assert sent == 1                      # one director message forwarded...
    assert len(t.calls) > 1               # ...as multiple chunks (would have been 1 failed send before)
    assert bridge.high_water_mark == m.id  # mark advanced: not wedged
    assert all(len(c[1]["text"]) <= TELEGRAM_TEXT_LIMIT for c in t.calls)
