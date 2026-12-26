"""M13 13e (A-08, ADR-0034): the copy engine, with the tests of M13-D9.

A source coaching publishes three questions (one with a picture, two under one passage) and keeps
one draft. The copy must bring the three as unreviewed drafts with new codes, written by the
target's Owner, leave the source unchanged, and leave no source id or source person in any target
row (one query over every table that has a coaching column).
"""

import io
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from PIL import Image
from sqlalchemy import Text, cast, column, func, literal_column, select, text
from sqlalchemy import table as table_

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import ValidationFailed
from qbank.core.etag import etag
from qbank.core.storage import LocalDiskStorage
from qbank.core.tenancy import TenantContext
from qbank.modules.assets.public import clean_image, create_image
from qbank.modules.datasetcopy.public import copy_dataset
from qbank.modules.identity.public import principal_for
from qbank.modules.questions.models import QuestionMaster, QuestionRevision, QuestionVersion
from qbank.modules.questions.public import (
    checkpoint_passage,
    create_passage,
    create_question,
    publish_ready_draft,
)
from qbank.modules.taxonomy.catalogue_service import SOURCES, create_item
from tests.integration.conftest import PLATFORM, Member, make_member
from tests.integration.question_support import Catalogue, ready_for, seed_catalogue, seed_exam


def _ctx(member: Member) -> TenantContext:
    return TenantContext(organization_id=member.org_id, user_id=member.user_id)


def _actor(session: Any, member: Member) -> Principal:
    actor = principal_for(session, member.user_id)
    assert actor is not None
    return actor


def _picture() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (30, 20), (10, 120, 200)).save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def storage(tmp_path: Path) -> LocalDiskStorage:
    return LocalDiskStorage(tmp_path / "storage")


@pytest.fixture
def source(owner_db: Database) -> Member:
    return make_member(owner_db, "OWNER", coaching_name="Source coaching")


@pytest.fixture
def target(owner_db: Database) -> Member:
    return make_member(owner_db, "OWNER", coaching_name="Target coaching")


def _seed(
    db: Database, owner_db: Database, storage: LocalDiskStorage, source: Member
) -> dict[str, Any]:
    catalogue: Catalogue = seed_catalogue(owner_db, source.org_id)
    exam = seed_exam(owner_db, source.org_id)
    author = make_member(owner_db, "FACULTY", org_id=source.org_id)
    ids: dict[str, Any] = {"masters": [], "exam": exam, "author": author.user_id}
    with db.transaction(_ctx(source)) as session:
        owner = _actor(session, source)
        asset = create_image(session, owner, storage, clean_image(_picture())).id
        ids["asset"] = asset
        ids["book"] = create_item(
            session,
            owner,
            SOURCES,
            {"kind": "BOOK", "name": "A publisher's book"},
            idempotency_key=None,
            request_id=None,
        ).id
        passage = create_passage(
            session,
            owner,
            {
                "schema_version": 1,
                "title": "A train",
                "body": [{"kind": "paragraph", "text": "A train leaves a station at noon."}],
            },
            idempotency_key=None,
            request_id=None,
        )
        _, frozen = checkpoint_passage(
            session,
            owner,
            passage.passage.id,
            if_match=etag(passage.revision.revision),
            request_id=None,
        )
        ids["passage_revision"] = frozen.id

        def make(stem: str, extra: dict[str, Any] | None = None, publish: bool = True) -> UUID:
            content = ready_for(catalogue)
            content["stem"] = [{"kind": "paragraph", "text": stem}]
            content["metadata"]["is_pyq"] = True
            content["metadata"]["exam_id"] = str(exam)
            content["metadata"]["exam_year"] = 2024
            content["metadata"]["source_id"] = str(ids["book"])
            content["metadata"]["source_note"] = "Page 12"
            content.update(extra or {})
            made = create_question(session, owner, content, idempotency_key=None, request_id=None)
            if publish:
                assert publish_ready_draft(session, owner, made.master.id) == "published"
                ids["masters"].append(made.master.id)
            return made.master.id

        make(
            "Which picture shows the field?",
            {
                "stem": [
                    {"kind": "paragraph", "text": "Which picture shows the field?"},
                    {"kind": "image", "asset_id": str(asset), "alt_text": "Field lines"},
                ]
            },
        )
        for ordinal in (1, 2):
            make(
                f"Train question {ordinal}",
                {"context": {"passage_revision_id": str(frozen.id), "ordinal": ordinal}},
            )
        ids["draft"] = make("Not published yet", publish=False)
        ids["catalogue"] = catalogue
    return ids


