"""Metered embedding calls for Find similar (M11 11c, F-04; design note M11-D5, §6; ADR-0031).

Embedding runs unattended, in a worker, after a question is saved. It is metered like every other
AI call, in three short steps so nothing is held while the provider works:

    reserve_embedding   a transaction: the switch, model and key checked, the cost estimated and
                        reserved against the coaching's monthly embedding cap and the budget of the
                        admin who switched Find similar on
    make_embedding      no transaction: the provider is asked
    settle_embedding    a transaction: the real cost recorded (or the reservation given back), and
                        the month's spending corrected to it

``embedding_target`` tells a module whether anything should be embedded at all, without a key.
"""

import math
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_UP, Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.errors import Conflict
from qbank.core.secretbox import Keyring, KeyUnreadable
from qbank.modules.ai import budget, catalogue
from qbank.modules.ai.keys import open_key
from qbank.modules.ai.models import AiModel, EmbeddingSetting
from qbank.modules.ai.names import ModelKind, Provider
from qbank.modules.ai.orchestrator import ProviderFactory
from qbank.modules.ai.providers.base import (
    Embedder,
    EmbeddingResult,
    ProviderError,
    ProviderErrorKind,
    checked_vectors,
)
from qbank.modules.ai.providers.registry import EMBEDDING_PROVIDERS

DIMENSIONS = 768  # M11-D1: half-precision vectors of this size; the table only takes this size
CHARS_PER_TOKEN = 3  # the orchestrator's rule of thumb: an estimate errs on the high side
_MILLION = Decimal(1_000_000)
_MICRO = Decimal("0.000001")


@dataclass(frozen=True, slots=True)
class EmbeddingTarget:
    """Find similar is on, with this model, charged to this admin."""

    model_ref: UUID
    model_id: str
    charged_user_id: UUID


@dataclass(frozen=True, slots=True)
class EmbeddingCall:
    """A reservation made, and what is needed to ask the provider."""

    run_id: UUID
    organization_id: UUID
    user_id: UUID
    model: AiModel
    provider: Provider
    api_key: str
    estimate_usd: Decimal | None
    period: date


@dataclass(frozen=True, slots=True)
class EmbeddingOutcome:
    """The vectors, or the kind of failure (never any text or number of either)."""

    result: EmbeddingResult | None
    failure: str | None
    latency_ms: int


def embedding_target(session: Session) -> EmbeddingTarget | None:
    """The caller's coaching's switch, if it is on; ``None`` when nothing should be embedded."""
    row = session.scalars(select(EmbeddingSetting)).first()
    if row is None or not row.enabled or row.model_id is None or row.charged_user_id is None:
        return None
    model = session.get(AiModel, row.model_id)
    if model is None:
        return None
    return EmbeddingTarget(row.model_id, model.model_id, row.charged_user_id)


def embedding_cost(model: AiModel, tokens: int) -> Decimal | None:
    """Dollars for ``tokens`` of input at the model's price (an embedding has no output), or
    ``None`` when the price is unknown. Exact decimals, rounded up to a millionth."""
    price_in = catalogue.effective(model).price_in
    if price_in is None:
        return None
    return (Decimal(tokens) * price_in / _MILLION).quantize(_MICRO, rounding=ROUND_UP)


def estimate_tokens(texts: list[str]) -> int:
    return math.ceil(sum(len(text) for text in texts) / CHARS_PER_TOKEN)


def _usable(model: AiModel | None) -> AiModel:
    if model is None or not model.available or not model.enabled:
        raise Conflict("The embedding model cannot be used now.", code="EMBEDDING_MODEL_UNUSABLE")
    if catalogue.effective(model).kind is not ModelKind.EMBEDDING or (
        Provider(model.provider) not in EMBEDDING_PROVIDERS
    ):
        raise Conflict("The chosen model is not an embedding model.", code="AI_MODEL_NOT_EMBEDDING")
    return model


