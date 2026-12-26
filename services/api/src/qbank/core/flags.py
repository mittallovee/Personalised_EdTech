"""Feature flags: ship a feature switched off, switch it on without a new release (K-12).

A flag is a named on/off switch set by the deployment (``FEATURE_FLAGS=name1,name2`` in ``.env`` or
the server's settings). Everything off is the normal state. Rules that keep it small and safe:

- Every flag is **listed in ``KNOWN`` below** with a sentence saying what it switches. A name in
  ``FEATURE_FLAGS`` that is not listed stops the app at start-up, so a typo cannot silently leave a
  feature off (or, worse, on).
- A flag guards a **feature**, never a permission: who may do what is decided by roles and grants,
  and a flag can never widen them (AGENTS.md: never weaken permission checks).
- A route behind a flag uses ``require_flag("name")``: while it is off the route answers **404**, as
  if it did not exist. The web app asks ``GET /api/v1/features`` which flags are on and hides the
  screen.
- A flag is temporary. When a feature has shipped for good, delete its flag and its checks.

To add a flag: list it in ``KNOWN``, guard the route with ``require_flag``, have the web app look at
``features`` before showing the screen, and test both states.
"""

from collections.abc import Callable, Iterable
from typing import Protocol

from fastapi import Request

from qbank.core.errors import NotFound

# name -> what it switches.
KNOWN: dict[str, str] = {
    "ingest_legacy_doc": (
        "Accept old Word files (.doc) in Uploads; they are converted to PDF in the sandbox"
        " (M9, G-02, ADR-0028). Off until the conversion step is built and measured on the server."
    ),
    "test_builder": (
        "The quick test builder: draw published questions into a paper and print it with an answer"
        " key (M14 14i, J-01 first slice). Off until the owner switches it on."
    ),
    "original_deletion": (
        "Let an Owner or admin delete an uploaded original for good: the file, every version of it,"
        " its page pictures and its page text (M13, G-10, M13-D3). Off until"
        " infra/aws/purge-rights.tf is applied and the owner switches it on (the K-15 lawyer check"
        " was waived on 2026-12-21)."
    ),
    "dataset_copy": (
        "One-time copy of a coaching's published dataset into another: a platform admin asks, the"
        " source's Owner approves, the target's Owner accepts (M13 13f, A-08, M13-D6). Off until"
        " the owner switches it on."
    ),
}


class _HasFlags(Protocol):
    @property
    def enabled_flags(self) -> frozenset[str]: ...


def parse(text: str, known: Iterable[str] | None = None) -> frozenset[str]:
    """``"a, b"`` as a set of flag names. A name that is not in ``KNOWN`` is an error."""
    allowed = set(KNOWN if known is None else known)
    names = {part.strip() for part in text.split(",") if part.strip()}
    unknown = sorted(names - allowed)
    if unknown:
        listed = ", ".join(sorted(allowed)) or "none exist yet"
        raise ValueError(f"Unknown feature flag(s): {', '.join(unknown)}. Known flags: {listed}.")
    return frozenset(names)


def require_flag(name: str) -> Callable[[Request], None]:
    """A route dependency: the route exists only while the flag is on (otherwise 404)."""
    if name not in KNOWN:
        raise ValueError(f"Feature flag {name!r} is not listed in qbank.core.flags.KNOWN.")

    def check(request: Request) -> None:
        settings: _HasFlags = request.app.state.settings
        if name not in settings.enabled_flags:
            raise NotFound("Not available.")

    return check
