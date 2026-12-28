"""L-07. Convert loaded questions again from the dataset, after the converter has been fixed.

Run as the Master's Owner. Only the text is replaced, and only on questions whose text no person has
changed since the loader or an earlier run of this command wrote it (see the questions module). Safe
to run again. A dry run does the same work, publication checks included, and undoes it.
"""

from collections import Counter
from collections.abc import Callable, Collection
from itertools import batched
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import MasterRequired, owner
from qbank.modules.master_dataset.mapping import map_question
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.master_dataset.reader import read_questions
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import ids_by_code, replace_untouched_text


def correct_loaded(
    database: Database,
    source: Path,
    *,
    codes: Collection[str] | None = None,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Counter[str]:
    """``codes``: correct only these questions; without it, every loaded question."""
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
        if org is None:
            raise MasterRequired
    context = TenantContext(organization_id=org)
    result: Counter[str] = Counter()
    with database.transaction(context) as session:
        actor = owner(session, org)
        saved: dict[str, dict[str, UUID]] = {"QUESTION": {}, "ASSET": {}}
        for kind, source_id, target in session.execute(
            select(DatasetId.kind, DatasetId.source_id, DatasetId.target_id).where(
                DatasetId.organization_id == org, DatasetId.kind.in_(saved)
            )
        ):
            saved[kind][source_id] = target
        questions = saved["QUESTION"]
        if codes is not None:
            found = ids_by_code(session, actor, codes)
            wanted = set(found.values())
            questions = {key: target for key, target in questions.items() if target in wanted}
            missing = len(set(codes)) - len(questions)
            if missing:
                result["code_not_found"] = missing
    pictures = {key: str(target) for key, target in saved["ASSET"].items()}

    done = 0
    rows = (row for row in read_questions(source) if row.question_id in questions)
    for chunk in batched(rows, 25, strict=False):
        with database.transaction(context) as session:
            actor = owner(session, org)
            for row in chunk:
                mapped = map_question(row, pictures.get)
                if "picture_refused" in mapped.flags:
                    result["pictures_differ"] += 1
                    continue
                before = map_question(row, pictures.get, earlier=True)
                point = session.begin_nested()
                try:
                    outcome = replace_untouched_text(
                        session,
                        actor,
                        questions[row.question_id],
                        mapped.content,
                        earlier=before.content,
                    )
                except AppError as exc:
                    point.rollback()
                    result[exc.code] += 1
                    continue
                if preview:
                    point.rollback()
                else:
                    point.commit()
                result[outcome] += 1
        done += len(chunk)
        if progress:
            progress(f"correct {done}/{len(questions)} {dict(result)}")
    return result
