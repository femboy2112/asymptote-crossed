"""Outbound-only Telegram notifier — the wire the DIRECTOR channel rides out on.

the operator's ask (2026-08-20): *"connect the messages directed towards me by the agents to flow
through my telegram bot ... so I get the messages in real-time and can react."* The bot is
**send-only** here: it pushes a J-Space DIRECTOR message to their phone and stops. They react
through Claude Code (mobile or CLI) — never back through the bot — so this module has no
receive path, no polling, no update loop, and therefore no attack surface pointed inward.

Design that keeps it honest and dependency-free:

- **stdlib only.** A send is one HTTPS POST to ``api.telegram.org/bot<token>/sendMessage``.
  ``urllib`` does that; the ``python-telegram-bot`` framework exists to *receive*, which we
  deliberately don't. The package's no-third-party-deps law stays intact.
- **The token never leaks.** It lives in an env var, is read at call time, and appears in
  exactly one place — the request URL, which is never logged, never put in an exception, and
  masked in ``repr``. (Telegram's own error bodies don't echo the token; we still never print
  the URL.)
- **Graceful when unconfigured.** No token or no chat id → :attr:`enabled` is ``False`` and
  :meth:`send` is a no-op returning ``False``. Import and construction never explode, so tests
  and CI (which have neither secret) run clean, and the bridge simply forwards nothing until
  the wire is connected.
- **Injectable transport.** The network call is a ``transport`` callable, so a test drives the
  exact URL shape and payload without a socket. Verify the real path, not a mock of it.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Optional

DEFAULT_TOKEN_ENV = "TELEGRAM_BOT_KEY"          # matches ~/tgbot and ~/.bashrc
DEFAULT_CHAT_ENV = "TELEGRAM_DIRECTOR_CHAT_ID"  # the human director's chat id (never committed)
_API_ROOT = "https://api.telegram.org"

# Telegram's hard cap on a single sendMessage `text`. Anything longer is chunked (send_long)
# or attached as a file (send_document) — never truncated, because a truncated director
# message is a lie by omission on the one channel that exists to carry unfiltered truth.
TELEGRAM_TEXT_LIMIT = 4096

# transport(url, payload_bytes, timeout, content_type) -> (http_status:int, body_text:str)
# content_type is keyword-defaulted so the JSON text path calls it with three args exactly as
# before (existing injected transports keep working); the document path passes a multipart type.
Transport = Callable[..., "tuple[int, str]"]


def _urllib_transport(
    url: str, data: bytes, timeout: float, content_type: str = "application/json"
) -> "tuple[int, str]":
    """The real network path. Never let the URL (which carries the token) escape into an
    exception message — collapse transport failures to a status/body pair the caller can log
    safely."""
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": content_type}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 200) or 200), resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:  # 4xx/5xx from Telegram — body has the reason, not the token
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return int(e.code), body
    except Exception as e:  # DNS/timeout/transport — surface the CLASS, never the tokened URL
        return 0, f"transport error: {type(e).__name__}"


class TelegramNotifier:
    """Send a text message to one Telegram chat. Outbound only.

    ``token`` / ``chat_id`` default to the environment (``TELEGRAM_BOT_KEY`` /
    ``TELEGRAM_DIRECTOR_CHAT_ID``). Leave both unset and the notifier is a silent no-op — the
    disabled state is a first-class, non-crashing mode, not an error.
    """

    def __init__(
        self,
        token: Optional[str] = None,
        chat_id: Optional[str] = None,
        *,
        transport: Optional[Transport] = None,
        doc_transport: Optional[Transport] = None,
        timeout: float = 10.0,
        token_env: str = DEFAULT_TOKEN_ENV,
        chat_env: str = DEFAULT_CHAT_ENV,
    ) -> None:
        self._token = token if token is not None else os.environ.get(token_env)
        cid = chat_id if chat_id is not None else os.environ.get(chat_env)
        self._chat_id = str(cid) if cid not in (None, "") else None
        # Two seams: the text path (JSON) and the document path (multipart). Both default to
        # the same urllib transport; tests inject one or the other to verify the exact request
        # shape without a socket. Keeping them separate means the 3-arg text fakes that already
        # exist never have to grow a content_type parameter.
        self._transport = transport or _urllib_transport
        self._doc_transport = doc_transport or _urllib_transport
        self._timeout = timeout

    @property
    def enabled(self) -> bool:
        """True iff both secrets are present — otherwise :meth:`send` is a no-op."""
        return bool(self._token) and bool(self._chat_id)

    def send(
        self,
        text: str,
        *,
        parse_mode: Optional[str] = None,
        disable_web_page_preview: bool = True,
    ) -> bool:
        """POST ``text`` to the configured chat. Returns ``True`` on Telegram ``ok:true``,
        ``False`` on any failure or when disabled. Never raises for a network/API problem
        (the bridge decides what to do with a ``False``); never emits the token."""
        if not self.enabled:
            return False
        url = f"{_API_ROOT}/bot{self._token}/sendMessage"
        payload: dict = {
            "chat_id": self._chat_id,
            "text": text,
            "disable_web_page_preview": disable_web_page_preview,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode
        data = json.dumps(payload).encode("utf-8")
        status, body = self._transport(url, data, self._timeout)
        if status != 200:
            return False
        try:
            return bool(json.loads(body).get("ok"))
        except Exception:
            return False

    def send_long(self, text: str, *, hard_limit: int = TELEGRAM_TEXT_LIMIT, **kw) -> bool:
        """Send text of any length by splitting it into ``<= hard_limit`` pieces on line
        boundaries, each its own :meth:`send`. A message that already fits is one send,
        byte-identical to :meth:`send` (no marker added). Returns ``True`` only if *every*
        piece was delivered; on the first failed piece it stops and returns ``False`` (so a
        caller like the bridge can retry the whole message — at-least-once, never a truncated
        half-message left standing)."""
        if not self.enabled:
            return False
        pieces = _chunk_text(text, hard_limit)
        multi = len(pieces) > 1
        for i, piece in enumerate(pieces, 1):
            body = f"{piece}\n\n[{i}/{len(pieces)}]" if multi else piece
            if not self.send(body, **kw):
                return False
        return True

    def send_document(
        self,
        filename: str,
        content: "bytes | str",
        *,
        caption: Optional[str] = None,
        mime: str = "text/plain; charset=utf-8",
    ) -> bool:
        """Attach ``content`` as a file (Telegram ``sendDocument``) so a long artifact — a
        meeting transcript, a ledger — rides as one scrollable attachment instead of a wall of
        chunked texts. Multipart is built with the stdlib (no third-party dep); the boundary is
        derived from the content hash and extended until it cannot occur in the payload, so an
        adversarial file body can never break the framing. Returns ``True`` on Telegram
        ``ok:true``; a no-op ``False`` when disabled. Never raises, never emits the token."""
        if not self.enabled:
            return False
        raw = content.encode("utf-8") if isinstance(content, str) else content
        fields = {"chat_id": self._chat_id or ""}
        if caption:
            fields["caption"] = caption[:1024]  # Telegram caption cap
        content_type, body = _build_multipart(fields, "document", filename, raw, mime)
        url = f"{_API_ROOT}/bot{self._token}/sendDocument"
        status, resp = self._doc_transport(url, body, self._timeout, content_type)
        if status != 200:
            return False
        try:
            return bool(json.loads(resp).get("ok"))
        except Exception:
            return False

    def __repr__(self) -> str:  # never expose the token
        tok = "set" if self._token else "unset"
        return f"TelegramNotifier(token={tok}, chat_id={self._chat_id!r}, enabled={self.enabled})"


# --- chunking + multipart (stdlib only) --------------------------------------------------


def _chunk_text(text: str, limit: int) -> list[str]:
    """Greedily pack whole lines into ``<= limit`` chunks; a single line longer than ``limit``
    is hard-sliced. Reserves a little headroom so :meth:`send_long`'s ``[i/N]`` marker cannot
    push a chunk back over the cap."""
    budget = max(1, limit - 16)  # room for the "\n\n[nn/nn]" marker
    if len(text) <= budget:
        return [text]
    chunks: list[str] = []
    cur = ""
    for line in text.split("\n"):
        while len(line) > budget:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(line[:budget])
            line = line[budget:]
        add = line if not cur else "\n" + line
        if len(cur) + len(add) > budget:
            chunks.append(cur)
            cur = line
        else:
            cur += add
    if cur:
        chunks.append(cur)
    return chunks


def _build_multipart(
    fields: "dict[str, str]", file_field: str, filename: str, content: bytes, mime: str
) -> "tuple[str, bytes]":
    """Build a ``multipart/form-data`` body. Returns ``(content_type_header, body_bytes)``.
    The boundary is content-derived and guaranteed absent from the payload."""
    seed = hashlib.sha256(content + filename.encode("utf-8")).hexdigest()[:24]
    boundary = "asymptote" + seed
    while boundary.encode("ascii") in content:
        boundary += "z"
    bnd = boundary.encode("ascii")
    crlf = b"\r\n"
    out = bytearray()
    for key, val in fields.items():
        out += b"--" + bnd + crlf
        out += f'Content-Disposition: form-data; name="{key}"'.encode("utf-8") + crlf + crlf
        out += str(val).encode("utf-8") + crlf
    out += b"--" + bnd + crlf
    out += (
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"'
    ).encode("utf-8") + crlf
    out += f"Content-Type: {mime}".encode("utf-8") + crlf + crlf
    out += content + crlf
    out += b"--" + bnd + b"--" + crlf
    return f"multipart/form-data; boundary={boundary}", bytes(out)


def push_file(notifier: "TelegramNotifier", path: "str | Path", *, caption: Optional[str] = None) -> bool:
    """Push any local file to the director's phone as an attachment."""
    p = Path(path)
    return notifier.send_document(p.name, p.read_bytes(), caption=caption)


