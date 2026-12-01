"""A coaching's review settings: the reviewer must differ from the submitter (M8 design note
§6.1, E-03, decisions M8-D1 and M8-D2).

One small row per coaching, made on the first save and changed under ``If-Match``, like the answer
limits. The step check reads it on every step, so a change applies to the next step anyone takes;
nothing already reviewed is touched.
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, PreconditionFailed
from qbank.core.etag import etag, require_if_match
from qbank.core.permissions import Action, Grant, require
from qbank.modules.audit.public import record_event
from qbank.modules.organizations.public import grant_holder_count
from qbank.modules.questions.domain.workflow import State, Step
from qbank.modules.questions.models import QuestionVersion, ReviewDecision, ReviewSettings

ENTITY_TYPE = "review_settings"
# Below this many people able to QC (or to approve), the rule would stop all publishing (M8-D2).
FEWEST_REVIEWERS = 2
# The states in which a version waits for QC or approval: the only ones the rule changes.
_UNDER_REVIEW = frozenset({State.IN_REVIEW.value, State.QC_PASSED.value})


@dataclass(frozen=True, slots=True)
class ReviewSettingsView:
    revision: int  # 0 until the coaching first saves
    reviewer_must_differ: bool
    can_qc: int  # active members who may pass QC (Owner and admins included)
    can_approve: int


def reviewer_must_differ(session: Session) -> bool:
    """Is the rule on for the coaching in the tenant context (row-level security picks it)?"""
    return bool(session.scalars(select(ReviewSettings.reviewer_must_differ)).first())


def barred_reviewer(session: Session, version: QuestionVersion) -> UUID | None:
    """Who may not pass QC on or approve this version: the person who last submitted it, when the
    coaching requires a different reviewer; otherwise None. Read from the append-only decisions,
    so a resubmission after a return names whoever sent it in that time."""
    if version.state not in _UNDER_REVIEW or not reviewer_must_differ(session):
        return None
    return session.scalars(
        select(ReviewDecision.actor_id)
        .where(ReviewDecision.version_id == version.id, ReviewDecision.step == Step.SUBMIT.value)
        .order_by(ReviewDecision.flow_revision.desc())
        .limit(1)
    ).first()


def _counts(session: Session, organization_id: UUID) -> tuple[int, int]:
    return (
        grant_holder_count(session, organization_id, Grant.QC.value),
        grant_holder_count(session, organization_id, Grant.APPROVE.value),
    )


def _organization(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise PreconditionFailed("No coaching to read settings for.")
    return organization_id


def get_settings(session: Session, principal: Principal) -> ReviewSettingsView:
    require(principal, Action.MANAGE_REVIEW_SETTINGS)
    organization_id = _organization(principal)
    row = session.scalars(select(ReviewSettings)).first()
    can_qc, can_approve = _counts(session, organization_id)
    return ReviewSettingsView(
        row.revision if row else 0, bool(row and row.reviewer_must_differ), can_qc, can_approve
    )


def save_settings(
    session: Session,
    principal: Principal,
    *,
    reviewer_must_differ: bool,
    if_match: str | None,
    request_id: str | None,
) -> ReviewSettingsView:
    """Turn the rule on or off. ``if_match`` is the ETag last read (``"rev-0"`` before the first
    save). Turning it on is refused while it would leave nobody able to review someone's work."""
    require(principal, Action.MANAGE_REVIEW_SETTINGS)
    organization_id = _organization(principal)
    row = session.scalars(select(ReviewSettings).with_for_update()).first()
    require_if_match(if_match, row.revision if row is not None else 0)
    can_qc, can_approve = _counts(session, organization_id)
    if reviewer_must_differ and min(can_qc, can_approve) < FEWEST_REVIEWERS:
        raise Conflict(
            "At least two people must be able to pass QC, and two to approve, before the reviewer"
            " can be required to differ from the person who sent the question in. Otherwise"
            " nothing could be published.",
            code="REVIEW_SETTING_WOULD_BLOCK",
            details={"can_qc": can_qc, "can_approve": can_approve},
        )
    before = bool(row and row.reviewer_must_differ)
    if row is None:
        row = ReviewSettings(
            organization_id=organization_id,
            reviewer_must_differ=reviewer_must_differ,
            revision=1,
            updated_by=principal.user_id,
        )
        try:
            with session.begin_nested():
                session.add(row)
                session.flush()
        except IntegrityError:  # another admin saved the first version at the same moment
            raise PreconditionFailed(
                "Someone else changed this in the meantime. Reload it and try again.",
                details={"current_etag": etag(1)},
            ) from None
    else:
        row.reviewer_must_differ = reviewer_must_differ
        row.revision += 1
        row.updated_by = principal.user_id
        session.flush()
    record_event(
        session,
        action="REVIEW_SETTINGS_CHANGED",
        entity_type=ENTITY_TYPE,
        entity_id=organization_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"reviewer_must_differ": before},
        after={"reviewer_must_differ": reviewer_must_differ},
    )
    return ReviewSettingsView(row.revision, reviewer_must_differ, can_qc, can_approve)
