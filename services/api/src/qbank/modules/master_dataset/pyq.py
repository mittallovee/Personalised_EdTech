"""M16 16b (C-13, D-15, L-07). Load one past-year paper (a bundle) into the Master as drafts.

A bundle is a folder with ``paper.json`` and the pictures it names. Its questions are already typed
and checked against the paper outside the app (M16 design note §2); this only puts them in, through
the same services as the editor, as the Master's Owner:

- the exam (JEE Main, JEE Advanced) and one ``PYQ_PAPER`` source per paper are found or added;
- each question becomes a draft with the past-year labels (``is_pyq``, exam, year, date, shift,
  paper code, source) and the syllabus labels whose names the Master's catalogue already has;
- notes (``src.*``) and flags (``flag.pyq_*``) carry the rest; flags are note-only unless the
  bundle names them in ``blocking`` (a coaching copy's answer that the check disputes, M16-D5);
  nothing is published, the catalogue gets no new syllabus items or concepts;
- each question is remembered in ``dataset_ids`` under its bundle key, so a second run skips it.

``paper.json``::

    {"paper": {"exam": "JEE Main", "exam_short": "JEEM", "year": 2026, "date": "2026-04-02",
               "shift": "Shift 1", "paper_code": "Paper 1",
               "source_name": "JEE Main 2026 (02 Apr Shift 1)",
               "key_prefix": "pyq:jee-main:2026-04-02:s1",
               "text_source": "...", "answer_source": "..."},
     "questions": [{"key": "pyq:jee-main:2026-04-02:s1:<official id>", "number": 1,
                    "content": {<question content; a picture is {"kind": "image",
                                "file": "fig/q001_f1.png", "alt_text": "..."}>},
                    "tags": {"class": "11", "subject": "Physics", "chapter": "...",
                             "topic": "...", "concepts": ["..."], "difficulty": 5,
                             "bloom": "APPLY"},
                    "notes": {"src.name": "...", "src.pyq.question_no": 1, ...},
                    "flags": {"pyq_suspect": "one line"}, "blocking": []}]}
"""

import datetime as dt
import json
from collections import Counter
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.ids import new_id
from qbank.core.permissions import Action, require
from qbank.core.storage import Storage
from qbank.core.tenancy import TenantContext
from qbank.modules.assets.public import ImageInvalid, ImageTooLarge, clean_image, create_image
from qbank.modules.master_dataset.loader import MasterRequired, owner
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import content_findings, create_question, put_extra
from qbank.modules.taxonomy.public import (
    bloom_keys,
    catalogue_match,
    find_exam,
    find_or_add_exam,
    find_or_add_source,
    name_key,
)

FORMAT = "qbank-pyq-1"
BATCH = 16  # dataset_ids.batch_id of every past-year question (milestone M16)
_ROMAN = {"11": "XI", "12": "XII"}


class PaperInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    exam: str = Field(min_length=1, max_length=200)
    exam_short: str | None = Field(default=None, max_length=20)
    year: int = Field(ge=1950, le=2100)
    date: dt.date | None = None
    shift: str | None = Field(default=None, min_length=1, max_length=50)
    paper_code: str | None = Field(default=None, min_length=1, max_length=50)
    source_name: str = Field(min_length=1, max_length=200)
    key_prefix: str = Field(min_length=1, max_length=200)
    text_source: str = Field(min_length=1, max_length=300)
    answer_source: str = Field(min_length=1, max_length=300)


class BundleQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    key: str = Field(min_length=1, max_length=300)
    number: int = Field(ge=1, le=500)
    content: dict[str, Any]
    tags: dict[str, Any] = {}
    notes: dict[str, Any] = {}
    flags: dict[str, str] = {}
    blocking: list[str] = []  # names in ``flags`` stored as blocking: publish waits for review


class Bundle(BaseModel):
    model_config = ConfigDict(extra="ignore")

    paper: PaperInfo
    questions: list[BundleQuestion] = Field(max_length=500)


def read_bundle(folder: Path) -> Bundle:
    """The bundle in ``folder``; raises ``OSError`` or ``pydantic.ValidationError``."""
    return Bundle.model_validate_json((folder / "paper.json").read_bytes())


