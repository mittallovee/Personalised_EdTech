"""M11 11e (F-04): preparing the whole bank, stopping it, and deleting the vectors (tests T93 and,
in part, T96).

Uses the fake embedder of ``test_embedding_job``. Batches are made small so a few questions
show several batches.
"""

from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import text

from qbank.core.tenancy import TenantContext
from qbank.modules.ai.models import AiModel
from qbank.modules.search import embed_job, embeddings
from tests.integration.test_embedding_job import World, empty_queue, world  # noqa: F401

SWITCH = "/api/v1/ai/embedding"
BACKFILL = f"{SWITCH}/backfill"


@pytest.fixture(autouse=True)
def small_batches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(embeddings, "BACKFILL_BATCH", 2)
    monkeypatch.setattr(embed_job, "BACKFILL_BATCH", 2)


def _questions(world: World, count: int) -> list[str]:  # noqa: F811
    return [world.question(f"Question number {n} about motion.").json()["id"] for n in range(count)]


def _state(world: World) -> dict:  # type: ignore[type-arg]  # noqa: F811
    got = world.client.get(SWITCH, headers=world.headers("admin"))
    assert got.status_code == 200, got.text
    body: dict = got.json()  # type: ignore[type-arg]
    return body


def _backfill(world: World, *, dry_run: bool) -> dict:  # type: ignore[type-arg]  # noqa: F811
    answer = world.client.post(
        BACKFILL, params={"dry_run": str(dry_run).lower()}, headers=world.headers("admin")
    )
    assert answer.status_code == 200, answer.text
    body: dict = answer.json()  # type: ignore[type-arg]
    return body


def test_the_dry_run_shows_the_cost_and_starts_nothing(world: World) -> None:  # noqa: F811
    _questions(world, 3)  # saved while Find similar was off: nothing queued for them
    world.switch()
    estimate = _backfill(world, dry_run=True)
    assert (estimate["total"], estimate["ready"], estimate["due"]) == (3, 0, 3)
    assert Decimal(estimate["estimate_usd"]) > 0 and estimate["started"] is False
    world.run_worker()
    assert world.provider.embedded == [] and world.vectors() == {}
    assert _state(world)["preparing"] is False


def test_the_bank_is_prepared_in_batches_and_the_progress_shows_it(world: World) -> None:  # noqa: F811
    ids = _questions(world, 5)
    world.switch()
    started = _backfill(world, dry_run=False)
    assert started["started"] is True
    assert _state(world)["preparing"] is True
    again = _backfill(world, dry_run=False)  # pressing again while it runs changes nothing
    assert again["started"] is True
    world.run_worker()
    assert [len(texts) for texts in world.provider.embedded] == [2, 2, 1]
    assert set(world.vectors()) == set(ids)
    state = _state(world)
    assert (state["total"], state["ready"], state["preparing"], state["last_stop"]) == (
        5,
        5,
        False,
        None,
    )
    assert _backfill(world, dry_run=True)["due"] == 0
    events = world.sql(
        "SELECT action FROM audit_events WHERE organization_id = :o"
        " AND action = 'EMBEDDING_BACKFILL_STARTED'",
        o=world.org,
    )
    assert len(events) == 1


def test_a_cancel_stops_before_the_next_batch(world: World) -> None:  # noqa: F811
    _questions(world, 5)
    world.switch()
    _backfill(world, dry_run=False)
    cancelled = world.client.post(f"{BACKFILL}/cancel", headers=world.headers("admin"))
    assert cancelled.status_code == 204, cancelled.text
    world.run_worker()
    assert world.provider.embedded == []
    state = _state(world)
    assert (state["preparing"], state["last_stop"], state["ready"]) == (False, "CANCELLED", 0)


def test_the_monthly_cap_stops_a_run_and_says_why(world: World) -> None:  # noqa: F811
    _questions(world, 3)
    world.switch(cap="0.01")
    with world.owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        session.execute(
            text(
                "UPDATE ai_embedding_settings SET spent_usd = 0.01,"
                " spent_period = date_trunc('month', now() AT TIME ZONE 'Asia/Kolkata')::date"
            )
        )
    _backfill(world, dry_run=False)
    world.run_worker()
    assert world.provider.embedded == []
    assert _state(world)["last_stop"] == "EMBEDDING_CAP_REACHED"


def test_a_new_model_keeps_the_old_vectors_until_the_new_ones_exist(world: World) -> None:  # noqa: F811
    ids = _questions(world, 2)
    world.switch()
    _backfill(world, dry_run=False)
    world.run_worker()
    with world.owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        other = AiModel(
            organization_id=world.org,
            provider="OPENAI",
            model_id="fake-embed-2",
            display_name="Fake embed 2",
            kind="EMBEDDING",
            overlay_price_in=Decimal("0.02"),
            enabled=True,
        )
        session.add(other)
        session.flush()
        other_ref: UUID = other.id
    world.model_ref = other_ref
    world.switch()  # the same admin chooses the other model
    assert {row.model_id for row in world.vectors().values()} == {"fake-embed"}
    assert _backfill(world, dry_run=True)["due"] == 2
    similar = world.client.get(
        "/api/v1/bank/similar", params={"master_id": ids[0]}, headers=world.headers("faculty")
    )
    assert similar.json()["other_model"] is True
    _backfill(world, dry_run=False)
    world.run_worker()
    assert {row.model_id for row in world.vectors().values()} == {"fake-embed-2"}


def test_deleting_needs_the_switch_off_and_removes_only_this_coachings_vectors(
    world: World,  # noqa: F811
) -> None:
    _questions(world, 2)
    world.switch()
    _backfill(world, dry_run=False)
    world.run_worker()
    assert len(world.vectors()) == 2
    still_on = world.client.delete(SWITCH, headers=world.headers("admin"))
    assert (still_on.status_code, still_on.json()["error"]["code"]) == (409, "EMBEDDING_STILL_ON")
    world.switch(enabled=False)
    deleted = world.client.delete(SWITCH, headers=world.headers("admin"))
    assert deleted.status_code == 200, deleted.text
    assert deleted.json() == {"deleted": 2}
    assert world.vectors() == {}
    events = world.sql(
        "SELECT action FROM audit_events WHERE organization_id = :o"
        " AND action = 'EMBEDDINGS_DELETED'",
        o=world.org,
    )
    assert len(events) == 1


def test_only_admins_prepare_cancel_or_delete(world: World) -> None:  # noqa: F811
    world.switch()
    faculty = world.headers("faculty")
    assert world.client.post(BACKFILL, headers=faculty).status_code == 403
    assert world.client.post(f"{BACKFILL}/cancel", headers=faculty).status_code == 403
    assert world.client.delete(SWITCH, headers=faculty).status_code == 403


def test_preparing_needs_find_similar_on(world: World) -> None:  # noqa: F811
    refused = world.client.post(BACKFILL, headers=world.headers("admin"))
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "FIND_SIMILAR_OFF")
