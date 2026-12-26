"""M13 13f (A-08, M13-D6, D7). Asking for a copy, the two consents, and the job that copies.

1. A platform admin asks (``request_copy``): no coaching can copy another's content by itself.
2. The source's Owner approves (``approve``) after seeing the counts; the Owner's own click, not a
   platform admin acting in the coaching.
3. The target's Owner accepts (``accept``); that queues the job.
4. The job copies (``run_copy``). If it fails, or a worker died during an earlier try, everything
   it made is archived as a whole and the copy is marked failed; asking again starts afresh.

Either Owner may decline while it waits. Every step is an audit event in the coaching it concerns.
The target's screens never name the source coaching (M13-D8); this record does, for the platform.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from qbank.core.jobs import Job, JobRegistry, enqueue
from qbank.core.storage import Storage
from qbank.core.tenancy import TenantContext, apply_tenant_context
from qbank.modules.audit.public import record_event
from qbank.modules.datasetcopy.engine import copy_dataset, narrow, target_owner
from qbank.modules.datasetcopy.models import DatasetCopy
from qbank.modules.notifications.public import notify
from qbank.modules.organizations.public import active_owner, get_organization
from qbank.modules.questions.public import (
    EVERYTHING,
    QUESTION_TYPES,
    CopyScope,
    archive_batch,
    count_published,
)
from qbank.modules.taxonomy.public import read_syllabus

log = structlog.get_logger("qbank.datasetcopy")

JOB = "datasetcopy.run"
WAITING = ("REQUESTED", "APPROVED")


def _audit(
    session: Session,
    principal: Principal | None,
    row: DatasetCopy,
    action: str,
    organization_id: UUID,
    request_id: str | None,
    after: dict[str, Any] | None = None,
    back: TenantContext | None = None,
    tell: bool = False,
) -> None:
    """One audit event in ``organization_id``'s own log. With ``back`` (the caller's context), the
    event is written from inside that coaching and the caller's context restored after, because a
    coaching's log only takes rows written in its own context. With ``tell``, the coaching's Owner
    also gets a notification that links to the copy (ids and the state only, no names)."""
    if back is not None:
        session.flush()
        apply_tenant_context(
            session, TenantContext(organization_id=organization_id, user_id=back.user_id)
        )
    record_event(
        session,
        action=action,
        entity_type="dataset_copy",
        entity_id=row.id,
        organization_id=organization_id,
        actor_user_id=principal.user_id if principal else None,
        actor_is_platform=bool(principal and principal.is_platform_admin),
        request_id=request_id,
        after={"state": row.state, **(after or {})},
    )
    owner = active_owner(session, organization_id) if tell else None
    if owner is not None:
        notify(
            session,
            organization_id=organization_id,
            user_id=owner,
            kind=action,
            data={"copy_id": str(row.id), "state": row.state},
        )
    if back is not None:
        session.flush()
        apply_tenant_context(session, back)


def request_copy(
    session: Session,
    principal: Principal,
    *,
    source: UUID,
    target: UUID,
    request_id: str | None,
    scope: CopyScope = EVERYTHING,
) -> DatasetCopy:
    """A platform admin asks to copy ``source``'s published dataset into ``target``, within
    ``scope`` (M14-D6: subjects, chapters, types, with or without solutions)."""
    if not principal.is_platform_admin or principal.acting_organization_id is not None:
        raise PermissionDenied("Only a platform admin, not acting in a coaching, may ask.")
    if source == target:
        raise ValidationFailed("A coaching cannot be copied into itself.", code="COPY_SAME")
    unknown = sorted(scope.question_types - set(QUESTION_TYPES))
    if unknown:
        raise ValidationFailed(
            f"Unknown question type: {', '.join(unknown)}.", code="COPY_SCOPE_TYPE"
        )
    found = {org: get_organization(session, org) for org in (source, target)}
    if any(info is None for info in found.values()):
        raise NotFound("No such coaching.")
    open_one = session.scalar(
        select(DatasetCopy.id).where(
            DatasetCopy.source_organization_id == source,
            DatasetCopy.target_organization_id == target,
            DatasetCopy.state.in_((*WAITING, "ACCEPTED", "RUNNING")),
        )
    )
    if open_one is not None:
        raise Conflict("A copy between these two coachings is already open.", code="COPY_OPEN")
    row = DatasetCopy(
        source_organization_id=source,
        target_organization_id=target,
        source_name=found[source].display_name,  # type: ignore[union-attr]
        target_name=found[target].display_name,  # type: ignore[union-attr]
        requested_by=principal.user_id,
        scope=scope.as_json(),
    )
    session.add(row)
    session.flush()
    back = TenantContext(user_id=principal.user_id, is_platform=True)
    for org in (source, target):
        tell = org == source  # the source's Owner decides first
        _audit(
            session, principal, row, "DATASET_COPY_REQUESTED", org, request_id, back=back, tell=tell
        )
    return row


def _own(session: Session, principal: Principal, copy_id: UUID) -> DatasetCopy:
    """The copy, locked, if the caller's coaching takes part (row-level security hides others)."""
    row = session.scalars(
        select(DatasetCopy).where(DatasetCopy.id == copy_id).with_for_update()
    ).first()
    if row is None:
        raise NotFound("No such copy.")
    return row


