"""Who may do what (M2 design note §3). The only place these rules live; tested as a table (T13).

Every decision uses the ``Principal``, which is reloaded from the database on every request, so a
role or grant that was just removed stops working on the very next request (B-10). Nothing a
client sends (role, grant, coaching ID) is ever consulted.
"""

from enum import StrEnum
from uuid import UUID

from qbank.core.auth import Principal
from qbank.core.errors import PermissionDenied


class Role(StrEnum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    FACULTY = "FACULTY"


class Grant(StrEnum):
    """Extra rights for faculty. Owner and admins hold all of them implicitly."""

    QC = "QC"
    APPROVE = "APPROVE"
    PUBLISH = "PUBLISH"
    EDIT_OTHERS = "EDIT_OTHERS"
    MANAGE_AI_PROMPTS = "MANAGE_AI_PROMPTS"


class Action(StrEnum):
    VIEW_MEMBERS = "VIEW_MEMBERS"
    # Invite/remove faculty, set faculty grants, make a faculty reset link.
    MANAGE_FACULTY = "MANAGE_FACULTY"
    # Invite an admin, promote/demote/remove admins, make an admin reset link.
    MANAGE_ADMINS = "MANAGE_ADMINS"
    TRANSFER_OWNERSHIP = "TRANSFER_OWNERSHIP"
    VIEW_AUDIT_LOG = "VIEW_AUDIT_LOG"
    # Platform only: create/rename/suspend coachings, make an Owner's reset link.
    MANAGE_COACHINGS = "MANAGE_COACHINGS"
    # Read the syllabus, exams, sources and other lists a question refers to (M3).
    VIEW_CATALOGUES = "VIEW_CATALOGUES"
    # Add, rename and retire syllabus items, exams and sources; import them (M3).
    MANAGE_CATALOGUES = "MANAGE_CATALOGUES"
    # Start a question or passage (M3). Opening someone else's draft: see ``may_access_draft``.
    CREATE_QUESTIONS = "CREATE_QUESTIONS"
    # Archive or restore a question someone else wrote (faculty may do it for their own).
    ARCHIVE_ANY_QUESTION = "ARCHIVE_ANY_QUESTION"
    # Download published questions with their answers as a file (Q-06).
    EXPORT_QUESTIONS = "EXPORT_QUESTIONS"
    # Upload a picture for a question, and see the coaching's pictures (M3, D-07).
    USE_ASSETS = "USE_ASSETS"
    # Read and change the answer limits of the coaching (M3, D-03).
    MANAGE_ANSWER_RULES = "MANAGE_ANSWER_RULES"
    # Read and mark one's own in-app notifications (M4, I-01).
    USE_NOTIFICATIONS = "USE_NOTIFICATIONS"
    # Provider keys, models, budgets and the other AI settings of the coaching (M5, H-02, H-03).
    MANAGE_AI_SETTINGS = "MANAGE_AI_SETTINGS"
    # Run AI on questions, read the prompt library, keep personal prompts, see own usage (M5).
    USE_AI = "USE_AI"
    # Upload documents and see one's own uploads (M6, G-01).
    USE_INGEST = "USE_INGEST"
    # See, cancel and retry everyone's uploads; choose the extraction model (M6).
    MANAGE_INGEST = "MANAGE_INGEST"
    # Platform only: write the platform's default prompts (M5, H-13).
    MANAGE_PLATFORM_PROMPTS = "MANAGE_PLATFORM_PROMPTS"
    # Read and change the review rules of the coaching: reviewer must differ (M8, E-03).
    MANAGE_REVIEW_SETTINGS = "MANAGE_REVIEW_SETTINGS"
    # See how much space the coaching's uploads and pictures take (M13, G-10).
    VIEW_STORAGE = "VIEW_STORAGE"
    # Delete an uploaded original for good (M13 13c, M13-D4). Behind the flag original_deletion.
    PURGE_ORIGINAL = "PURGE_ORIGINAL"
    # Read and change the extras of a question: labels, flags and working notes (M14 14c, L-02).
    MANAGE_QUESTION_EXTRAS = "MANAGE_QUESTION_EXTRAS"


_ADMINS = frozenset({Role.OWNER, Role.ADMIN})
_EVERYONE = frozenset(Role)

# Which coaching roles may do each action inside their own coaching.
_ROLES_ALLOWED: dict[Action, frozenset[Role]] = {
    Action.VIEW_MEMBERS: _ADMINS,
    Action.MANAGE_FACULTY: _ADMINS,
    Action.MANAGE_ADMINS: frozenset({Role.OWNER}),
    Action.TRANSFER_OWNERSHIP: frozenset({Role.OWNER}),
    Action.VIEW_AUDIT_LOG: _ADMINS,
    Action.MANAGE_COACHINGS: frozenset(),
    Action.VIEW_CATALOGUES: _EVERYONE,
    Action.MANAGE_CATALOGUES: _ADMINS,
    Action.CREATE_QUESTIONS: _EVERYONE,
    Action.ARCHIVE_ANY_QUESTION: _ADMINS,
    Action.EXPORT_QUESTIONS: _ADMINS,
    Action.USE_ASSETS: _EVERYONE,
    Action.MANAGE_ANSWER_RULES: _ADMINS,
    Action.MANAGE_REVIEW_SETTINGS: _ADMINS,
    Action.USE_NOTIFICATIONS: _EVERYONE,
    Action.MANAGE_AI_SETTINGS: _ADMINS,
    Action.USE_AI: _EVERYONE,
    Action.USE_INGEST: _EVERYONE,
    Action.MANAGE_INGEST: _ADMINS,
    Action.MANAGE_PLATFORM_PROMPTS: frozenset(),
    Action.VIEW_STORAGE: _ADMINS,
    Action.PURGE_ORIGINAL: _ADMINS,
    Action.MANAGE_QUESTION_EXTRAS: _ADMINS,
}

# Platform admins may do these without acting in a coaching (they work on platform-level data).
_PLATFORM_LEVEL = frozenset(
    {Action.MANAGE_COACHINGS, Action.VIEW_AUDIT_LOG, Action.MANAGE_PLATFORM_PROMPTS}
)


def is_allowed(principal: Principal, action: Action) -> bool:
    # Platform admins have full authority inside the coaching they explicitly act in (A-06).
    acting = principal.acting_organization_id is not None
    if principal.is_platform_admin and (acting or action in _PLATFORM_LEVEL):
        return True
    return principal.role is not None and Role(principal.role) in _ROLES_ALLOWED[action]


def require(principal: Principal, action: Action) -> None:
    if not is_allowed(principal, action):
        raise PermissionDenied("You don't have permission to do this.")


def may_manage_member(principal: Principal, member_role: str) -> bool:
    """May invite a member with this role, or make them a new activation or reset link?

    Faculty: Owner and admins. Admins: the Owner. The Owner: only a platform admin acting in the
    coaching (nobody inside it can take over the Owner's account).
    """
    if Role(member_role) is Role.OWNER:
        return principal.is_platform_admin and principal.acting_organization_id is not None
    action = Action.MANAGE_ADMINS if Role(member_role) is Role.ADMIN else Action.MANAGE_FACULTY
    return is_allowed(principal, action)


def require_may_manage_member(principal: Principal, member_role: str) -> None:
    if not may_manage_member(principal, member_role):
        raise PermissionDenied("You don't have permission to do this.")


def has_grant(principal: Principal, grant: Grant) -> bool:
    if principal.is_platform_admin and principal.acting_organization_id is not None:
        return True
    if principal.role is not None and Role(principal.role) in _ADMINS:
        return True
    return grant in principal.grants


def may_see_review_queue(principal: Principal) -> bool:
    """The shared review queue and its counts: anyone who holds at least one review grant, which
    an admin, the Owner and a platform admin acting in the coaching hold implicitly (M4 §5)."""
    if not is_allowed(principal, Action.CREATE_QUESTIONS):
        return False
    return any(has_grant(principal, grant) for grant in (Grant.QC, Grant.APPROVE, Grant.PUBLISH))


def may_access_all_drafts(principal: Principal) -> bool:
    """Open drafts written by others: admins, and faculty with ``EDIT_OTHERS`` (M3 §6)."""
    return is_allowed(principal, Action.CREATE_QUESTIONS) and has_grant(
        principal, Grant.EDIT_OTHERS
    )


def may_access_draft(principal: Principal, author_id: UUID) -> bool:
    """Read or edit one draft: its author, or whoever may open all drafts.

    Someone with no role in the coaching (removed, suspended) may open nothing, not even their own.
    """
    if not is_allowed(principal, Action.CREATE_QUESTIONS):
        return False
    return principal.user_id == author_id or may_access_all_drafts(principal)


def may_archive_draft(principal: Principal, author_id: UUID) -> bool:
    """Archive or restore a question: its author, or an admin. The edit-others grant is not enough
    (M3 design note section 6)."""
    if not is_allowed(principal, Action.CREATE_QUESTIONS):
        return False
    return principal.user_id == author_id or is_allowed(principal, Action.ARCHIVE_ANY_QUESTION)
