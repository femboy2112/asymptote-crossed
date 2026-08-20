"""The operator profile — the tailoring input that fills the charter's personal slots.

An :class:`OperatorProfile` is everything the public instance needs to reconstruct the shop's
shape *for a specific operator*: their north-star, the values they build by, the failure mode
the anti-drift spine is aimed at, the institution their charter is the negative of, the worker
CLIs they actually have, and their first project. It carries **nothing** about any other
operator — the founder's own profile never ships; each installer supplies their own.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# The worker CLIs the shop knows how to convene, mapped to role and provider family. An operator
# selects the subset they have installed; the roster and §III provenance follow from this.
KNOWN_WORKERS: dict[str, tuple[str, str]] = {
    "codex": ("Heavy Implementer", "GPT (OpenAI)"),
    "agy": ("Generalist Implementer", "Gemini (Google)"),
    "openclaw": ("Bulk Laborer", "DeepSeek"),
    "haiku": ("Fallback Laborer", "Claude Haiku (Anthropic)"),
    "claude": ("Orchestrator / Gavel", "Claude (Anthropic)"),
}


class ProfileError(ValueError):
    """Raised when an operator profile is missing something the templates require."""


@dataclass
class OperatorProfile:
    """Who the shop is being instantiated for. Fills the charter's ``$slots``."""

    operator: str                      # handle, e.g. a GitHub username
    operator_display: str              # display name
    company: str                       # what this instance is called
    north_star: str                    # the "dope shit that helps the world" mission, in their words
    values: list[str]                  # the values they build by (bullet list)
    failure_mode: str                  # the operator's core failure mode (the anti-drift target)
    failure_mode_short: str            # a one-word tag for it (e.g. "over-polishing", "bikeshed", "ship-too-early")
    anti_company: str                  # the institution this shop is the photographic negative of
    workers: list[str]                 # subset of KNOWN_WORKERS this operator has
    first_project: str                 # the first project's name
    first_project_goal: str            # its one-sentence goal
    values_block: str = field(default="", repr=False)  # derived; filled by validate()

    # --- validation & derived fields ---
    def validate(self) -> "OperatorProfile":
        """Check the required slots are present and normalize derived ones. Returns self."""
        required = {
            "operator": self.operator, "operator_display": self.operator_display,
            "company": self.company, "north_star": self.north_star,
            "failure_mode": self.failure_mode, "anti_company": self.anti_company,
            "first_project": self.first_project, "first_project_goal": self.first_project_goal,
        }
        missing = [k for k, v in required.items() if not (v or "").strip()]
        if missing:
            raise ProfileError(f"operator profile is missing: {', '.join(sorted(missing))}")
        if not self.values:
            raise ProfileError("operator profile needs at least one value in 'values'")
        unknown = [w for w in self.workers if w not in KNOWN_WORKERS]
        if unknown:
            raise ProfileError(
                f"unknown worker(s): {', '.join(unknown)} — known: {', '.join(KNOWN_WORKERS)}"
            )
        if not self.workers:
            raise ProfileError("operator profile needs at least one worker in 'workers'")
        if not self.failure_mode_short.strip():
            # derive a tag from the first word of the failure mode if not given
            self.failure_mode_short = (self.failure_mode.split() or ["drift"])[0].strip(".,:;").lower()
        self.values_block = "\n".join(f"- {v}" for v in self.values)
        return self

    def workers_table(self) -> str:
        """Render the roster rows for exactly the workers this operator has."""
        rows = ["| Employee | Role | Model (family) |", "|---|---|---|"]
        for w in self.workers:
            role, model = KNOWN_WORKERS[w]
            rows.append(f"| `{w}` | {role} | {model} |")
        return "\n".join(rows)

    def slots(self, *, date: str) -> dict[str, str]:
        """The substitution map for the templates."""
        self.validate()
        return {
            "operator": self.operator,
            "operator_display": self.operator_display,
            "company": self.company,
            "date": date,
            "north_star": self.north_star.strip(),
            "values_block": self.values_block,
            "failure_mode": self.failure_mode.strip(),
            "failure_mode_short": self.failure_mode_short.strip(),
            "anti_company": self.anti_company.strip(),
            "workers_table": self.workers_table(),
            "first_project": self.first_project,
            "first_project_goal": self.first_project_goal.strip(),
        }

    # --- io ---
    def to_json(self, **kw) -> str:
        d = {k: v for k, v in asdict(self).items() if k != "values_block"}
        return json.dumps(d, indent=2, ensure_ascii=False, **kw)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, d: dict) -> "OperatorProfile":
        known = {f for f in cls.__dataclass_fields__ if f != "values_block"}
        unknown = set(d) - known
        if unknown:
            raise ProfileError(f"unknown profile field(s): {', '.join(sorted(unknown))}")
        return cls(
            operator=str(d.get("operator", "")),
            operator_display=str(d.get("operator_display", "")),
            company=str(d.get("company", "")),
            north_star=str(d.get("north_star", "")),
            values=list(d.get("values", [])),
            failure_mode=str(d.get("failure_mode", "")),
            failure_mode_short=str(d.get("failure_mode_short", "")),
            anti_company=str(d.get("anti_company", "")),
            workers=list(d.get("workers", [])),
            first_project=str(d.get("first_project", "")),
            first_project_goal=str(d.get("first_project_goal", "")),
        )

    @classmethod
    def load(cls, path: str | Path) -> "OperatorProfile":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def example_profile() -> OperatorProfile:
    """A DELIBERATELY GENERIC example — a fictional operator, so the public repo carries no real
    person's self-analysis. This is the profile a new user copies and overwrites with their own."""
    return OperatorProfile(
        operator="your-handle",
        operator_display="Your Name",
        company="YourShop",
        north_star=(
            "Make genuinely useful software that respects reality and truth — no vaporware, no "
            "manufactured claims. (Replace this with your own mission, in your own words.)"
        ),
        values=[
            "Verify the path that actually ships, not a proxy for it.",
            "Say what you actually checked and where the boundary is.",
            "Blunt, kind, and exact beats polite and vague.",
        ],
        failure_mode=(
            "Describe the way YOUR projects usually fail to finish — e.g. endless polishing, "
            "premature shipping, bikeshedding, scope creep. The shop's frozen bar is aimed here."
        ),
        failure_mode_short="scope-creep",
        anti_company=(
            "Describe the exploitative institution you've seen from the inside — the one whose "
            "failure modes this shop is built to be the inverse of."
        ),
        workers=["codex", "agy", "haiku", "claude"],
        first_project="hello-asymptote",
        first_project_goal="A small, genuinely useful tool that proves the shop end to end.",
    )
