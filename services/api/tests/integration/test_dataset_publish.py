"""L-07. Tags add topic and concepts; publish-loaded publishes only what is ready. Invented data."""

import json
import sqlite3
import tarfile
from contextlib import closing
from io import BytesIO
from pathlib import Path

import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.organizations.public import master_id
from tests.integration.conftest import PLATFORM, MigratedDatabase, platform_admin


def _source(path: Path) -> None:
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE chapters (chapter_id, subject_id, class_level, name);
            CREATE TABLE topics (topic_id, chapter_id, name);
            CREATE TABLE questions (question_id TEXT PRIMARY KEY, question_type, stem_md,
                original_qno, passage_id, chapter_id, subject_id, concepts_json, correct_answer,
                section, prerequisites_json, has_diagram, difficulty, bloom_level);
            CREATE TABLE assets (question_id, asset_id, role, file_path, sort_order, sha256);
            CREATE TABLE passages (passage_id, text_md);
            CREATE TABLE quality (question_id, status, reasons_json);
            INSERT INTO chapters VALUES ('x', 'MAT', 10, 'Stacks');
            INSERT INTO topics VALUES ('t1', 'x', 'Piling things');
        """)
        db.executemany(
            "INSERT INTO questions VALUES (?, 'INT', 'Count the boxes', ?, NULL, 'x', 'MAT', NULL,"
            " ?, NULL, NULL, 0, 3, 'APPLY')",
            [("a", 1, "3"), ("b", 2, "4"), ("c", 3, "5")],
        )
        db.execute("INSERT INTO quality VALUES ('c', 'HELD', '[\"odd\"]')")
        db.commit()
    with tarfile.open(path.parent / "question_pictures.bin", "w") as archive:
        entry = tarfile.TarInfo("unused")
        entry.size = 1
        archive.addfile(entry, BytesIO(b"x"))


def test_tags_then_publish(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "tiny.sqlite"
    _source(path)
    tags = tmp_path / "tags.jsonl"
    rows = [
        {
            "source_id": "a",
            "topic": "Piling things",
            "primary": "Stack counting",
            "secondary": ["Box shapes", "Stack counting"],
            "difficulty": 4,
            "bloom": "APPLY",
            "confidence": 0.9,
        },
        {"source_id": "c", "topic": "Piling things", "primary": "Stack counting"},
    ]
    tags.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "store"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("DATABASE_URL", isolated_database.app_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    admin = Database(isolated_database.owner_url)
    try:
        email = platform_admin(admin)
    finally:
        admin.dispose()
    assert cli.main(["ensure-master", "--email", email]) == 0
    base = ["load-dataset", "--source", str(path), "--pictures", str(tmp_path), "--batch", "1"]
    assert cli.main([*base, "--tags", str(tags), "--json"]) == 0
    capsys.readouterr()
    assert cli.main(["publish-loaded"]) == 0
    result = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert result == {"published": 1, "not_ready": 1, "held": 1}
    assert cli.main(["publish-loaded"]) == 0  # nothing more to do the second time
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {
        "not_a_draft": 1,
        "not_ready": 1,
        "held": 1,
    }

    db = Database(isolated_database.app_url)
    try:
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        assert org is not None
        with db.transaction(TenantContext(organization_id=org)) as session:
            states = dict(
                session.execute(
                    text("""SELECT m.code, v.state FROM question_masters m
                            JOIN question_versions v ON v.master_id = m.id""")
                ).all()
            )
            assert sorted(states.values()) == ["DRAFT", "DRAFT", "PUBLISHED"]
            assert session.scalar(text("SELECT count(*) FROM published_versions")) == 1
            meta = session.scalar(
                text("""SELECT r.content->'metadata' FROM question_revisions r
                        JOIN published_versions p ON p.revision_id = r.id""")
            )
            assert meta["difficulty"] == 4 and len(meta["secondary_concept_ids"]) == 1
            assert session.scalar(text("SELECT count(*) FROM concepts")) == 2
    finally:
        db.dispose()
