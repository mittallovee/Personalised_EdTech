"""M9 9d (T80): a pasted MathML equation becomes LaTeX, stateless and bounded."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.main import create_app
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in

PATH = "/api/v1/equations/from-mathml"
MATHML = "http://www.w3.org/1998/Math/MathML"


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST, database_url=migrated_database.app_url, session_cookie_secure=False
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def faculty(owner_db: Database) -> Member:
    return make_member(owner_db, "FACULTY")


def paste(client: TestClient, member: Member, text: str) -> dict[str, object]:
    got = client.post(PATH, json={"mathml": text}, headers=sign_in(client, member.email))
    return {"status": got.status_code, **got.json()}


def test_a_member_gets_latex_for_a_pasted_equation(client: TestClient, faculty: Member) -> None:
    text = f'<math xmlns="{MATHML}"><mfrac><mi>a</mi><mn>2</mn></mfrac></math>'
    assert paste(client, faculty, text) == {"status": 200, "latex": "\\frac{a}{2}"}


def test_signing_in_is_required(client: TestClient) -> None:
    got = client.post(PATH, json={"mathml": f'<math xmlns="{MATHML}"><mi>x</mi></math>'})
    assert got.status_code == 401


def test_text_that_is_not_mathml_is_refused_with_its_own_code(
    client: TestClient, faculty: Member
) -> None:
    got = paste(client, faculty, "<html>not an equation</html>")
    assert got["status"] == 422 and got["error"]["code"] == "MATHML_INVALID"  # type: ignore[index]


def test_an_entity_trick_is_refused_and_reads_no_file(client: TestClient, faculty: Member) -> None:
    text = (
        "<!DOCTYPE math [<!ENTITY x SYSTEM 'file:///etc/passwd'>]>"
        f'<math xmlns="{MATHML}"><mi>&x;</mi></math>'
    )
    got = paste(client, faculty, text)
    assert got["status"] == 422 and got["error"]["code"] == "MATHML_INVALID"  # type: ignore[index]
    assert "root:" not in str(got)


def test_a_part_that_is_not_converted_is_named_and_nothing_is_guessed(
    client: TestClient, faculty: Member
) -> None:
    text = f'<math xmlns="{MATHML}"><mi>x</mi><mglyph/></math>'
    got = paste(client, faculty, text)
    assert got["status"] == 422 and got["error"]["code"] == "MATHML_NOT_SUPPORTED"  # type: ignore[index]


def test_a_paste_over_the_size_limit_is_refused(client: TestClient, faculty: Member) -> None:
    got = client.post(PATH, json={"mathml": "x" * 20_001}, headers=sign_in(client, faculty.email))
    assert got.status_code == 400 and got.json()["error"]["code"] == "MALFORMED_REQUEST"


def test_other_fields_are_refused(client: TestClient, faculty: Member) -> None:
    got = client.post(
        PATH,
        json={"mathml": f'<math xmlns="{MATHML}"><mi>x</mi></math>', "org_id": "x"},
        headers=sign_in(client, faculty.email),
    )
    assert got.status_code == 400 and got.json()["error"]["code"] == "MALFORMED_REQUEST"
