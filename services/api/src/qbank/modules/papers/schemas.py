"""Test Builder (J-01) request and response contracts."""

from datetime import datetime
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]


class PaperInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title


FormatPolicy = Literal["ANY", "SINGLE_CORRECT", "NUMERICAL"]


class DifficultyQuota(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: Annotated[int, Field(strict=True, ge=1, le=10)]
    count: Annotated[int, Field(strict=True, ge=1, le=100)]


class SectionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    instructions: Annotated[str, StringConstraints(max_length=2000)] = ""
    correct_marks: Annotated[int, Field(strict=True, ge=1, le=100)] = 4
    incorrect_marks: Annotated[int, Field(strict=True, ge=-100, le=0)] = -1
    format_policy: FormatPolicy = "ANY"
    selection_seed: Annotated[str, StringConstraints(max_length=64)] = ""
    target_count: Annotated[int, Field(strict=True, ge=1, le=100)] | None = None
    question_ids: Annotated[list[UUID], Field(max_length=100)] = Field(default_factory=list)
    difficulty_quotas: Annotated[list[DifficultyQuota], Field(max_length=10)] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def check_quotas(self) -> Self:
        levels = {item.level for item in self.difficulty_quotas}
        if len(levels) != len(self.difficulty_quotas):
            raise ValueError("A difficulty level can appear only once per section.")
        total = sum(item.count for item in self.difficulty_quotas)
        if total > 100 or (total and self.target_count is not None and total != self.target_count):
            raise ValueError("Difficulty quotas must total the section target and be at most 100.")
        return self


VariantPolicy = Literal["ONE_PER_MASTER", "ALLOW_ALL", "ORIGINAL_ONLY", "VARIANTS_ONLY"]


class DraftInput(PaperInput):
    variant_policy: VariantPolicy = "ONE_PER_MASTER"
    sections: Annotated[list[SectionInput], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def check_questions(self) -> Self:
        ids = [i for section in self.sections for i in section.question_ids]
        if len(ids) > 100:
            raise ValueError("A paper can contain at most 100 questions.")
        if len(set(ids)) != len(ids):
            raise ValueError("Each question master can appear only once across the paper.")
        return self


class DraftOut(DraftInput):
    id: UUID
    revision: int
    last_published_revision: int | None
    latest_version: int
    updated_at: datetime


class FrozenQuestion(BaseModel):
    master_id: UUID
    code: str
    version_id: UUID
    revision_id: UUID
    content_hash: str
    content: dict[str, Any]
    passage_revision_id: UUID | None = None
    passage: dict[str, Any] | None = None


class FrozenSection(BaseModel):
    format_policy: FormatPolicy
    selection_seed: str
    title: str
    instructions: str
    correct_marks: int
    incorrect_marks: int
    questions: list[FrozenQuestion]
    difficulty_quotas: list[DifficultyQuota] = Field(
        default_factory=list, exclude_if=lambda v: not v
    )


class Snapshot(BaseModel):
    variant_policy: VariantPolicy
    title: str
    sections: list[FrozenSection]
    max_marks: int


class PaperVersionOut(BaseModel):
    paper_id: UUID
    number: int
    published_at: datetime
    hash: str
    snapshot: Snapshot


class PaperVersionSummary(BaseModel):
    number: int
    published_at: datetime
    hash: str


class FillFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    words: Annotated[str, StringConstraints(max_length=200)] = ""
    subject_id: UUID | None = None
    chapter_id: UUID | None = None
    topic_id: UUID | None = None
    concept_id: UUID | None = None
    exam_id: UUID | None = None
    exam_year: Annotated[int, Field(ge=1950, le=2100)] | None = None
    difficulty: Annotated[int, Field(ge=1, le=10)] | None = None
    question_type: Annotated[str, StringConstraints(pattern=r"^[A-Z_]{1,30}$")] | None = None
    language: (
        Annotated[
            str, StringConstraints(max_length=20, pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
        ]
        | None
    ) = None
    is_pyq: bool | None = None
    has_solution: bool | None = None
    has_video: bool | None = None


class FillRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft: DraftInput
    section_index: Annotated[int, Field(ge=0, le=11)]
    filters: FillFilters


class FillQuestion(BaseModel):
    id: UUID
    code: str


class FillDeficit(BaseModel):
    level: int | None
    missing: int


class FillResult(BaseModel):
    questions: list[FillQuestion]
    missing: int
    deficits: list[FillDeficit]
    considered: int