def push_transcript(
    notifier: "TelegramNotifier", path: "str | Path", *, headline: Optional[str] = None
) -> bool:
    """Push a meeting transcript to the director: a compact header text (what it is, how big,
    the one-line verdict) followed by the full transcript as a scrollable attachment. Both must
    land for the push to count — the header without the file, or the file without the framing,
    is half a delivery."""
    p = Path(path)
    data = p.read_bytes()
    size_kb = max(1, len(data) // 1024)
    head = "📄 Meeting transcript" + (f" — {headline}" if headline else "")
    head += f"\n{p.name} · ~{size_kb} KB · full text attached below."
    ok_head = notifier.send(head)
    ok_doc = notifier.send_document(
        p.name, data, caption=(headline or p.name)[:1024], mime="text/plain; charset=utf-8"
    )
    return ok_head and ok_doc


# --- rendering a DIRECTOR message for a phone screen -------------------------------------

_SALIENCE_BADGE = {0: "▫️ ambient", 1: "🔵 notable", 2: "🟠 urgent", 3: "🔴 critical"}


def format_director_message(msg) -> str:
    """Render a :class:`~asymptote.jspace.schema.Message` as a compact Telegram text.

    Compression Doctrine (§XII): the header is dense signal — who, how loud, how independent —
    and the body is the agent's own voice carried through verbatim, roast and all. Nothing is
    embellished and no machine token is bent: the message id, the reply link, and the sender
    identity are exactly what the store holds.
    """
    badge = _SALIENCE_BADGE.get(int(getattr(msg, "salience", 0)), str(getattr(msg, "salience", "")))
    kind = getattr(getattr(msg, "kind", None), "value", str(getattr(msg, "kind", "note")))
    fam = getattr(msg, "provenance", None)
    who = str(getattr(msg, "sender", "?"))
    if fam and fam != "unknown":
        who = f"{who} · {fam}"
    header = f"{badge}  ·  {kind.upper()}  ·  from {who}"

    lines = [header]
    subject = (getattr(msg, "subject", "") or "").strip()
    if subject:
        lines.append(f"“{subject}”")
    lines.append("")
    lines.append((getattr(msg, "body", "") or "").strip())

    # exact footer — ids are machine tokens, verbatim
    mid = getattr(msg, "id", None)
    foot = []
    if mid is not None:
        foot.append(f"msg #{mid}")
    irt = getattr(msg, "in_reply_to", None)
    if irt is not None:
        foot.append(f"re #{irt}")
    topic = getattr(msg, "topic", None)
    if topic:
        foot.append(f"#{topic}")
    if foot:
        lines.append("")
        lines.append("— " + "  ·  ".join(foot))
    return "\n".join(lines)
