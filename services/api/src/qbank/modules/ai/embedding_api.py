"""Routes for the switch of Find similar (M11 11b, F-04)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.etag import IfMatchHeader, etag
from qbank.modules.ai import embedding, embedding_backfill
from qbank.modules.ai.names import Provider
from qbank.modules.ai.schemas import (
    BackfillOut,
    EmbeddingOut,
    EmbeddingsDeleted,
    ModelRef,
    SaveEmbedding,
)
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
        total=view.total,
        ready=view.ready,
        preparing=view.backfill_running,
        last_stop=view.backfill_problem,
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


@router.post(
    "/embedding/backfill",
    summary="Prepare the rest of the bank for Find similar, or see the cost first (F-04)",
    description="Owner and admins. With `dry_run=true` (the default) nothing starts: the answer"
    " says how many questions are still to prepare and the most it could cost. Without it, a"
    " preparation starts in the background, charged like every embedding, and stops by itself at"
    " the monthly cap or the budget (`GET /ai/embedding` shows progress and why it stopped)."
    " Starting while one is going changes nothing. Written to the audit log.",
    responses={**_DENIED, 409: {"description": "Find similar is off (`FIND_SIMILAR_OFF`)"}},
)
def start_backfill(
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    dry_run: Annotated[bool, Query(description="Only show the cost.")] = True,
) -> BackfillOut:
    with database.transaction(principal.tenant_context) as session:
        found = embedding_backfill.start_backfill(
            session, principal, dry_run=dry_run, request_id=request.state.request_id
        )
    return BackfillOut(
        total=found.total,
        ready=found.ready,
        due=found.due,
        estimate_usd=format(found.estimate_usd, "f") if found.estimate_usd is not None else None,
        started=found.started,
    )


@router.post(
    "/embedding/backfill/cancel",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Stop preparing the bank (F-04)",
    description="Owner and admins. The batch being sent finishes; no further batch starts."
    " Harmless when nothing is going.",
    responses=_DENIED,
)
def cancel_backfill(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> None:
    with database.transaction(principal.tenant_context) as session:
        embedding_backfill.cancel_backfill(session, principal)


@router.delete(
    "/embedding",
    summary="Delete everything Find similar prepared (F-04)",
    description="Owner and admins, and only while Find similar is off. Removes every question's"
    " vector of this coaching; the switch, the model and the month's spending stay. Written to the"
    " audit log.",
    responses={
        **_DENIED,
        409: {"description": "Find similar is still on (`EMBEDDING_STILL_ON`)"},
    },
)
def delete_embeddings(
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> EmbeddingsDeleted:
    with database.transaction(principal.tenant_context) as session:
        removed = embedding_backfill.delete_embeddings(
            session, principal, request_id=request.state.request_id
        )
    return EmbeddingsDeleted(deleted=removed)
