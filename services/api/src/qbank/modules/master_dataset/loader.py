"""L-07. Import only Master structure. Never output a source value or exception message."""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import batched, groupby
from pathlib import Path
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext, apply_tenant_context
from qbank.modules.audit.public import record_event
from qbank.modules.identity.public import principal_for
from qbank.modules.master_dataset.markdown import convert
from qbank.modules.master_dataset.models import DatasetId
from qbank.modules.master_dataset.structure import Item, read_structure
from qbank.modules.organizations.public import active_owner, master_id
from qbank.modules.questions.public import Level, create_passage, validate_passage
from qbank.modules.taxonomy.public import (
    CreateConcept,
    CreateNode,
    active_node,
    catalogue_match,
    create_concept,
    create_node,
    name_key,
)


class MasterRequired(Exception):
    """Bootstrap the Master before loading."""


def _owner(session: Session, org: UUID) -> Principal:
    user = active_owner(session, org)
    if user is None:
        raise MasterRequired
    apply_tenant_context(session, TenantContext(organization_id=org, user_id=user))
    actor = principal_for(session, user)
    if actor is None or actor.organization_id != org or actor.role != "OWNER":
        raise MasterRequired
    return actor


@dataclass
class _Run:
    org: UUID
    batch: int
    preview: bool
    notes: Counter[str]
    nodes: dict[str, UUID] = field(default_factory=dict)
    planned: dict[tuple[str, UUID | None, str], UUID] = field(default_factory=dict)

    def catalogue(self, session: Session, actor: Principal, item: Item) -> tuple[UUID, bool]:
        parent = self.nodes.get(item.parent) if item.parent else None
        body: CreateConcept | CreateNode
        if item.kind == "CONCEPT":
            body = CreateConcept.model_validate({"subject_id": parent, "name": item.name})
        else:
            body = CreateNode.model_validate(
                {"kind": item.kind, "parent_id": parent, "name": item.name}
            )
        key = name_key(body.name)
        identity = item.kind, parent, key
        match = self.planned.get(identity) or catalogue_match(
            session, self.org, item.kind, parent, key
        )
        if match is not None:
            return match, False
        if self.preview:
            target = new_id()
            self.planned[identity] = target
        elif isinstance(body, CreateConcept):
            target = create_concept(session, actor, body, idempotency_key=None, request_id=None).id
        else:
            target = create_node(session, actor, body, idempotency_key=None, request_id=None).id
        return target, True

    def passage(self, session: Session, actor: Principal, item: Item) -> UUID:
        blocks, losses = convert(item.name, lambda _: None)
        if "picture_refused" in losses:
            self.notes["picture_pending"] += losses.count("picture_refused")
        content = {"schema_version": 1, "title": f"Passage {item.source_id}", "body": blocks}
        if "shape_unparsed" in losses or "\x00" in item.name:
            raise ValidationFailed("Cannot convert passage.", code="invalid_passage")
        for finding in validate_passage(content):
            if finding.level == Level.ERROR or finding.code == "PASSAGE_BODY_EMPTY":
                raise ValidationFailed("Cannot build passage.", code=finding.code)
        if self.preview:
            return new_id()
        view = create_passage(session, actor, content, idempotency_key=None, request_id=None)
        return view.passage.id

    def remember(self, session: Session, actor: Principal, item: Item, target: UUID) -> None:
        session.add(
            DatasetId(
                organization_id=self.org,
                kind=item.group,
                source_id=item.source_id,
                target_id=target,
                batch_id=self.batch,
            )
        )
        record_event(
            session,
            organization_id=self.org,
            actor_user_id=actor.user_id,
            action="DATASET_ID_RECORDED",
            entity_type="dataset_id",
            entity_id=target,
            after={"kind": item.group, "batch_id": self.batch},
        )

    def one(self, session: Session, actor: Principal, item: Item) -> str:
        try:
            size = len(item.source_id.encode())
        except UnicodeError:
            return "invalid_id"
        if not 0 < size <= 2000 or "\x00" in item.source_id:
            return "invalid_id"
        saved = session.get(DatasetId, (self.org, item.group, item.source_id))
        created = False
        if saved is not None:
            target = saved.target_id
            if item.group == "SYLLABUS_NODE" and not active_node(
                session, self.org, target, item.kind
            ):
                return "inactive_mapping"
        elif item.problem:
            return item.problem
        elif item.parent and item.parent not in self.nodes:
            return "missing_parent"
        else:
            with session.begin_nested():
                if item.kind == "PASSAGE":
                    target, created = self.passage(session, actor, item), True
                else:
                    target, created = self.catalogue(session, actor, item)
                if not self.preview:
                    self.remember(session, actor, item, target)
        if item.group == "SYLLABUS_NODE":
            self.nodes[item.source_id] = target
        return "created" if created else "already_there"


def load_structure(
    database: Database,
    source: Path,
    batch: int,
    *,
    limit: int | None = None,
    preview: bool = False,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Counter[str]]:
    """Recheck the Owner in every chunk. Preview uses virtual IDs and no database writes."""
    with database.transaction(TenantContext(is_platform=True)) as session:
        org = master_id(session)
        if org is None:
            raise MasterRequired
        apply_tenant_context(session, TenantContext(organization_id=org))
        _owner(session, org)

    items, notes = read_structure(source)
    run = _Run(org, batch, preview, notes)
    report = {"notes": notes, "skipped": Counter[str]()}
    for kind, rows in groupby(items[:limit], key=lambda row: row.group):
        group = list(rows)
        created = "would_create" if preview else "created"
        counts = report[kind] = Counter({created: 0, "already_there": 0, "skipped": 0})
        for chunk in batched(group, 200, strict=False):
            with database.transaction(TenantContext(organization_id=org)) as session:
                actor = _owner(session, org)
                for item in chunk:
                    try:
                        status = run.one(session, actor, item)
                    except ValidationError:
                        status = "invalid_name"
                    except (Conflict, NotFound, ValidationFailed) as exc:
                        status = exc.code
                    if status in ("created", "already_there"):
                        counts[created if status == "created" else status] += 1
                    else:
                        counts["skipped"] += 1
                        report["skipped"][status] += 1
            if progress:
                progress(f"{kind} {counts[created]}/{len(group)}")
    return report
