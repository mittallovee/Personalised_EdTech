"""One action on many questions at once (D-17, M8 design note 6.2).

Each question goes through the same service function as the single action, so permissions, state
rules, findings and audit events cannot differ. Each runs in its own savepoint (a
sub-transaction), so one refusal undoes only that question. A preview is the same run, rolled back
by the caller.
"""

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import (
    AppError,
    NotFound,
    PermissionDenied,
    PreconditionFailed,
    PreconditionRequired,
)
from qbank.core.idempotency import claim
from qbank.core.ids import new_id
from qbank.core.permissions import Action, require
from qbank.modules.audit.public import entity_actions, record_event
from qbank.modules.questions import service
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.models import QuestionMaster

MAX_ITEMS = 100
_ENTITY_TYPE = "question_bulk"
_AUDIT_ACTION = "BULK_ACTION"


class BulkAction(StrEnum):
    LABELS = "labels"
    SUBMIT = "submit"
    ARCHIVE = "archive"
    RESTORE = "restore"


class Outcome(StrEnum):
    OK = "OK"
    SKIPPED = "SKIPPED"  # the question is not in a state for this action
    FAILED = "FAILED"  # you may not, or it changed since you looked


# Refusals about the person or what they last read; every other refusal is about the question.
_FAILURES = (NotFound, PermissionDenied, PreconditionFailed, PreconditionRequired)


@dataclass(frozen=True, slots=True)
class Item:
    question_id: UUID
    if_match: str | None = None  # the working revision's ETag; submit needs it


@dataclass(frozen=True, slots=True)
class LabelChange:
    """What bulk label editing sets on every item."""

    labels: Mapping[str, object]
    add_concepts: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ItemResult:
    question_id: str
    outcome: Outcome
    reason: str | None = None
    message: str | None = None
    # A preview of submit says which working copy it looked at; the real run sends it back.
    etag: str | None = None


def _apply(
    session: Session,
    principal: Principal,
    action: BulkAction,
    item: Item,
    request_id: str | None,
    change: LabelChange | None,
    preview: bool,
) -> ItemResult:
    done = ItemResult(str(item.question_id), Outcome.OK)
    try:
        with session.begin_nested():
            if action is BulkAction.LABELS:
                wanted = change or LabelChange({})
                if service.set_labels(
                    session,
                    principal,
                    item.question_id,
                    wanted.labels,
                    add_concepts=wanted.add_concepts,
                    request_id=request_id,
                ):
                    return done
                return ItemResult(
                    done.question_id,
                    Outcome.SKIPPED,
                    "NO_CHANGE",
                    "These labels are already so.",
                )
            if action is BulkAction.SUBMIT:
                if_match = item.if_match
                if if_match is None and preview:
                    if_match = service.working_etag(session, principal, item.question_id)
                service.submit(
                    session,
                    principal,
                    item.question_id,
                    if_match=if_match,
                    request_id=request_id,
                )
                return ItemResult(done.question_id, Outcome.OK, etag=if_match)
            archive = action is BulkAction.ARCHIVE
            # Locked before the service's own lock, to tell "changed" from "was already so".
            archived_at = session.execute(
                select(QuestionMaster.archived_at)
                .where(QuestionMaster.id == item.question_id)
                .with_for_update()
            ).first()
            service.set_archived(
                session, principal, item.question_id, archive, request_id=request_id
            )
            if archived_at is not None and (archived_at[0] is not None) == archive:
                return ItemResult(
                    done.question_id,
                    Outcome.SKIPPED,
                    "ALREADY_ARCHIVED" if archive else "NOT_ARCHIVED",
                    "This question is already archived."
                    if archive
                    else "This question is not archived.",
                )
            return done
    except AppError as error:
        # A published version never changes (ADR-0020): say what to do instead (M8-D4).
        if (
            action is BulkAction.LABELS
            and error.code == "QUESTION_NOT_EDITABLE"
            and (error.details or {}).get("state") == State.PUBLISHED
        ):
            return ItemResult(
                done.question_id,
                Outcome.SKIPPED,
                "PUBLISHED_START_CORRECTION",
                "This question is published. Start a correction first.",
            )
        outcome = Outcome.FAILED if isinstance(error, _FAILURES) else Outcome.SKIPPED
        return ItemResult(done.question_id, outcome, error.code, error.message)


def run(
    session: Session,
    principal: Principal,
    action: BulkAction,
    items: Sequence[Item],
    *,
    request_id: str | None,
    change: LabelChange | None = None,
    preview: bool = False,
) -> list[ItemResult]:
    """Do ``action`` to each item; the results are in the order asked for.

    The questions are locked in id order, so two bulk runs over the same ones cannot deadlock.
    """
    require(principal, Action.CREATE_QUESTIONS)
    results = {
        item.question_id: _apply(session, principal, action, item, request_id, change, preview)
        for item in sorted(items, key=lambda item: item.question_id)
    }
    return [results[item.question_id] for item in items]


def run_once(
    session: Session,
    principal: Principal,
    action: BulkAction,
    items: Sequence[Item],
    *,
    key: str | None,
    request_id: str | None,
    change: LabelChange | None = None,
) -> list[ItemResult]:
    """``run`` for real, with one ``BULK_ACTION`` summary event. A retry with the same
    ``Idempotency-Key`` and body returns the first results, read back from that event, and does
    nothing again."""
    require(principal, Action.CREATE_QUESTIONS)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise NotFound("No such question.")
    bulk_id = new_id()
    if key is not None:
        claimed = claim(
            session,
            actor_user_id=principal.user_id,
            operation=f"questions.bulk.{action}",
            key=key,
            body={
                "organization_id": organization_id,
                "items": [asdict(item) for item in items],
                **({} if change is None else {"change": asdict(change)}),
            },
            new_resource_id=bulk_id,
        )
        if claimed != bulk_id:
            [event] = entity_actions(
                session,
                organization_id=organization_id,
                entity_type=_ENTITY_TYPE,
                entity_id=claimed,
                actions=(_AUDIT_ACTION,),
            )
            stored = (event.after or {})["results"]
            return [ItemResult(**{**row, "outcome": Outcome(row["outcome"])}) for row in stored]
    results = run(session, principal, action, items, request_id=request_id, change=change)
    record_event(
        session,
        action=_AUDIT_ACTION,
        entity_type=_ENTITY_TYPE,
        entity_id=bulk_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "action": action.value,
            "key": key,
            "counts": {o.value: sum(r.outcome is o for r in results) for o in Outcome},
            "results": [asdict(result) for result in results],
        },
    )
    return results
