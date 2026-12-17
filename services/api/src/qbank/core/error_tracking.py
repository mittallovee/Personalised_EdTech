"""Error tracking: unhandled errors reach a Sentry-compatible service, with no personal data (K-06).

Off unless ``SENTRY_DSN`` is set (so tests, a PC and a fresh deployment send nothing anywhere). When
on, it is deliberately narrow, following the rules of ADR-0019 (what is never logged):

- Only **unhandled exceptions** are reported: not log lines, not breadcrumbs, no performance traces
  (those are the job of the logs and OpenTelemetry).
- **No personal data**: no request headers, cookies, query string or body, no user, no local
  variables, no source lines, no IP address. The exception's **message is removed**, because a
  message can contain a question, a name or an email; its type and stack trace (file names, line
  numbers, function names) stay. Find the full story in the log by the ``request_id`` (shown to the
  user in the error response).
- The DSN is a secret: it is never logged.

``scrub`` is the single place that decides what leaves; it is tested with bait values.
"""

from typing import Any

import structlog

from qbank.core.config import Settings

log = structlog.get_logger("qbank.errors")

_REMOVED = "(message removed; look up the request id in the log)"
# The only event fields allowed out; every other field is dropped (see ``scrub``).
_KEEP = {
    "event_id",
    "timestamp",
    "platform",
    "level",
    "exception",
    "environment",
    "release",
    "sdk",
    "modules",
}


def scrub(event: Any, _hint: dict[str, Any]) -> Any:
    """What an error event may carry out: its type and stack, nothing about the request."""
    clean = {key: value for key, value in event.items() if key in _KEEP}
    values = (clean.get("exception") or {}).get("values") or []
    for value in values:
        value["value"] = _REMOVED
        for frame in (value.get("stacktrace") or {}).get("frames") or []:
            frame.pop("vars", None)
            for key in ("pre_context", "context_line", "post_context"):  # source lines
                frame.pop(key, None)
    return clean


def setup_error_tracking(settings: Settings, service: str) -> bool:
    """Start error tracking if a DSN is configured. Returns whether it is on."""
    if settings.sentry_dsn is None:
        return False
    import os

    # The SDK would otherwise print setup advice into the logs.
    os.environ.setdefault("SENTRY_AGENT_HINTS", "0")
    import sentry_sdk  # only imported when used
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=settings.sentry_dsn.get_secret_value(),
        environment=settings.app_env.value,
        # Every automatically collected category is switched off: no user, cookies, headers,
        # query strings, bodies, database data, queue data, local variables or source lines.
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "url_query_params": {"mode": "off"},
            "database_query_data": False,
            "queues": False,
            "stack_frame_variables": False,
            "frame_context_lines": 0,
        },
        traces_sample_rate=0.0,  # no performance data; profiling is off unless asked for (SDK 3)
        max_breadcrumbs=0,
        server_name="",
        # Our logs already hold what is useful; sending them here too would risk personal data.
        integrations=[LoggingIntegration(level=None, event_level=None)],
        before_send=scrub,
    )
    sentry_sdk.set_tag("service", service)
    log.info("error_tracking_on", service=service)  # never the DSN
    return True
