"""M13 13e (A-08, ADR-0034): the syllabus part of a one-time copy, read in one coaching and written
in another. Two coachings, each with its own Owner; no session ever sees both."""

from uuid import UUID

import pytest
from sqlalchemy import select, text

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.identity.public import principal_for
from qbank.modules.taxonomy.catalogue_service import EXAMS, SOURCES, create_item
from qbank.modules.taxonomy.concepts import create_concept, set_state
from qbank.modules.taxonomy.links import add_link
from qbank.modules.taxonomy.links_schemas import CreateLink
from qbank.modules.taxonomy.models import Concept, ConceptAlias, TaxonomyLabel, TaxonomyNode
from qbank.modules.taxonomy.public import read_syllabus, write_syllabus
from qbank.modules.taxonomy.schemas import CreateConcept, CreateNode
from qbank.modules.taxonomy.service import create_node
from qbank.modules.taxonomy.service import set_state as set_node_state
from tests.integration.conftest import Member, make_member


def _actor(session: object, member: Member) -> Principal:
    actor = principal_for(session, member.user_id)  # type: ignore[arg-type]
    assert actor is not None
    return actor


def _ctx(member: Member) -> TenantContext:
    return TenantContext(organization_id=member.org_id, user_id=member.user_id)


@pytest.fixture
def source(owner_db: Database) -> Member:
    return make_member(owner_db, "OWNER", coaching_name="Source coaching")


@pytest.fixture
def target(owner_db: Database) -> Member:
    return make_member(owner_db, "OWNER", coaching_name="Target coaching")


def _node(session, actor, kind, parent, name, labels=None):  # type: ignore[no-untyped-def]
    body = CreateNode.model_validate(
        {"kind": kind, "parent_id": parent, "name": name, "labels": labels or {}}
    )
    return create_node(session, actor, body, idempotency_key=None, request_id=None).id


def _concept(session, actor, subject, name, aliases=()):  # type: ignore[no-untyped-def]
    body = CreateConcept.model_validate(
        {"subject_id": subject, "name": name, "aliases": list(aliases)}
    )
    return create_concept(session, actor, body, idempotency_key=None, request_id=None).id


def _build_source(db: Database, member: Member) -> dict[str, UUID]:
    with db.transaction(_ctx(member)) as session:
        actor = _actor(session, member)
        klass = _node(session, actor, "CLASS", None, "Class 11", {"hi": "कक्षा 11"})
        physics = _node(session, actor, "SUBJECT", klass, "Physics")
        kinematics = _node(session, actor, "CHAPTER", physics, "Kinematics")
        _node(session, actor, "TOPIC", kinematics, "Projectiles")
        old = _node(session, actor, "CHAPTER", physics, "Old chapter")
        set_node_state(session, actor, old, "DEPRECATED", if_match='"rev-1"', request_id=None)
        velocity = _concept(session, actor, physics, "Velocity", ["Speed with direction"])
        speed = _concept(session, actor, physics, "Speed")
        twin = _concept(session, actor, physics, "Velocity twin")
        session.execute(
            text("UPDATE concepts SET state = 'MERGED', merged_into_id = :v WHERE id = :t"),
            {"v": velocity, "t": twin},
        )
        add_link(
            session,
            actor,
            CreateLink(prerequisite_id=speed, dependent_id=velocity),
            idempotency_key=None,
            request_id=None,
        )
        create_item(
            session,
            actor,
            EXAMS,
            {"name": "JEE Main", "short_code": "JEEM"},
            idempotency_key=None,
            request_id=None,
        )
        create_item(
            session,
            actor,
            SOURCES,
            {"kind": "BOOK", "name": "HC Verma"},
            idempotency_key=None,
            request_id=None,
        )
        return {"physics": physics, "velocity": velocity, "twin": twin, "old": old}


