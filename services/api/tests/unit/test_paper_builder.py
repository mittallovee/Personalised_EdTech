from dataclasses import replace
from uuid import UUID

import pytest
from pydantic import ValidationError

from qbank.core.errors import ValidationFailed
from qbank.modules.papers.schemas import DraftInput, SectionInput
from qbank.modules.papers.service import check_lineage, digest, freeze
from qbank.modules.questions.public import PaperSource


def source(number: int, kind: str = "SCQ") -> PaperSource:
    key = UUID(int=number)
    return PaperSource(key, str(number), key, key, "x" * 64, {"question_type": kind}, None, None)


def test_sections_preserve_order_and_marking_and_enforce_format() -> None:
    a, b = source(1), source(2, "NUMERICAL")
    input_ = DraftInput(
        title="Draft",
        sections=[
            SectionInput(title="A", question_ids=[a.master_id], format_policy="SINGLE_CORRECT"),
            SectionInput(
                title="B",
                question_ids=[b.master_id],
                format_policy="NUMERICAL",
                correct_marks=5,
                selection_seed="seed",
            ),
        ],
    )
    frozen = freeze(input_, {b.master_id: b, a.master_id: a})
    assert frozen.max_marks == 9
    assert [s.questions[0].master_id for s in frozen.sections] == [a.master_id, b.master_id]
    assert frozen.sections[1].selection_seed == "seed"
    input_.sections[0].question_ids = [b.master_id]
    with pytest.raises(ValidationFailed, match="outside its format"):
        freeze(input_, {b.master_id: b, a.master_id: a})


def test_related_questions_are_rejected_across_sections_by_default() -> None:
    a, b, c = source(1), source(2), source(3)
    sources = {x.master_id: x for x in (b, c)}
    links = {x.master_id: {a.master_id} for x in (b, c)}
    with pytest.raises(ValidationFailed, match="family setting"):
        check_lineage(sources, links, "ONE_PER_MASTER")
    with pytest.raises(ValidationFailed, match="family setting"):
        check_lineage(sources, links, "ORIGINAL_ONLY")
    check_lineage(sources, links, "ALLOW_ALL")
    check_lineage(sources, links, "VARIANTS_ONLY")


def test_snapshot_hash_ignores_object_order_but_not_question_order() -> None:
    assert digest({"title": "T", "questions": [1, 2]}) == digest(
        {"questions": [1, 2], "title": "T"}
    )
    assert digest({"questions": [1, 2]}) != digest({"questions": [2, 1]})


def test_difficulty_quotas_match_exactly_and_are_stored_in_snapshot() -> None:
    a, b = source(1), source(2)
    a = replace(a, content={**a.content, "metadata": {"difficulty": 4}})
    b = replace(b, content={**b.content, "metadata": {"difficulty": 8}})
    section = SectionInput.model_validate(
        {
            "title": "Quota test",
            "target_count": 2,
            "question_ids": [a.master_id, b.master_id],
            "difficulty_quotas": [{"level": 4, "count": 1}, {"level": 8, "count": 1}],
        }
    )
    draft = DraftInput(title="Quota test", sections=[section])
    good = freeze(draft, {a.master_id: a, b.master_id: b})
    assert [quota.level for quota in good.sections[0].difficulty_quotas] == [4, 8]
    b = replace(b, content={**b.content, "metadata": {"difficulty": 5}})
    with pytest.raises(ValidationFailed, match="level 5: 1/0, level 8: 0/1"):
        freeze(draft, {a.master_id: a, b.master_id: b})
    b = replace(b, content={**b.content, "metadata": {}})
    with pytest.raises(ValidationFailed, match="without a difficulty"):
        freeze(draft, {a.master_id: a, b.master_id: b})
    data = section.model_dump(mode="json")
    with pytest.raises(ValidationError, match="total the section target"):
        SectionInput.model_validate({**data, "target_count": 3})
    with pytest.raises(ValidationError, match="only once"):
        SectionInput.model_validate(
            {
                **data,
                "difficulty_quotas": [{"level": 4, "count": 1}, {"level": 4, "count": 1}],
            }
        )
