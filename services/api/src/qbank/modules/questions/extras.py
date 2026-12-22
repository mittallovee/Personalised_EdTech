"""Read, set and delete the extras of one question (M14 design note section 5, L-02).

Extras are working notes outside the question's text, so they have no ETag and no frozen copy:
the last write wins, and every change is audited with the old and new value. Only admins and the
Owner (and a platform admin acting in the coaching) may read or change them for now; the question
must exist in this coaching, which row-level security also enforces.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.permissions import Action, require
from qbank.modules.audit.public import record_event
from qbank.modules.questions.extras_filter import ExtraFilter, conditions
from qbank.modules.questions.extras_registry import (
    LABELS,
    SOURCES,
    Kind,
    check_key,
    check_value,
    is_copied,
)
from qbank.modules.questions.models import QuestionExtra, QuestionMaster

ENTITY_TYPE = "question"


@dataclass(frozen=True)
class Extra:
    key: str
    value: Any
    source: str
    batch_id: UUID | None
    set_by: UUID | None
    set_at: datetime


def _view(row: QuestionExtra) -> Extra:
    return Extra(row.key, row.value, row.source, row.batch_id, row.set_by, row.set_at)


def _master(session: Session, principal: Principal, question_id: UUID) -> QuestionMaster:
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    master = session.get(QuestionMaster, question_id)
    if master is None:
        raise NotFound("No such question.")
    return master


def list_extras(session: Session, principal: Principal, question_id: UUID) -> list[Extra]:
    master = _master(session, principal, question_id)
    rows = session.scalars(
        select(QuestionExtra)
        .where(QuestionExtra.master_id == master.id)
        .order_by(QuestionExtra.key)
    )
    return [_view(row) for row in rows]


def put_extra(
    session: Session,
    principal: Principal,
    question_id: UUID,
    key: str,
    value: Any,
    *,
    source: str = "PERSON",
    batch_id: UUID | None = None,
    request_id: str | None = None,
) -> Extra:
    """Set one extra, replacing the old value. Refuses an unknown key or a value of the wrong
    shape (``EXTRA_KEY_UNKNOWN``, ``EXTRA_VALUE_INVALID``) before anything is written."""
    master = _master(session, principal, question_id)
    return _write_extra(session, principal, master, key, value, source, batch_id, request_id)


def copy_variant_labels(
    session: Session,
    principal: Principal,
    source: QuestionMaster,
    target: QuestionMaster,
    request_id: str | None,
) -> None:
    """Carry registered labels from an opened source to the caller's new draft (M14-D8)."""
    require(principal, Action.CREATE_QUESTIONS)
    org = principal.tenant_context.organization_id
    if source.organization_id != org or target.organization_id != org:
        raise NotFound("No such question.")
    if target.created_by != principal.user_id or source.id == target.id:
        raise NotFound("No such question.")
    keys = [key for key in LABELS if is_copied(key)]
    rows = session.execute(
        select(QuestionExtra.key, QuestionExtra.value).where(
            QuestionExtra.organization_id == org,
            QuestionExtra.master_id == source.id,
            QuestionExtra.key.in_(keys),
        )
    )
    for key, value in rows:
        _write_extra(session, principal, target, key, value, "PERSON", None, request_id)


def _write_extra(
    session: Session,
    principal: Principal,
    master: QuestionMaster,
    key: str,
    value: Any,
    source: str,
    batch_id: UUID | None,
    request_id: str | None,
) -> Extra:
    check_key(key)
    stored = check_value(key, value)
    if source not in SOURCES:
        raise ValueError(f"unknown source {source!r}")
    key_of = (master.organization_id, master.id, key)
    before = session.get(QuestionExtra, key_of)
    old = None if before is None else before.value
    fields = {"value": stored, "source": source, "batch_id": batch_id, "set_by": principal.user_id}
    session.execute(
        insert(QuestionExtra)
        .values(organization_id=master.organization_id, master_id=master.id, key=key, **fields)
        .on_conflict_do_update(
            index_elements=["organization_id", "master_id", "key"],
            set_={**fields, "set_at": func.now()},
        )
    )
    row = session.get(QuestionExtra, key_of, populate_existing=True)
    if row is None:  # just written, so only a bug gets here
        raise NotFound("No such extra.", code="EXTRA_NOT_FOUND")
    _audit(session, principal, master, "QUESTION_EXTRA_SET", key, old, stored, request_id)
    return _view(row)


