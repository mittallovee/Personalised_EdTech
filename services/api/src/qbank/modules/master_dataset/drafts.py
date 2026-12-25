"""L-07. Load drafts in the Master using the same services as the editor."""

from collections import Counter
from collections.abc import Callable, Iterator
from itertools import batched
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.etag import etag
from qbank.core.permissions import Action, require
from qbank.core.storage import Storage
from qbank.core.tenancy import TenantContext
from qbank.modules.assets.public import image_digests
from qbank.modules.master_dataset.loader import Run, load_structure, owner, prepare_structure
from qbank.modules.master_dataset.mapping import TYPES, Mapped, map_question
from qbank.modules.master_dataset.markdown import convert
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.master_dataset.pictures import Pictures
from qbank.modules.master_dataset.reader import (
    SourceQuestion,
    decoded,
    question_count,
    read_questions,
)
from qbank.modules.master_dataset.structure import chapter_class
from qbank.modules.master_dataset.tags import Tag, read_tags, topic_index
from qbank.modules.master_dataset.uploads import Upload, Uploads
from qbank.modules.questions.public import (
    DEFAULT_RULES,
    Finding,
    check_storable,
    checkpoint_passage,
    create_question,
    get_passage,
    put_extra,
    save_passage,
    validate_content,
)
from qbank.modules.taxonomy.public import (
    CreateConcept,
    bloom_keys,
    catalogue_match,
    create_concept,
    look_up,
    name_key,
)

type Report = dict[str, Counter[str]]


def _concept(session: Session, actor: Principal, run: Run, subject: UUID, name: str) -> UUID | None:
    """The concept of this name under the subject: found, or made (not in a preview)."""
    key = name_key(name)
    if (subject, key) in run.made:
        return run.made[subject, key]
    found: UUID | None = None
    try:
        found = catalogue_match(session, run.org, "CONCEPT", subject, key)
        if found is None and not run.preview:
            body = CreateConcept.model_validate({"subject_id": subject, "name": name})
            with session.begin_nested():
                found = create_concept(
                    session, actor, body, idempotency_key=None, request_id=None
                ).id
    except ValidationError, Conflict, NotFound, ValidationFailed:
        found = None
    run.made[subject, key] = found
    return found


def metadata(
    src: SourceQuestion,
    run: Run,
    session: Session | None = None,
    actor: Principal | None = None,
) -> dict[str, Any]:
    """Prefer the chapter's branch. Never resolve a keyword across subject UUIDs."""
    result: dict[str, Any] = {}
    tag = run.tags.get(src.question_id)
    chapter = run.nodes.get(f"chapter:{src.chapter_id}") if src.chapter_id is not None else None
    label = chapter_class(src.class_level)
    subject = run.nodes.get(f"subject:{src.subject_id}:{label}")
    root = run.nodes.get(f"class:{label}")
    if chapter and chapter in run.parents:
        result["chapter_id"] = str(chapter)
        subject = run.parents[chapter]
    if subject:
        result["subject_id"] = str(subject)
        root = run.parents.get(subject)
    if root:
        result["class_id"] = str(root)
    words = decoded(src.concepts_json)
    choices: list[str] = []
    if subject and isinstance(words, list):
        for word in words:
            if not isinstance(word, str):
                continue
            concept = run.concepts.get(" ".join(word.split()).casefold())
            if concept and run.parents.get(concept) == subject and str(concept) not in choices:
                choices.append(str(concept))
                if len(choices) == 5:
                    break
    if tag is not None and subject and session is not None and actor is not None:
        chosen: list[str] = []
        for name in (tag.primary, *tag.secondary):
            concept = _concept(session, actor, run, subject, name) if name else None
            if concept is not None and str(concept) not in chosen:
                chosen.append(str(concept))
        if chosen:  # the tags are newer than the dataset's keyword rules
            choices = chosen[:5]
        topic = run.topics.get((src.chapter_id or "", " ".join(tag.topic.split()).casefold()))
        topic_node = run.nodes.get(topic) if topic else None
        if topic_node and run.parents.get(topic_node) == chapter:
            result["topic_id"] = str(topic_node)
    if choices:
        result["primary_concept_id"] = choices[0]
        if len(choices) > 1:
            result["secondary_concept_ids"] = choices[1:]
    difficulty = tag.difficulty if tag and tag.difficulty else src.difficulty
    if isinstance(difficulty, int) and not isinstance(difficulty, bool) and 1 <= difficulty <= 10:
        result["difficulty"] = difficulty
    bloom = tag.bloom if tag and tag.bloom in bloom_keys() else src.bloom_level
    if bloom in bloom_keys():
        result["bloom_level"] = bloom
    return result