def _target_rows_with(owner_db: Database, target: UUID, needles: set[str]) -> list[str]:
    """Every target row, in every table with a coaching column, that names one of ``needles``."""
    found: list[str] = []
    with owner_db.transaction(PLATFORM) as session:
        tables = session.scalars(
            text(
                "SELECT table_name FROM information_schema.columns"
                " WHERE table_schema = 'public' AND column_name = 'organization_id'"
            )
        ).all()
        for table in tables:
            rows_of = table_(table, column("organization_id")).alias("t")
            rows = session.scalars(
                select(cast(func.row_to_json(literal_column("t")), Text))
                .select_from(rows_of)
                .where(rows_of.c.organization_id == target)
            ).all()
            found += [f"{table}: {row}" for row in rows if any(n in row for n in needles)]
    return found


def test_a_copy_brings_published_questions_as_drafts_and_leaves_nothing_behind(
    db: Database, owner_db: Database, storage: LocalDiskStorage, source: Member, target: Member
) -> None:
    ids = _seed(db, owner_db, storage, source)
    with db.transaction(_ctx(source)) as session:
        before = session.scalar(text("SELECT count(*) FROM question_revisions"))

    report = copy_dataset(db, storage, source=source.org_id, target=target.org_id, chunk=2)

    assert report.questions["questions_copied"] == 3  # the draft stays behind
    assert report.questions["pictures_copied"] == 1
    assert report.questions["passages_copied"] == 1  # shared by two questions, copied once
    assert report.syllabus["nodes"]["created"] == 4
    assert report.syllabus["exams"]["created"] == 1

    with db.transaction(_ctx(target)) as session:
        masters = session.scalars(select(QuestionMaster)).all()
        assert len(masters) == 3
        assert {m.created_by for m in masters} == {target.user_id}  # M13-D8
        assert all(m.published_version_id is None for m in masters)
        states = set(session.scalars(select(QuestionVersion.state)))
        assert states == {"DRAFT"}  # an unreviewed draft (M13-D9)
        contents = [r.content for r in session.scalars(select(QuestionRevision))]
        pins = {c["context"]["passage_revision_id"] for c in contents if "context" in c}
        assert len(pins) == 1 and pins != {str(ids["passage_revision"])}
        assert sorted(c["context"]["ordinal"] for c in contents if "context" in c) == [1, 2]
        image = next(b for c in contents for b in c["stem"] if b.get("kind") == "image")
        assert image["asset_id"] != str(ids["asset"])
        assert all(c["metadata"]["exam_id"] != str(ids["exam"]) for c in contents)
        # Where a question was taken from is never copied (M14-D6).
        assert not any({"source_id", "source_note"} & c["metadata"].keys() for c in contents)
        assert session.scalar(text("SELECT count(*) FROM sources")) == 0

    with db.transaction(_ctx(source)) as session:
        codes = set(session.scalars(select(QuestionMaster.code)))
        assert session.scalar(text("SELECT count(*) FROM question_revisions")) == before
    assert not codes & {m.code for m in masters}  # new codes

    catalogue = ids["catalogue"]
    needles = {
        str(v)
        for v in (
            source.org_id,
            source.user_id,
            ids["author"],
            ids["asset"],
            ids["passage_revision"],
            ids["exam"],
            ids["book"],
            ids["draft"],
            catalogue.class_id,
            catalogue.subject_id,
            catalogue.chapter_id,
            catalogue.topic_id,
            catalogue.concept_id,
            *ids["masters"],
        )
    }
    assert _target_rows_with(owner_db, target.org_id, needles) == []
    # The scan does read the target's rows: its own id is in plenty of them.
    assert len(_target_rows_with(owner_db, target.org_id, {str(target.org_id)})) > 20


def test_a_copy_refuses_itself_and_a_target_without_an_owner(
    db: Database, owner_db: Database, storage: LocalDiskStorage, source: Member
) -> None:
    with pytest.raises(ValidationFailed):
        copy_dataset(db, storage, source=source.org_id, target=source.org_id)
    empty = make_member(owner_db, "FACULTY", coaching_name="No owner here")
    with pytest.raises(Exception, match="no active Owner"):
        copy_dataset(db, storage, source=source.org_id, target=empty.org_id)
