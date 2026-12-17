from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from qbank.modules.ai.names import Mode, ModelKind, Operation, Provider, Scope


class SetKey(BaseModel):
    """The key as the provider gave it. Write-only: no response ever carries it."""

    key: SecretStr = Field(
        description="The provider's API key, as copied from the provider. It is sealed on the"
        " server and never shown again; only its last four characters are.",
    )


class ProviderKeyOut(BaseModel):
    provider: Provider
    configured: bool
    last4: str | None = Field(
        description="The last four characters, so a person can tell which key is stored."
    )
    updated_at: datetime | None


class KeysOut(BaseModel):
    encryption_ready: bool = Field(
        description="False when the server has no master encryption key: keys cannot be stored"
        " until whoever runs the server sets `AI_KEYS_MASTER_KEY`."
    )
    data: list[ProviderKeyOut]


# --- The model list (H-03, H-17) -----------------------------------------------------------------

Price = Annotated[Decimal, Field(ge=0, le=100000, max_digits=12, decimal_places=6)]
Discount = Annotated[Decimal, Field(gt=0, le=1, max_digits=5, decimal_places=4)]


class OverlayOut(BaseModel):
    """What the admin entered; null where nothing was entered (the provider's value counts)."""

    kind: ModelKind | None
    supports_vision: bool | None
    supports_json: bool | None
    price_in: str | None
    price_out: str | None
    batch_supported: bool | None
    batch_discount: str | None


class ModelOut(BaseModel):
    id: UUID
    provider: Provider
    model_id: str
    display_name: str
    enabled: bool
    available: bool = Field(
        description="False when the provider's list no longer includes it; it cannot be enabled."
    )
    kind: ModelKind = Field(
        description="Effective: `CHAT` answers questions, `EMBEDDING` is only for Find similar."
    )
    supports_vision: bool | None = Field(description="Effective: the overlay, else the provider's.")
    supports_json: bool | None = Field(description="Effective: the overlay, else the provider's.")
    context_tokens: int | None
    price_in_per_mtok: str | None = Field(
        description="US dollars per million input tokens, effective; null = unknown."
    )
    price_out_per_mtok: str | None = Field(
        description="US dollars per million output tokens, effective; null = unknown."
    )
    price_source: Literal["PROVIDER", "ADMIN", "UNKNOWN"]
    batch_supported: bool = Field(
        description="Whether Economy (batch) runs are offered: only when the admin says so."
    )
    batch_discount: str | None
    overlay: OverlayOut
    fetched_at: datetime
    revision: int


class ProviderStateOut(BaseModel):
    provider: Provider
    configured: bool = Field(description="Whether the coaching has a key stored for it.")
    last_refreshed_at: datetime | None
    last_error: str | None = Field(
        description="The kind of failure of the last refresh (`AUTH`, `RATE_LIMITED`, `TIMEOUT`,"
        " `UNAVAILABLE`, `NO_KEY`, `KEY_UNREADABLE` ...), or null when it worked."
    )


class ModelsOut(BaseModel):
    data: list[ModelOut]
    providers: list[ProviderStateOut]


class OverlayIn(BaseModel):
    """Only what is sent changes. A value of `null` removes the admin's entry for that fact, so the
    provider's value counts again."""

    model_config = ConfigDict(extra="forbid")

    kind: ModelKind | None = None
    supports_vision: bool | None = None
    supports_json: bool | None = None
    price_in: Price | None = None
    price_out: Price | None = None
    batch_supported: bool | None = None
    batch_discount: Discount | None = None


class UpdateModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool | None = Field(
        default=None, description="Offer the model to faculty (true) or stop offering it (false)."
    )
    overlay: OverlayIn | None = None


class RefreshIn(BaseModel):
    provider: Provider


class RefreshOut(BaseModel):
    job_id: UUID


# --- Operation defaults, the rate and budgets (H-03, H-05, H-06) ----------------------------------

Rate = Annotated[Decimal, Field(gt=0, le=10000, max_digits=10, decimal_places=4)]
Rupees = Annotated[Decimal, Field(ge=0, le=1000000000, max_digits=12, decimal_places=2)]


class SettingsOut(BaseModel):
    usd_to_inr: str | None = Field(
        description="Rupees per US dollar, as the admin entered it. Null = not entered: budgets"
        " cannot be applied until it is."
    )
    default_budget_inr: str | None = Field(
        description="Monthly budget per person in rupees where they have none of their own."
        " Null = no limit."
    )
    revision: int


class SaveSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    usd_to_inr: Rate | None = Field(description="Null clears it.")
    default_budget_inr: Rupees | None = Field(description="Null = no limit.")


class ModelRef(BaseModel):
    id: UUID
    provider: Provider
    model_id: str
    display_name: str
    enabled: bool
    available: bool


