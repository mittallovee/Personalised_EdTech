"""M10 10g: the concept graph on a big synthetic coaching (made-up names only).

One discipline with 3,000 concepts in 30 layers of 100, each concept needing 3 concepts of the layer
before it (about 8,700 approved links). The limits in the answers are generous: they are here to
catch a query that has become slow by an order of magnitude, not to measure the server. The real
numbers are in ``docs/operations/m10-demo.md`` and were taken on the machine this was written on.
"""

import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.taxonomy.models import Concept, ConceptEdge
from tests.integration.conftest import MigratedDatabase, make_member, sign_in
from tests.integration.question_support import Catalogue, seed_catalogue

TAXONOMY = "/api/v1/taxonomy"
LAYERS, WIDTH, FAN_IN = 30, 100, 3
SLOW_SECONDS = 2.0  # far above what it takes; a regression of the kind that matters would pass it


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST, database_url=migrated_database.app_url, session_cookie_secure=False
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def build_graph(
    owner_db: Database, catalogue: Catalogue, organization_id: UUID
) -> list[list[UUID]]:
    layers = [[new_id() for _ in range(WIDTH)] for _ in range(LAYERS)]
    with owner_db.transaction(TenantContext(organization_id=organization_id)) as session:
        session.execute(
            insert(Concept),
            [
                {
                    "id": concept_id,
                    "organization_id": organization_id,
                    "subject_id": catalogue.subject_id,
                    "name": f"Idea {layer:02d}-{at:03d}",
                    "name_key": f"idea {layer:02d}-{at:03d}",
                }
                for layer, ids in enumerate(layers)
                for at, concept_id in enumerate(ids)
            ],
        )
        session.execute(
            insert(ConceptEdge),
            [
                {
                    "id": new_id(),
                    "organization_id": organization_id,
                    "prerequisite_id": layers[layer - 1][(at + step) % WIDTH],
                    "dependent_id": concept_id,
                    "state": "APPROVED",
                    "source": "PERSON",
                    "decided_at": datetime.now(UTC),
                }
                for layer in range(1, LAYERS)
                for at, concept_id in enumerate(layers[layer])
                for step in range(FAN_IN)
            ],
        )
    return layers


def timed(call: Callable[[], Any]) -> tuple[float, Any]:
    started = time.perf_counter()
    result = call()
    return time.perf_counter() - started, result


def test_the_graph_stays_quick_with_thousands_of_concepts(
    client: TestClient, owner_db: Database, capsys: pytest.CaptureFixture[str]
) -> None:
    owner = make_member(owner_db, "OWNER")
    admin = make_member(owner_db, "ADMIN", org_id=owner.org_id)
    catalogue = seed_catalogue(owner_db, owner.org_id)
    layers = build_graph(owner_db, catalogue, owner.org_id)
    headers = sign_in(client, admin.email)
    middle = layers[LAYERS // 2][WIDTH // 2]

    # What a concept needs and leads to, two steps each way (the picture).
    took, near = timed(
        lambda: client.get(f"{TAXONOMY}/concepts/{middle}/links?depth=2", headers=headers)
    )
    assert near.status_code == 200
    body = near.json()
    assert len(body["edges"]) >= 2 * FAN_IN
    assert took < SLOW_SECONDS
    neighbourhood = took

    # The worst case of the loop check: the last layer before the first one reaches every layer.
    last, first = layers[-1][0], layers[0][0]
    body_loop = {"prerequisite_id": str(last), "dependent_id": str(first)}
    took, refused = timed(
        lambda: client.post(f"{TAXONOMY}/concept-links", json=body_loop, headers=headers)
    )
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "CONCEPT_LINK_CYCLE"
    assert took < SLOW_SECONDS
    loop_check = took

    # A link that is fine, added at the far end, so the check has the whole graph to look through.
    body_ok = {"prerequisite_id": str(layers[0][1]), "dependent_id": str(layers[-1][1])}
    took, added = timed(
        lambda: client.post(f"{TAXONOMY}/concept-links", json=body_ok, headers=headers)
    )
    assert added.status_code == 201
    assert took < SLOW_SECONDS
    adding = took

    # The merge preview of two concepts of one layer (it does the work and takes it back).
    one, two = layers[10][3], layers[10][4]
    took, previewed = timed(
        lambda: client.post(
            f"{TAXONOMY}/concepts/{one}/merge-preview",
            json={"target_id": str(two)},
            headers=headers,
        )
    )
    # Two concepts of one layer have no link between them, so the merge is allowed.
    assert previewed.status_code == 200
    assert took < SLOW_SECONDS
    preview = took

    with capsys.disabled():
        print(
            f"\n[concept graph, {LAYERS * WIDTH} concepts, {(LAYERS - 1) * WIDTH * FAN_IN} links] "
            f"neighbourhood {neighbourhood * 1000:.0f} ms, "
            f"loop refused {loop_check * 1000:.0f} ms, "
            f"link added {adding * 1000:.0f} ms, merge preview {preview * 1000:.0f} ms"
        )
