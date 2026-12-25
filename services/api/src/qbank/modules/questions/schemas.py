"""What the question routes send and receive (API style guide)."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from qbank.core.pagination import PageInfo
from qbank.modules.questions.domain.workflow import ReturnReason, State, Step
from qbank.modules.questions.findings import Level


class CreateQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: dict[str, Any] = Field(
        description="The question's content (schema version 1). It may be incomplete: a draft"
        " with gaps is saved and the response lists what is missing.",
    )


class SaveQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: dict[str, Any] = Field(
        description="The whole content, replacing the working revision's. Gaps are fine."
    )


class FindingOut(BaseModel):
    path: str = Field(
        description="Which field, like `options[2].content[0].text`.", examples=["answer"]
    )
    code: str = Field(description="Stable code to branch on, never the message.")
    level: Level
    message: str = Field(description="Plain words for the author; the wording may change.")


class FindingCounts(BaseModel):
    error: int
    incomplete: int
    warning: int


class TranslationOfOut(BaseModel):
    """Set on a question that was made by translating another one."""

    source_id: UUID
    source_code: str
    source_version_number: int = Field(description="The version of the source that was translated.")
    language: str
    source_updated: bool = Field(
        description="The source has published a newer version since this was translated (D-13)."
    )


class VariantOfOut(BaseModel):
    """Set on a question that was made as a variant of another (M11, H-11)."""

    source_id: UUID
    source_code: str
    source_version_number: int = Field(description="The version of the source it was made from.")
    source_updated: bool = Field(
        description="The source has published a newer version since this variant was made."
    )


class FamilyMember(BaseModel):
    id: UUID
    code: str
    origin: str
    language: str | None
    state: str
    source_id: UUID | None


class FamilyOut(BaseModel):
    members: list[FamilyMember]
    truncated: bool


class VariantItemOut(BaseModel):
    """A question made as a variant of the one asked about."""

    question_id: UUID
    code: str
    source_version_number: int


class QuestionOut(BaseModel):
    id: UUID
    code: str = Field(description="The permanent 6-character code, never reused.")
    version_number: int
    revision: int = Field(description="Also the ETag of the working revision.")
    state: State = Field(description="Where the version is in the review workflow.")
    flow_etag: str = Field(
        description='The workflow ETag, e.g. `"flow-3"`: send it in `If-Match` for every step'
        " after submit. It moves with every change of state."
    )
    allowed_steps: list[Step] = Field(
        description="The steps you may take now. The screen shows exactly these."
    )
    review_barred: bool = Field(
        default=False,
        description="You sent this version in and the coaching requires someone else to review it"
        " (E-03): that is why passing QC and approving are not among your steps.",
    )
    review_revision_id: UUID | None = Field(
        description="The frozen revision under review, shown instead of the working copy;"
        " null while the question is a draft or returned."
    )
    archived: bool
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    content: dict[str, Any]
    findings: list[FindingOut] = Field(
        description="Computed from the content on every read, never stored."
    )
    translation_of: TranslationOfOut | None = Field(
        default=None,
        description="Null unless this question is a translation of another one (M5).",
    )
    variant_of: VariantOfOut | None = Field(
        default=None,
        description="Null unless this question was made as a variant of another one (M11).",
    )


class QuestionSummary(BaseModel):
    id: UUID
    code: str
    question_type: str | None = Field(description="From the content; null while not chosen.")
    archived: bool
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    finding_counts: FindingCounts


class QuestionPage(BaseModel):
    data: list[QuestionSummary]
    page: PageInfo


class RevisionSummary(BaseModel):
    id: UUID = Field(description="Names this saved text in the diff route.")
    number: int = Field(description="Counts up within the version.")
    working: bool = Field(description="The one being edited; the others are frozen checkpoints.")
    version_number: int
    author_id: UUID = Field(description="Who saved it last.")
    content_hash: str | None = Field(description="SHA-256 of the content; set when frozen.")
    frozen_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RevisionList(BaseModel):
    data: list[RevisionSummary]


class RevisionOut(RevisionSummary):
    content: dict[str, Any]
    findings: list[FindingOut] = Field(description="Computed as of now, with today's rules.")


class CreatePassage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: dict[str, Any] | None = Field(
        default=None,
        description="The passage's content (schema version 1: a `title` and a `body` of content"
        " blocks). Leave it out to start an empty passage.",
    )


class SavePassage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: dict[str, Any] = Field(
        description="The whole content, replacing the working revision's. Gaps are fine."
    )


class PassageCheckpointOut(BaseModel):
    id: UUID = Field(description="What a child question pins in `context.passage_revision_id`.")
    number: int
    frozen_at: datetime


class PassageOut(BaseModel):
    id: UUID
    working_revision_id: UUID
    revision: int = Field(description="Also the ETag of the working revision.")
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    latest_checkpoint: PassageCheckpointOut | None = Field(
        description="The newest frozen revision, which a new child question pins; none until the"
        " first checkpoint."
    )
    content: dict[str, Any]
    findings: list[FindingOut] = Field(
        description="Computed from the content on every read, never stored."
    )


class PassageSummary(BaseModel):
    id: UUID
    title: str = Field(description="The working revision's title; empty until one is written.")
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    latest_checkpoint_number: int | None


class PassagePage(BaseModel):
    data: list[PassageSummary]
    page: PageInfo


class PassageRevisionSummary(BaseModel):
    id: UUID
    number: int
    working: bool = Field(description="The one being edited; the others are frozen checkpoints.")
    author_id: UUID = Field(description="Who saved it last.")
    content_hash: str | None = Field(description="SHA-256 of the content; set when frozen.")
    frozen_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PassageRevisionList(BaseModel):
    data: list[PassageRevisionSummary]


class PassageRevisionOut(PassageRevisionSummary):
    passage_id: UUID
    newest_id: UUID = Field(
        description="The newest checkpoint of the same passage (this one, if it is the newest)."
    )
    newest_number: int
    content: dict[str, Any]
    findings: list[FindingOut] = Field(description="Computed as of now, with today's rules.")


class PassageChildOut(BaseModel):
    question_id: UUID
    code: str
    question_type: str | None
    archived: bool
    ordinal: int | None = Field(description="The question's number within the passage.")
    pinned_checkpoint_number: int = Field(description="The checkpoint it was written with.")
    is_current: bool = Field(
        description="False when the passage has a newer checkpoint than the one it pins."
    )


class PassageChildList(BaseModel):
    data: list[PassageChildOut]
    latest_checkpoint_number: int | None
    hidden_count: int = Field(
        description="Children that are other people's drafts which you may not open."
    )
    truncated: bool = Field(
        description="True when there are more children than this list holds (the first ones, by"
        " number, are shown)."
    )
    next_number: int = Field(
        description="The number for a new question: one more than the highest number among every"
        " question under the passage, including ones you may not open or that are not listed."
    )


class SettingBounds(BaseModel):
    kind: Literal["int", "decimal"] = Field(
        description="A whole number, or a number written as text with at most two decimals."
    )
    low: int | str
    high: int | str


class ExamLimits(BaseModel):
    exam_id: UUID
    values: dict[str, int | str]


class AnswerRulesOut(BaseModel):
    revision: int = Field(description="Also the ETag; 0 until the coaching first saves.")
    built_in: dict[str, int | str] = Field(description="The values used when nothing is changed.")
    bounds: dict[str, SettingBounds] = Field(description="The widest range each setting may take.")
    defaults: dict[str, int | str] = Field(description="What this coaching changed.")
    exams: list[ExamLimits] = Field(description="What it changed for particular exams.")


class SaveAnswerRules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    defaults: dict[str, Any] = Field(
        description="The coaching's values by setting name; leave out what is not changed."
    )
    exams: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Values by exam id, each on top of the coaching's own. An exam with none is"
        " left out.",
    )


class ReviewSettingsOut(BaseModel):
    revision: int = Field(description="Also the ETag; 0 until the coaching first saves.")
    reviewer_must_differ: bool = Field(
        description="On: the person who sent a version for review may not pass QC on it or"
        " approve it (E-03). Off until an Owner or admin turns it on."
    )
    can_qc: int = Field(description="Active members who may pass QC (Owner and admins included).")
    can_approve: int = Field(description="Active members who may approve (the same way).")


class SaveReviewSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reviewer_must_differ: bool = Field(description="Turn the rule on or off.")


class ReturnIn(BaseModel):
    """Why a question goes back to its author (E-06). The note is plain text."""

    reasons: list[ReturnReason] = Field(
        default_factory=list,
        max_length=len(ReturnReason),
        description="One or more reasons from the fixed list.",
    )
    note: str = Field(
        default="",
        max_length=2000,
        description="What to fix, in at least 10 characters. Shown as text, never as markup.",
    )
