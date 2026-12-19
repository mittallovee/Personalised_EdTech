# ruff: noqa: F811  - the fixtures are imported by name from the extraction tests, as pytest needs
"""M13 13c-2 (G-10, M13-D3 and D4): deleting an original for good.

A real PDF is uploaded, rendered, read with a scripted model, and one candidate is accepted into a
question. Then the original is purged: the file, its page pictures and its text go, every question
stays and reads exactly as before, open candidates are closed as "source deleted". The job is safe
to repeat and does nothing half done: a refusal by the cloud store or a crash changes nothing in
the database, and asking again finishes the job.
"""

from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, PermissionDenied, ValidationFailed
from qbank.core.jobs import JobRegistry, Worker
from qbank.core.ratelimit import LoginRateLimiter
from qbank.core.storage import LocalDiskStorage, NotAllowed, StorageError
from qbank.core.tenancy import TenantContext
from qbank.modules.ingestion import purge
from qbank.modules.ingestion.public import SANDBOX_JOB_TYPES
from qbank.modules.ingestion.purge import PurgeCounts, request_purge
from tests import ingest_samples as samples
from tests.integration.conftest import Member, make_member, sign_in
from tests.integration.test_ingest_extract import (  # noqa: F401 (fixtures used by name)
    FILES,
    INGEST,
    World,
    empty_queue,
    reading,
    world,
)

NAME = "paper.pdf"  # what World.upload_and_render calls every upload


@pytest.fixture(autouse=True)
def many_sign_ins(world: World) -> None:
    """Every call here signs in again; the sign-in limit (made for people, not tests) is lifted."""
    world.client.app.state.login_limiter = LoginRateLimiter(10_000, 10_000, 300)  # type: ignore[attr-defined]


def principal_of(member: Member, role: str) -> Principal:
    return Principal(
        user_id=member.user_id,
        display_name=role.title(),
        is_platform_admin=False,
        organization_id=member.org_id,
        role=role,
    )


def ask(
    world: World, who: str, file_id: str, role: str = "OWNER", name: str = NAME
) -> tuple[Any, PurgeCounts]:
    principal = principal_of(world.team[who], role)
    with world.client.app.state.db.transaction(principal.tenant_context) as session:
        return request_purge(session, principal, UUID(file_id), confirm_name=name, request_id=None)


class Flaky(LocalDiskStorage):
    """A folder that refuses a purge, or fails after a few of them."""

    def __init__(self, root: Path, *, refuse: bool = False, fail_after: int | None = None) -> None:
        super().__init__(root)
        self.refuse, self.fail_after, self.purged = refuse, fail_after, 0

    def purge(self, key: str) -> int:
        if self.refuse:
            raise NotAllowed("The server may not delete old file versions.")
        if self.fail_after is not None and self.purged >= self.fail_after:
            raise StorageError("The file could not be purged.")
        self.purged += 1
        return super().purge(key)


def run_purges(world: World, storage: LocalDiskStorage | None = None) -> None:
    registry = JobRegistry()
    purge.register_jobs(registry, storage or LocalDiskStorage(world.storage_dir))
    Worker(world.worker_db, registry, skip_types=SANDBOX_JOB_TYPES).run_until_idle()


def read_paper(world: World) -> tuple[str, list[dict[str, Any]]]:
    """Upload, render and read a two-page paper: two questions come from the first page."""
    file_id = world.upload_and_render(samples.pdf())
    world.provider.script.append(reading("What is 2 + 3?", "What is 4 + 5?"))
    assert world.extract(file_id).status_code == 202
    world.run_worker()
    return file_id, world.candidates(file_id)


def sql(world: World, query: str, **values: Any) -> list[Any]:
    with world.owner_db.transaction(TenantContext(is_platform=True)) as session:
        return list(session.execute(text(query), values))


def stored_files(world: World, member: str, file_id: str) -> list[Path]:
    org = world.storage_dir / "org" / str(world.team[member].org_id)
    return [
        path
        for folder in (org / "ingest", org / "ingest-pages")
        if folder.exists()
        for path in folder.rglob("*")
        if path.is_file() and file_id in path.parts
    ]


def actions(world: World, file_id: str) -> list[str]:
    rows = sql(
        world,
        "SELECT action FROM audit_events WHERE entity_id = :f AND action LIKE 'ORIGINAL_%'"
        " ORDER BY created_at, id",
        f=UUID(file_id),
    )
    return [row.action for row in rows]


