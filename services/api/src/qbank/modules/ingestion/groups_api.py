"""Routes for the groups of files that belong together (M9 9f, G-07).

The AI proposes a group and a role for each file once it has been read; a person can move a file or
rename a group, and what a person decided is never changed by the AI. Faculty see and change only
what they uploaded; admins see everything in the coaching (the same rule as the files themselves).
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.permissions import Action, require
from qbank.modules.ingestion import groups
from qbank.modules.ingestion.extract_api import key_out
from qbank.modules.ingestion.schemas import (
    GroupFileOut,
    GroupOut,
    GroupsOut,
    PairingSummaryOut,
    PlaceFile,
    RenameGroup,
)

router = APIRouter(prefix="/api/v1/ingest", tags=["ingestion"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Your role may not do this (`PERMISSION_DENIED`)"}
}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such document or group of yours in this coaching (`NOT_FOUND`)"}
}


def _view(item: groups.GroupView) -> GroupOut:
    return GroupOut(
        id=item.group.id,
        label=item.group.label,
        source=item.group.source,
        files=[
            GroupFileOut(
                file_id=entry.file.id,
                file_name=entry.file.file_name,
                kind=entry.file.kind,
                state=entry.file.state,
                uploaded_by=entry.file.uploaded_by,
                role=entry.role,
                source=entry.source,
                evidence=entry.evidence,
            )
            for entry in item.files
        ],
        hidden_files=item.hidden_files,
        updated_at=item.group.updated_at,
        pairing=PairingSummaryOut(
            questions=item.pairing.questions,
            matched=item.pairing.matched,
            conflict=item.pairing.conflict,
            ambiguous=item.pairing.ambiguous,
            none=item.pairing.none,
            unmatched_key_lines=[key_out(line) for line in item.pairing.unmatched_lines],
        ),
    )


@router.get(
    "/groups",
    summary="The papers and the files that belong to each (G-07)",
    description="Each group is one paper with its answer key and solutions, found from the titles"
    " the AI read on the pages and the role of each file (`PAPER`, `KEY`, `SOLUTIONS`, `MIXED`,"
    " `OTHER`), with the reason. Groups with at least one file you may see; a file you may not see"
    " is only counted. A file with no title on its pages is in no group. Newest first, at most"
    " 200.",
    responses=_DENIED,
)
def list_groups(
    principal: CurrentPrincipal, database: Annotated[Database, Depends(get_database)]
) -> GroupsOut:
    require(principal, Action.USE_INGEST)
    with database.transaction(principal.tenant_context) as session:
        return GroupsOut(data=[_view(item) for item in groups.list_groups(session, principal)])


@router.put(
    "/files/{file_id}/group",
    summary="Put a file in a group, with a role (G-07)",
    description="Give `group_id` of one of your groups, or `new_group_label` to make a new group"
    " for the file (also the way to take a file out of a group). The choice is a person's and"
    " stays: the AI never moves a file a person has placed. Faculty can use only their own"
    " files and groups made of their own files.",
    responses={**_DENIED, **_NOT_FOUND},
)
def place_file(
    body: PlaceFile,
    request: Request,
    file_id: Annotated[UUID, Path()],
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> GroupOut:
    require(principal, Action.USE_INGEST)
    with database.transaction(principal.tenant_context) as session:
        group, _ = groups.move_file(
            session,
            principal,
            file_id,
            group_id=body.group_id,
            new_group_label=body.new_group_label,
            role=body.role,
            request_id=getattr(request.state, "request_id", None),
        )
        views = {item.group.id: item for item in groups.list_groups(session, principal)}
        return _view(views[group.id])


@router.patch(
    "/groups/{group_id}",
    summary="Rename a group",
    responses={**_DENIED, **_NOT_FOUND},
)
def rename_group(
    body: RenameGroup,
    request: Request,
    group_id: Annotated[UUID, Path()],
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> GroupOut:
    require(principal, Action.USE_INGEST)
    with database.transaction(principal.tenant_context) as session:
        group = groups.rename_group(
            session,
            principal,
            group_id,
            body.label.strip(),
            request_id=getattr(request.state, "request_id", None),
        )
        views = {item.group.id: item for item in groups.list_groups(session, principal)}
        return _view(views[group.id])
