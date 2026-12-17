"""M11 11c (F-04): a saved question is embedded in the background for Find similar (test T90).

The provider is a fake that returns made-up but stable vectors, so what is tested is everything
around the call: when a job is queued, what text is sent, that nothing is embedded or paid for
twice, the cap and the budget, failures that leave the bank working, and archiving.
"""

import base64
from collections.abc import Iterator
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.jobs import JobRegistry, Worker
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.ai.models import AiBudget, AiModel, AiSettings
from qbank.modules.ai.providers.base import EmbeddingResult, ProviderError, ProviderErrorKind
from qbank.modules.ai.providers.fake import FakeProvider
from qbank.modules.search.embed_job import register_jobs
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
from tests.integration.question_support import Catalogue, ready_for, seed_catalogue

MASTER = base64.b64encode(bytes(range(32))).decode()
KEY = "fake-openai-" + "a" * 16 + "wXyZ"
QUESTIONS = "/api/v1/questions"
SWITCH = "/api/v1/ai/embedding"


class Embedder(FakeProvider):
    """The fake, able to answer with a vector of the wrong size."""

    def __init__(self) -> None:
        super().__init__()
        self.short_answer = False

    def embed(self, api_key: str, *, model_id: str, texts: Any, dimensions: int) -> EmbeddingResult:
        result = super().embed(api_key, model_id=model_id, texts=texts, dimensions=dimensions)
        if self.short_answer:
            return EmbeddingResult(tuple(v[:10] for v in result.vectors), result.tokens_in)
        return result


class World:
    def __init__(
        self,
        client: TestClient,
        provider: Embedder,
        owner_db: Database,
        worker_db: Database,
        team: dict[str, Member],
        catalogue: Catalogue,
        model_ref: UUID,
    ) -> None:
        self.client, self.provider, self.owner_db = client, provider, owner_db
        self.worker_db, self.team, self.catalogue = worker_db, team, catalogue
        self.model_ref = model_ref
        self.revision = 0

    @property
    def org(self) -> UUID:
        return self.team["admin"].org_id

    def headers(self, who: str) -> dict[str, str]:
        return sign_in(self.client, self.team[who].email)

    def switch(self, *, enabled: bool = True, cap: str = "5") -> None:
        body = {"enabled": enabled, "model_id": str(self.model_ref), "monthly_cap_usd": cap}
        headers = {**self.headers("admin"), "If-Match": f'"rev-{self.revision}"'}
        saved = self.client.put(SWITCH, json=body, headers=headers)
        assert saved.status_code == 200, saved.text
        self.revision = saved.json()["revision"]

    def question(self, stem: str = "A ball is thrown up at 10 m/s. How high does it go?") -> Any:
        content = ready_for(self.catalogue)
        content["stem"] = [{"kind": "paragraph", "text": stem}]
        made = self.client.post(
            QUESTIONS, json={"content": content}, headers=self.headers("faculty")
        )
        assert made.status_code == 201, made.text
        return made

    def edit(self, made: Any, **changes: Any) -> Any:
        body = made.json()
        content = {**body["content"], **changes}
        headers = {**self.headers("faculty"), "If-Match": made.headers["ETag"]}
        saved = self.client.put(
            f"{QUESTIONS}/{body['id']}/working-revision", json={"content": content}, headers=headers
        )
        assert saved.status_code == 200, saved.text
        return saved

    def run_worker(self) -> None:
        registry = JobRegistry()
        keyring = Settings(
            app_env=AppEnv.TEST,
            database_url="postgresql://unused",
            ai_keys_master_key=MASTER,  # type: ignore[arg-type]
        ).ai_keyring()
        register_jobs(registry, self.worker_db, keyring, lambda _provider: self.provider)
        Worker(self.worker_db, registry).run_until_idle()

    def sql(self, query: str, **params: Any) -> Any:
        with self.owner_db.transaction(TenantContext(organization_id=self.org)) as session:
            return session.execute(text(query), params).all()

    def vectors(self) -> dict[str, Any]:
        rows = self.sql(
            "SELECT master_id, text_hash, dimensions, truncated, model_id,"
            " vector_dims(embedding) AS stored FROM question_embeddings"
            " WHERE organization_id = :o",
            o=self.org,
        )
        return {str(row.master_id): row for row in rows}

    def ledger(self, kind: str) -> int:
        rows = self.sql(
            "SELECT count(*) AS n FROM ai_ledger WHERE entry_kind = :k AND user_id = :u",
            k=kind,
            u=self.team["admin"].user_id,
        )
        return int(rows[0].n)

    def spent(self) -> Decimal | None:
        value: Decimal | None = self.sql(
            "SELECT spent_usd FROM ai_embedding_settings WHERE organization_id = :o", o=self.org
        )[0][0]
        return value


@pytest.fixture(autouse=True)
def empty_queue(owner_db: Database) -> None:
    with owner_db.transaction(TenantContext(is_platform=True)) as session:
        session.execute(
            text("UPDATE jobs SET state = 'FAILED' WHERE state IN ('QUEUED', 'RUNNING')")
        )


