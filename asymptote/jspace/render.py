"""Prose rendering — the J-Space read as real inter-company mail.

Voice rides on the ``body`` (each agent's own prose); the envelope facts (who, to whom,
salience, thread) stay exact. This is the read side of "prose natural to the agents, like
inter-company communication actually is."
"""
from __future__ import annotations

from .schema import BROADCAST, Message, SALIENCE_WORDS, is_role_address


def _addr(msg: Message) -> str:
    if msg.recipient == BROADCAST:
        return "all@asymptote (broadcast)"
    if msg.is_scratch:
        return f"{msg.recipient} · private scratchpad"
    if is_role_address(msg.recipient):
        return f"{msg.recipient} · role"
    return msg.recipient


def _sev(msg: Message) -> str:
    return f"{msg.salience}/3 ({SALIENCE_WORDS.get(msg.salience, msg.salience)})"


def render_message(msg: Message, *, indent: str = "") -> str:
    """One message as a mail item."""
    mid = f"#{msg.id}" if msg.id is not None else "#(unposted)"
    head = f"{mid}  {msg.sender} → {_addr(msg)}"
    meta = f"     {msg.kind.value} · salience {_sev(msg)}"
    if msg.provenance and msg.provenance != "unknown":
        meta += f" · via {msg.provenance}"
    if msg.topic:
        meta += f" · topic:{msg.topic}"
    if msg.in_reply_to is not None:
        meta += f" · re #{msg.in_reply_to}"
    if msg.ts:
        meta += f" · {msg.ts}"
    lines = [head]
    if msg.subject:
        lines.append(f"     subject: {msg.subject}")
    lines.append(meta)
    lines.append("")
    for ln in (msg.body or "").splitlines() or [""]:
        lines.append("     " + ln)
    return "\n".join(indent + ln for ln in lines)


def render_thread(msgs: list[Message]) -> str:
    """A whole conversation, oldest→newest, separated by rules."""
    if not msgs:
        return "(empty thread)"
    root = msgs[0]
    header = f"━━ thread #{root.thread_id or root.id} · {len(msgs)} message(s) ━━"
    blocks = [render_message(m) for m in msgs]
    return header + "\n\n" + ("\n\n     ┄┄┄\n\n".join(blocks))


def render_feed(msgs: list[Message], *, title: str = "J-Space") -> str:
    """A flat feed (a workspace read or a tail)."""
    if not msgs:
        return f"{title}: (nothing)"
    return f"{title} — {len(msgs)} message(s):\n\n" + "\n\n".join(render_message(m) for m in msgs)
