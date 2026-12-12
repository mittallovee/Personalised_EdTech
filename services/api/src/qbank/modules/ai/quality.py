"""Is the AI actually helping? Counts of what happened to each operation's runs (H-16, M8 §6.4).

Read-only and computed when asked, from what is already recorded: the runs (model, prompt,
outcome, whether a suggestion was applied), their provider calls (time and cost) and the question
revisions. Counts and shares only; never any question text.

Two different measures, because the AI actions differ:
- **applied**: for the operations that suggest and wait (solve, verify, translate), how many of the
  runs that offered a change were applied by a person.
- **kept as is**: for the fields the AI wrote (tagging fills its labels at once; an applied solve
  writes the answer and the solution), how many were still unchanged in the revision that was
  **first sent for review** afterwards. A "100% accepted" figure for tagging would mean nothing;
  what survives human editing does.

Bounded on purpose (a date range of at most 180 days, at most 5,000 runs), so it needs no
background job. If it ever gets slow the answer is a nightly summary table, not a bigger request.
"""

import statistics
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import and_, select, text
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import ValidationFailed
from qbank.core.permissions import Action, require
from qbank.modules.ai.models import AiRun, AiRunAttempt
from qbank.modules.ai.names import Operation

INDIA = ZoneInfo("Asia/Kolkata")
MIN_RUNS = 20  # below this a share means nothing: the row says "too few to judge"
MAX_DAYS = 180
MAX_RUNS = 5000
# What the tagging operation may write into the labels (the same list the apply step uses).
TAGGED_LABELS = ("chapter_id", "topic_id", "primary_concept_id", "difficulty", "bloom_level")
# The operations whose suggestion waits for a person to apply it.
WAITS_FOR_A_PERSON = frozenset({Operation.SOLVE, Operation.VERIFY, Operation.TRANSLATE})


@dataclass(slots=True)
class Group:
    operation: str
    model: str | None
    prompt_version_id: UUID | None
    prompt_source: str
    prompt_hash: str
    runs: int = 0
    succeeded: int = 0
    failed: int = 0
    offered: int = 0  # succeeded runs that suggested a change
    applied: int = 0
    fields_checked: int = 0
    fields_kept: int = 0
    costs: list[Decimal] = field(default_factory=list)
    millis: list[int] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class Row:
    operation: str
    model: str | None
    prompt_name: str | None
    prompt_version: int | None
    prompt_source: str
    runs: int
    succeeded: int
    failed: int
    success_percent: int | None
    offered: int
    applied: int
    applied_percent: int | None
    fields_checked: int
    fields_kept: int
    kept_percent: int | None
    median_cost_usd: Decimal | None
    median_seconds: Decimal | None
    too_few: bool


@dataclass(frozen=True, slots=True)
class Report:
    start: date
    end: date
    rows: list[Row]
    test_runs: int
    cancelled_runs: int
    unfinished_runs: int
    truncated: bool


def percent(part: int, whole: int) -> int | None:
    """A whole-number percentage, rounded half up; None when there is nothing to divide by."""
    return None if whole <= 0 else (200 * part + whole) // (2 * whole)


def window(start: date, end: date) -> tuple[datetime, datetime]:
    """The first moment of ``start`` to the first moment after ``end``, in India time."""
    first = datetime(start.year, start.month, start.day, tzinfo=INDIA)
    after = datetime(end.year, end.month, end.day, tzinfo=INDIA) + timedelta(days=1)
    return first.astimezone(UTC), after.astimezone(UTC)


def check_range(start: date, end: date) -> None:
    if end < start:
        raise ValidationFailed("The end date is before the start date.", code="AI_QUALITY_RANGE")
    if (end - start).days + 1 > MAX_DAYS:
        raise ValidationFailed(
            f"Choose a range of at most {MAX_DAYS} days.", code="AI_QUALITY_RANGE"
        )


