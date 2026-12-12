import base64
import os
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from qbank.core.config import AppEnv, Settings
from qbank.main import create_app

# Platform admins must pass a second factor to sign in (ADR-0027), and its secret is sealed with the
# master key. Tests that sign a platform admin in through the API therefore need a master key even
# when they are not about AI. A fixed, obviously fake one: never used outside the tests.
os.environ.setdefault(
    "AI_KEYS_MASTER_KEY", base64.b64encode(b"test-only-master-key-0123456789!").decode()
)

# A URL that is never reachable: the engine connects lazily, so tests that don't touch the database
# can build the app without a server.
UNREACHABLE_DB = "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none"


def make_settings(database_url: str = UNREACHABLE_DB) -> Settings:
    return Settings(app_env=AppEnv.TEST, database_url=database_url)


@pytest.fixture
def app() -> FastAPI:
    return create_app(make_settings())


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
