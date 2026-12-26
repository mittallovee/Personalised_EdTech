"""M13 13f (A-08): the routes of a one-time dataset copy. 404 while the flag `dataset_copy` is off.

A platform admin asks and follows copies under ``/api/v1/platform/dataset-copies``, with both names.
A coaching's Owner sees the copies their coaching takes part in under ``/api/v1/dataset-copies`` and
approves (as the source) or accepts (as the target). The target's view never names the source
(M13-D8). Who may decide is checked in the service, never taken from the request.
"""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from qbank.core.auth import CurrentPrincipal, Principal
from qbank.core.db import Database, get_database
from qbank.core.errors import PermissionDenied
from qbank.core.flags import require_flag
from qbank.core.permissions import Action, require
from qbank.core.tenancy import TenantContext
from qbank.modules.datasetcopy import service
from qbank.modules.datasetcopy.models import DatasetCopy
from qbank.modules.questions.public import CopyScope
from qbank.modules.taxonomy.public import read_syllabus

platform_router = APIRouter(prefix="/api/v1/platform/dataset-copies", tags=["dataset copy"])
router = APIRouter(prefix="/api/v1/dataset-copies", tags=["dataset copy"])

# After the principal, so sign-in and the second factor answer first (see the purge routes).
CopyFlag = Annotated[None, Depends(require_flag("dataset_copy"))]

NOT_COPIED = [
    "Drafts and anything not published",
    "Review history, comments and AI runs",
    "People, their accounts and their names",
    "Uploaded documents and their candidates",
    "Publisher and book names",
    "Settings, budgets and keys",
]

_RESPONSES: dict[int | str, dict[str, Any]] = {
    403: {"description": "Not allowed to do this (`PERMISSION_DENIED`)"},
    404: {"description": "No such copy, or the feature is off (`NOT_FOUND`)"},
    409: {"description": "Not waiting for this step (`COPY_STATE`) or already open (`COPY_OPEN`)"},
}


class CopyScopeIn(BaseModel):
    """What the copy takes (M14-D6). An empty list means every subject, chapter or type."""

    subject_ids: list[UUID] = Field(default_factory=list, max_length=200)
    chapter_ids: list[UUID] = Field(default_factory=list, max_length=500)
    question_types: list[str] = Field(default_factory=list, max_length=20)
    with_solutions: bool = True

    def value(self) -> CopyScope:
        return CopyScope(
            frozenset(self.subject_ids),
            frozenset(self.chapter_ids),
            frozenset(self.question_types),
            self.with_solutions,
        )


class AskCopy(BaseModel):
    source_organization_id: UUID
    target_organization_id: UUID
    scope: CopyScopeIn = Field(default_factory=CopyScopeIn)


class DatasetCopyOut(BaseModel):
    id: UUID
    state: Literal["REQUESTED", "APPROVED", "ACCEPTED", "RUNNING", "DONE", "FAILED", "DECLINED"]
    your_side: Literal["source", "target"] | None = Field(
        description="Your coaching's part in the copy; empty for a platform admin."
    )
    source_name: str | None = Field(
        description="Shown to the platform admin and the source only, never to the target."
    )
    target_name: str
    counts: dict[str, int] | None = Field(
        description=(
            "What the copy brings: counted now for the source's Owner while it waits for their"
            " approval, and kept as they saw it once they approve."
        )
    )
    scope: CopyScopeIn
    not_copied: list[str]
    result: dict[str, Any] | None
    failure: str | None
    revision: int
    created_at: datetime
    approved_at: datetime | None
    accepted_at: datetime | None
    finished_at: datetime | None


class DatasetCopyList(BaseModel):
    data: list[DatasetCopyOut]


def _not_copied(row: DatasetCopy) -> list[str]:
    scope = CopyScope.from_json(row.scope)
    extra = []
    if scope.places:
        extra.append("Subjects and chapters not chosen, and their questions")
    if scope.question_types:
        extra.append("Question types not chosen")
    if not scope.with_solutions:
        extra.append("Solutions and video links")
    return [*NOT_COPIED, *extra]


def _out(row: DatasetCopy, viewer: Principal, live: dict[str, int] | None = None) -> DatasetCopyOut:
    side: Literal["source", "target"] | None = None
    if not viewer.is_platform_admin or viewer.acting_organization_id is not None:
        side = "source" if viewer.organization_id == row.source_organization_id else "target"
    return DatasetCopyOut(
        id=row.id,
        state=row.state,
        your_side=side,
        source_name=None if side == "target" else row.source_name,
        target_name=row.target_name,
        counts=live if row.state == "REQUESTED" else row.counts,
        scope=CopyScopeIn.model_validate(row.scope),
        not_copied=_not_copied(row),
        result=row.result,
        failure=row.failure,
        revision=row.revision,
        created_at=row.created_at,
        approved_at=row.approved_at,
        accepted_at=row.accepted_at,
        finished_at=row.finished_at,
    )


def _platform(principal: Principal) -> TenantContext:
    return TenantContext(user_id=principal.user_id, is_platform=True)


