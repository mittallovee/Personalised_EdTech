"""The AI quality table (M8 §6.4, H-16)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.ai import quality
from qbank.modules.ai.names import Operation
from qbank.modules.ai.schemas import QualityOut, QualityRowOut

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Only the Owner and admins (`PERMISSION_DENIED`)"},
    422: {"description": "The range is backwards or longer than 180 days (`AI_QUALITY_RANGE`)"},
}


def _cost(value: Decimal | None) -> str | None:
    return None if value is None else format(value.quantize(Decimal("0.000001")), "f")


@router.get(
    "/quality",
    summary="Is the AI helping? Outcomes by operation, model and prompt (H-16)",
    description="For the Owner and admins. Counts and shares of finished runs in a date range"
    " (India time; the last 30 days when left out), grouped by operation, model and prompt"
    " version."
    " Test runs, cancelled runs and runs that have not finished are left out and counted"
    " separately. **Applied**: of the runs that suggested a change a person must apply (solve,"
    " verify, translate), how many were applied. **Kept as is**: of the fields the AI wrote"
    " (tagging fills labels at once, an applied solve writes the answer and the solution), how"
    " many are unchanged in the revision first sent for review. A row with fewer than 20 runs is"
    " marked `too_few`. Never any question text.",
    responses=_DENIED,
)
def get_quality(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    start: Annotated[
        date | None, Query(alias="from", description="First day, `YYYY-MM-DD`.")
    ] = None,
    end: Annotated[date | None, Query(alias="to", description="Last day, `YYYY-MM-DD`.")] = None,
    operation: Operation | None = None,
) -> QualityOut:
    today = datetime.now(UTC).astimezone(quality.INDIA).date()
    last = end or today
    first = start or last - timedelta(days=29)
    with database.transaction(principal.tenant_context) as session:
        found = quality.report(session, principal, start=first, end=last, operation=operation)
    return QualityOut(
        start=found.start,
        end=found.end,
        data=[
            QualityRowOut(
                operation=Operation(row.operation),
                model=row.model,
                prompt_name=row.prompt_name,
                prompt_version=row.prompt_version,
                prompt_source=row.prompt_source,
                runs=row.runs,
                succeeded=row.succeeded,
                failed=row.failed,
                success_percent=row.success_percent,
                offered=row.offered,
                applied=row.applied,
                applied_percent=row.applied_percent,
                fields_checked=row.fields_checked,
                fields_kept=row.fields_kept,
                kept_percent=row.kept_percent,
                median_cost_usd=_cost(row.median_cost_usd),
                median_seconds=None if row.median_seconds is None else str(row.median_seconds),
                too_few=row.too_few,
            )
            for row in found.rows
        ],
        test_runs=found.test_runs,
        cancelled_runs=found.cancelled_runs,
        unfinished_runs=found.unfinished_runs,
        truncated=found.truncated,
    )