class _Pictures:
    """Turn ``{"kind": "image", "file": ...}`` into a stored picture, once per distinct file."""

    def __init__(self, folder: Path, storage: Storage | None, preview: bool) -> None:
        self.folder = folder.resolve()
        self.storage = storage
        self.preview = preview
        self.saved: dict[str, UUID] = {}

    def asset(self, session: Session, actor: Principal, name: str) -> UUID:
        path = (self.folder / name).resolve()
        if not path.is_relative_to(self.folder) or not path.is_file():
            raise ValidationFailed("A picture is missing from the bundle.", code="PICTURE_MISSING")
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if digest in self.saved:
            return self.saved[digest]
        try:
            picture = clean_image(data)
        except (ImageInvalid, ImageTooLarge) as exc:
            raise ValidationFailed("A picture cannot be used.", code="PICTURE_REFUSED") from exc
        if self.preview:
            target = new_id()
        elif self.storage is None:
            raise ValidationFailed("No storage to keep pictures in.", code="STORAGE_REQUIRED")
        else:
            target = create_image(session, actor, self.storage, picture).id
        self.saved[digest] = target
        return target

    def swap(self, session: Session, actor: Principal, blocks: Any) -> None:
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("kind") == "image" and "file" in block:
                block["asset_id"] = str(self.asset(session, actor, str(block.pop("file"))))
            for row in block.get("rows") or []:
                for cell in row if isinstance(row, list) else []:
                    self.swap(session, actor, cell)
            for item in block.get("items") or []:
                self.swap(session, actor, item)

    def swap_all(self, session: Session, actor: Principal, content: dict[str, Any]) -> None:
        for part in ("stem", "assertion", "reason", "solution"):
            self.swap(session, actor, content.get(part))
        for group in ("options", "left", "right", "statements"):
            for entry in content.get(group) or []:
                if isinstance(entry, dict):
                    self.swap(session, actor, entry.get("content"))


class _Labels:
    """Syllabus labels by name, only where the Master's catalogue already has them."""

    def __init__(self, org: UUID) -> None:
        self.org = org
        self.seen: dict[tuple[str, UUID | None, str], UUID | None] = {}

    def _find(self, session: Session, kind: str, parent: UUID | None, name: object) -> UUID | None:
        if not isinstance(name, str) or not name.strip():
            return None
        try:
            key = name_key(name)
        except ValidationFailed:
            return None
        if (kind, parent, key) not in self.seen:
            try:
                found = catalogue_match(session, self.org, kind, parent, key)
            except Conflict:
                found = None
            self.seen[kind, parent, key] = found
        return self.seen[kind, parent, key]

    def metadata(self, session: Session, tags: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
        meta: dict[str, Any] = {}
        missing: list[str] = []
        level = str(tags.get("class") or "").strip()
        roman = _ROMAN.get(level, level)
        root = None
        for name in (f"Class {level}", level, f"Class {roman}", roman, f"{level}th"):
            root = root or self._find(session, "CLASS", None, name)
        chain = [("class_id", root, "class")]
        subject = self._find(session, "SUBJECT", root, tags.get("subject")) if root else None
        chain.append(("subject_id", subject, "subject"))
        chapter = self._find(session, "CHAPTER", subject, tags.get("chapter")) if subject else None
        chain.append(("chapter_id", chapter, "chapter"))
        topic = self._find(session, "TOPIC", chapter, tags.get("topic")) if chapter else None
        chain.append(("topic_id", topic, "topic"))
        for field, found, label in chain:
            if found is not None:
                meta[field] = str(found)
            elif tags.get(label):
                missing.append(label)
        concepts: list[str] = []
        given = tags.get("concepts")
        names: list[Any] = given if isinstance(given, list) else []
        for name in names[:5]:
            found = self._find(session, "CONCEPT", subject, name) if subject else None
            if found is not None and str(found) not in concepts:
                concepts.append(str(found))
        if concepts:
            meta["primary_concept_id"] = concepts[0]
            if len(concepts) > 1:
                meta["secondary_concept_ids"] = concepts[1:]
        elif names:
            missing.append("concepts")
        difficulty = tags.get("difficulty")
        if (
            isinstance(difficulty, int)
            and not isinstance(difficulty, bool)
            and 1 <= difficulty <= 10
        ):
            meta["difficulty"] = difficulty
        if tags.get("bloom") in bloom_keys():
            meta["bloom_level"] = tags["bloom"]
        return meta, missing


def _paper_metadata(paper: PaperInfo, exam: UUID, source: UUID) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "is_pyq": True,
        "exam_id": str(exam),
        "exam_year": paper.year,
        "source_id": str(source),
        "source_note": f"{paper.text_source}. Answer: {paper.answer_source}."[:500],
    }
    if paper.date is not None:
        meta["exam_date"] = paper.date.isoformat()
    if paper.shift:
        meta["exam_shift"] = paper.shift
    if paper.paper_code:
        meta["paper_code"] = paper.paper_code
    return meta