def _require_owner(principal: Principal, organization_id: UUID) -> None:
    """The coaching's Owner, themselves: a platform admin acting in it does not count (M13-D6)."""
    if (
        principal.acting_organization_id is not None
        or principal.organization_id != organization_id
        or principal.role != "OWNER"
    ):
        raise PermissionDenied("Only the coaching's Owner may decide this.")


def source_counts(session: Session, scope: CopyScope = EVERYTHING) -> dict[str, int]:
    """What a copy of the session's coaching would bring, as counts (no names)."""
    snap = narrow(read_syllabus(session), scope)
    return {
        "questions": count_published(session, scope),
        "syllabus_items": len(snap.nodes),
        "concepts": len(snap.concepts),
        "concept_links": len(snap.edges),
        "exams": len(snap.exams),
    }


def approve(
    session: Session, principal: Principal, copy_id: UUID, *, request_id: str | None
) -> DatasetCopy:
    """The source's Owner agrees; the counts they saw are kept for the target's Owner."""
    row = _own(session, principal, copy_id)
    _require_owner(principal, row.source_organization_id)
    if row.state != "REQUESTED":
        raise Conflict("This copy is not waiting for your approval.", code="COPY_STATE")
    row.counts = source_counts(session, CopyScope.from_json(row.scope))
    row.state, row.approved_by, row.approved_at = "APPROVED", principal.user_id, datetime.now(UTC)
    row.revision += 1
    session.flush()
    _audit(
        session,
        principal,
        row,
        "DATASET_COPY_APPROVED",
        row.source_organization_id,
        request_id,
        {"counts": row.counts},
    )
    _audit(  # the target's Owner decides next: told, with the counts, never who approved
        session,
        None,  # no user id of the source in a target row (M13-D9)
        row,
        "DATASET_COPY_APPROVED",
        row.target_organization_id,
        request_id,
        {"counts": row.counts},
        back=TenantContext(organization_id=row.source_organization_id, user_id=principal.user_id),
        tell=True,
    )
    return row


