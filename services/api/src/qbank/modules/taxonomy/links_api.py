"""Routes for prerequisite links between concepts (M10, C-07, C-08).

Everyone in the coaching may see a concept's approved links; only owners and admins see proposed
and rejected ones and change anything.
"""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.etag import IfMatchHeader, etag
from qbank.core.idempotency import IdempotencyKeyHeader
from qbank.core.pagination import DEFAULT_LIMIT, MAX_LIMIT, PageInfo
from qbank.core.permissions import Action, require
from qbank.modules.taxonomy import concepts as concept_service
from qbank.modules.taxonomy import links as service
from qbank.modules.taxonomy import merge as merge_service
from qbank.modules.taxonomy.cursors import MAX_CURSOR_LENGTH, decode_cursor
from qbank.modules.taxonomy.links_schemas import (
    CreateLink,
    LinkOut,
    LinkPage,
    LinkState,
    MergeConcept,
    MergeReport,
    MergeResult,
    Neighbourhood,
)

router = APIRouter(prefix="/api/v1/taxonomy", tags=["taxonomy"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Your role may not do this (`PERMISSION_DENIED`)"}
}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such link or concept in your coaching (`NOT_FOUND`)"}
}
_STALE: dict[int | str, dict[str, Any]] = {
    412: {"description": "Changed by someone else since you read it (`REVISION_STALE`)"},
    428: {"description": "`If-Match` is missing (`IF_MATCH_REQUIRED`)"},
}
_RULES: dict[int | str, dict[str, Any]] = {
    409: {
        "description": "It would make a loop (`CONCEPT_LINK_CYCLE`), a concept is retired"
        " (`CONCEPT_NOT_ACTIVE`), a limit is reached (`CONCEPT_LINK_LIMIT`), the pair is already"
        " linked (`CONCEPT_LINK_EXISTS`), or the Idempotency-Key was used for a different request"
        " (`IDEMPOTENCY_KEY_REUSED`)"
    },
    422: {
        "description": "A concept linked to itself (`CONCEPT_LINK_SELF`), or two concepts of"
        " different subjects (`CONCEPT_LINK_DISCIPLINE`)"
    },
}


@router.get(
    "/concepts/{concept_id}/links",
    summary="What a concept needs first and what needs it (approved links)",
    description=(
        "`depth=1` gives the direct links; `depth=2` also the links of those concepts, for the"
        " neighbourhood picture. Proposed and rejected links are not shown here."
    ),
    responses={**_DENIED, **_NOT_FOUND},
)
def concept_links(
    concept_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    depth: Annotated[int, Query(ge=1, le=2)] = 1,
) -> Neighbourhood:
    require(principal, Action.VIEW_CATALOGUES)
    with database.transaction(principal.tenant_context) as session:
        return service.neighbourhood(session, concept_id, depth)


@router.get(
    "/concept-links",
    summary="Concept links, oldest first (the review list)",
    description=(
        "Owner and admins. Filter by `state` (`PROPOSED` for the review list), by `subject_id`"
        " (either end is in that subject) or by `concept_id` (either end is that concept)."
    ),
    responses={**_DENIED},
)
def list_links(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    link_state: Annotated[LinkState | None, Query(alias="state")] = None,
    subject_id: UUID | None = None,
    concept_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=MAX_CURSOR_LENGTH)] = None,
) -> LinkPage:
    after = decode_cursor(cursor) if cursor is not None else None
    with database.transaction(principal.tenant_context) as session:
        rows, has_more = service.list_links(
            session,
            principal,
            state=link_state,
            subject_id=subject_id,
            concept_id=concept_id,
            limit=limit,
            after=after,
        )
        data = service.describe(session, rows)
    return LinkPage(
        data=data,
        page=PageInfo(next_cursor=service.next_cursor(rows, has_more), has_more=has_more),
    )


