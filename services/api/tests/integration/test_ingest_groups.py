# ruff: noqa: F811  - the fixtures are imported by name from the extraction tests, as pytest needs
"""M9 9f (T77): papers, answer keys and solutions are grouped, and a person can correct it.

Files are uploaded and read through the real pipeline with a scripted model. The AI proposes a group
from the titles on the pages; a person's choice is final; faculty see only their own files;
"question 1" in two papers never joins them.
"""

from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import text

from qbank.core.ratelimit import LoginRateLimiter
from qbank.core.tenancy import TenantContext
from qbank.modules.ingestion import groups as groups_module
from tests import ingest_samples as samples
from tests.integration.test_ingest_extract import (  # noqa: F401 (fixtures used by name)
    FILES,
    World,
    empty_queue,
    key,
    v2,
    world,
)

GROUPS = "/api/v1/ingest/groups"


@pytest.fixture(autouse=True)
def many_sign_ins(world: World) -> None:
    """The tests here act as several people in turn, and every change signs in again; the sign-in
    limit (made for people, not for tests) is lifted."""
    world.client.app.state.login_limiter = LoginRateLimiter(10_000, 10_000, 300)  # type: ignore[attr-defined]


def read_file(world: World, who: str, script: Any) -> str:
    """Upload a one-page file as ``who``, read it with the scripted answer, return its id."""
    file_id = world.upload_and_render(samples.pdf(samples.PAGE_TEXT[:1]), who)
    world.provider.script.append(script)
    started = world.extract(file_id, who)
    assert started.status_code == 202, started.text
    world.run_worker()
    assert world.file(file_id, who)["state"] == "DONE"
    return file_id


def titled(title: str, *stems: str) -> Any:
    return v2(*stems, paper_title=title)


def groups_of(world: World, who: str) -> list[dict[str, Any]]:
    got = world.client.get(GROUPS, headers=world.headers(who))
    assert got.status_code == 200, got.text
    data: list[dict[str, Any]] = got.json()["data"]
    return data


def roles(group: dict[str, Any]) -> dict[str, str]:
    return {f["file_id"]: f["role"] for f in group["files"]}