@platform_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Ask to copy one coaching's published dataset into another (A-08)",
    description=(
        "Platform admin only. Nothing is copied yet: the source's Owner must approve, then the"
        " target's Owner must accept. One open copy per pair (`COPY_OPEN`)."
    ),
    responses=_RESPONSES,
)
def ask_copy(
    body: AskCopy,
    request: Request,
    principal: CurrentPrincipal,
    _flag: CopyFlag,
    database: Annotated[Database, Depends(get_database)],
) -> DatasetCopyOut:
    require(principal, Action.MANAGE_COACHINGS)
    with database.transaction(_platform(principal)) as session:
        row = service.request_copy(
            session,
            principal,
            source=body.source_organization_id,
            target=body.target_organization_id,
            request_id=getattr(request.state, "request_id", None),
            scope=body.scope.value(),
        )
        return _out(row, principal)


@platform_router.get("", summary="Every copy, newest first", responses=_RESPONSES)
def list_all(
    principal: CurrentPrincipal,
    _flag: CopyFlag,
    database: Annotated[Database, Depends(get_database)],
) -> DatasetCopyList:
    require(principal, Action.MANAGE_COACHINGS)
    with database.transaction(_platform(principal)) as session:
        rows = session.scalars(select(DatasetCopy).order_by(DatasetCopy.id.desc()).limit(200))
        return DatasetCopyList(data=[_out(row, principal) for row in rows])


class PlaceOut(BaseModel):
    id: UUID
    name: str


class SubjectPlaces(PlaceOut):
    chapters: list[PlaceOut]


class SourcePlaces(BaseModel):
    subjects: list[SubjectPlaces] = Field(
        description="Each subject, named with its class, and its chapters, in syllabus order."
    )


@platform_router.get(
    "/places",
    summary="The subjects and chapters a copy from this coaching can be limited to (M14-D6)",
    description="Platform admin only. Names and ids of the active syllabus; nothing else.",
    responses=_RESPONSES,
)
def source_places(
    organization_id: UUID,
    principal: CurrentPrincipal,
    _flag: CopyFlag,
    database: Annotated[Database, Depends(get_database)],
) -> SourcePlaces:
    require(principal, Action.MANAGE_COACHINGS)
    with database.transaction(TenantContext(organization_id=organization_id)) as session:
        nodes = read_syllabus(session).nodes
    by_id = {node.id: node for node in nodes}
    order = sorted(nodes, key=lambda node: (node.sort_order, node.name))
    subjects = []
    for subject in (node for node in order if node.kind == "SUBJECT"):
        parent = by_id.get(subject.parent_id) if subject.parent_id else None
        name = f"{subject.name} ({parent.name})" if parent is not None else subject.name
        chapters = [
            PlaceOut(id=node.id, name=node.name)
            for node in order
            if node.kind == "CHAPTER" and node.parent_id == subject.id
        ]
        subjects.append(SubjectPlaces(id=subject.id, name=name, chapters=chapters))
    return SourcePlaces(subjects=subjects)


def _owner(principal: Principal) -> None:
    if principal.role != "OWNER" or principal.acting_organization_id is not None:
        raise PermissionDenied("Only the coaching's Owner may see copies.")


@router.get("", summary="Copies your coaching takes part in (Owner)", responses=_RESPONSES)
def list_mine(
    principal: CurrentPrincipal,
    _flag: CopyFlag,
    database: Annotated[Database, Depends(get_database)],
) -> DatasetCopyList:
    _owner(principal)
    with database.transaction(principal.tenant_context) as session:
        rows = session.scalars(select(DatasetCopy).order_by(DatasetCopy.id.desc()).limit(200)).all()
        live = {  # M13-D6: the source's Owner sees the counts before approving
            row.id: service.source_counts(session, CopyScope.from_json(row.scope))
            for row in rows
            if row.state == "REQUESTED" and row.source_organization_id == principal.organization_id
        }
        return DatasetCopyList(data=[_out(row, principal, live.get(row.id)) for row in rows])


def _step(name: str, summary: str, description: str) -> Any:
    act = getattr(service, name)

    def handler(
        copy_id: UUID,
        request: Request,
        principal: CurrentPrincipal,
        _flag: CopyFlag,
        database: Annotated[Database, Depends(get_database)],
    ) -> DatasetCopyOut:
        _owner(principal)
        with database.transaction(principal.tenant_context) as session:
            row = act(
                session,
                principal,
                copy_id,
                request_id=getattr(request.state, "request_id", None),
            )
            return _out(row, principal)

    handler.__name__ = f"{name}_copy"
    router.post(
        f"/{{copy_id}}/{name}", summary=summary, description=description, responses=_RESPONSES
    )(handler)
    return handler


approve_copy = _step(
    "approve",
    "Approve a copy of your coaching's dataset (source Owner)",
    "Records the counts you saw. The target's Owner then accepts or declines.",
)
accept_copy = _step(
    "accept",
    "Accept a copied dataset into your coaching (target Owner)",
    "Starts the copy in the background; every question arrives as a draft by you.",
)
decline_copy = _step(
    "decline",
    "Say no to a copy while it waits for you (either Owner)",
    "The copy ends; a platform admin may ask again.",
)
