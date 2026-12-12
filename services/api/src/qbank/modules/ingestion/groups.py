"""Groups of files that belong together, and how a file gets its place in one (M9 9f).

The AI proposes: after a file has been read, ``place_after_reading`` gives it a role and puts it in
the group of its paper (found by the paper's title, ``grouping.py``). A person decides: moving a
file is final, and the AI never moves a file a person has placed. Nothing here changes an upload,
a page or a reading; it only adds links.
"""

from dataclasses import dataclass
from uuid import UUID

import structlog
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.ids import new_id
from qbank.modules.audit.public import record_event
from qbank.modules.ingestion import grouping, pairing
from qbank.modules.ingestion.models import (
    IngestFile,
    IngestGroup,
    IngestGroupFile,
    IngestRun,
    IngestRunPage,
)
from qbank.modules.ingestion.service import get_file, may_see_all

log = structlog.get_logger("qbank.ingest")
MOST_GROUPS = 200


# --- The AI's proposal --------------------------------------------------------------------------


def _drop_if_empty(session: Session, group_id: UUID) -> None:
    left = session.scalar(
        select(func.count())
        .select_from(IngestGroupFile)
        .where(IngestGroupFile.group_id == group_id)
    )
    if not left:
        session.execute(delete(IngestGroup).where(IngestGroup.id == group_id))


def _group_for(session: Session, organization_id: UUID, key: str, label: str) -> IngestGroup:
    """The AI group of this paper, made if it is not there yet (two files finishing together cannot
    make two: the unique index on the title decides)."""
    session.execute(
        insert(IngestGroup)
        .values(
            id=new_id(),
            organization_id=organization_id,
            label=label[:200],
            title_key=key,
            source="AI",
        )
        .on_conflict_do_nothing(
            index_elements=["organization_id", "title_key"],
            index_where=IngestGroup.title_key.is_not(None),  # the unique index is a partial one
        )
    )
    return session.scalars(select(IngestGroup).where(IngestGroup.title_key == key)).one()


def place_after_reading(session: Session, file_id: UUID) -> None:
    """Give a read file its role and its group, then match the group's questions to its key lines.
    Run in the same transaction that closes the reading.

    A file a person has placed is left alone (but its group is still matched again: the reading
    changed). A file with no paper title is left in no group (and taken out of an AI group it was in
    before): the page says nothing to join it by, and "question 1" never joins files."""
    groups_touched, loose = _place(session, file_id)
    session.flush()
    pairing.rematch(session, groups_touched, loose)


def _place(session: Session, file_id: UUID) -> tuple[set[UUID], set[UUID]]:
    """The placement itself. Returns the groups to match again and the files left in no group."""
    nothing: tuple[set[UUID], set[UUID]] = (set(), set())
    file = session.get(IngestFile, file_id)
    if file is None:
        return nothing
    run_id = session.scalar(
        select(IngestRun.id)
        .where(IngestRun.file_id == file_id, IngestRun.state.in_(("DONE", "PARTIAL")))
        .order_by(IngestRun.started_at.desc())
        .limit(1)
    )
    if run_id is None:
        return nothing
    pages = session.execute(
        select(IngestRunPage.page_kind, IngestRunPage.paper_title)
        .where(IngestRunPage.run_id == run_id, IngestRunPage.state == "DONE")
        .order_by(IngestRunPage.page_no)
    ).all()
    if not pages:
        return nothing
    role, evidence = grouping.role_of([kind for kind, _ in pages])
    title = grouping.best_title([title for _, title in pages])
    key = grouping.title_key(title)
    placed = session.get(IngestGroupFile, file_id)
    if placed is not None and placed.source == "PERSON":
        return {placed.group_id}, set()
    if key is None or title is None:
        if placed is None:
            return set(), {file_id}
        old = placed.group_id
        session.delete(placed)
        session.flush()
        _drop_if_empty(session, old)
        return {old}, {file_id}
    group = _group_for(session, file.organization_id, key, title)
    why = f"{evidence}; paper: {title}"[:300]
    if placed is None:
        session.add(
            IngestGroupFile(
                file_id=file_id,
                organization_id=file.organization_id,
                group_id=group.id,
                role=role,
                source="AI",
                evidence=why,
            )
        )
        return {group.id}, set()
    old = placed.group_id
    placed.group_id, placed.role, placed.evidence = group.id, role, why
    placed.updated_at = func.now()
    if old != group.id:
        session.flush()
        _drop_if_empty(session, old)
    return {group.id, old}, set()


# --- What a person sees -------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class GroupedFile:
    file: IngestFile
    role: str
    source: str
    evidence: str | None


@dataclass(frozen=True, slots=True)
class GroupView:
    group: IngestGroup
    files: list[GroupedFile]
    hidden_files: int  # files in the group that this person may not see (counted, never named)
    pairing: pairing.Summary  # how the questions matched the key, over the files shown


