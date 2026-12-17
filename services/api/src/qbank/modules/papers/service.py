"""J-01 draft operations and publication; clients never supply snapshot content."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from qbank.core.etag import require_if_match
from qbank.core.permissions import Action, Grant, has_grant, require
from qbank.modules.audit.public import record_event
from qbank.modules.papers.models import Paper, PaperVersion
from qbank.modules.papers.schemas import (
    DraftInput,
    FrozenQuestion,
    FrozenSection,
    Snapshot,
    VariantPolicy,
)
from qbank.modules.questions.public import PaperSource, paper_ancestors, paper_sources


def scope(principal: Principal) -> UUID:
    require(principal, Action.BUILD_PAPERS)
    org = principal.tenant_context.organization_id
    if org is None:
        raise PermissionDenied("Select a coaching to use Test Builder.")
    return org


def visible(principal: Principal, org: UUID) -> Select[Paper]:
    query = select(Paper).where(Paper.organization_id == org)
    if not has_grant(principal, Grant.EDIT_OTHERS):
        query = query.where(Paper.created_by == principal.user_id)
    return query


def get(session: Session, principal: Principal, paper_id: UUID, *, lock: bool = False) -> Paper:
    query = visible(principal, scope(principal)).where(Paper.id == paper_id)
    paper = session.scalar(query.with_for_update() if lock else query)
    if paper is None:
        raise NotFound("No such test paper.")
    return paper


def audit(
    session: Session, principal: Principal, paper: Paper, action: str, request_id: str | None
) -> None:
    record_event(
        session,
        action=action,
        entity_type="test_paper",
        entity_id=paper.id,
        organization_id=paper.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={"revision": paper.revision, "latest_version": paper.latest_version},
    )


def sources_for(session: Session, org: UUID, draft: DraftInput) -> dict[UUID, PaperSource]:
    ids = [id_ for section in draft.sections for id_ in section.question_ids]
    sources = paper_sources(session, org, ids)
    if len(sources) != len(ids):
        raise ValidationFailed(
            "One or more selected questions are not available as published bank questions.",
            code="PAPER_QUESTION_UNAVAILABLE",
            details={"question_ids": [str(id_) for id_ in ids if id_ not in sources]},
        )
    if draft.variant_policy != "ALLOW_ALL":
        check_lineage(sources, paper_ancestors(session, org, ids), draft.variant_policy)
    return sources


def check_lineage(
    sources: dict[UUID, PaperSource], ancestors: dict[UUID, set[UUID]], policy: VariantPolicy
) -> None:
    seen: set[UUID] = set()
    for id_, item in sources.items():
        lineage = ancestors.get(id_, set())
        appears = lineage | {id_}
        conflict = (
            (policy == "ONE_PER_MASTER" and bool(appears & seen))
            or (policy == "ORIGINAL_ONLY" and bool(lineage))
            or (policy == "VARIANTS_ONLY" and not lineage)
        )
        if conflict:
            raise ValidationFailed(
                f"Question {item.code} conflicts with this paper's question family setting.",
                code="PAPER_VARIANT_POLICY",
            )
        seen.update(appears)


def pins_for(sources: dict[UUID, PaperSource]) -> dict[str, str]:
    return {str(id_): str(source.revision_id) for id_, source in sources.items()}


def save(
    session: Session,
    principal: Principal,
    paper_id: UUID,
    draft: DraftInput,
    if_match: str | None,
    request_id: str | None,
) -> Paper:
    paper = get(session, principal, paper_id, lock=True)
    require_if_match(if_match, paper.revision)
    data = draft.model_dump(mode="json")
    pins = pins_for(sources_for(session, paper.organization_id, draft))
    if paper.draft != data or paper.pins != pins:
        paper.draft, paper.pins = data, pins
        paper.revision += 1
        paper.updated_at = datetime.now(UTC)
        audit(session, principal, paper, "TEST_PAPER_SAVED", request_id)
    return paper


def freeze(draft: DraftInput, sources: dict[UUID, PaperSource]) -> Snapshot:
    sections = []
    for section in draft.sections:
        count = len(section.question_ids)
        if not count or (section.target_count is not None and section.target_count != count):
            raise ValidationFailed(
                f'Section "{section.title}" is empty or does not meet its question target.',
                code="PAPER_SECTION_INCOMPLETE",
            )
        allowed = {"SINGLE_CORRECT": {"SCQ"}, "NUMERICAL": {"INTEGER", "NUMERICAL"}}
        types = allowed.get(section.format_policy)
        if types is not None and any(
            sources[id_].content.get("question_type") not in types for id_ in section.question_ids
        ):
            raise ValidationFailed(
                f'Section "{section.title}" contains questions outside its format rule.',
                code="PAPER_SECTION_FORMAT",
            )
        if section.difficulty_quotas:
            expected = {item.level: item.count for item in section.difficulty_quotas}
            actual: Counter[int] = Counter()
            missing = 0
            for id_ in section.question_ids:
                difficulty = (sources[id_].content.get("metadata") or {}).get("difficulty")
                if type(difficulty) is int and 1 <= difficulty <= 10:
                    actual[difficulty] += 1
                else:
                    missing += 1
            if missing or actual != expected:
                deviations = [
                    f"level {level}: {actual[level]}/{expected.get(level, 0)}"
                    for level in sorted(actual.keys() | expected.keys())
                    if actual[level] != expected.get(level, 0)
                ]
                if missing:
                    deviations.append(f"{missing} without a difficulty")
                summary = ", ".join(deviations)
                raise ValidationFailed(
                    f'Section "{section.title}" does not match its difficulty quotas ({summary}).',
                    code="PAPER_SECTION_DIFFICULTY",
                    details={"expected": expected, "actual": dict(actual), "missing": missing},
                )
        sections.append(
            FrozenSection(
                title=section.title,
                format_policy=section.format_policy,
                selection_seed=section.selection_seed,
                difficulty_quotas=section.difficulty_quotas,
                instructions=section.instructions,
                correct_marks=section.correct_marks,
                incorrect_marks=section.incorrect_marks,
                questions=[FrozenQuestion(**asdict(sources[id_])) for id_ in section.question_ids],
            )
        )
    return Snapshot(
        title=draft.title,
        variant_policy=draft.variant_policy,
        sections=sections,
        max_marks=sum(s.correct_marks * len(s.questions) for s in sections),
    )


def digest(data: dict[str, object]) -> str:
    canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def publish(
    session: Session,
    principal: Principal,
    paper_id: UUID,
    if_match: str | None,
    request_id: str | None,
) -> PaperVersion:
    paper = get(session, principal, paper_id, lock=True)
    if not has_grant(principal, Grant.PUBLISH):
        raise PermissionDenied("You need permission to publish test papers.")
    require_if_match(if_match, paper.revision)
    if paper.last_published_revision == paper.revision:
        return get_version(session, paper, paper.latest_version)
    draft = DraftInput.model_validate(paper.draft)
    sources = sources_for(session, paper.organization_id, draft)
    if pins_for(sources) != paper.pins:
        raise Conflict(
            "A selected question changed after saving. "
            "Review the current bank questions and save again.",
            code="PAPER_QUESTIONS_CHANGED",
        )
    snapshot = freeze(draft, sources).model_dump(mode="json")
    paper.latest_version += 1
    paper.last_published_revision = paper.revision
    paper.updated_at = datetime.now(UTC)
    version = PaperVersion(
        organization_id=paper.organization_id,
        paper_id=paper.id,
        number=paper.latest_version,
        published_by=principal.user_id,
        hash=digest(snapshot),
        snapshot=snapshot,
    )
    session.add(version)
    audit(session, principal, paper, "TEST_PAPER_PUBLISHED", request_id)
    session.flush()
    return version


def get_version(session: Session, paper: Paper, number: int) -> PaperVersion:
    version = session.scalar(
        select(PaperVersion).where(
            PaperVersion.organization_id == paper.organization_id,
            PaperVersion.paper_id == paper.id,
            PaperVersion.number == number,
        )
    )
    if version is None:
        raise NotFound("No such test paper version.")
    return version
