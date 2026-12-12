"""M11 11a (F-04): embedding models are listed, kept apart from the ones that answer, and the
database has room for what M11 adds (migration 0062)."""

from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.ai.catalogue import apply_listing
from qbank.modules.ai.names import ModelKind, Provider
from qbank.modules.ai.providers.base import ModelInfo
from tests.integration.conftest import Member
from tests.integration.test_ai_settings import (  # noqa: F401 - fixtures
    OPERATIONS,
    add_model,
    admin,
    client,
    team,
)

MODELS = "/api/v1/ai/models"


def _listed(owner_db: Database, org_id: UUID) -> None:
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        apply_listing(
            session,
            org_id,
            Provider.OPENAI,
            [
                ModelInfo("gpt-x", "Chat"),
                ModelInfo("text-embedding-x", "Embed", kind=ModelKind.EMBEDDING),
            ],
        )


def test_an_embedding_model_is_listed_as_one_and_cannot_answer(
    client: TestClient,  # noqa: F811
    admin: dict[str, str],  # noqa: F811
    team: dict[str, Member],  # noqa: F811
    owner_db: Database,
) -> None:
    _listed(owner_db, team["owner"].org_id)
    listed = {m["model_id"]: m for m in client.get(MODELS, headers=admin).json()["data"]}
    assert {m: listed[m]["kind"] for m in listed} == {
        "gpt-x": "CHAT",
        "text-embedding-x": "EMBEDDING",
    }
    only = client.get(MODELS, params={"kind": "CHAT"}, headers=admin).json()["data"]
    assert [m["model_id"] for m in only] == ["gpt-x"]

    embedding = listed["text-embedding-x"]
    path = f"{MODELS}/{embedding['id']}"
    enabled = client.patch(
        path,
        json={"enabled": True},
        headers={**admin, "If-Match": f'"rev-{embedding["revision"]}"'},
    )
    assert enabled.status_code == 200, enabled.text
    refused = client.put(
        f"{OPERATIONS}/TAG",
        json={"default_model_id": embedding["id"], "mode": "NOW", "fallback_model_ids": []},
        headers={**admin, "If-Match": '"rev-0"'},
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "AI_MODEL_NOT_CHAT"


def test_an_admin_can_correct_a_models_kind_and_a_refresh_keeps_the_correction(
    client: TestClient,  # noqa: F811
    admin: dict[str, str],  # noqa: F811
    team: dict[str, Member],  # noqa: F811
    owner_db: Database,
) -> None:
    _listed(owner_db, team["owner"].org_id)
    chat = client.get(MODELS, params={"kind": "CHAT"}, headers=admin).json()["data"][0]
    corrected = client.patch(
        f"{MODELS}/{chat['id']}",
        json={"overlay": {"kind": "EMBEDDING"}},
        headers={**admin, "If-Match": f'"rev-{chat["revision"]}"'},
    )
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["kind"] == "EMBEDDING"
    assert corrected.json()["overlay"]["kind"] == "EMBEDDING"
    _listed(owner_db, team["owner"].org_id)  # the provider still says it answers
    assert client.get(MODELS, params={"kind": "CHAT"}, headers=admin).json()["data"] == []


def test_the_database_allows_the_new_operations_and_link_kind(owner_db: Database) -> None:
    with owner_db.transaction(TenantContext()) as session:
        checks = dict(
            session.execute(
                text(
                    "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint"
                    " WHERE contype = 'c' AND convalidated AND conrelid::regclass::text IN"
                    " ('ai_operation_settings', 'ai_runs', 'question_links', 'ai_models')"
                )
            ).all()
        )
    for name in ("ai_operation_settings_operation_check", "ai_runs_operation_check"):
        assert "'EMBED'" in checks[name] and "'VARIANTS'" in checks[name]
    assert "'VARIANT'" in checks["question_links_kind_check"]
    assert "'EMBEDDING'" in checks["ai_models_kind_check"]
    assert "ai_models_overlay_kind_check" in checks
