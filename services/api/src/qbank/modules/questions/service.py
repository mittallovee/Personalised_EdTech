"""Starting and reading questions (M3 design note §5.1 and §6).

A question is a master (its permanent code), a version and revisions of the content. Saving a draft
with gaps is normal, so a save with findings is not an error; only unreadable or oversize content is
refused. Findings are computed from the content on every read and never stored.
"""

import copy
import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, tuple_
from sqlalchemy.orm import Session, aliased

from qbank.core.auth import Principal
from qbank.core.codes import normalize_code, reserve_code
from qbank.core.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from qbank.core.etag import etag, require_flow_if_match, require_if_match
from qbank.core.idempotency import claim
from qbank.core.ids import new_id
from qbank.core.permissions import (
    Action,
    is_allowed,
    may_access_all_drafts,
    may_access_draft,
    may_archive_draft,
    require,
)
from qbank.modules.assets.public import existing_image_ids
from qbank.modules.audit.public import record_event
from qbank.modules.notifications.public import notify
from qbank.modules.questions.bank_sync import sync_bank
from qbank.modules.questions.catalogue_checks import catalogue_ids, check_catalogue
from qbank.modules.questions.context_checks import check_pin, passage_pin
from qbank.modules.questions.domain.workflow import (
    EDITABLE_STATES,
    PRIVATE_STATES,
    ReturnReason,
    State,
    Step,
    Transition,
    allowed_steps,
    find_transition,
)
from qbank.modules.questions.domain.workflow_access import is_barred_reviewer, may_take_step
from qbank.modules.questions.duplicates import require_no_duplicate_blockers
from qbank.modules.questions.extras import copy_variant_labels
from qbank.modules.questions.extras_filter import ExtraFilter
from qbank.modules.questions.extras_filter import conditions as extras_conditions
from qbank.modules.questions.extras_flags import CODE as OPEN_BLOCKING_FLAG
from qbank.modules.questions.extras_flags import blocking_flags
from qbank.modules.questions.findings import Finding, Level
from qbank.modules.questions.image_checks import check_images, image_ids
from qbank.modules.questions.label_patch import patched_content
from qbank.modules.questions.label_snapshot import label_ids, snapshot_labels
from qbank.modules.questions.limits import effective_rules, exam_of
from qbank.modules.questions.models import (
    PublishedVersion,
    QuestionMaster,
    QuestionRevision,
    QuestionVersion,
    ReviewDecision,
    RevisionAsset,
)
from qbank.modules.questions.passage_lookup import checkpoint_ids
from qbank.modules.questions.picture_records import record_pictures
from qbank.modules.questions.review_settings import barred_reviewer
from qbank.modules.questions.rules import DEFAULT_RULES, Rules
from qbank.modules.questions.settings_service import load_overrides
from qbank.modules.questions.translation import NewLink, TranslationOf, add_link, translation_of
from qbank.modules.questions.validate import validate_content
from qbank.modules.taxonomy.public import look_up, names_of

ENTITY_TYPE = "question"

_PRIVATE = frozenset(state.value for state in PRIVATE_STATES)
_EDITABLE = frozenset(state.value for state in EDITABLE_STATES)


@dataclass(frozen=True, slots=True)
class QuestionView:
    """A question as read: its master, current version, working revision and the findings.

    While a version is in review, ``review_revision`` is the frozen revision the reviewers act on;
    what is shown and the findings are those of that revision, never of a working copy.
    """

    master: QuestionMaster
    version: QuestionVersion
    revision: QuestionRevision
    findings: list[Finding]
    review_revision: QuestionRevision | None = None
    translation: TranslationOf | None = None  # set when this question is a translation (D-13)
    variant: TranslationOf | None = None  # set when this question is a variant (M11, H-11)

    @property
    def shown(self) -> QuestionRevision:
        return self.review_revision or self.revision


def _organization_id(principal: Principal) -> UUID:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise NotFound("No such question.")
    return organization_id


