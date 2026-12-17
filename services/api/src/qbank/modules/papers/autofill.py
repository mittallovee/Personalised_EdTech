"""Deterministic, non-mutating section fill from the published bank."""

from collections import Counter, defaultdict
from hashlib import sha256
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import ValidationFailed
from qbank.modules.papers import service
from qbank.modules.papers.schemas import FillDeficit, FillQuestion, FillRequest, FillResult
from qbank.modules.questions.public import (
    PaperSource,
    duplicate_key,
    paper_ancestors,
    paper_sources,
)
from qbank.modules.search.public import paper_candidate_ids

POOL_MAX = 5000


def fits(source: PaperSource, formats: tuple[str, ...]) -> bool:
    return not formats or source.content.get("question_type") in formats


def level(source: PaperSource) -> int | None:
    value = source.content.get("metadata", {}).get("difficulty")
    return value if type(value) is int else None


def components(lineages: dict[UUID, set[UUID]], ids: list[UUID]) -> dict[UUID, UUID]:
    """Conservatively treat explicit interconnected lineages as one family."""
    parent: dict[UUID, UUID] = {}

    def root(key: UUID) -> UUID:
        while parent.get(key, key) != key:
            parent[key] = parent.get(parent[key], parent[key])
            key = parent[key]
        return key

    for key in ids:
        for ancestor in lineages.get(key, set()):
            a, b = root(key), root(ancestor)
            if a != b:
                parent[max(a, b)] = min(a, b)
    return {key: root(key) for key in ids}


def match(
    slots: list[int | None], choices: dict[int | None, dict[UUID, UUID]]
) -> list[UUID | None]:
    """Maximum-cardinality matching of quota slots to families, with stable edge order."""
    owned: dict[UUID, int] = {}
    assigned: list[UUID | None] = [None] * len(slots)

    def place(slot: int, visited: set[UUID]) -> bool:
        for family, question in choices.get(slots[slot], {}).items():
            if family in visited:
                continue
            visited.add(family)
            previous = owned.get(family)
            if previous is None or place(previous, visited):
                owned[family] = slot
                assigned[slot] = question
                return True
        return False

    for slot in range(len(slots)):
        place(slot, set())
    return assigned


def preview(session: Session, principal: Principal, req: FillRequest) -> FillResult:
    org = service.scope(principal)
    draft = req.draft
    if req.section_index >= len(draft.sections):
        raise ValidationFailed("The chosen section no longer exists.")
    section = draft.sections[req.section_index]
    target = section.target_count or sum(quota.count for quota in section.difficulty_quotas)
    if not target or not section.selection_seed.strip():
        raise ValidationFailed("Enter a section question target and a selection seed to auto-fill.")
    formats: tuple[str, ...] = {
        "SINGLE_CORRECT": ("SCQ",),
        "NUMERICAL": ("NUMERICAL", "INTEGER"),
    }.get(section.format_policy, ())
    existing = service.sources_for(session, org, draft)
    if any(not fits(existing[key], formats) for key in section.question_ids):
        raise ValidationFailed(
            "An existing question does not match the section format. Fix it before filling."
        )
    remaining = target - len(section.question_ids)
    if remaining < 0 or len(existing) + remaining > 100:
        raise ValidationFailed(
            "Existing picks and section targets must fit within the 100-question paper limit."
        )

    slots: list[int | None] = [None] * remaining
    if section.difficulty_quotas:
        picked = Counter(level(existing[key]) for key in section.question_ids)
        quota = {item.level: item.count for item in section.difficulty_quotas}
        if any(k is None or n > quota.get(k, 0) for k, n in picked.items()):
            raise ValidationFailed(
                "Existing picks exceed the difficulty blueprint. Adjust them before auto-filling."
            )
        slots = [k for k, n in sorted(quota.items()) for _ in range(n - picked[k])]
    if not slots:
        return FillResult(questions=[], missing=0, deficits=[], considered=0)

    f = req.filters
    fields: dict[str, tuple[UUID | int | str | None, ...] | bool] = {
        name: (value,)
        for name, value in (
            ("subject_ids", f.subject_id),
            ("chapter_ids", f.chapter_id),
            ("topic_ids", f.topic_id),
            ("concept_ids", f.concept_id),
            ("exam_ids", f.exam_id),
            ("exam_years", f.exam_year),
            ("difficulties", f.difficulty),
            ("languages", f.language),
        )
        if value is not None
    }
    for name, flag in (
        ("is_pyq", f.is_pyq),
        ("has_solution", f.has_solution),
        ("has_video", f.has_video),
    ):
        if flag is not None:
            fields[name] = flag
    if formats or f.question_type:
        fields["question_types"] = formats or (f.question_type,)

    session.execute(text("SELECT set_config('statement_timeout', '5000', true)"))
    ids = paper_candidate_ids(session, principal, fields, f.words, POOL_MAX + 1)
    if len(ids) > POOL_MAX:
        raise ValidationFailed(
            "More than 5,000 published questions match. Narrow the filters and retry; "
            "no picks were changed."
        )
    sources = paper_sources(session, org, [key for key in ids if key not in existing])
    eligible = [key for key, source in sources.items() if fits(source, formats)]
    ancestry = (
        paper_ancestors(session, org, [*existing, *eligible])
        if draft.variant_policy != "ALLOW_ALL"
        else {}
    )
    # Exact copies use the bank's content key even when intentional variants are allowed.
    groups = (
        {key: set(value) for key, value in ancestry.items()}
        if draft.variant_policy == "ONE_PER_MASTER"
        else {}
    )
    duplicate_groups: dict[str, UUID] = {}
    for key, source in sorted((existing | sources).items()):
        exact = duplicate_key(source.content)
        if exact:
            anchor = duplicate_groups.setdefault(exact, key)
            if anchor != key:
                groups.setdefault(key, set()).add(anchor)
    families = components(groups, [*existing, *eligible])
    taken = {families.get(key, key) for key in existing}
    seed = section.selection_seed.strip().encode()
    choices: dict[int | None, dict[UUID, UUID]] = defaultdict(dict)
    for key in sorted(eligible, key=lambda k: sha256(seed + b":" + k.bytes).digest()):
        family = families.get(key, key)
        if (
            family in taken
            or (draft.variant_policy == "ORIGINAL_ONLY" and ancestry.get(key))
            or (draft.variant_policy == "VARIANTS_ONLY" and not ancestry.get(key))
        ):
            continue
        bucket = level(sources[key]) if section.difficulty_quotas else None
        if bucket in slots:
            choices[bucket].setdefault(family, key)
    assigned = match(slots, choices)
    deficits = Counter(slot for slot, key in zip(slots, assigned, strict=True) if key is None)
    missing = sum(deficits.values())
    return FillResult(
        questions=[]
        if missing
        else [FillQuestion(id=key, code=sources[key].code) for key in assigned if key is not None],
        missing=missing,
        deficits=[FillDeficit(level=k, missing=n) for k, n in deficits.items()],
        considered=len(ids),
    )
