"""M16 16b (C-13, D-15, L-07): one past-year paper bundle into the Master, as drafts.

Real CLI, PostgreSQL RLS and local storage with an invented paper: the exam and its source are
added once, every question carries the past-year labels, the syllabus labels the catalogue has,
notes and note-only flags; a dry run writes nothing and a second run skips what is there.
"""

import json
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest
from PIL import Image
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import owner
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.service import get_question
from qbank.modules.questions.settings_service import save_settings
from qbank.modules.taxonomy.public import CreateNode, create_node, find_or_add_exam
from tests.integration.conftest import PLATFORM, MigratedDatabase, platform_admin


def _png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (4, 3), "blue").save(buf, "PNG")
    return buf.getvalue()


def _para(text_: str) -> list[dict[str, str]]:
    return [{"kind": "paragraph", "text": text_}]


def _bundle(folder: Path) -> None:
    (folder / "fig").mkdir(parents=True)
    (folder / "fig" / "q1.png").write_bytes(_png())
    options = [
        {"id": letter, "content": _para(v)} for letter, v in zip("ABCD", "1234", strict=True)
    ]
    paper = {
        "paper": {
            "exam": "JEE Main",
            "exam_short": "JEEM",
            "year": 2031,
            "date": "2031-04-02",
            "shift": "Shift 1",
            "paper_code": "Paper 1",
            "source_name": "JEE Main 2031 (02 Apr Shift 1)",
            "key_prefix": "pyq:jee-main:2031-04-02:s1",
            "text_source": "Invented paper",
            "answer_source": "Invented key",
        },
        "questions": [
            {
                "key": "pyq:jee-main:2031-04-02:s1:101",
                "number": 1,
                "content": {
                    "schema_version": 1,
                    "question_type": "SCQ",
                    "language": "en",
                    "stem": [
                        *_para("A ball rolls as shown. How far does it go?"),
                        {"kind": "image", "file": "fig/q1.png", "alt_text": "A ball"},
                    ],
                    "options": options,
                    "answer": {"option_id": "B"},
                },
                "tags": {
                    "class": "11",
                    "subject": "Physics",
                    "chapter": "Kinematics",
                    "topic": "Rolling",
                    "concepts": ["Speed"],
                    "difficulty": 4,
                    "bloom": "APPLY",
                },
                "notes": {
                    "src.name": "JEE Main 2031 (02 Apr Shift 1)",
                    "src.pyq.question_no": 1,
                    "src.pyq.official_id": "101",
                },
                "flags": {"pyq_suspect": "The figure has no scale."},
            },
            {
                "key": "pyq:jee-main:2031-04-02:s1:102",
                "number": 2,
                "content": {
                    "schema_version": 1,
                    "question_type": "INTEGER",
                    "language": "en",
                    "stem": _para("How many sides has a square?"),
                },  # the official key dropped it: no answer, so it cannot be published yet
                "tags": {"class": "11", "subject": "Physics", "chapter": "Kinematics"},
                "notes": {"src.name": "JEE Main 2031 (02 Apr Shift 1)"},
                "flags": {
                    "pyq_suspect": "A square is not defined.",
                    "pyq_answer_doubt": "The copy's answer is disputed.",
                },
                "blocking": ["pyq_answer_doubt"],  # held for review: never published by itself
            },
            {  # its picture is not in the bundle: refused, the others still load
                "key": "pyq:jee-main:2031-04-02:s1:103",
                "number": 3,
                "content": {
                    "schema_version": 1,
                    "question_type": "INTEGER",
                    "language": "en",
                    "stem": [{"kind": "image", "file": "../outside.png", "alt_text": "x"}],
                    "answer": {"value": 1},
                },
            },
        ],
    }
    (folder / "paper.json").write_text(json.dumps(paper), "utf-8")


def _extras(db: Database, tenant: TenantContext, question: Any) -> dict[str, Any]:
    with db.transaction(tenant) as session:
        rows = session.execute(
            text("SELECT key, value FROM question_extras WHERE master_id = :m"), {"m": question}
        ).all()
    return dict(rows)