def _offers_a_change(operation: str, output: Any) -> bool:
    """Did a succeeded run suggest something to apply? A verify with nothing to correct did not."""
    if not isinstance(output, dict):
        return False
    if operation == Operation.VERIFY.value:
        return "corrected_content" in output
    return True


def kept_fields(operation: str, output: Any, submitted: dict[str, Any]) -> tuple[int, int]:
    """(fields the AI wrote that were checked, of those how many are unchanged), against what was
    first sent for review. ``submitted`` has ``metadata``, ``answer`` and ``solution``."""
    if not isinstance(output, dict):
        return 0, 0
    if operation == Operation.TAG.value:
        meta = submitted.get("metadata")
        meta = meta if isinstance(meta, dict) else {}
        written = [key for key in TAGGED_LABELS if key in output]
        return len(written), sum(1 for key in written if output[key] == meta.get(key))
    if operation == Operation.SOLVE.value:
        written = [key for key in ("answer", "solution") if key in output]
        return len(written), sum(1 for key in written if output[key] == submitted.get(key))
    return 0, 0


def _first_submitted(session: Session, run_ids: list[UUID]) -> dict[UUID, dict[str, Any]]:
    """For applied tag and solve runs: the content (labels, answer, solution only) of the revision
    first sent for review after the one the run read. A run whose question was never sent in has no
    entry."""
    if not run_ids:
        return {}
    rows = session.execute(
        text(
            "SELECT r.id AS run_id, rev.content -> 'metadata' AS metadata,"
            " rev.content -> 'answer' AS answer, rev.content -> 'solution' AS solution"
            " FROM ai_runs r"
            " JOIN question_revisions base ON base.id = r.question_revision_id"
            " JOIN LATERAL (SELECT d.revision_id FROM review_decisions d"
            "   WHERE d.version_id = base.version_id AND d.step = 'SUBMIT'"
            "   ORDER BY d.flow_revision ASC LIMIT 1) first_sent ON true"
            " JOIN question_revisions rev ON rev.id = first_sent.revision_id"
            " WHERE r.id = ANY(:ids)"
        ),
        {"ids": run_ids},
    ).all()
    return {
        row.run_id: {"metadata": row.metadata, "answer": row.answer, "solution": row.solution}
        for row in rows
    }


def _prompt_names(session: Session, version_ids: set[UUID]) -> dict[UUID, tuple[str, int]]:
    if not version_ids:
        return {}
    rows = session.execute(
        text(
            "SELECT v.id, v.version_no, t.name FROM prompt_versions v"
            " JOIN prompt_templates t ON t.id = v.template_id WHERE v.id = ANY(:ids)"
        ),
        {"ids": list(version_ids)},
    ).all()
    return {row.id: (row.name, row.version_no) for row in rows}


def _median(values: list[Decimal]) -> Decimal | None:
    return statistics.median(values) if values else None


