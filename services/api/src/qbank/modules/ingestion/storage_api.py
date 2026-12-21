"""The storage dashboard: how much space the coaching's uploads and pictures take (G-10, M13 13a).

Read-only and for admins. It shows what the database knows (M13-D2); it never asks the cloud store.
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.permissions import Action, require
from qbank.modules.assets.public import picture_usage
from qbank.modules.identity.public import display_names
from qbank.modules.ingestion import storage_usage as usage

router = APIRouter(prefix="/api/v1/storage", tags=["storage"])


class OriginalsUsage(BaseModel):
    files: int
    bytes: int


class PagePicturesUsage(BaseModel):
    pages: int
    pages_not_counted: int = Field(
        description="Pages made before sizes were kept. Their size is **not** in `bytes` yet."
    )
    bytes: int = Field(description="Pictures, thumbnails and figure crops of the counted pages.")


class QuestionPicturesUsage(BaseModel):
    pictures: int
    bytes: int


class StorageFileOut(BaseModel):
    id: UUID
    file_name: str
    kind: str
    state: str
    byte_size: int = Field(description="The original as it was sent.")
    page_bytes: int = Field(description="Its counted page pictures, thumbnails and figure crops.")
    pages: int
    pages_not_counted: int
    questions_made: int = Field(
        description="Questions made from this file. They stay if the file is ever deleted."
    )
    uploaded_by: UUID
    uploaded_by_name: str | None
    created_at: datetime


class StorageOut(BaseModel):
    originals: OriginalsUsage
    page_pictures: PagePicturesUsage
    question_pictures: QuestionPicturesUsage
    total_bytes: int = Field(description="The three parts above added up (counted bytes only).")
    files: list[StorageFileOut] = Field(description="The originals taking most space, first.")
    note: str = Field(
        description="What the numbers leave out: old file versions kept for 30 days and backups."
    )


NOTE = (
    "Old versions of a file that the cloud store keeps for 30 days, and backups, are not counted."
)


@router.get(
    "",
    summary="Space used by this coaching's uploads and pictures (G-10)",
    description=(
        "Owner and admins. Totals in bytes by kind, and the largest originals with how many"
        " questions were made from each. Sizes come from the database only. Pages made before"
        " sizes were kept are listed as `pages_not_counted` until an operator has measured them."
    ),
    responses={403: {"description": "Your role may not do this (`PERMISSION_DENIED`)"}},
)
def read_storage(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    limit: Annotated[int, Query(ge=1, le=200, description="How many originals to list.")] = 50,
) -> StorageOut:
    require(principal, Action.VIEW_STORAGE)
    with database.transaction(principal.tenant_context) as session:
        file_count, file_bytes = usage.original_totals(session)
        pages = usage.page_totals(session)
        pictures, picture_bytes = picture_usage(session)
        largest = usage.largest_files(session, limit)
        names = display_names(session, {f.uploaded_by for f in largest})
    return StorageOut(
        originals=OriginalsUsage(files=file_count, bytes=file_bytes),
        page_pictures=PagePicturesUsage(
            pages=pages.pages, pages_not_counted=pages.pages_not_counted, bytes=pages.bytes
        ),
        question_pictures=QuestionPicturesUsage(pictures=pictures, bytes=picture_bytes),
        total_bytes=file_bytes + pages.bytes + picture_bytes,
        files=[
            StorageFileOut(
                id=f.id,
                file_name=f.file_name,
                kind="DOCX" if f.kind == "DOC" else f.kind,
                state=f.state,
                byte_size=f.byte_size,
                page_bytes=f.page_bytes,
                pages=f.pages,
                pages_not_counted=f.pages_not_counted,
                questions_made=f.questions_made,
                uploaded_by=f.uploaded_by,
                uploaded_by_name=names.get(f.uploaded_by),
                created_at=f.created_at,
            )
            for f in largest
        ],
        note=NOTE,
    )
