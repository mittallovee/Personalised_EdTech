"""Routes for a coaching's settings: the answer limits (M3 design note §5.4, D-03) and the review
rules (M8 design note §6.1, E-03)."""

from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.etag import IfMatchHeader, etag
from qbank.modules.questions import review_settings
from qbank.modules.questions import settings_service as service
from qbank.modules.questions.limits import FIELDS
from qbank.modules.questions.rules import DEFAULT_RULES
from qbank.modules.questions.schemas import (
    AnswerRulesOut,
    ExamLimits,
    ReviewSettingsOut,
    SaveAnswerRules,
    SaveReviewSettings,
    SettingBounds,
)

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Only the Owner and admins (`PERMISSION_DENIED`)"}
}


def _text(value: int | Decimal) -> int | str:
    """A whole number as it is; a decimal as text with two decimals, never as a float."""
    return value if isinstance(value, int) else f"{value:.2f}"


def _out(view: service.SettingsView) -> AnswerRulesOut:
    return AnswerRulesOut(
        revision=view.revision,
        built_in={name: _text(getattr(DEFAULT_RULES, name)) for name in FIELDS},
        bounds={
            name: SettingBounds(kind=field.kind, low=_text(field.low), high=_text(field.high))
            for name, field in FIELDS.items()
        },
        defaults=view.defaults,
        exams=[ExamLimits(exam_id=UUID(key), values=values) for key, values in view.exams.items()],
    )


@router.get(
    "/answer-rules",
    summary="The answer limits of the coaching",
    description="Owner and admins. The built-in values, the widest range each setting may take,"
    " and what this coaching changed (for itself and for particular exams). The ETag is for the"
    " save. A changed limit never rewrites a saved revision; it only changes what the findings"
    " say.",
    responses=_DENIED,
)
def get_answer_rules(
    principal: CurrentPrincipal,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
) -> AnswerRulesOut:
    with database.transaction(principal.tenant_context) as session:
        result = _out(service.get_settings(session, principal))
    response.headers["ETag"] = etag(result.revision)
    return result


@router.put(
    "/answer-rules",
    summary="Change the answer limits of the coaching",
    description="Owner and admins. Send everything that differs from the built-in values, with the"
    ' ETag you last read in `If-Match` (`"rev-0"` before the first save); a save from a stale'
    " screen is refused (412). A minimum above its maximum, a value outside its bounds, an unknown"
    " setting or an exam that is not this coaching's is refused with every problem listed"
    " (`ANSWER_RULES_INVALID`). The change is written to the audit log.",
    responses={
        **_DENIED,
        412: {"description": "Changed since you read it; reload (`REVISION_STALE`)"},
        422: {"description": "Some limits cannot be used; `details.problems` lists them"},
        428: {"description": "`If-Match` is missing (`IF_MATCH_REQUIRED`)"},
    },
)
def save_answer_rules(
    body: SaveAnswerRules,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> AnswerRulesOut:
    with database.transaction(principal.tenant_context) as session:
        view = service.save_settings(
            session,
            principal,
            body.defaults,
            body.exams,
            if_match=if_match,
            request_id=request.state.request_id,
        )
        result = _out(view)
    response.headers["ETag"] = etag(result.revision)
    return result


def _review_out(view: review_settings.ReviewSettingsView) -> ReviewSettingsOut:
    return ReviewSettingsOut(
        revision=view.revision,
        reviewer_must_differ=view.reviewer_must_differ,
        can_qc=view.can_qc,
        can_approve=view.can_approve,
    )


@router.get(
    "/review",
    summary="The review rules of the coaching",
    description="Owner and admins. Whether the reviewer must differ from the person who sent a"
    " question in (E-03), and how many active members can pass QC and approve. The ETag is for the"
    " save.",
    responses=_DENIED,
)
def get_review_settings(
    principal: CurrentPrincipal,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
) -> ReviewSettingsOut:
    with database.transaction(principal.tenant_context) as session:
        result = _review_out(review_settings.get_settings(session, principal))
    response.headers["ETag"] = etag(result.revision)
    return result


@router.put(
    "/review",
    summary="Change the review rules of the coaching",
    description="Owner and admins. With `reviewer_must_differ` on, the person who sent a version"
    " for review may not pass QC on it or approve it (`REVIEWER_IS_AUTHOR`); they may still"
    ' withdraw it. Send the ETag you last read in `If-Match` (`"rev-0"` before the first save).'
    " Turning it on is refused while fewer than two people can pass QC or fewer than two can"
    " approve, since nothing could then be published (`REVIEW_SETTING_WOULD_BLOCK`, with the"
    " counts in `details`). Turning it off is always allowed. The change is written to the audit"
    " log.",
    responses={
        **_DENIED,
        409: {"description": "Too few reviewers to turn it on (`REVIEW_SETTING_WOULD_BLOCK`)"},
        412: {"description": "Changed since you read it; reload (`REVISION_STALE`)"},
        428: {"description": "`If-Match` is missing (`IF_MATCH_REQUIRED`)"},
    },
)
def save_review_settings(
    body: SaveReviewSettings,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> ReviewSettingsOut:
    with database.transaction(principal.tenant_context) as session:
        result = _review_out(
            review_settings.save_settings(
                session,
                principal,
                reviewer_must_differ=body.reviewer_must_differ,
                if_match=if_match,
                request_id=request.state.request_id,
            )
        )
    response.headers["ETag"] = etag(result.revision)
    return result
