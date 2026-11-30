"""K-07: an unsafe database migration is rejected in CI (squawk), and a safe one passes.

Squawk reads the SQL a migration prints (``alembic upgrade a:b --sql``) and stops statements that
lock or rewrite a big table while the app runs. These tests check that the project's rules
(``.squawk.toml``) reject each dangerous pattern, accept the safe ones and honour the ignore
comment, and that the lint script works on the real migrations. They need ``squawk`` on PATH (CI
installs it: ``npm install -g squawk-cli``).
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SERVICE = Path(__file__).resolve().parents[2]
SCRIPT = SERVICE.parents[1] / "infra" / "scripts" / "lint-migrations.sh"
CONFIG = SERVICE / ".squawk.toml"


@pytest.fixture(autouse=True)
def _need_squawk() -> None:
    if shutil.which("squawk") is None:
        pytest.fail("These tests need squawk on PATH (npm install -g squawk-cli).")


def squawk(sql: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "m.sql"
    path.write_text(f"BEGIN;\n{sql}\nCOMMIT;\n", encoding="utf-8")
    return subprocess.run(  # noqa: S603 - our own tool, with a file this test wrote
        ["squawk", "--config", str(CONFIG), str(path)],  # noqa: S607
        capture_output=True,
        text=True,
        env={**os.environ, "NO_COLOR": "1"},
        check=False,
    )


@pytest.mark.parametrize(
    ("sql", "rule"),
    [
        ("ALTER TABLE questions ADD COLUMN flag boolean NOT NULL;", "adding-required-field"),
        ("CREATE INDEX questions_flag ON questions (flag);", "require-concurrent-index-creation"),
        ("ALTER TABLE questions ALTER COLUMN code TYPE text;", "changing-column-type"),
        ("ALTER TABLE questions RENAME COLUMN code TO short_code;", "renaming-column"),
        ("ALTER TABLE questions DROP COLUMN flag;", "ban-drop-column"),
        ("DROP TABLE old_things;", "ban-drop-table"),
        (
            "ALTER TABLE questions ADD CONSTRAINT q_fk FOREIGN KEY (id) REFERENCES users (id);",
            "adding-foreign-key-constraint",
        ),
        ("ALTER TABLE questions ADD CONSTRAINT q_u UNIQUE (code);", "disallowed-unique-constraint"),
        (
            "ALTER TABLE questions ADD CONSTRAINT q_c CHECK (code <> '');",
            "constraint-missing-not-valid",
        ),
    ],
)
def test_each_dangerous_statement_is_rejected(sql: str, rule: str, tmp_path: Path) -> None:
    done = squawk(sql, tmp_path)
    assert done.returncode != 0, f"{sql} was not rejected"
    assert rule in done.stdout + done.stderr


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE things (id uuid PRIMARY KEY, name text NOT NULL, n int NOT NULL DEFAULT 1);\n"
        "CREATE INDEX things_by_name ON things (name);",
        "ALTER TABLE questions ADD COLUMN note text;",
        "ALTER TABLE questions ADD COLUMN n integer NOT NULL DEFAULT 0;",
        "ALTER TABLE things ENABLE ROW LEVEL SECURITY;",
        "GRANT SELECT ON things TO qbank_app;",
    ],
)
def test_ordinary_safe_changes_pass(sql: str, tmp_path: Path) -> None:
    done = squawk(sql, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_statement_that_is_safe_for_a_reason_squawk_cannot_see_can_be_allowed(
    tmp_path: Path,
) -> None:
    flagged = "ALTER TABLE questions ADD COLUMN flag boolean NOT NULL;"
    assert squawk(flagged, tmp_path).returncode != 0
    allowed = (
        "-- squawk-ignore adding-required-field -- the table was created empty in this migration\n"
        + flagged
    )
    assert squawk(allowed, tmp_path).returncode == 0


def _lint(baseline: str | None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "NO_COLOR": "1"}
    if baseline:
        env["SQUAWK_BASELINE"] = baseline
    return subprocess.run(  # noqa: S603 - our own script
        ["bash", str(SCRIPT)],  # noqa: S607
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
        check=False,
    )


def test_the_real_migrations_after_the_baseline_pass() -> None:
    done = _lint(None)
    assert done.returncode == 0, done.stdout + done.stderr


def test_the_script_rejects_real_migrations_that_predate_the_linter() -> None:
    """Migrations from before K-07 contain patterns the linter rejects: the script must say so."""
    done = _lint("0030")
    assert done.returncode != 0
    assert "Found" in done.stdout + done.stderr


def test_the_migrations_can_be_printed_as_sql_without_a_database() -> None:
    done = subprocess.run(
        ["uv", "run", "--quiet", "alembic", "upgrade", "0046:0047", "--sql"],  # noqa: S607
        cwd=SERVICE,
        capture_output=True,
        text=True,
        env={**os.environ, "MIGRATION_DATABASE_URL": "postgresql://offline/none"},
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert "CREATE TABLE golden_sets" in done.stdout
    assert done.stdout.lstrip().startswith("BEGIN;")