def test_the_syllabus_is_copied_by_name_without_retired_items(
    db: Database, source: Member, target: Member
) -> None:
    ids = _build_source(db, source)
    with db.transaction(_ctx(source)) as session:
        snap = read_syllabus(session)
    with db.transaction(_ctx(target)) as session:
        mapped = write_syllabus(session, _actor(session, target), snap)
        assert mapped.counts["nodes"]["created"] == 4  # the retired chapter is left out
        assert ids["old"] not in mapped.nodes
        assert mapped.counts["concepts"]["created"] == 2
        assert mapped.counts["links"]["created"] == 1
        assert mapped.counts["exams"]["created"] == 1
        assert "sources" not in mapped.counts  # publisher names are never copied (M14-D6)
        assert session.scalar(text("SELECT count(*) FROM sources")) == 0
        # A merged concept is copied as the concept it was merged into.
        assert mapped.concept(ids["twin"], snap.merged) == mapped.concepts[ids["velocity"]]
        names = set(session.scalars(select(TaxonomyNode.name)))
        assert names == {"Class 11", "Physics", "Kinematics", "Projectiles"}
        assert session.scalar(select(TaxonomyLabel.label)) == "कक्षा 11"
        assert session.scalar(select(ConceptAlias.alias)) == "Speed with direction"
        # Nothing names the source: every row belongs to the target and no id was reused.
        orgs = set(session.scalars(select(Concept.organization_id)))
        assert orgs == {target.org_id}
        assert not set(mapped.nodes.values()) & set(mapped.nodes)

    # The source is unchanged.
    with db.transaction(_ctx(source)) as session:
        assert session.scalar(text("SELECT count(*) FROM taxonomy_nodes")) == 5
        assert session.scalar(text("SELECT count(*) FROM concepts")) == 3


def test_copying_again_reuses_what_is_there(db: Database, source: Member, target: Member) -> None:
    _build_source(db, source)
    with db.transaction(_ctx(target)) as session:
        actor = _actor(session, target)
        klass = _node(session, actor, "CLASS", None, "class 11")  # same name, other spelling
        _concept(session, actor, _node(session, actor, "SUBJECT", klass, "Physics"), "Velocity")
    with db.transaction(_ctx(source)) as session:
        snap = read_syllabus(session)
    for run in range(2):
        with db.transaction(_ctx(target)) as session:
            mapped = write_syllabus(session, _actor(session, target), snap)
            nodes = mapped.counts["nodes"]
            assert nodes["already_there"] == (2 if run == 0 else 4)
            assert mapped.counts["links"]["created" if run == 0 else "already_there"] == 1
            assert session.scalar(text("SELECT count(*) FROM taxonomy_nodes")) == 4
            assert session.scalar(text("SELECT count(*) FROM concepts")) == 2
            assert session.scalar(text("SELECT count(*) FROM exams")) == 1


def test_an_alias_taken_in_the_target_does_not_stop_the_concept(
    db: Database, source: Member, target: Member
) -> None:
    _build_source(db, source)
    with db.transaction(_ctx(target)) as session:
        actor = _actor(session, target)
        klass = _node(session, actor, "CLASS", None, "Class 11")
        physics = _node(session, actor, "SUBJECT", klass, "Physics")
        _concept(session, actor, physics, "Speed with direction")  # the source's alias
    with db.transaction(_ctx(source)) as session:
        snap = read_syllabus(session)
    with db.transaction(_ctx(target)) as session:
        mapped = write_syllabus(session, _actor(session, target), snap)
        assert mapped.counts["concepts"]["created"] == 2
        velocity = session.scalar(select(Concept.id).where(Concept.name == "Velocity"))
        assert velocity is not None
        aliases = session.scalars(
            select(ConceptAlias.alias).where(ConceptAlias.concept_id == velocity)
        ).all()
        assert aliases == []


def test_a_concept_retired_in_the_target_is_skipped_not_revived(
    db: Database, source: Member, target: Member
) -> None:
    _build_source(db, source)
    with db.transaction(_ctx(target)) as session:
        actor = _actor(session, target)
        klass = _node(session, actor, "CLASS", None, "Class 11")
        physics = _node(session, actor, "SUBJECT", klass, "Physics")
        speed = _concept(session, actor, physics, "Speed")
        set_state(session, actor, speed, "DEPRECATED", if_match='"rev-1"', request_id=None)
    with db.transaction(_ctx(source)) as session:
        snap = read_syllabus(session)
    with db.transaction(_ctx(target)) as session:
        mapped = write_syllabus(session, _actor(session, target), snap)
        assert mapped.counts["concepts"] == {"created": 1, "skipped": 1}
        assert mapped.counts["links"]["skipped"] == 1  # one end was not copied
        state = session.scalar(select(Concept.state).where(Concept.id == speed))
        assert state == "DEPRECATED"
