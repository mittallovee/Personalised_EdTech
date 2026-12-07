"""Suggest links: the AI proposes prerequisite links for one discipline (M10 10d, C-07, M10-D6).

An admin presses the button for a subject; the run covers every subject node of the same name
(Physics of each class). Its concepts are cut into batches of 25, in name order, and the worker
asks the model once per batch with the coaching's own key, charged to the admin who pressed it.
The cost is shown first (an upper bound, from the model's prices and the longest answer allowed).
Nothing the model says is used until an admin approves it (see ``links.py``).

Why batches of concepts and not "one call per chapter" (design note §7): a concept belongs to a
subject, not to a chapter, so there is no chapter list to read; the reason for the split is the
same (small answers, and one bad batch does not lose the others).
"""

import math
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.idempotency import claim
from qbank.core.ids import new_id
from qbank.core.jobs import enqueue
from qbank.core.permissions import Action, require
from qbank.modules.ai.public import check_model, estimate_cost
from qbank.modules.audit.public import record_event
from qbank.modules.taxonomy.models import Concept, TaxonomyNode
from qbank.modules.taxonomy.suggest_models import ConceptLinkBatch, ConceptLinkRun
from qbank.modules.taxonomy.suggest_prompt import (
    BATCH_SIZE,
    PROMPT_VERSION,
    Named,
    build_request,
    prompt_hash,
)

SUGGEST_JOB = "taxonomy.suggest_links"
MAX_CONCEPTS = 2000  # a discipline larger than this is not a syllabus a prompt can list
RECENT_RUNS = 20


def discipline_concepts(
    session: Session, subject_id: UUID
) -> tuple[TaxonomyNode, list[Named], list[UUID]]:
    """The subject, every active concept of its discipline (as the model is shown them, with the
    class they sit under), and their ids in the order they are asked about."""
    subject = session.get(TaxonomyNode, subject_id)
    if subject is None or subject.kind != "SUBJECT":
        raise NotFound("No such subject.")
    if subject.state != "ACTIVE":
        raise Conflict("The subject is retired.", code="PARENT_DEPRECATED")
    subjects = {
        s.id: s
        for s in session.scalars(
            select(TaxonomyNode).where(
                TaxonomyNode.kind == "SUBJECT",
                TaxonomyNode.name_key == subject.name_key,
                TaxonomyNode.state == "ACTIVE",
            )
        )
    }
    classes = {
        c.id: c.name
        for c in session.scalars(
            select(TaxonomyNode).where(
                TaxonomyNode.id.in_({s.parent_id for s in subjects.values() if s.parent_id})
            )
        )
    }
    rows = list(
        session.scalars(
            select(Concept)
            .where(Concept.subject_id.in_(list(subjects)), Concept.state == "ACTIVE")
            .order_by(Concept.name_key, Concept.id)
        )
    )
    if len(rows) > MAX_CONCEPTS:
        raise ValidationFailed(
            f"This subject has more than {MAX_CONCEPTS} concepts: too many to link at once",
            code="CONCEPT_RUN_TOO_LARGE",
        )
    named = [
        Named(
            c.id,
            f"{c.name} [{classes.get(subjects[c.subject_id].parent_id or c.subject_id, '')}]"
            if len(classes) > 1
            else c.name,
        )
        for c in rows
    ]
    return subject, named, [c.id for c in rows]


def batches_of(ids: list[UUID]) -> list[list[UUID]]:
    return [ids[i : i + BATCH_SIZE] for i in range(0, len(ids), BATCH_SIZE)]


class Estimate:
    """What a run would do and the most it could cost."""

    def __init__(
        self, subject: TaxonomyNode, concepts: int, batches: int, upper_bound: Decimal | None
    ) -> None:
        self.subject_id = subject.id
        self.discipline = subject.name
        self.concepts = concepts
        self.batches = batches
        self.estimate_usd = upper_bound  # None when the model's price is not known


