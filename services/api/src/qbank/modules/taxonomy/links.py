"""Prerequisite links between concepts (M10, C-07, ADR-0030).

A link says "learn ``prerequisite`` before ``dependent``". The database keeps the rules (no loop
among approved links, one discipline, active concepts, limits); this service checks first so a
person gets a plain sentence, and then lets the database have the last word. Every write takes the
coaching's link lock, the same one the database trigger takes, so two admins cannot slip opposite
links past each other. Links are never deleted: "remove" is a rejection.
"""

from collections import deque
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.etag import require_if_match
from qbank.core.idempotency import claim
from qbank.core.ids import new_id
from qbank.core.permissions import Action, require
from qbank.modules.audit.public import record_event
from qbank.modules.taxonomy.cursors import encode_cursor
from qbank.modules.taxonomy.links_schemas import (
    ConceptRef,
    CreateLink,
    LinkOut,
    NeighbourEdge,
    Neighbourhood,
)
from qbank.modules.taxonomy.locks import lock_concept_links, lock_syllabus_for_change
from qbank.modules.taxonomy.models import Concept, ConceptEdge

MAX_NEIGHBOURHOOD_EDGES = 300

# What each rule of the database says to a person.
_REFUSALS: dict[str, tuple[type[Conflict] | type[ValidationFailed], str, str]] = {
    "concept_edges_not_itself": (
        ValidationFailed,
        "CONCEPT_LINK_SELF",
        "A concept cannot be its own prerequisite.",
    ),
    "concept_edges_same_discipline": (
        ValidationFailed,
        "CONCEPT_LINK_DISCIPLINE",
        "Only concepts of the same subject (for example Physics of any class) can be linked.",
    ),
    "concept_edges_no_cycle": (
        Conflict,
        "CONCEPT_LINK_CYCLE",
        "This link would make a loop of prerequisites.",
    ),
    "concept_edges_active": (
        Conflict,
        "CONCEPT_NOT_ACTIVE",
        "Both concepts must be active (not retired) to approve a link.",
    ),
    "concept_edges_most_per_concept": (
        Conflict,
        "CONCEPT_LINK_LIMIT",
        "A concept can have at most 30 prerequisites.",
    ),
    "concept_edges_most_per_coaching": (
        Conflict,
        "CONCEPT_LINK_LIMIT",
        "A coaching can have at most 20,000 concept links.",
    ),
}


