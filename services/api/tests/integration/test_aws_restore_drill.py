"""M7 7e: the AWS server's restore drill (infra/aws/restore-drill.sh) tells the truth.

The drill compares a restored copy with the live database and bucket. A drill that can pass when the
copy is wrong is worse than none, so these tests check it passes on a good restore, fails on drift,
and fails on a lost row-level-security policy even when drift is allowed. The restic and S3 parts
need R2 and AWS and are exercised on the server; here the dump and a folder stand in for them.
"""

import os
import secrets
import shutil
import stat
import subprocess
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from sqlalchemy.engine import make_url

from tests.integration.conftest import ADMIN_URL, MigratedDatabase, drop_database

ROOT = Path(__file__).resolve().parents[4]
DRILL = ROOT / "infra" / "aws" / "restore-drill.sh"
BACKUP_DB = ROOT / "infra" / "scripts" / "backup-db.sh"
RESTORE_DB = ROOT / "infra" / "scripts" / "restore-db.sh"

FAKE_AWS = """#!/bin/bash
# stands in for `aws --region R s3 ls s3://B --recursive`: "date time size key" per file
shift 2
cd "$FAKE_BUCKET_DIR" && find . -type f -printf '2026-01-01 00:00:00 %s %P\\n'
"""


def _tools_available() -> bool:
    if os.environ.get("PG_DOCKER_IMAGE"):
        return shutil.which("docker") is not None
    return shutil.which("pg_dump") is not None and shutil.which("pg_restore") is not None


@pytest.fixture(autouse=True)
def _need_client_tools() -> None:
    if not _tools_available():
        pytest.fail("The drill test needs pg_dump/pg_restore, or Docker with PG_DOCKER_IMAGE.")


def _pg_env() -> dict[str, str]:
    admin = make_url(ADMIN_URL)
    return {
        **os.environ,
        "PGHOST": admin.host or "localhost",
        "PGPORT": str(admin.port or 5432),
        "PGUSER": str(admin.username),
        "PGPASSWORD": str(admin.password),
        "PGSSLMODE": "disable",
        "PG_DOCKER_IMAGE": os.environ.get("PG_DOCKER_IMAGE", ""),
    }


class World:
    def __init__(self, tmp: Path, live: str, dump: Path) -> None:
        self.tmp, self.live, self.dump = tmp, live, dump
        self.bucket = tmp / "bucket"
        self.backup_files = tmp / "backup-files"
        for folder in (self.bucket, self.backup_files):
            (folder / "org" / "a" / "image").mkdir(parents=True)
            (folder / "org" / "a" / "image" / "one").write_bytes(b"hello")
        (tmp / "bin").mkdir()
        fake = tmp / "bin" / "aws"
        fake.write_text(FAKE_AWS)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        (tmp / "settings").write_text("REGION=us-east-1\nBUCKET=fake\nDB_HOST=db\n")
        self.use_live(live)

    def use_live(self, name: str) -> None:
        admin = make_url(ADMIN_URL)
        (self.tmp / "env").write_text(
            f"POSTGRES_USER={admin.username}\nPOSTGRES_PASSWORD='{admin.password}'\nPOSTGRES_DB={name}\n"
        )

    def drill(self, *extra: str) -> subprocess.CompletedProcess[str]:
        env = {
            **_pg_env(),
            "PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}",
            "FAKE_BUCKET_DIR": str(self.bucket),
            "QBANK_SETTINGS": str(self.tmp / "settings"),
            "QBANK_ENV": str(self.tmp / "env"),
            "QBANK_WORK": str(self.tmp / "work"),
        }
        env["PGHOST_OVERRIDE"] = (
            make_url(ADMIN_URL).host or "localhost"
        )  # DB_HOST is the RDS address
        return subprocess.run(  # noqa: S603 - our own script
            [  # noqa: S607
                "bash",
                str(DRILL),
                "--from-dump",
                str(self.dump),
                "--from-files",
                str(self.backup_files),
                *extra,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )


@pytest.fixture
def world(migrated_database: MigratedDatabase, tmp_path: Path) -> World:
    dump = tmp_path / "qbank.dump"
    done = subprocess.run(  # noqa: S603
        ["bash", str(BACKUP_DB), str(dump)],  # noqa: S607
        env={**_pg_env(), "PGDATABASE": migrated_database.name},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return World(tmp_path, migrated_database.name, dump)


def test_a_good_restore_passes(world: World) -> None:
    done = world.drill()
    assert done.returncode == 0, done.stdout + done.stderr
    assert "RESULT: PASS" in done.stdout and "identical to the live database" in done.stdout


def test_files_added_after_the_backup_fail_unless_drift_is_allowed(world: World) -> None:
    (world.bucket / "org" / "a" / "image" / "late").write_bytes(b"later")
    failed = world.drill()
    assert failed.returncode == 3 and "RESULT: FAIL" in failed.stderr
    allowed = world.drill("--allow-drift")
    assert allowed.returncode == 0 and "RESULT: PASS" in allowed.stdout


@pytest.fixture
def damaged_live(world: World) -> Iterator[str]:
    name = f"qbank_drill_live_{secrets.token_hex(4)}"
    done = subprocess.run(  # noqa: S603
        ["bash", str(RESTORE_DB), str(world.dump), name],  # noqa: S607
        env={**_pg_env(), "PGDATABASE": "postgres"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    admin = make_url(ADMIN_URL).set(drivername="postgresql", database=name)
    with psycopg.connect(admin.render_as_string(hide_password=False), autocommit=True) as conn:
        table, policy = conn.execute(
            "SELECT tablename, policyname FROM pg_policies LIMIT 1"
        ).fetchone() or ("", "")
        conn.execute(f'DROP POLICY "{policy}" ON "{table}"')
    yield name
    drop_database(name)


def test_a_lost_protection_always_fails_even_when_drift_is_allowed(
    world: World, damaged_live: str
) -> None:
    world.use_live(damaged_live)
    done = world.drill("--allow-drift")
    assert done.returncode == 3, done.stdout + done.stderr
    assert "row-level security flags or policies differ" in done.stderr


def test_the_drill_leaves_no_copy_behind(world: World) -> None:
    assert world.drill().returncode == 0
    admin = make_url(ADMIN_URL).set(drivername="postgresql")
    with psycopg.connect(admin.render_as_string(hide_password=False)) as conn:
        left = conn.execute(
            "SELECT datname FROM pg_database WHERE datname LIKE 'drill\\_%'"
        ).fetchall()
    assert left == []
    assert list((world.tmp / "work").glob("drill-*")) == []
