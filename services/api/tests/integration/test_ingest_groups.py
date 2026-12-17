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


def titled(title: str, *stems: str, **changes: Any) -> Any:
    return v2(*stems, paper_title=title, **changes)


def unanswered(script: Any) -> Any:
    """The same page, but the paper itself prints no answers (only the key has them)."""
    for question in script.data["questions"]:
        question["answer_text"] = None
    return script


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


# --- Matching the paper to its key (M9 9g, T76) -------------------------------------------------


def candidates_by_number(
    world: World, file_id: str, who: str = "faculty"
) -> dict[str, dict[str, Any]]:
    return {c["printed_number"]: c for c in world.candidates(file_id, who)}


def paper_and_key(world: World, *, key_first: bool = False) -> tuple[str, str]:
    """A two-question paper (the page itself prints B for both) and a key that says 1: B, 2: C and
    has a line, 9, for a question the paper does not have."""
    paper_script = titled("Mock Test 7", "Q one", "Q two")
    key_script = key(
        ("1", "B", "Because."), ("2", "C", None), ("9", "A", None), paper_title="Mock Test 7 Key"
    )
    if key_first:
        answer_key = read_file(world, "faculty", key_script)
        return read_file(world, "faculty", paper_script), answer_key
    paper = read_file(world, "faculty", paper_script)
    return paper, read_file(world, "faculty", key_script)


def test_the_paper_is_matched_to_its_key_and_every_line_is_accounted_for(world: World) -> None:
    paper, answer_key = paper_and_key(world)
    found = candidates_by_number(world, paper)
    one, two = found["1"], found["2"]
    assert one["pairing"] == "MATCHED" and one["pairing_note"] is None
    assert one["key"]["answer_text"] == "B" and one["key"]["solution_text"] == "Because."
    assert (one["key"]["file_id"], one["key"]["page_no"]) == (answer_key, 1)
    # The page printed B for question 2; the key says C: shown as a conflict with both answers.
    assert (
        two["pairing"] == "CONFLICT" and two["pairing_note"] == "The page prints B, the key says C."
    )
    assert two["key"]["answer_text"] == "C"
    # The key is a suggestion beside the question: the page's own answer is untouched.
    assert one["content"]["answer"] == two["content"]["answer"] == {"option_id": "B"}
    (group,) = groups_of(world, "faculty")
    summary = group["pairing"]
    assert (summary["questions"], summary["matched"], summary["conflict"]) == (2, 1, 1)
    assert (summary["ambiguous"], summary["none"]) == (0, 0)
    (loose,) = summary["unmatched_key_lines"]  # the line for number 9: never dropped
    assert (loose["number"], loose["answer_text"], loose["file_name"]) == ("9", "A", "paper.pdf")


def test_it_does_not_matter_which_file_is_read_first(world: World) -> None:
    paper, _ = paper_and_key(world, key_first=True)
    found = candidates_by_number(world, paper)
    assert (found["1"]["pairing"], found["2"]["pairing"]) == ("MATCHED", "CONFLICT")


def test_reading_the_paper_again_does_not_make_every_number_appear_twice(world: World) -> None:
    paper, _ = paper_and_key(world)
    world.provider.script.append(titled("Mock Test 7", "Q one", "Q two"))
    assert world.extract(paper).status_code == 202
    world.run_worker()
    again = world.candidates(paper)
    assert len(again) == 4  # both readings are kept...
    (group,) = groups_of(world, "faculty")
    assert group["pairing"]["ambiguous"] == 0  # ...but only the newest reading is matched
    assert group["pairing"]["questions"] == 2


