# ruff: noqa: F811  - the fixtures are imported by name from the copy tests, as pytest needs
"""M14 14h (A-08, M14-D4, D6): what one copy takes, and the labels that travel with a question.

A copy can be limited to subjects, chapters and question types, and can leave solutions behind.
Registered labels (like the estimated time) travel with each question; flags and free notes never
do. The syllabus a scoped copy brings is only the part it needs.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.storage import LocalDiskStorage
from qbank.modules.datasetcopy.engine import narrow
from qbank.modules.datasetcopy.public import copy_dataset
from qbank.modules.questions.models import QuestionExtra, QuestionRevision
from qbank.modules.questions.public import CopyScope, put_extra
from qbank.modules.taxonomy.copy import ConceptRow, EdgeRow, NodeRow
from qbank.modules.taxonomy.public import SyllabusSnapshot
from tests.integration.conftest import Member
from tests.integration.test_dataset_copy import (  # noqa: F401 (fixtures used by name)
    _actor,
    _ctx,
    _seed,
    source,
    storage,
    target,
)


def _label(db: Database, member: Member, master: UUID, key: str, value: Any) -> None:
    with db.transaction(_ctx(member)) as session:
        put_extra(session, _actor(session, member), master, key, value, source="PERSON")


def test_a_scoped_copy_takes_only_what_was_chosen_and_the_labels_travel(
    db: Database, owner_db: Database, storage: LocalDiskStorage, source: Member, target: Member
) -> None:
    ids = _seed(db, owner_db, storage, source)
    first = ids["masters"][0]
    _label(db, source, first, "time.est_s", 90)
    _label(db, source, first, "skills", ["reading graphs"])
    _label(db, source, first, "qc.checked_by", "a note that stays")

    nothing = CopyScope(question_types=frozenset({"NUMERICAL"}))
    report = copy_dataset(db, storage, source=source.org_id, target=target.org_id, scope=nothing)
    assert report.questions["questions_copied"] == 0

    subject = ids["catalogue"].subject_id
    scope = CopyScope(
        subject_ids=frozenset({subject}),
        question_types=frozenset({"SCQ"}),
        with_solutions=False,
    )
    report = copy_dataset(db, storage, source=source.org_id, target=target.org_id, scope=scope)
    assert report.questions["questions_copied"] == 3

    with db.transaction(_ctx(target)) as session:
        contents = [r.content for r in session.scalars(select(QuestionRevision))]
        assert contents and all("solution" not in c for c in contents)
        assert all("video_solution_url" not in c for c in contents)
        extras = session.execute(select(QuestionExtra.key, QuestionExtra.value)).all()
    labels = {key: value for key, value in extras if not key.startswith("src.")}
    assert labels == {"time.est_s": 90, "skills": ["reading graphs"]}  # the note stayed behind


def _node(kind: str, parent: UUID | None) -> NodeRow:
    return NodeRow(new_id(), kind, parent, kind, 0, {})


def test_a_scoped_syllabus_keeps_the_chosen_branch_with_what_is_above_and_below_it() -> None:
    klass = _node("CLASS", None)
    physics, chemistry = _node("SUBJECT", klass.id), _node("SUBJECT", klass.id)
    optics, waves = _node("CHAPTER", physics.id), _node("CHAPTER", physics.id)
    lenses = _node("TOPIC", optics.id)
    acids = _node("CHAPTER", chemistry.id)
    light = ConceptRow(new_id(), physics.id, "Refraction", {}, [])
    sound = ConceptRow(new_id(), physics.id, "Echo", {}, [])
    ph = ConceptRow(new_id(), chemistry.id, "pH", {}, [])
    snap = SyllabusSnapshot(
        nodes=[klass, physics, chemistry, optics, waves, lenses, acids],
        concepts=[light, sound, ph],
        merged={},
        edges=[EdgeRow(light.id, sound.id, ""), EdgeRow(light.id, ph.id, "")],
        exams=[],
    )

    whole = narrow(snap, CopyScope())
    assert whole is snap

    optics_only = narrow(snap, CopyScope(chapter_ids=frozenset({optics.id})))
    assert {n.id for n in optics_only.nodes} == {klass.id, physics.id, optics.id, lenses.id}
    assert {c.id for c in optics_only.concepts} == {light.id, sound.id}  # physics' concepts
    assert [(e.prerequisite_id, e.dependent_id) for e in optics_only.edges] == [
        (light.id, sound.id)
    ]

    chemistry_only = narrow(snap, CopyScope(subject_ids=frozenset({chemistry.id})))
    assert {n.id for n in chemistry_only.nodes} == {klass.id, chemistry.id, acids.id}
    assert [c.id for c in chemistry_only.concepts] == [ph.id]
    assert chemistry_only.edges == []
