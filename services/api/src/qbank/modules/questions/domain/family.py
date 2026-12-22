"""Question ancestry (L-06). Only the first edge determines the question's origin."""

from collections.abc import Callable
from uuid import UUID

MAX_LINKS = 50


def family_facts(
    question_id: UUID,
    lookup: Callable[[UUID], tuple[UUID | None, str | None] | None],
) -> tuple[UUID | None, str]:
    """A missing question gives None, an existing root gives (None, None)."""
    seen: set[UUID] = set()
    current = question_id
    origin = "ORIGINAL"
    for depth in range(MAX_LINKS + 1):
        if current in seen:
            break
        seen.add(current)
        link = lookup(current)
        if link is None:
            break
        source, kind = link
        if source is None and kind is None:
            return current, origin
        if kind is None or kind not in ("TRANSLATION", "VARIANT"):
            break
        if depth == 0:
            origin = kind
        if source is None:
            break
        current = source
    return None, origin
