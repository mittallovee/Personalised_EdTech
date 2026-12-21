"""M13 PR 13a: the storage dashboard (G-10, M13-D2).

It adds up what the database knows: originals, the pages made from them and the pictures of
questions. Admins only; one coaching never sees another's numbers; a page made before sizes were
kept is "not counted" (never zero) until ``measure_pages`` has read it once.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.jobs import JobRegistry, Worker
from qbank.core.storage import LocalDiskStorage
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.ingestion.public import SANDBOX_JOB_TYPES, measure_pages
from qbank.modules.ingestion.render import jobs as render_jobs
from tests import ingest_samples as samples
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in

FILES = "/api/v1/ingest/files"
STORAGE = "/api/v1/storage"


@pytest.fixture(autouse=True)
def empty_queue(owner_db: Database) -> None:
    with owner_db.transaction(TenantContext(is_platform=True)) as session:
        session.execute(
            text("UPDATE jobs SET state = 'FAILED' WHERE state IN ('QUEUED', 'RUNNING')")
        )


@pytest.fixture
def storage_dir(tmp_path: Path) -> Path:
    return tmp_path / "storage"


@pytest.fixture
def client(migrated_database: MigratedDatabase, storage_dir: Path) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        storage_dir=storage_dir,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def ingest_db(migrated_database: MigratedDatabase) -> Iterator[Database]:
    database = Database(migrated_database.ingest_url)
    yield database
    database.dispose()


@pytest.fixture
def team(owner_db: Database) -> dict[str, Member]:
    owner = make_member(owner_db, "OWNER")
    return {
        "owner": owner,
        "admin": make_member(owner_db, "ADMIN", org_id=owner.org_id),
        "faculty": make_member(owner_db, "FACULTY", org_id=owner.org_id),
        "stranger": make_member(owner_db, "OWNER"),  # another coaching
    }


def upload_and_render(
    client: TestClient, member: Member, ingest_db: Database, storage_dir: Path, name: str
) -> str:
    made = client.post(
        FILES,
        params={"file_name": name},
        content=samples.pdf(samples.PAGE_TEXT),
        headers=sign_in(client, member.email),
    )
    assert made.status_code == 201, made.text
    registry = JobRegistry()
    render_jobs.register_jobs(registry, LocalDiskStorage(storage_dir))
    Worker(ingest_db, registry, only_types=SANDBOX_JOB_TYPES).run_until_idle()
    file_id: str = made.json()["id"]
    return file_id


def dashboard(client: TestClient, member: Member, **params: Any) -> dict[str, Any]:
    got = client.get(STORAGE, params=params, headers=sign_in(client, member.email))
    assert got.status_code == 200, got.text
    body: dict[str, Any] = got.json()
    return body


def bytes_on_disk(storage_dir: Path, member: Member, file_id: str) -> int:
    folder = storage_dir / "org" / str(member.org_id) / "ingest-pages" / file_id
    return sum(path.stat().st_size for path in folder.rglob("*") if path.is_file())


def test_an_admin_sees_originals_and_page_bytes_that_match_what_is_stored(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    storage_dir: Path,
) -> None:
    file_id = upload_and_render(client, team["faculty"], ingest_db, storage_dir, "Paper A.pdf")
    stored = bytes_on_disk(storage_dir, team["owner"], file_id)
    assert stored > 0
    for who in ("owner", "admin"):
        body = dashboard(client, team[who])
        assert body["originals"]["files"] == 1
        assert body["page_pictures"] == {"pages": 3, "pages_not_counted": 0, "bytes": stored}
        assert body["question_pictures"] == {"pictures": 0, "bytes": 0}
        assert body["total_bytes"] == body["originals"]["bytes"] + stored
        (entry,) = body["files"]
        assert entry["id"] == file_id and entry["file_name"] == "Paper A.pdf"
        assert (entry["pages"], entry["page_bytes"], entry["questions_made"]) == (3, stored, 0)
        assert entry["uploaded_by_name"] == "Test Faculty"
        assert entry["byte_size"] == body["originals"]["bytes"]


def test_faculty_may_not_see_the_dashboard_and_nobody_without_a_session_may_either(
    client: TestClient, team: dict[str, Member]
) -> None:
    denied = client.get(STORAGE, headers=sign_in(client, team["faculty"].email))
    assert denied.status_code == 403
    client.cookies.clear()
    assert client.get(STORAGE).status_code == 401


def test_another_coaching_sees_only_its_own_numbers(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    storage_dir: Path,
) -> None:
    upload_and_render(client, team["faculty"], ingest_db, storage_dir, "Ours.pdf")
    theirs = dashboard(client, team["stranger"])
    assert theirs["originals"] == {"files": 0, "bytes": 0}
    assert theirs["page_pictures"] == {"pages": 0, "pages_not_counted": 0, "bytes": 0}
    assert theirs["files"] == [] and theirs["total_bytes"] == 0


def test_the_biggest_originals_come_first_and_the_list_is_limited(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    storage_dir: Path,
) -> None:
    headers = sign_in(client, team["faculty"].email)
    small = client.post(
        FILES,
        params={"file_name": "small.png"},
        content=samples.picture("PNG"),
        headers=headers,
    ).json()["id"]
    big = upload_and_render(client, team["faculty"], ingest_db, storage_dir, "big.pdf")
    body = dashboard(client, team["owner"])
    assert [f["id"] for f in body["files"]] == [big, small]
    assert [f["id"] for f in dashboard(client, team["owner"], limit=1)["files"]] == [big]
    owner_headers = sign_in(client, team["owner"].email)
    assert client.get(STORAGE, params={"limit": 0}, headers=owner_headers).status_code == 400


def test_accepted_candidates_count_as_questions_made(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    owner_db: Database,
    storage_dir: Path,
) -> None:
    file_id = upload_and_render(client, team["faculty"], ingest_db, storage_dir, "Paper B.pdf")
    org = team["owner"].org_id
    run_id = uuid4()
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        session.execute(
            text(
                "INSERT INTO ingest_runs (id, organization_id, file_id, requested_by, model_ref,"
                " prompt_version, prompt_hash, pages_total) VALUES (:r, :o, :f, :u, :m, 'v1', 'h',"
                " 3)"
            ),
            {"r": run_id, "o": org, "f": file_id, "u": team["faculty"].user_id, "m": uuid4()},
        )
        for ordinal, (state, question) in enumerate(
            [("ACCEPTED", uuid4()), ("ACCEPTED", uuid4()), ("REJECTED", None), ("NEW", None)],
            start=1,
        ):
            session.execute(
                text(
                    "INSERT INTO ingest_candidates (id, organization_id, file_id, run_id, page_no,"
                    " ordinal, raw, content, confidence, state, question_id) VALUES (:i, :o, :f,"
                    " :r, 1, :n, '{}', '{}', 'HIGH', :s, :q)"
                ),
                {
                    "i": uuid4(),
                    "o": org,
                    "f": file_id,
                    "r": run_id,
                    "n": ordinal,
                    "s": state,
                    "q": question,
                },
            )
    (entry,) = dashboard(client, team["owner"])["files"]
    assert entry["questions_made"] == 2


def test_pages_made_before_sizes_were_kept_are_not_counted_until_measured(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    owner_db: Database,
    storage_dir: Path,
) -> None:
    file_id = upload_and_render(client, team["faculty"], ingest_db, storage_dir, "Old.pdf")
    stored = bytes_on_disk(storage_dir, team["owner"], file_id)
    context = TenantContext(organization_id=team["owner"].org_id)
    with owner_db.transaction(context) as session:  # as if made before migration 0067
        session.execute(
            text("UPDATE ingest_pages SET image_bytes = NULL WHERE organization_id = :o"),
            {"o": team["owner"].org_id},
        )
    before = dashboard(client, team["owner"])
    assert before["page_pictures"] == {"pages": 3, "pages_not_counted": 3, "bytes": 0}
    assert before["files"][0]["pages_not_counted"] == 3

    storage = LocalDiskStorage(storage_dir)
    org = team["owner"].org_id
    with owner_db.transaction(context) as session:
        assert measure_pages(session, storage, org, batch=2) == 2  # in batches
    with owner_db.transaction(context) as session:
        assert measure_pages(session, storage, org, batch=2) == 1
    with owner_db.transaction(context) as session:
        assert measure_pages(session, storage, org, batch=2) == 0  # nothing left: safe to repeat
    after = dashboard(client, team["owner"])
    assert after["page_pictures"] == {"pages": 3, "pages_not_counted": 0, "bytes": stored}


def test_a_missing_stored_picture_counts_as_zero_bytes(
    client: TestClient,
    team: dict[str, Member],
    ingest_db: Database,
    owner_db: Database,
    storage_dir: Path,
) -> None:
    file_id = upload_and_render(client, team["faculty"], ingest_db, storage_dir, "Gone.pdf")
    folder = storage_dir / "org" / str(team["owner"].org_id) / "ingest-pages" / file_id
    for path in folder.rglob("*"):
        if path.is_file():
            path.unlink()
    context = TenantContext(organization_id=team["owner"].org_id)
    with owner_db.transaction(context) as session:
        session.execute(
            text("UPDATE ingest_pages SET image_bytes = NULL WHERE organization_id = :o"),
            {"o": team["owner"].org_id},
        )
        assert measure_pages(session, LocalDiskStorage(storage_dir), team["owner"].org_id) == 3
    assert dashboard(client, team["owner"])["page_pictures"]["bytes"] == 0
