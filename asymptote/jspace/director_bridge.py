"""The DIRECTOR → Telegram bridge: agents' direct-to-the-human mail, on their phone, live.

An agent routes truth straight to the human with ``to_director(...)`` (schema ``DIRECTOR``);
this bridge is the last hop — it forwards those, and *only* those, out through
:class:`~asymptote.jspace.notify.TelegramNotifier`. Broadcasts, role mail, and scratch never
ride this wire: the director asked for **the messages aimed at them**, not the firehose, and
``store.directed_to(DIRECTOR, ...)`` gives exactly that.

It is **outbound only** and **at-least-once, in order**:

- A tiny state file holds one integer — the id of the last message actually delivered (the
  high-water-mark). On each :meth:`pump` it forwards ``directed_to(after_id=hwm)`` in id order,
  advancing the mark only *after* Telegram confirms each send.
- If a send fails (or the notifier is unconfigured), the pump stops without advancing — the
  unsent message is retried on the next pump. Nothing is silently dropped; the cost of a hiccup
  is a possible duplicate on recovery, never a lost director message. For a channel whose whole
  job is "some truth needs a direct route," lose-none beats send-each-exactly-once.
- The mark is separate from the store's read cursors, so a human reading their director inbox in
  the CLI never desyncs the wire, and the wire never marks their mail "read" out from under them.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional

from .notify import TelegramNotifier, format_director_message
from .schema import DIRECTOR, Message
from .store import JSpaceStore


def _default_state_path(store: JSpaceStore) -> Optional[Path]:
    """Park the high-water-mark next to the db file. An in-memory store has no file to anchor
    to, so it keeps the mark in memory only (a fresh process starts over — fine for tests)."""
    p = getattr(store, "path", ":memory:")
    if not p or p == ":memory:":
        return None
    return Path(f"{p}.director-bridge.state.json")


class DirectorBridge:
    """Forward J-Space DIRECTOR mail to Telegram. One :meth:`pump` drains what's new."""

    def __init__(
        self,
        store: JSpaceStore,
        notifier: Optional[TelegramNotifier] = None,
        *,
        state_path: Optional[str | Path] = None,
        recipient: str = DIRECTOR,
    ) -> None:
        self.store = store
        self.notifier = notifier if notifier is not None else TelegramNotifier()
        self.recipient = recipient
        self._state_path: Optional[Path] = (
            Path(state_path) if state_path is not None else _default_state_path(store)
        )
        self._hwm: int = self._load_hwm()

    # --- high-water-mark persistence ---
    def _load_hwm(self) -> int:
        if self._state_path and self._state_path.exists():
            try:
                return int(json.loads(self._state_path.read_text()).get("last_forwarded_id", 0))
            except Exception:
                return 0
        return 0

    def _save_hwm(self) -> None:
        if not self._state_path:
            return
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._state_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps({"last_forwarded_id": self._hwm}))
            tmp.replace(self._state_path)
        except Exception:
            # A failed mark-write must not crash the crew; worst case a message re-sends next run.
            pass

    @property
    def high_water_mark(self) -> int:
        return self._hwm

    # --- the drain ---
    def pending(self) -> list[Message]:
        """Director-addressed messages not yet forwarded, oldest→newest."""
        return self.store.directed_to(self.recipient, after_id=self._hwm)

    def pump(self) -> int:
        """Forward every pending director message, in order, advancing the mark after each
        confirmed send. Returns the count delivered. Stops at the first failure (or if the
        notifier is unconfigured) so nothing is skipped — the rest retry next pump."""
        if not self.notifier.enabled:
            return 0
        sent = 0
        for m in self.pending():
            # send_long, not send: a director message longer than Telegram's 4096-char cap must
            # chunk, not fail forever. A raw send() would reject the oversize text, never advance
            # the mark, and re-send the same poison message on every pump — a wedged wire. The
            # director channel carries unfiltered truth; a long true message must still get through.
            if not self.notifier.send_long(format_director_message(m)):
                break  # do NOT advance past an unsent message — retried next pump
            self._hwm = max(self._hwm, int(m.id or 0))
            self._save_hwm()
            sent += 1
        return sent

    def run_forever(self, interval: float = 3.0, *, iterations: Optional[int] = None) -> int:
        """Poll-and-forward loop for a small daemon. ``interval`` seconds between pumps;
        ``iterations`` caps the loop (used by tests) — ``None`` runs until interrupted.
        Returns the total number of messages forwarded across the run."""
        total = 0
        n = 0
        try:
            while iterations is None or n < iterations:
                total += self.pump()
                n += 1
                if iterations is not None and n >= iterations:
                    break
                time.sleep(interval)
        except KeyboardInterrupt:
            pass
        return total
