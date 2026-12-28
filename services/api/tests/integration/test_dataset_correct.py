"""L-07. correct-loaded re-converts loaded questions and leaves a person's work alone. Invented."""

import json
import sqlite3
import tarfile
from collections.abc import Callable, Iterator
from contextlib import closing
from functools import partial
from io import BytesIO
from pathlib import Path

import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.etag import etag, flow_etag
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset import correct as correction
from qbank.modules.master_dataset.loader import owner
from qbank.modules.master_dataset.mapping import map_question
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.quick_publish import publish_ready_draft
from qbank.modules.questions.service import (
    get_question,
    save_working_revision,
    set_archived,
    start_correction,
)
from tests.integration.conftest import PLATFORM, MigratedDatabase, platform_admin

# Dataset question id -> (stem, answer key). "draft" and "edit" are held, so they stay drafts.
BEFORE = {
    name: (f"Count the {name} boxes", str(number))
    for number, name in enumerate(
        ("pub", "same", "draft", "edit", "gone", "key", "picture", "blank"), start=1
    )
}
AFTER = {name: (f"{stem} again", key) for name, (stem, key) in BEFORE.items()} | {
    "same": BEFORE["same"],
    "key": ("Count the key boxes again", "99"),
    "picture": ("Count again ![a](asset:nowhere)", BEFORE["picture"][1]),
    "blank": ("", BEFORE["blank"][1]),  # the new text cannot be published
}