def _organization_id(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise NotFound("No such link.")
    return organization_id


def _begin_change(session: Session, principal: Principal) -> UUID:
    """Permission, then the locks in their fixed order: syllabus (shared), then link lock."""
    require(principal, Action.MANAGE_CATALOGUES)
    lock_syllabus_for_change(session, principal)
    organization_id = _organization_id(principal)
    lock_concept_links(session, organization_id)
    return organization_id


def _save(session: Session) -> None:
    """Flush, turning a rule of the database into the plain refusal it stands for."""
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as error:
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        refusal = _REFUSALS.get(constraint or "")
        if refusal is None:
            raise
        kind, code, message = refusal
        raise kind(message, code=code) from None


# --- Reading ----------------------------------------------------------------------------------


def _refs(session: Session, ids: set[UUID]) -> dict[UUID, ConceptRef]:
    if not ids:
        return {}
    rows = session.scalars(select(Concept).where(Concept.id.in_(ids)))
    return {
        c.id: ConceptRef(id=c.id, name=c.name, subject_id=c.subject_id, state=_shown(c.state))
        for c in rows
    }


def _shown(concept_state: str) -> Any:
    """ACTIVE stays; anything else (retired, and later merged) is shown as retired."""
    return "ACTIVE" if concept_state == "ACTIVE" else "DEPRECATED"


def describe(session: Session, edges: Sequence[ConceptEdge]) -> list[LinkOut]:
    refs = _refs(session, {i for e in edges for i in (e.prerequisite_id, e.dependent_id)})
    return [
        LinkOut(
            id=e.id,
            prerequisite=refs[e.prerequisite_id],
            dependent=refs[e.dependent_id],
            state=e.state,
            source=e.source,
            reason=e.reason,
            decided_by=e.decided_by,
            decided_at=e.decided_at,
            revision=e.revision,
            created_at=e.created_at,
        )
        for e in edges
    ]


def get_link(session: Session, link_id: UUID) -> ConceptEdge:
    edge = session.get(ConceptEdge, link_id)  # row-level security hides other coachings'
    if edge is None:
        raise NotFound("No such concept link.")
    return edge


def list_links(
    session: Session,
    principal: Principal,
    *,
    state: str | None,
    subject_id: UUID | None,
    concept_id: UUID | None,
    limit: int,
    after: tuple[int, str, UUID] | None,
) -> tuple[list[ConceptEdge], bool]:
    """The review list, oldest first. Admins only: proposed links are not for everyone."""
    require(principal, Action.MANAGE_CATALOGUES)
    query = select(ConceptEdge).order_by(ConceptEdge.created_at, ConceptEdge.id)
    if state is not None:
        query = query.where(ConceptEdge.state == state)
    if subject_id is not None:
        in_subject = select(Concept.id).where(Concept.subject_id == subject_id)
        query = query.where(
            ConceptEdge.dependent_id.in_(in_subject) | ConceptEdge.prerequisite_id.in_(in_subject)
        )
    if concept_id is not None:
        query = query.where(
            (ConceptEdge.dependent_id == concept_id) | (ConceptEdge.prerequisite_id == concept_id)
        )
    if after is not None:
        _, last_time, last_id = after
        stamp = datetime.fromisoformat(last_time)
        query = query.where(
            (ConceptEdge.created_at > stamp)
            | ((ConceptEdge.created_at == stamp) & (ConceptEdge.id > last_id))
        )
    rows = list(session.scalars(query.limit(limit + 1)))
    return rows[:limit], len(rows) > limit


def next_cursor(edges: Sequence[ConceptEdge], has_more: bool) -> str | None:
    if not (has_more and edges):
        return None
    return encode_cursor(0, edges[-1].created_at.isoformat(), edges[-1].id)


def neighbourhood(session: Session, concept_id: UUID, depth: int) -> Neighbourhood:
    """Approved links up to ``depth`` steps before and after the concept, nothing else."""
    centre = session.get(Concept, concept_id)
    if centre is None:
        raise NotFound("No such concept.")
    found: dict[UUID, ConceptEdge] = {}
    for towards_prerequisites in (True, False):
        frontier = {concept_id}
        for _ in range(depth):
            if not frontier:
                break
            here, there = (
                (ConceptEdge.dependent_id, ConceptEdge.prerequisite_id)
                if towards_prerequisites
                else (ConceptEdge.prerequisite_id, ConceptEdge.dependent_id)
            )
            step = list(
                session.scalars(
                    select(ConceptEdge)
                    .where(ConceptEdge.state == "APPROVED", here.in_(frontier))
                    .order_by(ConceptEdge.created_at, ConceptEdge.id)
                    .limit(MAX_NEIGHBOURHOOD_EDGES + 1)
                )
            )
            found.update({e.id: e for e in step})
            frontier = {getattr(e, there.key) for e in step}
    ordered = sorted(found.values(), key=lambda e: (e.created_at, e.id))
    truncated = len(ordered) > MAX_NEIGHBOURHOOD_EDGES
    ordered = ordered[:MAX_NEIGHBOURHOOD_EDGES]
    refs = _refs(
        session, {concept_id, *(i for e in ordered for i in (e.prerequisite_id, e.dependent_id))}
    )
    return Neighbourhood(
        concept_id=concept_id,
        depth=depth,
        nodes=sorted(refs.values(), key=lambda r: (r.name.casefold(), r.id)),
        edges=[
            NeighbourEdge(
                id=e.id,
                prerequisite_id=e.prerequisite_id,
                dependent_id=e.dependent_id,
                reason=e.reason,
                source=e.source,
            )
            for e in ordered
        ],
        truncated=truncated,
    )


# --- Changing ---------------------------------------------------------------------------------

# Every approved link that can be reached from a concept, going from prerequisite to dependent. The
# walk keeps each concept once (UNION, not UNION ALL), so it costs the size of the graph and not the
# number of ways through it: a layered graph has far more paths than concepts.
_REACHABLE_LINKS = text("""
    WITH RECURSIVE reach (id) AS (
        SELECT CAST(:start AS uuid)
        UNION
        SELECT e.dependent_id
          FROM concept_edges e JOIN reach r ON e.prerequisite_id = r.id
         WHERE e.state = 'APPROVED'
    )
    SELECT e.prerequisite_id, e.dependent_id
      FROM concept_edges e
     WHERE e.state = 'APPROVED' AND e.prerequisite_id IN (SELECT id FROM reach)
""")


def _path(session: Session, start: UUID, goal: UUID) -> list[UUID] | None:
    """The shortest way from ``start`` to ``goal`` by approved links, both ends included, or None."""
    onward: dict[UUID, list[UUID]] = {}
    for before, after in session.execute(_REACHABLE_LINKS, {"start": start}):
        onward.setdefault(before, []).append(after)
    came_from: dict[UUID, UUID | None] = {start: None}
    waiting = deque([start])
    while waiting:
        here = waiting.popleft()
        if here == goal:
            way: list[UUID] = []
            step: UUID | None = here
            while step is not None:
                way.append(step)
                step = came_from[step]
            return way[::-1]
        for there in onward.get(here, ()):
            if there not in came_from:
                came_from[there] = here
                waiting.append(there)
    return None


def leads_to(session: Session, start: UUID, goal: UUID) -> bool:
    """Whether ``goal`` can be reached from ``start`` by approved links (start before ... goal)."""
    return _path(session, start, goal) is not None


def refuse_loop(
    session: Session,
    prerequisite_id: UUID,
    dependent_id: UUID,
    *,
    what: str = "This link would make a loop",
) -> None:
    """If the dependent already leads to the prerequisite, say which way round the loop goes."""
    path = _path(session, dependent_id, prerequisite_id)
    if path is None:
        return
    names = {c.id: c.name for c in session.scalars(select(Concept).where(Concept.id.in_(path)))}
    loop = " → ".join(names.get(i, "?") for i in [prerequisite_id, *path])
    raise Conflict(f"{what}: {loop}.", code="CONCEPT_LINK_CYCLE")


def _check_can_approve(session: Session, edge: ConceptEdge) -> None:
    """The service's own look at the rules, for a plain message; the database repeats them."""
    ends = _refs(session, {edge.prerequisite_id, edge.dependent_id})
    if len(ends) != 2:
        raise NotFound("No such concept.")
    if any(ref.state != "ACTIVE" for ref in ends.values()):
        raise Conflict(
            "Both concepts must be active (not retired) to approve a link.",
            code="CONCEPT_NOT_ACTIVE",
        )
    refuse_loop(session, edge.prerequisite_id, edge.dependent_id)


def _snapshot(edge: ConceptEdge) -> dict[str, Any]:
    return {
        "prerequisite_id": str(edge.prerequisite_id),
        "dependent_id": str(edge.dependent_id),
        "state": edge.state,
        "source": edge.source,
        "reason": edge.reason,
    }


def _audit(
    session: Session,
    principal: Principal,
    edge: ConceptEdge,
    action: str,
    before: dict[str, Any] | None,
    request_id: str | None,
) -> None:
    record_event(
        session,
        action=action,
        entity_type="concept_link",
        entity_id=edge.id,
        organization_id=edge.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=before,
        after=_snapshot(edge),
    )


def _decide(edge: ConceptEdge, principal: Principal, state: str) -> None:
    edge.state = state
    edge.decided_by = principal.user_id
    edge.decided_at = datetime.now(UTC)
    edge.revision += 1
    edge.updated_at = datetime.now(UTC)


def add_link(
    session: Session,
    principal: Principal,
    body: CreateLink,
    *,
    idempotency_key: str | None,
    request_id: str | None,
) -> ConceptEdge:
    """A person's link, approved at once if the rules allow. If the pair already has a row that
    was proposed or rejected, that row is approved (re-opened); an approved one is a 409."""
    organization_id = _begin_change(session, principal)
    link_id = new_id()
    if idempotency_key is not None:
        link_id = claim(
            session,
            actor_user_id=principal.user_id,
            operation="create_concept_link",
            key=idempotency_key,
            body={**body.model_dump(mode="json"), "organization_id": str(organization_id)},
            new_resource_id=link_id,
        )
        replay = session.get(ConceptEdge, link_id)
        if replay is not None:
            return replay
    reason = body.reason
    if body.prerequisite_id == body.dependent_id:
        raise ValidationFailed(
            "A concept cannot be its own prerequisite.", code="CONCEPT_LINK_SELF"
        )
    existing = session.scalars(
        select(ConceptEdge).where(
            ConceptEdge.prerequisite_id == body.prerequisite_id,
            ConceptEdge.dependent_id == body.dependent_id,
        )
    ).first()
    if existing is not None and existing.state == "APPROVED":
        raise Conflict("These two concepts are already linked.", code="CONCEPT_LINK_EXISTS")
    if existing is None:
        edge = ConceptEdge(
            id=link_id,
            organization_id=organization_id,
            prerequisite_id=body.prerequisite_id,
            dependent_id=body.dependent_id,
            state="APPROVED",  # a person's link is decided from the start
            source="PERSON",
            reason=reason,
            decided_by=principal.user_id,
            decided_at=datetime.now(UTC),
        )
        before = None
    else:
        edge, before = existing, _snapshot(existing)
        if reason:
            edge.reason = reason
    _check_can_approve(session, edge)
    if existing is None:
        session.add(edge)
    else:
        _decide(edge, principal, "APPROVED")
    _save(session)
    _audit(session, principal, edge, "CONCEPT_LINK_APPROVED", before, request_id)
    return edge


def _locked_link(session: Session, link_id: UUID) -> ConceptEdge:
    edge = get_link(session, link_id)
    locked = session.scalars(
        select(ConceptEdge)
        .where(ConceptEdge.id == link_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    return locked or edge


def decide_link(
    session: Session,
    principal: Principal,
    link_id: UUID,
    state: str,
    *,
    if_match: str | None,
    request_id: str | None,
) -> ConceptEdge:
    """Approve (from proposed or rejected) or reject (from proposed or approved) one link.
    Asking for the state it already has changes nothing."""
    _begin_change(session, principal)
    edge = _locked_link(session, link_id)
    require_if_match(if_match, edge.revision)
    if edge.state == state:
        return edge
    before = _snapshot(edge)
    if state == "APPROVED":
        _check_can_approve(session, edge)
    _decide(edge, principal, state)
    _save(session)
    action = "CONCEPT_LINK_APPROVED" if state == "APPROVED" else "CONCEPT_LINK_REJECTED"
    _audit(session, principal, edge, action, before, request_id)
    return edge
