"""Using the answer key: a person copies a key line's answer into a candidate (M9 9h, G-07).

The match of 9g is a suggestion beside the candidate. Here a **person** decides to use it, one
candidate at a time, or "all that are clear" after a preview. Either way the new answer goes through
the same checks as a typed one (``candidates.set_content``), is recorded as an event on the
candidate, and never touches a candidate that has been decided. A key line the person may not see is
never used on their behalf.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, ValidationFailed
from qbank.core.etag import require_if_match
from qbank.modules.audit.public import record_event
from qbank.modules.ingestion import candidates, pairing
from qbank.modules.ingestion.extract.schema import answer_from_text, text_blocks
from qbank.modules.ingestion.models import IngestCandidate
from qbank.modules.ingestion.service import get_file, may_see_all

MOST_RESULTS = 500


def _line_for(session: Session, principal: Principal, row: IngestCandidate) -> pairing.KeyLine:
    """The key line this candidate matched, if the person may use it."""
    line = pairing.keys_for(session, [row]).get(row.id)
    if row.pairing not in ("MATCHED", "CONFLICT") or line is None:
        raise Conflict("This question has no clear key line to use.", code="INGEST_KEY_NOT_MATCHED")
    if not may_see_all(principal) and line.uploaded_by != principal.user_id:
        raise Conflict(
            "The key line is in a file you may not see, so you cannot use it.",
            code="INGEST_KEY_NOT_VISIBLE",
        )
    return line


def _new_content(
    row: IngestCandidate, line: pairing.KeyLine, include_solution: bool
) -> dict[str, Any]:
    kind = row.content.get("question_type")
    text = line.entry.answer_text
    answer, _ = answer_from_text(str(kind), text, digits_are_options=True) if kind else (None, [])
    if answer is None:
        raise ValidationFailed(
            f"The key's answer ({text or 'none'}) cannot be read as an answer to this question.",
            code="INGEST_KEY_ANSWER_UNREADABLE",
        )
    content = {**row.content, "answer": answer}
    if include_solution and line.entry.solution_text:
        content["solution"] = text_blocks(line.entry.solution_text)
    return content


def use_key(
    session: Session,
    principal: Principal,
    candidate_id: UUID,
    *,
    include_solution: bool,
    if_match: str | None,
) -> IngestCandidate:
    """Copy the matched key line's answer (and, if asked, its solution) into the candidate."""
    row = candidates.get_candidate(session, principal, candidate_id)
    require_if_match(if_match, row.revision)
    candidates.open_or_refuse(row)
    line = _line_for(session, principal, row)
    previous = row.content.get("answer")
    content = _new_content(row, line, include_solution)
    candidates.set_content(
        session,
        principal,
        row,
        content,
        "KEY_USED",
        entry_id=str(line.entry.id),
        key_answer=line.entry.answer_text,
        previous_answer=previous,
        solution=bool(include_solution and line.entry.solution_text),
    )
    return row


@dataclass(frozen=True, slots=True)
class Outcome:
    candidate: IngestCandidate
    result: str  # APPLIED, WOULD_APPLY or SKIPPED
    reason: str | None


def use_all_clear(
    session: Session,
    principal: Principal,
    file_id: UUID,
    *,
    dry_run: bool,
    include_solution: bool,
    request_id: str | None,
) -> list[Outcome]:
    """Use the key's answer on every open question of a file where it is clear and the page printed
    none. With ``dry_run`` nothing changes: it says what would. Everything else is listed with the
    reason it was left (a conflict, an unclear match, an answer the page already printed, ...)."""
    get_file(session, principal, file_id)  # the same visibility as the file
    run_id = next(iter(pairing.latest_runs(session, [file_id]).values()), None)
    if run_id is None:
        return []
    rows = list(
        session.scalars(
            select(IngestCandidate)
            .where(IngestCandidate.run_id == run_id, IngestCandidate.state == "NEW")
            .order_by(IngestCandidate.page_no, IngestCandidate.ordinal)
            .limit(MOST_RESULTS)
        )
    )
    keys = pairing.keys_for(session, rows)
    out: list[Outcome] = []
    for row in rows:
        reason = _why_not(principal, row, keys.get(row.id))
        if reason is not None:
            out.append(Outcome(row, "SKIPPED", reason))
            continue
        line = keys[row.id]
        try:
            content = _new_content(row, line, include_solution)
        except ValidationFailed:
            out.append(Outcome(row, "SKIPPED", "KEY_ANSWER_UNREADABLE"))
            continue
        if dry_run:
            out.append(Outcome(row, "WOULD_APPLY", None))
            continue
        candidates.set_content(
            session,
            principal,
            row,
            content,
            "KEY_USED",
            entry_id=str(line.entry.id),
            key_answer=line.entry.answer_text,
            previous_answer=row.content.get("answer"),
            solution=bool(include_solution and line.entry.solution_text),
            bulk=True,
        )
        out.append(Outcome(row, "APPLIED", None))
    if not dry_run:
        record_event(
            session,
            action="INGEST_KEYS_USED",
            entity_type="ingest_file",
            entity_id=file_id,
            organization_id=principal.tenant_context.organization_id,
            actor_user_id=principal.user_id,
            actor_is_platform=principal.is_platform_admin,
            request_id=request_id,
            after={"applied": sum(1 for o in out if o.result == "APPLIED"), "of": len(out)},
        )
    return out


def _why_not(
    principal: Principal, row: IngestCandidate, line: pairing.KeyLine | None
) -> str | None:
    """Why the key is not used on this candidate by "use all that are clear", or None if it is."""
    if row.pairing != "MATCHED":
        return row.pairing  # CONFLICT, AMBIGUOUS or NONE: a person looks at each of these
    if line is None:
        return "NO_KEY_LINE"
    if not may_see_all(principal) and line.uploaded_by != principal.user_id:
        return "KEY_NOT_VISIBLE"
    if row.content.get("answer") is not None:
        return "PAGE_HAS_ITS_OWN_ANSWER"
    return None
