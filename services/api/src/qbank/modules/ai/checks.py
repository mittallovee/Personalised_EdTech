"""The two-model answer check (Q-01): two different models solve a question on their own, and a
disagreement with the stored key is listed for a reviewer. Nothing in the question changes.

Both are ordinary SOLVE runs, marked as tests (never applied), so budget, cost and history work as
for any run. A model never sees the stored answer, and has no fallback: its answer must be its own.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from qbank.core.permissions import Action, may_see_review_queue, require
from qbank.core.secretbox import Keyring
from qbank.modules.ai.answer_compare import answers_agree
from qbank.modules.ai.models import AnswerCheck
from qbank.modules.ai.names import Mode, Operation
from qbank.modules.ai.orchestrator import ProviderFactory, RunView, run_operation
from qbank.modules.ai.settings import usable_model
from qbank.modules.audit.public import record_event
from qbank.modules.questions.public import read_for_ai

MOST_LISTED = 100


@dataclass(frozen=True, slots=True)
class CheckView:
    check: AnswerCheck
    changed_since: bool  # the question has been edited after the check read it


def _organization(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such question.")
    return organization_id


def check_answer(
    database: Database,
    principal: Principal,
    keyring: Keyring | None,
    providers: ProviderFactory,
    *,
    question_id: UUID,
    model_ids: tuple[UUID, UUID],
    request_id: str | None,
) -> CheckView:
    require(principal, Action.USE_AI)
    organization_id = _organization(principal)
    with database.transaction(principal.tenant_context) as session:
        content = read_for_ai(session, principal, question_id).content
        key = content.get("answer")
        if not isinstance(key, dict) or not any(key.get(k) for k in _KEY_FIELDS):
            raise ValidationFailed(
                "Set the correct answer before checking it.", code="AI_CHECK_NEEDS_KEY"
            )
        # Both are looked at first, so nothing is paid for when the second cannot be used.
        names = [usable_model(session, organization_id, m).model_id for m in model_ids]
        if names[0].lower() == names[1].lower():
            raise ValidationFailed("Choose two different models.", code="AI_CHECK_NEEDS_TWO_MODELS")

    def solve(model_id: UUID) -> RunView:
        return run_operation(
            database,
            principal,
            keyring,
            providers,
            question_id=question_id,
            operation=Operation.SOLVE,
            model_id=model_id,
            mode=Mode.NOW,
            test=True,
            fallbacks=False,
            request_id=request_id,
        )

    first, second = solve(model_ids[0]).run, solve(model_ids[1]).run
    question_type = str(content.get("question_type"))
    answers = []
    for name, run in zip(names, (first, second), strict=True):
        output = (run.result or {}).get("output") if run.status == "SUCCEEDED" else None
        answer = output.get("answer") if isinstance(output, dict) else None
        answers.append(
            {
                "model": name,
                "answer": answer,
                "agrees": None if answer is None else answers_agree(question_type, key, answer),
            }
        )
    same_text = first.question_revision == second.question_revision
    # One clear disagreement is enough for a person to look, even if the other model failed.
    if any(a["agrees"] is False for a in answers):
        outcome = "DISAGREES"
    elif same_text and all(a["agrees"] for a in answers):
        outcome = "AGREES"
    else:
        outcome = "UNFINISHED"

    with database.transaction(principal.tenant_context) as session:
        check = AnswerCheck(
            organization_id=organization_id,
            question_id=question_id,
            question_revision_id=first.question_revision_id,
            question_revision=first.question_revision,
            requested_by=principal.user_id,
            run_a_id=first.id,
            run_b_id=second.id,
            outcome=outcome,
            detail={"question_type": question_type, "key": key, "answers": answers},
        )
        session.add(check)
        session.flush()
        _audit(session, principal, check, "ANSWER_CHECKED", {"outcome": outcome}, request_id)
        return _view(session, principal, check)


_KEY_FIELDS = ("option_id", "option_ids", "value", "lower")


def _view(session: Session, principal: Principal, check: AnswerCheck) -> CheckView:
    now = read_for_ai(session, principal, check.question_id)
    changed = (now.revision_id, now.revision) != (
        check.question_revision_id,
        check.question_revision,
    )
    return CheckView(check, changed)


def _audit(
    session: Session,
    principal: Principal,
    check: AnswerCheck,
    action: str,
    after: dict[str, object],
    request_id: str | None,
) -> None:
    record_event(
        session,
        action=action,
        entity_type="question",
        entity_id=check.question_id,
        organization_id=check.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None,
        after={"check_id": str(check.id), **after},
    )


def _require_reviewer(principal: Principal) -> None:
    if not may_see_review_queue(principal):
        raise PermissionDenied("Only reviewers can see the answers that disagree.")


def list_open(session: Session, principal: Principal) -> list[CheckView]:
    """Disagreements nobody has closed, newest first. One whose question this person may not open
    (someone's private draft) is left out."""
    _require_reviewer(principal)
    rows = session.scalars(
        select(AnswerCheck)
        .where(
            AnswerCheck.organization_id == _organization(principal),
            AnswerCheck.outcome == "DISAGREES",
            AnswerCheck.resolved_at.is_(None),
        )
        .order_by(AnswerCheck.created_at.desc(), AnswerCheck.id.desc())
        .limit(MOST_LISTED)
    )
    found = []
    for check in rows:
        try:
            found.append(_view(session, principal, check))
        except NotFound:
            continue
    return found


def resolve(
    session: Session,
    principal: Principal,
    check_id: UUID,
    note: str,
    *,
    request_id: str | None,
) -> CheckView:
    """A reviewer has looked: close it, saying why. It does not change the question."""
    _require_reviewer(principal)
    check = session.scalars(
        select(AnswerCheck)
        .where(AnswerCheck.id == check_id, AnswerCheck.organization_id == _organization(principal))
        .with_for_update()
    ).first()
    if check is None:
        raise NotFound("No such check.")
    view = _view(session, principal, check)  # not found if the question is not theirs to open
    if check.outcome != "DISAGREES" or check.resolved_at is not None:
        raise Conflict("This check is already closed.", code="AI_CHECK_CLOSED")
    check.resolved_by = principal.user_id
    check.resolved_at = datetime.now(UTC)
    check.resolution_note = note
    session.flush()
    _audit(session, principal, check, "ANSWER_CHECK_RESOLVED", {"note": note}, request_id)
    return view
