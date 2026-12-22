"""Publish a draft that is ready, in one go (used by the dataset loader's ``publish-loaded``).

It takes the same four steps the screens take (send for review, pass QC, approve, publish) as the
person it is called for, so every rule, the publication checklist and every audit event apply. A
draft with any error or gap, or an open blocking flag, is left alone and the reason is returned.
"""

from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.etag import etag, flow_etag
from qbank.modules.questions.domain.workflow import State
from qbank.modules.questions.findings import Level
from qbank.modules.questions.service import approve, get_question, pass_qc, publish, submit


def publish_ready_draft(session: Session, principal: Principal, question_id: UUID) -> str:
    """ "published", or why not: "not_a_draft", "not_ready"."""
    view = get_question(session, principal, question_id)
    if view.version.state != State.DRAFT.value:
        return "not_a_draft"
    if any(f.level in (Level.ERROR, Level.INCOMPLETE) for f in view.findings):
        return "not_ready"
    view = submit(
        session, principal, question_id, if_match=etag(view.revision.revision), request_id=None
    )
    for step in (pass_qc, approve, publish):
        view = step(
            session,
            principal,
            question_id,
            if_match=flow_etag(view.version.flow_revision),
            request_id=None,
        )
    return "published"