@pytest.fixture
def world(
    migrated_database: MigratedDatabase, owner_db: Database, worker_db: Database
) -> Iterator[World]:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        ai_keys_master_key=MASTER,  # type: ignore[arg-type]
    )
    admin = make_member(owner_db, "ADMIN")
    team = {"admin": admin, "faculty": make_member(owner_db, "FACULTY", org_id=admin.org_id)}
    catalogue = seed_catalogue(owner_db, admin.org_id)
    with TestClient(create_app(settings)) as client:
        stored = client.put(
            "/api/v1/ai/keys/OPENAI", json={"key": KEY}, headers=sign_in(client, admin.email)
        )
        assert stored.status_code == 200, stored.text
        with owner_db.transaction(TenantContext(organization_id=admin.org_id)) as session:
            model = AiModel(
                organization_id=admin.org_id,
                provider="OPENAI",
                model_id="fake-embed",
                display_name="Fake embed",
                kind="EMBEDDING",
                overlay_price_in=Decimal("0.02"),
                enabled=True,
            )
            session.add(model)
            session.flush()
            model_ref = model.id
        yield World(client, Embedder(), owner_db, worker_db, team, catalogue, model_ref)


def test_nothing_is_queued_or_sent_while_find_similar_is_off(world: World) -> None:
    world.question()
    world.run_worker()
    assert world.provider.embedded == []
    assert world.vectors() == {}


def test_a_saved_question_gets_one_vector_paid_by_the_admin_who_switched_it_on(
    world: World,
) -> None:
    world.switch()
    made = world.question()
    world.run_worker()
    assert len(world.provider.embedded) == 1
    sent = world.provider.embedded[0][0]
    assert "How high does it go?" in sent and "5" in sent  # the stem and the options
    row = world.vectors()[made.json()["id"]]
    assert (row.dimensions, row.stored, row.truncated, row.model_id) == (
        768,
        768,
        False,
        "fake-embed",
    )
    assert world.ledger("RESERVE") == 1 and world.ledger("SETTLE") == 1
    spent = world.spent()
    assert spent is not None and spent > 0


def test_an_unchanged_text_is_not_sent_again_and_a_changed_one_is(world: World) -> None:
    world.switch()
    made = world.question()
    world.run_worker()
    first = world.vectors()[made.json()["id"]].text_hash

    same_text = world.edit(made, language="en")  # saved again, text unchanged
    world.run_worker()
    assert len(world.provider.embedded) == 1
    assert world.vectors()[made.json()["id"]].text_hash == first

    world.edit(same_text, stem=[{"kind": "paragraph", "text": "A stone falls for 2 s."}])
    world.run_worker()
    assert len(world.provider.embedded) == 2
    assert "A stone falls" in world.provider.embedded[1][0]
    assert world.vectors()[made.json()["id"]].text_hash != first


def test_a_provider_outage_leaves_the_question_saved_and_gives_the_money_back(
    world: World,
) -> None:
    world.switch()
    world.provider.embed_errors.append(ProviderError(ProviderErrorKind.UNAVAILABLE))
    made = world.question()
    assert made.status_code == 201
    world.run_worker()  # the attempt fails; the retry waits a few seconds
    assert world.vectors() == {}
    assert world.ledger("RESERVE") == 1 and world.ledger("RELEASE") == 1
    assert world.spent() == 0
    failed = world.sql(
        "SELECT state, attempts FROM jobs WHERE type = 'search.embed_question'"
        " AND organization_id = :o",
        o=world.org,
    )
    assert [(row.state, row.attempts) for row in failed] == [("QUEUED", 1)]


def test_an_answer_of_the_wrong_size_stores_nothing_and_is_not_retried(world: World) -> None:
    world.switch()
    world.provider.short_answer = True
    world.question()
    world.run_worker()
    assert world.vectors() == {}
    failed = world.sql(
        "SELECT state FROM jobs WHERE type = 'search.embed_question' AND organization_id = :o",
        o=world.org,
    )
    assert [row.state for row in failed] == ["FAILED"]


def test_the_monthly_cap_stops_embedding_without_breaking_saves(world: World) -> None:
    world.switch(cap="0")
    made = world.question()
    assert made.status_code == 201
    world.run_worker()
    assert world.provider.embedded == []
    assert world.vectors() == {}
    assert world.ledger("RESERVE") == 0


def test_the_admins_budget_stops_embedding_too(world: World) -> None:
    world.switch()
    admin = world.team["admin"]
    with world.owner_db.transaction(TenantContext(organization_id=world.org)) as session:
        session.add(
            AiSettings(organization_id=world.org, usd_to_inr=Decimal(80), updated_by=admin.user_id)
        )
        session.add(
            AiBudget(
                organization_id=world.org,
                user_id=admin.user_id,
                monthly_inr=Decimal(0),
                updated_by=admin.user_id,
            )
        )
    world.question()
    world.run_worker()
    assert world.provider.embedded == []


def test_archiving_a_question_removes_its_vector(world: World) -> None:
    world.switch()
    made = world.question()
    world.run_worker()
    assert made.json()["id"] in world.vectors()
    archived = world.client.post(
        f"{QUESTIONS}/{made.json()['id']}/archive", headers=world.headers("faculty")
    )
    assert archived.status_code == 200, archived.text
    assert world.vectors() == {}


def test_switching_off_keeps_the_vectors_and_queues_nothing_new(world: World) -> None:
    world.switch()
    made = world.question()
    world.run_worker()
    world.switch(enabled=False)
    world.edit(made, stem=[{"kind": "paragraph", "text": "Something else entirely."}])
    world.run_worker()
    assert len(world.provider.embedded) == 1
    assert made.json()["id"] in world.vectors()
