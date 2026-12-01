"""K-12: the web app can ask which features are on (GET /api/v1/features)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from qbank.core import flags
from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.main import create_app
from tests.integration.conftest import MigratedDatabase, make_member, sign_in


@pytest.fixture
def client(
    migrated_database: MigratedDatabase, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    monkeypatch.setitem(flags.KNOWN, "demo_feature", "A made-up feature for the tests.")
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        feature_flags="demo_feature",
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_a_signed_in_user_sees_which_features_are_on(
    client: TestClient, owner_db: Database
) -> None:
    member = make_member(owner_db, "FACULTY")
    headers = sign_in(client, member.email)
    answer = client.get("/api/v1/features", headers=headers)
    assert answer.status_code == 200
    assert answer.json() == {"enabled": ["demo_feature"]}


def test_the_list_needs_a_sign_in(client: TestClient) -> None:
    assert client.get("/api/v1/features").status_code == 401
