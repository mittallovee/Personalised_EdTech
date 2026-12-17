"""M11 11d (F-04): Find similar through the API (tests T91 and T92).

The vectors are written by hand, so every distance is known: what is tested is the order, the
words, who may see what, the coaching boundary, the model boundary and the plain refusals.
"""

import base64
import math
from collections.abc import Iterator
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.ai.models import AiModel
from qbank.modules.search.similar import closeness
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
from tests.integration.question_support import Catalogue, ready_for, seed_catalogue

MASTER = base64.b64encode(bytes(range(32))).decode()
KEY = "fake-openai-" + "a" * 16 + "wXyZ"
QUESTIONS = "/api/v1/questions"
SIMILAR = "/api/v1/bank/similar"


def vector(x: float, y: float) -> str:
    """768 numbers pointing mostly along the first two directions."""
    return "[" + ",".join([str(x), str(y)] + ["0.001"] * 766) + "]"


class Coaching:
    def __init__(self, client: TestClient, owner_db: Database, db: Database) -> None:
        self.client, self.owner_db, self.db = client, owner_db, db
        self.admin = make_member(owner_db, "ADMIN")
        self.faculty = make_member(owner_db, "FACULTY", org_id=self.admin.org_id)
        self.other_faculty = make_member(owner_db, "FACULTY", org_id=self.admin.org_id)
        self.catalogue: Catalogue = seed_catalogue(owner_db, self.admin.org_id)
        self.models = {name: self._model(name) for name in ("embed-a", "embed-b")}

    @property
    def org(self) -> UUID:
        return self.admin.org_id

    def _model(self, name: str) -> UUID:
        with self.owner_db.transaction(TenantContext(organization_id=self.org)) as session:
            model = AiModel(
                organization_id=self.org,
                provider="OPENAI",
                model_id=name,
                display_name=name,
                kind="EMBEDDING",
                overlay_price_in=Decimal("0.02"),
                enabled=True,
            )
            session.add(model)
            session.flush()
            return model.id

    def headers(self, who: Member) -> dict[str, str]:
        return sign_in(self.client, who.email)

    def switch_on(self) -> None:
        admin = self.headers(self.admin)
        stored = self.client.put("/api/v1/ai/keys/OPENAI", json={"key": KEY}, headers=admin)
        assert stored.status_code == 200, stored.text
        body = {"enabled": True, "model_id": str(self.models["embed-a"]), "monthly_cap_usd": "5"}
        saved = self.client.put(
            "/api/v1/ai/embedding", json=body, headers={**admin, "If-Match": '"rev-0"'}
        )
        assert saved.status_code == 200, saved.text

    def question(self, stem: str, who: Member | None = None) -> str:
        content = ready_for(self.catalogue)
        content["stem"] = [{"kind": "paragraph", "text": stem}]
        made = self.client.post(
            QUESTIONS, json={"content": content}, headers=self.headers(who or self.faculty)
        )
        assert made.status_code == 201, made.text
        return str(made.json()["id"])

    def embed(self, master_id: str, x: float, y: float, model: str = "embed-a") -> None:
        with self.owner_db.transaction(TenantContext(organization_id=self.org)) as session:
            session.execute(
                text(
                    "INSERT INTO question_embeddings (organization_id, master_id, text_hash,"
                    " model_ref, model_id, dimensions, embedding, truncated)"
                    " VALUES (:o, :m, :h, :ref, :name, 768, CAST(:v AS halfvec), false)"
                ),
                {
                    "o": self.org,
                    "m": UUID(master_id),
                    "h": "0" * 64,
                    "ref": self.models[model],
                    "name": model,
                    "v": vector(x, y),
                },
            )

    def similar(self, master_id: str, who: Member | None = None, **params: Any) -> Any:
        return self.client.get(
            SIMILAR,
            params={"master_id": master_id, **params},
            headers=self.headers(who or self.faculty),
        )

    def codes(self, response: Any) -> list[str]:
        assert response.status_code == 200, response.text
        return [item["question"]["question_id"] for item in response.json()["data"]]


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        ai_keys_master_key=MASTER,  # type: ignore[arg-type]
    )
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def one(client: TestClient, owner_db: Database, db: Database) -> Coaching:
    coaching = Coaching(client, owner_db, db)
    coaching.switch_on()
    return coaching


def test_the_closest_come_first_with_words_and_only_admins_see_the_number(one: Coaching) -> None:
    source = one.question("A ball is thrown up at 10 m/s. How high does it go?")
    near = one.question("A stone is thrown up at 12 m/s. Find its greatest height.")
    middle = one.question("A car speeds up from rest at 2 m/s^2. How far in 5 s?")
    far = one.question("What is the resistance of a 2 m copper wire?")
    one.embed(source, 1, 0)
    one.embed(near, 1, 0.1)  # cosine distance about 0.005
    one.embed(middle, 1, 0.6)  # about 0.14
    one.embed(far, 0, 1)  # about 1
    answer = one.similar(source)
    assert one.codes(answer) == [near, middle, far]
    body = answer.json()
    assert [item["closeness"] for item in body["data"]] == ["VERY_CLOSE", "CLOSE", "RELATED"]
    assert all(item["distance"] is None for item in body["data"])
    assert body["other_model"] is False

    as_admin = one.similar(source, who=one.admin).json()["data"]
    distances = [Decimal(item["distance"]) for item in as_admin]
    assert distances == sorted(distances) and distances[0] < Decimal("0.01")
    assert one.codes(one.similar(source, limit=2)) == [near, middle]