def _source(path: Path, questions: dict[str, tuple[str, str]]) -> None:
    path.unlink(missing_ok=True)
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE chapters (chapter_id, subject_id, class_level, name);
            CREATE TABLE topics (topic_id, chapter_id, name);
            CREATE TABLE questions (question_id TEXT PRIMARY KEY, question_type, stem_md,
                original_qno, passage_id, chapter_id, subject_id, concepts_json, correct_answer,
                section, prerequisites_json, has_diagram, difficulty, bloom_level);
            CREATE TABLE assets (question_id, asset_id, role, file_path, sort_order, sha256);
            CREATE TABLE passages (passage_id, text_md);
            CREATE TABLE quality (question_id, status, reasons_json);
            INSERT INTO chapters VALUES ('x', 'MAT', 10, 'Stacks');
            INSERT INTO topics VALUES ('t1', 'x', 'Piling things');
        """)
        db.executemany(
            "INSERT INTO questions VALUES (?, 'INT', ?, 1, NULL, 'x', 'MAT', NULL,"
            " ?, NULL, NULL, 0, 3, 'APPLY')",
            [(name, stem, key) for name, (stem, key) in questions.items()],
        )
        db.executemany(
            "INSERT INTO quality VALUES (?, 'HELD', '[\"odd\"]')", [("draft",), ("edit",)]
        )
        db.commit()
    with tarfile.open(path.parent / "question_pictures.bin", "w") as archive:
        entry = tarfile.TarInfo("unused")
        entry.size = 1
        archive.addfile(entry, BytesIO(b"x"))


Run = Callable[..., dict[str, int]]
Loaded = tuple[Run, Database, TenantContext, dict[str, object]]


@pytest.fixture
def load(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Iterator[Callable[[dict[str, tuple[str, str]]], Loaded]]:
    """Load ``questions`` into a new Master coaching and publish the ones that are not held."""
    path = tmp_path / "tiny.sqlite"
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path / "store"))
    monkeypatch.setenv("STORAGE_BACKEND", "local")
    monkeypatch.setenv("DATABASE_URL", isolated_database.app_url)
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    db = Database(isolated_database.app_url)

    def run(*args: str) -> dict[str, int]:
        capsys.readouterr()
        assert cli.main(list(args)) == 0
        result: dict[str, int] = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
        return result

    def loaded(questions: dict[str, tuple[str, str]]) -> Loaded:
        _source(path, questions)
        admin = Database(isolated_database.owner_url)
        try:
            email = platform_admin(admin)
        finally:
            admin.dispose()
        assert cli.main(["ensure-master", "--email", email]) == 0
        tags = tmp_path / "tags.jsonl"  # publishing needs both
        label = {"topic": "Piling things", "primary": "Stack counting"}
        rows = [{"source_id": name} | label for name in questions]
        tags.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
        args = ["load-dataset", "--source", str(path), "--pictures", str(tmp_path), "--batch", "1"]
        assert cli.main([*args, "--tags", str(tags), "--json"]) == 0
        held = sum(name in questions for name in ("draft", "edit"))
        counts = {"published": len(questions) - held, "held": held}  # zeros are not printed
        assert run("publish-loaded") == {name: count for name, count in counts.items() if count}
        with db.transaction(PLATFORM) as session:
            org = master_id(session)
        assert org is not None
        tenant = TenantContext(organization_id=org)
        with db.transaction(tenant) as session:
            ids = dict(
                session.execute(
                    text("SELECT source_id, target_id FROM dataset_ids WHERE kind = 'QUESTION'")
                ).all()
            )
        return run, db, tenant, ids

    yield loaded
    db.dispose()


def _published_stems(db: Database, tenant: TenantContext) -> list[str]:
    with db.transaction(tenant) as session:
        return sorted(
            session.scalars(
                text("""SELECT r.content->'stem'->0->>'text' FROM published_versions p
                        JOIN question_revisions r ON r.id = p.revision_id""")
            )
        )


def test_correct_loaded(
    tmp_path: Path, load: Callable[[dict[str, tuple[str, str]]], Loaded]
) -> None:
    path = tmp_path / "tiny.sqlite"
    run, db, tenant, ids = load(BEFORE)
    with db.transaction(tenant) as session:
        actor = owner(session, tenant.organization_id)
        code = get_question(session, actor, ids["pub"]).master.code
        # A person retypes one draft and archives one question before the correction.
        view = get_question(session, actor, ids["edit"])
        typed = {**view.revision.content, "stem": [{"kind": "paragraph", "text": "Typed"}]}
        save_working_revision(
            session, actor, ids["edit"], typed, if_match=etag(view.revision.revision)
        )
        set_archived(session, actor, ids["gone"], True, request_id=None)

    published_stems = partial(_published_stems, db, tenant)
    _source(path, AFTER)
    correct = ["correct-loaded", "--source", str(path)]
    outcome = {
        "corrected": 1,
        "unchanged": 1,
        "draft_updated": 1,
        "edited": 1,
        "archived": 1,
        "shape_differs": 1,
        "pictures_differ": 1,
        "not_ready": 1,
    }
    before = published_stems()
    assert run(*correct, "--dry-run") == outcome
    assert published_stems() == before  # a dry run writes nothing

    codes = tmp_path / "codes.csv"
    codes.write_text(f"code,where\n{code},stem\nZZZZZZ,stem\n", encoding="utf-8")
    assert run(*correct, "--codes", str(codes)) == {"corrected": 1, "code_not_found": 1}
    # The first version stays; the corrected one is published beside it.
    assert published_stems() == sorted([*before, "Count the pub boxes again"])

    left_alone = {"edited": 1, "archived": 1, "shape_differs": 1}
    left_alone |= {"pictures_differ": 1, "not_ready": 1}
    assert run(*correct) == left_alone | {"unchanged": 2, "draft_updated": 1}
    assert run(*correct) == left_alone | {"unchanged": 3}  # safe to run again
    with db.transaction(tenant) as session:
        assert (
            session.scalar(
                text("""SELECT count(*) FROM audit_events
                    WHERE action = 'QUESTION_CORRECTION_STARTED'""")
            )
            == 1
        )
        actor = owner(session, tenant.organization_id)
        # A refused correction is undone whole: no half-made next version is left behind.
        assert get_question(session, actor, ids["blank"]).version.number == 1
        stem = get_question(session, actor, ids["edit"]).revision.content["stem"]
        assert stem[0]["text"] == "Typed"


# The dataset's text, which the earlier and the present converter read differently.
CHARGE = {
    name: (f"Charge on M*n*^+7^ in {name}", "7")
    for name in ("pub", "open", "mine", "draft", "edit")
}


def test_correct_loaded_redoes_its_own_text_but_not_a_persons(
    tmp_path: Path,
    load: Callable[[dict[str, tuple[str, str]]], Loaded],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "tiny.sqlite"
    run, db, tenant, ids = load({name: (f"Count {name}", "7") for name in CHARGE})
    _source(path, CHARGE)
    correct = ["correct-loaded", "--source", str(path)]
    with monkeypatch.context() as patch:  # what an earlier run of this command wrote
        patch.setattr(correction, "map_question", partial(map_question, earlier=True))
        assert run(*correct) == {"corrected": 3, "draft_updated": 2}

    def retype(question: str, *, publish: bool) -> None:
        with db.transaction(tenant) as session:
            actor = owner(session, tenant.organization_id)
            view = get_question(session, actor, ids[question])
            if view.version.state == "PUBLISHED":
                view = start_correction(
                    session,
                    actor,
                    ids[question],
                    if_match=flow_etag(view.version.flow_revision),
                    request_id=None,
                )
            stem = [{"kind": "paragraph", "text": f"A person wrote {question}"}]
            content = {**view.revision.content, "stem": stem}
            save_working_revision(
                session, actor, ids[question], content, if_match=etag(view.revision.revision)
            )
            if publish:
                assert publish_ready_draft(session, actor, ids[question]) == "published"

    retype("mine", publish=True)
    retype("edit", publish=False)
    with db.transaction(tenant) as session:  # a person has a correction open, text not yet changed
        actor = owner(session, tenant.organization_id)
        view = get_question(session, actor, ids["open"])
        start_correction(
            session,
            actor,
            ids["open"],
            if_match=flow_etag(view.version.flow_revision),
            request_id=None,
        )

    assert run(*correct) == {"corrected": 1, "draft_updated": 1, "edited": 3}
    stems = _published_stems(db, tenant)
    assert r"Charge on \(\mathrm{Mn}^{+7}\) in pub" in stems
    assert "A person wrote mine" in stems
    assert run(*correct) == {"unchanged": 2, "edited": 3}  # safe to run again


def test_correct_loaded_keeps_a_persons_text_that_looks_like_the_earlier_one(
    tmp_path: Path, load: Callable[[dict[str, tuple[str, str]]], Loaded]
) -> None:
    # Loaded by the present converter, so the earlier one never wrote this question.
    run, db, tenant, ids = load({"pub": ("Charge on M*n*^+7^", "7")})
    with db.transaction(tenant) as session:
        actor = owner(session, tenant.organization_id)
        view = get_question(session, actor, ids["pub"])
        view = start_correction(
            session,
            actor,
            ids["pub"],
            if_match=flow_etag(view.version.flow_revision),
            request_id=None,
        )
        typed = [{"kind": "paragraph", "text": r"Charge on M\(n^{+7}\)"}]
        save_working_revision(
            session,
            actor,
            ids["pub"],
            {**view.revision.content, "stem": typed},
            if_match=etag(view.revision.revision),
        )
        assert publish_ready_draft(session, actor, ids["pub"]) == "published"
    assert run("correct-loaded", "--source", str(tmp_path / "tiny.sqlite")) == {"edited": 1}
