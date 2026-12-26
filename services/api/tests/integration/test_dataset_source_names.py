"""M15 15a2 (L-07): questions loaded before the dataset's source names were kept get them once.
Invented data."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.organizations.public import master_id
from tests.integration.conftest import PLATFORM, MigratedDatabase, platform_admin
from tests.integration.test_dataset_publish import _source


def _names(db_url: str) -> dict[str, str]:
    db = Database(db_url)
    try:
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        with db.transaction(TenantContext(organization_id=org)) as session:
            return dict(
                session.execute(
                    text("""SELECT d.source_id, e.value #>> '{}' FROM dataset_ids d
                            JOIN question_extras e ON e.master_id = d.target_id
                            WHERE d.kind = 'QUESTION' AND e.key = 'src.name'""")
                ).all()
            )
    finally:
        db.dispose()


def test_loaded_questions_get_their_source_name_once_and_kept_names_stay(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "tiny.sqlite"
    _source(path)  # an older file: no source names, so the load keeps none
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
    load = ["load-dataset", "--source", str(path), "--pictures", str(tmp_path), "--batch", "1"]
    assert cli.main([*load, "--json"]) == 0
    assert _names(isolated_database.app_url) == {}

    # The newer file names the sources; question c's source has no name.
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            ALTER TABLE questions ADD COLUMN source_id;
            CREATE TABLE sources (source_id, name);
            INSERT INTO sources VALUES (1, 'Invented Modules'), (2, 'Invented Tests'), (3, '');
            UPDATE questions SET source_id = 1 WHERE question_id = 'a';
            UPDATE questions SET source_id = 2 WHERE question_id = 'b';
            UPDATE questions SET source_id = 3 WHERE question_id = 'c';
        """)
        db.commit()
    capsys.readouterr()

    assert cli.main(["dataset-source-names", "--source", str(path), "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == {"named": 2, "no_source": 1}
    assert _names(isolated_database.app_url) == {}  # a dry run writes nothing

    assert cli.main(["dataset-source-names", "--source", str(path)]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == {"named": 2, "no_source": 1}
    assert _names(isolated_database.app_url) == {"a": "Invented Modules", "b": "Invented Tests"}

    # Run again after a name changed in the file: the note already there stays.
    with closing(sqlite3.connect(path)) as db:
        db.execute("UPDATE sources SET name = 'Renamed' WHERE source_id = 1")
        db.commit()
    assert cli.main(["dataset-source-names", "--source", str(path)]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == {
        "already_named": 2,
        "no_source": 1,
    }
    assert _names(isolated_database.app_url)["a"] == "Invented Modules"
