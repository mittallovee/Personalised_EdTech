"""Open blocking flags as findings (M14 design note section 5, M14-D5).

A flag is an extra ``flag.<name>`` holding ``{"blocking": true|false, "note": "..."}``. An open
blocking flag becomes the finding ``OPEN_BLOCKING_FLAG`` (level ``incomplete``) on the question, so
the publication checklist refuses it and Submit refuses it too (``service.submit``). A note-only
flag (``blocking`` false) is a label for filtering and is never a finding.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.modules.questions.extras_registry import FLAG_PREFIX
from qbank.modules.questions.findings import Finding, Level
from qbank.modules.questions.models import QuestionExtra

CODE = "OPEN_BLOCKING_FLAG"


def blocking_flags(session: Session, master_ids: list[UUID]) -> dict[UUID, list[Finding]]:
    """The open blocking flags of each question that has any, as findings, oldest key first."""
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
