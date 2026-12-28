"""Put new text on a question that is still exactly as it was written (L-07, ``correct-loaded``).

A question somebody has edited is left alone. Text that is exactly what the earlier converter wrote
is not an edit: it came from a run of this command. A published version never changes: the new text
goes out as the next version, through the same steps the screens take, so every rule, the
publication checklist and every audit event apply. Labels, answer and code stay as they are.
"""

from collections.abc import Collection, Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.codes import normalize_code
from qbank.core.errors import ValidationFailed
from qbank.core.etag import etag, flow_etag
from qbank.core.permissions import Action, require
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.image_checks import image_ids
from qbank.modules.questions.models import QuestionMaster
from qbank.modules.questions.quick_publish import publish_ready_draft
from qbank.modules.questions.service import (
    get_question,
    list_revisions,
    save_working_revision,
    start_correction,
)

_TEXT_PARTS = (
    "stem",
    "statements",
    "assertion",
    "reason",
    "left",
    "right",
    "options",
    "solution",
)


def ids_by_code(session: Session, principal: Principal, codes: Collection[str]) -> dict[str, UUID]:
    """The questions of this coaching that have these codes. Unknown codes are left out."""
    require(principal, Action.CREATE_QUESTIONS)
    rows = session.execute(
        select(QuestionMaster.code, QuestionMaster.id).where(
            QuestionMaster.organization_id == principal.organization_id,
            QuestionMaster.code.in_([normalize_code(code) for code in codes]),
        )
    )
    return {code: question for code, question in rows}


def _edited(
    session: Session,
    principal: Principal,
    question_id: UUID,
    content: Mapping[str, Any],
    earlier: Mapping[str, Any],
) -> bool:
    """Has a person changed the text since it was first saved, or started a later version?

    The latest text being what the earlier converter wrote shows an earlier run of this command,
    not a person. A published question keeps its first version, so one first saved with today's
    text is known never to have had such a run. A draft is saved over, so it keeps no such record.
    """
    _, rows = list_revisions(session, principal, question_id)
    version, latest = rows[0]  # newest first
    first = rows[-1][1]
    changed = first.revision != 1 or any(
        other.number != 1 or revision.content != first.content for other, revision in rows
    )
    if not changed:
        return False
    open_correction = version.state == State.DRAFT.value and version.number != 1
    ours = (
        not open_correction
        and any(first.content.get(k) != content.get(k) for k in _TEXT_PARTS)
        and all(latest.content.get(k) == earlier.get(k) for k in _TEXT_PARTS)
    )
    return not ours


def replace_untouched_text(
    session: Session,
    principal: Principal,
    question_id: UUID,
    content: Mapping[str, Any],
    *,
    earlier: Mapping[str, Any],
) -> str:
    """Take the text parts of ``content``. Returns "corrected" (published again), "draft_updated",
    "unchanged", or why not: "archived", "edited", "shape_differs", "pictures_differ".

    ``earlier`` is what the converter before this one made of the same source. A draft of a later
    version is somebody's correction in progress, so it is never touched on the strength of that.
    Run it inside a savepoint: if the new version cannot be published it raises ``not_ready``.
    """
    view = get_question(session, principal, question_id)
    current = view.revision.content
    changed = {
        key: content[key]
        for key in _TEXT_PARTS
        if key in content and content[key] != current.get(key)
    }
    if not changed:
        return "unchanged"
    if view.master.archived_at is not None:
        return "archived"
    state = view.version.state
    if state not in (State.DRAFT.value, State.PUBLISHED.value) or _edited(
        session, principal, question_id, content, earlier
    ):
        return "edited"
    if any(content.get(key) != current.get(key) for key in ("question_type", "answer")) or any(
        (key in content) != (key in current) for key in _TEXT_PARTS
    ):
        return "shape_differs"
    new = {**current, **changed}
    if image_ids(new) != image_ids(current):
        return "pictures_differ"
    if state == State.PUBLISHED.value:
        view = start_correction(
            session,
            principal,
            question_id,
            if_match=flow_etag(view.version.flow_revision),
            request_id=None,
        )
    save_working_revision(
        session, principal, question_id, new, if_match=etag(view.revision.revision)
    )
    if state == State.DRAFT.value:
        return "draft_updated"
    if publish_ready_draft(session, principal, question_id) != "published":
        raise ValidationFailed("The corrected question cannot be published.", code="not_ready")
    return "corrected"
