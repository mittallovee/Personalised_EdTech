"""M10 10a (T83, T84 part): the database keeps the rules of prerequisite links (C-07, ADR-0030).

These tests write straight to the table, around any service, to show that the rules hold whichever
code path saves a link: no loop among approved links, only one discipline, only active concepts,
limits, and nothing visible or linkable across coachings.
"""

import itertools
import threading
from dataclasses import dataclass
from uuid import UUID

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext
from qbank.modules.taxonomy.models import Concept, ConceptEdge, TaxonomyNode
from tests.integration.conftest import Coaching


@dataclass
class World:
    org: UUID
    physics_11: list[UUID]  # four concepts of Class 11 Physics
    physics_12: UUID  # a concept of Class 12 Physics
    maths_11: UUID  # a concept of Class 11 Mathematics


def _node(session, org: UUID, kind: str, name: str, parent: tuple[UUID, str] | None) -> UUID:  # type: ignore[no-untyped-def]
    node = TaxonomyNode(
        id=new_id(),
        organization_id=org,
        kind=kind,
        parent_id=parent[0] if parent else None,
        parent_kind=parent[1] if parent else None,
        name=name,
        name_key=name.lower(),
    )
    session.add(node)
    session.flush()
    return node.id


def _concepts(session, org: UUID, subject: UUID, names: list[str]) -> list[UUID]:  # type: ignore[no-untyped-def]
    made = []
    for name in names:
        concept = Concept(
            id=new_id(), organization_id=org, subject_id=subject, name=name, name_key=name.lower()
        )
        session.add(concept)
        made.append(concept.id)
    session.flush()
    return made


def build_world(owner_db: Database, org: UUID, *, count: int = 4) -> World:
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        class_11 = _node(session, org, "CLASS", "Class 11", None)
        class_12 = _node(session, org, "CLASS", "Class 12", None)
        physics_11 = _node(session, org, "SUBJECT", "Physics", (class_11, "CLASS"))
        physics_12 = _node(session, org, "SUBJECT", "Physics", (class_12, "CLASS"))
        maths_11 = _node(session, org, "SUBJECT", "Mathematics", (class_11, "CLASS"))
        return World(
            org,
            _concepts(session, org, physics_11, [f"Physics idea {i}" for i in range(count)]),
            _concepts(session, org, physics_12, ["Electromagnetic induction"])[0],
            _concepts(session, org, maths_11, ["Limits"])[0],
        )


@pytest.fixture
def world(owner_db: Database, coaching_a: Coaching) -> World:
    return build_world(owner_db, coaching_a.org_id)


def link(
    database: Database,
    org: UUID,
    before: UUID,
    after: UUID,
    *,
    state: str = "APPROVED",
    source: str = "PERSON",
) -> UUID:
    """Save one link directly, as the table sees it."""
    edge = ConceptEdge(
        id=new_id(),
        organization_id=org,
        prerequisite_id=before,
        dependent_id=after,
        state=state,
        source=source,
        reason="because",
    )
    if state != "PROPOSED":
        edge.decided_at = func.now()
    with database.transaction(TenantContext(organization_id=org)) as session:
        session.add(edge)
    return edge.id


def refused_by(error: IntegrityError) -> str:
    return str(getattr(error.orig.diag, "constraint_name", ""))  # type: ignore[union-attr]


def test_a_chain_of_links_is_saved_and_may_cross_classes(owner_db: Database, world: World) -> None:
    a, b, c, _ = world.physics_11
    link(owner_db, world.org, a, b)
    link(owner_db, world.org, b, c)
    link(owner_db, world.org, c, world.physics_12)  # Class 11 Physics before Class 12 Physics
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        count = select(func.count()).select_from(ConceptEdge)
        assert session.scalar(count.where(ConceptEdge.organization_id == world.org)) == 3


def test_a_concept_cannot_lead_to_itself_or_be_linked_twice(
    owner_db: Database, world: World
) -> None:
    a, b, *_ = world.physics_11
    with pytest.raises(IntegrityError) as itself:
        link(owner_db, world.org, a, a)
    assert refused_by(itself.value) == "concept_edges_not_itself"
    link(owner_db, world.org, a, b)
    with pytest.raises(IntegrityError) as twice:
        link(owner_db, world.org, a, b, state="REJECTED")
    assert refused_by(twice.value) == "concept_edges_pair"


