"""Gathering published questions for export (Q-06): who may, what can be written, and the record."""

from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound, ValidationFailed
from qbank.core.latexmathml import UnsupportedLatex
from qbank.core.permissions import Action, require
from qbank.core.storage import Storage
from qbank.modules.assets.public import read_image
from qbank.modules.audit.public import record_event
from qbank.modules.questions import service
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.export_html import page_html, question_html
from qbank.modules.questions.passage_lookup import checkpoint_bodies, pinned_passage

MOST_QUESTIONS = 100
MOST_BYTES = 20_000_000  # pictures travel inside the page


def export(
    session: Session,
    principal: Principal,
    storage: Storage,
    question_ids: list[UUID],
    *,
    request_id: str | None,
) -> str:
    require(principal, Action.EXPORT_QUESTIONS)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such question.")
    ids = list(dict.fromkeys(question_ids))
    pages: list[str] = []
    problems: list[dict[str, str]] = []
    size = 0
    for question_id in ids:
        view = service.get_question(session, principal, question_id)
        content = view.shown.content
        code = view.master.code
        why: str | None = None
        pin = pinned_passage(content)
        passages = checkpoint_bodies(session, [pin] if pin else [])
        if State(view.version.state) is not State.PUBLISHED or view.master.archived_at:
            why = "It is not published (or has a correction in progress, or is archived)."
        elif pin and pin not in passages:
            why = "Its passage could not be found."
        else:
            try:
                page = question_html(
                    len(pages) + 1,
                    code,
                    content,
                    lambda asset_id: read_image(session, storage, asset_id),
                    passages[pin] if pin else None,
                )
            except UnsupportedLatex as unsupported:
                why = f"An equation uses something that cannot be written as MathML: {unsupported}"
            else:
                pages.append(page)
                size += len(page)
                if size > MOST_BYTES:
                    raise ValidationFailed(
                        "The file would be too large. Choose fewer questions.",
                        code="EXPORT_TOO_LARGE",
                    )
        if why:
            problems.append({"question_id": str(question_id), "code": code, "reason": why})
    if problems:
        raise ValidationFailed(
            "Some questions cannot be exported, so nothing was. Remove or fix them.",
            code="EXPORT_REFUSED",
            details={"problems": problems},
        )
    record_event(
        session,
        action="QUESTIONS_EXPORTED",
        entity_type="organization",
        entity_id=organization_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=None,
        after={"format": "QBG_HTML", "question_ids": [str(i) for i in ids]},
    )
    return page_html(pages)
