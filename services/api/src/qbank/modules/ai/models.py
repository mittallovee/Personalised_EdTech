from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class ProviderKey(Base):
    """A coaching's API key for one provider, sealed (migration 0034, ADR-0023).

    The clear key is never stored: ``ciphertext`` is AES-256-GCM output, ``nonce`` its nonce and
    ``key_id`` names the master key that sealed it. ``last4`` is all that is ever shown.
    """

    __tablename__ = "ai_provider_keys"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    provider: Mapped[str] = mapped_column(String(20))
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    nonce: Mapped[bytes] = mapped_column(LargeBinary)
    key_id: Mapped[str] = mapped_column(String(20))
    last4: Mapped[str] = mapped_column(String(4))
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    # When this provider's model list was last fetched, and the kind of failure of the last try
    # (``None`` when it worked). Never any text from the provider.
    models_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    models_error: Mapped[str | None] = mapped_column(String(30))


class AiModel(Base):
    """One model a provider lists for a coaching (migration 0035, H-03, H-17).

    ``supports_*`` and ``price_*`` are what the provider's list said; the ``overlay_*`` columns are
    the admin's own values and win where set. A refresh changes the first group and ``available``,
    never the overlay or ``enabled``. Prices are US dollars per million tokens, exact, ``None`` =
    unknown.
    """

    __tablename__ = "ai_models"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    provider: Mapped[str] = mapped_column(String(20))
    model_id: Mapped[str] = mapped_column(String(200))
    display_name: Mapped[str] = mapped_column(String(300))
    supports_vision: Mapped[bool | None] = mapped_column(Boolean)
    supports_json: Mapped[bool | None] = mapped_column(Boolean)
    context_tokens: Mapped[int | None] = mapped_column(Integer)
    # CHAT or EMBEDDING (migration 0062): from the provider's list, unless the admin corrected it.
    kind: Mapped[str] = mapped_column(String(10), default="CHAT", server_default="CHAT")
    overlay_kind: Mapped[str | None] = mapped_column(String(10))
    price_in: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    price_out: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    overlay_supports_vision: Mapped[bool | None] = mapped_column(Boolean)
    overlay_supports_json: Mapped[bool | None] = mapped_column(Boolean)
    overlay_price_in: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    overlay_price_out: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    overlay_batch_supported: Mapped[bool | None] = mapped_column(Boolean)
    overlay_batch_discount: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    available: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")


class AiSettings(Base):
    """A coaching's dollar-to-rupee rate and default monthly budget (migration 0036).

    ``None`` rate = not entered, so no budget can be applied; ``None`` budget = no limit.
    """

    __tablename__ = "ai_settings"

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    usd_to_inr: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    default_budget_inr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    updated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class EmbeddingSetting(Base):
    """Whether Find similar is on for a coaching, with which model, its monthly cap in US dollars
    and the admin who is charged for embedding (migration 0063, M11-D5)."""

    __tablename__ = "ai_embedding_settings"

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean)
    model_id: Mapped[UUID | None] = mapped_column()
    monthly_cap_usd: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    charged_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    updated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    # What embedding has cost in ``spent_period`` (the first day of a month, India time), counted
    # against the cap (migration 0064). An estimate is added when reserved, corrected when settled.
    spent_period: Mapped[date | None] = mapped_column(Date)
    spent_usd: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    # Preparing the whole bank (migration 0065): the run going now, or none; when the last one
    # started and ended; and why it stopped early, as a code (``CANCELLED``, a refusal's code).
    backfill_run: Mapped[UUID | None] = mapped_column()
    backfill_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    backfill_finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    backfill_problem: Mapped[str | None] = mapped_column(String(60))