def estimate_run(
    session: Session, principal: Principal, subject_id: UUID, model_id: UUID
) -> Estimate:
    require(principal, Action.MANAGE_CATALOGUES)
    require(principal, Action.USE_AI)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such subject.")
    model = check_model(session, organization_id, model_id)
    subject, named, ids = discipline_concepts(session, subject_id)
    if not ids:
        raise ValidationFailed(
            "This subject has no active concepts to link.", code="CONCEPT_RUN_EMPTY"
        )
    total: Decimal | None = Decimal(0)
    for batch in batches_of(ids):
        request = build_request(
            model_id=model.model_id,
            batch=[n for n in named if n.id in set(batch)],
            everything=named,
        )
        price = estimate_cost(model, request)
        total = None if price is None or total is None else total + price
    return Estimate(subject, len(ids), math.ceil(len(ids) / BATCH_SIZE), total)


def start_run(
    session: Session,
    principal: Principal,
    subject_id: UUID,
    model_id: UUID,
    *,
    idempotency_key: str | None,
    request_id: str | None,
) -> ConceptLinkRun:
    estimate = estimate_run(session, principal, subject_id, model_id)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # estimate_run has already refused this
        raise NotFound("No such subject.")
    run_id = new_id()
    if idempotency_key is not None:
        run_id = claim(
            session,
            actor_user_id=principal.user_id,
            operation="start_concept_link_run",
            key=idempotency_key,
            body={
                "subject_id": str(subject_id),
                "model_id": str(model_id),
                "organization_id": str(organization_id),
            },
            new_resource_id=run_id,
        )
        existing = session.get(ConceptLinkRun, run_id)
        if existing is not None:
            return existing
    subject, _named, ids = discipline_concepts(session, subject_id)
    run = ConceptLinkRun(
        id=run_id,
        organization_id=organization_id,
        discipline=subject.name_key,
        subject_id=subject.id,
        requested_by=principal.user_id,
        model_ref=model_id,
        prompt_version=PROMPT_VERSION,
        prompt_hash=prompt_hash(),
        concepts_total=len(ids),
        batches_total=estimate.batches,
        estimate_usd=estimate.estimate_usd,
    )
    try:
        with session.begin_nested():
            session.add(run)
            session.flush()
    except IntegrityError:
        raise Conflict(
            "Links are already being suggested for this subject. Wait for that run to finish.",
            code="CONCEPT_LINK_RUN_ACTIVE",
        ) from None
    for number, batch in enumerate(batches_of(ids), start=1):
        session.add(
            ConceptLinkBatch(
                id=new_id(),
                organization_id=organization_id,
                run_id=run.id,
                batch_no=number,
                concept_ids=batch,
            )
        )
    session.flush()
    enqueue(
        session,
        SUGGEST_JOB,
        {"run_id": str(run.id)},
        context=principal.tenant_context,
        idempotency_key=f"suggest-links-{run.id}",
        request_id=request_id,
        max_attempts=3,
    )
    record_event(
        session,
        action="CONCEPT_LINK_RUN_STARTED",
        entity_type="concept_link_run",
        entity_id=run.id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "discipline": subject.name_key,
            "concepts": len(ids),
            "batches": estimate.batches,
            "model_ref": str(model_id),
        },
    )
    return run


def get_run(session: Session, principal: Principal, run_id: UUID) -> ConceptLinkRun:
    require(principal, Action.MANAGE_CATALOGUES)
    run = session.get(ConceptLinkRun, run_id)  # row-level security hides other coachings'
    if run is None:
        raise NotFound("No such run.")
    return run


def recent_runs(session: Session, principal: Principal) -> list[ConceptLinkRun]:
    require(principal, Action.MANAGE_CATALOGUES)
    return list(
        session.scalars(
            select(ConceptLinkRun).order_by(ConceptLinkRun.started_at.desc()).limit(RECENT_RUNS)
        )
    )


def cancel_run(
    session: Session, principal: Principal, run_id: UUID, *, request_id: str | None
) -> ConceptLinkRun:
    """Stop a running run: the batch being asked finishes, the rest are not started. What it
    already proposed stays for review."""
    run = get_run(session, principal, run_id)
    if run.state != "RUNNING":
        raise Conflict("This run has already finished.", code="CONCEPT_LINK_RUN_FINISHED")
    run.state, run.finished_at = "CANCELLED", datetime.now(UTC)
    record_event(
        session,
        action="CONCEPT_LINK_RUN_CANCELLED",
        entity_type="concept_link_run",
        entity_id=run.id,
        organization_id=run.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
    )
    return run
