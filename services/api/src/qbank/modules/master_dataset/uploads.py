"""Prepare pictures before the write transaction, with a cap on buffered bytes."""

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from hashlib import sha256
from itertools import chain
from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.ids import new_id
from qbank.core.storage import Storage
from qbank.modules.assets.public import (
    CleanImage,
    ImageInvalid,
    ImageTooLarge,
    clean_image,
    create_image,
)
from qbank.modules.master_dataset.loader import Run
from qbank.modules.master_dataset.pictures import Pictures
from qbank.modules.master_dataset.reader import SourceQuestion

type Upload = tuple[str, str, CleanImage | None]


@dataclass
class Uploads:
    archives: Pictures
    storage: Storage | None
    counts: Counter[str]
    ids: dict[str, str] = field(default_factory=dict)
    cleaned: dict[str, UUID] = field(default_factory=dict)
    raw: dict[str, str] = field(default_factory=dict)
    seen: set[str] = field(default_factory=set)

    def _read(self, rows: Iterable[SourceQuestion]) -> Iterator[Upload]:
        for src in rows:
            assets = {a.asset_id: a for a in (*src.assets, *src.referenced)}
            for key in sorted(src.picture_ids() - self.seen):
                self.seen.add(key)
                asset = assets.get(key)
                path = asset.file_path if asset else None
                self.counts["referenced"] += 1
                if path and path in self.archives.index:
                    self.counts["found"] += 1
                if key in self.ids:
                    continue
                data = self.archives.read(path) if path else None
                if not data or not key or len(key.encode()) > 2000 or "\x00" in key:
                    self.counts["picture_refused"] += 1
                    continue
                digest = sha256(data).hexdigest()
                if asset and asset.sha256 and digest != asset.sha256.lower():
                    self.counts["digest_mismatch"] += 1
                # Never alias two pictures on the strength of an unverified source hash.
                if digest not in self.raw:
                    try:
                        picture = clean_image(data)
                    except ImageInvalid, ImageTooLarge:
                        self.counts["picture_refused"] += 1
                        continue
                    self.raw[digest] = sha256(picture.data).hexdigest()
                    yield key, self.raw[digest], picture
                else:
                    yield key, self.raw[digest], None

    def prepare(self, rows: Iterable[SourceQuestion]) -> Iterator[Upload]:
        stream = self._read(rows)
        staged: list[Upload] = []
        size = 0
        for job in stream:
            staged.append(job)
            if job[2]:
                size += len(job[2].data)
            if size >= 32 * 1024 * 1024:
                break
        return chain(staged, stream)

    def store(self, session: Session, actor: Principal, run: Run, jobs: Iterator[Upload]) -> None:
        for key, digest, picture in jobs:
            target = self.cleaned.get(digest)
            if target is None:
                if run.preview:
                    target = new_id()
                elif picture is not None and self.storage is not None:
                    target = create_image(session, actor, self.storage, picture).id
                else:
                    raise RuntimeError("MISSING_UPLOAD")
                self.cleaned[digest] = target
                self.counts["would_create" if run.preview else "created"] += 1
            if not run.preview:
                run.remember(session, actor, "ASSET", key, target)
            self.ids[key] = str(target)