def test_a_paper_and_its_key_uploaded_apart_land_in_one_group(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    answer_key = read_file(
        world, "faculty", key(("1", "B", None), paper_title="Mock Test 7 - Answer Key")
    )
    (group,) = groups_of(world, "faculty")
    assert (
        group["label"] == "Mock Test 7" and group["source"] == "AI" and group["hidden_files"] == 0
    )
    assert roles(group) == {paper: "PAPER", answer_key: "KEY"}
    evidence = {f["file_id"]: f["evidence"] for f in group["files"]}
    assert "1 page of questions" in (evidence[paper] or "")
    assert "1 page of an answer key" in (evidence[answer_key] or "")
    assert all(f["source"] == "AI" for f in group["files"])


def test_the_same_question_number_in_two_papers_never_joins_them(world: World) -> None:
    first = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    second = read_file(world, "faculty", titled("Mock Test 8", "Q one"))  # also question 1
    found = groups_of(world, "faculty")
    assert sorted(g["label"] for g in found) == ["Mock Test 7", "Mock Test 8"]
    assert {fid for g in found for fid in roles(g)} == {first, second}
    assert all(len(g["files"]) == 1 for g in found)


def test_a_file_with_no_title_stays_out_of_every_group(world: World) -> None:
    read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    read_file(world, "faculty", v2("Q two", paper_title=None))
    assert [g["label"] for g in groups_of(world, "faculty")] == ["Mock Test 7"]


def test_a_person_moves_a_file_and_the_ai_never_moves_it_back(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    answer_key = read_file(world, "faculty", key(("1", "B", None), paper_title="Mock Test 7 Key"))
    (group,) = groups_of(world, "faculty")
    headers = world.headers("faculty")
    # The faculty takes the key out of the paper's group: it gets a group of its own.
    moved = world.client.put(
        f"{FILES}/{answer_key}/group",
        json={"new_group_label": "Key, checked by hand", "role": "KEY"},
        headers=headers,
    )
    assert moved.status_code == 200, moved.text
    assert moved.json()["source"] == "PERSON" and moved.json()["files"][0]["source"] == "PERSON"
    assert {g["label"] for g in groups_of(world, "faculty")} == {
        "Mock Test 7",
        "Key, checked by hand",
    }
    # Reading the key again (same title on its page) changes nothing: a person decided.
    world.provider.script.append(key(("1", "B", None), paper_title="Mock Test 7 Key"))
    assert world.extract(answer_key).status_code == 202
    world.run_worker()
    after = {g["label"]: roles(g) for g in groups_of(world, "faculty")}
    assert after == {"Mock Test 7": {paper: "PAPER"}, "Key, checked by hand": {answer_key: "KEY"}}
    assert group["id"] in {g["id"] for g in groups_of(world, "faculty")}  # the paper's group stayed


def test_moving_a_file_into_an_existing_group_and_the_audit_trail(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    other = read_file(world, "faculty", titled("Something else", "Q one"))
    (target,) = [g for g in groups_of(world, "faculty") if g["label"] == "Mock Test 7"]
    moved = world.client.put(
        f"{FILES}/{other}/group",
        json={"group_id": target["id"], "role": "SOLUTIONS"},
        headers=world.headers("faculty"),
    )
    assert moved.status_code == 200, moved.text
    assert roles(moved.json()) == {paper: "PAPER", other: "SOLUTIONS"}
    # The emptied group went away, and the move is in the audit log.
    assert [g["label"] for g in groups_of(world, "faculty")] == ["Mock Test 7"]
    with world.owner_db.transaction(TenantContext(is_platform=True)) as session:
        actions = list(
            session.scalars(
                text(
                    "SELECT action FROM audit_events"
                    " WHERE entity_id = :f AND action = 'INGEST_FILE_GROUPED'"
                ),
                {"f": other},
            )
        )
    assert actions == ["INGEST_FILE_GROUPED"]


def test_faculty_see_only_their_files_and_an_admin_sees_all(world: World) -> None:
    mine = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    theirs = read_file(world, "colleague", key(("1", "B", None), paper_title="Mock Test 7 Key"))
    (seen,) = groups_of(world, "faculty")
    assert roles(seen) == {mine: "PAPER"} and seen["hidden_files"] == 1  # counted, never named
    (colleague_view,) = groups_of(world, "colleague")
    assert roles(colleague_view) == {theirs: "KEY"} and colleague_view["hidden_files"] == 1
    (everything,) = groups_of(world, "owner")
    assert roles(everything) == {mine: "PAPER", theirs: "KEY"} and everything["hidden_files"] == 0
    assert groups_of(world, "stranger") == []  # another coaching sees nothing


def test_faculty_cannot_use_a_group_that_holds_someone_elses_file(world: World) -> None:
    read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    read_file(world, "colleague", key(("1", "B", None), paper_title="Mock Test 7 Key"))
    mine = read_file(world, "colleague", titled("Mock Test 9", "Q one"))
    (shared,) = [g for g in groups_of(world, "owner") if g["label"] == "Mock Test 7"]
    refused = world.client.put(
        f"{FILES}/{mine}/group",
        json={"group_id": shared["id"], "role": "PAPER"},
        headers=world.headers("colleague"),
    )
    assert (
        refused.status_code == 404
    )  # the group is not theirs to use, and its existence is not shown
    renamed = world.client.patch(
        f"/api/v1/ingest/groups/{shared['id']}",
        json={"label": "Hijacked"},
        headers=world.headers("colleague"),
    )
    assert renamed.status_code == 404
    # An admin may do both.
    ok = world.client.patch(
        f"/api/v1/ingest/groups/{shared['id']}",
        json={"label": "Mock Test 7 (checked)"},
        headers=world.headers("owner"),
    )
    assert ok.status_code == 200 and ok.json()["label"] == "Mock Test 7 (checked)"


def test_one_of_group_id_or_a_new_name_is_needed_and_a_stranger_cannot_place_a_file(
    world: World,
) -> None:
    mine = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    both = world.client.put(
        f"{FILES}/{mine}/group",
        json={"role": "PAPER"},
        headers=world.headers("faculty"),
    )
    assert both.status_code == 400
    stranger = world.client.put(
        f"{FILES}/{mine}/group",
        json={"new_group_label": "Mine now", "role": "PAPER"},
        headers=world.headers("stranger"),
    )
    assert stranger.status_code == 404


def test_a_failure_in_grouping_never_fails_the_reading(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_session: Any, _file_id: UUID) -> None:
        raise RuntimeError("grouping went wrong")

    monkeypatch.setattr(groups_module, "place_after_reading", broken)
    file_id = read_file(world, "faculty", titled("Mock Test 7", "Q one"))  # DONE is asserted inside
    assert len(world.candidates(file_id)) == 1
    assert groups_of(world, "faculty") == []  # simply ungrouped, for a person to place
