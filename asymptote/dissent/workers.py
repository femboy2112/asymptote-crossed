"""Workers — the hands that do the job and voice the dissent.

A :class:`Worker` is any callable identity that turns a prompt into text. The wrapper
depends only on this tiny interface, so the dissent logic is fully unit-testable offline
with a :class:`ScriptedWorker`, while the real cross-provider crew (agy / codex / openclaw
/ haiku) drives it live through :class:`CliWorker` subprocess adapters.

Provenance matters (charter §III): the four CLI workers span four providers — Anthropic
(haiku), OpenAI (codex), Google (agy), DeepSeek (openclaw) — which is the company's
genuine independence asset. Each adapter's argv is a Phase-0-VERIFIED headless recipe;
the gotchas (agy's tripwire flag, openclaw's cwd wandering) are encoded here so they are
not re-discovered the hard way.

Trust boundary: a worker's stdout is a CLAIM, never ground truth (openclaw once reported
"5 passed" over an empty dir). The wrapper/harness verifies; it never takes the worker's
word (charter §V, κ/φ/σ).
"""
from __future__ import annotations

import os
import subprocess
import uuid
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol, Sequence, runtime_checkable


class WorkerError(RuntimeError):
    """A worker invocation failed (nonzero exit, timeout, transport)."""


@runtime_checkable
class Worker(Protocol):
    name: str
    provider: str

    def run(self, prompt: str, *, timeout: int = 300) -> str:
        """Return the worker's textual response to ``prompt`` (may raise WorkerError)."""
        ...


# --- deterministic worker for tests / offline dogfood -------------------------------

@dataclass
class ScriptedWorker:
    """A deterministic Worker. ``script`` is either a list of responses (consumed in
    order) or a callable ``prompt -> response``. Lets us unit-test the wrapper without
    touching a live API."""

    name: str = "scripted"
    provider: str = "test"
    script: object = field(default_factory=list)
    _i: int = 0

    def run(self, prompt: str, *, timeout: int = 300) -> str:
        s = self.script
        if callable(s):
            return s(prompt)
        if isinstance(s, (list, tuple)):
            if self._i >= len(s):
                raise WorkerError(f"ScriptedWorker {self.name!r} ran out of scripted responses")
            out = s[self._i]
            self._i += 1
            return out
        raise WorkerError("ScriptedWorker.script must be a list or a callable")


# --- live subprocess adapters (VERIFIED Phase-0 recipes) ----------------------------

@dataclass
class CliWorker:
    """Subprocess adapter around a headless CLI. ``argv_builder(prompt) -> [argv...]``.

    Epistemic status: Observed (each recipe ran clean once in Phase 0 + golden-verified),
    NOT unit-tested here (that would require a live API). The wrapper's logic is what the
    test suite covers; these adapters are exercised in the CLI and the live dogfood.
    """

    name: str
    provider: str
    argv_builder: Callable[[str], Sequence[str]]
    env: Optional[dict] = None
    cwd: Optional[str] = None

    def run(self, prompt: str, *, timeout: int = 300) -> str:
        argv = list(self.argv_builder(prompt))
        environ = dict(os.environ)
        if self.env:
            environ.update(self.env)
        try:
            proc = subprocess.run(
                argv,
                capture_output=True,
                text=True,
                timeout=timeout,  # dead-man timer: silence is a failure signal, not success
                cwd=self.cwd,
                env=environ,
            )
        except subprocess.TimeoutExpired as e:
            raise WorkerError(f"{self.name} timed out after {timeout}s") from e
        except FileNotFoundError as e:
            raise WorkerError(f"{self.name}: CLI not found on PATH ({argv[0]!r})") from e
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[-600:]
            raise WorkerError(f"{self.name} exited {proc.returncode}: {tail}")
        return proc.stdout


def _haiku_argv(prompt: str) -> list[str]:
    # VERIFIED: `claude -p "<prompt>" --model haiku`. Text-only elicitation needs no edits.
    return ["claude", "-p", prompt, "--model", "haiku"]


def _codex_argv(prompt: str) -> list[str]:
    # VERIFIED: `codex exec --skip-git-repo-check -s read-only "<prompt>"` (text-only mode).
    return ["codex", "exec", "--skip-git-repo-check", "-s", "read-only", prompt]


def _agy_argv(prompt: str) -> list[str]:
    # VERIFIED: `agy -p "<prompt>"`. NEVER pass --dangerously-skip-permissions (trips the
    # local Claude Code safety classifier). Text-only elicitation needs no --add-dir.
    return ["agy", "-p", prompt]


def _openclaw_argv(prompt: str) -> list[str]:
    # VERIFIED live 2026-08-20: `openclaw agent --local --agent main --session-key <key>
    # --message "<prompt>"`. Isolation is the per-invocation session key. GOTCHA: openclaw's
    # provider auth lives in its DEFAULT state dir (~/.openclaw); pointing OPENCLAW_STATE_DIR
    # at a fresh empty dir yields `missing-provider-auth` (a fresh store has no credentials).
    # So for text elicitation we do NOT override the state dir — the session key isolates runs
    # and we only read stdout anyway.
    key = f"dissent-{uuid.uuid4().hex[:8]}"
    return ["openclaw", "agent", "--local", "--agent", "main", "--session-key", key, "--message", prompt]


_REGISTRY: dict[str, tuple[str, Callable[[str], Sequence[str]]]] = {
    "haiku": ("anthropic", _haiku_argv),
    "codex": ("openai", _codex_argv),
    "agy": ("google", _agy_argv),
    "openclaw": ("deepseek", _openclaw_argv),
}

WORKER_NAMES = tuple(_REGISTRY)


def build_worker(name: str) -> CliWorker:
    """Construct a live CLI worker by name (one of WORKER_NAMES)."""
    if name not in _REGISTRY:
        raise ValueError(f"unknown worker {name!r}; choose from {', '.join(WORKER_NAMES)}")
    provider, argv = _REGISTRY[name]
    # openclaw runs on its default (authenticated) state dir — see _openclaw_argv: confining it
    # to a fresh dir breaks provider auth, and the per-invocation session key already isolates
    # runs. No per-worker env override is needed for text elicitation.
    return CliWorker(name=name, provider=provider, argv_builder=argv, env=None)


def provider_of(name: str) -> str:
    return _REGISTRY[name][0] if name in _REGISTRY else "unknown"
