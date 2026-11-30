"""K-13: the CloudWatch metric filters in ``infra/aws/service_targets.tf`` must match the log lines
the application really writes.

The alarms count JSON log lines by their fields (``event``, ``status``, ``duration_ms``). If a field
or event is renamed in the code, the filter silently stops matching and the alarm never fires. These
tests read the patterns from the Terraform file, evaluate them (the small subset of CloudWatch's
filter syntax that file uses) against lines produced by the real logging set-up, and fail on drift.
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
TERRAFORM = ROOT / "infra" / "aws" / "service_targets.tf"
JOBS = ROOT / "services" / "api" / "src" / "qbank" / "core" / "jobs.py"

_CLAUSE = re.compile(r'^\$\.(\w+)\s*(=|!=|>=|<=|>|<)\s*("[^"]*"|-?\d+(?:\.\d+)?)$')


def patterns() -> dict[str, str]:
    """The ``log_metrics`` map: metric name -> filter pattern (HCL's ``\\"`` unescaped)."""
    block = re.search(r"log_metrics = \{(.*?)\n  \}", TERRAFORM.read_text(), re.DOTALL)
    assert block, "log_metrics not found in service_targets.tf"
    found = re.findall(r'(\w+)\s*=\s*"((?:[^"\\]|\\.)*)"', block.group(1))
    return {name: text.replace('\\"', '"') for name, text in found}


def matches(pattern: str, line: dict[str, Any]) -> bool:
    """Evaluate ``{ $.a = "x" && $.b >= 5 }`` (all ``&&`` or all ``||``) against one JSON line."""
    body = pattern.strip()
    assert body.startswith("{") and body.endswith("}"), pattern
    body = body[1:-1].strip()
    joiner = "||" if "||" in body else "&&"
    assert not ("||" in body and "&&" in body), "mixed && and || is not supported here"
    results = []
    for clause in (part.strip() for part in body.split(joiner)):
        parsed = _CLAUSE.match(clause)
        assert parsed, f"unsupported clause {clause!r}"
        field, op, raw = parsed.groups()
        expected: Any = raw[1:-1] if raw.startswith('"') else float(raw)
        if field not in line:
            results.append(False)
            continue
        actual = line[field]
        if isinstance(expected, float) and not isinstance(actual, int | float):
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


def lines(stream: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(text) for text in stream.getvalue().splitlines()]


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


def test_the_file_defines_the_metrics_the_alarms_use() -> None:
    assert set(patterns()) == {
        "ApiRequests",
        "ApiServerErrors",
        "ApiSlowRequests",
        "BackgroundFailures",
    }


def test_request_lines_are_counted_and_only_server_errors_are_errors(
    client: TestClient, stream: io.StringIO
) -> None:
    client.get("/fine")
    client.get("/no/such/route")  # 404: a client error, not ours
    client.get("/crash")

    found = patterns()
    written = lines(stream)
    assert sum(matches(found["ApiRequests"], line) for line in written) == 3
    assert sum(matches(found["ApiServerErrors"], line) for line in written) == 1
    assert sum(matches(found["ApiSlowRequests"], line) for line in written) == 0


def test_a_request_slower_than_two_seconds_is_counted_as_slow(
    client: TestClient, stream: io.StringIO
) -> None:
    client.get("/slow")

    (slow,) = [line for line in lines(stream) if matches(patterns()["ApiSlowRequests"], line)]
    assert slow["duration_ms"] > 2000


def test_a_passing_health_check_is_not_counted(stream: io.StringIO) -> None:
    app = FastAPI()
    install_request_logging(app)
    app.get("/health/ready")(lambda: {"status": "ok"})
    TestClient(app).get("/health/ready")

    assert not any(matches(patterns()["ApiRequests"], line) for line in lines(stream))


@pytest.mark.parametrize("event", ["job_failed", "worker_poll_failed"])
def test_background_failures_match_the_events_the_worker_writes(
    stream: io.StringIO, event: str
) -> None:
    # The worker must still write this event (a rename would silence the alarm)...
    assert f'"{event}"' in JOBS.read_text()
    # ...and a line with it, written through the real logging set-up, is counted.
    structlog.get_logger("qbank.jobs").warning(event, job_type="demo", attempt=3)

    assert [matches(patterns()["BackgroundFailures"], line) for line in lines(stream)] == [True]


def test_other_worker_lines_are_not_background_failures(stream: io.StringIO) -> None:
    log = structlog.get_logger("qbank.jobs")
    log.warning("job_retry_scheduled", job_type="demo", attempt=1)
    log.info("job_succeeded", job_type="demo", attempt=1)

    assert not any(matches(patterns()["BackgroundFailures"], line) for line in lines(stream))