def _attach(
    session: Session,
    actor: Principal,
    run: Run,
    src: SourceQuestion,
    images: Uploads,
    mapped: Mapped,
) -> None:
    if not src.passage_id:
        return
    passage = run.passages.get(src.passage_id)
    if not passage:
        mapped.flag("passage_unlinked")
        return
    # A question pins a frozen passage revision, never the passage or its working copy.
    pin = passage
    if not run.preview:
        view = get_passage(session, actor, passage)
        frozen = view.latest_checkpoint
        if frozen is None:
            revision = view.revision
            original, _ = convert(src.passage_text, lambda _: None)
            if revision.revision != 1 or revision.content["body"] != original:
                mapped.flag("passage_unlinked")
                return
            body, _ = convert(src.passage_text, images.ids.get)
            if body != original:
                view = save_passage(
                    session,
                    actor,
                    passage,
                    {**revision.content, "body": body},
                    if_match=etag(revision.revision),
                )
            _, frozen = checkpoint_passage(
                session, actor, passage, if_match=etag(view.revision.revision), request_id=None
            )
        pin = frozen.id
    mapped.content["context"] = {"passage_revision_id": str(pin), "ordinal": src.ordinal}


def tag_note(tag: Tag) -> str:
    """Which AI tagged it and how sure it was. Unnamed files came from the first tagger."""
    return f"{tag.tagger or 'gpt-6.3-astra'} confidence={tag.confidence:.2f}"


def _one(
    session: Session,
    actor: Principal,
    run: Run,
    src: SourceQuestion,
    images: Uploads,
    report: Report,
) -> None:
    mapped = map_question(src, images.ids.get)
    if src.picture_ids() - images.ids.keys():
        mapped.flag("picture_refused")
    mapped.content["metadata"] = metadata(src, run, session, actor)
    mapped.content["language"] = "en"
    tag = run.tags.get(src.question_id)
    if tag is not None:
        mapped.put("qc.ai_tag", tag_note(tag))
    mapped.put("src.section", src.section)
    mapped.put("src.has_diagram", src.has_diagram)
    prerequisites = decoded(src.prerequisites_json)
    value = src.prerequisites_json if prerequisites is None else prerequisites
    mapped.put("src.prerequisites", value)
    _attach(session, actor, run, src, images, mapped)
    kind = src.question_type
    report["types"][kind if kind in TYPES or kind == "PARA" else "UNKNOWN"] += 1
    report["rules"].update(mapped.rules)
    report["flags"].update(mapped.flags.keys())
    findings: list[Finding]
    if run.preview:
        check_storable(mapped.content, DEFAULT_RULES)
        findings = validate_content(mapped.content)
    else:
        view = create_question(
            session, actor, mapped.content, idempotency_key=None, request_id=None
        )
        findings = view.findings
        target = view.master.id
        extras = mapped.extras | {"flag." + k: v for k, v in mapped.flags.items()}
        for key, value in extras.items():
            put_extra(
                session,
                actor,
                target,
                key,
                value,
                source="LOADER",
                batch_id=uuid5(run.org, f"dataset:{run.batch}"),
            )
        run.remember(session, actor, "QUESTION", src.question_id, target)
    report["findings"].update(f.code for f in findings)


