"""Read, set and delete the extras of one question (M14 design note section 5, L-02).

Extras are working notes outside the question's text, so they have no ETag and no frozen copy:
the last write wins, and every change is audited with the old and new value. Only admins and the
Owner (and a platform admin acting in the coaching) may read or change them for now; the question
must exist in this coaching, which row-level security also enforces.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.permissions import Action, require
from qbank.modules.audit.public import record_event
from qbank.modules.questions.extras_registry import SOURCES, check_key, check_value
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
