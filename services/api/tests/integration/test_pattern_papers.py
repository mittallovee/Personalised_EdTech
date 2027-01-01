"""M15 15a (J-01; design note M15-D2 to D5): a paper drawn from a pattern. Invented questions."""

import io
import zipfile
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext
from qbank.modules.questions.models import QuestionExtra
from qbank.modules.quicktests import word
from qbank.modules.quicktests.models import QuickTest
from qbank.modules.taxonomy.models import TaxonomyNode
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
from tests.integration.question_support import Catalogue, seed_catalogue
from tests.integration.test_bank_index import (
    QUESTIONS,
    as_,
    catalogue,
    client,
    ok,
    publish_through,
    ready_for,
    team,
)

__all__ = ["catalogue", "client", "team"]

TESTS = "/api/v1/quick-tests"
DRAW = f"{TESTS}/pattern/draw"


@pytest.fixture
def settings(migrated_database: MigratedDatabase) -> Settings:
    return Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        login_attempts_per_ip=10_000,
        login_attempts_per_email=10_000,
        feature_flags="test_builder",
    )


def second_chapter(owner_db: Database, org_id: UUID, catalogue: Catalogue) -> tuple[UUID, UUID]:
    """A second chapter (and topic) under the catalogue's Physics: Laws of motion."""
    chapter, topic = new_id(), new_id()
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        for node, kind, parent, parent_kind, name in (
            (chapter, "CHAPTER", catalogue.subject_id, "SUBJECT", "Laws of motion"),
            (topic, "TOPIC", chapter, "CHAPTER", "Friction"),
        ):
            session.add(
                TaxonomyNode(
                    id=node,
                    organization_id=org_id,
                    kind=kind,
                    parent_id=parent,
                    parent_kind=parent_kind,
                    name=name,
                    name_key=name.lower(),
                    sort_order=5,
                )
            )
            session.flush()
    return chapter, topic


def publish(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    stem: str,
    difficulty: int,
    where: tuple[UUID, UUID] | None = None,
) -> dict[str, Any]:
    content = ready_for(catalogue)
    content["stem"] = [{"kind": "paragraph", "text": stem}]
    content["metadata"]["difficulty"] = difficulty
    if where is not None:
        content["metadata"]["chapter_id"], content["metadata"]["topic_id"] = map(str, where)
    made = ok(
        client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
    )
    return publish_through(client, team, made)


def pattern(catalogue: Catalogue, count: int, **more: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "rows": [{"question_type": "SCQ", "count": count}],
        "groups": [{"subject_ids": [str(catalogue.subject_id)]}],
        "seed": 5,
    }
    body.update(more)
    return body


@pytest.fixture
def bank(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, owner_db: Database
) -> dict[str, Any]:
    """Kinematics: 3 easy, 1 middle. Laws of motion: 1 easy, 1 middle, 1 hard."""
    laws = second_chapter(owner_db, team["owner"].org_id, catalogue)
    made: dict[str, list[str]] = {"kinematics": [], "laws": []}
    for n, d in enumerate([2, 2, 3, 5]):
        made["kinematics"].append(
            publish(client, team, catalogue, f"Invented kinematics question {n}.", d)["id"]
        )
    for n, d in enumerate([1, 5, 9]):
        made["laws"].append(
            publish(client, team, catalogue, f"Invented laws question {n}.", d, laws)["id"]
        )
    return {"laws_chapter": laws[0], **made}


def chapter_of(pick: dict[str, Any], catalogue: Catalogue, bank: dict[str, Any]) -> str:
    return "kinematics" if pick["chapter_id"] == str(catalogue.chapter_id) else "laws"


