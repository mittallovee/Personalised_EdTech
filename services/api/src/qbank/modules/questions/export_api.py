"""Download published questions as HTML with inline MathML (Q-06)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.questions import export_service

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])


class ExportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_ids: list[UUID] = Field(
        min_length=1, max_length=export_service.MOST_QUESTIONS, description="In this order."
    )


_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {"content": {"text/html": {}}, "description": "The page"},
    403: {"description": "Only the Owner and admins (`PERMISSION_DENIED`)"},
    404: {"description": "A question or picture was not found"},
    422: {"description": "`EXPORT_REFUSED`: `details.problems` says which question and why"},
}


@router.post(
    "/export/qbg",
    summary="Published questions as HTML with native MathML, for QBG (Q-06)",
    description="Owner and admins. Each question is followed by its solution. All or nothing: if"
    " any question cannot be written faithfully, nothing is, and every reason is listed.",
    response_class=Response,
    responses=_RESPONSES,
)
def export_qbg(
    body: ExportIn,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> Response:
    with database.transaction(principal.tenant_context) as session:
        page = export_service.export(
            session,
            principal,
            request.app.state.storage,
            body.question_ids,
            request_id=request.state.request_id,
        )
    return Response(
        content=page,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="questions.html"',
            "Content-Security-Policy": "default-src 'none'; img-src data:; sandbox",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )
