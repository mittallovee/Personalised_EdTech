from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from qbank.core.pagination import PageInfo

Kind = Literal["PDF", "DOCX", "JPEG", "PNG", "WEBP", "HEIC"]
State = Literal[
    "UPLOADED", "RENDERING", "READY", "EXTRACTING", "DONE", "PARTIAL", "FAILED", "CANCELLED"
]


class IngestFileOut(BaseModel):
    id: UUID
    file_name: str = Field(description="A label only: what the file was called when it was sent.")
    kind: Kind = Field(description="Decided from the file's first bytes, never from its name.")
    legacy_word: bool = Field(
        description="True for an old Word `.doc` file; its `kind` reads `DOCX` (a Word document)."
    )
    byte_size: int
    state: State = Field(
        description="`UPLOADED` waiting to be read, `RENDERING` being turned into pages, `READY`"
        " pages made, `EXTRACTING` questions being read, then `DONE`, `PARTIAL` (some pages"
        " failed), `FAILED` or `CANCELLED`. A client must treat a state it does not know as in"
        " progress."
    )
    page_count: int | None
    error_code: str | None = Field(description="Why a file `FAILED`, as a code; null otherwise.")
    uploaded_by: UUID
    duplicate_of: UUID | None = Field(
        default=None,
        description="Only on upload: an earlier file of this coaching with exactly the same bytes."
        " The new upload is kept anyway.",
    )
    purge_requested_at: datetime | None = Field(
        default=None,
        description="When an Owner or admin asked to delete the original for good (G-10). Null"
        " when nobody did. While `purged_at` is still null the deletion is in progress.",
    )
    purged_at: datetime | None = Field(
        default=None,
        description="When the original and its page pictures and text were deleted for good."
        " The questions made from the file stay. Null when it has not been deleted.",
    )
    created_at: datetime
    updated_at: datetime


class IngestFilePage(BaseModel):
    data: list[IngestFileOut]
    page: PageInfo


class IngestPageOut(BaseModel):
    page_no: int
    state: Literal["READY", "FAILED"]
    width: int | None
    height: int | None
    has_picture: bool = Field(description="False for a page of a Word file: it has text only.")
    text_chars: int = Field(description="How much text the document itself carries on this page.")
    text: str | None = Field(description="That text, as text (never markup).")
    figures: int = Field(description="Pictures found inside a Word page.")
    warnings: list[str] = Field(description="For example `EQUATION_AS_TEXT`: check it by eye.")
    error_code: str | None


class IngestPagesOut(BaseModel):
    data: list[IngestPageOut]


class StartedRun(BaseModel):
    id: UUID
    file_id: UUID
    state: Literal["RUNNING", "DONE", "PARTIAL", "FAILED", "CANCELLED"]
    pages_total: int
    pages_done: int
    pages_failed: int
    prompt_version: str = Field(description="Which built-in wording read the pages.")
    error_code: str | None
    started_at: datetime
    finished_at: datetime | None


class IngestRunsOut(BaseModel):
    data: list[StartedRun]


class CandidateOut(BaseModel):
    id: UUID
    file_id: UUID
    run_id: UUID
    page_no: int
    ordinal: int
    region: dict[str, float] | None = Field(
        description="The question's box on the page as fractions of its width and height."
    )
    content: dict[str, Any] = Field(
        description="What a person edits: the question as the editor stores it."
    )
    raw: dict[str, Any] = Field(description="What the model read, exactly; never changed.")
    findings: list[dict[str, str]] = Field(
        description="What the question checks say is wrong or missing (path, code, level, message)."
    )
    confidence: Literal["HIGH", "MEDIUM", "LOW"]
    warnings: list[str] = Field(
        description="`HANDWRITTEN`, `LOW_CONFIDENCE`, `ANSWER_NOT_READ`, `OVERPRECISE_ANSWER`."
    )
    state: Literal["NEW", "ACCEPTED", "REJECTED", "DUPLICATE"]
    question_id: UUID | None = Field(description="The question made, or the one it is the same as.")
    reject_reason: str | None
    revision: int = Field(description="Send as the ETag to change the content.")
    printed_number: str | None = Field(
        description="The number the page printed beside the question, as text."
    )
    section: str | None = Field(description="The section or subject heading it sat under.")
    pairing: Literal["NONE", "MATCHED", "CONFLICT", "AMBIGUOUS"] = Field(
        description="How it matched a line of the paper's answer key or solutions: `MATCHED`, or"
        " `CONFLICT` (the key disagrees with itself or with the page), `AMBIGUOUS` (the number is"
        " printed twice) or `NONE`. A suggestion only: nothing is written into the question."
    )
    pairing_note: str | None = Field(
        description="Why, in a sentence, when it is not a clean match."
    )
    key: KeyLineOut | None = Field(description="The key line it matched, with where it was read.")


class KeyLineOut(BaseModel):
    entry_id: UUID
    file_id: UUID
    file_name: str
    page_no: int
    number: str
    section: str | None
    answer_text: str | None = Field(description="The answer as the key prints it.")
    solution_text: str | None
    confidence: Literal["HIGH", "MEDIUM", "LOW"]


class UseKey(BaseModel):
    include_solution: bool = Field(
        default=False, description="Also copy the key's solution into the question."
    )


class UseKeysIn(BaseModel):
    dry_run: bool = Field(
        default=True,
        description="True (the default) only says what would change. Send false to do it.",
    )
    include_solution: bool = False