def check_storable(content: dict[str, Any], rules: Rules) -> None:
    """Refuse content that cannot be stored; gaps and mistakes inside it are findings, not this."""
    try:
        size = len(json.dumps(content, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    except TypeError, ValueError:
        raise ValidationFailed(
            "The question has a value that is not plain data.", code="CONTENT_NOT_JSON"
        ) from None
    if size > rules.revision_bytes:
        raise ValidationFailed(
            f"This question is {size // 1024} KB; the limit is {rules.revision_bytes // 1024} KB.",
            code="CONTENT_TOO_LARGE",
        )


def create_question(
    session: Session,
    principal: Principal,
    content: dict[str, Any],
    *,
    idempotency_key: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
    link: NewLink | None = None,
) -> QuestionView:
    """Start a question: a new code, version 1 and a working revision holding ``content``.

    A retry with the ``idempotency_key`` of an earlier identical request returns that question.
    """
    require(principal, Action.CREATE_QUESTIONS)
    organization_id = _organization_id(principal)
    check_storable(content, rules)
    master_id = new_id()
    if idempotency_key is not None:
        master_id = claim(
            session,
            actor_user_id=principal.user_id,
            operation="create_question",
            key=idempotency_key,
            # The coaching is part of the request: a platform admin's key never reaches into
            # another coaching they acted in.
            body={"content": content, "organization_id": str(organization_id)},
            new_resource_id=master_id,
        )
        existing = session.get(QuestionMaster, master_id)
        if existing is not None:
            return _load(session, existing, rules)

    return _insert_question(session, principal, master_id, content, request_id, rules, link)


def save_as_variant(
    session: Session,
    principal: Principal,
    question_id: UUID,
    content: dict[str, Any] | None,
    *,
    idempotency_key: str | None,
    request_id: str | None,
) -> QuestionView:
    """Start a private variant of the version this person can open (L-06, D-12)."""
    require(principal, Action.CREATE_QUESTIONS)
    source = get_question(session, principal, question_id)
    if content is not None:
        check_storable(content, DEFAULT_RULES)

    master_id = new_id()
    if idempotency_key is not None:
        # Fingerprint the request. The source text and its labels can change between retries.
        claimed = claim(
            session,
            actor_user_id=principal.user_id,
            operation="save_as_variant",
            key=idempotency_key,
            body={
                "organization_id": str(_organization_id(principal)),
                "source_id": str(source.master.id),
                "content": content,
            },
            new_resource_id=master_id,
        )
        if claimed != master_id:
            return get_question(session, principal, claimed)

    shown = source.shown.content
    draft = dict(shown if content is None else content)
    if "language" in shown:
        draft["language"] = shown["language"]
    else:
        draft.pop("language", None)
    check_storable(draft, DEFAULT_RULES)
    link = NewLink.variant(source.master.id, source.version.number, shown)
    view = _insert_question(session, principal, master_id, draft, request_id, DEFAULT_RULES, link)
    copy_variant_labels(session, principal, source.master, view.master, request_id)
    return view


def _insert_question(
    session: Session,
    principal: Principal,
    master_id: UUID,
    content: dict[str, Any],
    request_id: str | None,
    rules: Rules,
    link: NewLink | None,
) -> QuestionView:
    organization_id = _organization_id(principal)
    master = QuestionMaster(
        id=master_id,
        organization_id=organization_id,
        code=reserve_code(session, entity_type=ENTITY_TYPE, organization_id=organization_id),
        created_by=principal.user_id,
    )
    version = QuestionVersion(
        id=new_id(), organization_id=organization_id, master_id=master.id, number=1
    )
    revision = QuestionRevision(
        organization_id=organization_id,
        version_id=version.id,
        number=1,
        content=content,
        author_id=principal.user_id,
    )
    # No ORM relationships tie these together, so each row is written before the next refers to it.
    for row in (master, version, revision):
        session.add(row)
        session.flush()
    _record_pictures(session, revision)
    if link is not None:
        add_link(
            session,
            principal,
            organization_id=organization_id,
            source_id=link.source_id,
            source_version_number=link.version,
            target_id=master.id,
            language=link.language,
            kind=link.kind,
        )
    sync_bank(session, master)
    question_type = content.get("question_type")
    record_event(
        session,
        action="QUESTION_CREATED",
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "code": master.code,
            "question_type": question_type if isinstance(question_type, str) else None,
        },
    )
    if link is not None and link.kind == "VARIANT":
        record_event(
            session,
            action="QUESTION_VARIANT_LINKED",
            entity_type=ENTITY_TYPE,
            entity_id=master.id,
            organization_id=organization_id,
            actor_user_id=principal.user_id,
            actor_is_platform=principal.acting_organization_id is not None,
            request_id=request_id,
            after={"source_id": str(link.source_id), "source_version": link.version},
        )
    return _load(session, master, rules)


def get_question(
    session: Session, principal: Principal, question_id: UUID, rules: Rules = DEFAULT_RULES
) -> QuestionView:
    return _open(session, principal, session.get(QuestionMaster, question_id), rules)


def get_question_by_code(
    session: Session, principal: Principal, typed_code: str, rules: Rules = DEFAULT_RULES
) -> QuestionView:
    """Find a question by the code a person typed (lower case and dashes are forgiven)."""
    master = session.scalars(
        select(QuestionMaster).where(QuestionMaster.code == normalize_code(typed_code))
    ).first()
    return _open(session, principal, master, rules)


def _findings_for(
    session: Session,
    contents: list[dict[str, Any]],
    rules: Rules,
    master_ids: list[UUID] | None = None,
) -> list[list[Finding]]:
    """The findings of each content: its shape and parts, then its labels against this coaching's
    lists, then its pictures and the passage it sits under against this coaching's own. One lookup
    of each kind serves all of them, so a page of questions costs a handful of queries, not many."""
    ids = set[UUID]().union(*(catalogue_ids(content) for content in contents))
    refs = look_up(session, ids)
    pictures = existing_image_ids(session, set[UUID]().union(*(image_ids(c) for c in contents)))
    pins = {pin for pin in (passage_pin(c) for c in contents) if pin is not None}
    checkpoints = checkpoint_ids(session, pins)
    # The coaching's answer limits, and an exam's on top, apply to each question (D-03).
    overrides = load_overrides(session)
    flags = blocking_flags(session, master_ids) if master_ids is not None else {}
    return [
        validate_content(c, effective_rules(rules, overrides, exam_of(c)))
        + check_catalogue(c, refs)
        + check_images(c, pictures)
        + check_pin(c, checkpoints)
        + (flags.get(master_ids[i], []) if master_ids is not None else [])
        for i, c in enumerate(contents)
    ]


def _record_pictures(session: Session, revision: QuestionRevision) -> None:
    record_pictures(
        session,
        RevisionAsset,
        organization_id=revision.organization_id,
        revision_id=revision.id,
        content=revision.content,
    )


def content_findings(
    session: Session, content: dict[str, Any], rules: Rules = DEFAULT_RULES
) -> list[Finding]:
    """The shape and answer findings of content not saved yet, under this coaching's answer
    limits and its exam's (D-03), as a save would give them. Labels and pictures are not looked
    up, so a preview with ids that do not exist yet can use it (the past-year loader's dry run)."""
    return validate_content(
        content, effective_rules(rules, load_overrides(session), exam_of(content))
    )


def _findings(
    session: Session, content: dict[str, Any], rules: Rules, master_id: UUID | None = None
) -> list[Finding]:
    return _findings_for(session, [content], rules, None if master_id is None else [master_id])[0]


def _visible(principal: Principal, master: QuestionMaster | None) -> QuestionMaster:
    # Row-level security already hides other coachings' questions. Someone else's draft is also
    # "not found", so its existence is not given away.
    if master is None or not may_access_draft(principal, master.created_by):
        raise NotFound("No such question.")
    return master


def _open(
    session: Session,
    principal: Principal,
    master: QuestionMaster | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Open one question. From submit on, every member may read it (M4 section 5); work in
    progress (a draft or a returned question) stays with its author, admins and the edit-others
    grant, and to anyone else it is "not found"."""
    if master is None or not is_allowed(principal, Action.CREATE_QUESTIONS):
        raise NotFound("No such question.")
    return _load(
        session, master, rules, include_private=may_access_draft(principal, master.created_by)
    )


def _load(
    session: Session,
    master: QuestionMaster,
    rules: Rules = DEFAULT_RULES,
    *,
    include_private: bool = True,
) -> QuestionView:
    query = (
        select(QuestionVersion, QuestionRevision)
        .join(QuestionRevision, QuestionRevision.version_id == QuestionVersion.id)
        .where(QuestionVersion.master_id == master.id, QuestionRevision.frozen_at.is_(None))
        .order_by(QuestionVersion.number.desc())
        .limit(1)
    )
    if not include_private:
        query = query.where(QuestionVersion.state.not_in(_PRIVATE))
    row = session.execute(query).first()
    if row is None:
        raise NotFound("No such question.")
    version, revision = row
    reviewed = (
        session.get(QuestionRevision, version.review_revision_id)
        if version.review_revision_id is not None
        else None
    )
    findings = _findings(session, (reviewed or revision).content, rules, master.id)
    return QuestionView(
        master,
        version,
        revision,
        findings,
        reviewed,
        translation_of(session, master.id),
        translation_of(session, master.id, "VARIANT"),
    )


def list_questions(
    session: Session,
    principal: Principal,
    *,
    mine_only: bool,
    archived: bool = False,
    limit: int,
    after: tuple[datetime, UUID] | None,
    extras_filter: ExtraFilter | None = None,
    rules: Rules = DEFAULT_RULES,
) -> tuple[list[QuestionView], bool]:
    """The questions the caller may open, newest first, after ``after`` (a cursor).

    Admins and holders of ``EDIT_OTHERS`` see every draft in the coaching unless ``mine_only``;
    everyone else sees their own. Archived questions are listed only when ``archived`` is true,
    and then only those. ``extras_filter`` (labels, flags and notes; admins only) narrows it.
    Returns the page and whether more follow.
    """
    require(principal, Action.CREATE_QUESTIONS)
    if extras_filter is not None and not extras_filter.is_empty():
        require(principal, Action.MANAGE_QUESTION_EXTRAS)
    other = aliased(QuestionVersion)
    latest = (
        select(func.max(other.number)).where(other.master_id == QuestionMaster.id).scalar_subquery()
    )
    query = (
        select(QuestionMaster, QuestionVersion, QuestionRevision)
        .join(QuestionVersion, QuestionVersion.master_id == QuestionMaster.id)
        .join(QuestionRevision, QuestionRevision.version_id == QuestionVersion.id)
        .where(QuestionRevision.frozen_at.is_(None), QuestionVersion.number == latest)
        .order_by(QuestionMaster.created_at.desc(), QuestionMaster.id.desc())
    )
    query = query.where(
        QuestionMaster.archived_at.is_not(None)
        if archived
        else QuestionMaster.archived_at.is_(None)
    )
    if mine_only or not may_access_all_drafts(principal):
        query = query.where(QuestionMaster.created_by == principal.user_id)
    if extras_filter is not None:
        query = query.where(*extras_conditions(extras_filter))
    if after is not None:
        query = query.where(tuple_(QuestionMaster.created_at, QuestionMaster.id) < after)
    rows = session.execute(query.limit(limit + 1)).all()
    page = rows[:limit]
    findings = _findings_for(
        session,
        [revision.content for _, _, revision in page],
        rules,
        [master.id for master, _, _ in page],
    )
    views = [
        QuestionView(master, version, revision, found)
        for (master, version, revision), found in zip(page, findings, strict=True)
    ]
    return views, len(rows) > limit


# --- Changing the working revision -----------------------------------------------------------


def _lock(
    session: Session, principal: Principal, question_id: UUID
) -> tuple[QuestionMaster, QuestionVersion, QuestionRevision]:
    """The question, its newest version and that version's working revision, locked so two
    changes (saves or workflow steps) cannot interleave: every writer locks the master first.

    Work in progress that is someone else's is "not found"; submitted work is readable by every
    member. An archived question cannot be changed.
    """
    master = session.scalars(
        select(QuestionMaster).where(QuestionMaster.id == question_id).with_for_update()
    ).first()
    if master is None or not is_allowed(principal, Action.CREATE_QUESTIONS):
        raise NotFound("No such question.")
    version, revision = session.execute(
        select(QuestionVersion, QuestionRevision)
        .join(QuestionRevision, QuestionRevision.version_id == QuestionVersion.id)
        .where(QuestionVersion.master_id == master.id, QuestionRevision.frozen_at.is_(None))
        .order_by(QuestionVersion.number.desc())
        .limit(1)
        .with_for_update(of=QuestionRevision)
    ).one()
    if version.state in _PRIVATE and not may_access_draft(principal, master.created_by):
        raise NotFound("No such question.")
    if master.archived_at is not None:
        raise Conflict(
            "This question is archived. Restore it to change it.", code="QUESTION_ARCHIVED"
        )
    return master, version, revision


def _lock_for_change(
    session: Session, principal: Principal, question_id: UUID
) -> tuple[QuestionMaster, QuestionVersion, QuestionRevision]:
    """``_lock`` for a change to the content: only editable work in progress may be saved."""
    master, version, revision = _lock(session, principal, question_id)
    if not may_access_draft(principal, master.created_by):
        raise NotFound("No such question.")
    if version.state not in _EDITABLE:
        raise Conflict(
            "This question is in review or published, so it cannot be edited. Withdraw it first.",
            code="QUESTION_NOT_EDITABLE",
            details={"state": version.state},
        )
    return master, version, revision


def save_working_revision(
    session: Session,
    principal: Principal,
    question_id: UUID,
    content: dict[str, Any],
    *,
    if_match: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Autosave: replace the working revision's content in place (not audited: it would bury the
    log; the revision row records who saved last and when). ``if_match`` must be the ETag last read,
    or the save is refused (412) and nothing is overwritten."""
    require(principal, Action.CREATE_QUESTIONS)
    master, version, revision = _lock_for_change(session, principal, question_id)
    require_if_match(if_match, revision.revision)
    check_storable(content, rules)
    revision.content = content
    revision.author_id = principal.user_id
    revision.revision += 1
    revision.updated_at = datetime.now(UTC)
    session.flush()
    _record_pictures(session, revision)
    sync_bank(session, master)
    return QuestionView(master, version, revision, _findings(session, content, rules, master.id))


def set_labels(
    session: Session,
    principal: Principal,
    question_id: UUID,
    labels: Mapping[str, object],
    *,
    add_concepts: Sequence[str] = (),
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> bool:
    """Change some labels of the working copy, leaving the rest of the content as it is (D-17).

    No ``If-Match``: the change is applied to whatever is there, under the row lock, so nobody's
    edit is lost. Refused if it would add a mistake to the labels (mistakes already there do not
    block it). Audited, unlike autosave. False if the labels were already so.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, _, revision = _lock_for_change(session, principal, question_id)
    content = patched_content(revision.content, labels, add_concepts=add_concepts)
    if content == revision.content:
        return False
    check_storable(content, rules)
    before = {(f.path, f.code) for f in _findings(session, revision.content, rules)}
    new_errors = [
        f
        for f in _findings(session, content, rules)
        if f.level == Level.ERROR and (f.path, f.code) not in before
    ]
    if new_errors:
        raise ValidationFailed(new_errors[0].message, code=new_errors[0].code)
    revision.content = content
    revision.author_id = principal.user_id
    revision.revision += 1
    revision.updated_at = datetime.now(UTC)
    session.flush()
    _record_pictures(session, revision)
    sync_bank(session, master)
    changed = {*labels, *(["secondary_concept_ids"] if add_concepts else [])}
    record_event(
        session,
        action="QUESTION_LABELS_CHANGED",
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=master.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        after={
            "code": master.code,
            "labels": sorted(changed),
        },
    )
    return True


def working_etag(session: Session, principal: Principal, question_id: UUID) -> str:
    """The ETag of the working copy, for a bulk preview to say what it looked at."""
    require(principal, Action.CREATE_QUESTIONS)
    return etag(_lock(session, principal, question_id)[2].revision)


def content_hash(content: dict[str, Any]) -> str:
    canonical = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _freeze_working(
    session: Session,
    principal: Principal,
    master: QuestionMaster,
    version: QuestionVersion,
    revision: QuestionRevision,
) -> QuestionRevision:
    """Freeze the working revision (with a hash of its content) and start a new working revision
    as a copy of it. Returns the new one; its ETag continues the old one's count, so a tab that
    still holds the old ETag can never match it."""
    revision.content_hash = content_hash(revision.content)
    revision.frozen_at = datetime.now(UTC)
    session.flush()  # frozen first: a version has only one working revision at a time
    fresh = QuestionRevision(
        id=new_id(),
        organization_id=master.organization_id,
        version_id=version.id,
        number=revision.number + 1,
        content=copy.deepcopy(revision.content),
        author_id=principal.user_id,
        revision=revision.revision + 1,
    )
    session.add(fresh)
    session.flush()
    _record_pictures(session, fresh)
    return fresh


def checkpoint(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> tuple[QuestionView, int]:
    """Freeze the working revision (with a hash of its content) and start a new one as a copy.

    Returns the new working revision and the number of the frozen one. The new revision's ETag
    continues the old one's count, so a tab that still holds the old ETag can never match it.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, version, revision = _lock_for_change(session, principal, question_id)
    require_if_match(if_match, revision.revision)
    fresh = _freeze_working(session, principal, master, version, revision)
    sync_bank(session, master)  # the working copy is a new row, which the bank may show
    record_event(
        session,
        action="QUESTION_CHECKPOINTED",
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=master.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        # The ids tie the event to the frozen text for good: the history reads who took a
        # checkpoint from here, because the revision rows' own author changes with every save.
        after={
            "code": master.code,
            "revision_number": revision.number,
            "revision_id": str(revision.id),
            "version_number": version.number,
        },
    )
    view = QuestionView(master, version, fresh, _findings(session, fresh.content, rules, master.id))
    return view, revision.number


# --- Workflow steps (M4 design note section 4, ADR-0020) ---------------------------------------


def steps_for(session: Session, principal: Principal, view: QuestionView) -> list[Step]:
    """The steps this person may take now. The web shows exactly these and holds no rules."""
    if view.master.archived_at is not None:
        return []
    state = State(view.version.state)
    barred = barred_reviewer(session, view.version)
    return [
        step
        for step in allowed_steps(state)
        if may_take_step(principal, state, step, author_id=view.master.created_by, barred=barred)
    ]


def review_barred(session: Session, principal: Principal, view: QuestionView) -> bool:
    """True when this person sent the version in and the coaching requires someone else to review
    it (E-03): the screen then says why the review steps are missing."""
    return barred_reviewer(session, view.version) == principal.user_id


def _require_step(
    session: Session,
    principal: Principal,
    master: QuestionMaster,
    version: QuestionVersion,
    step: Step,
) -> Transition:
    """The transition if the version's state allows the step and this person may take it.

    The caller has already checked ``If-Match``, so a person who read an older state hears
    "changed, reload" (412) before anything else. After that, the state is told first (409):
    anyone who got this far may read the question, so it gives nothing away. A step the person
    may not take is 403; when only the "reviewer must differ" rule stops them, the code says so
    (``REVIEWER_IS_AUTHOR``), so the screen can explain it.
    """
    state = State(version.state)
    transition = find_transition(state, step)
    if transition is None:
        raise Conflict(
            f"A question that is {state.value.lower().replace('_', ' ')} cannot take that step.",
            code="WORKFLOW_STEP_INVALID",
            details={"state": state.value, "allowed": [s.value for s in allowed_steps(state)]},
        )
    barred = barred_reviewer(session, version)
    if is_barred_reviewer(principal, transition.needs, barred=barred):
        raise PermissionDenied(
            "You sent this question in, so someone else must review it.",
            code="REVIEWER_IS_AUTHOR",
        )
    if not may_take_step(principal, state, step, author_id=master.created_by, barred=barred):
        raise PermissionDenied("You don't have permission to do this.")
    return transition


def _move(
    session: Session,
    principal: Principal,
    master: QuestionMaster,
    version: QuestionVersion,
    transition: Transition,
    *,
    revision_id: UUID,
    review_revision_id: UUID | None,
    audit_action: str,
    request_id: str | None,
    reasons: list[str] | None = None,
    note: str | None = None,
    checklist: dict[str, Any] | None = None,
) -> None:
    """Take the step: change the state, raise the workflow ETag, and write the decision and the
    audit event in the same transaction. The database trigger checks the pair again.

    ``reasons`` and ``note`` belong to a return; ``checklist`` is the evidence kept for a step that
    needed the publication checklist."""
    from_state = version.state
    version.state = transition.result.value
    version.flow_revision += 1
    version.review_revision_id = review_revision_id
    version.state_changed_at = datetime.now(UTC)
    session.flush()
    session.add(
        ReviewDecision(
            organization_id=master.organization_id,
            version_id=version.id,
            revision_id=revision_id,
            step=transition.step.value,
            from_state=from_state,
            to_state=version.state,
            flow_revision=version.flow_revision,
            actor_id=principal.user_id,
            reasons=reasons or [],
            note=note,
            checklist=checklist,
        )
    )
    session.flush()
    record_event(
        session,
        action=audit_action,
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=master.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"state": from_state},
        after={
            "code": master.code,
            "state": version.state,
            "version_number": version.number,
            "revision_id": str(revision_id),
            **({"reasons": reasons} if reasons else {}),
        },
    )
    sync_bank(session, master)


def submit(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Send the working revision for review (E-01).

    It is frozen as the review revision; reviewers act on that text, never on a working copy, and
    the editor stays read-only until a withdraw. Gaps ("still to do") are allowed; mistakes
    (``error`` findings) are not. ``if_match`` is the working revision's ETag, as for a checkpoint.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, version, working = _lock(session, principal, question_id)
    require_if_match(if_match, working.revision)
    transition = _require_step(session, principal, master, version, Step.SUBMIT)
    found = _findings(session, working.content, rules, master.id)
    open_flags = [f for f in found if f.code == OPEN_BLOCKING_FLAG]
    if open_flags:
        raise ValidationFailed(
            "Close the open flags on this question before sending it for review.",
            code=OPEN_BLOCKING_FLAG,
            details={
                "findings": [
                    {"path": f.path, "code": f.code, "level": f.level.value, "message": f.message}
                    for f in open_flags
                ]
            },
        )
    errors = [f for f in found if f.level == Level.ERROR]
    if errors:
        raise ValidationFailed(
            "Fix the mistakes in this question before sending it for review.",
            code="QUESTION_HAS_ERRORS",
            details={
                "findings": [
                    {"path": f.path, "code": f.code, "level": f.level.value, "message": f.message}
                    for f in errors
                ]
            },
        )
    fresh = _freeze_working(session, principal, master, version, working)
    _move(
        session,
        principal,
        master,
        version,
        transition,
        revision_id=working.id,
        review_revision_id=working.id,
        audit_action="QUESTION_SUBMITTED",
        request_id=request_id,
    )
    return QuestionView(master, version, fresh, found, working)


def withdraw(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Take a question back from review so it can be edited again (decision 2). The decisions
    so far stay in the history. ``if_match`` is the workflow ETag (``"flow-N"``)."""
    require(principal, Action.CREATE_QUESTIONS)
    master, version, working = _lock(session, principal, question_id)
    require_flow_if_match(if_match, version.flow_revision)
    transition = _require_step(session, principal, master, version, Step.WITHDRAW)
    reviewed = version.review_revision_id
    if reviewed is None:  # the database already guarantees this for a state that can be withdrawn
        raise Conflict("This question has nothing under review.", code="WORKFLOW_STEP_INVALID")
    _move(
        session,
        principal,
        master,
        version,
        transition,
        revision_id=reviewed,
        review_revision_id=None,
        audit_action="QUESTION_WITHDRAWN",
        request_id=request_id,
    )
    return QuestionView(
        master, version, working, _findings(session, working.content, rules, master.id)
    )


# --- History ---------------------------------------------------------------------------------


def list_revisions(
    session: Session, principal: Principal, question_id: UUID
) -> tuple[QuestionMaster, list[tuple[QuestionVersion, QuestionRevision]]]:
    """Every saved revision, newest first (the working one on top)."""
    master = _visible(principal, session.get(QuestionMaster, question_id))
    rows = session.execute(
        select(QuestionVersion, QuestionRevision)
        .join(QuestionRevision, QuestionRevision.version_id == QuestionVersion.id)
        .where(QuestionVersion.master_id == master.id)
        .order_by(QuestionVersion.number.desc(), QuestionRevision.number.desc())
    ).all()
    return master, [(version, revision) for version, revision in rows]


def get_revision(
    session: Session,
    principal: Principal,
    question_id: UUID,
    number: int,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """One revision of the question's current version, read-only, with findings as of now."""
    master = _visible(principal, session.get(QuestionMaster, question_id))
    other = aliased(QuestionVersion)
    latest = select(func.max(other.number)).where(other.master_id == master.id).scalar_subquery()
    row = session.execute(
        select(QuestionVersion, QuestionRevision)
        .join(QuestionRevision, QuestionRevision.version_id == QuestionVersion.id)
        .where(
            QuestionVersion.master_id == master.id,
            QuestionRevision.number == number,
            QuestionVersion.number == latest,
        )
    ).first()
    if row is None:
        raise NotFound("No such revision.")
    version, revision = row
    return QuestionView(
        master, version, revision, _findings(session, revision.content, rules, master.id)
    )


def set_archived(
    session: Session,
    principal: Principal,
    question_id: UUID,
    archived: bool,
    *,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Archive or restore a question. Nothing is deleted and the code stays reserved. Doing it
    twice changes and audits nothing. Someone who may open the draft but not archive it is
    refused (403); someone who may not open it gets "not found"."""
    require(principal, Action.CREATE_QUESTIONS)
    master = _visible(
        principal,
        session.scalars(
            select(QuestionMaster).where(QuestionMaster.id == question_id).with_for_update()
        ).first(),
    )
    if not may_archive_draft(principal, master.created_by):
        raise PermissionDenied("Only the author or an admin can archive or restore a question.")
    if (master.archived_at is not None) != archived:
        master.archived_at = datetime.now(UTC) if archived else None
        master.revision += 1
        session.flush()
        sync_bank(session, master)
        record_event(
            session,
            action="QUESTION_ARCHIVED" if archived else "QUESTION_RESTORED",
            entity_type=ENTITY_TYPE,
            entity_id=master.id,
            organization_id=master.organization_id,
            actor_user_id=principal.user_id,
            actor_is_platform=principal.acting_organization_id is not None,
            request_id=request_id,
            after={"code": master.code},
        )
    return _load(session, master, rules)


# --- Return, pass QC and approve (M4 design note 4.3 and 4.4) ----------------------------------


MIN_NOTE = 10  # characters, after the spaces around it are removed (design note 4.3)
_BLOCKING = frozenset({Level.ERROR, Level.INCOMPLETE})


def _under_review(session: Session, version: QuestionVersion) -> QuestionRevision:
    reviewed = (
        session.get(QuestionRevision, version.review_revision_id)
        if version.review_revision_id is not None
        else None
    )
    if reviewed is None:  # the database already guarantees this for a state that is under review
        raise Conflict("This question has nothing under review.", code="WORKFLOW_STEP_INVALID")
    return reviewed


def _publication_checklist(
    session: Session, reviewed: QuestionRevision, rules: Rules, master_id: UUID
) -> tuple[list[Finding], dict[str, Any]]:
    """The checklist (E-07) is the findings engine run on the frozen review revision, against the
    coaching's catalogue and answer limits as they are now. Anything that is an ``error`` or still
    to do blocks; a warning does not. Returns all the findings and the evidence to keep."""
    found = _findings(session, reviewed.content, rules, master_id)
    blocking = [f for f in found if f.level in _BLOCKING]
    if blocking:
        raise ValidationFailed(
            "This question does not meet the publication checklist yet.",
            code="PUBLICATION_CHECKLIST_FAILED",
            details={
                "findings": [
                    {"path": f.path, "code": f.code, "level": f.level.value, "message": f.message}
                    for f in blocking
                ]
            },
        )
    warnings = [f.code for f in found if f.level == Level.WARNING]
    return found, {"passed": True, "warnings": warnings}


def _checked_step(
    session: Session,
    principal: Principal,
    question_id: UUID,
    step: Step,
    *,
    if_match: str | None,
    request_id: str | None,
    audit_action: str,
    rules: Rules,
) -> QuestionView:
    """Pass QC or approve: the same frozen revision moves on, but only with a complete checklist."""
    require(principal, Action.CREATE_QUESTIONS)
    master, version, working = _lock(session, principal, question_id)
    require_flow_if_match(if_match, version.flow_revision)
    transition = _require_step(session, principal, master, version, step)
    reviewed = _under_review(session, version)
    found, checklist = _publication_checklist(session, reviewed, rules, master.id)
    if step is Step.PASS_QC:  # an exact copy must be decided first (D-16)
        require_no_duplicate_blockers(session, master, version, reviewed)
    _move(
        session,
        principal,
        master,
        version,
        transition,
        revision_id=reviewed.id,
        review_revision_id=reviewed.id,
        audit_action=audit_action,
        request_id=request_id,
        checklist=checklist,
    )
    return QuestionView(master, version, working, found, reviewed)


def pass_qc(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Quality control passes the frozen revision (E-01, E-07). ``if_match`` is ``"flow-N"``."""
    return _checked_step(
        session,
        principal,
        question_id,
        Step.PASS_QC,
        if_match=if_match,
        request_id=request_id,
        audit_action="QUESTION_QC_PASSED",
        rules=rules,
    )


def approve(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Approval of the revision QC passed; the checklist is checked again (E-07)."""
    return _checked_step(
        session,
        principal,
        question_id,
        Step.APPROVE,
        if_match=if_match,
        request_id=request_id,
        audit_action="QUESTION_APPROVED",
        rules=rules,
    )


def _clean_reasons(reasons: list[ReturnReason], note: str) -> tuple[list[str], str]:
    """The reasons (each once, in the order given) and the note without the spaces around it."""
    kept = list(dict.fromkeys(reason.value for reason in reasons))
    text = note.strip()
    if not kept or len(text) < MIN_NOTE:
        raise ValidationFailed(
            f"Choose at least one reason and write a note of at least {MIN_NOTE} characters.",
            code="RETURN_REASON_REQUIRED",
        )
    return kept, text


def _tell_author(
    session: Session,
    master: QuestionMaster,
    version: QuestionVersion,
    kind: str,
    **facts: Any,
) -> None:
    """Send the author a notification in the same transaction as the step (I-01).

    The author of a version is the person who submitted it, which for a correction is whoever
    started it, not necessarily whoever wrote version 1. Ids and short facts only: the screen
    words the message and shows it as text."""
    author = session.scalar(
        select(ReviewDecision.actor_id)
        .where(
            ReviewDecision.version_id == version.id,
            ReviewDecision.step == Step.SUBMIT.value,
        )
        .order_by(ReviewDecision.flow_revision.desc())
        .limit(1)
    )
    notify(
        session,
        organization_id=master.organization_id,
        user_id=author or master.created_by,
        kind=kind,
        data={
            "question_id": str(master.id),
            "code": master.code,
            "version_number": version.number,
            **facts,
        },
    )


def return_question(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    reasons: list[ReturnReason],
    note: str,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Send a question back to its author with reasons and a note (E-06).

    It becomes the author's work in progress again, so the reply shows the revision that was
    returned, the text the reviewer had in front of them, not the author's working copy.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, version, working = _lock(session, principal, question_id)
    require_flow_if_match(if_match, version.flow_revision)
    transition = _require_step(session, principal, master, version, Step.RETURN)
    kept, text = _clean_reasons(reasons, note)
    reviewed = _under_review(session, version)
    _move(
        session,
        principal,
        master,
        version,
        transition,
        revision_id=reviewed.id,
        review_revision_id=None,
        audit_action="QUESTION_RETURNED",
        request_id=request_id,
        reasons=kept,
        note=text,
    )
    _tell_author(session, master, version, "REVIEW_RETURNED", reasons=kept, note=text)
    found = _findings(session, reviewed.content, rules, master.id)
    return QuestionView(master, version, working, found, reviewed)


# --- Publish and start a correction (M4 design note 4.5) ---------------------------------------


def publish(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Publish the approved revision (E-01). From here the version never changes.

    The publication checklist is run once more in this transaction, because a limit or the lists
    may have changed since QC. The English names of the labels are kept with the publication, and
    the master now points at this version, which is what every member reads.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, version, working = _lock(session, principal, question_id)
    require_flow_if_match(if_match, version.flow_revision)
    transition = _require_step(session, principal, master, version, Step.PUBLISH)
    reviewed = _under_review(session, version)
    found, checklist = _publication_checklist(session, reviewed, rules, master.id)
    labels = snapshot_labels(reviewed.content, names_of(session, label_ids(reviewed.content)))
    _move(
        session,
        principal,
        master,
        version,
        transition,
        revision_id=reviewed.id,
        review_revision_id=reviewed.id,
        audit_action="QUESTION_PUBLISHED",
        request_id=request_id,
        checklist=checklist,
    )
    session.add(
        PublishedVersion(
            organization_id=master.organization_id,
            version_id=version.id,
            revision_id=reviewed.id,
            published_by=principal.user_id,
            content_hash=reviewed.content_hash or content_hash(reviewed.content),
            labels=labels,
        )
    )
    session.flush()
    master.published_version_id = version.id
    sync_bank(session, master)  # the move above ran before the master pointed at this version
    _tell_author(session, master, version, "QUESTION_PUBLISHED")
    return QuestionView(master, version, working, found, reviewed)


def start_correction(
    session: Session,
    principal: Principal,
    question_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
    rules: Rules = DEFAULT_RULES,
) -> QuestionView:
    """Start version n+1 of a published question as a draft copy of the published text.

    The published version stays exactly as it is, and stays what members read, until the new one
    is published. Only one correction may be open (``CORRECTION_ALREADY_OPEN``).
    ``if_match`` is the published version's workflow ETag.
    """
    require(principal, Action.CREATE_QUESTIONS)
    master, newest, _ = _lock(session, principal, question_id)
    published = session.scalars(
        select(QuestionVersion)
        .where(
            QuestionVersion.master_id == master.id,
            QuestionVersion.state == State.PUBLISHED.value,
        )
        .order_by(QuestionVersion.number.desc())
        .limit(1)
    ).first()
    target = published or newest
    require_flow_if_match(if_match, target.flow_revision)
    _require_step(session, principal, master, target, Step.START_CORRECTION)
    if newest.id != target.id:
        raise Conflict(
            "A correction of this question is already open.",
            code="CORRECTION_ALREADY_OPEN",
            details={"version_id": str(newest.id)},
        )
    source = _under_review(session, target)
    # Both counters carry on from the version before and never repeat, because the URLs name only
    # the question: a tag read on version 1 must never match version 2.
    last_revision = session.scalar(
        select(func.max(QuestionRevision.revision))
        .join(QuestionVersion, QuestionRevision.version_id == QuestionVersion.id)
        .where(QuestionVersion.master_id == master.id)
    )
    version = QuestionVersion(
        id=new_id(),
        organization_id=master.organization_id,
        master_id=master.id,
        number=newest.number + 1,
        flow_revision=target.flow_revision + 1,
    )
    session.add(version)
    session.flush()
    revision = QuestionRevision(
        organization_id=master.organization_id,
        version_id=version.id,
        number=1,
        content=copy.deepcopy(source.content),
        author_id=principal.user_id,
        revision=(last_revision or 0) + 1,
    )
    session.add(revision)
    session.flush()
    _record_pictures(session, revision)
    session.add(
        ReviewDecision(
            organization_id=master.organization_id,
            version_id=version.id,
            revision_id=source.id,  # the published text the correction starts from
            step=Step.START_CORRECTION.value,
            from_state=State.PUBLISHED.value,
            to_state=State.DRAFT.value,
            flow_revision=version.flow_revision,
            actor_id=principal.user_id,
            reasons=[],
        )
    )
    session.flush()
    sync_bank(session, master)
    record_event(
        session,
        action="QUESTION_CORRECTION_STARTED",
        entity_type=ENTITY_TYPE,
        entity_id=master.id,
        organization_id=master.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"state": State.PUBLISHED.value},
        after={
            "code": master.code,
            "state": State.DRAFT.value,
            "version_number": version.number,
            "revision_id": str(source.id),
        },
    )
    return QuestionView(
        master, version, revision, _findings(session, revision.content, rules, master.id)
    )
