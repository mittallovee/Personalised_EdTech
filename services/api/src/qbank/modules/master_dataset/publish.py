"""L-07. Publish the loaded drafts that are ready, as the Master's Owner, through the usual steps.

Only a draft with no error, no gap and no open blocking flag is touched, and one the dataset's own
checker held back is left alone. Nothing is changed on the others.
"""

from collections import Counter
from collections.abc import Callable
from itertools import batched

from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import MasterRequired, owner
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import list_extras, publish_ready_draft

HOLD_FLAGS = ("flag.held_by_checker",)


def publish_loaded(
    database: Database,
    *,
    limit: int | None = None,
    progress: Callable[[str], None] | None = None,
) -> Counter[str]:
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
        if org is None:
            raise MasterRequired
    with database.transaction(TenantContext(organization_id=org)) as session:
        targets = list(
            session.scalars(
                select(DatasetId.target_id)
                .where(DatasetId.organization_id == org, DatasetId.kind == "QUESTION")
                .order_by(DatasetId.source_id)
                .limit(limit)
            )
        )
    result: Counter[str] = Counter()
    for chunk in batched(targets, 25, strict=False):
        with database.transaction(TenantContext(organization_id=org)) as session:
            actor = owner(session, org)
            for question in chunk:
                if any(e.key in HOLD_FLAGS for e in list_extras(session, actor, question)):
                    result["held"] += 1
                    continue
                try:
                    with session.begin_nested():
                        result[publish_ready_draft(session, actor, question)] += 1
                except AppError as exc:
                    result[exc.code] += 1
        if progress:
            progress(f"publish {sum(result.values())}/{len(targets)} {dict(result)}")
    return result