def _resume(session: Session, run: Run, images: Uploads) -> set[str]:
    # Use the live subject of saved concepts even if someone has edited the catalogue.
    refs = look_up(session, [*run.nodes.values(), *run.concepts.values()])
    for key, ref in refs.items():
        parent = ref.subject_id if ref.kind == "CONCEPT" else ref.parent_id
        if parent and ref.state == "ACTIVE":
            run.parents[key] = parent
        else:
            run.parents.pop(key, None)
    saved = select(DatasetId.source_id, DatasetId.target_id).where(
        DatasetId.organization_id == run.org
    )
    hashes = image_digests(session, run.org)
    for source, target in session.execute(saved.where(DatasetId.kind == "ASSET")):
        images.ids[source] = str(target)
        images.cleaned[hashes[target]] = target
    return set(session.scalars(saved.where(DatasetId.kind == "QUESTION")))


def _load_chunk(
    session: Session,
    run: Run,
    images: Uploads,
    jobs: Iterator[Upload],
    rows: list[SourceQuestion],
    report: Report,
) -> None:
    actor = owner(session, run.org)
    require(actor, Action.USE_ASSETS)
    require(actor, Action.CREATE_QUESTIONS)
    require(actor, Action.MANAGE_QUESTION_EXTRAS)
    images.store(session, actor, run, jobs)
    for src in rows:
        try:
            with session.begin_nested():
                key = src.question_id
                if not key or len(key.encode()) > 2000 or "\x00" in key:
                    raise ValidationFailed("Invalid id.", code="invalid_id")
                _one(session, actor, run, src, images, report)
        except (Conflict, NotFound, ValidationFailed) as exc:
            report["skipped"][exc.code] += 1
            report["QUESTION"]["skipped"] += 1
        else:
            report["QUESTION"]["would_create" if run.preview else "created"] += 1


def load_dataset(
    database: Database,
    source: Path,
    batch: int,
    *,
    pictures: Path | None = None,
    tags: Path | None = None,
    storage: Storage | None = None,
    limit: int | None = None,
    only_chapter: str | None = None,
    text_only: bool = False,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> Report:
    """With archives, always finish structure first. The limit then counts questions."""
    if pictures is None:
        return load_structure(
            database, source, batch, limit=limit, preview=preview, progress=progress
        )
    archives = Pictures(pictures)
    if not preview and (not archives.index or storage is None):
        raise ValueError("PICTURES_REQUIRED")
    total = question_count(source, only_chapter, text_only)
    if limit is not None:
        total = min(limit, total)
    run, report = prepare_structure(database, source, batch, preview=preview, progress=progress)
    if tags is not None:
        run.tags = read_tags(tags)
        run.topics = topic_index(source)
    created = "would_create" if preview else "created"
    counts = report["QUESTION"] = Counter({created: 0, "already_there": 0, "skipped": 0})
    assets = report["ASSET"] = Counter(
        {created: 0, "referenced": 0, "found": 0, "picture_refused": 0}
    )
    for key in ("types", "flags", "rules", "findings"):
        report[key] = Counter()
    try:
        images = Uploads(archives, storage, assets)
        context = TenantContext(organization_id=run.org)
        with database.transaction(context) as session:
            actor = owner(session, run.org)
            require(actor, Action.USE_ASSETS)
            saved = _resume(session, run, images)
        done = 0
        rows = read_questions(source, limit, only_chapter, text_only)
        for chunk in batched(rows, 100, strict=False):
            pending = [s for s in chunk if s.question_id not in saved]
            counts["already_there"] += len(chunk) - len(pending)
            if pending:
                jobs = images.prepare(pending)
                with database.transaction(context) as session:
                    _load_chunk(session, run, images, jobs, pending, report)
            done += len(chunk)
            if progress:
                progress(
                    f"questions {done}/{total} ({created}={counts[created]}, "
                    f"already_there={counts['already_there']}, skipped={counts['skipped']}, "
                    f"picture_refused={assets['picture_refused']})"
                )
    finally:
        archives.close()
    return report
