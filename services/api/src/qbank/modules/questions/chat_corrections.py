"""M14 14m (M14-D11): read questions out for work done in the chat, and put the answers back.

``packet_item`` is what a work packet holds for one question: its code, state, current text, flags
and registered labels. ``apply_correction`` takes one item of a corrections file back in through
the same steps the screens use: a published question gets a new draft version, a draft is edited
in place, a question under review is left alone. Nothing is ever published or marked as checked by
a person; every change is recorded as the chat's (``qc.by``) and an answer it changed is marked
``AI_SOLVED`` (never ``HUMAN_CHECKED``).
"""

from collections.abc import Collection
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.etag import etag, flow_etag
from qbank.core.permissions import Action, require
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.extras import delete_extra, put_extra
from qbank.modules.questions.extras_filter import ExtraFilter, conditions
from qbank.modules.questions.extras_registry import FLAG_PREFIX, LABELS
from qbank.modules.questions.image_checks import image_ids
from qbank.modules.questions.models import QuestionExtra, QuestionMaster
from qbank.modules.questions.service import get_question, save_working_revision, start_correction

# The parts of a question's text the chat may change, and the labels in its metadata.
PARTS = (
    "stem",
    "options",
    "answer",
    "solution",
    "video_solution_url",
    "statements",
    "assertion",
    "reason",
    "left",
    "right",
)
METADATA = (
    "class_id",
    "subject_id",
    "chapter_id",
    "topic_id",
    "subtopic_id",
    "primary_concept_id",
    "secondary_concept_ids",
    "difficulty",
    "bloom_level",
)
BY = "claude-chat"
UNSURE_FLAG = "unsure"


@dataclass(frozen=True)
class Correction:
    """One item of a corrections file, already checked for its shape."""

    parts: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    labels: dict[str, Any] = field(default_factory=dict)
    resolve_flags: tuple[str, ...] = ()
    unsure: str = ""  # a note: the chat was not sure, so it says so instead of guessing
    reason: str = ""


def find_for_packet(
    session: Session,
    principal: Principal,
    extras: ExtraFilter,
    *,
    chapter_ids: Collection[UUID] = (),
    after: UUID | None = None,
    limit: int,
) -> list[UUID]:
    """Questions of the coaching that match the filter (and are in one of the chapters), by id."""
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    found: list[UUID] = []
    query = (
        select(QuestionMaster.id)
        .where(
            QuestionMaster.organization_id == principal.organization_id,
            QuestionMaster.archived_at.is_(None),
            *conditions(extras),
        )
        .order_by(QuestionMaster.id)
    )
    if after is not None:
        query = query.where(QuestionMaster.id > after)
    wanted = {str(chapter) for chapter in chapter_ids}
    for master_id in session.scalars(query.execution_options(yield_per=200)):
        if wanted:
            meta = get_question(session, principal, master_id).revision.content.get("metadata")
            if not isinstance(meta, dict) or str(meta.get("chapter_id")) not in wanted:
                continue
        found.append(master_id)
        if len(found) >= limit:
            break
    return found


def packet_item(session: Session, principal: Principal, question_id: UUID) -> dict[str, Any]:
    """What the chat needs to work on one question: its text as it stands now, its flags and its
    registered labels. Free notes are left out."""
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    view = get_question(session, principal, question_id)
    rows = session.execute(
        select(QuestionExtra.key, QuestionExtra.value)
        .where(QuestionExtra.master_id == question_id)
        .order_by(QuestionExtra.key)
    ).all()
    flags = {key[len(FLAG_PREFIX) :]: value for key, value in rows if key.startswith(FLAG_PREFIX)}
    labels = {key: value for key, value in rows if key in LABELS}
    return {
        "code": view.master.code,
        "state": view.version.state,
        "content": view.revision.content,
        "flags": flags,
        "labels": labels,
    }


def apply_correction(
    session: Session, principal: Principal, question_id: UUID, correction: Correction
) -> str:
    """Apply one correction. Returns "draft_updated", "correction_started" or "labels_only", or
    why it was left alone: "archived", "in_review", "pictures_differ". Run it in a savepoint."""
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    view = get_question(session, principal, question_id)
    if view.master.archived_at is not None:
        return "archived"
    current = view.revision.content
    new = {**current, **correction.parts}
    if correction.metadata:
        meta = current.get("metadata")
        new["metadata"] = {**(meta if isinstance(meta, dict) else {}), **correction.metadata}
    outcome = "labels_only"
    if new != current:
        state = view.version.state
        if state not in (State.DRAFT.value, State.CHANGES_REQUESTED.value, State.PUBLISHED.value):
            return "in_review"
        if image_ids(new) != image_ids(current):
            return "pictures_differ"
        outcome = "draft_updated"
        if state == State.PUBLISHED.value:
            view = start_correction(
                session,
                principal,
                question_id,
                if_match=flow_etag(view.version.flow_revision),
                request_id=None,
            )
            outcome = "correction_started"
        save_working_revision(
            session, principal, question_id, new, if_match=etag(view.revision.revision)
        )
    for key, value in correction.labels.items():
        put_extra(session, principal, question_id, key, value, source="AI")
    if "answer" in correction.parts:
        put_extra(session, principal, question_id, "answer.basis", "AI_SOLVED", source="AI")
    for name in correction.resolve_flags:
        if session.get(
            QuestionExtra, (view.master.organization_id, question_id, FLAG_PREFIX + name)
        ):
            delete_extra(session, principal, question_id, FLAG_PREFIX + name)
    if correction.unsure:
        note = {"blocking": False, "note": correction.unsure}
        put_extra(session, principal, question_id, FLAG_PREFIX + UNSURE_FLAG, note, source="AI")
    put_extra(session, principal, question_id, "qc.by", BY, source="AI")
    if correction.reason:
        put_extra(session, principal, question_id, "qc.reason", correction.reason, source="AI")
    return outcome


# The names other modules use (through ``questions.public``).
CORRECTABLE_PARTS = PARTS
CORRECTABLE_METADATA = METADATA
