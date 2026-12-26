"""M15 15a2 (L-07; M15 design note §5). Give questions loaded before 2026-12-26 their source name.

Loads since then keep the dataset's source name as the note ``src.name``; earlier loads did not,
so the test builder could not filter them by source. This reads the same dataset file again and
writes the note on each loaded question that has none. A note already there (from a later load or
a person) is never changed. ``preview`` counts without writing.
"""

import sqlite3
from collections import Counter
from collections.abc import Callable
from contextlib import closing
from itertools import batched
from pathlib import Path
from uuid import uuid5

from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import MasterRequired, owner
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import list_extras, put_extra

KEY = "src.name"


def dataset_source_names(path: Path) -> dict[str, str]:
    """Each dataset question's source name, by the dataset's question id."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'sources'").fetchone():
            return {}
        rows = db.execute(
            "SELECT q.question_id, s.name FROM questions q"
            " JOIN sources s ON CAST(s.source_id AS TEXT) = CAST(q.source_id AS TEXT)"
            " WHERE s.name IS NOT NULL AND s.name <> ''"
        )
        return {str(question_id): str(name) for question_id, name in rows}


def backfill_source_names(
    database: Database,
    path: Path,
    *,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Counter[str]:
    names = dataset_source_names(path)
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
        if org is None:
            raise MasterRequired
    with database.transaction(TenantContext(organization_id=org)) as session:
        loaded = [
            (row.source_id, row.target_id, row.batch_id)
            for row in session.execute(
                select(DatasetId.source_id, DatasetId.target_id, DatasetId.batch_id)
                .where(DatasetId.organization_id == org, DatasetId.kind == "QUESTION")
                .order_by(DatasetId.source_id)
            )
        ]
    result: Counter[str] = Counter()
    for chunk in batched(loaded, 200, strict=False):
        with database.transaction(TenantContext(organization_id=org)) as session:
            actor = owner(session, org)
            for source_id, target, batch in chunk:
                name = names.get(source_id)
                if name is None:
                    result["no_source"] += 1
                    continue
                if any(e.key == KEY for e in list_extras(session, actor, target)):
                    result["already_named"] += 1
                    continue
                result["named"] += 1
                if not preview:
                    put_extra(
                        session,
                        actor,
                        target,
                        KEY,
                        name,
                        source="LOADER",
                        batch_id=uuid5(org, f"dataset:{batch}"),
                    )
        if progress:
            progress(f"sources {sum(result.values())}/{len(loaded)} {dict(result)}")
    return result
