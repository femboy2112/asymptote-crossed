"""`asymptote.company` — the generalized bootstrap: reconstruct the shop's shape, tailored.

The public instance ships the *loom*, not the founder's tapestry. :func:`bootstrap` weaves an
installing operator a complete company — a tailored charter, roster, backlog, and a first
project with a Frozen Acceptance Spec — from the shipped organs plus their own
:class:`OperatorProfile`. The universal laws reconstruct identically for everyone; the
north-star, the named failure mode, and the anti-company are the installer's own, so nothing of
any other operator's self-analysis ever ships.
"""
from .bootstrap import bootstrap, interview, main
from .profile import KNOWN_WORKERS, OperatorProfile, ProfileError, example_profile
from .render import materialize, render_company

__all__ = [
    "bootstrap",
    "interview",
    "main",
    "OperatorProfile",
    "ProfileError",
    "KNOWN_WORKERS",
    "example_profile",
    "render_company",
    "materialize",
]