def test_a_purged_original_is_gone_but_every_question_made_from_it_reads_as_before(
    world: World,
) -> None:
    file_id, found = read_paper(world)
    accepted = world.client.post(
        f"{INGEST}/candidates/{found[0]['id']}/accept", headers=world.headers("faculty")
    )
    assert accepted.status_code == 200, accepted.text
    made = [c["question_id"] for c in world.candidates(file_id) if c["question_id"]]
    assert len(made) == 1
    before = [
        world.client.get(f"/api/v1/questions/{q}", headers=world.headers("faculty")).json()
        for q in made
    ]
    assert stored_files(world, "owner", file_id), "the original and its pages are on disk"

    file, counts = ask(world, "owner", file_id)
    assert file.purge_requested_at is not None and file.purged_at is None
    assert counts.pages == 2 and counts.text_pages == 2 and counts.picture_files == 4
    assert counts.open_candidates == 1 and counts.questions_kept == 1
    run_purges(world)

    # The file, its pictures and its text are gone ...
    assert stored_files(world, "owner", file_id) == []
    (row,) = sql(
        world,
        "SELECT purge_requested_at, purged_at, file_name, byte_size"
        " FROM ingest_files WHERE id = :f",
        f=UUID(file_id),
    )
    assert row.purged_at is not None and row.file_name == NAME and row.byte_size > 0
    assert sql(world, "SELECT 1 FROM ingest_pages WHERE file_id = :f", f=UUID(file_id)) == []
    pages = world.client.get(f"{FILES}/{file_id}/pages", headers=world.headers("faculty"))
    assert pages.status_code == 200 and pages.json()["data"] == []
    assert (
        world.client.get(
            f"{FILES}/{file_id}/pages/1/image", headers=world.headers("faculty")
        ).status_code
        == 404
    )

    # ... and every question made from it reads exactly as before.
    after = [
        world.client.get(f"/api/v1/questions/{q}", headers=world.headers("faculty")).json()
        for q in made
    ]
    assert after == before
    listed = world.client.get("/api/v1/questions", headers=world.headers("faculty")).json()["data"]
    assert [item["id"] for item in listed] == made

    # The accepted candidate stays as it was; the open one is closed as "source deleted".
    states = {c["id"]: c for c in world.candidates(file_id)}
    assert states[found[0]["id"]]["state"] == "ACCEPTED"
    assert states[found[0]["id"]]["question_id"] == made[0]
    assert states[found[1]["id"]]["state"] == "REJECTED"
    assert states[found[1]["id"]]["reject_reason"] == purge.SOURCE_DELETED

    # The audit log says who asked and what was removed and kept.
    assert actions(world, file_id) == ["ORIGINAL_DELETE_REQUESTED", "ORIGINAL_PURGED"]
    (done,) = sql(
        world,
        "SELECT actor_user_id, after FROM audit_events WHERE entity_id = :f"
        " AND action = 'ORIGINAL_PURGED'",
        f=UUID(file_id),
    )
    assert done.actor_user_id == world.team["owner"].user_id
    assert done.after["pages"] == 2 and done.after["questions_kept"] == 1
    assert done.after["open_candidates_closed"] == 1 and done.after["copies_removed"] == 5

    # The storage dashboard no longer counts what is gone.
    dash = world.client.get("/api/v1/storage", headers=world.headers("owner")).json()
    assert dash["originals"] == {"files": 0, "bytes": 0}
    assert dash["page_pictures"] == {"pages": 0, "pages_not_counted": 0, "bytes": 0}
    assert dash["files"] == []


def test_asking_twice_deletes_once_and_a_deleted_original_cannot_be_asked_again(
    world: World,
) -> None:
    file_id, _ = read_paper(world)
    ask(world, "owner", file_id)
    ask(world, "owner", file_id)  # allowed while the job has not finished: it queues again
    run_purges(world)
    assert actions(world, file_id).count("ORIGINAL_PURGED") == 1
    with pytest.raises(Conflict) as again:
        ask(world, "owner", file_id)
    assert again.value.code == "INGEST_ALREADY_PURGED"


