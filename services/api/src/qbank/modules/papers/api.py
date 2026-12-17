"""Authenticated Test Builder routes (J-01)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from psycopg.errors import QueryCanceled
from pydantic import BaseModel
from sqlalchemy import select, tuple_
from sqlalchemy.exc import OperationalError

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.errors import ValidationFailed
from qbank.core.etag import IfMatchHeader, etag
from qbank.core.pagination import PageInfo, decode_cursor, encode_cursor
from qbank.modules.assets.public import read_image
from qbank.modules.papers import autofill, service, word
from qbank.modules.papers.models import Paper, PaperVersion
from qbank.modules.papers.schemas import (
    DraftInput,
    DraftOut,
    FillRequest,
    FillResult,
    PaperInput,
    PaperVersionOut,
    PaperVersionSummary,
    SectionInput,
)

router = APIRouter(prefix="/api/v1/test-papers", tags=["test papers"])
Db = Annotated[Database, Depends(get_database)]
Revision = Annotated[str | None, IfMatchHeader]


class DraftPage(BaseModel):
    data: list[DraftOut]
    page: PageInfo


def _draft(paper: Paper) -> DraftOut:
    return DraftOut(
        **paper.draft,
        id=paper.id,
        revision=paper.revision,
        last_published_revision=paper.last_published_revision,
        latest_version=paper.latest_version,
        updated_at=paper.updated_at,
    )


def _version(row: PaperVersion) -> PaperVersionOut:
    return PaperVersionOut(
        paper_id=row.paper_id,
        number=row.number,
        published_at=row.published_at,
        hash=row.hash,
        snapshot=row.snapshot,
    )


@router.get("")
def list_papers(
    principal: CurrentPrincipal,
    db: Db,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> DraftPage:
    org = service.scope(principal)
    with db.transaction(principal.tenant_context) as session:
        query = service.visible(principal, org)
        if cursor is not None:
            query = query.where(tuple_(Paper.updated_at, Paper.id) < decode_cursor(cursor))
        rows = list(
            session.scalars(query.order_by(Paper.updated_at.desc(), Paper.id.desc()).limit(41))
        )
        anchor = encode_cursor(rows[39].updated_at, rows[39].id) if len(rows) > 40 else None
        return DraftPage(
            data=[_draft(paper) for paper in rows[:40]],
            page=PageInfo(has_more=anchor is not None, next_cursor=anchor),
        )


@router.post("", status_code=201)
def create_paper(
    data: PaperInput,
    principal: CurrentPrincipal,
    db: Db,
    request: Request,
    response: Response,
) -> DraftOut:
    org = service.scope(principal)
    draft = DraftInput(title=data.title, sections=[SectionInput(title="Section A")])
    with db.transaction(principal.tenant_context) as session:
        paper = Paper(
            organization_id=org,
            created_by=principal.user_id,
            draft=draft.model_dump(mode="json"),
            pins={},
            revision=1,
            latest_version=0,
        )
        session.add(paper)
        session.flush()
        service.audit(session, principal, paper, "TEST_PAPER_CREATED", request.state.request_id)
        response.headers["ETag"] = etag(paper.revision)
        return _draft(paper)


@router.get("/{paper_id}")
def read_paper(paper_id: UUID, principal: CurrentPrincipal, db: Db, response: Response) -> DraftOut:
    with db.transaction(principal.tenant_context) as session:
        paper = service.get(session, principal, paper_id)
        response.headers["ETag"] = etag(paper.revision)
        return _draft(paper)


@router.put("/{paper_id}")
def save_paper(
    paper_id: UUID,
    data: DraftInput,
    principal: CurrentPrincipal,
    db: Db,
    request: Request,
    response: Response,
    if_match: Revision = None,
) -> DraftOut:
    with db.transaction(principal.tenant_context) as session:
        paper = service.save(session, principal, paper_id, data, if_match, request.state.request_id)
        response.headers["ETag"] = etag(paper.revision)
        return _draft(paper)


@router.post("/{paper_id}/publish")
def publish_paper(
    paper_id: UUID,
    principal: CurrentPrincipal,
    db: Db,
    request: Request,
    if_match: Revision = None,
) -> PaperVersionOut:
    with db.transaction(principal.tenant_context) as session:
        return _version(
            service.publish(
                session,
                principal,
                paper_id,
                if_match,
                request.state.request_id,
            )
        )


@router.get("/{paper_id}/versions")
def list_versions(paper_id: UUID, principal: CurrentPrincipal, db: Db) -> list[PaperVersionSummary]:
    with db.transaction(principal.tenant_context) as session:
        paper = service.get(session, principal, paper_id)
        rows = session.execute(
            select(PaperVersion.number, PaperVersion.published_at, PaperVersion.hash)
            .where(
                PaperVersion.organization_id == paper.organization_id,
                PaperVersion.paper_id == paper_id,
            )
            .order_by(PaperVersion.number.desc()),
        )
        return [PaperVersionSummary(number=n, published_at=at, hash=h) for n, at, h in rows]


@router.get("/{paper_id}/versions/{number}")
def read_version(
    paper_id: UUID, number: int, principal: CurrentPrincipal, db: Db
) -> PaperVersionOut:
    with db.transaction(principal.tenant_context) as session:
        return _version(
            service.get_version(session, service.get(session, principal, paper_id), number)
        )


@router.get(
    "/{paper_id}/versions/{number}/word",
    response_class=Response,
    responses={
        200: {
            "description": "Editable Word document for the selected layout.",
            "content": {word.WORD_TYPE: {"schema": {"type": "string", "format": "binary"}}},
        }
    },
)
def download_paper_word(
    paper_id: UUID,
    number: int,
    principal: CurrentPrincipal,
    db: Db,
    request: Request,
    layout: word.Layout = "student",
) -> Response:
    with db.transaction(principal.tenant_context) as session:
        version = _version(
            service.get_version(session, service.get(session, principal, paper_id), number)
        )
        storage = request.app.state.storage
        output = word.word_export(
            version, layout, lambda asset: read_image(session, storage, asset)
        )
    return Response(
        content=output,
        media_type=word.WORD_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="paper-v{number}-{layout}.docx"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/{paper_id}/auto-fill")
def auto_fill(paper_id: UUID, body: FillRequest, principal: CurrentPrincipal, db: Db) -> FillResult:
    """Suggest a whole-bank section fill. No draft is saved or published by this operation."""
    try:
        with db.transaction(principal.tenant_context, isolation_level="REPEATABLE READ") as session:
            service.get(session, principal, paper_id)
            return autofill.preview(session, principal, body)
    except OperationalError as error:
        if isinstance(error.orig, QueryCanceled):
            raise ValidationFailed(
                "Auto-fill timed out. Narrow the bank filters and retry."
            ) from error
        raise