@pytest.mark.parametrize("length", [2, 3, 10])
def test_a_loop_of_any_length_is_refused_by_the_database(
    owner_db: Database, coaching_a: Coaching, length: int
) -> None:
    world = build_world(owner_db, coaching_a.org_id, count=length)
    ring = world.physics_11
    for before, after in itertools.pairwise(ring):
        link(owner_db, world.org, before, after)
    with pytest.raises(IntegrityError) as loop:  # the last one leads back to the first
        link(owner_db, world.org, ring[-1], ring[0])
    assert refused_by(loop.value) == "concept_edges_no_cycle"


def test_only_approved_links_count_for_a_loop_and_approval_is_checked_again(
    owner_db: Database, world: World
) -> None:
    a, b, *_ = world.physics_11
    link(owner_db, world.org, a, b)
    # Nothing proposed or rejected is used, so the opposite link may be saved in those states...
    proposed = link(owner_db, world.org, b, a, state="PROPOSED", source="AI")
    # ...but it cannot be approved afterwards: the check runs when a link becomes approved.
    with (
        pytest.raises(IntegrityError) as loop,
        owner_db.transaction(TenantContext(organization_id=world.org)) as session,
    ):
        edge = session.get(ConceptEdge, proposed)
        assert edge is not None
        edge.state, edge.decided_at = "APPROVED", func.now()
    assert refused_by(loop.value) == "concept_edges_no_cycle"
    # Rejecting the first link removes the obstacle.
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        first = session.scalar(
            select(ConceptEdge).where(
                ConceptEdge.prerequisite_id == a, ConceptEdge.dependent_id == b
            )
        )
        assert first is not None
        first.state = "REJECTED"
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        edge = session.get(ConceptEdge, proposed)
        assert edge is not None
        edge.state, edge.decided_at = "APPROVED", func.now()


def test_two_admins_approving_opposite_links_at_once_cannot_both_succeed(
    owner_db: Database, world: World
) -> None:
    a, b, *_ = world.physics_11
    inserted, release = threading.Event(), threading.Event()
    outcome: dict[str, object] = {}

    def first() -> None:
        with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
            session.add(_edge(world.org, a, b))
            session.flush()
            inserted.set()
            release.wait(10)  # holds the lock, and its link is not yet visible to anyone else
        outcome["first"] = "saved"

    def second() -> None:
        try:
            with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
                session.add(_edge(world.org, b, a))
                session.flush()
            outcome["second"] = "saved"
        except IntegrityError as error:
            outcome["second"] = refused_by(error)

    one = threading.Thread(target=first)
    one.start()
    assert inserted.wait(10)
    two = threading.Thread(target=second)
    two.start()
    two.join(1.0)
    assert two.is_alive(), "the second writer should be waiting for the first"
    release.set()
    one.join(10)
    two.join(10)
    assert outcome == {"first": "saved", "second": "concept_edges_no_cycle"}


def _edge(org: UUID, before: UUID, after: UUID) -> ConceptEdge:
    return ConceptEdge(
        id=new_id(),
        organization_id=org,
        prerequisite_id=before,
        dependent_id=after,
        state="APPROVED",
        source="PERSON",
        decided_at=func.now(),
    )


def test_two_disciplines_cannot_be_linked(owner_db: Database, world: World) -> None:
    with pytest.raises(IntegrityError) as mixed:
        link(
            owner_db, world.org, world.physics_11[0], world.maths_11, state="PROPOSED", source="AI"
        )
    assert refused_by(mixed.value) == "concept_edges_same_discipline"
    with pytest.raises(IntegrityError) as backwards:
        link(owner_db, world.org, world.maths_11, world.physics_12)
    assert refused_by(backwards.value) == "concept_edges_same_discipline"


def test_only_active_concepts_can_be_linked_but_a_retired_one_keeps_its_links(
    owner_db: Database, world: World
) -> None:
    a, b, c, _ = world.physics_11
    link(owner_db, world.org, a, b)
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        for concept_id in (b, c):
            concept = session.get(Concept, concept_id)
            assert concept is not None
            concept.state = "DEPRECATED"
    with pytest.raises(IntegrityError) as retired:
        link(owner_db, world.org, a, c)
    assert refused_by(retired.value) == "concept_edges_active"
    # The link to a concept retired afterwards stays, and a change that is not about its state or
    # ends (a new revision number) is not refused.
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        edge = session.scalar(select(ConceptEdge).where(ConceptEdge.dependent_id == b))
        assert edge is not None
        edge.revision += 1


def test_the_rows_say_who_decided_and_only_the_ai_proposes(
    owner_db: Database, world: World
) -> None:
    a, b, *_ = world.physics_11
    with pytest.raises(IntegrityError) as person:
        link(owner_db, world.org, a, b, state="PROPOSED", source="PERSON")
    assert refused_by(person.value) == "concept_edges_who_proposes"
    with (
        pytest.raises(IntegrityError) as undecided,
        owner_db.transaction(TenantContext(organization_id=world.org)) as session,
    ):
        session.add(
            ConceptEdge(
                id=new_id(),
                organization_id=world.org,
                prerequisite_id=a,
                dependent_id=b,
                state="APPROVED",
                source="PERSON",
            )
        )
    assert refused_by(undecided.value) == "concept_edges_decided"


def test_a_concept_has_at_most_thirty_live_prerequisites(
    owner_db: Database, coaching_a: Coaching
) -> None:
    world = build_world(owner_db, coaching_a.org_id, count=33)
    target, *others = world.physics_11
    for before in others[:30]:
        link(owner_db, world.org, before, target, state="PROPOSED", source="AI")
    with pytest.raises(IntegrityError) as many:
        link(owner_db, world.org, others[30], target, state="PROPOSED", source="AI")
    assert refused_by(many.value) == "concept_edges_most_per_concept"
    # Rejected links do not count: reject one and the next fits.
    with owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        first = session.scalar(select(ConceptEdge).where(ConceptEdge.prerequisite_id == others[0]))
        assert first is not None
        first.state, first.decided_at = "REJECTED", func.now()
    link(owner_db, world.org, others[30], target, state="PROPOSED", source="AI")


def test_nothing_crosses_between_coachings(
    owner_db: Database, db: Database, world: World, coaching_b: Coaching
) -> None:
    other = build_world(owner_db, coaching_b.org_id)
    a, b, *_ = world.physics_11
    link(owner_db, world.org, a, b)
    # A link cannot join a concept of one coaching to another's, in either direction.
    for before, after in ((a, other.physics_11[0]), (other.physics_11[0], a)):
        with pytest.raises(IntegrityError):
            link(owner_db, world.org, before, after)
        with pytest.raises(IntegrityError):
            link(owner_db, coaching_b.org_id, before, after)
    # Each coaching sees only its own links, with the runtime role the app uses.
    link(owner_db, coaching_b.org_id, other.physics_11[0], other.physics_11[1])
    for org, wanted in ((world.org, 1), (coaching_b.org_id, 1)):
        with db.transaction(TenantContext(organization_id=org)) as session:
            rows = session.scalars(select(ConceptEdge)).all()
            assert len(rows) == wanted and all(row.organization_id == org for row in rows)
    # Writing as another coaching is refused by the row-level policy.
    with (
        pytest.raises(DBAPIError),
        db.transaction(TenantContext(organization_id=coaching_b.org_id)) as session,
    ):
        session.add(_edge(world.org, a, world.physics_11[2]))
        session.flush()


def test_the_app_never_deletes_a_link(db: Database, owner_db: Database, world: World) -> None:
    a, b, *_ = world.physics_11
    link(owner_db, world.org, a, b)
    with (
        pytest.raises(DBAPIError),
        db.transaction(TenantContext(organization_id=world.org)) as session,
    ):
        session.execute(text("DELETE FROM concept_edges"))
    with db.transaction(TenantContext(organization_id=world.org)) as session:
        assert session.scalar(select(func.count()).select_from(ConceptEdge)) == 1
