from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from qbank.core.pagination import PageInfo


class BankFlag(BaseModel):
    name: str
    blocking: bool = Field(description="An open blocking flag stops the question being published.")


class BankFlagCount(BaseModel):
    name: str
    questions: int = Field(ge=0, description="Questions in the live bank you see with this flag.")
    blocking: int = Field(ge=0, description="Of those, how many it blocks.")


class BankFlags(BaseModel):
    data: list[BankFlagCount]


class BankItem(BaseModel):
    """One question as the bank shows it: the version everyone reads (the published one if there is
    one), with its labels. Open the question itself for the text."""

    question_id: UUID
    code: str
    author_id: UUID = Field(description="Whoever started the question.")
    state: str = Field(description="The workflow state of the version shown.")
    version_number: int = Field(description="2 or more once a correction has been published.")
    archived: bool
    has_published: bool = Field(description="Whether a version has been published.")
    has_open_correction: bool = Field(
        description="A correction of the published version is being worked on."
    )
    question_type: str | None
    language: str | None
    class_id: UUID | None
    subject_id: UUID | None = Field(description="Look the name up in the coaching's syllabus.")
    chapter_id: UUID | None
    topic_id: UUID | None
    primary_concept_id: UUID | None
    concept_ids: list[UUID] = Field(description="The main concept and the other concepts.")
    difficulty: int | None = Field(description="1 to 10.")
    bloom_level: str | None
    is_pyq: bool = Field(description="A past-year question.")
    exam_id: UUID | None
    exam_year: int | None
    has_solution: bool
    has_video: bool
    option_count: int | None = Field(default=None, ge=0, description="Choice options.")
    statement_count: int | None = Field(default=None, ge=0, description="Multiple statements.")
    list_rows: int | None = Field(default=None, ge=0, description="Left matching items.")
    list_cols: int | None = Field(default=None, ge=0, description="Right matching items.")
    has_picture: bool = Field(default=False, description="Any image block in this revision.")
    char_count: int = Field(default=0, ge=0, description="Characters in the bank search text.")
    origin: str = "ORIGINAL"
    family_size: int = Field(default=1, ge=1)
    translation_count: int = Field(default=0, ge=0)
    variant_count: int = Field(default=0, ge=0)
    languages: list[str] = Field(default_factory=list, description="Published family languages.")
    flags: list[BankFlag] = Field(
        default_factory=list,
        description="The question's flags, by name (M14 14j). Shown to admins and the Owner only;"
        " empty for everyone else.",
    )
    preview: str = Field(
        description="The beginning of the question's text (about 200 characters, plain text, with"
        " equations as their LaTeX). Empty until `qbank reindex-bank` has run once after 4f."
    )
    created_at: datetime
    updated_at: datetime = Field(
        description="When the question last changed, as the bank shows it."
    )


class BankPage(BaseModel):
    data: list[BankItem]
    page: PageInfo
    total: int = Field(
        ge=0,
        description="How many questions match the filters, not only the ones on this page. For a"
        " search (`q`) it is how many results are shown.",
    )
    truncated: bool = Field(
        default=False,
        description="A search (`q`) matched more questions than it shows: narrow it with a more"
        " specific word or a filter. Always false for the plain list, which has pages.",
    )


class TrendYear(BaseModel):
    year: int
    questions: int = Field(description="Past-year questions of that year counted here.")


class TrendCount(BaseModel):
    year: int
    questions: int


class TrendWeight(BaseModel):
    id: UUID | None = Field(description="Null for the questions with no such label.")
    name: str | None
    counts: list[TrendCount] = Field(description="Only the years in which it appeared.")


class TrendsOut(BaseModel):
    years: list[TrendYear]
    chapters: list[TrendWeight] = Field(description="The heaviest first.")
    concepts: list[TrendWeight] = Field(description="By main concept, the heaviest first.")
    language: str | None = Field(description="The one language counted.")
    languages: list[str] = Field(description="Every language these past papers are stored in.")


class CoverageConcept(BaseModel):
    id: UUID
    name: str


class CoverageCell(BaseModel):
    concept_id: UUID
    difficulty: int | None
    question_type: str | None
    questions: int


class CoverageOut(BaseModel):
    concepts: list[CoverageConcept] = Field(
        description="Every active concept of the subject, by name, with or without questions."
    )
    cells: list[CoverageCell] = Field(description="Only the combinations that have questions.")
    language: str | None = Field(description="The one language counted.")
    languages: list[str]


class ConceptCount(BaseModel):
    concept_id: UUID
    questions: int = Field(ge=1)


class ConceptCounts(BaseModel):
    subject_id: UUID
    data: list[ConceptCount] = Field(
        description="Only concepts that have at least one question you may see. A concept merged"
        " into another is counted under that one, and a question is counted once."
    )


class SimilarQuestion(BaseModel):
    """A question whose meaning is close to the one asked about (F-04)."""

    question: BankItem
    closeness: Literal["VERY_CLOSE", "CLOSE", "RELATED"] = Field(
        description="How close, in words; the list is ordered by the exact distance."
    )
    exact_duplicate: bool = Field(
        description="Also an exact duplicate of the question (the duplicate check lists it too)."
    )
    distance: str | None = Field(
        description="The cosine distance (0 is the same meaning), for admins only; else null."
    )


class SimilarOut(BaseModel):
    data: list[SimilarQuestion]
    other_model: bool = Field(
        description="The question was prepared with a model that is no longer the chosen one, so"
        " it is compared only with questions of that model until it is prepared again."
    )