def test_an_exact_duplicate_is_marked_as_such(one: Coaching) -> None:
    source = one.question("A ball is thrown up at 10 m/s. How high does it go?")
    copy = one.question("A ball is thrown up at 10 m/s. How high does it go?")
    one.embed(source, 1, 0)
    one.embed(copy, 1, 0)
    data = one.similar(source).json()["data"]
    assert [(item["question"]["question_id"], item["exact_duplicate"]) for item in data] == [
        (copy, True)
    ]


def test_drafts_of_others_and_archived_questions_are_never_offered(one: Coaching) -> None:
    source = one.question("Source question about projectiles.")
    mine = one.question("My other draft about projectiles.")
    theirs = one.question("Their draft about projectiles.", who=one.other_faculty)
    gone = one.question("An archived question about projectiles.")
    for master_id, y in ((source, 0), (mine, 0.1), (theirs, 0.05), (gone, 0.01)):
        one.embed(master_id, 1, y)
    archived = one.client.post(f"{QUESTIONS}/{gone}/archive", headers=one.headers(one.faculty))
    assert archived.status_code == 200, archived.text
    assert one.codes(one.similar(source)) == [mine]  # not their draft, not the archived one
    assert set(one.codes(one.similar(source, who=one.admin))) == {mine, theirs}
    refused = one.similar(theirs)  # another person's draft does not exist for this faculty
    assert refused.status_code == 404


def test_vectors_of_another_model_are_never_compared(one: Coaching) -> None:
    source = one.question("Source question.")
    same_model = one.question("Close question, same model.")
    other_model = one.question("Close question, other model.")
    one.embed(source, 1, 0)
    one.embed(same_model, 0, 1)
    one.embed(other_model, 1, 0, model="embed-b")
    assert one.codes(one.similar(source)) == [same_model]
    old = one.similar(other_model).json()  # its model is no longer the chosen one
    assert (old["data"], old["other_model"]) == ([], True)


def test_off_not_ready_and_limits_have_their_own_answers(
    client: TestClient, owner_db: Database, db: Database
) -> None:
    coaching = Coaching(client, owner_db, db)
    question = coaching.question("Any question.")
    off = coaching.similar(question)
    assert (off.status_code, off.json()["error"]["code"]) == (409, "FIND_SIMILAR_OFF")
    coaching.switch_on()
    waiting = coaching.similar(question)
    assert (waiting.status_code, waiting.json()["error"]["code"]) == (409, "EMBEDDING_NOT_READY")
    assert coaching.similar(question, limit=21).status_code == 400
    assert coaching.similar("not-an-id").status_code == 400
    stranger = TestClient(client.app)  # no session cookie
    assert stranger.get(SIMILAR, params={"master_id": question}).status_code == 401


def test_two_coachings_with_the_same_questions_never_see_each_other(
    client: TestClient, owner_db: Database, db: Database
) -> None:
    first, second = Coaching(client, owner_db, db), Coaching(client, owner_db, db)
    found: dict[str, list[str]] = {}
    for coaching in (first, second):
        coaching.switch_on()
        source = coaching.question("A ball is thrown up at 10 m/s. How high does it go?")
        neighbour = coaching.question("A stone is thrown up at 12 m/s. Find its height.")
        coaching.embed(source, 1, 0)
        coaching.embed(neighbour, 1, 0.1)
        found[str(coaching.org)] = [source, neighbour]
    for coaching, other in ((first, second), (second, first)):
        source, neighbour = found[str(coaching.org)]
        assert coaching.codes(coaching.similar(source)) == [neighbour]
        theirs = found[str(other.org)][0]
        assert coaching.similar(theirs).status_code == 404  # never "not ready" or "off"
    # Without any condition of the application: the database itself keeps to the coaching.
    with db.transaction(TenantContext(organization_id=first.org)) as session:
        orgs = set(
            session.scalars(text("SELECT DISTINCT organization_id FROM question_embeddings"))
        )
    assert orgs == {first.org}


def test_the_words_follow_the_distance() -> None:
    assert closeness(Decimal("0")) == "VERY_CLOSE"
    assert closeness(Decimal("0.0999")) == "VERY_CLOSE"
    assert closeness(Decimal("0.10")) == "CLOSE"
    assert closeness(Decimal("0.2499")) == "CLOSE"
    assert closeness(Decimal("0.25")) == "RELATED"
    assert math.isclose(1 - 1 / math.sqrt(1.36), 0.1425, abs_tol=0.001)  # the "middle" example