def delete_extra(
    session: Session,
    principal: Principal,
    question_id: UUID,
    key: str,
    *,
    request_id: str | None = None,
) -> None:
    master = _master(session, principal, question_id)
    row = session.get(QuestionExtra, (master.organization_id, master.id, key))
    if row is None:
        raise NotFound("This question has no such extra.", code="EXTRA_NOT_FOUND")
    old = row.value
    session.delete(row)
    session.flush()
    _audit(session, principal, master, "QUESTION_EXTRA_DELETED", key, old, None, request_id)


def _audit(
    session: Session,
    principal: Principal,
    master: QuestionMaster,
    action: str,
    key: str,
    old: Any,
    new: Any,
    request_id: str | None,
) -> None:
    record_event(
        session,
        action=action,
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=master.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None if old is None else {"key": key, "value": old},
        after=None if new is None else {"key": key, "value": new},
    )


SAMPLE = 5


@dataclass(frozen=True)
class DeletePreview:
    key: str
    count: int
    sample: list[str]  # codes of a few of the questions
    deleted: bool


def _matching(
    session: Session, key: str, filter_: ExtraFilter
) -> tuple[int, list[str], list[UUID]]:
    """The questions that match the filter and have this extra: how many, a few codes, their ids."""
    rows = session.execute(
        select(QuestionMaster.id, QuestionMaster.code)
        .join(
            QuestionExtra,
            (QuestionExtra.master_id == QuestionMaster.id)
            & (QuestionExtra.organization_id == QuestionMaster.organization_id),
        )
        .where(QuestionExtra.key == key, *conditions(filter_))
        .order_by(QuestionMaster.code)
    ).all()
    return len(rows), [code for _, code in rows[:SAMPLE]], [row_id for row_id, _ in rows]


def delete_where(
    session: Session,
    principal: Principal,
    key: str,
    filter_: ExtraFilter,
    *,
    dry_run: bool,
    confirm_count: int | None,
    request_id: str | None = None,
) -> DeletePreview:
    """Delete one extra key from every question that matches ``filter_`` (a filter is required).

    With ``dry_run`` nothing changes: it answers how many questions would lose the key and a few
    codes. A real run must repeat that count (``confirm_count``); if the set changed meanwhile it
    refuses (``EXTRA_COUNT_MISMATCH``) so the person looks again. One audit event for the call.
    """
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    check_key(key)
    if filter_.is_empty():
        raise ValidationFailed(
            "Say which questions: give at least one filter.", code="EXTRA_FILTER_REQUIRED"
        )
    count, sample, ids = _matching(session, key, filter_)
    if dry_run:
        return DeletePreview(key, count, sample, deleted=False)
    if confirm_count != count:
        raise Conflict(
            f"{count} questions match now; type that number to go ahead.",
            code="EXTRA_COUNT_MISMATCH",
            details={"count": count},
        )
    if ids:
        # The filter is applied again by the statement itself, so an extra that changed since the
        # count was taken is not deleted; if fewer rows go than were counted, nothing is deleted.
        still_match = select(QuestionMaster.id).where(
            QuestionMaster.id.in_(ids), *conditions(filter_)
        )
        result = session.execute(
            delete(QuestionExtra).where(
                QuestionExtra.key == key, QuestionExtra.master_id.in_(still_match)
            )
        )
        gone = cast(CursorResult[Any], result).rowcount
        if gone != count:
            raise Conflict(
                f"{gone} questions match now; look again and type that number to go ahead.",
                code="EXTRA_COUNT_MISMATCH",
                details={"count": gone},
            )
    record_event(
        session,
        action="QUESTION_EXTRAS_DELETED_BY_FILTER",
        entity_type="question_extra",
        entity_id=None,
        organization_id=principal.tenant_context.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"key": key, "count": count, "sample": sample},
        after={
            "filter": {
                "extra": [f"{k}:{v}" for k, v in filter_.equals],
                "has_extra": list(filter_.has),
                "flag": list(filter_.flags),
                "no_flag": list(filter_.no_flags),
            }
        },
    )
    return DeletePreview(key, count, sample, deleted=True)


def used_tags(session: Session, principal: Principal, key: str, limit: int = 50) -> list[str]:
    """The tags already used under a TAGS label in this coaching, most used first, so the screen
    can suggest them. ``check_key`` refuses a key that is not a registered tags label."""
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    label = LABELS.get(key)
    if label is None or label.kind is not Kind.TAGS:
        raise ValidationFailed(f"{key} is not a label that holds tags.", code="EXTRA_KEY_UNKNOWN")
    rows = session.execute(
        text(
            "SELECT tag, count(*) AS n FROM question_extras,"
            " jsonb_array_elements_text(value) AS tag WHERE key = :key"
            " GROUP BY tag ORDER BY n DESC, tag LIMIT :limit"
        ),
        {"key": key, "limit": limit},
    )
    return [row[0] for row in rows]
