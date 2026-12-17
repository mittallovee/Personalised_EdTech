"""The switch for Find similar (M11 11b, F-04; design note M11-D2, D5; ADR-0031).

An admin chooses an embedding model and a monthly cap and switches the feature on; the admin who
switched it on, or last changed the model, is the one charged. Nothing is embedded here.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, PreconditionFailed, ValidationFailed
from qbank.core.etag import etag, require_if_match
from qbank.core.permissions import Action, require
from qbank.modules.ai import catalogue
from qbank.modules.ai.models import AiModel, EmbeddingSetting, ProviderKey
from qbank.modules.ai.names import ModelKind, Provider
from qbank.modules.ai.providers.registry import EMBEDDING_PROVIDERS
from qbank.modules.audit.public import record_event
from qbank.modules.search.public import embedding_progress

ENTITY_TYPE = "ai_embedding_settings"
DEFAULT_CAP_USD = Decimal("5")


@dataclass(frozen=True, slots=True)
class EmbeddingView:
    revision: int
    enabled: bool
    model: AiModel | None
    monthly_cap_usd: Decimal
    charged_user_id: UUID | None
    problem: str | None  # why nothing could be embedded today, as a code
    total: int = 0  # questions that can be prepared (not archived, with text)
    ready: int = 0  # of those, prepared with the chosen model
    backfill_running: bool = False
    backfill_problem: str | None = None  # why the last preparation run stopped early
    backfill_finished_at: datetime | None = None


def _org(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise PreconditionFailed("No coaching to change Find similar for.")
    return organization_id


def _keyed(session: Session, organization_id: UUID) -> set[str]:
    """The providers that offer embeddings and have a key stored."""
    return set(
        session.scalars(
            select(ProviderKey.provider).where(
                ProviderKey.organization_id == organization_id,
                ProviderKey.provider.in_([p.value for p in EMBEDDING_PROVIDERS]),
            )
        )
    )


def _problem(model: AiModel | None, keyed: set[str]) -> str | None:
    if not keyed or (model is not None and model.provider not in keyed):
        return "NO_KEY"
    if model is None:
        return None
    if not model.available:
        return "MODEL_UNAVAILABLE"
    if not model.enabled:
        return "MODEL_DISABLED"
    if catalogue.effective(model).kind is not ModelKind.EMBEDDING:
        return "MODEL_NOT_EMBEDDING"
    return None


def _model(session: Session, organization_id: UUID, model_id: UUID) -> AiModel:
    model = session.scalars(
        select(AiModel).where(AiModel.id == model_id, AiModel.organization_id == organization_id)
    ).first()
    if model is None:
        raise ValidationFailed("There is no such model here.", code="AI_MODEL_NOT_FOUND")
    return model


def _require_usable(model: AiModel, keyed: set[str]) -> None:
    """A model that could embed today, or the reason it could not."""
    if not keyed:
        raise Conflict(
            "Find similar needs an OpenAI or Google key; add one under AI keys.",
            code="AI_KEY_MISSING",
        )
    provider = Provider(model.provider)
    if catalogue.effective(model).kind is not ModelKind.EMBEDDING or (
        provider not in EMBEDDING_PROVIDERS
    ):
        raise Conflict(
            f"{model.display_name} is not an embedding model.", code="AI_MODEL_NOT_EMBEDDING"
        )
    if model.provider not in keyed:
        raise Conflict(
            f"No {provider.value.title()} key is stored. An admin adds one under AI keys.",
            code="AI_KEY_MISSING",
        )
    if not model.available:
        raise Conflict(
            f"The provider no longer lists {model.display_name}.", code="AI_MODEL_UNAVAILABLE"
        )
    if not model.enabled:
        raise Conflict(
            f"{model.display_name} is not enabled. Enable it under the models first.",
            code="AI_MODEL_NOT_ENABLED",
        )


def _view(session: Session, organization_id: UUID, row: EmbeddingSetting | None) -> EmbeddingView:
    keyed = _keyed(session, organization_id)
    if row is None:
        return EmbeddingView(0, False, None, DEFAULT_CAP_USD, None, _problem(None, keyed))
    model = _model(session, organization_id, row.model_id) if row.model_id else None
    progress = embedding_progress(session, model.id) if model is not None else None
    return EmbeddingView(
        row.revision,
        row.enabled,
        model,
        row.monthly_cap_usd,
        row.charged_user_id,
        _problem(model, keyed),
        total=progress.total if progress else 0,
        ready=progress.ready if progress else 0,
        backfill_running=row.backfill_run is not None,
        backfill_problem=row.backfill_problem,
        backfill_finished_at=row.backfill_finished_at,
    )


def get_embedding(session: Session, principal: Principal) -> EmbeddingView:
    require(principal, Action.MANAGE_AI_SETTINGS)
    organization_id = _org(principal)
    return _view(session, organization_id, session.scalars(select(EmbeddingSetting)).first())


def _facts(view: EmbeddingView) -> dict[str, object]:
    return {
        "enabled": view.enabled,
        "model": view.model.model_id if view.model is not None else None,
        "monthly_cap_usd": format(view.monthly_cap_usd.normalize(), "f"),
    }


def save_embedding(
    session: Session,
    principal: Principal,
    *,
    enabled: bool,
    model_id: UUID | None,
    monthly_cap_usd: Decimal,
    if_match: str | None,
    request_id: str | None,
) -> EmbeddingView:
    """Replace the switch, the model and the cap."""
    require(principal, Action.MANAGE_AI_SETTINGS)
    organization_id = _org(principal)
    row = session.scalars(
        select(EmbeddingSetting)
        .where(EmbeddingSetting.organization_id == organization_id)
        .with_for_update()
    ).first()
    require_if_match(if_match, row.revision if row is not None else 0)
    before = _view(session, organization_id, row)
    if enabled and model_id is None:
        raise ValidationFailed(
            "Choose an embedding model before switching Find similar on.",
            code="EMBEDDING_MODEL_NEEDED",
        )
    model = _model(session, organization_id, model_id) if model_id is not None else None
    if enabled and model is not None:  # switching off is always allowed
        _require_usable(model, _keyed(session, organization_id))
    # Who is charged: whoever switched it on, or last chose another model.
    takes_over = enabled and (not before.enabled or before.model is not model)
    charged = principal.user_id if takes_over else before.charged_user_id
    if row is None:
        row = EmbeddingSetting(organization_id=organization_id, revision=0)
    row.enabled = enabled
    row.model_id = model_id
    row.monthly_cap_usd = monthly_cap_usd
    row.charged_user_id = charged
    row.revision += 1
    row.updated_by = principal.user_id
    row.updated_at = datetime.now(UTC)
    try:
        with session.begin_nested():
            session.add(row)
            session.flush()
    except IntegrityError:  # another admin saved the first version at the same moment
        raise PreconditionFailed(
            "Someone else changed this in the meantime. Reload it and try again.",
            details={"current_etag": etag(1)},
        ) from None
    after = _view(session, organization_id, row)
    record_event(
        session,
        action="EMBEDDING_ENABLED" if enabled and not before.enabled else "EMBEDDING_CHANGED",
        entity_type=ENTITY_TYPE,
        entity_id=organization_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=_facts(before),
        after=_facts(after),
    )
    return after
