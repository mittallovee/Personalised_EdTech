"""Who may take a workflow step (M4 design note §5). The only place these rules live.

The pure table in ``workflow.py`` says which step a state allows and which right it needs. This
file turns a right into a yes or no for one person. It uses the ``Principal``, reloaded from the
database on every request, so a grant that was just removed stops working on the next request
(B-10); nothing a client sends is consulted.

A coaching may also require that the reviewer differ from the author (E-03, M8 design note §6.1):
then ``barred`` is the person who submitted the version, and they hold neither the QC nor the
approve right on it. They may still withdraw it, and publish it once others have reviewed it. The
*Read* rules (§5) are not here: they belong to the queries, where a hidden question must not be
found at all.
"""

from uuid import UUID

from qbank.core.auth import Principal
from qbank.core.permissions import Action, Grant, has_grant, is_allowed, may_access_draft
from qbank.modules.questions.domain.workflow import Needs, State, Step, find_transition

_GRANT_FOR: dict[Needs, Grant] = {
    Needs.QC: Grant.QC,
    Needs.APPROVE: Grant.APPROVE,
    Needs.PUBLISH: Grant.PUBLISH,
}


# The rights a submitter loses on their own version when the reviewer must differ (M8-D1).
REVIEW_NEEDS = frozenset({Needs.QC, Needs.APPROVE})


def holds(
    principal: Principal, needs: Needs, *, author_id: UUID, barred: UUID | None = None
) -> bool:
    """Does this person hold the right a step needs, on a question written by ``author_id``?

    ``barred`` is the person who may not review this version (its submitter, when the coaching
    requires a different reviewer), or None."""
    # Someone with no role in the coaching (removed or suspended) holds nothing, whatever grants
    # a stale record still lists; a platform admin holds everything only while acting in it.
    if not is_allowed(principal, Action.CREATE_QUESTIONS):
        return False
    if needs is Needs.EDIT:
        return may_access_draft(principal, author_id)
    if needs in REVIEW_NEEDS and barred is not None and principal.user_id == barred:
        return False
    return has_grant(principal, _GRANT_FOR[needs])


def is_barred_reviewer(principal: Principal, needs: Needs, *, barred: UUID | None) -> bool:
    """True when this person would hold the right but is the submitter the rule bars (E-03)."""
    return (
        needs in REVIEW_NEEDS
        and barred is not None
        and principal.user_id == barred
        and is_allowed(principal, Action.CREATE_QUESTIONS)
        and has_grant(principal, _GRANT_FOR[needs])
    )


def may_take_step(
    principal: Principal,
    state: State,
    step: Step,
    *,
    author_id: UUID,
    barred: UUID | None = None,
) -> bool:
    """May this person take this step on a version that is in this state?"""
    transition = find_transition(state, step)
    if transition is None:
        return False
    return holds(principal, transition.needs, author_id=author_id, barred=barred)