def report(
    session: Session,
    principal: Principal,
    *,
    start: date,
    end: date,
    operation: Operation | None,
) -> Report:
    """The quality table for a date range (India time), for the Owner and admins."""
    require(principal, Action.MANAGE_AI_SETTINGS)
    check_range(start, end)
    first, after = window(start, end)
    in_window = and_(AiRun.started_at >= first, AiRun.started_at < after)
    if operation is not None:
        in_window = and_(in_window, AiRun.operation == operation.value)

    # What is left out, counted so nobody wonders where those runs went.
    leftovers = session.execute(select(AiRun.is_test, AiRun.status).where(in_window)).all()
    tests = sum(1 for is_test, _ in leftovers if is_test)
    cancelled = sum(1 for is_test, status in leftovers if not is_test and status == "CANCELLED")
    unfinished = sum(
        1
        for is_test, status in leftovers
        if not is_test and status not in (*_FINISHED, "CANCELLED")
    )

    runs = session.execute(
        select(
            AiRun.id,
            AiRun.operation,
            AiRun.status,
            AiRun.apply_status,
            AiRun.answered_by,
            AiRun.prompt_version_id,
            AiRun.prompt_source,
            AiRun.prompt_hash,
            AiRun.result["output"].label("output"),
        )
        .where(in_window, AiRun.is_test.is_(False), AiRun.status.in_(_FINISHED))
        .order_by(AiRun.started_at.desc())
        .limit(MAX_RUNS + 1)
    ).all()
    truncated = len(runs) > MAX_RUNS
    runs = runs[:MAX_RUNS]
    ids = [run.id for run in runs]

    attempts: dict[UUID, tuple[Decimal | None, int]] = {}
    if ids:
        for row in session.execute(
            select(
                AiRunAttempt.run_id,
                AiRunAttempt.cost_usd,
                AiRunAttempt.latency_ms,
            ).where(AiRunAttempt.run_id.in_(ids))
        ):
            cost, millis = attempts.get(row.run_id, (None, 0))
            if row.cost_usd is not None:
                cost = (cost or Decimal(0)) + row.cost_usd
            attempts[row.run_id] = (cost, millis + (row.latency_ms or 0))

    applied_checked = [
        run.id
        for run in runs
        if run.apply_status == "APPLIED"
        and run.operation in (Operation.TAG.value, Operation.SOLVE.value)
    ]
    submitted = _first_submitted(session, applied_checked)

    groups: dict[tuple[str, str | None, UUID | None, str, str], Group] = {}
    for run in runs:
        key = (run.operation, run.answered_by, run.prompt_version_id, run.prompt_source, "")
        if run.prompt_version_id is None:  # a one-off prompt exists only on its run
            key = (run.operation, run.answered_by, None, run.prompt_source, run.prompt_hash)
        group = groups.setdefault(
            key,
            Group(
                run.operation,
                run.answered_by,
                run.prompt_version_id,
                run.prompt_source,
                run.prompt_hash if run.prompt_version_id is None else "",
            ),
        )
        group.runs += 1
        if run.status == "SUCCEEDED":
            group.succeeded += 1
            if Operation(run.operation) in WAITS_FOR_A_PERSON and _offers_a_change(
                run.operation, run.output
            ):
                group.offered += 1
                group.applied += 1 if run.apply_status == "APPLIED" else 0
        else:
            group.failed += 1
        cost, millis = attempts.get(run.id, (None, 0))
        if cost is not None:
            group.costs.append(cost)
        if millis:
            group.millis.append(millis)
        if run.id in submitted:
            checked, kept = kept_fields(run.operation, run.output, submitted[run.id])
            group.fields_checked += checked
            group.fields_kept += kept

    names = _prompt_names(
        session, {g.prompt_version_id for g in groups.values() if g.prompt_version_id}
    )
    rows = [_row(group, names) for group in groups.values()]
    rows.sort(key=lambda row: (row.operation, -row.runs, row.model or ""))
    return Report(start, end, rows, tests, cancelled, unfinished, truncated)


_FINISHED = ("SUCCEEDED", "FAILED")


def _row(group: Group, names: dict[UUID, tuple[str, int]]) -> Row:
    name, version = (
        names.get(group.prompt_version_id, (None, None))
        if group.prompt_version_id
        else (None, None)
    )
    median_ms = statistics.median(group.millis) if group.millis else None
    return Row(
        operation=group.operation,
        model=group.model,
        prompt_name=name,
        prompt_version=version,
        prompt_source=group.prompt_source,
        runs=group.runs,
        succeeded=group.succeeded,
        failed=group.failed,
        success_percent=percent(group.succeeded, group.succeeded + group.failed),
        offered=group.offered,
        applied=group.applied,
        applied_percent=percent(group.applied, group.offered),
        fields_checked=group.fields_checked,
        fields_kept=group.fields_kept,
        kept_percent=percent(group.fields_kept, group.fields_checked),
        median_cost_usd=_median(group.costs),
        median_seconds=None
        if median_ms is None
        else (Decimal(str(median_ms)) / 1000).quantize(Decimal("0.1")),
        too_few=group.runs < MIN_RUNS,
    )
