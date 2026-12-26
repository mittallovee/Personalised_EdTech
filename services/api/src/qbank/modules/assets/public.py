"""Public interface of the assets module. Other modules import only from here."""

from collections.abc import Collection
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from qbank.core.errors import NotFound
from qbank.core.storage import Missing, Storage
from qbank.modules.assets.images import (
    MAX_BYTES,
    MAX_PIXELS,
    CleanImage,
    ImageInvalid,
    ImageTooLarge,
    clean_image,
)
from qbank.modules.assets.models import Asset
from qbank.modules.assets.service import create_image

__all__ = [
    "MAX_BYTES",
    "MAX_PIXELS",
    "CleanImage",
    "ImageInvalid",
    "ImageTooLarge",
    "clean_image",
    "create_image",
    "existing_image_ids",
    "image_digests",
    "picture_usage",
    "read_image",
    "read_picture",
]


def image_digests(session: Session, org: UUID) -> dict[UUID, str]:
    """Checksums of cleaned pictures for resuming an import."""
    rows = session.execute(
        select(Asset.id, Asset.sha256).where(Asset.organization_id == org, Asset.kind == "IMAGE")
    )
    return {key: digest for key, digest in rows}


def existing_image_ids(session: Session, ids: Collection[UUID]) -> set[UUID]:
    """Which of these ids are pictures of the coaching the session works for.

    Row-level security hides every other coaching's pictures, so an id from elsewhere is simply
    not in the answer, exactly like an id that does not exist.
    """
    if not ids:
        return set()
    return set(session.scalars(select(Asset.id).where(Asset.id.in_(ids), Asset.kind == "IMAGE")))


def read_image(session: Session, storage: Storage, asset_id: UUID) -> tuple[str, bytes]:
    """The content type and bytes of one of the coaching's pictures; not found otherwise."""
    asset = session.scalars(
        select(Asset).where(Asset.id == asset_id, Asset.kind == "IMAGE")
    ).first()
    if asset is None:
        raise NotFound("No such picture.")
    try:
        return asset.content_type, storage.get(asset.storage_key)
    except Missing as exc:
        raise NotFound("No such picture.") from exc


def picture_usage(session: Session) -> tuple[int, int]:
    """How many pictures the coaching keeps and their total bytes (the storage dashboard, G-10)."""
    count, size = session.execute(
        select(func.count(Asset.id), func.coalesce(func.sum(Asset.byte_size), 0)).where(
            Asset.kind == "IMAGE"
        )
    ).one()
    return int(count), int(size)


def read_picture(session: Session, storage: Storage, asset_id: UUID) -> CleanImage:
    """One of the coaching's pictures with its size in pixels, for a one-time copy (M13 13e).

    It was cleaned when it was stored, so it is not cleaned again; not found otherwise.
    """
    asset = session.scalars(
        select(Asset).where(Asset.id == asset_id, Asset.kind == "IMAGE")
    ).first()
    if asset is None:
        raise NotFound("No such picture.")
    try:
        data = storage.get(asset.storage_key)
    except Missing as exc:
        raise NotFound("No such picture.") from exc
    return CleanImage(data, asset.content_type, asset.width, asset.height)
