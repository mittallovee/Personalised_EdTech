"""M13 13e (A-08, ADR-0034). The questions part of a one-time copy to another coaching.

``read_published`` runs in a session scoped to the source coaching: the latest published version
of each question, the passage revision it is pinned to, and the bytes of their pictures.
``write_drafts`` runs in a session scoped to the target, as its Owner, and makes each one a new
draft through the same services the editor uses. The caller supplies how syllabus ids map; nothing
written names the source, its people or its ids.
"""

import copy
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.etag import etag
from qbank.core.storage import Storage
from qbank.modules.assets.public import CleanImage, create_image, read_picture
from qbank.modules.questions.context_checks import passage_pin
from qbank.modules.questions.extras import put_extra
from qbank.modules.questions.extras_registry import LABELS, is_copied
from qbank.modules.questions.models import (
    PassageRevision,
    PublishedVersion,
    QuestionExtra,
    QuestionMaster,
    QuestionRevision,
)
from qbank.modules.questions.passage_service import checkpoint, create_passage
from qbank.modules.questions.service import create_question, set_archived

COPIED_KEY = "src.copied"  # a free note, never copied on (M14-D6)

# The metadata fields that name a syllabus item or concept, by the list they use.
NODE_FIELDS = ("class_id", "subject_id", "chapter_id", "topic_id", "subtopic_id")
CONCEPT_FIELDS = ("primary_concept_id",)

type Remap = Callable[[str, UUID], UUID | None]  # (list, source id) -> target id, or None


@dataclass(frozen=True, slots=True)
class CopyScope:
    """What one copy takes (M14-D6): empty lists mean every subject, chapter or type."""

    subject_ids: frozenset[UUID] = frozenset()
    chapter_ids: frozenset[UUID] = frozenset()
    question_types: frozenset[str] = frozenset()
    with_solutions: bool = True

    def as_json(self) -> dict[str, Any]:
        return {
            "subject_ids": sorted(str(i) for i in self.subject_ids),
            "chapter_ids": sorted(str(i) for i in self.chapter_ids),
            "question_types": sorted(self.question_types),
            "with_solutions": self.with_solutions,
        }

    @classmethod
    def from_json(cls, data: dict[str, Any] | None) -> CopyScope:
        data = data or {}
        return cls(
            frozenset(UUID(i) for i in data.get("subject_ids", [])),
            frozenset(UUID(i) for i in data.get("chapter_ids", [])),
            frozenset(data.get("question_types", [])),
            bool(data.get("with_solutions", True)),
        )

    @property
    def places(self) -> frozenset[UUID]:
        return self.subject_ids | self.chapter_ids


EVERYTHING = CopyScope()
SOLUTION_FIELDS = ("solution", "video_solution_url")


@dataclass(frozen=True, slots=True)
class PublishedQuestion:
    master_id: UUID  # only to read the next chunk; never written
    content: dict[str, Any]
    passage_revision_id: UUID | None
    passage_content: dict[str, Any] | None
    labels: dict[str, Any] = field(default_factory=dict)  # registered labels that travel (M14-D4)


@dataclass(frozen=True, slots=True)
class PublishedChunk:
    questions: list[PublishedQuestion]
    pictures: dict[UUID, CleanImage]  # every picture the questions and passages use
    missing_pictures: int  # named in the content but not found in the store

    @property
    def last(self) -> UUID | None:
        return self.questions[-1].master_id if self.questions else None


@dataclass
class DraftRun:
    """What earlier chunks of one run made, so a picture or passage is copied once (in memory)."""

    pictures: dict[UUID, UUID] = field(default_factory=dict)
    passages: dict[UUID, UUID] = field(default_factory=dict)  # frozen revision -> frozen revision
    counts: Counter[str] = field(default_factory=Counter)


def _walk_pictures(node: Any, change: Callable[[UUID], str | None] | None = None) -> set[UUID]:
    """The picture ids in a content tree; with ``change``, each one is replaced (or the block
    dropped when it returns None)."""
    found: set[UUID] = set()
    if isinstance(node, list):
        keep = []
        for item in node:
            if isinstance(item, dict) and item.get("kind") == "image":
                try:
                    asset = UUID(str(item.get("asset_id")))
                except ValueError:
                    keep.append(item)
                    continue
                found.add(asset)
                if change is not None:
                    new = change(asset)
                    if new is None:
                        continue
                    item["asset_id"] = new
            found |= _walk_pictures(item, change)
            keep.append(item)
        if change is not None:
            node[:] = keep
    elif isinstance(node, dict):
        for value in node.values():
            found |= _walk_pictures(value, change)
    return found