@router.post(
    "/concept-links",
    status_code=status.HTTP_201_CREATED,
    summary="Link two concepts by hand",
    description=(
        "Owner and admins. The link is approved at once if the rules allow: both concepts active"
        " and of the same subject, no loop. A pair that was proposed or rejected before is"
        " approved (re-opened). Send an `Idempotency-Key` so a retry returns the same link."
    ),
    responses={**_DENIED, **_NOT_FOUND, **_RULES},
)
def add_link(
    body: CreateLink,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    idempotency_key: Annotated[str | None, IdempotencyKeyHeader] = None,
) -> LinkOut:
    with database.transaction(principal.tenant_context) as session:
        edge = service.add_link(
            session,
            principal,
            body,
            idempotency_key=idempotency_key,
            request_id=request.state.request_id,
        )
        result = service.describe(session, [edge])[0]
    response.headers["Location"] = f"/api/v1/taxonomy/concept-links/{result.id}"
    response.headers["ETag"] = etag(result.revision)
    return result


def _decide(
    link_id: UUID,
    state: str,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Database,
    if_match: str | None,
) -> LinkOut:
    with database.transaction(principal.tenant_context) as session:
        edge = service.decide_link(
            session,
            principal,
            link_id,
            state,
            if_match=if_match,
            request_id=request.state.request_id,
        )
        response.headers["ETag"] = etag(edge.revision)
        return service.describe(session, [edge])[0]


@router.post(
    "/concept-links/{link_id}/approve",
    summary="Approve a proposed (or rejected) link",
    description=(
        "Send the ETag you last read in `If-Match`. Asking for the state it has does nothing."
    ),
    responses={**_DENIED, **_NOT_FOUND, **_STALE, **_RULES},
)
def approve_link(
    link_id: UUID,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> LinkOut:
    return _decide(link_id, "APPROVED", principal, request, response, database, if_match)


@router.post(
    "/concept-links/{link_id}/reject",
    summary="Reject a proposed link, or remove an approved one",
    description=(
        "Links are never deleted: a rejected link stays, so the AI does not propose it again."
        " It can be approved again by hand."
    ),
    responses={**_DENIED, **_NOT_FOUND, **_STALE},
)
def reject_link(
    link_id: UUID,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> LinkOut:
    return _decide(link_id, "REJECTED", principal, request, response, database, if_match)


_MERGE_REFUSALS: dict[int | str, dict[str, Any]] = {
    409: {
        "description": "One of the concepts is retired (`CONCEPT_NOT_ACTIVE`) or already merged"
        " (`CONCEPT_MERGED`), the target would have more than 10 aliases"
        " (`CONCEPT_MERGE_ALIASES`), or moving the links would make a loop"
        " (`CONCEPT_LINK_CYCLE`) or pass a limit (`CONCEPT_LINK_LIMIT`)"
    },
    422: {
        "description": "A concept cannot be merged into itself (`CONCEPT_MERGE_SELF`), or the two"
        " are in different subjects (`CONCEPT_MERGE_SUBJECT`)"
    },
}


@router.post(
    "/concepts/{concept_id}/merge-preview",
    summary="What merging this concept into another would do (changes nothing)",
    description=(
        "Owner and admins. Runs the merge and undoes it, so it also refuses what the merge would"
        " refuse: a loop among prerequisite links, for example."
    ),
    responses={**_DENIED, **_NOT_FOUND, **_MERGE_REFUSALS},
)
def preview_merge(
    concept_id: UUID,
    body: MergeConcept,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> MergeReport:
    with database.transaction(principal.tenant_context) as session:
        return merge_service.preview_merge(session, principal, concept_id, body.target_id)


@router.post(
    "/concepts/{concept_id}/merge",
    summary="Merge this concept into another",
    description=(
        "Owner and admins; send the ETag of the concept being merged in `If-Match`. The concept"
        " stays (as `MERGED`, pointing at the target); its name and aliases become aliases of the"
        " target, its links move, and saved question versions are not changed. There is no undo"
        " button: see the M10 demo notes."
    ),
    responses={**_DENIED, **_NOT_FOUND, **_STALE, **_MERGE_REFUSALS},
)
def merge_concept(
    concept_id: UUID,
    body: MergeConcept,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    if_match: Annotated[str | None, IfMatchHeader] = None,
) -> MergeResult:
    with database.transaction(principal.tenant_context) as session:
        source, report = merge_service.merge_concept(
            session,
            principal,
            concept_id,
            body.target_id,
            if_match=if_match,
            request_id=request.state.request_id,
        )
        response.headers["ETag"] = etag(source.revision)
        return MergeResult(concept=concept_service.describe(session, [source])[0], report=report)
