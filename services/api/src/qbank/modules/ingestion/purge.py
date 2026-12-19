"""Deleting an uploaded original for good (M13 13c, G-10; M13-D3 and M13-D4).

What a purge removes: the file **and every stored version of it**, the page pictures, thumbnails
and figure crops of its pages, and the **text** of its pages. What it keeps: the questions made from
it, the candidates and their decisions (open candidates are closed as "source deleted"), the file's
row (name, size, who, when), and the audit log.

It runs as a background job, so a slow cloud call never holds a request, and it is safe to repeat:
the files go first, then in one transaction the pages, the open candidates and the file's mark. If
the job stops half way, the pages still name every file, so the next run finds and removes the rest.

This module only builds in the open: the route that asks for a purge and the confirmation screen
come in the next slices, behind the flag ``original_deletion``.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

import structlog
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, ValidationFailed
from qbank.core.ids import new_id
from qbank.core.jobs import Job, JobHandler, JobRegistry, PermanentJobError, enqueue
from qbank.core.permissions import Action, require
from qbank.core.storage import NotAllowed, Storage
from qbank.modules.audit.public import record_event
from qbank.modules.ingestion.models import (
    IngestCandidate,
    IngestCandidateEvent,
    IngestFile,
    IngestPage,
)
from qbank.modules.ingestion.public import PURGE_JOB
from qbank.modules.ingestion.service import get_file

log = structlog.get_logger("qbank.ingest.purge")

# A file still being made or read is left alone; the person cancels it first.
PURGEABLE_STATES = ("READY", "DONE", "PARTIAL", "FAILED", "CANCELLED")
SOURCE_DELETED = "The source file was deleted."


@dataclass(frozen=True, slots=True)
class PurgeCounts:
    """What deleting an original would remove and keep: the numbers the warning shows."""

    pages: int  # pages whose pictures and text go
    picture_files: int  # stored pictures: page images, thumbnails and figure crops
    text_pages: int  # pages that hold text
    bytes: int  # the original plus its counted page pictures (pages not counted are left out)
    open_candidates: int  # still waiting for a decision: closed as "source deleted"
    questions_kept: int  # questions made from this file: they all stay


def _keys(file: IngestFile, pages: Iterable[IngestPage]) -> list[str]:
    """Every stored file that belongs to this original: the original, then its pictures."""
    keys = [file.storage_key, *picture_keys(pages)]
    return list(dict.fromkeys(keys))  # once each, in order


def picture_keys(pages: Iterable[IngestPage]) -> list[str]:
    keys: list[str] = []
    for page in pages:
        keys += [key for key in (page.image_key, page.thumb_key) if key]
        for figure in page.figures:
            key = figure.get("key")
            if isinstance(key, str):
                keys.append(key)
    return keys


def purge_counts(session: Session, file: IngestFile) -> PurgeCounts:
    pages = list(session.scalars(select(IngestPage).where(IngestPage.file_id == file.id)))
    open_candidates, kept = session.execute(
        select(
            func.count(IngestCandidate.id).filter(IngestCandidate.state == "NEW"),
            func.count(IngestCandidate.id).filter(IngestCandidate.question_id.is_not(None)),
        ).where(IngestCandidate.file_id == file.id)
    ).one()
    return PurgeCounts(
        pages=len(pages),
        picture_files=len(set(picture_keys(pages))),
        text_pages=sum(1 for page in pages if page.text),
        bytes=file.byte_size + sum(page.image_bytes or 0 for page in pages),
        open_candidates=int(open_candidates),
        questions_kept=int(kept),
    )


BACKUPS_NOTE = "Backups keep this file until they expire, up to 6 months."


def preview_purge(
    session: Session, principal: Principal, file_id: UUID
) -> tuple[IngestFile, PurgeCounts, bool]:
    """What a deletion would remove and keep, and whether it may be asked for now."""
    require(principal, Action.PURGE_ORIGINAL)
    row = get_file(session, principal, file_id)
    can = row.purged_at is None and row.purge_requested_at is None and row.state in PURGEABLE_STATES
    return row, purge_counts(session, row), can


def request_purge(
    session: Session,
    principal: Principal,
    file_id: UUID,
    *,
    confirm_name: str,
    request_id: str | None,
) -> tuple[IngestFile, PurgeCounts]:
    """Ask for the deletion: check, mark the file, queue the job, write the audit event.

    The person must type the file's name (checked here, not only on the screen). Asking again while
    the job has not finished is allowed: it queues the job again, which is safe.
    """
    require(principal, Action.PURGE_ORIGINAL)
    row = get_file(session, principal, file_id)
    if confirm_name.strip() != row.file_name:
        raise ValidationFailed(
            "Type the file's name exactly as shown to confirm.", code="INGEST_PURGE_NAME_MISMATCH"
        )
    if row.purged_at is not None:
        raise Conflict("This original has already been deleted.", code="INGEST_ALREADY_PURGED")
    if row.state not in PURGEABLE_STATES:
        raise Conflict(
            "Wait until this document has finished, or cancel it, before deleting it.",
            code="INGEST_PURGE_BUSY",
        )
    counts = purge_counts(session, row)
    session.execute(
        update(IngestFile)
        .where(IngestFile.id == file_id, IngestFile.purge_requested_at.is_(None))
        .values(purge_requested_at=func.now())
    )
    session.refresh(row)
    enqueue(
        session,
        PURGE_JOB,
        {"file_id": str(file_id)},
        context=principal.tenant_context,
        idempotency_key=f"{file_id}-purge-{new_id()}",
        request_id=request_id,
        max_attempts=5,
    )
    record_event(
        session,
        action="ORIGINAL_DELETE_REQUESTED",
        entity_type="ingest_file",
        entity_id=file_id,
        organization_id=row.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "file_name": row.file_name,
            "pages": counts.pages,
            "open_candidates": counts.open_candidates,
            "questions_kept": counts.questions_kept,
        },
    )
    return row, counts


def _close_open_candidates(session: Session, file: IngestFile, actor: UUID | None) -> int:
    open_rows = list(
        session.scalars(
            select(IngestCandidate).where(
                IngestCandidate.file_id == file.id, IngestCandidate.state == "NEW"
            )
        )
    )
    for candidate in open_rows:
        candidate.state, candidate.reject_reason = "REJECTED", SOURCE_DELETED
        candidate.decided_by, candidate.updated_at = actor, func.now()
        candidate.revision += 1
        session.add(
            IngestCandidateEvent(
                organization_id=candidate.organization_id,
                candidate_id=candidate.id,
                actor_user_id=actor,
                action="REJECTED",
                detail={"reason": SOURCE_DELETED, "source_deleted": True},
            )
        )
    return len(open_rows)


def purge_handler(storage: Storage) -> JobHandler:
    def handle(session: Session, job: Job) -> None:
        try:
            file_id = UUID(str(job.payload.get("file_id")))
        except ValueError:
            raise PermanentJobError("the job names no file") from None
        row = session.scalars(select(IngestFile).where(IngestFile.id == file_id)).one_or_none()
        if row is None:
            raise PermanentJobError("no such file in this coaching")
        if row.purged_at is not None or row.purge_requested_at is None:
            return  # already done, or never asked for: nothing to do (idempotent)
        pages = list(session.scalars(select(IngestPage).where(IngestPage.file_id == file_id)))
        counts = purge_counts(session, row)
        removed = 0
        try:
            for key in _keys(row, pages):
                removed += storage.purge(key)
        except NotAllowed as problem:
            log.error("ingest_purge_not_allowed", file_id=str(file_id))
            raise PermanentJobError(
                "The server may not delete old file versions. Apply infra/aws/purge-rights.tf,"
                " then ask for the deletion again."
            ) from problem
        closed = _close_open_candidates(session, row, job.created_by)
        session.execute(delete(IngestPage).where(IngestPage.file_id == file_id))
        session.execute(
            update(IngestFile)
            .where(IngestFile.id == file_id)
            .values(purged_at=func.now(), updated_at=func.now())
        )
        record_event(
            session,
            action="ORIGINAL_PURGED",
            entity_type="ingest_file",
            entity_id=file_id,
            organization_id=row.organization_id,
            actor_user_id=job.created_by,
            request_id=job.request_id,
            after={
                "file_name": row.file_name,
                "copies_removed": removed,
                "pages": counts.pages,
                "open_candidates_closed": closed,
                "questions_kept": counts.questions_kept,
            },
        )

    return handle


def register_jobs(registry: JobRegistry, storage: Storage) -> None:
    registry.register(PURGE_JOB, purge_handler(storage))
