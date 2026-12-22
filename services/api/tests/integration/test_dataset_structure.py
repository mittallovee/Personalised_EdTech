"""M14 14f-1. Exercise the CLI against an isolated Master and an invented source."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.organizations.public import active_owner, master_id
from tests.integration.conftest import PLATFORM, MigratedDatabase, make_coaching, platform_admin


@pytest.fixture
def app_db(isolated_database: MigratedDatabase) -> Iterator[Database]:
    db = Database(isolated_database.app_url)
    try:
        yield db
    finally:
        db.dispose()


def _source(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE chapters (chapter_id, subject_id, class_level, name);
            CREATE TABLE topics (topic_id, chapter_id, name);
            CREATE TABLE questions (question_id, subject_id, chapter_id, concepts_json);
            CREATE TABLE passages (passage_id, text_md);
            INSERT INTO chapters VALUES ('a', 'PHY', 11, ' Clockwork '),
                                        ('b', 'PHY', 11, 'clockwork');
            INSERT INTO topics VALUES ('x', 'b', 'Wheels');
            INSERT INTO questions VALUES ('1', 'PHY', 'a', '["Tiny wheel"]'),
                                         ('2', 'PHY', 'b', '["Tiny   WHEEL"]');
            INSERT INTO passages VALUES ('story', 'A *private* ![wheel](asset:pic)');
        """)


def test_resume_and_replay(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    app_db: Database,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    path = tmp_path / "invented.sqlite"
    _source(path)
    args = ["load-dataset", "--source", str(path), "--batch", "7", "--json"]
    assert cli.main(args) == 1
    assert "qbank ensure-master" in capsys.readouterr().err
    admin = Database(isolated_database.owner_url)
    try:
        email = platform_admin(admin)
    finally:
        admin.dispose()
    assert cli.main(["ensure-master", "--email", email]) == 0
    other = make_coaching(app_db, "Another school")
    with app_db.transaction(PLATFORM) as session:
        org = master_id(session)
    assert org is not None
    context = TenantContext(organization_id=org)
    capsys.readouterr()

    assert cli.main([*args, "--dry-run"]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert preview["SYLLABUS_NODE"]["would_create"] == 4
    assert preview["CONCEPT"]["would_create"] == preview["PASSAGE"]["would_create"] == 1
    with app_db.transaction(context) as session:
        assert session.scalar(text("SELECT count(*) FROM dataset_ids")) == 0
        assert session.scalar(text("SELECT count(*) FROM taxonomy_nodes")) == 0

    assert cli.main([*args, "--limit", "2"]) == 0
    assert json.loads(capsys.readouterr().out)["SYLLABUS_NODE"]["created"] == 2
    assert cli.main(args) == 0
    output = capsys.readouterr()
    assert "private" not in output.out + output.err
    assert "PASSAGE 1/1" in output.err
    report = json.loads(output.out)
    assert report["SYLLABUS_NODE"] == {"created": 2, "already_there": 3, "skipped": 0}
    assert report["notes"]["picture_pending"] == 1
    assert report["skipped"] == {}
    with app_db.transaction(context) as session:
        owner = active_owner(session, org)
        assert set(session.scalars(text("SELECT name FROM taxonomy_nodes"))) == {
            "Class 11",
            "Physics",
            "Clockwork",
            "Wheels",
        }
        assert session.scalar(text("SELECT name FROM concepts")) == "Tiny wheel"
        assert session.scalar(text("SELECT count(*) FROM passages")) == 1
        assert session.scalar(text("SELECT count(*) FROM question_masters")) == 0
        assert session.scalar(text("SELECT count(*) FROM dataset_ids")) == 7
        actions = list(
            session.scalars(
                text("SELECT action FROM audit_events WHERE actor_user_id = :id"), {"id": owner}
            )
        )
        assert actions.count("TAXONOMY_NODE_CREATED") == 4
        assert actions.count("CONCEPT_CREATED") == actions.count("PASSAGE_CREATED") == 1
        assert actions.count("DATASET_ID_RECORDED") == 7
        before = session.scalar(text("SELECT count(*) FROM audit_events"))

    assert cli.main(args) == 0
    again = json.loads(capsys.readouterr().out)
    for kind, total in [("SYLLABUS_NODE", 5), ("CONCEPT", 1), ("PASSAGE", 1)]:
        assert again[kind] == {"created": 0, "already_there": total, "skipped": 0}
    with app_db.transaction(context) as session:
        assert session.scalar(text("SELECT count(*) FROM audit_events")) == before
    with app_db.transaction(other.context) as session:
        assert session.scalar(text("SELECT count(*) FROM dataset_ids")) == 0
        assert session.scalar(text("SELECT count(*) FROM taxonomy_nodes")) == 0
        assert session.scalar(text("SELECT count(*) FROM concepts")) == 0
        assert session.scalar(text("SELECT count(*) FROM passages")) == 0

    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            INSERT INTO topics VALUES ('bad', 'a', '   '), ('good', 'a', 'Axles');
            INSERT INTO passages VALUES ('blank', ''), ('second', 'Another story');
        """)
    assert cli.main(args) == 0
    changed = json.loads(capsys.readouterr().out)
    assert changed["skipped"] == {"invalid_name": 1, "PASSAGE_BODY_EMPTY": 1}
    assert changed["SYLLABUS_NODE"]["created"] == changed["PASSAGE"]["created"] == 1

    with app_db.transaction(context) as session:
        session.execute(text("UPDATE memberships SET role = 'ADMIN' WHERE role = 'OWNER'"))
    assert cli.main(args) == 1
    assert "qbank ensure-master" in capsys.readouterr().err