class OperationOut(BaseModel):
    operation: Operation
    default_model: ModelRef | None
    mode: Mode
    fallbacks: list[ModelRef]
    problem: Literal["MODEL_UNAVAILABLE", "MODEL_DISABLED"] | None = Field(
        description="Why a run would refuse the chosen model today; null when it can be used."
    )
    revision: int = Field(description="0 until first saved. Send it as the ETag.")


class OperationsOut(BaseModel):
    data: list[OperationOut]


class SaveOperation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_model_id: UUID | None = Field(
        description="The model offered first (an id from the model list), or null for none."
    )
    mode: Mode = Mode.NOW
    fallback_model_ids: list[UUID] = Field(
        default_factory=list,
        max_length=2,
        description="Tried in order if the first model fails in a way that may pass.",
    )


class BudgetOut(BaseModel):
    user_id: UUID
    display_name: str | None
    monthly_inr: str
    revision: int


class BudgetsOut(BaseModel):
    data: list[BudgetOut]


class SaveBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monthly_inr: Rupees = Field(description="0 means this person may not use AI.")


# --- Usage and cost (H-05, H-06) ----------------------------------------------------------------


class UsageOut(BaseModel):
    period: str = Field(description="The month, `YYYY-MM`, in India time.")
    spent_usd: str = Field(
        description="What providers billed (and what is reserved for runs in progress)."
    )
    spent_inr: str = Field(
        description="The same in rupees, at the rate in force when each cost was recorded."
    )
    limit_inr: str | None = Field(
        description="The person's monthly budget (their own, else the coaching's default);"
        " null = none."
    )
    remaining_inr: str | None = Field(
        description="What is left of the budget; null when there is no limit or no rate."
    )
    state: Literal["NO_LIMIT", "OK", "WARNING", "REACHED", "OFF"] = Field(
        description="`WARNING` from 80 % of the budget, `REACHED` at 100 % (new runs are refused),"
        " `OFF` when a budget is set but no dollar-to-rupee rate has been entered."
    )


class PersonUsageOut(UsageOut):
    user_id: UUID
    display_name: str | None


class UsageListOut(BaseModel):
    period: str
    data: list[PersonUsageOut]


class AdjustUsage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    amount_usd: Annotated[Decimal, Field(max_digits=12, decimal_places=6)] = Field(
        description="US dollars to add (positive) or take off (negative) this month's usage."
    )
    note: str = Field(min_length=1, max_length=300, description="Why, e.g. the invoice it follows.")


# --- The prompt library (H-13) --------------------------------------------------------------------

Temperature = Annotated[Decimal, Field(ge=0, le=1, max_digits=3, decimal_places=2)]


class VersionSummary(BaseModel):
    id: UUID
    version_no: int
    change_note: str
    author_id: UUID | None
    author_name: str | None
    created_at: datetime
    temperature: str | None
    content_hash: str


class VersionOut(VersionSummary):
    template_id: UUID
    instructions: str = Field(description="The editable part: plain text with `{{placeholders}}`.")
    operation: Operation
    scope: Scope
    is_active: bool


class TemplateOut(BaseModel):
    id: UUID
    scope: Scope
    operation: Operation
    name: str
    target_language: str | None
    owner_user_id: UUID | None
    revision: int = Field(description="Send as the ETag to activate, reset, adopt or dismiss.")
    active_version: VersionSummary | None = Field(
        description="The version in use (for a personal prompt, its latest). A coaching prompt with"
        " none follows the platform default."
    )
    latest_version: VersionSummary | None
    update_available: VersionSummary | None = Field(
        description="A newer platform default this coaching's prompt has not looked at yet."
    )


class TemplatesOut(BaseModel):
    data: list[TemplateOut]


class LockedPartsOut(BaseModel):
    operation: Operation
    safety_preamble: str
    required_placeholders: list[str]
    optional_placeholders: list[str]
    max_instruction_chars: int


class LockedOut(BaseModel):
    data: list[LockedPartsOut]


class VersionsOut(BaseModel):
    data: list[VersionSummary]


class SaveVersion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Scope = Field(
        description="Where the prompt lives: coaching, personal or (platform admin) platform."
    )
    operation: Operation
    template_id: UUID | None = Field(
        default=None, description="Add to this prompt; otherwise the prompt is found or started."
    )
    name: str | None = Field(
        default=None, max_length=100, description="Required to start a personal prompt."
    )
    target_language: str | None = Field(
        default=None,
        max_length=3,
        description="Translation only: a coaching prompt for one target language.",
    )
    instructions: str = Field(max_length=10000)
    temperature: Temperature | None = None
    change_note: str = Field(min_length=1, max_length=300)


class SavedVersion(BaseModel):
    template: TemplateOut
    version: VersionOut


class ActivateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version_id: UUID


class ValidateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation: Operation
    instructions: str = Field(max_length=20000)


class ProblemOut(BaseModel):
    code: str
    message: str


class ValidateOut(BaseModel):
    ok: bool
    problems: list[ProblemOut]


class PromptDiffLineOut(BaseModel):
    op: Literal["same", "removed", "added"]
    text: str


class PromptDiffOut(BaseModel):
    changed: bool
    lines: list[PromptDiffLineOut]
    temperature_from: str | None
    temperature_to: str | None


# --- The translation glossary (H-14) ------------------------------------------------------------


class GlossaryEntryOut(BaseModel):
    id: UUID
    language: str
    source_term: str
    target_term: str
    note: str | None
    revision: int = Field(description="Send as the ETag to change or remove the entry.")
    updated_at: datetime


class GlossaryOut(BaseModel):
    data: list[GlossaryEntryOut]


class AddGlossaryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str = Field(max_length=3, description="The target language tag, e.g. `hi`.")
    source_term: str = Field(min_length=1, max_length=200)
    target_term: str = Field(min_length=1, max_length=200)
    note: str | None = Field(default=None, max_length=300)


class ChangeGlossaryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_term: str = Field(min_length=1, max_length=200)
    target_term: str = Field(min_length=1, max_length=200)
    note: str | None = Field(default=None, max_length=300)


# --- Runs (H-04, H-07) -------------------------------------------------------------------------


class StartRun(BaseModel):
    operation: Operation
    extra_instructions: str | None = Field(
        default=None,
        max_length=1000,
        description="A few more instructions for this run only, added after the locked safety"
        " preamble.",
    )
    prompt: str | None = Field(
        default=None,
        max_length=8000,
        description="A one-off prompt for this run only. It is checked like any prompt and kept on"
        " the run, nowhere else.",
    )
    personal_prompt_id: UUID | None = Field(
        default=None, description="One of the person's own prompts; its latest version is used."
    )
    model_id: UUID | None = Field(
        default=None, description="A model of the coaching; the operation's default when omitted."
    )
    target_language: str | None = Field(
        default=None,
        pattern="^[a-z]{2,3}$",
        description="The language to translate into (`TRANSLATE` only), such as `hi`.",
    )
    mode: Mode | None = Field(
        default=None,
        description="`NOW` (normal price, answered at once) or `ECONOMY` (a batch at about half"
        " price, finished later, with a notification). The operation's default when omitted.",
    )
    test: bool = Field(
        default=False,
        description="A test run: the same call and cost, but nothing is ever written to the"
        " question.",
    )


class RunAttemptOut(BaseModel):
    position: int
    model: str
    outcome: str = Field(description="`OK`, or the kind of failure (`TIMEOUT`, `RATE_LIMITED`...).")
    tokens_in: int | None
    tokens_out: int | None
    latency_ms: int | None


class RunOut(BaseModel):
    id: UUID
    question_id: UUID
    operation: Operation
    mode: Mode
    status: Literal["RUNNING", "SUCCEEDED", "FAILED"] = Field(
        description="The coarse state: `RUNNING` until the run has ended (an Economy run that is"
        " waiting is `RUNNING`), then `SUCCEEDED`, or `FAILED` when it ended without a result that"
        " was applied or offered (including cancelled, expired and unconfirmed runs). `phase` says"
        " exactly which."
    )
    phase: str = Field(
        description="**Extensible: new values may be added, and a client must treat one it does not"
        " know as still in progress.** `RUNNING` (a Now run in progress); for an Economy run"
        " `QUEUED`, `SUBMITTING`, `SUBMITTED`, then an ending: `SUCCEEDED`, `FAILED`, `CANCELLED`,"
        " `EXPIRED`, or `SUBMISSION_UNKNOWN` (the provider never confirmed it; an admin must"
        " settle it)."
    )
    cancel_requested: bool = Field(
        description="The person asked to cancel; whatever still arrives is never applied."
    )
    apply_status: Literal["NOT_APPLIED", "APPLIED", "OUT_OF_DATE", "NEEDS_REVIEW"] = Field(
        description="What happened to the result: applied to the question, not applied (a test, a"
        " suggestion or a failure), out of date (the question changed meanwhile) or needing review"
        " (the person can no longer edit it)."
    )
    is_test: bool
    requested_by: UUID
    prompt_source: Literal["ONE_OFF", "PERSONAL", "COACHING", "PLATFORM"]
    prompt_version_id: UUID | None
    answered_by: str | None = Field(description="The model that answered, after any fallback.")
    result: dict[str, Any] | None = Field(
        description="`output`: what the model chose. `before`: what it replaced."
    )
    error_code: str | None
    started_at: datetime
    finished_at: datetime | None
    attempts: list[RunAttemptOut]


