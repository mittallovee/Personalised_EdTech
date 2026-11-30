"""M7: ``infra/db/ensure-app-role.sh`` works against a managed database (RDS) on every run.

A managed database's admin is not a superuser, and PostgreSQL then refuses even
``ALTER ROLE ... NOSUPERUSER`` / ``NOBYPASSRLS``. The first deploy passed (the roles were created)
and every later deploy failed. The script is run here as a non-superuser admin, twice, against
role names made up for the test (the real runtime roles are left alone).
"""

import os
import subprocess
import uuid
from pathlib import Path

import pytest
from psycopg import sql
from sqlalchemy.engine import make_url

from tests.integration.conftest import ADMIN_URL, _admin_connection

SCRIPT = Path(__file__).resolve().parents[4] / "infra" / "db" / "ensure-app-role.sh"


def run_script(
    script: Path, user: str, password: str, database: str
) -> subprocess.CompletedProcess[str]:
    url = make_url(ADMIN_URL)
    env = {
        **os.environ,
        "PGHOST": str(url.host),
        "PGPORT": str(url.port or 5432),
        "PGUSER": user,
        "PGPASSWORD": password,
        "PGDATABASE": database,
        "APP_DB_PASSWORD": "a",
        "WORKER_DB_PASSWORD": "b",
        "INGEST_DB_PASSWORD": "c",
    }
    return subprocess.run(  # noqa: S603
        ["sh", str(script)],  # noqa: S607
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def managed(tmp_path: Path) -> tuple[Path, str, str, str, str]:
    """A database owned by a non-superuser admin, and the script with made-up role names."""
    tag = uuid.uuid4().hex[:8]
    admin, database, password = f"adm_{tag}", f"db_{tag}", "pw-" + tag
    names = {"qbank_app": f"app_{tag}", "qbank_worker": f"wrk_{tag}", "qbank_ingest": f"ing_{tag}"}
    text = SCRIPT.read_text(encoding="utf-8")
    for real, fake in names.items():
        text = text.replace(real, fake)
    copy = tmp_path / "ensure.sh"
    copy.write_text(text, encoding="utf-8")
    conn = _admin_connection()
    conn.execute(
        sql.SQL("CREATE ROLE {} LOGIN CREATEROLE CREATEDB PASSWORD {}").format(
            sql.Identifier(admin), sql.Literal(password)
        )
    )
    conn.execute(
        sql.SQL("CREATE DATABASE {} OWNER {}").format(
            sql.Identifier(database), sql.Identifier(admin)
        )
    )
    yield copy, admin, password, database, tag
    conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(database)))
    for fake in names.values():
        conn.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(fake)))
    conn.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(admin)))
    conn.close()


def test_a_non_superuser_admin_can_run_it_again_and_again(
    managed: tuple[Path, str, str, str, str],
) -> None:
    script, admin, password, database, _tag = managed
    for attempt in (1, 2, 3):
        done = run_script(script, admin, password, database)
        assert done.returncode == 0, f"run {attempt}: {done.stderr}"
        assert "roles ready" in done.stdout


def test_a_loosened_runtime_role_is_reported_when_the_admin_cannot_fix_it(
    managed: tuple[Path, str, str, str, str],
) -> None:
    script, admin, password, database, tag = managed
    assert run_script(script, admin, password, database).returncode == 0
    conn = _admin_connection()
    conn.execute(sql.SQL("ALTER ROLE {} BYPASSRLS").format(sql.Identifier(f"app_{tag}")))
    conn.close()
    done = run_script(script, admin, password, database)
    assert done.returncode != 0 and "elevated attributes" in done.stderr


def test_a_superuser_puts_a_loosened_role_right() -> None:
    """The local-PC case (the admin is a superuser): an existing role is tightened again."""
    tag = uuid.uuid4().hex[:8]
    conn = _admin_connection()
    names = (f"app_{tag}", f"wrk_{tag}", f"ing_{tag}")
    text = SCRIPT.read_text(encoding="utf-8")
    for real, fake in zip(("qbank_app", "qbank_worker", "qbank_ingest"), names, strict=True):
        text = text.replace(real, fake)
    script = Path(os.environ.get("TMPDIR", "/tmp")) / f"ensure-{tag}.sh"  # noqa: S108
    script.write_text(text, encoding="utf-8")
    admin_user = str(make_url(ADMIN_URL).username)
    admin_password = make_url(ADMIN_URL).password or ""
    try:
        assert run_script(script, admin_user, admin_password, "postgres").returncode == 0
        conn.execute(sql.SQL("ALTER ROLE {} BYPASSRLS").format(sql.Identifier(names[0])))
        assert run_script(script, admin_user, admin_password, "postgres").returncode == 0
        row = conn.execute(
            "SELECT rolbypassrls FROM pg_roles WHERE rolname = %s", (names[0],)
        ).fetchone()
        assert row == (False,)
    finally:
        for name in names:
            conn.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(name)))
        script.unlink(missing_ok=True)
        conn.close()
