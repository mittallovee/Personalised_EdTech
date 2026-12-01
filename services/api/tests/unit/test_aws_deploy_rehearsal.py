"""K-19: deploy.sh rehearses new migrations before anything live changes (ADR-0026).

The rehearsal (tests/integration/test_migration_rehearsal.py) only protects the live database if
deploy.sh runs it before ``up``, which is what migrates the live database. And PostgreSQL copies a
database only while nobody is connected, so every service that connects as the app must be paused.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
DEPLOY = (ROOT / "infra" / "aws" / "deploy.sh").read_text(encoding="utf-8")


def _position(pattern: str) -> int:
    found = re.search(pattern, DEPLOY)
    assert found, f"deploy.sh no longer has: {pattern}"
    return found.start()


def test_the_rehearsal_runs_before_the_live_database_is_migrated() -> None:
    build = _position(r'"\$\{compose\[@\]\}" build\n')
    check = _position(r"qbank rehearse-migrations --check")
    pause = _position(r'"\$\{compose\[@\]\}" stop ')
    rehearse = _position(r"qbank rehearse-migrations;")
    up = _position(r'"\$\{compose\[@\]\}" up -d')
    # The new code is built first, so the rehearsal runs the NEW migrations.
    assert build < check < pause < rehearse < up


def test_a_failed_rehearsal_stops_the_deploy_and_restarts_the_old_version() -> None:
    failed = DEPLOY[_position(r"if ! .*qbank rehearse-migrations;") :]
    branch = failed[: failed.index("fi\n")]
    assert "start api worker ingest-worker" in branch and "exit 1" in branch


def test_every_service_that_connects_as_the_app_is_paused_for_the_copy() -> None:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    connected = {
        name
        for name, service in compose["services"].items()
        if "DATABASE_URL" in (service.get("environment") or {})
    }
    assert connected, "compose.yaml no longer names DATABASE_URL"
    stop = re.search(r'"\$\{compose\[@\]\}" stop ([a-z -]+)\n', DEPLOY)
    assert stop, "deploy.sh no longer pauses the app"
    paused = set(stop[1].split())
    assert connected == paused, f"pause exactly the services that connect: {sorted(connected)}"