def accept(
    session: Session, principal: Principal, copy_id: UUID, *, request_id: str | None
) -> DatasetCopy:
    """The target's Owner agrees; the job is queued in the target coaching."""
    row = _own(session, principal, copy_id)
    _require_owner(principal, row.target_organization_id)
    if row.state != "APPROVED":
        raise Conflict("This copy is not waiting for your acceptance.", code="COPY_STATE")
    row.state, row.accepted_by, row.accepted_at = "ACCEPTED", principal.user_id, datetime.now(UTC)
    row.revision += 1
    session.flush()
    enqueue(
        session,
        JOB,
        {"copy_id": str(row.id)},
        context=TenantContext(
            organization_id=row.target_organization_id, user_id=principal.user_id
        ),
        idempotency_key=f"dataset-copy-{row.id}",
        request_id=request_id,
        max_attempts=1,  # a failed copy is archived and asked for again, never retried (M13-D7)
    )
    _audit(session, principal, row, "DATASET_COPY_ACCEPTED", row.target_organization_id, request_id)
    return row


def decline(
    session: Session, principal: Principal, copy_id: UUID, *, request_id: str | None
) -> DatasetCopy:
    """Either Owner says no while the copy waits for them."""
    row = _own(session, principal, copy_id)
    org = principal.organization_id
    if org is None or org not in (row.source_organization_id, row.target_organization_id):
        raise PermissionDenied("Only the coaching's Owner may decide this.")
    _require_owner(principal, org)
    if row.state not in WAITING:
        raise Conflict("This copy is no longer waiting.", code="COPY_STATE")
    row.state, row.declined_by = "DECLINED", principal.user_id
    row.revision += 1
    session.flush()
    _audit(session, principal, row, "DATASET_COPY_DECLINED", org, request_id)
    return row


def copied_note(when: datetime) -> str:
    """The label every copied question carries (M13-D8), without the source's name."""
    return f"Copied dataset, {when.day} {when:%b %Y}"


def run_copy(database: Database, storage: Storage, session: Session, job: Job) -> None:
    """The job: copy, then record the counts; on any failure archive what was made (M13-D7)."""
    copy_id = UUID(job.payload["copy_id"])
    row = session.get(DatasetCopy, copy_id)
    if row is None or row.state not in ("ACCEPTED", "RUNNING"):
        return  # declined, finished or not ours: nothing to do
    source, target = row.source_organization_id, row.target_organization_id
    crashed = row.state == "RUNNING"  # an earlier try stopped half-way
    if not crashed:
        with database.transaction(TenantContext(organization_id=target)) as marking:
            marking.get(DatasetCopy, copy_id).state = "RUNNING"  # type: ignore[union-attr]
    failure: str | None = "WORKER_STOPPED" if crashed else None
    result: dict[str, Any] = {}
    if failure is None:
        try:
            report = copy_dataset(
                database,
                storage,
                source=source,
                target=target,
                batch=copy_id,
                note=copied_note(datetime.now(UTC)),
                scope=CopyScope.from_json(row.scope),
            )
            result = {"syllabus": report.syllabus, "questions": dict(report.questions)}
        except Exception as exc:  # any failure: archive, never leave half a copy (M13-D7)
            log.warning("dataset_copy_failed", copy_id=str(copy_id), error=type(exc).__name__)
            failure = getattr(exc, "code", None) or type(exc).__name__
    session.refresh(row)
    if failure is not None:
        with database.transaction(TenantContext(organization_id=target)) as cleanup:
            archived = archive_batch(cleanup, target_owner(cleanup, target), copy_id)
        result = {"archived": archived}
    row.state = "FAILED" if failure else "DONE"
    row.failure, row.result, row.finished_at = failure, result, datetime.now(UTC)
    row.revision += 1
    session.flush()
    note = {"failure": failure} if failure else None
    _audit(session, None, row, f"DATASET_COPY_{row.state}", target, job.request_id, note, tell=True)
    _audit(  # the source's Owner sees how their approval ended, never what the target is called
        session,
        None,
        row,
        f"DATASET_COPY_{row.state}",
        source,
        job.request_id,
        note,
        back=job.tenant_context,
    )


def register_jobs(registry: JobRegistry, database: Database, storage: Storage) -> None:
    registry.register(JOB, lambda session, job: run_copy(database, storage, session, job))