class RunsOut(BaseModel):
    data: list[RunOut]


class ResolveRun(BaseModel):
    actual_usd: Decimal | None = Field(
        default=None,
        ge=0,
        le=100000,
        max_digits=12,
        decimal_places=6,
        description="What the provider's own billing shows this run cost, in US dollars; omit when"
        " it cost nothing. Replaces the held reservation.",
    )


class ModelChoiceOut(BaseModel):
    id: UUID
    provider: Provider
    display_name: str
    price_in_per_mtok: str | None = Field(
        description="US dollars per million input tokens; null = unknown."
    )
    price_out_per_mtok: str | None = Field(
        description="US dollars per million output tokens; null = unknown."
    )
    economy: bool = Field(description="Whether an Economy (batch) run is possible with this model.")


class OperationChoiceOut(BaseModel):
    operation: Operation
    default_model_id: UUID | None = Field(
        description="The model offered first, or null when none is set or it cannot be used now."
    )
    mode: Mode


class RunOptionsOut(BaseModel):
    operations: list[OperationChoiceOut]
    models: list[ModelChoiceOut]


class QualityRowOut(BaseModel):
    operation: Operation
    model: str | None = Field(description="The model that answered; empty when none did.")
    prompt_name: str | None = Field(description="The prompt's name; empty for a one-off prompt.")
    prompt_version: int | None = Field(description="The prompt's version number, if it has one.")
    prompt_source: str = Field(description="ONE_OFF, PERSONAL, COACHING or PLATFORM.")
    runs: int = Field(description="Finished runs counted: succeeded and failed.")
    succeeded: int
    failed: int
    success_percent: int | None = Field(description="Succeeded out of finished, in whole percent.")
    offered: int = Field(
        description="Succeeded runs that suggested a change a person must apply (solve, verify,"
        " translate)."
    )
    applied: int = Field(description="Of those, how many a person applied.")
    applied_percent: int | None
    fields_checked: int = Field(
        description="Fields the AI wrote (labels, or answer and solution) in applied runs whose"
        " question was later sent for review."
    )
    fields_kept: int = Field(description="Of those, how many are unchanged in what was sent in.")
    kept_percent: int | None
    median_cost_usd: str | None = Field(description="Typical cost of a run in US dollars.")
    median_seconds: str | None = Field(description="Typical time of a run, in seconds.")
    too_few: bool = Field(description="Fewer than 20 runs: the shares mean little.")


class QualityOut(BaseModel):
    start: date
    end: date
    data: list[QualityRowOut]
    test_runs: int = Field(description="Runs left out because they were tests.")
    cancelled_runs: int = Field(description="Runs left out because they were cancelled.")
    unfinished_runs: int = Field(description="Runs left out because they had not finished.")
    truncated: bool = Field(
        description="More runs than the 5,000 the table reads: narrow the dates to see them all."
    )


# --- Find similar (M11) --------------------------------------------------------------------------

Dollars = Annotated[Decimal, Field(ge=0, le=10000, max_digits=7, decimal_places=2)]


class EmbeddingOut(BaseModel):
    enabled: bool
    model: ModelRef | None
    monthly_cap_usd: str = Field(description="The most embedding may cost in a month, US dollars.")
    charged_to: str | None = Field(description="Name of the admin whose budget embedding uses.")
    problem: str | None = Field(
        description="Why nothing could be embedded today, or null: `NO_KEY` (no OpenAI or Google"
        " key for it), `MODEL_UNAVAILABLE`, `MODEL_DISABLED`, `MODEL_NOT_EMBEDDING`."
    )
    total: int = Field(description="Questions that can be prepared: not archived, with text.")
    ready: int = Field(description="Of those, prepared with the chosen model.")
    preparing: bool = Field(description="A preparation of the whole bank is going now.")
    last_stop: str | None = Field(
        description="Why the last preparation stopped early, or null: `CANCELLED`,"
        " `EMBEDDING_CAP_REACHED`, `AI_BUDGET_EXCEEDED`, `AI_KEY_MISSING`, a provider's refusal."
    )
    revision: int


class BackfillOut(BaseModel):
    total: int = Field(description="Questions that can be prepared.")
    ready: int = Field(description="Already prepared with the chosen model.")
    due: int = Field(description="Still to prepare.")
    estimate_usd: str | None = Field(
        description="The most preparing them could cost, US dollars; null if the price is unknown."
    )
    started: bool = Field(description="False for a dry run, or when nothing is due.")


class EmbeddingsDeleted(BaseModel):
    deleted: int = Field(description="How many questions' vectors were removed.")


class SaveEmbedding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    model_id: UUID | None = Field(description="An embedding model from the model list.")
    monthly_cap_usd: Dollars
