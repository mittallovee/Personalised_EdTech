"""J-01 through the real API, a migrated database and the restricted application role."""

from collections.abc import Iterator
from io import BytesIO
from typing import Any
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
from tests.integration.question_support import ready_for, seed_catalogue
from tests.integration.test_bank_search import make_settings, publish_through, start

PATH = "/api/v1/test-papers"


@pytest.fixture
def browser(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    with TestClient(create_app(make_settings(migrated_database))) as client:
        yield client


@pytest.fixture
def team(owner_db: Database) -> dict[str, Member]:
    owner = make_member(owner_db, "OWNER")
    return {
        "owner": owner,
        "author": make_member(owner_db, "FACULTY", org_id=owner.org_id),
        "qc": make_member(owner_db, "FACULTY", org_id=owner.org_id, grants=["QC"]),
        "approver": make_member(owner_db, "FACULTY", org_id=owner.org_id, grants=["APPROVE"]),
        "publisher": make_member(owner_db, "FACULTY", org_id=owner.org_id, grants=["PUBLISH"]),
        "other": make_member(owner_db, "FACULTY", org_id=owner.org_id),
        "outside": make_member(owner_db, "OWNER"),
    }


def body(question_ids: list[str], *, title: str = "Physics mock", count: int = 1) -> dict[str, Any]:
    return {
        "title": title,
        "sections": [
            {
                "title": "Mechanics",
                "correct_marks": 4,
                "incorrect_marks": -1,
                "target_count": count,
                "question_ids": question_ids,
            }
        ],
    }


def test_author_to_publish_to_immutable_versions(
    browser: TestClient, owner_db: Database, db: Database, team: dict[str, Member]
) -> None:
    catalogue = seed_catalogue(owner_db, team["owner"].org_id)
    question = publish_through(browser, team, start(browser, team, ready_for(catalogue)))
    author = sign_in(browser, team["author"].email)
    created = browser.post(PATH, json={"title": "Physics mock"}, headers=author)
    assert created.status_code == 201, created.text
    url = f"{PATH}/{created.json()['id']}"
    saved = browser.put(
        url, json=body([question["id"]]), headers={**author, "If-Match": created.headers["ETag"]}
    )
    assert saved.status_code == 200, saved.text
    assert saved.headers["ETag"] == '"rev-2"'
    assert browser.put(url, json=body([question["id"]]), headers=author).status_code == 428
    denied = browser.post(f"{url}/publish", headers={**author, "If-Match": '"rev-2"'})
    assert denied.status_code == 403, denied.text
    admin = sign_in(browser, team["owner"].email)
    assert (
        browser.post(f"{url}/publish", headers={**admin, "If-Match": '"rev-1"'}).status_code == 412
    )

    published = browser.post(f"{url}/publish", headers={**admin, "If-Match": '"rev-2"'})
    assert published.status_code == 200, published.text
    one = published.json()
    assert one["number"] == 1 and len(one["hash"]) == 64
    assert one["snapshot"]["max_marks"] == 4
    item = one["snapshot"]["sections"][0]["questions"][0]
    assert item["master_id"] == question["id"]
    assert item["content"]["answer"] == question["content"]["answer"]
    assert item["revision_id"] == question["review_revision_id"]
    assert browser.post(f"{url}/publish", headers={**admin, "If-Match": '"rev-2"'}).json() == one

    second = browser.put(
        url,
        json=body([question["id"]], title="Updated Physics mock"),
        headers={**admin, "If-Match": '"rev-2"'},
    )
    assert second.status_code == 200, second.text
    v2 = browser.post(f"{url}/publish", headers={**admin, "If-Match": '"rev-3"'}).json()
    assert v2["number"] == 2 and v2["hash"] != one["hash"]
    assert browser.get(f"{url}/versions/1", headers=admin).json() == one
    assert [r["number"] for r in browser.get(f"{url}/versions", headers=admin).json()] == [2, 1]
    download = f"{url}/versions/1/word"
    for layout in ("student", "key", "worked"):
        word = browser.get(download, params={"layout": layout}, headers=admin)
        assert word.status_code == 200, word.text
        assert word.headers["content-disposition"].endswith(f'{layout}.docx"')
        assert word.headers["cache-control"] == "no-store"
        with ZipFile(BytesIO(word.content)) as archive:
            text_xml = archive.read("word/document.xml")
            assert b"Physics mock" in text_xml
            assert b"Updated Physics mock" not in text_xml
            assert (b"Answer:" in text_xml) == (layout != "student")
    outside = sign_in(browser, team["outside"].email)
    assert browser.get(download, headers=outside).status_code == 404
    assert browser.get(download, headers=sign_in(browser, team["other"].email)).status_code == 404
    with (
        pytest.raises(ProgrammingError),
        db.transaction(
            TenantContext(
                organization_id=team["owner"].org_id,
                user_id=team["owner"].user_id,
            )
        ) as session,
    ):
        session.execute(text("UPDATE test_paper_versions SET snapshot = '{}'::jsonb"))


def test_unpublished_duplicate_shortfall_and_cross_coaching_are_rejected(
    browser: TestClient, owner_db: Database, team: dict[str, Member]
) -> None:
    catalogue = seed_catalogue(owner_db, team["owner"].org_id)
    draft = start(browser, team, ready_for(catalogue))
    actor = sign_in(browser, team["owner"].email)
    created = browser.post(PATH, json={"title": "Test"}, headers=actor)
    assert created.status_code == 201
    url = f"{PATH}/{created.json()['id']}"
    revision = {**actor, "If-Match": '"rev-1"'}
    unavailable = browser.put(url, json=body([draft["id"]]), headers=revision)
    assert unavailable.status_code == 422
    assert unavailable.json()["error"]["code"] == "PAPER_QUESTION_UNAVAILABLE"
    duplicate = browser.put(url, json=body([draft["id"], draft["id"]]), headers=revision)
    assert duplicate.status_code == 400
    incomplete = browser.post(f"{url}/publish", headers=revision)
    assert incomplete.status_code == 422
    assert incomplete.json()["error"]["code"] == "PAPER_SECTION_INCOMPLETE"
    colleague = sign_in(browser, team["other"].email)
    assert browser.get(url, headers=colleague).status_code == 404
    outside = sign_in(browser, team["outside"].email)
    assert browser.get(url, headers=outside).status_code == 404
    assert browser.get(f"{url}/versions/1", headers=outside).status_code == 404
    assert browser.get(PATH, headers=outside).json()["data"] == []


def test_autofill_is_deterministic_scoped_and_reserves_manual_families(
    browser: TestClient, owner_db: Database, team: dict[str, Member]
) -> None:
    coaching = team["owner"]
    catalogue = seed_catalogue(owner_db, coaching.org_id)

    def question(stem: str, difficulty: int, *, published: bool = True) -> str:
        content = ready_for(catalogue)
        content["stem"] = [{"kind": "paragraph", "text": stem}]
        content["metadata"]["difficulty"] = difficulty
        row = start(browser, team, content)
        return (publish_through(browser, team, row) if published else row)["id"]

    hard_a = question("Vector example alpha: find magnitude.", 8)
    hard_b = question("Vector example beta: find direction.", 8)
    moderate_a = question("Vector example gamma: find component.", 4)
    question("Vector unpublished example.", 4, published=False)
    with owner_db.transaction(TenantContext(organization_id=coaching.org_id)) as session:
        session.execute(
            text(
                "INSERT INTO question_links (id, organization_id, kind, source_master_id, "
                "source_version_number, target_master_id, language, created_by) "
                "VALUES (gen_random_uuid(), :org, 'VARIANT', :source, 1, :target, 'en', :actor)"
            ),
            {
                "org": coaching.org_id,
                "source": hard_a,
                "target": moderate_a,
                "actor": coaching.user_id,
            },
        )
    actor = sign_in(browser, coaching.email)
    created = browser.post(PATH, json={"title": "Vector paper"}, headers=actor).json()
    path = f"{PATH}/{created['id']}"
    request = {
        "draft": body([], count=2),
        "section_index": 0,
        "filters": {"words": "vector", "subject_id": str(catalogue.subject_id)},
    }
    request["draft"]["sections"][0].update(
        selection_seed="vector-2027",
        difficulty_quotas=[{"level": 8, "count": 1}, {"level": 4, "count": 1}],
    )
    result = browser.post(f"{path}/auto-fill", json=request, headers=actor)
    assert result.status_code == 200, result.text
    assert {q["id"] for q in result.json()["questions"]} == {hard_b, moderate_a}
    assert browser.post(f"{path}/auto-fill", json=request, headers=actor).json() == result.json()
    request["draft"]["sections"].append({"title": "Manual picks", "question_ids": [hard_a]})
    short = browser.post(f"{path}/auto-fill", json=request, headers=actor)
    assert short.status_code == 200, short.text
    assert short.json()["questions"] == [] and short.json()["missing"] == 1
    assert short.json()["deficits"] == [{"level": 4, "missing": 1}]
    assert browser.get(path, headers=actor).json() == created
    outside = sign_in(browser, team["outside"].email)
    assert browser.post(f"{path}/auto-fill", json=request, headers=outside).status_code == 404
