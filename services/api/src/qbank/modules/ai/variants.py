"""Make variants: asking the AI for new questions that test the same idea (M11 11f, H-11; design
note §8, M11-D9, M11-D10).

A person asks for up to 10 variants of a question they may read, in groups of "how many, which
format, which difficulty", with one instruction text, and a model that answers in the structured
form. The cost is shown first (``dry_run``). Starting records the request and its variants and
queues a job; the job asks the model once per variant (``variants_job``). What comes back is a
**proposal**: nothing is created until the person applies it (11g), and nothing is ever submitted
or published by the AI.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.ids import new_id
from qbank.core.jobs import enqueue
from qbank.core.permissions import Action, is_allowed, require
from qbank.modules.ai.metered import check_model, estimate_cost
from qbank.modules.ai.operations.base import require_rule_checks
from qbank.modules.ai.variant_models import VariantItem, VariantRequest
from qbank.modules.ai.variants_prompt import MOST_INSTRUCTION, PROMPT_VERSION, build_request
from qbank.modules.audit.public import record_event
from qbank.modules.questions.public import QUESTION_TYPES, create_variant, read_for_ai

VARIANTS_JOB = "ai.variants"
MOST_VARIANTS = 10  # in one request (Phase 2 plan, P-24)
GOING = ("QUEUED", "RUNNING")


@dataclass(frozen=True, slots=True)
class Group:
    count: int
    question_type: str | None = None
    difficulty: int | None = None


@dataclass(frozen=True, slots=True)
class Estimate:
    variants: int
    estimate_usd: Decimal | None  # the most it could cost; None when the price is unknown


def _targets(groups: list[Group], source: dict[str, Any]) -> list[tuple[str, int | None]]:
    """One (format, difficulty) per variant, in order, after checking the groups."""
    if not groups:
        raise ValidationFailed("Ask for at least one variant.", code="VARIANTS_NONE")
    total = sum(group.count for group in groups)
    if any(group.count < 1 for group in groups) or total > MOST_VARIANTS:
        raise ValidationFailed(
            f"Ask for 1 to {MOST_VARIANTS} variants in all.", code="VARIANTS_TOO_MANY"
        )
    targets: list[tuple[str, int | None]] = []
    for group in groups:
        kind = group.question_type or str(source.get("question_type") or "")
        if kind not in QUESTION_TYPES:
            raise ValidationFailed(
                "A variant can only be one of the question formats.", code="VARIANTS_FORMAT"
            )
        if group.difficulty is not None and not 1 <= group.difficulty <= 10:
            raise ValidationFailed("Difficulty is 1 to 10.", code="VARIANTS_DIFFICULTY")
        targets.extend([(kind, group.difficulty)] * group.count)
    return targets


def _organization(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission checks already refuse this
        raise NotFound("No such question.")
    return organization_id


def start_variants(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    model_id: UUID,
    groups: list[Group],
    instruction: str,
    dry_run: bool,
    request_id: str | None,
) -> tuple[Estimate, VariantRequest | None]:
    """The estimate, and (unless ``dry_run``) the request, started."""
    require(principal, Action.USE_AI)
    require(principal, Action.CREATE_QUESTIONS)
    organization_id = _organization(principal)
    instruction = instruction.strip()
    if len(instruction) > MOST_INSTRUCTION:
        raise ValidationFailed(
            f"The instruction is at most {MOST_INSTRUCTION} characters.",
            code="VARIANTS_INSTRUCTION_TOO_LONG",
        )
    source = read_for_ai(session, principal, question_id)  # "not found" if it may not be read
    require_rule_checks(source.content)
    targets = _targets(groups, source.content)
    model = check_model(session, organization_id, model_id)
    total: Decimal | None = Decimal(0)
    for kind, difficulty in targets:
        request = build_request(
            model_id=model.model_id,
            source=source.content,
            question_type=kind,
            difficulty=difficulty,
            instruction=instruction,
        )
        cost = estimate_cost(model, request)
        total = None if total is None or cost is None else total + cost
    estimate = Estimate(len(targets), total)
    if dry_run:
        return estimate, None
    row = VariantRequest(
        id=new_id(),
        organization_id=organization_id,
        source_master_id=source.question_id,
        source_revision_id=source.revision_id,
        source_revision=source.revision,
        source_version_number=source.version_number,
        requested_by=principal.user_id,
        model_ref=model.id,
        instruction=instruction,
        groups=[
            {"count": g.count, "question_type": g.question_type, "difficulty": g.difficulty}
            for g in groups
        ],
        prompt_version=PROMPT_VERSION,
        state="QUEUED",
        proposed=0,
        dropped={},
        cost_usd=Decimal(0),
    )
    try:
        with session.begin_nested():
            session.add(row)
            session.flush()
    except IntegrityError:
        raise Conflict(
            "You already have variants of this question being made. Wait for them, or cancel.",
            code="VARIANTS_ALREADY_GOING",
        ) from None
    for number, (kind, difficulty) in enumerate(targets, start=1):
        session.add(
            VariantItem(
                organization_id=organization_id,
                request_id=row.id,
                item_no=number,
                question_type=kind,
                difficulty=difficulty,
                state="PENDING",
            )
        )
    session.flush()
    enqueue(
        session,
        VARIANTS_JOB,
        {"request": str(row.id)},
        context=principal.tenant_context,
        idempotency_key=str(row.id),
        request_id=request_id,
    )
    record_event(
        session,
        action="VARIANT_REQUEST_STARTED",
        entity_type="question",
        entity_id=source.question_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "request_id": str(row.id),
            "variants": len(targets),
            "model": model.model_id,
            "estimate_usd": format(total, "f") if total is not None else None,
        },
    )
    return estimate, row


def _readable(session: Session, principal: Principal, request_id: UUID) -> VariantRequest:
    """The request, for its requester or an admin; anyone else gets "not found"."""
    row = session.get(VariantRequest, request_id)
    if row is None or row.organization_id != principal.tenant_context.organization_id:
        raise NotFound("No such request.")
    if row.requested_by != principal.user_id and not is_allowed(
        principal, Action.MANAGE_AI_SETTINGS
    ):
        raise NotFound("No such request.")
    return row


def get_request(
    session: Session, principal: Principal, request_id: UUID
) -> tuple[VariantRequest, list[VariantItem]]:
    row = _readable(session, principal, request_id)
    items = list(
        session.scalars(
            select(VariantItem)
            .where(VariantItem.request_id == row.id)
            .order_by(VariantItem.item_no)
        )
    )
    return row, items


def cancel_request(session: Session, principal: Principal, request_id: UUID) -> VariantRequest:
    """Stop the variants not yet asked for. The one being asked finishes. Harmless when ended."""
    row = _readable(session, principal, request_id)
    locked = session.scalars(
        select(VariantRequest).where(VariantRequest.id == row.id).with_for_update()
    ).one()
    if locked.state in GOING:
        locked.state, locked.finished_at = "CANCELLED", datetime.now(UTC)
        for item in session.scalars(
            select(VariantItem).where(
                VariantItem.request_id == row.id, VariantItem.state == "PENDING"
            )
        ):
            item.state, item.reason = "FAILED", "CANCELLED"
    return locked


@dataclass(frozen=True, slots=True)
class AppliedVariant:
    item_no: int
    status: str  # APPLIED, OUT_OF_DATE, NEEDS_REVIEW, NOT_PROPOSED
    question_id: UUID | None
    code: str | None


def apply_variants(
    session: Session,
    principal: Principal,
    request_id: UUID,
    item_nos: list[int],
    *,
    http_request_id: str | None,
) -> list[AppliedVariant]:
    """Create a draft question of the person from each proposal ticked, linked to the source as
    a variant (M11-D10). Applying one twice returns the draft made the first time."""
    require(principal, Action.CREATE_QUESTIONS)
    row = _readable(session, principal, request_id)
    if not item_nos or len(set(item_nos)) != len(item_nos):
        raise ValidationFailed("Tick each variant to keep once.", code="VARIANTS_PICK")
    done: list[AppliedVariant] = []
    for number in item_nos:
        item = session.scalars(
            select(VariantItem)
            .where(VariantItem.request_id == row.id, VariantItem.item_no == number)
            .with_for_update()
        ).first()
        if item is None or item.state not in ("PROPOSED", "APPLIED") or item.content is None:
            done.append(AppliedVariant(number, "NOT_PROPOSED", None, None))
            continue
        if item.state == "APPLIED" and item.created_question_id is not None:
            done.append(AppliedVariant(number, "APPLIED", item.created_question_id, None))
            continue
        status, created = create_variant(
            session,
            principal,
            row.source_master_id,
            revision_id=row.source_revision_id,
            revision=row.source_revision,
            content=item.content,
            request_id=http_request_id,
        )
        if created is not None:
            item.state, item.created_question_id = "APPLIED", created.id
            done.append(AppliedVariant(number, status, created.id, created.code))
        else:
            done.append(AppliedVariant(number, status, None, None))
    return done