def test_the_file_name_must_be_typed_and_nothing_starts_without_it(world: World) -> None:
    file_id, _ = read_paper(world)
    with pytest.raises(ValidationFailed) as wrong:
        ask(world, "owner", file_id, name="something else.pdf")
    assert wrong.value.code == "INGEST_PURGE_NAME_MISMATCH"
    assert (
        sql(world, "SELECT purge_requested_at FROM ingest_files WHERE id = :f", f=UUID(file_id))[
            0
        ].purge_requested_at
        is None
    )
    assert actions(world, file_id) == []
    assert stored_files(world, "owner", file_id)


def test_only_admins_of_the_same_coaching_may_ask(world: World) -> None:
    file_id, _ = read_paper(world)
    with pytest.raises(PermissionDenied):
        ask(world, "faculty", file_id, role="FACULTY")  # not even the uploader
    with pytest.raises(NotFound):
        ask(world, "stranger", file_id, role="OWNER")  # an Owner of another coaching
    assert actions(world, file_id) == []
    assert stored_files(world, "owner", file_id)


def test_a_document_still_being_made_cannot_be_deleted_and_one_being_deleted_cannot_be_read(
    world: World,
) -> None:
    waiting = world.client.post(
        FILES, params={"file_name": NAME}, content=samples.pdf(), headers=world.headers("faculty")
    ).json()["id"]  # uploaded, not rendered yet
    with pytest.raises(Conflict) as busy:
        ask(world, "owner", waiting)
    assert busy.value.code == "INGEST_PURGE_BUSY"

    file_id, _ = read_paper(world)
    ask(world, "owner", file_id)  # asked, job not run yet
    again = world.extract(file_id)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "INGEST_BEING_DELETED"
    retry = world.client.post(f"{FILES}/{file_id}/retry", headers=world.headers("faculty"))
    assert retry.status_code == 409
    assert retry.json()["error"]["code"] == "INGEST_BEING_DELETED"


@pytest.mark.parametrize("how", ["refused", "crash"])
def test_a_refusal_or_crash_changes_nothing_in_the_database_and_asking_again_finishes(
    world: World, how: str
) -> None:
    file_id, found = read_paper(world)
    ask(world, "owner", file_id)
    broken = (
        Flaky(world.storage_dir, refuse=True)
        if how == "refused"
        else Flaky(world.storage_dir, fail_after=2)
    )
    run_purges(world, broken)

    # Some files may be gone (a crash), but the database still names every one of them.
    (row,) = sql(world, "SELECT purged_at FROM ingest_files WHERE id = :f", f=UUID(file_id))
    assert row.purged_at is None
    assert len(sql(world, "SELECT 1 FROM ingest_pages WHERE file_id = :f", f=UUID(file_id))) == 2
    assert [c["state"] for c in world.candidates(file_id)] == [c["state"] for c in found]
    assert "ORIGINAL_PURGED" not in actions(world, file_id)

    # Once the store allows it, asking again removes what is left and finishes.
    ask(world, "owner", file_id)
    run_purges(world)
    assert stored_files(world, "owner", file_id) == []
    assert actions(world, file_id).count("ORIGINAL_PURGED") == 1
    (done,) = sql(world, "SELECT purged_at FROM ingest_files WHERE id = :f", f=UUID(file_id))
    assert done.purged_at is not None


# --- The routes (13c-3): behind the flag original_deletion, off by default -------------------


def flag(world: World, on: bool) -> None:
    app = world.client.app
    app.state.settings = app.state.settings.model_copy(  # type: ignore[attr-defined]
        update={"feature_flags": "original_deletion" if on else ""}
    )


def queued(world: World, file_id: str) -> list[Any]:
    return sql(
        world,
        "SELECT 1 FROM jobs WHERE type = 'ingest.purge' AND payload->>'file_id' = :f",
        f=file_id,
    )


def purge_url(file_id: str, what: str = "purge") -> str:
    return f"{FILES}/{file_id}/{what}"


def test_while_the_flag_is_off_the_routes_do_not_exist_and_nothing_changes(world: World) -> None:
    file_id, _ = read_paper(world)
    seen = world.client.get(purge_url(file_id, "purge-preview"), headers=world.headers("owner"))
    assert seen.status_code == 404
    asked = world.client.post(
        purge_url(file_id), json={"confirm_name": NAME}, headers=world.headers("owner")
    )
    assert asked.status_code == 404
    # Signing in is checked before the flag, so the flag is not a way to probe without signing in.
    signed_out = TestClient(world.client.app)
    assert signed_out.get(purge_url(file_id, "purge-preview")).status_code == 401
    (row,) = sql(
        world, "SELECT purge_requested_at FROM ingest_files WHERE id = :f", f=UUID(file_id)
    )
    assert row.purge_requested_at is None
    assert actions(world, file_id) == []
    assert queued(world, file_id) == []
    # The flag is also what the web app reads to show the button.
    features = world.client.get("/api/v1/features", headers=world.headers("owner")).json()
    assert "original_deletion" not in features["enabled"]