def reserve_embedding(
    session: Session,
    keyring: Keyring | None,
    *,
    organization_id: UUID,
    texts: list[str],
    run_id: UUID,
    now: datetime | None = None,
) -> EmbeddingCall:
    """Check the switch, the model and the key, then reserve the estimated cost against the
    month's cap and the charged admin's budget. Refused with a ``Conflict`` whose code says why
    (``FIND_SIMILAR_OFF``, ``EMBEDDING_CAP_REACHED``, ``AI_BUDGET_EXCEEDED``, ``AI_KEY_MISSING``,
    and so on)."""
    row = session.scalars(
        select(EmbeddingSetting)
        .where(EmbeddingSetting.organization_id == organization_id)
        .with_for_update()  # two jobs cannot both pass the cap
    ).first()
    if row is None or not row.enabled or row.model_id is None or row.charged_user_id is None:
        raise Conflict("Find similar is switched off.", code="FIND_SIMILAR_OFF")
    model = _usable(session.get(AiModel, row.model_id))
    provider = Provider(model.provider)
    try:
        key = open_key(session, keyring, organization_id, provider)
    except KeyUnreadable:
        raise Conflict(
            "The stored key could not be opened. An admin must enter it again.",
            code="AI_KEY_UNREADABLE",
        ) from None
    if key is None:
        raise Conflict(
            f"No {provider.value.title()} key is stored. An admin adds one under AI keys.",
            code="AI_KEY_MISSING",
        )
    estimate = embedding_cost(model, estimate_tokens(texts))
    period = budget.period_of(now or datetime.now(UTC))
    spent = (
        row.spent_usd if row.spent_period == period and row.spent_usd is not None else Decimal(0)
    )
    if row.monthly_cap_usd <= 0 or (
        estimate is not None and spent + estimate > row.monthly_cap_usd
    ):
        raise Conflict(
            "This month's cap for Find similar is reached.", code="EMBEDDING_CAP_REACHED"
        )
    budget.reserve(
        session,
        organization_id=organization_id,
        user_id=row.charged_user_id,
        run_id=run_id,
        estimate_usd=estimate,
        now=now,
    )
    row.spent_period, row.spent_usd = period, spent + (estimate or Decimal(0))
    return EmbeddingCall(
        run_id, organization_id, row.charged_user_id, model, provider, key, estimate, period
    )


def make_embedding(
    call: EmbeddingCall, providers: ProviderFactory, texts: list[str]
) -> EmbeddingOutcome:
    """Ask the provider for one vector per text and check them. No transaction is open."""
    began = time.monotonic()

    def took() -> int:
        return round((time.monotonic() - began) * 1000)

    adapter = providers(call.provider)
    if not isinstance(adapter, Embedder):
        return EmbeddingOutcome(None, ProviderErrorKind.BAD_REQUEST.value, took())
    try:
        result = adapter.embed(
            call.api_key, model_id=call.model.model_id, texts=texts, dimensions=DIMENSIONS
        )
        vectors = checked_vectors(result.vectors, count=len(texts), dimensions=DIMENSIONS)
    except ProviderError as problem:
        return EmbeddingOutcome(None, problem.kind.value, took())
    return EmbeddingOutcome(
        EmbeddingResult(vectors, result.tokens_in, result.cost_usd), None, took()
    )


def settle_embedding(
    session: Session, call: EmbeddingCall, outcome: EmbeddingOutcome
) -> Decimal | None:
    """Record what the call cost, or give the reservation back when it failed, and correct the
    month's spending from the estimate to that. Returns the dollars recorded, if known."""
    actual: Decimal | None = None
    if outcome.result is None:
        budget.release(session, organization_id=call.organization_id, run_id=call.run_id)
    else:
        actual = outcome.result.cost_usd
        if actual is None and outcome.result.tokens_in is not None:
            actual = embedding_cost(call.model, outcome.result.tokens_in)
        # Unknown real cost: the ledger keeps the estimate, and so does the month's count.
        budget.settle(
            session, organization_id=call.organization_id, run_id=call.run_id, actual_usd=actual
        )
    row = session.scalars(
        select(EmbeddingSetting)
        .where(EmbeddingSetting.organization_id == call.organization_id)
        .with_for_update()
    ).first()
    if row is not None and row.spent_period == call.period and row.spent_usd is not None:
        reserved = call.estimate_usd or Decimal(0)
        if outcome.result is None:
            counted = Decimal(0)
        else:
            counted = actual if actual is not None else reserved
        row.spent_usd = max(row.spent_usd - reserved + counted, Decimal(0))
    return actual
