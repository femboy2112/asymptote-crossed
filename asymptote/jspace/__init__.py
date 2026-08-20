"""`jspace` — the Asymptote company **global workspace** (a J-Space).

A small, shared, selective channel where an employee's local finding — *when it is salient
enough* — is broadcast so the whole company can reason with it. The access bottleneck is
the "constrained"; the natural-prose body is the "free"; SQLite underneath is the "efficient
and scales". Communication is reactive and never manufactured (INTELLIGENCE_CHARTER §XI).

Public API:
    Message, MessageKind, BROADCAST, SALIENCE_WORDS   — the schema
    check_manufactured_chatter, validate, ChatterViolation — the guard
    JSpaceStore                                        — the SQLite substrate
    JSpace                                             — the constrained-but-free interface
    render_message, render_thread, render_feed         — prose rendering
"""
from .schema import (
    BROADCAST,
    BROADCAST_FLOOR,
    ChatterViolation,
    DIRECTOR,
    MIN_BODY_CHARS,
    Message,
    MessageKind,
    PROVENANCE_FAMILIES,
    REPLY_KINDS,
    ROLE_PREFIX,
    SALIENCE_WORDS,
    UNKNOWN_FAMILY,
    check_manufactured_chatter,
    is_role_address,
    provenance_of,
    validate,
)
from .store import JSpaceStore
from .workspace import JSpace
from .render import render_message, render_thread, render_feed
from .retention import effective_salience, is_fresh, prune_stale
from .notify import (
    TELEGRAM_TEXT_LIMIT,
    TelegramNotifier,
    format_director_message,
    push_file,
    push_transcript,
)
from .director_bridge import DirectorBridge
from .report import DirectorReport, from_jspace

__all__ = [
    "BROADCAST",
    "BROADCAST_FLOOR",
    "DIRECTOR",
    "MIN_BODY_CHARS",
    "SALIENCE_WORDS",
    "REPLY_KINDS",
    "ROLE_PREFIX",
    "PROVENANCE_FAMILIES",
    "UNKNOWN_FAMILY",
    "Message",
    "MessageKind",
    "ChatterViolation",
    "check_manufactured_chatter",
    "validate",
    "provenance_of",
    "is_role_address",
    "JSpaceStore",
    "JSpace",
    "render_message",
    "render_thread",
    "render_feed",
    "effective_salience",
    "is_fresh",
    "prune_stale",
    "TelegramNotifier",
    "TELEGRAM_TEXT_LIMIT",
    "format_director_message",
    "push_file",
    "push_transcript",
    "DirectorBridge",
    "DirectorReport",
    "from_jspace",
]
