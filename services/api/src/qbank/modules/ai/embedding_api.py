"""Routes for the switch of Find similar (M11 11b, F-04)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.etag import IfMatchHeader, etag
from qbank.modules.ai import embedding
from qbank.modules.ai.names import Provider
from qbank.modules.ai.schemas import EmbeddingOut, ModelRef, SaveEmbedding
from qbank.modules.identity.public import display_names

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Only the Owner and admins (`PERMISSION_DENIED`)"}
}


def _out(session: Session, view: embedding.EmbeddingView) -> EmbeddingOut:
    charged: UUID | None = view.charged_user_id
    model = view.model
    return EmbeddingOut(
        enabled=view.enabled,
        model=None
        if model is None
        else ModelRef(
            id=model.id,
            provider=Provider(model.provider),
            model_id=model.model_id,
            display_name=model.display_name,
            enabled=model.enabled,
            available=model.available,
        ),
        monthly_cap_usd=format(view.monthly_cap_usd.normalize(), "f"),
        charged_to=display_names(session, [charged]).get(charged) if charged else None,
        problem=view.problem,
        revision=view.revision,
    )


@router.get(
    "/embedding",
    summary="Whether Find similar is on, with which model and cap (F-04)",
    description="Owner and admins.",
    responses=_DENIED,
)
def get_embedding(
    response: Response,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> EmbeddingOut:
    with database.transaction(principal.tenant_context) as session:
        result = _out(session, embedding.get_embedding(session, principal))
    response.headers["ETag"] = etag(result.revision)
    return result


@router.put(
    "/embedding",
    summary="Switch Find similar on or off; choose the model and the monthly cap (F-04)",
    description="Owner and admins. Replaces all three. To be on, the model must be an enabled"
    " embedding model of a provider whose key is stored (OpenAI or Google). The admin who switches"
    " it on, or chooses another model, is charged for embedding. When on, the text of the"
    " coaching's questions is sent to that provider. Send the ETag you last read in `If-Match`"
    ' (`"rev-0"` before the first save). Written to the audit log.',
    responses={
        **_DENIED,
        409: {
            "description": "`AI_KEY_MISSING`, `AI_MODEL_NOT_EMBEDDING`, `AI_MODEL_NOT_ENABLED` or"
            " `AI_MODEL_UNAVAILABLE`"
        },
        412: {"description": "Changed since you read it (`REVISION_STALE`)"},
        428: {"description": "`If-Match` is missing (`IF_MATCH_REQUIRED`)"},
    },
)
def save_embedding(
    body: SaveEmbedding,
    request: Request,
    response: Response,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> EmbeddingOut:
    with database.transaction(principal.tenant_context) as session:
        view = embedding.save_embedding(
            session,
            principal,
            enabled=body.enabled,
            model_id=body.model_id,
            monthly_cap_usd=body.monthly_cap_usd,
            if_match=if_match,
            request_id=request.state.request_id,
        )
        result = _out(session, view)
    response.headers["ETag"] = etag(result.revision)
    return result
