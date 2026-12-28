"""Open blocking flags as findings (M14 design note section 5, M14-D5).

A flag is an extra ``flag.<name>`` holding ``{"blocking": true|false, "note": "..."}``. An open
blocking flag becomes the finding ``OPEN_BLOCKING_FLAG`` (level ``incomplete``) on the question, so
the publication checklist refuses it and Submit refuses it too (``service.submit``). A note-only
flag (``blocking`` false) is a label for filtering and is never a finding.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from qbank.modules.questions.extras_registry import FLAG_PREFIX
from qbank.modules.questions.findings import Finding, Level
from qbank.modules.questions.models import QuestionExtra

CODE = "OPEN_BLOCKING_FLAG"


def blocking_flags(session: Session, master_ids: list[UUID]) -> dict[UUID, list[Finding]]:
    """The open blocking flags of each question that has any, as findings, in key order."""
    if not master_ids:
        return {}
    rows = session.execute(
        select(QuestionExtra.master_id, QuestionExtra.key, QuestionExtra.value)
        .where(
            QuestionExtra.master_id.in_(master_ids),
            QuestionExtra.key.like(FLAG_PREFIX + "%"),
            QuestionExtra.value["blocking"].astext == "true",
        )
        .order_by(QuestionExtra.key)
    ).all()
    found: dict[UUID, list[Finding]] = {}
    for master_id, key, value in rows:
        note = str(value.get("note") or "").strip()
        message = f"Flag {key[len(FLAG_PREFIX) :]} is open" + (f": {note}" if note else ".")
        found.setdefault(master_id, []).append(
            Finding(f"extras.{key}", CODE, Level.INCOMPLETE, message)
        )
    return found


@dataclass(frozen=True, slots=True)
class FlagMark:
    """One flag on a question, as a list shows it: its name and whether it blocks publishing."""

    name: str
    blocking: bool


def flag_marks(session: Session, master_ids: list[UUID]) -> dict[UUID, list[FlagMark]]:
    """Every flag of each question that has any, by name (M14 14j: the chips in the bank)."""
    if not master_ids:
        return {}
    rows = session.execute(
        select(QuestionExtra.master_id, QuestionExtra.key, QuestionExtra.value)
        .where(QuestionExtra.master_id.in_(master_ids), QuestionExtra.key.like(FLAG_PREFIX + "%"))
        .order_by(QuestionExtra.key)
    ).all()
    found: dict[UUID, list[FlagMark]] = {}
    for master_id, key, value in rows:
        blocking = isinstance(value, dict) and value.get("blocking") is True
        found.setdefault(master_id, []).append(FlagMark(key[len(FLAG_PREFIX) :], blocking))
    return found


def flag_counts(session: Session, masters: Select[Any]) -> list[tuple[str, int, int]]:
    """How many of ``masters`` (a query of question ids) carry each flag, and how many of those
    block publishing: ``(name, questions, blocking)``, the most used first."""
    blocking = QuestionExtra.value["blocking"].astext == "true"
    rows = session.execute(
        select(
            QuestionExtra.key,
            func.count(),
            func.count().filter(blocking),
        )
        .where(QuestionExtra.key.like(FLAG_PREFIX + "%"), QuestionExtra.master_id.in_(masters))
        .group_by(QuestionExtra.key)
        .order_by(func.count().desc(), QuestionExtra.key)
    ).all()
    return [(key[len(FLAG_PREFIX) :], int(n), int(b)) for key, n, b in rows]