def test_chapters_share_the_total_and_bands_follow_the_mix(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    body = pattern(catalogue, 4, mix={"easy": 50, "middle": 50, "hard": 0})
    drawn = ok(client.post(DRAW, json=body, headers=admin))
    assert drawn["shortages"] == []
    shares = {s["chapter_id"]: (s["share"], s["in_bank"]) for s in drawn["shares"]}
    assert shares == {str(catalogue.chapter_id): (2, 4), str(bank["laws_chapter"]): (2, 3)}
    assert sorted(chapter_of(p, catalogue, bank) for p in drawn["picks"]) == [
        "kinematics",
        "kinematics",
        "laws",
        "laws",
    ]
    for pick in drawn["picks"]:
        low, high = {"EASY": (1, 3), "MIDDLE": (4, 6)}[pick["band"]]
        assert low <= pick["difficulty"] <= high and pick["borrowed"] is None
    again = ok(client.post(DRAW, json=body, headers=admin))
    assert [p["code"] for p in again["picks"]] == [p["code"] for p in drawn["picks"]]


def test_no_shortage_is_reported_when_the_chapters_can_trade_places(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, owner_db: Database
) -> None:
    """Kinematics has only easy questions, Laws of motion only middle ones. 2 easy and 2 middle
    over two chapters of 2 each can be made in one way only, and it is not a shortage."""
    laws = second_chapter(owner_db, team["owner"].org_id, catalogue)
    for n in range(2):
        publish(client, team, catalogue, f"Invented easy question {n}.", 2)
        publish(client, team, catalogue, f"Invented middle question {n}.", 5, laws)
    admin = as_(client, team, "admin")
    for seed in range(5):
        body = pattern(catalogue, 4, mix={"easy": 50, "middle": 50, "hard": 0}, seed=seed)
        drawn = ok(client.post(DRAW, json=body, headers=admin))
        assert drawn["shortages"] == [], f"seed {seed}"
        assert sorted((p["chapter_id"] == str(laws[0]), p["band"]) for p in drawn["picks"]) == [
            (False, "EASY"),
            (False, "EASY"),
            (True, "MIDDLE"),
            (True, "MIDDLE"),
        ]


def test_a_short_bank_is_said_and_borrowing_only_when_allowed(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    # 6 easy questions, 3 per chapter: Laws of motion has only 1 easy one.
    easy = {"easy": 100, "middle": 0, "hard": 0}
    short = ok(client.post(DRAW, json=pattern(catalogue, 6, mix=easy), headers=admin))
    assert [(s["chapter_id"], s["band"], s["short"]) for s in short["shortages"]] == [
        (str(bank["laws_chapter"]), "EASY", 2)
    ]
    assert len(short["picks"]) == 4
    refused = client.post(
        f"{TESTS}/pattern", json={**pattern(catalogue, 6, mix=easy), "name": "X"}, headers=admin
    )
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "BANK_TOO_SMALL"

    # Kinematics has 3 easy, of which 3 are used: borrowing from it still leaves 1 short.
    borrow = ok(
        client.post(DRAW, json=pattern(catalogue, 6, mix=easy, other_chapters=True), headers=admin)
    )
    assert sum(s["short"] for s in borrow["shortages"]) == 2  # kinematics' 3 easy all used
    near = ok(
        client.post(
            DRAW,
            json=pattern(catalogue, 6, mix=easy, near_difficulty=True),
            headers=admin,
        )
    )
    borrowed = [p for p in near["picks"] if p["borrowed"] == "NEAR_DIFFICULTY"]
    assert len(borrowed) == 1 and 4 <= borrowed[0]["difficulty"] <= 6
    assert sum(s["short"] for s in near["shortages"]) == 1


def test_a_chapter_number_can_be_typed_and_the_others_share_the_rest(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    body = pattern(catalogue, 5)
    body["groups"][0]["chapter_counts"] = {str(catalogue.chapter_id): 4}
    drawn = ok(client.post(DRAW, json=body, headers=admin))
    assert sorted(chapter_of(p, catalogue, bank) for p in drawn["picks"]).count("kinematics") == 4
    body["groups"][0]["chapter_ids"] = [
        str(bank["laws_chapter"])
    ]  # a typed chapter that is not chosen
    bad = client.post(DRAW, json=body, headers=admin)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "TEST_PATTERN_INVALID"


def test_questions_of_saved_papers_are_left_out_unless_allowed(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    body = {**pattern(catalogue, 4), "name": "Week 1"}
    saved = ok(client.post(f"{TESTS}/pattern", json=body, headers=admin))
    used = {q["master_id"] for q in saved["questions"]}
    assert len(used) == 4
    after = ok(client.post(DRAW, json=pattern(catalogue, 3), headers=admin))
    assert not used & {p["master_id"] for p in after["picks"]}
    assert sum(s["short"] for s in after["shortages"]) == 0  # 7 in the bank, 4 used, 3 left
    allowed = ok(client.post(DRAW, json=pattern(catalogue, 7, leave_out_used=False), headers=admin))
    assert allowed["shortages"] == []


def test_only_the_chosen_sources_are_drawn(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    bank: dict[str, Any],
    owner_db: Database,
) -> None:
    org = team["owner"].org_id
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        for master, name in (
            (bank["kinematics"][0], "Invented Modules"),
            (bank["laws"][0], "Invented Modules"),
            (bank["laws"][1], "Master folder (path not resolved)"),
        ):
            session.add(
                QuestionExtra(
                    organization_id=org,
                    master_id=UUID(master),
                    key="src.name",
                    value=name,
                    source="LOADER",
                )
            )
    admin = as_(client, team, "admin")
    listed = client.get(f"{TESTS}/sources", headers=admin).json()
    assert listed == [
        {"name": "Invented Modules", "questions": 2},
        {"name": "Unknown source", "questions": 1},
    ]
    drawn = ok(
        client.post(DRAW, json=pattern(catalogue, 2, sources=["Invented Modules"]), headers=admin)
    )
    assert {p["master_id"] for p in drawn["picks"]} == {bank["kinematics"][0], bank["laws"][0]}
    unknown = ok(
        client.post(DRAW, json=pattern(catalogue, 1, sources=["Unknown source"]), headers=admin)
    )
    assert [p["master_id"] for p in unknown["picks"]] == [bank["laws"][1]]


def test_another_coachings_subjects_and_questions_never_appear(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    bank: dict[str, Any],
    owner_db: Database,
) -> None:
    stranger = make_member(owner_db, "OWNER")
    outsider = sign_in(client, stranger.email)
    theirs = seed_catalogue(owner_db, stranger.org_id)
    # Our subject is not theirs to draw from.
    ours = client.post(DRAW, json=pattern(catalogue, 1), headers=outsider)
    assert ours.json()["error"]["code"] == "TEST_PATTERN_INVALID"
    # Their own empty subject draws nothing of ours: everything is short.
    empty = ok(client.post(DRAW, json=pattern(theirs, 2), headers=outsider))
    assert empty["picks"] == [] and sum(s["short"] for s in empty["shortages"]) == 2


def test_a_swap_keeps_chapter_type_and_band_and_never_brings_back_a_paper_question(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    easy = {"easy": 100, "middle": 0, "hard": 0}
    body = pattern(catalogue, 2, mix=easy)
    drawn = ok(client.post(DRAW, json=body, headers=admin))
    kinematics = next(p for p in drawn["picks"] if chapter_of(p, catalogue, bank) == "kinematics")
    paper = [p["master_id"] for p in drawn["picks"]]
    place = {"group": 0, "row": 0, "chapter_id": kinematics["chapter_id"], "band": "EASY"}
    swapped = ok(
        client.post(f"{DRAW[:-5]}/swap", json={**body, **place, "avoid": paper}, headers=admin)
    )
    assert swapped["chapter_id"] == kinematics["chapter_id"]
    assert 1 <= swapped["difficulty"] <= 3 and swapped["master_id"] not in paper
    # Kinematics has 3 easy questions: after two swaps there is no other one.
    seen = [*paper, swapped["master_id"]]
    third = ok(
        client.post(f"{DRAW[:-5]}/swap", json={**body, **place, "avoid": seen}, headers=admin)
    )
    none_left = client.post(
        f"{DRAW[:-5]}/swap",
        json={**body, **place, "avoid": [*seen, third["master_id"]]},
        headers=admin,
    )
    assert none_left.status_code == 409
    assert none_left.json()["error"]["code"] == "TEST_NO_OTHER_QUESTION"


def test_the_previewed_paper_is_saved_as_it_was_left_and_checked_again(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    bank: dict[str, Any],
    owner_db: Database,
) -> None:
    author = as_(client, team, "author")
    draft = ok(client.post(QUESTIONS, json={"content": ready_for(catalogue)}, headers=author))
    admin = as_(client, team, "admin")
    body = pattern(catalogue, 3)
    drawn = ok(client.post(DRAW, json=body, headers=admin))
    # The person removed the last question: two of three are saved, in their order.
    kept = [{"group": 0, "row": 0, "master_id": p["master_id"]} for p in drawn["picks"][:2]]
    saved = ok(
        client.post(f"{TESTS}/pattern", json={**body, "name": "Kept", "picks": kept}, headers=admin)
    )
    assert [q["master_id"] for q in saved["questions"]] == [k["master_id"] for k in kept]
    with owner_db.transaction(TenantContext(organization_id=team["owner"].org_id)) as session:
        spec = session.get(QuickTest, UUID(saved["id"])).spec  # type: ignore[union-attr]
    assert spec["kind"] == "PATTERN" and spec["layout"] == [[0, 0], [0, 0]]

    too_many = [{"group": 0, "row": 0, "master_id": m} for m in bank["kinematics"]]
    refused = client.post(
        f"{TESTS}/pattern", json={**body, "name": "X", "picks": too_many}, headers=admin
    )
    assert refused.json()["error"]["code"] == "TEST_PATTERN_INVALID"  # 4 in a row of 3
    twice = [kept[0], kept[0]]
    again = client.post(
        f"{TESTS}/pattern", json={**body, "name": "X", "picks": twice}, headers=admin
    )
    assert again.json()["error"]["code"] == "TEST_PATTERN_INVALID"  # the same question twice

    unpublished = [{"group": 0, "row": 0, "master_id": draft["id"]}]
    bad = client.post(
        f"{TESTS}/pattern", json={**body, "name": "X", "picks": unpublished}, headers=admin
    )
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "TEST_PATTERN_INVALID"


def test_a_pattern_paper_prints_with_its_coaching_subjects_sections_and_a_solutions_booklet(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    admin = as_(client, team, "admin")
    body = {
        **pattern(catalogue, 2),
        "rows": [
            {"question_type": "SCQ", "count": 2, "marks_correct": 4, "marks_wrong": -1},
            {"question_type": "SCQ", "count": 1, "marks_correct": 3, "marks_wrong": 0},
        ],
        "name": "Mock <1>",
    }
    saved = ok(client.post(f"{TESTS}/pattern", json=body, headers=admin))
    page = client.get(f"{TESTS}/{saved['id']}/print", headers=admin)
    assert page.status_code == 200
    text = page.text
    assert "Mock &lt;1&gt;" in text and '<h2 class="sec">Physics</h2>' in text
    assert "Section 1: Single correct" in text and "2 questions; +4 for a right answer" in text
    assert (
        "Section 2: Single correct" in text and "+3 for a right answer, 0 for a wrong one" in text
    )
    assert "The paper has 3 questions in 1 subject" in text and "Answer key" in text
    headings = [text.index(h) for h in ("Section 1: ", "Q1.", "Section 2: ", "Q3.")]
    assert headings == sorted(headings)
    booklet = client.get(f"{TESTS}/{saved['id']}/print?solutions_only=true", headers=admin).text
    assert "Mock &lt;1&gt;: solutions" in booklet and "Solution 3" in booklet
    assert "Answer key" not in booklet and "Q1." not in booklet


def test_a_saved_paper_downloads_as_a_word_file_with_its_sections_and_equations(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    """M15 15e (ADR-0038): the print page, as .docx; sections and the key come through."""
    admin = as_(client, team, "admin")
    body = {**pattern(catalogue, 2), "name": "Mock: Physics/1"}
    saved = ok(client.post(f"{TESTS}/pattern", json=body, headers=admin))
    answer = client.get(f"{TESTS}/{saved['id']}/word", headers=admin)
    assert answer.status_code == 200
    assert answer.headers["content-type"] == word.DOCX
    assert answer.headers["content-disposition"] == (
        'attachment; filename="Mock-Physics-1-paper.docx"'
    )
    with zipfile.ZipFile(io.BytesIO(answer.content)) as docx:
        document = docx.read("word/document.xml").decode()
    assert "Section 1" in document and "Answer key" in document
    booklet = client.get(f"{TESTS}/{saved['id']}/word?solutions_only=true", headers=admin)
    assert booklet.headers["content-disposition"].endswith('-solutions.docx"')
    with zipfile.ZipFile(io.BytesIO(booklet.content)) as docx:
        assert "Answer key" not in docx.read("word/document.xml").decode()


def test_the_word_file_turns_mathml_into_word_equations_and_reads_no_file() -> None:
    page = (
        '<html><body><p><math xmlns="http://www.w3.org/1998/Math/MathML"><mfrac><mi>a</mi>'
        '<mi>b</mi></mfrac></math></p><img src="file:///etc/hostname"></body></html>'
    )
    with zipfile.ZipFile(io.BytesIO(word.to_docx(page))) as docx:
        assert "<m:oMath" in docx.read("word/document.xml").decode()
        assert not [n for n in docx.namelist() if n.startswith("word/media/")]
    assert word.file_name("Ünit tëst <2>", "paper") == "Unit-test-2-paper.docx"
    assert word.file_name("???", "paper") == "test-paper.docx"


def test_a_section_with_a_choice_says_so_and_counts_only_the_answered_questions(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, bank: dict[str, Any]
) -> None:
    """JEE Main 2021-24 and NEET 2021-24: of the second section a student answers only some."""
    admin = as_(client, team, "admin")
    rows = [
        {"question_type": "SCQ", "count": 1, "marks_correct": 3, "marks_wrong": 0},
        {"question_type": "SCQ", "count": 2, "marks_correct": 4, "marks_wrong": -1, "attempt": 1},
    ]
    body = {**pattern(catalogue, 2), "rows": rows, "name": "Choice"}
    saved = ok(client.post(f"{TESTS}/pattern", json=body, headers=admin))

    text = client.get(f"{TESTS}/{saved['id']}/print", headers=admin).text

    assert "3 questions &middot; 7 marks" in text  # 3 + one of the two at 4
    assert "Answer any 1 of these 2 questions; +4 for a right answer" in text
    assert "Section 1, Single correct: +3 for a right answer" in text
    assert "Section 2, Single correct: answer any 1 of its 2 questions; +4" in text

    too_many = [{**rows[1], "attempt": 3}]
    refused = client.post(f"{TESTS}/pattern", json={**body, "rows": too_many}, headers=admin)
    assert refused.json()["error"]["code"] == "TEST_PATTERN_INVALID"