def test_a_number_printed_twice_is_flagged_not_guessed(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one", "Q again"))
    # Both questions came back as number 1 (a header repeated, say).
    with world.owner_db.transaction(TenantContext(is_platform=True)) as session:
        session.execute(
            text("UPDATE ingest_candidates SET printed_number = '1' WHERE file_id = :f"),
            {"f": paper},
        )
    read_file(world, "faculty", key(("1", "B", None), paper_title="Mock Test 7 Key"))
    both = world.candidates(paper)
    assert [c["pairing"] for c in both] == ["AMBIGUOUS", "AMBIGUOUS"]
    assert all(c["key"] is None for c in both)  # no line was picked for either
    assert "more than once" in both[0]["pairing_note"]


def test_taking_the_key_out_of_the_group_clears_the_suggestions_and_keeps_the_history(
    world: World,
) -> None:
    paper, answer_key = paper_and_key(world)
    moved = world.client.put(
        f"{FILES}/{answer_key}/group",
        json={"new_group_label": "Somewhere else", "role": "KEY"},
        headers=world.headers("faculty"),
    )
    assert moved.status_code == 200
    found = candidates_by_number(world, paper)
    assert all(c["pairing"] == "NONE" and c["key"] is None for c in found.values())
    with world.owner_db.transaction(TenantContext(is_platform=True)) as session:
        history = list(
            session.scalars(
                text(
                    "SELECT detail ->> 'pairing' FROM ingest_candidate_events e"
                    " JOIN ingest_candidates c ON c.id = e.candidate_id"
                    " WHERE c.id = :c AND e.action = 'PAIRING_CHANGED' ORDER BY e.created_at"
                ),
                {"c": found["1"]["id"]},
            )
        )
    assert history == [
        "NONE",
        "MATCHED",
        "NONE",
    ]  # how it changed is kept: no key yet, found, taken away


def test_putting_the_key_back_matches_again(world: World) -> None:
    paper, answer_key = paper_and_key(world)
    (group,) = groups_of(world, "faculty")
    world.client.put(
        f"{FILES}/{answer_key}/group",
        json={"new_group_label": "Aside", "role": "KEY"},
        headers=world.headers("faculty"),
    )
    back = world.client.put(
        f"{FILES}/{answer_key}/group",
        json={"group_id": group["id"], "role": "KEY"},
        headers=world.headers("faculty"),
    )
    assert back.status_code == 200
    assert candidates_by_number(world, paper)["1"]["pairing"] == "MATCHED"


def test_a_decided_candidate_keeps_the_pairing_it_had(world: World) -> None:
    paper, answer_key = paper_and_key(world)
    one = candidates_by_number(world, paper)["1"]
    accepted = world.client.post(
        f"/api/v1/ingest/candidates/{one['id']}/accept", headers=world.headers("faculty")
    )
    assert accepted.status_code == 200, accepted.text
    world.client.put(
        f"{FILES}/{answer_key}/group",
        json={"new_group_label": "Aside", "role": "KEY"},
        headers=world.headers("faculty"),
    )
    kept = candidates_by_number(world, paper)["1"]
    assert kept["state"] == "ACCEPTED" and kept["pairing"] == "MATCHED"  # decided: left as it was
    assert candidates_by_number(world, paper)["2"]["pairing"] == "NONE"  # undecided: cleared


def test_faculty_do_not_see_key_lines_from_files_they_may_not_see(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    secret = key(("1", "C", "Secret solution"), ("7", "D", None), paper_title="Mock Test 7 Key")
    read_file(world, "colleague", secret)
    (mine,) = groups_of(world, "faculty")
    assert mine["pairing"]["unmatched_key_lines"] == []  # the colleague's lines are not shown
    assert "Secret solution" not in str(mine)
    # The match happened (the page printed B and the key says C), but the faculty is told only
    # that a line exists in a file they may not see: not its answer, nor a note repeating it.
    one = candidates_by_number(world, paper)["1"]
    assert one["pairing"] == "CONFLICT" and one["key"] is None
    assert one["pairing_note"] == "The key line this matched is in a file you may not see."
    assert "Secret solution" not in str(one) and "key says C" not in str(one)
    # An admin sees everything.
    admin_view = candidates_by_number(world, paper, "owner")["1"]
    assert admin_view["key"]["solution_text"] == "Secret solution"


# --- Using the key (M9 9h, T78) -----------------------------------------------------------------


def use_key(world: World, candidate: dict[str, Any], who: str = "faculty", **body: Any) -> Any:
    return world.client.post(
        f"/api/v1/ingest/candidates/{candidate['id']}/use-key",
        json=body,
        headers={**world.headers(who), "If-Match": f'"rev-{candidate["revision"]}"'},
    )


def test_using_the_key_writes_its_answer_through_the_normal_checks(world: World) -> None:
    paper, _ = paper_and_key(world)
    two = candidates_by_number(world, paper)["2"]  # the page printed B, the key says C
    assert two["pairing"] == "CONFLICT"
    used = use_key(world, two, include_solution=False)
    assert used.status_code == 200, used.text
    now = used.json()
    assert now["content"]["answer"] == {"option_id": "C"}  # the person chose the key over the page
    assert now["revision"] == two["revision"] + 1
    assert now["raw"]["answer_text"] == "B"  # what the model read is never changed
    assert now["state"] == "NEW"  # nothing was accepted by this
    with world.owner_db.transaction(TenantContext(is_platform=True)) as session:
        events = list(
            session.scalars(
                text(
                    "SELECT detail ->> 'key_answer' FROM ingest_candidate_events"
                    " WHERE candidate_id = :c AND action = 'KEY_USED'"
                ),
                {"c": two["id"]},
            )
        )
    assert events == ["C"]


def test_the_solution_is_copied_only_when_asked(world: World) -> None:
    paper, _ = paper_and_key(world)
    one = candidates_by_number(world, paper)["1"]
    plain = use_key(world, one).json()
    assert "solution" not in plain["content"] or plain["content"]["solution"] != [
        {"kind": "paragraph", "text": "Because."}
    ]
    with_solution = use_key(world, plain, include_solution=True).json()
    assert with_solution["content"]["solution"] == [{"kind": "paragraph", "text": "Because."}]


def test_a_stale_candidate_a_decided_one_and_an_unmatched_one_are_refused(world: World) -> None:
    paper, _ = paper_and_key(world)
    found = candidates_by_number(world, paper)
    one = found["1"]
    first = use_key(world, one)
    assert first.status_code == 200
    assert use_key(world, one).status_code == 412  # the same revision twice: stale
    world.client.post(
        f"/api/v1/ingest/candidates/{one['id']}/accept", headers=world.headers("faculty")
    )
    decided = world.client.get(
        f"/api/v1/ingest/candidates/{one['id']}", headers=world.headers("faculty")
    ).json()
    assert use_key(world, decided).status_code == 409  # already decided
    # A question the key has no line for has nothing to use.
    world.provider.script.append(titled("Mock Test 7", "Q three", number_from=3))
    world.extract(paper)
    world.run_worker()
    three = candidates_by_number(world, paper)["3"]
    refused = use_key(world, three)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "INGEST_KEY_NOT_MATCHED"


def test_a_key_answer_that_cannot_be_read_is_refused_not_guessed(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    read_file(world, "faculty", key(("1", "see solution", None), paper_title="Mock Test 7 Key"))
    one = candidates_by_number(world, paper)["1"]
    refused = use_key(world, one)
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "INGEST_KEY_ANSWER_UNREADABLE"
    assert "see solution" in refused.json()["error"]["message"]


def test_numbered_options_in_a_key_become_letters(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    read_file(world, "faculty", key(("1", "3", None), paper_title="Mock Test 7 Key"))
    one = candidates_by_number(world, paper)["1"]
    assert one["pairing"] == "CONFLICT"  # the page printed B; the key's 3 is option C
    assert use_key(world, one).json()["content"]["answer"] == {"option_id": "C"}


def test_a_key_line_you_may_not_see_cannot_be_used_by_you(world: World) -> None:
    paper = read_file(world, "faculty", titled("Mock Test 7", "Q one"))
    read_file(world, "colleague", key(("1", "C", None), paper_title="Mock Test 7 Key"))
    one = candidates_by_number(world, paper)["1"]
    refused = use_key(world, one)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "INGEST_KEY_NOT_VISIBLE"
    ok = use_key(world, candidates_by_number(world, paper, "owner")["1"], "owner")
    assert ok.status_code == 200  # an admin may


def test_use_all_that_are_clear_previews_first_and_lists_everything(world: World) -> None:
    paper = read_file(world, "faculty", unanswered(titled("Mock Test 7", "Q one", "Q two")))
    read_file(
        world, "faculty", key(("1", "B", None), ("2", "C", None), paper_title="Mock Test 7 Key")
    )
    url = f"/api/v1/ingest/files/{paper}/use-keys"
    preview = world.client.post(url, json={}, headers=world.headers("faculty"))
    assert preview.status_code == 200, preview.text
    shown = preview.json()
    assert shown["dry_run"] is True
    assert (shown["would_apply"], shown["applied"], shown["skipped"]) == (2, 0, 0)
    assert "answer" not in candidates_by_number(world, paper)["1"]["content"]  # nothing changed
    done = world.client.post(url, json={"dry_run": False}, headers=world.headers("faculty")).json()
    assert (done["applied"], done["would_apply"], done["skipped"]) == (2, 0, 0)
    found = candidates_by_number(world, paper)
    assert found["1"]["content"]["answer"] == {"option_id": "B"}
    assert found["2"]["content"]["answer"] == {"option_id": "C"}


def test_use_all_leaves_the_questions_a_person_should_look_at(world: World) -> None:
    paper, _ = paper_and_key(world)  # question 2 conflicts with the page's own answer
    url = f"/api/v1/ingest/files/{paper}/use-keys"
    result = world.client.post(
        url, json={"dry_run": False}, headers=world.headers("faculty")
    ).json()
    by_number = {r["printed_number"]: r for r in result["data"]}
    assert (by_number["1"]["result"], by_number["1"]["reason"]) == (
        "SKIPPED",
        "PAGE_HAS_ITS_OWN_ANSWER",
    )
    assert (by_number["2"]["result"], by_number["2"]["reason"]) == ("SKIPPED", "CONFLICT")
    assert result["applied"] == 0  # a conflict is never settled in bulk
    assert candidates_by_number(world, paper)["2"]["content"]["answer"] == {"option_id": "B"}


def test_use_all_respects_who_may_see_the_file(world: World) -> None:
    paper, _ = paper_and_key(world)
    url = f"/api/v1/ingest/files/{paper}/use-keys"
    assert world.client.post(url, json={}, headers=world.headers("colleague")).status_code == 404
    assert world.client.post(url, json={}, headers=world.headers("stranger")).status_code == 404