class KeyUseResult(BaseModel):
    candidate_id: UUID
    page_no: int
    printed_number: str | None
    result: Literal["APPLIED", "WOULD_APPLY", "SKIPPED"]
    reason: str | None = Field(
        description="Why a question was left: `CONFLICT`, `AMBIGUOUS`, `NONE` (a person looks at"
        " these), `PAGE_HAS_ITS_OWN_ANSWER`, `KEY_NOT_VISIBLE`, `KEY_ANSWER_UNREADABLE`."
    )


class KeyUseOut(BaseModel):
    dry_run: bool
    applied: int
    would_apply: int
    skipped: int
    data: list[KeyUseResult]


class CandidatesOut(BaseModel):
    data: list[CandidateOut]


class EditCandidate(BaseModel):
    content: dict[str, Any]


class RejectCandidate(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class SameAs(BaseModel):
    question_id: UUID


class CandidateDuplicateOut(BaseModel):
    question_id: UUID
    code: str
    exact: bool
    similarity_percent: int
    preview: str


class CandidateDuplicatesOut(BaseModel):
    data: list[CandidateDuplicateOut]


class IngestSettingsOut(BaseModel):
    model_id: UUID | None = Field(description="The model pages are read with; null until chosen.")
    revision: int = Field(description="0 until first saved. Send it as the ETag.")


class SaveIngestSettings(BaseModel):
    model_config = {"extra": "forbid"}

    model_id: UUID | None


GoldenKind = Literal["PRINTED", "SCANNED", "PHOTO", "HANDWRITTEN", "OTHER"]
GOLDEN_KINDS: tuple[str, ...] = ("PRINTED", "SCANNED", "PHOTO", "HANDWRITTEN", "OTHER")


class GoldenSetIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: GoldenKind = Field(
        default="PRINTED",
        description="What the pages are: the report is given per kind, so handwriting is never"
        " averaged with printed papers.",
    )


class GoldenSetOut(BaseModel):
    id: UUID
    name: str
    kind: GoldenKind
    cases: int = Field(description="How many questions are in the key.")
    created_at: datetime


class GoldenSetsOut(BaseModel):
    data: list[GoldenSetOut]


class GoldenCaseIn(BaseModel):
    candidate_id: UUID = Field(description="A candidate that was accepted.")


class GoldenCaseOut(BaseModel):
    id: UUID
    set_id: UUID
    file_id: UUID
    page_no: int
    candidate_id: UUID


Role = Literal["PAPER", "KEY", "SOLUTIONS", "MIXED", "OTHER"]


class GroupFileOut(BaseModel):
    file_id: UUID
    file_name: str
    kind: Kind
    state: State
    uploaded_by: UUID
    role: Role = Field(
        description="What the file is in this paper: its questions, its answer key, its solutions,"
        " a mix, or something else."
    )
    source: Literal["AI", "PERSON"] = Field(
        description="Who decided the place: the AI from what the pages say, or a person (final)."
    )
    evidence: str | None = Field(description="Why, in a sentence: what the pages were.")


class GroupOut(BaseModel):
    id: UUID
    label: str
    source: Literal["AI", "PERSON"]
    files: list[GroupFileOut] = Field(description="The files of this group that you may see.")
    hidden_files: int = Field(
        description="How many more files the group holds that you may not see (never named)."
    )
    updated_at: datetime
    pairing: PairingSummaryOut = Field(
        description="How the paper's questions matched the key, over the files you may see."
    )


class PairingSummaryOut(BaseModel):
    questions: int
    matched: int
    conflict: int
    ambiguous: int
    none: int
    unmatched_key_lines: list[KeyLineOut] = Field(
        description="Key or solution lines no question was matched to (at most 100): never dropped."
    )


class GroupsOut(BaseModel):
    data: list[GroupOut]


class PlaceFile(BaseModel):
    group_id: UUID | None = Field(
        default=None, description="An existing group to put the file in..."
    )
    new_group_label: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description="...or the name of a new group made for it (also how to take a file out of a"
        " group: give it a group of its own).",
    )
    role: Role

    @model_validator(mode="after")
    def _one_place(self) -> PlaceFile:
        if (self.group_id is None) == (self.new_group_label is None):
            raise ValueError("give either group_id or new_group_label")
        return self


class RenameGroup(BaseModel):
    label: str = Field(min_length=1, max_length=200)


class PurgePreviewOut(BaseModel):
    """What deleting an original would remove and keep (G-10, M13-D4): shown before it is asked."""

    file_name: str = Field(description="The name the person must type to confirm.")
    can_delete: bool = Field(
        description="False while the document is still being made (asking is then refused, 409),"
        " after deletion was asked for (it is in progress; asking again is safe) and after it"
        " is done (asking is refused, 409)."
    )
    pages: int = Field(description="Pages whose pictures and text will go.")
    picture_files: int = Field(description="Stored page pictures, thumbnails and figure crops.")
    text_pages: int = Field(description="Pages whose text will go.")
    bytes: int = Field(description="The original plus its counted page pictures.")
    open_candidates: int = Field(
        description="Candidate questions still waiting for a decision. They are closed as"
        " 'The source file was deleted.'"
    )
    questions_kept: int = Field(description="Questions made from this file. All of them stay.")
    backups_note: str = Field(
        description="Words for the screen: backups keep the file until they expire."
    )


class PurgeIn(BaseModel):
    confirm_name: str = Field(
        min_length=1,
        max_length=500,
        description="The file's name, typed by the person. The server compares it with the name"
        " it holds; a different name is refused (`INGEST_PURGE_NAME_MISMATCH`).",
    )