class OperationSetting(Base):
    """The model, mode and fallbacks a coaching offers first for one operation (migration 0036)."""

    __tablename__ = "ai_operation_settings"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    operation: Mapped[str] = mapped_column(String(20))
    default_model_id: Mapped[UUID | None] = mapped_column()
    default_mode: Mapped[str] = mapped_column(String(10), default="NOW", server_default="NOW")
    fallback_1_id: Mapped[UUID | None] = mapped_column()
    fallback_2_id: Mapped[UUID | None] = mapped_column()
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    updated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class AiBudget(Base):
    """A person's own monthly budget in rupees, where not the default (migration 0036)."""

    __tablename__ = "ai_budgets"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    monthly_inr: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    updated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class LedgerEntry(Base):
    """One entry of the append-only usage ledger (migration 0037, M5 design note §7).

    Entries are only ever added: a trigger refuses UPDATE, DELETE and TRUNCATE. ``period`` is the
    first day of the month, in India time, in which the run began.
    """

    __tablename__ = "ai_ledger"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    run_id: Mapped[UUID | None] = mapped_column()
    entry_kind: Mapped[str] = mapped_column(String(12))
    period: Mapped[date] = mapped_column(Date)
    amount_usd: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    amount_inr: Mapped[Decimal | None] = mapped_column(Numeric(16, 4))
    rate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4))
    cost_kind: Mapped[str | None] = mapped_column(String(10))
    note: Mapped[str | None] = mapped_column(String(300))
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class PromptTemplate(Base):
    """A prompt a person can pick, at platform, coaching or personal level (migration 0038).

    ``active_version_id`` is the version in use (platform and coaching levels); a coaching template
    with none follows the platform default. ``based_on_version_id`` is the platform version a
    coaching prompt was last derived from or acknowledged.
    """

    __tablename__ = "prompt_templates"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID | None] = mapped_column(ForeignKey("organizations.id"))
    scope: Mapped[str] = mapped_column(String(10))
    operation: Mapped[str] = mapped_column(String(20))
    owner_user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    target_language: Mapped[str | None] = mapped_column(String(3))
    active_version_id: Mapped[UUID | None] = mapped_column()
    based_on_version_id: Mapped[UUID | None] = mapped_column()
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class PromptVersion(Base):
    """One saved text of a prompt. Never changed after it is saved (a trigger refuses it)."""

    __tablename__ = "prompt_versions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID | None] = mapped_column(ForeignKey("organizations.id"))
    template_id: Mapped[UUID] = mapped_column(ForeignKey("prompt_templates.id"))
    version_no: Mapped[int] = mapped_column(Integer)
    instructions: Mapped[str] = mapped_column(String(8000))
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(3, 2))
    change_note: Mapped[str] = mapped_column(String(300))
    author_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    content_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class PromptActivation(Base):
    """One switch of a template's active version: activate, rollback, reset or adopt a default."""

    __tablename__ = "prompt_activations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID | None] = mapped_column(ForeignKey("organizations.id"))
    template_id: Mapped[UUID] = mapped_column(ForeignKey("prompt_templates.id"))
    version_id: Mapped[UUID | None] = mapped_column(ForeignKey("prompt_versions.id"))
    action: Mapped[str] = mapped_column(String(15))
    activated_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    activated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class GlossaryEntry(Base):
    """A term a coaching wants translated one fixed way into one language (migration 0039)."""

    __tablename__ = "translation_glossary"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    language: Mapped[str] = mapped_column(String(3))
    source_term: Mapped[str] = mapped_column(String(200))
    target_term: Mapped[str] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(String(300))
    revision: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    updated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class AiRun(Base):
    """One run of an operation on a question (migration 0040, M5 design note §6).

    ``question_revision_id`` and ``question_revision`` pin the working revision the run read, so
    the result is applied only to that exact text. ``prompt_version_id`` is ``None`` for a one-off
    prompt, whose text is kept here and nowhere else. The run's cost is in the ledger, by run id.
    """

    __tablename__ = "ai_runs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    question_id: Mapped[UUID]
    operation: Mapped[str] = mapped_column(String(20))
    mode: Mapped[str] = mapped_column(String(10), default="NOW", server_default="NOW")
    status: Mapped[str] = mapped_column(String(20), default="RUNNING", server_default="RUNNING")
    apply_status: Mapped[str] = mapped_column(
        String(12), default="NOT_APPLIED", server_default="NOT_APPLIED"
    )
    is_test: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    question_revision_id: Mapped[UUID]
    question_revision: Mapped[int] = mapped_column(Integer)
    prompt_source: Mapped[str] = mapped_column(String(10))
    prompt_version_id: Mapped[UUID | None]
    one_off_instructions: Mapped[str | None]
    extra_instructions: Mapped[str | None]
    prompt_hash: Mapped[str] = mapped_column(String(64))
    model_ref: Mapped[UUID | None]
    answered_by: Mapped[str | None]
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error_code: Mapped[str | None]
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Economy (batch) runs, migration 0042: what is kept to finish the run hours later.
    request: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    provider_batch_id: Mapped[str | None]
    submit_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    batch_discount: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))


class AiRunAttempt(Base):
    """One call to a provider within a run: the first model and each fallback (migration 0040)."""

    __tablename__ = "ai_run_attempts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    run_id: Mapped[UUID]
    position: Mapped[int] = mapped_column(Integer)
    model_ref: Mapped[UUID | None]
    provider_model: Mapped[str]
    outcome: Mapped[str]
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )


class AnswerCheck(Base):
    """Two models' answers to one revision, beside its stored key (migration 0059, Q-01)."""

    __tablename__ = "answer_checks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    question_id: Mapped[UUID]
    question_revision_id: Mapped[UUID]
    question_revision: Mapped[int] = mapped_column(Integer)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    run_a_id: Mapped[UUID]
    run_b_id: Mapped[UUID]
    outcome: Mapped[str] = mapped_column(String(12))
    detail: Mapped[dict[str, Any]] = mapped_column(JSONB)
    resolved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_note: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
