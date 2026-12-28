"""M14 14m (M14-D11): a work packet out of the Master, and a corrections file from the chat back in.

The packet holds the questions that match a flag, named by their dataset id. The corrections go in
through the normal steps: a published question gets a new draft version (the published one stays),
a draft is edited in place, nothing is published, every change is the chat's and an answer it set
is marked AI_SOLVED. A dry run writes nothing. Invented questions only.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text

from qbank import cli
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.modules.master_dataset.loader import owner
from qbank.modules.organizations.public import master_id
from qbank.modules.questions.public import put_extra
from qbank.modules.questions.service import get_question
from tests.integration.conftest import PLATFORM, MigratedDatabase, platform_admin
from tests.integration.test_dataset_correct import BEFORE, _source


def _extras(db: Database, tenant: TenantContext, question: Any) -> dict[str, Any]:
    with db.transaction(tenant) as session:
        rows = session.execute(
            text("SELECT key, value FROM question_extras WHERE master_id = :m"), {"m": question}
        ).all()
    return dict(rows)


def test_a_packet_goes_out_and_its_corrections_come_back_through_the_normal_steps(
    tmp_path: Path,
    isolated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "tiny.sqlite"
    _source(path, BEFORE)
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
    tags = tmp_path / "tags.jsonl"
    label = {"topic": "Piling things", "primary": "Stack counting"}
    tags.write_text("\n".join(json.dumps({"source_id": n} | label) for n in BEFORE), "utf-8")
    load = ["load-dataset", "--source", str(path), "--pictures", str(tmp_path), "--batch", "1"]
    assert cli.main([*load, "--tags", str(tags), "--json"]) == 0
    assert cli.main(["publish-loaded"]) == 0  # "draft" and "edit" are held as drafts

    db = Database(isolated_database.app_url)
    try:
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
            actor = owner(session, org)
            for name in ("pub", "draft"):
                no_answer = {"blocking": True, "note": "check the key"}
                put_extra(session, actor, ids[name], "flag.no_answer", no_answer, source="PERSON")
            draft_code = get_question(session, actor, ids["draft"]).master.code

        out = tmp_path / "packet.json"
        capsys.readouterr()
        assert cli.main(["export-packet", "--flag", "no_answer", "--out", str(out)]) == 0
        packet = json.loads(out.read_text("utf-8"))
        assert packet["format"] == "qbank-packet-1"
        assert sorted(q["id"] for q in packet["questions"]) == ["draft", "pub"]
        first = next(q for q in packet["questions"] if q["id"] == "pub")
        assert first["state"] == "PUBLISHED"
        assert first["flags"]["no_answer"]["blocking"] is True
        assert first["content"]["stem"]  # the text the chat works on
        capsys.readouterr()
        assert cli.main(["export-packet", "--flag", "no_such_thing"]) == 0
        assert json.loads(capsys.readouterr().out)["questions"] == []

        solution = [{"kind": "paragraph", "text": "Count them one by one."}]
        draft_answer = next(q for q in packet["questions"] if q["id"] == "draft")["content"]
        corrections = {
            "format": "qbank-corrections-1",
            "items": [
                {
                    "id": "pub",
                    "set": {"solution": solution},
                    "metadata": {"difficulty": 5},
                    "labels": {"time.est_s": 60},
                    "resolve_flags": ["no_answer"],
                    "reason": "Added a short solution.",
                },
                {  # by its code; the answer is kept but now marked as the chat's
                    "id": draft_code,
                    "set": {"answer": draft_answer["answer"]},
                    "unsure": "The key may be wrong; a person should check.",
                },
                {"id": "nope", "labels": {"time.est_s": 30}},
            ],
        }
        file = tmp_path / "corrections.json"
        file.write_text(json.dumps(corrections), "utf-8")

        def run(*args: str) -> dict[str, int]:
            capsys.readouterr()
            assert cli.main(["apply-corrections", str(file), *args]) == 0
            result: dict[str, int] = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
            return result

        expected = {"correction_started": 1, "labels_only": 1, "not_found": 1}
        assert run("--dry-run") == expected
        assert "qc.by" not in _extras(db, tenant, ids["pub"])  # a dry run writes nothing
        assert run() == expected

        with db.transaction(tenant) as session:
            actor = owner(session, org)
            view = get_question(session, actor, ids["pub"])
            assert (view.version.number, view.version.state) == (2, "DRAFT")
            assert view.revision.content["solution"] == solution
            assert view.revision.content["metadata"]["difficulty"] == 5
            published = session.scalar(
                text(
                    "SELECT count(*) FROM published_versions p JOIN question_versions v"
                    " ON v.id = p.version_id WHERE v.master_id = :m"
                ),
                {"m": ids["pub"]},
            )
            assert published == 1  # the published version stays until a person publishes
        pub = _extras(db, tenant, ids["pub"])
        assert pub["qc.by"] == "claude-chat" and pub["time.est_s"] == 60
        assert "flag.no_answer" not in pub
        assert pub["answer.basis"] == "SOURCE_KEY"  # the answer was not touched
        draft = _extras(db, tenant, ids["draft"])
        assert draft["answer.basis"] == "AI_SOLVED"  # never HUMAN_CHECKED
        assert draft["flag.unsure"] == {
            "blocking": False,
            "note": "The key may be wrong; a person should check.",
        }
        assert draft["flag.no_answer"]["blocking"] is True  # not asked to resolve it

        bad = tmp_path / "bad.json"
        bad.write_text(
            json.dumps(
                {
                    "format": "qbank-corrections-1",
                    "items": [{"id": "pub", "set": {"question_type": "SCQ"}}],
                }
            ),
            "utf-8",
        )
        assert cli.main(["apply-corrections", str(bad)]) == 2  # the type is never the chat's
    finally:
        db.dispose()
