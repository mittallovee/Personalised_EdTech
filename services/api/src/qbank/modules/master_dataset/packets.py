"""M14 14m (M14-D11): the Master's AI work, done in the chat, as files.

1. ``export_packet`` writes a work packet: up to 50 questions of the Master that match a filter
   (a flag, a chapter), each with its text, flags and labels. Claude reads it in the chat.
2. Claude writes a corrections file in the format below.
3. ``apply_corrections`` puts each item back through the same steps the screens use (see
   ``questions.chat_corrections``): never published, never marked as checked by a person.

Each item names its question by the dataset's own id when the loader made it, so the same file can
be applied on the PC and on the server, or else by its code. Run as the Master's Owner. A dry run
does the same work and undoes it.

The corrections file::

    {"format": "qbank-corrections-1",
     "items": [{"id": "<dataset id or code>",
                "set": {"answer": {"option_id": "B"}, "solution": [...]},
                "metadata": {"bloom_level": "APPLY", "difficulty": 4},
                "labels": {"time.est_s": 90},
                "resolve_flags": ["no_answer"],
                "unsure": "",
                "reason": "Worked the numbers; option B."}]}
"""

from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select

from qbank.core.codes import normalize_code
from qbank.core.db import Database
from qbank.core.errors import AppError, ValidationFailed
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import MasterRequired, owner
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import (
    CORRECTABLE_METADATA,
    CORRECTABLE_PARTS,
    Correction,
    apply_correction,
    find_for_packet,
    ids_by_code,
    packet_item,
    parse_extras_filter,
)

PACKET = "qbank-packet-1"
CORRECTIONS = "qbank-corrections-1"
MAX_PACKET = 50
MAX_ITEMS = 500

_Name = Annotated[str, Field(pattern=r"^[a-z0-9_]{1,60}$")]


class Item(BaseModel):
    """One correction, checked for its shape before anything is changed."""

    model_config = ConfigDict(extra="forbid")

    id: Annotated[str, Field(min_length=1, max_length=80)]
    set: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    labels: dict[str, Any] = Field(default_factory=dict)
    resolve_flags: list[_Name] = Field(default_factory=list, max_length=20)
    unsure: Annotated[str, Field(max_length=500)] = ""
    reason: Annotated[str, Field(max_length=500)] = ""

    @field_validator("set")
    @classmethod
    def _parts(cls, value: dict[str, Any]) -> dict[str, Any]:
        unknown = sorted(set(value) - set(CORRECTABLE_PARTS))
        if unknown:
            raise ValueError(f"cannot change {', '.join(unknown)}")
        return value

    @field_validator("metadata")
    @classmethod
    def _metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        unknown = sorted(set(value) - set(CORRECTABLE_METADATA))
        if unknown:
            raise ValueError(f"cannot change metadata {', '.join(unknown)}")
        return value


class CorrectionsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["qbank-corrections-1"]
    items: list[Item] = Field(max_length=MAX_ITEMS)


def _master(database: Database) -> UUID:
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
    if org is None:
        raise MasterRequired
    return org


def export_packet(
    database: Database,
    *,
    flags: list[str] | None = None,
    no_flags: list[str] | None = None,
    has: list[str] | None = None,
    chapter_ids: list[UUID] | None = None,
    after: UUID | None = None,
    limit: int = MAX_PACKET,
) -> dict[str, Any]:
    """A work packet of the Master's questions that match, oldest id first. ``next_after`` is the
    id to pass as ``after`` for the next packet."""
    limit = max(1, min(limit, MAX_PACKET))
    org = _master(database)
    extras = parse_extras_filter(None, has, flags, no_flags)
    with database.transaction(TenantContext(organization_id=org)) as session:
        actor = owner(session, org)
        found = find_for_packet(
            session, actor, extras, chapter_ids=chapter_ids or (), after=after, limit=limit
        )
        dataset = {
            target: source
            for source, target in session.execute(
                select(DatasetId.source_id, DatasetId.target_id).where(
                    DatasetId.organization_id == org,
                    DatasetId.kind == "QUESTION",
                    DatasetId.target_id.in_(found),
                )
            )
        }
        questions = []
        for question in found:
            item = packet_item(session, actor, question)
            questions.append({"id": dataset.get(question, item["code"]), **item})
    return {
        "format": PACKET,
        "made_at": datetime.now(UTC).isoformat(),
        "filter": {
            "flag": flags or [],
            "no_flag": no_flags or [],
            "has_extra": has or [],
            "chapter_id": [str(c) for c in chapter_ids or []],
        },
        "questions": questions,
        "next_after": str(found[-1]) if len(found) == limit else None,
    }


def apply_corrections(
    database: Database,
    corrections: CorrectionsFile,
    *,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Counter[str]:
    """Apply each item in its own savepoint; one that is refused does not stop the others."""
    org = _master(database)
    result: Counter[str] = Counter()
    with database.transaction(TenantContext(organization_id=org)) as session:
        actor = owner(session, org)
        names = [item.id for item in corrections.items]
        ids = {
            source: target
            for source, target in session.execute(
                select(DatasetId.source_id, DatasetId.target_id).where(
                    DatasetId.organization_id == org,
                    DatasetId.kind == "QUESTION",
                    DatasetId.source_id.in_(names),
                )
            )
        }
        codes: dict[str, str] = {}  # normalised code -> the name the file used
        for name in names:
            if name not in ids:
                try:
                    codes[normalize_code(name)] = name
                except ValidationFailed:
                    continue  # neither a dataset id nor a code: counted as not found below
        for code, target in ids_by_code(session, actor, list(codes)).items():
            ids[codes[code]] = target
        for done, item in enumerate(corrections.items, 1):
            question = ids.get(item.id)
            if question is None:
                result["not_found"] += 1
                continue
            point = session.begin_nested()
            try:
                outcome = apply_correction(
                    session,
                    actor,
                    question,
                    Correction(
                        parts=item.set,
                        metadata=item.metadata,
                        labels=item.labels,
                        resolve_flags=tuple(item.resolve_flags),
                        unsure=item.unsure,
                        reason=item.reason,
                    ),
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
            if progress and done % 50 == 0:
                progress(f"{done} of {len(corrections.items)}")
    return result