def test_with_the_flag_on_the_owner_sees_the_counts_types_the_name_and_it_is_deleted(
    world: World,
) -> None:
    flag(world, True)
    file_id, found = read_paper(world)
    owner = world.headers("owner")

    seen = world.client.get(purge_url(file_id, "purge-preview"), headers=owner)
    assert seen.status_code == 200, seen.text
    assert seen.json() == {
        "file_name": NAME,
        "can_delete": True,
        "pages": 2,
        "picture_files": 4,
        "text_pages": 2,
        "bytes": seen.json()["bytes"],
        "open_candidates": len(found),
        "questions_kept": 0,
        "backups_note": "Backups keep this file until they expire, up to 6 months.",
    }

    wrong = world.client.post(purge_url(file_id), json={"confirm_name": "other.pdf"}, headers=owner)
    assert wrong.status_code == 422
    assert wrong.json()["error"]["code"] == "INGEST_PURGE_NAME_MISMATCH"
    assert stored_files(world, "owner", file_id)

    asked = world.client.post(purge_url(file_id), json={"confirm_name": NAME}, headers=owner)
    assert asked.status_code == 202, asked.text
    assert asked.json()["purge_requested_at"] is not None and asked.json()["purged_at"] is None
    assert (
        world.client.get(purge_url(file_id, "purge-preview"), headers=owner).json()["can_delete"]
        is False
    )

    run_purges(world)
    shown = world.file(file_id, "owner")
    assert shown["purged_at"] is not None and shown["file_name"] == NAME
    assert stored_files(world, "owner", file_id) == []
    assert actions(world, file_id) == ["ORIGINAL_DELETE_REQUESTED", "ORIGINAL_PURGED"]

    # (Reading the file above signed in again, so the earlier CSRF token is stale: use a new one.)
    again = world.client.post(
        purge_url(file_id), json={"confirm_name": NAME}, headers=world.headers("owner")
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "INGEST_ALREADY_PURGED"


def test_with_the_flag_on_only_an_owner_or_admin_of_that_coaching_may_ask(world: World) -> None:
    flag(world, True)
    file_id, _ = read_paper(world)
    body = {"confirm_name": NAME}
    for who in ("faculty", "colleague"):  # even the person who sent the file
        headers = world.headers(who)
        assert (
            world.client.get(purge_url(file_id, "purge-preview"), headers=headers).status_code
            == 403
        )
        assert world.client.post(purge_url(file_id), json=body, headers=headers).status_code == 403
    other_faculty = world.headers("stranger")  # another coaching's faculty: refused by role
    assert (
        world.client.get(purge_url(file_id, "purge-preview"), headers=other_faculty).status_code
        == 403
    )
    # Another coaching's Owner may delete in their own coaching, but cannot even see this file.
    outsider = make_member(world.owner_db, "OWNER")
    stranger = sign_in(world.client, outsider.email)
    assert (
        world.client.get(purge_url(file_id, "purge-preview"), headers=stranger).status_code == 404
    )
    assert world.client.post(purge_url(file_id), json=body, headers=stranger).status_code == 404
    assert queued(world, file_id) == []
    assert actions(world, file_id) == []


def test_a_document_still_being_made_is_not_deletable(world: World) -> None:
    flag(world, True)
    owner = world.headers("owner")
    made = world.client.post(
        FILES, params={"file_name": NAME}, content=samples.pdf(), headers=owner
    )
    assert made.status_code == 201, made.text
    file_id = made.json()["id"]
    assert (
        world.client.get(purge_url(file_id, "purge-preview"), headers=owner).json()["can_delete"]
        is False
    )
    asked = world.client.post(purge_url(file_id), json={"confirm_name": NAME}, headers=owner)
    assert asked.status_code == 409
    assert asked.json()["error"]["code"] == "INGEST_PURGE_BUSY"
    missing = world.client.post(purge_url(file_id), json={}, headers=owner)
    assert missing.status_code == 400
