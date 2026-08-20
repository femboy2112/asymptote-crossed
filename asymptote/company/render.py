"""Render an :class:`OperatorProfile` into a full company tree — pure, then materialized.

:func:`render_company` is a pure function: profile → ``{relative_path: file_contents}``. It
touches no disk, so a test asserts the whole tree's content without a filesystem. :func:`materialize`
is the only part that writes, and it refuses to clobber an existing tree unless told to.
"""
from __future__ import annotations

from pathlib import Path
from string import Template

from . import templates
from .profile import OperatorProfile


def render_company(profile: OperatorProfile, *, date: str) -> dict[str, str]:
    """Profile → a map of relative path → rendered file contents. Pure and deterministic."""
    slots = profile.slots(date=date)

    def R(tmpl: str) -> str:
        return Template(tmpl).safe_substitute(slots)

    proj = profile.first_project
    return {
        "CHARTER.md": R(templates.CHARTER),
        "README.md": R(templates.COMPANY_README),
        "ROSTER.md": R(templates.ROSTER),
        "BACKLOG.md": R(templates.BACKLOG),
        "operator_profile.json": profile.to_json() + "\n",
        f"projects/{proj}/README.md": R(templates.PROJECT_README),
        f"projects/{proj}/FROZEN_ACCEPTANCE_SPEC.md": R(templates.FAS),
        f"projects/{proj}/vNext/backlog.md": R(templates.VNEXT_BACKLOG),
    }


def materialize(files: dict[str, str], dest: str | Path, *, overwrite: bool = False) -> list[Path]:
    """Write a rendered file-map under ``dest``. Returns the paths written, sorted.

    Refuses to overwrite an existing file unless ``overwrite=True`` — a bootstrap should never
    silently stomp an operator's real work.
    """
    dest = Path(dest)
    written: list[Path] = []
    # collision check first — all-or-nothing, so a half-written tree never results
    if not overwrite:
        clashes = [str(dest / rel) for rel in files if (dest / rel).exists()]
        if clashes:
            raise FileExistsError(
                "refusing to overwrite existing file(s): "
                + ", ".join(sorted(clashes)[:5])
                + (" …" if len(clashes) > 5 else "")
                + " (pass overwrite=True / --force to replace)"
            )
    for rel, content in files.items():
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    return sorted(written)
