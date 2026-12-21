"""How much space a coaching's uploads take (M13 design note §4 13a, M13-D2, G-10).

Only what the database knows: an original's ``byte_size`` and a page's ``image_bytes`` (its picture,
thumbnail and figure crops). Nothing is guessed from the cloud store; pages made before migration
0067 are reported as "not counted" until ``qbank measure-pages`` has read them once.
"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from qbank.core.storage import Missing, Storage
from qbank.modules.ingestion.models import IngestCandidate, IngestFile, IngestPage


@dataclass(frozen=True)
class FileUsage:
    id: UUID
    file_name: str
    kind: str
    byte_size: int
    state: str
    uploaded_by: UUID
    created_at: datetime
    pages: int
    page_bytes: int  # the pages that are counted
    pages_not_counted: int
    questions_made: int  # accepted candidates: questions that exist and stay if the file goes


@dataclass(frozen=True)
class PageTotals:
    pages: int
    pages_not_counted: int
    bytes: int


def original_totals(session: Session) -> tuple[int, int]:
    count, size = session.execute(
        select(func.count(IngestFile.id), func.coalesce(func.sum(IngestFile.byte_size), 0)).where(
            IngestFile.purged_at.is_(None)
        )  # a deleted original takes no room
    ).one()
    return int(count), int(size)


def page_totals(session: Session) -> PageTotals:
    pages, missing, size = session.execute(
        select(
            func.count(IngestPage.id),
            func.count(IngestPage.id).filter(IngestPage.image_bytes.is_(None)),
            func.coalesce(func.sum(IngestPage.image_bytes), 0),
        )
    ).one()
    return PageTotals(int(pages), int(missing), int(size))


def largest_files(session: Session, limit: int) -> list[FileUsage]:
    """The originals that take most space (the original plus its counted pages), biggest first."""
    pages = {
        file_id: (int(n), int(missing), int(size))
        for file_id, n, missing, size in session.execute(
            select(
                IngestPage.file_id,
                func.count(IngestPage.id),
                func.count(IngestPage.id).filter(IngestPage.image_bytes.is_(None)),
                func.coalesce(func.sum(IngestPage.image_bytes), 0),
            ).group_by(IngestPage.file_id)
        )
    }
    made = {
        file_id: int(n)
        for file_id, n in session.execute(
            select(IngestCandidate.file_id, func.count(IngestCandidate.id))
            .where(IngestCandidate.question_id.is_not(None))
            .group_by(IngestCandidate.file_id)
        )
    }
    rows = session.scalars(select(IngestFile).where(IngestFile.purged_at.is_(None))).all()
    usage = [
        FileUsage(
            id=row.id,
            file_name=row.file_name,
            kind=row.kind,
            byte_size=row.byte_size,
            state=row.state,
            uploaded_by=row.uploaded_by,
            created_at=row.created_at,
            pages=pages.get(row.id, (0, 0, 0))[0],
            pages_not_counted=pages.get(row.id, (0, 0, 0))[1],
            page_bytes=pages.get(row.id, (0, 0, 0))[2],
            questions_made=made.get(row.id, 0),
        )
        for row in rows
    ]
    usage.sort(key=lambda u: (u.byte_size + u.page_bytes, u.created_at), reverse=True)
    return usage[:limit]


def _stored_size(storage: Storage, key: str) -> int:
    try:
        return len(storage.get(key))
    except Missing:
        return 0  # the file is gone, so it takes no space


def measure_pages(
    session: Session, storage: Storage, organization_id: UUID, *, batch: int = 200
) -> int:
    """Count the pages made before migration 0067: read each stored picture once and keep the sum.

    Safe to repeat: it only touches pages still not counted. A missing file counts as zero bytes.
    Returns how many pages it counted.
    """
    pages = session.scalars(
        select(IngestPage)
        .where(IngestPage.image_bytes.is_(None))
        .order_by(IngestPage.id)
        .limit(batch)
    ).all()
    for page in pages:
        keys = [page.image_key, page.thumb_key]
        keys += [str(f["key"]) for f in page.figures or [] if isinstance(f, dict) and "key" in f]
        total = sum(_stored_size(storage, key) for key in keys if key)
        session.execute(
            update(IngestPage).where(IngestPage.id == page.id).values(image_bytes=total)
        )
    return len(pages)
