"""L-07. Real CLI, PostgreSQL RLS and local storage with invented data."""

import json
import sqlite3
import tarfile
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.organizations.public import active_owner, master_id
from tests.integration.conftest import PLATFORM, MigratedDatabase, make_coaching, platform_admin


def _png(color: str) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (3, 2), color).save(buf, "PNG")
    return buf.getvalue()


def _source(path: Path) -> None:
    blue = _png("blue")
    files = {"first": blue, "again": blue, "last": _png("red"), "bad": b"unsupported"}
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
            INSERT INTO chapters VALUES ('x','MAT',10,'Stacks'), ('y','MAT',10,'Boxes');
            INSERT INTO passages VALUES ('p','Private story ![](asset:first)');
        """)
        db.executemany(
            """INSERT INTO questions VALUES
               (?, 'INT', ?, ?, ?, ?, 'MAT', '["Cubes"]', ?, 'B', '["Dots"]', 1, 3, 'APPLY')""",
            [
                (
                    f"q{i:03}",
                    "Count" if i < 101 else "![](asset:again) ![](asset:last) ![](asset:bad)",
                    i,
                    "p" if i in (1, 101) else None,
                    "x" if i <= 100 else "y",
                    "3" if i != 2 else "12345",
                )
                for i in range(1, 102)
            ],
        )
        with tarfile.open(path.parent / "question_pictures.bin", "w") as archive:
            for key, data in files.items():
                entry = tarfile.TarInfo("dir/" + key)
                entry.size = len(data)
                archive.addfile(entry, BytesIO(data))
                db.execute(
                    "INSERT INTO assets VALUES ('q101', ?, 'STEM', ?, 1, ?)",
                    (key, entry.name, sha256(data).hexdigest()),
                )
        db.commit()


def test_load_drafts(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "tiny.sqlite"
    _source(path)
    store = tmp_path / "store"
    monkeypatch.setenv("STORAGE_DIR", str(store))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("DATABASE_URL", isolated_database.app_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    admin = Database(isolated_database.owner_url)
    try:
        email = platform_admin(admin)
    finally:
        admin.dispose()
    assert cli.main(["ensure-master", "--email", email]) == 0
    capsys.readouterr()

    def load(*options: str) -> dict[str, dict[str, int]]:
        args = ["load-dataset", "--source", str(path), "--pictures", str(tmp_path)]
        assert cli.main([*args, "--batch", "8", "--json", *options]) == 0
        output = capsys.readouterr()
        assert "Private story" not in output.out + output.err
        assert "questions " in output.err
        return json.loads(output.out)

    db = Database(isolated_database.app_url)
    try:
        other = make_coaching(db, "Other school")
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        assert org is not None
        context = TenantContext(organization_id=org)
        preview = load("--dry-run")
        assert preview["QUESTION"]["would_create"] == 101
        assert preview["ASSET"]["would_create"] == 2
        assert preview["ASSET"]["found"] == preview["ASSET"]["referenced"] == 4
        assert preview["ASSET"]["picture_refused"] == 1
        assert load("--dry-run", "--only-chapter", "y")["QUESTION"]["would_create"] == 1
        assert not store.exists()
        with db.transaction(context) as session:
            assert session.scalar(text("SELECT count(*) FROM dataset_ids")) == 0
        assert load("--limit", "100")["QUESTION"]["created"] == 100
        resumed = load()
        assert resumed["QUESTION"] == {"created": 1, "already_there": 100, "skipped": 0}
        assert resumed["ASSET"]["created"] == 1
        assert resumed["flags"]["picture_refused"] == 1
        with db.transaction(context) as session:
            owner = active_owner(session, org)
            assert owner is not None
            assert session.scalar(text("SELECT count(*) FROM question_masters")) == 101
            assert session.scalar(text("SELECT count(*) FROM published_versions")) == 0
            assert session.scalar(text("SELECT count(*) FROM review_decisions")) == 0
            assert set(session.scalars(text("SELECT state FROM question_versions"))) == {"DRAFT"}
            assert set(session.scalars(text("SELECT author_id FROM question_revisions"))) == {owner}
            assert session.scalar(text("SELECT count(*) FROM bank_index WHERE is_private")) == 101
            assert session.scalar(text("SELECT count(*) FROM assets")) == 2
            assert session.scalar(text("SELECT count(*) FROM passage_revision_assets")) == 2
            assert (
                session.scalar(
                    text("""
                    SELECT count(*) FROM question_revisions q JOIN passage_revisions p
                      ON q.content->'context'->>'passage_revision_id' = p.id::text
                    WHERE p.frozen_at IS NOT NULL
                """)
                )
                == 2
            )
            ids = dict(
                session.execute(
                    text("SELECT kind, count(*) FROM dataset_ids WHERE batch_id=8 GROUP BY kind")
                ).all()
            )
            assert ids["QUESTION"] == 101 and ids["ASSET"] == 3
            extras = dict(
                session.execute(
                    text("""
                        SELECT key, value FROM question_extras e JOIN dataset_ids d
                          ON e.master_id=d.target_id AND e.organization_id=d.organization_id
                        WHERE d.kind='QUESTION' AND d.source_id='q101' AND e.source='LOADER'
                    """)
                ).all()
            )
            assert extras["flag.picture_refused"]["blocking"] is True
            assert extras["src.section"] == "B" and extras["src.has_diagram"] == 1
            assert extras["src.prerequisites"] == ["Dots"]
            actions = list(session.scalars(text("SELECT action FROM audit_events")))
            assert actions.count("QUESTION_CREATED") == 101
            assert "QUESTION_EXTRA_SET" in actions and "DATASET_ID_RECORDED" in actions

        assert load()["QUESTION"] == {"created": 0, "already_there": 101, "skipped": 0}
        assert len([p for p in store.rglob("*") if p.is_file()]) == 2
        with db.transaction(context) as session:
            assert session.scalar(text("SELECT count(*) FROM audit_events")) == len(actions)
        with db.transaction(other.context) as session:
            assert session.scalar(text("SELECT count(*) FROM question_masters")) == 0
            assert session.scalar(text("SELECT count(*) FROM bank_index")) == 0
            assert session.scalar(text("SELECT count(*) FROM assets")) == 0
            assert session.scalar(text("SELECT count(*) FROM question_extras")) == 0
            assert session.scalar(text("SELECT count(*) FROM dataset_ids")) == 0
    finally:
        db.dispose()