def _published(scope: CopyScope) -> Select[UUID, dict[str, Any]]:
    """Published, not archived questions of the session's coaching, within ``scope``."""
    query = (
        select(QuestionMaster.id, QuestionRevision.content)
        .join(PublishedVersion, PublishedVersion.version_id == QuestionMaster.published_version_id)
        .join(QuestionRevision, QuestionRevision.id == PublishedVersion.revision_id)
        .where(QuestionMaster.archived_at.is_(None))
    )
    meta = QuestionRevision.content["metadata"]
    if scope.subject_ids:
        query = query.where(meta["subject_id"].astext.in_([str(i) for i in scope.subject_ids]))
    if scope.chapter_ids:
        query = query.where(meta["chapter_id"].astext.in_([str(i) for i in scope.chapter_ids]))
    if scope.question_types:
        query = query.where(
            QuestionRevision.content["question_type"].astext.in_(sorted(scope.question_types))
        )
    return query


def _labels(session: Session, masters: list[UUID]) -> dict[UUID, dict[str, Any]]:
    """The registered labels that travel with each question (M14-D4); flags and notes never do."""
    keys = [key for key in LABELS if is_copied(key)]
    found: dict[UUID, dict[str, Any]] = {}
    if not masters or not keys:
        return found
    rows = session.execute(
        select(QuestionExtra.master_id, QuestionExtra.key, QuestionExtra.value).where(
            QuestionExtra.master_id.in_(masters), QuestionExtra.key.in_(keys)
        )
    )
    for master, key, value in rows:
        found.setdefault(master, {})[key] = value
    return found


def read_published(
    session: Session,
    storage: Storage,
    *,
    after: UUID | None,
    limit: int,
    scope: CopyScope = EVERYTHING,
) -> PublishedChunk:
    """The next ``limit`` published questions of the session's coaching in ``scope``, by id.

    Without solutions, a question's solution and video link are left out before it travels.
    """
    query = _published(scope).order_by(QuestionMaster.id).limit(limit)
    if after is not None:
        query = query.where(QuestionMaster.id > after)
    rows = session.execute(query).all()
    labels = _labels(session, [master for master, _ in rows])
    questions: list[PublishedQuestion] = []
    wanted: set[UUID] = set()
    for master_id, content in rows:
        content = copy.deepcopy(content)
        if not scope.with_solutions:
            for name in SOLUTION_FIELDS:
                content.pop(name, None)
        pin = passage_pin(content)
        passage = session.get(PassageRevision, pin) if pin is not None else None
        passage_content = passage.content if passage is not None and passage.frozen_at else None
        questions.append(
            PublishedQuestion(
                master_id,
                content,
                pin if passage_content is not None else None,
                copy.deepcopy(passage_content),
                labels.get(master_id, {}),
            )
        )
        wanted |= _walk_pictures(content) | _walk_pictures(passage_content)
    pictures: dict[UUID, CleanImage] = {}
    missing = 0
    for asset in sorted(wanted):
        try:
            pictures[asset] = read_picture(session, storage, asset)
        except NotFound:
            missing += 1
    return PublishedChunk(questions, pictures, missing)


def _metadata(meta: Any, remap: Remap) -> dict[str, Any]:
    """The labels with every id replaced by the target's; an id with no copy is left out."""
    if not isinstance(meta, dict):
        return {}
    out = dict(meta)

    def one(name: str, kind: str) -> None:
        value = out.pop(name, None)
        try:
            new = remap(kind, UUID(str(value))) if value is not None else None
        except ValueError:
            new = None
        if new is not None:
            out[name] = str(new)

    for name in NODE_FIELDS:
        one(name, "node")
    for name in CONCEPT_FIELDS:
        one(name, "concept")
    one("exam_id", "exam")
    # Where a question was taken from is never copied (M14-D6, owner answer 5).
    out.pop("source_id", None)
    out.pop("source_note", None)
    secondary = out.pop("secondary_concept_ids", None)
    if isinstance(secondary, list):
        kept: list[str] = []
        for value in secondary:
            try:
                new = remap("concept", UUID(str(value)))
            except ValueError:
                new = None
            if new is not None and str(new) not in kept:
                kept.append(str(new))
        out["secondary_concept_ids"] = kept
    return out