def list_groups(session: Session, principal: Principal) -> list[GroupView]:
    """The groups with at least one file this person may see, newest first, with those files."""
    rows = session.execute(
        select(IngestGroup, IngestGroupFile, IngestFile)
        .join(IngestGroupFile, IngestGroupFile.group_id == IngestGroup.id)
        .join(IngestFile, IngestFile.id == IngestGroupFile.file_id)
        .order_by(IngestGroup.updated_at.desc(), IngestGroup.id, IngestFile.created_at)
    ).all()
    everything = may_see_all(principal)
    out: dict[UUID, GroupView] = {}
    hidden: dict[UUID, int] = {}
    shown: dict[UUID, list[GroupedFile]] = {}
    groups: dict[UUID, IngestGroup] = {}
    for group, placement, file in rows:
        groups.setdefault(group.id, group)
        if everything or file.uploaded_by == principal.user_id:
            shown.setdefault(group.id, []).append(
                GroupedFile(file, placement.role, placement.source, placement.evidence)
            )
        else:
            hidden[group.id] = hidden.get(group.id, 0) + 1
    for group_id, files in shown.items():
        out[group_id] = GroupView(
            groups[group_id],
            files,
            hidden.get(group_id, 0),
            pairing.summary(session, [entry.file.id for entry in files]),
        )
    return list(out.values())[:MOST_GROUPS]


# --- What a person decides ----------------------------------------------------------------------


def _group_of_mine(session: Session, principal: Principal, group_id: UUID) -> IngestGroup:
    """A group this person may use: one of the coaching's groups; for faculty, only one whose files
    are all their own (a group with someone else's files in it is not found, so nothing leaks)."""
    group = session.scalars(select(IngestGroup).where(IngestGroup.id == group_id)).one_or_none()
    if group is None:
        raise NotFound("No such group.")
    if not may_see_all(principal):
        others = session.scalar(
            select(func.count())
            .select_from(IngestGroupFile)
            .join(IngestFile, IngestFile.id == IngestGroupFile.file_id)
            .where(
                IngestGroupFile.group_id == group_id,
                IngestFile.uploaded_by != principal.user_id,
            )
        )
        if others:
            raise NotFound("No such group.")
    return group


def move_file(
    session: Session,
    principal: Principal,
    file_id: UUID,
    *,
    group_id: UUID | None,
    new_group_label: str | None,
    role: str,
    request_id: str | None,
) -> tuple[IngestGroup, IngestGroupFile]:
    """Put a file in a group (an existing one, or a new one named ``new_group_label``) with a role.

    The choice is a person's, so the AI never changes it afterwards. Which groups a person may use
    follows which files they may see."""
    file = get_file(session, principal, file_id)
    organization_id = file.organization_id
    if group_id is not None:
        group = _group_of_mine(session, principal, group_id)
    else:
        group = IngestGroup(
            id=new_id(),
            organization_id=organization_id,
            label=(new_group_label or file.file_name)[:200],
            title_key=None,
            source="PERSON",
            created_by=principal.user_id,
        )
        session.add(group)
        session.flush()
    placed = session.get(IngestGroupFile, file_id)
    before = placed.group_id if placed is not None else None
    if placed is None:
        placed = IngestGroupFile(
            file_id=file_id, organization_id=organization_id, group_id=group.id, role=role,
            source="PERSON", evidence="Placed by a person", changed_by=principal.user_id,
        )  # fmt: skip
        session.add(placed)
    else:
        placed.group_id, placed.role, placed.source = group.id, role, "PERSON"
        placed.evidence, placed.changed_by, placed.updated_at = (
            "Placed by a person",
            principal.user_id,
            func.now(),
        )
    group.updated_at = func.now()
    session.flush()
    if before is not None and before != group.id:
        _drop_if_empty(session, before)
    pairing.rematch(session, {group.id} | ({before} if before else set()))
    record_event(
        session,
        action="INGEST_FILE_GROUPED",
        entity_type="ingest_file",
        entity_id=file_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.is_platform_admin,
        request_id=request_id,
        before={"group_id": str(before)} if before is not None else None,
        after={"group_id": str(group.id), "role": role},
    )
    return group, placed


def rename_group(
    session: Session,
    principal: Principal,
    group_id: UUID,
    label: str,
    *,
    request_id: str | None,
) -> IngestGroup:
    group = _group_of_mine(session, principal, group_id)
    before = group.label
    group.label, group.updated_at = label, func.now()
    session.flush()
    record_event(
        session,
        action="INGEST_GROUP_RENAMED",
        entity_type="ingest_group",
        entity_id=group_id,
        organization_id=group.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.is_platform_admin,
        request_id=request_id,
        before={"label": before},
        after={"label": label},
    )
    return group