def test_a_paper_loads_as_labelled_drafts_once(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = tmp_path / "bundle"
    _bundle(folder)
    (tmp_path / "outside.png").write_bytes(_png())
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "store"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("DATABASE_URL", isolated_database.app_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    admin = Database(isolated_database.owner_url)
    try:
        email = platform_admin(admin)
    finally:
        admin.dispose()
    assert cli.main(["ensure-master", "--email", email]) == 0

    db = Database(isolated_database.app_url)
    try:
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        assert org is not None
        tenant = TenantContext(organization_id=org)
        with db.transaction(tenant) as session:
            actor = owner(session, org)

            def node(kind: str, parent: Any, name: str) -> Any:
                body = CreateNode.model_validate({"kind": kind, "parent_id": parent, "name": name})
                return create_node(session, actor, body, idempotency_key=None, request_id=None).id

            klass = node("CLASS", None, "Class 11")
            subject = node("SUBJECT", klass, "Physics")
            chapter = node("CHAPTER", subject, "Kinematics")

        def run(*args: str) -> dict[str, Any]:
            capsys.readouterr()
            assert cli.main(["load-pyq", "--bundle", str(folder), *args]) == 0
            report: dict[str, Any] = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
            return report

        preview = run("--dry-run")
        assert preview["QUESTION"] == {"would_create": 2, "refused": 1}
        assert preview["refused"] == {"PICTURE_MISSING": 1}
        assert preview["findings"]["ANSWER_MISSING"] == 1  # the dry run warns before loading
        with db.transaction(tenant) as session:
            assert session.execute(text("SELECT count(*) FROM question_masters")).scalar() == 0
            assert session.execute(text("SELECT count(*) FROM exams")).scalar() == 0

        first = run()
        assert first["QUESTION"] == {"created": 2, "refused": 1}
        assert first["labels"] == {"unmatched": 1, "matched": 1}  # no topic or concept in Q1
        assert first["flags"] == {"pyq_suspect": 2, "pyq_tags_unmatched": 1, "pyq_answer_doubt": 1}
        again = run()
        assert again["QUESTION"] == {"already_there": 2, "refused": 1}

        with db.transaction(tenant) as session:
            ids = dict(
                session.execute(
                    text("SELECT source_id, target_id FROM dataset_ids WHERE kind = 'QUESTION'")
                ).all()
            )
            exams = session.execute(text("SELECT id, name, short_code FROM exams")).all()
            sources = session.execute(text("SELECT id, kind, name FROM sources")).all()
            actor = owner(session, org)
            one = get_question(session, actor, ids["pyq:jee-main:2031-04-02:s1:101"])
            two = get_question(session, actor, ids["pyq:jee-main:2031-04-02:s1:102"])
            assert one.version.state == "DRAFT" and two.version.state == "DRAFT"
            content = one.revision.content
        assert [(e.name, e.short_code) for e in exams] == [("JEE Main", "JEEM")]
        assert [(s.kind, s.name) for s in sources] == [
            ("PYQ_PAPER", "JEE Main 2031 (02 Apr Shift 1)")
        ]
        meta = content["metadata"]
        assert meta["is_pyq"] is True and meta["exam_year"] == 2031
        assert meta["exam_date"] == "2031-04-02" and meta["exam_shift"] == "Shift 1"
        assert meta["paper_code"] == "Paper 1"
        assert meta["exam_id"] == str(exams[0].id) and meta["source_id"] == str(sources[0].id)
        assert meta["class_id"] == str(klass) and meta["subject_id"] == str(subject)
        assert meta["chapter_id"] == str(chapter) and "topic_id" not in meta
        assert meta["difficulty"] == 4 and meta["bloom_level"] == "APPLY"
        assert content["stem"][0]["text"] == "A ball rolls as shown. How far does it go?"
        assert "asset_id" in content["stem"][1] and "file" not in content["stem"][1]
        assert content["answer"] == {"option_id": "B"}

        notes = _extras(db, tenant, one.master.id)
        assert notes["src.name"] == "JEE Main 2031 (02 Apr Shift 1)"
        assert notes["src.pyq.official_id"] == "101"
        assert notes["flag.pyq_suspect"] == {"blocking": False, "note": "The figure has no scale."}
        assert notes["flag.pyq_tags_unmatched"]["blocking"] is False
        assert notes["src.pyq.tags"]["topic"] == "Rolling"
        second = _extras(db, tenant, two.master.id)
        assert "flag.pyq_tags_unmatched" not in second
        assert second["flag.pyq_answer_doubt"]["blocking"] is True
        assert second["flag.pyq_suspect"]["blocking"] is False
    finally:
        db.dispose()


def test_the_dry_run_counts_an_answer_under_the_exams_own_limits(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A JEE answer above 999 is out of range by default, but not once the exam's limits allow it
    (D-03): the dry run must say what the real load would, so it reads the same limits."""
    folder = tmp_path / "bundle"
    folder.mkdir()
    paper = {
        "paper": {
            "exam": "JEE Main",
            "exam_short": "JEEM",
            "year": 2031,
            "source_name": "JEE Main 2031 (03 Apr Shift 2)",
            "key_prefix": "pyq:jee-main:2031-04-03:s2",
            "text_source": "Invented paper",
            "answer_source": "Invented key",
        },
        "questions": [
            {
                "key": "pyq:jee-main:2031-04-03:s2:201",
                "number": 1,
                "content": {
                    "schema_version": 1,
                    "question_type": "INTEGER",
                    "stem": _para("How many grams?"),
                    "answer": {"value": 2048},
                },
            }
        ],
    }
    (folder / "paper.json").write_text(json.dumps(paper), "utf-8")
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "store"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("DATABASE_URL", isolated_database.app_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    admin = Database(isolated_database.owner_url)
    try:
        email = platform_admin(admin)
    finally:
        admin.dispose()
    assert cli.main(["ensure-master", "--email", email]) == 0

    def dry_run() -> dict[str, Any]:
        capsys.readouterr()
        assert cli.main(["load-pyq", "--bundle", str(folder), "--dry-run"]) == 0
        report: dict[str, Any] = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
        return report

    assert dry_run()["findings"].get("ANSWER_OUT_OF_RANGE") == 1  # default limits: 0 to 999

    db = Database(isolated_database.app_url)
    try:
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        assert org is not None
        with db.transaction(TenantContext(organization_id=org)) as session:
            actor = owner(session, org)
            exam = find_or_add_exam(session, actor, "JEE Main", "JEEM")
            save_settings(
                session,
                actor,
                {},
                {str(exam): {"integer_max": 99999}},
                if_match='"rev-0"',
                request_id=None,
            )
    finally:
        db.dispose()
    assert "ANSWER_OUT_OF_RANGE" not in dry_run()["findings"]
