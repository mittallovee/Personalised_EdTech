"""M13 13f (A-08, M13-D6, D7): asking for a copy, the two consents, the job, and failure.

A platform admin asks; only the source's own Owner may approve and only the target's own Owner may
accept (not faculty, not the other Owner, not a platform admin acting inside); the job copies; a
failed or interrupted copy is archived as a whole. A third coaching never sees the record.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import select, text

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, NotFound, PermissionDenied
from qbank.core.ids import new_id
from qbank.core.jobs import Job
from qbank.core.storage import LocalDiskStorage
from qbank.core.tenancy import TenantContext
from qbank.modules.datasetcopy import service
from qbank.modules.datasetcopy.models import DatasetCopy
from qbank.modules.identity.public import principal_for
from qbank.modules.questions.models import QuestionExtra, QuestionMaster
from tests.integration.conftest import PLATFORM, Member, make_member, platform_admin
from tests.integration.test_dataset_copy import _seed


def _ctx(member: Member) -> TenantContext:
    return TenantContext(organization_id=member.org_id, user_id=member.user_id)


def _as(db: Database, member: Member, act: Callable[[Any, Principal], Any]) -> Any:
    with db.transaction(_ctx(member)) as session:
        actor = principal_for(session, member.user_id)
        assert actor is not None
        return act(session, actor)


@pytest.fixture
def storage(tmp_path: Path) -> LocalDiskStorage:
    return LocalDiskStorage(tmp_path / "storage")


@pytest.fixture
def admin(owner_db: Database) -> Principal:
    email = platform_admin(owner_db)
    with owner_db.transaction(PLATFORM) as session:
        user = session.scalar(
            text("SELECT user_id FROM password_credentials WHERE email = :e"), {"e": email}
        )
    return Principal(user, "Platform Admin", True, None, None)


@pytest.fixture
def people(owner_db: Database) -> dict[str, Member]:
    source = make_member(owner_db, "OWNER", coaching_name="Source coaching")
    target = make_member(owner_db, "OWNER", coaching_name="Target coaching")
    return {
        "source": source,
        "target": target,
        "faculty": make_member(owner_db, "ADMIN", org_id=source.org_id),
        "stranger": make_member(owner_db, "OWNER", coaching_name="Someone else"),
    }


def _ask(db: Database, admin: Principal, people: dict[str, Member]) -> UUID:
    with db.transaction(TenantContext(is_platform=True, user_id=admin.user_id)) as session:
        row = service.request_copy(
            session,
            admin,
            source=people["source"].org_id,
            target=people["target"].org_id,
            request_id=None,
        )
        return row.id


def _run(db: Database, storage: LocalDiskStorage, people: dict[str, Member], copy_id: UUID) -> None:
    target = people["target"]
    job = Job(
        new_id(), service.JOB, {"copy_id": str(copy_id)}, target.org_id, target.user_id, 1, 1, None
    )
    with db.transaction(job.tenant_context) as session:
        service.run_copy(db, storage, session, job)


def _row(db: Database, member: Member, copy_id: UUID) -> DatasetCopy | None:
    with db.transaction(_ctx(member)) as session:
        row = session.get(DatasetCopy, copy_id)
        if row is not None:
            session.expunge(row)
        return row


def test_ask_approve_accept_and_copy(
    db: Database,
    owner_db: Database,
    storage: LocalDiskStorage,
    admin: Principal,
    people: dict[str, Member],
) -> None:
    _seed(db, owner_db, storage, people["source"])
    copy_id = _ask(db, admin, people)
    with pytest.raises(Conflict):  # one open copy per pair
        _ask(db, admin, people)

    def approve(session: Any, actor: Principal) -> Any:
        return service.approve(session, actor, copy_id, request_id=None)

    def accept(session: Any, actor: Principal) -> Any:
        return service.accept(session, actor, copy_id, request_id=None)

    for who in ("target", "faculty"):  # not the target's Owner, not an admin of the source
        with pytest.raises(PermissionDenied):
            _as(db, people[who], approve)
    with pytest.raises(NotFound):  # a stranger's coaching does not even see it
        _as(db, people["stranger"], approve)
    assert _row(db, people["stranger"], copy_id) is None
    with pytest.raises(Conflict):  # not approved yet
        _as(db, people["target"], accept)
    approved = _as(db, people["source"], approve)
    assert approved.counts["questions"] == 3 and approved.counts["syllabus_items"] == 4
    with pytest.raises(PermissionDenied):
        _as(db, people["source"], accept)
    _as(db, people["target"], accept)
    with db.transaction(_ctx(people["target"])) as session:
        queued = session.scalar(
            text("SELECT count(*) FROM jobs WHERE type = :t"), {"t": service.JOB}
        )
        assert queued == 1

    _run(db, storage, people, copy_id)
    done = _row(db, people["target"], copy_id)
    assert done is not None and done.state == "DONE"
    assert done.result["questions"]["questions_copied"] == 3
    with db.transaction(_ctx(people["target"])) as session:
        notes = session.scalars(
            select(QuestionExtra).where(QuestionExtra.key == "src.copied")
        ).all()
        assert len(notes) == 3
        assert {n.batch_id for n in notes} == {copy_id}
        assert all(str(n.value).startswith("Copied dataset, ") for n in notes)
        assert "Source coaching" not in str([n.value for n in notes])
        actions = set(
            session.scalars(
                text("SELECT action FROM audit_events WHERE entity_id = :i"), {"i": copy_id}
            )
        )
        assert actions == {
            "DATASET_COPY_REQUESTED",
            "DATASET_COPY_APPROVED",
            "DATASET_COPY_ACCEPTED",
            "DATASET_COPY_DONE",
        }
        actors = set(
            session.scalars(
                text("SELECT actor_user_id FROM audit_events WHERE entity_id = :i"), {"i": copy_id}
            )
        )
        assert people["source"].user_id not in actors  # who approved stays in the source's log
        told = session.execute(
            text("SELECT user_id, kind FROM notifications WHERE data->>'copy_id' = :i"),
            {"i": str(copy_id)},
        ).all()
        assert sorted(k for _, k in told) == ["DATASET_COPY_APPROVED", "DATASET_COPY_DONE"]
        assert {u for u, _ in told} == {people["target"].user_id}
    with db.transaction(_ctx(people["source"])) as session:
        told = session.scalars(
            text("SELECT kind FROM notifications WHERE data->>'copy_id' = :i"),
            {"i": str(copy_id)},
        ).all()
        assert told == ["DATASET_COPY_REQUESTED"]


def test_a_platform_admin_acting_inside_cannot_consent(
    db: Database, admin: Principal, people: dict[str, Member]
) -> None:
    copy_id = _ask(db, admin, people)
    source = people["source"]
    acting = Principal(
        admin.user_id, "Platform Admin", True, None, None, acting_organization_id=source.org_id
    )
    with (
        db.transaction(
            TenantContext(organization_id=source.org_id, user_id=admin.user_id)
        ) as session,
        pytest.raises(PermissionDenied),
    ):
        service.approve(session, acting, copy_id, request_id=None)
    with pytest.raises(PermissionDenied):  # and a coaching's Owner cannot ask
        _as(
            db,
            source,
            lambda s, a: service.request_copy(
                s, a, source=source.org_id, target=people["target"].org_id, request_id=None
            ),
        )


def test_a_failed_copy_is_archived_as_a_whole_and_can_be_asked_again(
    db: Database,
    owner_db: Database,
    storage: LocalDiskStorage,
    admin: Principal,
    people: dict[str, Member],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed(db, owner_db, storage, people["source"])
    copy_id = _ask(db, admin, people)
    _as(db, people["source"], lambda s, a: service.approve(s, a, copy_id, request_id=None))
    _as(db, people["target"], lambda s, a: service.accept(s, a, copy_id, request_id=None))
    real = service.copy_dataset

    def breaks_at_the_end(*args: Any, **kwargs: Any) -> Any:
        real(*args, **kwargs)
        raise RuntimeError("the disk is full")

    monkeypatch.setattr(service, "copy_dataset", breaks_at_the_end)
    _run(db, storage, people, copy_id)
    failed = _row(db, people["target"], copy_id)
    assert failed is not None and failed.state == "FAILED"
    assert failed.failure == "RuntimeError" and failed.result == {"archived": 3}
    with db.transaction(_ctx(people["target"])) as session:
        archived = session.scalars(select(QuestionMaster.archived_at)).all()
        assert len(archived) == 3 and all(a is not None for a in archived)
    _ask(db, admin, people)  # a failed copy no longer blocks asking again


def test_an_interrupted_copy_is_archived_and_failed(
    db: Database,
    owner_db: Database,
    storage: LocalDiskStorage,
    admin: Principal,
    people: dict[str, Member],
) -> None:
    _seed(db, owner_db, storage, people["source"])
    copy_id = _ask(db, admin, people)
    _as(db, people["source"], lambda s, a: service.approve(s, a, copy_id, request_id=None))
    _as(db, people["target"], lambda s, a: service.accept(s, a, copy_id, request_id=None))
    with db.transaction(_ctx(people["target"])) as session:
        session.execute(
            text("UPDATE dataset_copies SET state = 'RUNNING' WHERE id = :i"), {"i": copy_id}
        )
    _run(db, storage, people, copy_id)
    row = _row(db, people["target"], copy_id)
    assert row is not None and (row.state, row.failure) == ("FAILED", "WORKER_STOPPED")


def test_either_owner_may_decline_while_it_waits(
    db: Database, admin: Principal, people: dict[str, Member]
) -> None:
    copy_id = _ask(db, admin, people)
    row = _as(db, people["target"], lambda s, a: service.decline(s, a, copy_id, request_id=None))
    assert row.state == "DECLINED"
    with pytest.raises(Conflict):
        _as(db, people["source"], lambda s, a: service.approve(s, a, copy_id, request_id=None))
