"""T72: the AI quality table (H-16, M8 §6.4): exact counts, what is left out, who may see it."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext
from qbank.modules.ai import quality
from qbank.modules.ai.models import AiRun, AiRunAttempt
from tests.integration.ai_support import QUESTIONS, World
from tests.integration.conftest import make_member, sign_in
from tests.integration.question_support import ready_for, seed_catalogue

QUALITY = "/api/v1/ai/quality"
D = Decimal


def _revision_of(
    world: World, question_id: str | None = None, org_id: UUID | None = None
) -> tuple[UUID, int]:
    """A question's working revision (the world's, unless told): what a run reads."""
    with world.owner_db.transaction(
        TenantContext(organization_id=org_id or world.org_id)
    ) as session:
        row = session.execute(
            text(
                "SELECT r.id, r.number FROM question_revisions r"
                " JOIN question_versions v ON v.id = r.version_id"
                " WHERE v.master_id = :q ORDER BY r.number DESC LIMIT 1"
            ),
            {"q": question_id or world.question["id"]},
        ).one()
    return row.id, row.number


def add_run(
    world: World,
    operation: str,
    *,
    status: str = "SUCCEEDED",
    apply_status: str = "NOT_APPLIED",
    model: str | None = "model-a",
    output: dict[str, Any] | None = None,
    started_at: datetime | None = None,
    is_test: bool = False,
    prompt_hash: str = "hash-one",
    cost: Decimal | None = None,
    millis: int | None = None,
    org_id: UUID | None = None,
    question_id: UUID | None = None,
    revision: tuple[UUID, int] | None = None,
) -> UUID:
    organization = org_id or world.org_id
    revision_id, number = revision or _revision_of(world)
    run = AiRun(
        id=new_id(),
        organization_id=organization,
        user_id=world.author.user_id,
        question_id=question_id or UUID(world.question["id"]),
        operation=operation,
        status=status,
        apply_status=apply_status,
        is_test=is_test,
        question_revision_id=revision_id,
        question_revision=number,
        prompt_source="ONE_OFF",
        prompt_hash=prompt_hash,
        answered_by=model,
        result={"output": output, "before": {}} if output is not None else None,
        started_at=started_at or datetime.now(UTC),
    )
    with world.owner_db.transaction(TenantContext(organization_id=organization)) as session:
        session.add(run)
        if cost is not None or millis is not None:
            session.flush()
            session.add(
                AiRunAttempt(
                    organization_id=organization,
                    run_id=run.id,
                    position=1,
                    provider_model=model or "x",
                    outcome="OK",
                    cost_usd=cost,
                    latency_ms=millis,
                )
            )
    return run.id


def send_in(world: World) -> dict[str, Any]:
    """Send the question for review, as its author, so there is a first-submitted revision."""
    response = world.client.post(
        f"{QUESTIONS}/{world.question['id']}/submit",
        headers={**world.author_headers, "If-Match": f'"rev-{world.question["revision"]}"'},
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def admin_client(world: World) -> tuple[TestClient, dict[str, str]]:
    client = TestClient(world.client.app)
    return client, sign_in(client, world.admin.email)


def table(client: TestClient, **params: str) -> dict[str, Any]:
    response = client.get(QUALITY, params=params)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def row_for(body: dict[str, Any], operation: str, model: str) -> dict[str, Any]:
    found = [r for r in body["data"] if r["operation"] == operation and r["model"] == model]
    assert len(found) == 1, (operation, model, body["data"])
    return dict(found[0])


# --- The numbers --------------------------------------------------------------------------------


def test_the_table_counts_exactly_and_leaves_the_right_runs_out(world: World) -> None:
    labels = world.labels()
    kept = {key: labels[key] for key in quality.TAGGED_LABELS if key in labels}
    assert len(kept) == 5  # the ready question carries every label the tagger writes
    changed = {**kept, "difficulty": (kept["difficulty"] % 10) + 1}  # one label differs
    send_in(world)

    for _ in range(19):  # 22 finished tag runs, 3 of them applied
        add_run(world, "TAG", output=changed)
    for _ in range(3):
        add_run(world, "TAG", apply_status="APPLIED", output=changed, cost=D("0.01"), millis=1000)
    add_run(world, "TAG", status="FAILED")  # a failure counts against the success rate
    add_run(world, "TAG", is_test=True)  # a test run: left out
    add_run(world, "TAG", status="CANCELLED")  # left out
    add_run(world, "TAG", status="RUNNING")  # not finished: left out

    for applied in (True, True, False, False, False):  # solve: offered 5, applied 2
        add_run(
            world,
            "SOLVE",
            model="model-b",
            apply_status="APPLIED" if applied else "NOT_APPLIED",
            output={"answer": {"x": 1}, "solution": ["s"]},
        )
    verify_models = [
        ({"corrected_content": {}}, "APPLIED"),
        ({"corrected_content": {}}, "NOT_APPLIED"),
        ({"findings": []}, "NOT_APPLIED"),  # nothing to correct: not offered
    ]
    for output, applied in verify_models:
        add_run(world, "VERIFY", model="model-c", apply_status=applied, output=output)

    admin, _ = admin_client(world)
    body = table(admin)
    assert (body["test_runs"], body["cancelled_runs"], body["unfinished_runs"]) == (1, 1, 1)
    assert body["truncated"] is False

    tag = row_for(body, "TAG", "model-a")
    assert (tag["runs"], tag["succeeded"], tag["failed"]) == (23, 22, 1)
    assert tag["success_percent"] == 96  # 22 of 23
    assert tag["offered"] == 0 and tag["applied_percent"] is None  # tagging applies at once
    # 3 applied runs wrote 5 labels each; one label per run was changed before sending in.
    assert (tag["fields_checked"], tag["fields_kept"], tag["kept_percent"]) == (15, 12, 80)
    assert tag["median_cost_usd"] == "0.010000"
    assert tag["median_seconds"] == "1.0"
    assert tag["too_few"] is False

    solve = row_for(body, "SOLVE", "model-b")
    assert (solve["offered"], solve["applied"], solve["applied_percent"]) == (5, 2, 40)
    assert solve["too_few"] is True  # 5 runs: too few to judge

    verify = row_for(body, "VERIFY", "model-c")
    assert (verify["succeeded"], verify["offered"], verify["applied"]) == (3, 2, 1)
    assert verify["applied_percent"] == 50


def test_a_question_never_sent_for_review_has_nothing_to_compare(world: World) -> None:
    labels = world.labels()
    add_run(
        world, "TAG", apply_status="APPLIED", output={k: labels[k] for k in quality.TAGGED_LABELS}
    )
    admin, _ = admin_client(world)
    tag = row_for(table(admin), "TAG", "model-a")
    assert (tag["fields_checked"], tag["fields_kept"], tag["kept_percent"]) == (0, 0, None)


def test_a_solve_run_is_kept_when_answer_and_solution_are_unchanged(world: World) -> None:
    content = world.client.get(
        f"{QUESTIONS}/{world.question['id']}", headers=world.author_headers
    ).json()["content"]
    send_in(world)
    add_run(
        world,
        "SOLVE",
        model="model-b",
        apply_status="APPLIED",
        output={"answer": content["answer"], "solution": ["not what was written"]},
    )
    admin, _ = admin_client(world)
    solve = row_for(table(admin), "SOLVE", "model-b")
    assert (solve["fields_checked"], solve["fields_kept"], solve["kept_percent"]) == (2, 1, 50)


def test_only_the_runs_of_the_range_count(world: World) -> None:
    add_run(world, "TAG")
    add_run(world, "TAG", started_at=datetime.now(UTC) - timedelta(days=45))
    admin, _ = admin_client(world)
    assert row_for(table(admin), "TAG", "model-a")["runs"] == 1  # the default is 30 days
    today = datetime.now(quality.INDIA).date()  # the range is in India dates, like the screen
    wide = table(admin, **{"from": str(today - timedelta(days=90)), "to": str(today)})
    assert row_for(wide, "TAG", "model-a")["runs"] == 2
    only_solve = table(admin, operation="SOLVE")
    assert only_solve["data"] == []


def test_runs_of_another_coaching_never_show(world: World) -> None:
    other = make_member(world.owner_db, "OWNER", coaching_name="Another coaching")
    theirs = TestClient(world.client.app)
    their_headers = sign_in(theirs, other.email)
    their_catalogue = seed_catalogue(world.owner_db, other.org_id)
    created = theirs.post(
        QUESTIONS, json={"content": ready_for(their_catalogue)}, headers=their_headers
    ).json()
    add_run(
        world,
        "TAG",
        model="model-z",
        org_id=other.org_id,
        question_id=UUID(created["id"]),
        revision=_revision_of(world, created["id"], other.org_id),
    )
    add_run(world, "TAG")
    admin, _ = admin_client(world)
    assert {r["model"] for r in table(admin)["data"]} == {"model-a"}
    # And the other coaching's owner sees only their own.
    assert {r["model"] for r in table(theirs)["data"]} == {"model-z"}


def test_the_table_stops_at_the_most_runs_it_reads(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    for _ in range(4):
        add_run(world, "TAG")
    monkeypatch.setattr(quality, "MAX_RUNS", 3)
    admin, _ = admin_client(world)
    body = table(admin)
    assert body["truncated"] is True
    assert row_for(body, "TAG", "model-a")["runs"] == 3


# --- Who may see it, and bad ranges -------------------------------------------------------------


def test_faculty_cannot_see_the_table_but_the_owner_and_admins_can(world: World) -> None:
    assert world.client.get(QUALITY, headers=world.author_headers).status_code == 403
    admin, _ = admin_client(world)
    assert admin.get(QUALITY).status_code == 200
    anonymous = TestClient(world.client.app)
    assert anonymous.get(QUALITY).status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"from": "2026-12-02", "to": "2026-12-01"},  # backwards
        {"from": "2026-01-01", "to": "2026-12-01"},  # more than 180 days
    ],
)
def test_a_backwards_or_too_long_range_is_refused(world: World, params: dict[str, str]) -> None:
    admin, _ = admin_client(world)
    response = admin.get(QUALITY, params=params)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "AI_QUALITY_RANGE"


def test_the_table_never_holds_question_text(world: World) -> None:
    add_run(world, "SOLVE", model="model-b", output={"answer": {"x": 1}, "solution": ["SECRET"]})
    admin, _ = admin_client(world)
    assert "SECRET" not in admin.get(QUALITY).text


# --- The small rules, without a database --------------------------------------------------------


@pytest.mark.parametrize(
    ("part", "whole", "expected"),
    [(0, 0, None), (0, 5, 0), (1, 3, 33), (2, 3, 67), (1, 2, 50), (22, 23, 96), (5, 5, 100)],
)
def test_percent_is_whole_and_rounds_half_up(part: int, whole: int, expected: int | None) -> None:
    assert quality.percent(part, whole) == expected


def test_kept_fields_compare_only_what_the_ai_wrote() -> None:
    submitted = {"metadata": {"chapter_id": "c", "difficulty": 3}, "answer": {"a": 1}}
    assert quality.kept_fields("TAG", {"chapter_id": "c", "difficulty": 4}, submitted) == (2, 1)
    assert quality.kept_fields("TAG", {"unknown": 1}, submitted) == (0, 0)
    assert quality.kept_fields("SOLVE", {"answer": {"a": 1}, "solution": ["s"]}, submitted) == (
        2,
        1,
    )
    assert quality.kept_fields("VERIFY", {"corrected_content": {}}, submitted) == (0, 0)
    assert quality.kept_fields("TAG", None, submitted) == (0, 0)


def test_the_range_is_in_india_time() -> None:
    first, after = quality.window(date(2026, 12, 1), date(2026, 12, 1))
    assert first == datetime(2026, 11, 30, 18, 30, tzinfo=UTC)
    assert after - first == timedelta(days=1)
