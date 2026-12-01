"""K-13: the CloudWatch log filters in ``infra/aws/app-alarms.tf`` must match the log lines the
application really writes.

The alarms count JSON log lines by their fields (``level``, ``event``, ``status``, ``duration_ms``).
If a field or an event is renamed in the code, a filter silently stops matching and its alarm never
fires. These tests read the patterns from the Terraform file, evaluate them (the small part of
CloudWatch's filter syntax that file uses) against lines produced by the real logging set-up, and
fail on drift.
"""

import io
import json
import logging
import re
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient

from qbank.core.logging import configure_logging, install_request_logging

ROOT = Path(__file__).resolve().parents[4]
TERRAFORM = ROOT / "infra" / "aws" / "app-alarms.tf"
JOBS = ROOT / "services" / "api" / "src" / "qbank" / "core" / "jobs.py"

_FILTER = re.compile(
    r'resource "aws_cloudwatch_log_metric_filter" "\w+" \{.*?pattern\s*=\s*"((?:[^"\\]|\\.)*)"'
    r'.*?metric_transformation \{.*?name\s*=\s*"(\w+)"',
    re.DOTALL,
)
_CLAUSE = re.compile(r'^\$\.(\w+)\s*(=|!=|>=|<=|>|<)\s*("[^"]*"|-?\d+(?:\.\d+)?)$')


def patterns() -> dict[str, str]:
    """Metric name -> filter pattern, for every log filter in app-alarms.tf."""
    found = _FILTER.findall(TERRAFORM.read_text(encoding="utf-8"))
    return {metric: text.replace('\\"', '"') for text, metric in found}


def matches(pattern: str, line: dict[str, Any]) -> bool:
    """Evaluate ``{ ($.a = "x") && ($.b >= 5) }`` (all ``&&`` or all ``||``) on one JSON line."""
    body = pattern.strip()
    assert body.startswith("{") and body.endswith("}"), pattern
    body = body[1:-1].strip()
    assert not ("||" in body and "&&" in body), "mixed && and || is not supported here"
    joiner = "||" if "||" in body else "&&"
    results = []
    for raw_clause in body.split(joiner):
        clause = raw_clause.strip()
        if clause.startswith("(") and clause.endswith(")"):
            clause = clause[1:-1].strip()
        parsed = _CLAUSE.match(clause)
        assert parsed, f"unsupported clause {clause!r}"
        field, op, raw = parsed.groups()
        expected: Any = raw[1:-1] if raw.startswith('"') else float(raw)
        actual = line.get(field)
        if actual is None or (isinstance(expected, float) and not isinstance(actual, int | float)):
            results.append(False)
            continue
        results.append(
            {
                "=": actual == expected,
                "!=": actual != expected,
                ">=": actual >= expected,
                "<=": actual <= expected,
                ">": actual > expected,
                "<": actual < expected,
            }[op]
        )
    return any(results) if joiner == "||" else all(results)


@pytest.fixture
def stream() -> Iterator[io.StringIO]:
    out = io.StringIO()
    configure_logging("INFO", service="api", environment="test", stream=out)
    yield out
    root = logging.getLogger()
    root.handlers = [h for h in root.handlers if h.get_name() != "qbank-json"]


def counted(stream: io.StringIO, metric: str) -> int:
    pattern = patterns()[metric]
    return sum(matches(pattern, json.loads(text)) for text in stream.getvalue().splitlines())


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    install_request_logging(app)

    @app.get("/fine")
    def fine() -> dict[str, str]:
        return {"ok": "yes"}

    @app.get("/slow")
    def slow() -> dict[str, str]:
        time.sleep(2.1)
        return {"ok": "slowly"}

    @app.get("/crash")
    def crash() -> None:
        raise RuntimeError("bug")

    return TestClient(app, raise_server_exceptions=False)


def test_the_file_has_the_filters_the_alarms_use() -> None:
    assert set(patterns()) == {"AppErrors", "Http5xx", "SlowRequests", "JobsFailed"}


def test_good_and_client_error_requests_raise_nothing(
    client: TestClient, stream: io.StringIO
) -> None:
    client.get("/fine")
    client.get("/no/such/route")  # 404: the caller's mistake, not ours
    for metric in patterns():
        assert counted(stream, metric) == 0, metric


def test_a_server_error_is_counted_as_a_failed_request_and_an_error(
    client: TestClient, stream: io.StringIO
) -> None:
    client.get("/crash")
    assert counted(stream, "Http5xx") == 1
    assert counted(stream, "AppErrors") >= 1
    assert counted(stream, "SlowRequests") == 0


def test_a_request_slower_than_two_seconds_is_counted_as_slow(
    client: TestClient, stream: io.StringIO
) -> None:
    client.get("/slow")
    assert counted(stream, "SlowRequests") == 1
    assert counted(stream, "AppErrors") == 0  # why the slow alarm is needed


def test_a_job_that_failed_for_good_is_counted(stream: io.StringIO) -> None:
    # The worker must still write this event, at warning level (a rename would silence the alarm)...
    assert re.search(r'log\.warning\(\s*"job_failed"', JOBS.read_text(encoding="utf-8"))
    # ...and such a line is counted by the job alarm, not by the error alarm.
    structlog.get_logger("qbank.jobs").warning("job_failed", job_type="demo", attempt=3)
    assert counted(stream, "JobsFailed") == 1
    assert counted(stream, "AppErrors") == 0


def test_a_retry_is_not_a_failed_job(stream: io.StringIO) -> None:
    log = structlog.get_logger("qbank.jobs")
    log.warning("job_retry_scheduled", job_type="demo", attempt=1)
    log.info("job_succeeded", job_type="demo", attempt=1)
    assert counted(stream, "JobsFailed") == 0


def test_a_worker_that_cannot_reach_the_database_is_an_error(stream: io.StringIO) -> None:
    assert '"worker_poll_failed"' in JOBS.read_text(encoding="utf-8")
    try:
        raise ConnectionError("database unavailable")
    except ConnectionError:
        structlog.get_logger("qbank.jobs").exception("worker_poll_failed", failures=3)
    assert counted(stream, "AppErrors") == 1
