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

import json
import os
import urllib.error
import urllib.request
from typing import Callable, Optional

DEFAULT_TOKEN_ENV = "TELEGRAM_BOT_KEY"          # matches ~/tgbot and ~/.bashrc
DEFAULT_CHAT_ENV = "TELEGRAM_DIRECTOR_CHAT_ID"  # the human director's chat id (never committed)
_API_ROOT = "https://api.telegram.org"

# transport(url, payload_bytes, timeout) -> (http_status:int, body_text:str)
Transport = Callable[[str, bytes, float], "tuple[int, str]"]


def _urllib_transport(url: str, data: bytes, timeout: float) -> "tuple[int, str]":
    """The real network path. Never let the URL (which carries the token) escape into an
    exception message — collapse transport failures to a status/body pair the caller can log
    safely."""
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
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
        timeout: float = 10.0,
        token_env: str = DEFAULT_TOKEN_ENV,
        chat_env: str = DEFAULT_CHAT_ENV,
    ) -> None:
        self._token = token if token is not None else os.environ.get(token_env)
        cid = chat_id if chat_id is not None else os.environ.get(chat_env)
        self._chat_id = str(cid) if cid not in (None, "") else None
        self._transport = transport or _urllib_transport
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

    def __repr__(self) -> str:  # never expose the token
        tok = "set" if self._token else "unset"
        return f"TelegramNotifier(token={tok}, chat_id={self._chat_id!r}, enabled={self.enabled})"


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
