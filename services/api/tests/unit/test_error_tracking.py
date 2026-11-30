"""K-06: error tracking sends unhandled errors, and nothing that identifies a person.

Off by default. When a DSN is set the events pass through ``scrub``; these tests give it bait values
(an email, a cookie, a question text in an exception message, a local variable) and fail if any
leaves, including through a real captured exception.
"""

from typing import Any

import pytest
import sentry_sdk
from sentry_sdk.transport import Transport

from qbank.core.config import AppEnv, Settings
from qbank.core.error_tracking import scrub, setup_error_tracking

DSN = "https://publickey@o0.ingest.example.invalid/1"
BAIT = (
    "anita@example.com",
    "session=abc123secret",
    "What is the momentum of a 5 kg block?",
    "hunter2-secret-value",
    "203.0.113.7",
)


def settings(**changes: object) -> Settings:
    return Settings(app_env=AppEnv.TEST, database_url="postgresql://unused", **changes)  # type: ignore[arg-type]


def bait_event() -> dict[str, Any]:
    return {
        "event_id": "e1",
        "timestamp": "2026-11-30T00:00:00Z",
        "platform": "python",
        "level": "error",
        "environment": "test",
        "request": {
            "url": "https://x/api/v1/questions?q=What is the momentum",
            "headers": {"Cookie": BAIT[1], "Authorization": "Bearer hunter2-secret-value"},
            "cookies": {"session": "abc123secret"},
            "query_string": "q=What is the momentum of a 5 kg block?",
            "data": {"stem": BAIT[2]},
            "env": {"REMOTE_ADDR": BAIT[4]},
        },
        "user": {"email": BAIT[0], "ip_address": BAIT[4]},
        "extra": {"question": BAIT[2]},
        "breadcrumbs": {"values": [{"message": BAIT[0]}]},
        "server_name": "ip-10-20-0-5",
        "exception": {
            "values": [
                {
                    "type": "ValueError",
                    "value": f"bad stem {BAIT[2]} for {BAIT[0]}",
                    "stacktrace": {
                        "frames": [
                            {
                                "filename": "qbank/modules/questions/service.py",
                                "lineno": 42,
                                "function": "save",
                                "vars": {"password": BAIT[3], "email": BAIT[0]},
                                "context_line": f'    stem = "{BAIT[2]}"',
                                "pre_context": [BAIT[0]],
                                "post_context": [BAIT[3]],
                            }
                        ]
                    },
                }
            ]
        },
    }


def test_nothing_that_could_identify_a_person_or_hold_content_leaves() -> None:
    sent = scrub(bait_event(), {})
    text = repr(sent)
    for bait in BAIT:
        assert bait not in text, f"{bait!r} would be sent"
    for field in ("request", "user", "extra", "breadcrumbs", "server_name"):
        assert field not in sent


def test_the_error_type_and_the_place_it_happened_are_kept() -> None:
    sent = scrub(bait_event(), {})
    (value,) = sent["exception"]["values"]
    assert value["type"] == "ValueError"
    (frame,) = value["stacktrace"]["frames"]
    assert (frame["filename"], frame["lineno"], frame["function"]) == (
        "qbank/modules/questions/service.py",
        42,
        "save",
    )
    assert "message removed" in value["value"]


def test_it_is_off_without_a_dsn() -> None:
    assert setup_error_tracking(settings(), "api") is False


class Capture(Transport):
    """Records what would have been sent, instead of sending it."""

    def __init__(self, options: dict[str, Any]) -> None:
        super().__init__(options)
        self.events: list[dict[str, Any]] = []

    def capture_envelope(self, envelope: Any) -> None:
        for item in envelope.items:
            if item.headers.get("type") == "event":
                self.events.append(item.payload.json)


def test_a_real_unhandled_error_is_reported_scrubbed(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = Capture({})
    real_init = sentry_sdk.init
    monkeypatch.setattr(
        sentry_sdk, "init", lambda **kwargs: real_init(**kwargs, transport=captured)
    )
    try:
        assert setup_error_tracking(settings(sentry_dsn=DSN), "api") is True
        secret_local = BAIT[3]  # noqa: F841  (a local variable that must not be sent)
        try:
            raise ValueError(f"bad input from {BAIT[0]}: {BAIT[2]}")
        except ValueError as error:
            sentry_sdk.capture_exception(error)
        sentry_sdk.flush()
    finally:
        real_init()  # switch tracking off again for the other tests
    assert len(captured.events) == 1
    text = repr(captured.events[0])
    for bait in BAIT:
        assert bait not in text, f"{bait!r} was sent"
    assert captured.events[0]["exception"]["values"][0]["type"] == "ValueError"


def test_the_dsn_is_a_secret_and_never_shown() -> None:
    assert DSN not in repr(settings(sentry_dsn=DSN))
