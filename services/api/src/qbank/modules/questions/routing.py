"""Reviewer routing (Q-07): which subjects go to which reviewer, and how fast each one decides.

An assignment is a view, not a permission: it narrows what "my subjects" shows and nothing else.
Speed is measured from the append-only decisions: the time from the step before (the moment the
version started waiting) to the reviewer's decision.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.permissions import Action, may_see_review_queue, require
from qbank.modules.audit.public import record_event
from qbank.modules.organizations.public import find_active_membership
from qbank.modules.questions.domain.workflow import Step
from qbank.modules.questions.models import ReviewDecision, ReviewerSubject
from qbank.modules.taxonomy.public import syllabus_of

SPEED_DAYS = 30
# Steps a reviewer takes; sending in and starting a correction are an author's.
_REVIEW_STEPS = (Step.PASS_QC.value, Step.APPROVE.value, Step.PUBLISH.value, Step.RETURN.value)


@dataclass(frozen=True, slots=True)
class Reviewer:
    user_id: UUID
    subject_ids: list[UUID]
    decisions: int  # in the last SPEED_DAYS days
    median_hours: float | None


def _organization(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such reviewer.")
    return organization_id


def my_subjects(session: Session, principal: Principal) -> tuple[UUID, ...]:
    if not may_see_review_queue(principal):
        return ()
    return tuple(
        session.scalars(
            select(ReviewerSubject.subject_id).where(
                ReviewerSubject.organization_id == _organization(principal),
                ReviewerSubject.user_id == principal.user_id,
            )
        )
    )


def list_reviewers(session: Session, principal: Principal) -> list[Reviewer]:
    """Everyone with a subject or a recent decision. For admins: speed is about people."""
    require(principal, Action.MANAGE_REVIEW_SETTINGS)
    organization_id = _organization(principal)
    subjects: dict[UUID, list[UUID]] = {}
    for user_id, subject_id in session.execute(
        select(ReviewerSubject.user_id, ReviewerSubject.subject_id)
        .where(ReviewerSubject.organization_id == organization_id)
        .order_by(ReviewerSubject.subject_id)
    ).all():
        subjects.setdefault(user_id, []).append(subject_id)

    waited_since = (
        func.lag(ReviewDecision.created_at)
        .over(partition_by=ReviewDecision.version_id, order_by=ReviewDecision.flow_revision)
        .label("since")
    )
    steps = (
        select(
            ReviewDecision.actor_id, ReviewDecision.step, ReviewDecision.created_at, waited_since
        )
        .where(ReviewDecision.organization_id == organization_id)
        .subquery()
    )
    hours = func.extract("epoch", steps.c.created_at - steps.c.since) / 3600
    speed = {
        actor: (int(count), None if median is None else float(median))
        for actor, count, median in session.execute(
            select(steps.c.actor_id, func.count(), func.percentile_cont(0.5).within_group(hours))
            .where(
                steps.c.step.in_(_REVIEW_STEPS),
                steps.c.created_at >= datetime.now(UTC) - timedelta(days=SPEED_DAYS),
            )
            .group_by(steps.c.actor_id)
        ).all()
    }
    return [
        Reviewer(user_id, subjects.get(user_id, []), *speed.get(user_id, (0, None)))
        for user_id in sorted({*subjects, *speed}, key=str)
    ]


def set_subjects(
    session: Session,
    principal: Principal,
    user_id: UUID,
    subject_ids: list[UUID],
    *,
    request_id: str | None,
) -> None:
    """Replace one member's subjects; an empty list takes them all away."""
    require(principal, Action.MANAGE_REVIEW_SETTINGS)
    organization_id = _organization(principal)
    membership = find_active_membership(session, user_id)
    if membership is None or membership.organization_id != organization_id:
        raise NotFound("No such member.")
    wanted = sorted(set(subject_ids), key=str)
    if any(syllabus_of(session, subject) is None for subject in wanted):
        raise NotFound("No such subject.")
    mine = (
        ReviewerSubject.organization_id == organization_id,
        ReviewerSubject.user_id == user_id,
    )
    before = sorted(
        str(s) for s in session.scalars(select(ReviewerSubject.subject_id).where(*mine))
    )
    session.execute(delete(ReviewerSubject).where(*mine))
    session.add_all(
        ReviewerSubject(organization_id=organization_id, user_id=user_id, subject_id=subject)
        for subject in wanted
    )
    session.flush()
    record_event(
        session,
        action="REVIEWER_SUBJECTS_CHANGED",
        entity_type="user",
        entity_id=user_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"subject_ids": before},
        after={"subject_ids": [str(s) for s in wanted]},
    )