def _one(
    session: Session,
    actor: Principal,
    question: BundleQuestion,
    common: dict[str, Any],
    labels: _Labels,
    pictures: _Pictures,
    batch: UUID,
    preview: bool,
    report: dict[str, Counter[str]],
) -> None:
    content = json.loads(json.dumps(question.content))  # never change the caller's copy
    pictures.swap_all(session, actor, content)
    syllabus, missing = labels.metadata(session, question.tags)
    content["metadata"] = {**syllabus, **common}
    content.setdefault("language", "en")
    notes = dict(question.notes)
    flags = {name: note for name, note in question.flags.items()}
    if missing:
        notes["src.pyq.tags"] = {
            k: question.tags.get(k) for k in ("class", "subject", "chapter", "topic", "concepts")
        }
        flags["pyq_tags_unmatched"] = "Not in the catalogue: " + ", ".join(missing)
        report["labels"]["unmatched"] += 1
    else:
        report["labels"]["matched"] += 1
    report["flags"].update(flags.keys())
    if preview:
        findings = content_findings(session, content)
    else:
        view = create_question(session, actor, content, idempotency_key=None, request_id=None)
        findings = view.findings
        target = view.master.id
        for key, value in notes.items():
            put_extra(session, actor, target, key, value, source="LOADER", batch_id=batch)
        for name, note in flags.items():
            value = {"blocking": name in question.blocking, "note": note[:200]}
            put_extra(
                session, actor, target, f"flag.{name}", value, source="LOADER", batch_id=batch
            )
        session.add(
            DatasetId(
                organization_id=actor.organization_id,
                kind="QUESTION",
                source_id=question.key,
                target_id=target,
                batch_id=BATCH,
            )
        )
    # Errors and gaps (such as a dropped question's missing answer): both stop publish-loaded.
    report["findings"].update(f.code for f in findings if f.level.value in ("error", "incomplete"))


def load_pyq(
    database: Database,
    folder: Path,
    *,
    storage: Storage | None = None,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Counter[str]]:
    """Load one bundle; a refused question does not stop the others. Safe to run again."""
    bundle = read_bundle(folder)
    paper = bundle.paper
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
    if org is None:
        raise MasterRequired
    report: dict[str, Counter[str]] = {
        "QUESTION": Counter(),
        "labels": Counter(),
        "flags": Counter(),
        "findings": Counter(),
        "refused": Counter(),
    }
    created = "would_create" if preview else "created"
    batch = uuid5(org, f"pyq:{paper.key_prefix}")
    with database.transaction(TenantContext(organization_id=org)) as session:
        actor = owner(session, org)
        require(actor, Action.CREATE_QUESTIONS)
        require(actor, Action.MANAGE_QUESTION_EXTRAS)
        require(actor, Action.USE_ASSETS)
        if preview:  # an exam that is already there keeps its own answer limits in the counts
            exam = find_exam(session, actor, paper.exam) or new_id()
            source = new_id()
        else:
            exam = find_or_add_exam(session, actor, paper.exam, paper.exam_short)
            source = find_or_add_source(session, actor, "PYQ_PAPER", paper.source_name)
        common = _paper_metadata(paper, exam, source)
        keys = [q.key for q in bundle.questions]
        done = set(
            session.scalars(
                select(DatasetId.source_id).where(
                    DatasetId.organization_id == org,
                    DatasetId.kind == "QUESTION",
                    DatasetId.source_id.in_(keys),
                )
            )
        )
        labels, pictures = _Labels(org), _Pictures(folder, storage, preview)
        for question in bundle.questions:
            if question.key in done:
                report["QUESTION"]["already_there"] += 1
                continue
            try:
                with session.begin_nested():
                    _one(session, actor, question, common, labels, pictures, batch, preview, report)
            except (Conflict, NotFound, ValidationFailed) as exc:
                report["QUESTION"]["refused"] += 1
                report["refused"][exc.code] += 1
            else:
                report["QUESTION"][created] += 1
                done.add(question.key)
        if progress:
            progress(f"{paper.source_name}: {dict(report['QUESTION'])}")
    return report