_REFUSED = (Conflict, NotFound, ValidationFailed)


def write_drafts(
    session: Session,
    actor: Principal,
    storage: Storage,
    chunk: PublishedChunk,
    remap: Remap,
    run: DraftRun,
    *,
    batch: UUID | None = None,
    note: str = "",
) -> None:
    """Make each published question a new draft in the actor's coaching (counted in ``run``).

    With ``batch``, each draft gets the note ``src.copied`` (``note``, e.g. "Copied dataset,
    26 Dec 2026") under that batch id, so a failed copy can be archived as a whole (M13-D7) and
    the screens can show the label (M13-D8). It names neither the source nor anyone in it.
    """
    run.counts["pictures_missing"] += chunk.missing_pictures
    for source_id, image in chunk.pictures.items():
        if source_id in run.pictures:
            continue
        try:
            with session.begin_nested():
                run.pictures[source_id] = create_image(session, actor, storage, image).id
        except _REFUSED:
            run.counts["pictures_skipped"] += 1
            continue
        run.counts["pictures_copied"] += 1

    def picture(source_id: UUID) -> str | None:
        new = run.pictures.get(source_id)
        return str(new) if new is not None else None

    def passage(pin: UUID, body: dict[str, Any]) -> UUID | None:
        """The target's frozen copy of a source passage revision, made once per run."""
        if pin in run.passages:
            return run.passages[pin]
        try:
            with session.begin_nested():
                body = copy.deepcopy(body)
                _walk_pictures(body, picture)
                view = create_passage(session, actor, body, idempotency_key=None, request_id=None)
                _, made = checkpoint(
                    session,
                    actor,
                    view.passage.id,
                    if_match=etag(view.revision.revision),
                    request_id=None,
                )
        except _REFUSED:
            run.counts["passages_skipped"] += 1
            return None
        run.passages[pin] = made.id
        run.counts["passages_copied"] += 1
        return made.id

    for question in chunk.questions:
        content = copy.deepcopy(question.content)
        _walk_pictures(content, picture)
        content["metadata"] = _metadata(content.get("metadata"), remap)
        context = content.pop("context", None)
        pin = question.passage_revision_id
        if pin is not None and question.passage_content is not None:
            frozen = passage(pin, question.passage_content)
            if frozen is not None:
                content["context"] = {"passage_revision_id": str(frozen)}
                if isinstance(context, dict) and "ordinal" in context:
                    content["context"]["ordinal"] = context["ordinal"]
        try:
            with session.begin_nested():
                made = create_question(
                    session, actor, content, idempotency_key=None, request_id=None
                )
                for key, value in question.labels.items():
                    put_extra(session, actor, made.master.id, key, value, source="LOADER")
                if batch is not None:
                    put_extra(
                        session,
                        actor,
                        made.master.id,
                        COPIED_KEY,
                        note,
                        source="LOADER",
                        batch_id=batch,
                    )
        except _REFUSED as exc:
            run.counts["questions_skipped"] += 1
            run.counts[f"skipped:{exc.code}"] += 1
            continue
        run.counts["questions_copied"] += 1


def count_published(session: Session, scope: CopyScope = EVERYTHING) -> int:
    """How many questions of the session's coaching a copy would read (M13-D6: shown before
    the source's Owner approves)."""
    query = select(func.count()).select_from(_published(scope).subquery())
    return int(session.scalar(query) or 0)


def archive_batch(session: Session, actor: Principal, batch: UUID) -> int:
    """Archive every draft a copy made (M13-D7: a failed copy goes as a whole, nothing deleted)."""
    masters = session.scalars(
        select(QuestionExtra.master_id).where(
            QuestionExtra.key == COPIED_KEY, QuestionExtra.batch_id == batch
        )
    ).all()
    for master in masters:
        set_archived(session, actor, master, True, request_id=None)
    return len(masters)
