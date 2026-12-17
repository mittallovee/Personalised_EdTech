"""M11 11b (F-04): the switch for Find similar (part of test T96). No provider is called."""

from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.ai.catalogue import apply_listing
from qbank.modules.ai.models import AiModel
from qbank.modules.ai.names import ModelKind, Provider
from qbank.modules.ai.providers.base import ModelInfo
from qbank.modules.audit.models import AuditEvent
from tests.integration.conftest import Member, make_member, sign_in
from tests.integration.test_ai_models import KEY, KEYS, client, team  # noqa: F401 - fixtures

SWITCH = "/api/v1/ai/embedding"


def _models(owner_db: Database, org_id: UUID) -> dict[str, UUID]:
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        apply_listing(
            session,
            org_id,
            Provider.OPENAI,
            [
                ModelInfo("gpt-x", "Chat"),
                ModelInfo("embed-a", "Embed A", kind=ModelKind.EMBEDDING),
                ModelInfo("embed-b", "Embed B", kind=ModelKind.EMBEDDING),
                ModelInfo("embed-off", "Embed off", kind=ModelKind.EMBEDDING),
            ],
        )
        rows = list(session.scalars(select(AiModel)))
        for row in rows:
            row.enabled = row.model_id != "embed-off"
        return {row.model_id: row.id for row in rows}


def _save(
    client: TestClient,  # noqa: F811
    headers: dict[str, str],
    revision: int,
    *,
    enabled: bool = True,
    model: UUID | None,
    cap: str = "5",
):
    body = {"enabled": enabled, "model_id": str(model) if model else None, "monthly_cap_usd": cap}
    return client.put(SWITCH, json=body, headers={**headers, "If-Match": f'"rev-{revision}"'})


@pytest.fixture
def admin(client: TestClient, team: dict[str, Member]) -> dict[str, str]:  # noqa: F811
    return sign_in(client, team["admin"].email)


def test_it_starts_off_with_the_default_cap_and_only_admins_may_see_or_change_it(
    client: TestClient,  # noqa: F811
    team: dict[str, Member],  # noqa: F811
) -> None:
    assert client.get(SWITCH).status_code == 401
    faculty = sign_in(client, team["faculty"].email)
    assert client.get(SWITCH, headers=faculty).status_code == 403
    assert _save(client, faculty, 0, enabled=False, model=None).status_code == 403
    admin = sign_in(client, team["admin"].email)
    response = client.get(SWITCH, headers=admin)
    assert response.headers["ETag"] == '"rev-0"'
    assert response.json() == {
        "enabled": False,
        "model": None,
        "monthly_cap_usd": "5",
        "charged_to": None,
        "problem": "NO_KEY",
        "total": 0,
        "ready": 0,
        "preparing": False,
        "last_stop": None,
        "revision": 0,
    }


def test_switching_on_needs_a_key_and_a_usable_embedding_model(
    client: TestClient,  # noqa: F811
    team: dict[str, Member],  # noqa: F811
    admin: dict[str, str],
    owner_db: Database,
) -> None:
    models = _models(owner_db, team["owner"].org_id)
    assert client.put(SWITCH, json={}, headers=admin).status_code == 400
    none = _save(client, admin, 0, model=None)
    assert none.json()["error"]["code"] == "EMBEDDING_MODEL_NEEDED"
    no_key = _save(client, admin, 0, model=models["embed-a"])
    assert (no_key.status_code, no_key.json()["error"]["code"]) == (409, "AI_KEY_MISSING")
    assert client.put(f"{KEYS}/OPENAI", json={"key": KEY}, headers=admin).status_code == 200
    for name, code in (("gpt-x", "AI_MODEL_NOT_EMBEDDING"), ("embed-off", "AI_MODEL_NOT_ENABLED")):
        refused = _save(client, admin, 0, model=models[name])
        assert (refused.status_code, refused.json()["error"]["code"]) == (409, code)
    assert _save(client, admin, 7, model=models["embed-a"]).status_code == 412
    assert _save(client, admin, 0, model=models["embed-a"], cap="-1").status_code == 400
    assert client.get(SWITCH, headers=admin).json()["revision"] == 0


def test_the_admin_who_switches_it_on_or_changes_the_model_is_charged_and_it_is_audited(
    client: TestClient,  # noqa: F811
    team: dict[str, Member],  # noqa: F811
    admin: dict[str, str],
    owner_db: Database,
) -> None:
    org = team["owner"].org_id
    models = _models(owner_db, org)
    assert client.put(f"{KEYS}/OPENAI", json={"key": KEY}, headers=admin).status_code == 200
    on = _save(client, admin, 0, model=models["embed-a"], cap="7.50")
    assert on.status_code == 200, on.text
    assert on.json()["problem"] is None and on.json()["monthly_cap_usd"] == "7.5"
    admins_name = on.json()["charged_to"]
    assert admins_name

    owner = sign_in(client, team["owner"].email)
    cap_only = _save(client, owner, 1, model=models["embed-a"], cap="9")
    assert cap_only.json()["charged_to"] == admins_name
    other_model = _save(client, owner, 2, model=models["embed-b"], cap="9")
    assert other_model.json()["charged_to"] != admins_name
    off = _save(client, owner, 3, enabled=False, model=models["embed-b"])
    assert off.json()["enabled"] is False

    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        actions = list(
            session.scalars(
                select(AuditEvent.action)
                .where(
                    AuditEvent.entity_type == "ai_embedding_settings",
                    AuditEvent.organization_id == org,  # the owner role sees every coaching
                )
                .order_by(AuditEvent.created_at)
            )
        )
    assert actions == ["EMBEDDING_ENABLED", *["EMBEDDING_CHANGED"] * 3]


def test_another_coachings_model_is_not_found_and_its_switch_is_not_seen(
    client: TestClient,  # noqa: F811
    team: dict[str, Member],  # noqa: F811
    admin: dict[str, str],
    owner_db: Database,
) -> None:
    other = make_member(owner_db, "ADMIN")
    theirs = _models(owner_db, other.org_id)
    refused = _save(client, admin, 0, model=theirs["embed-a"])
    assert refused.json()["error"]["code"] == "AI_MODEL_NOT_FOUND"
    their_headers = sign_in(client, other.email)
    assert client.put(f"{KEYS}/OPENAI", json={"key": KEY}, headers=their_headers).status_code == 200
    assert _save(client, their_headers, 0, model=theirs["embed-a"]).status_code == 200
    mine = client.get(SWITCH, headers=sign_in(client, team["admin"].email)).json()
    assert (mine["enabled"], mine["revision"]) == (False, 0)
