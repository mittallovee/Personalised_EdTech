"""L-07. Invented source rows and tar members."""

import sqlite3
import tarfile
from collections import Counter
from contextlib import closing
from io import BytesIO
from pathlib import Path
from uuid import UUID

from qbank.modules.master_dataset.drafts import metadata, tag_note
from qbank.modules.master_dataset.loader import Run
from qbank.modules.master_dataset.mapping import map_question
from qbank.modules.master_dataset.pictures import Pictures
from qbank.modules.master_dataset.reader import SourceQuestion, read_questions
from qbank.modules.master_dataset.tags import read_tags


def test_index(tmp_path: Path) -> None:
    archive = tmp_path / "question_pictures.tar (1).bin"
    with tarfile.open(archive, "w") as out:
        folder = tarfile.TarInfo("one")
        folder.type = tarfile.DIRTYPE
        out.addfile(folder)
        for name, data in [("one/a", b"a"), ("one/a", b"b"), ("two", b"c" * 513)]:
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            out.addfile(entry, BytesIO(data))
    index = Pictures(tmp_path)
    assert set(index.index) == {"one/a", "two"}
    assert index.read("two") == b"c" * 513
    assert index.read("one/a") == b"a"
    assert index.read("absent") is None
    assert not (tmp_path / "one").exists()
    index.close()


def test_metadata() -> None:
    run = Run(UUID(int=1), 1, True, Counter())
    root, subject, chapter = (UUID(int=i) for i in (2, 3, 4))
    run.nodes["chapter:a"] = chapter
    run.parents.update({chapter: subject, subject: root})
    for i, word in enumerate("abcdefg", 10):
        run.concepts[word] = UUID(int=i)
        run.parents[UUID(int=i)] = root if word == "a" else subject
    src = SourceQuestion(
        "one",
        "INT",
        "Count",
        chapter_id="a",
        concepts_json='["absent","a"," B ","b","c","d","e","f","g"]',
        difficulty=11,
        bloom_level="unknown",
    )
    assert metadata(src, run) == {
        "class_id": str(root),
        "subject_id": str(subject),
        "chapter_id": str(chapter),
        "primary_concept_id": str(UUID(int=11)),
        "secondary_concept_ids": [str(UUID(int=i)) for i in range(12, 16)],
    }


def test_optional_fields_and_shared_asset(tmp_path: Path) -> None:
    path = tmp_path / "mini.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE questions (question_id, question_type, stem_md, original_qno,
                passage_id, chapter_id, source_id, section, has_diagram, prerequisites_json,
                marks_correct, marks_wrong, pyq_similar);
            CREATE TABLE assets (question_id, asset_id, role, file_path, sort_order,
                sha256, mime, original_format, option_label);
            CREATE TABLE passages (passage_id, text_md);
            CREATE TABLE quality (question_id, status, reasons_json);
            INSERT INTO questions VALUES
                ('a','INT','First',1,'p',1,NULL,NULL,NULL,NULL,NULL,NULL,NULL),
                ('b','INT','Second',2,'p',2,'s','X',0,'[]',4,-1,1);
            INSERT INTO passages VALUES ('p','![](asset:k)');
            INSERT INTO assets VALUES ('a','k','STEM','a.png',1,'hash','image/png','PNG','A');
        """)
    (src,) = read_questions(path, 1, "2")
    assert (src.question_id, src.chapter_id, src.source_id, src.ordinal) == ("b", "2", "s", 2)
    assert (src.section, src.has_diagram, src.prerequisites_json) == ("X", 0, "[]")
    assert (src.marks_correct, src.marks_wrong, src.pyq_similar) == ("4", "-1", 1)
    (pic,) = src.referenced
    assert not src.assets
    assert (pic.sha256, pic.mime, pic.original_format, pic.option_label) == (
        "hash",
        "image/png",
        "PNG",
        "A",
    )


def test_the_tag_note_names_the_ai_that_made_the_tag(tmp_path: Path) -> None:
    """L-07: a note that names the wrong model misleads whoever checks the tags later."""
    path = tmp_path / "tags.jsonl"
    path.write_text(
        '{"source_id": "a", "tagger": "claude-sonnet", "confidence": 0.9}\n'
        '{"source_id": "b", "confidence": 0.5}\n'
        '{"source_id": "c", "tagger": 7}\n',
        encoding="utf-8",
    )
    tags = read_tags(path)
    assert tag_note(tags["a"]) == "claude-sonnet confidence=0.90"
    # Files written before taggers were named were all made by this one.
    assert tag_note(tags["b"]) == "gpt-6.3-astra confidence=0.50"
    assert tag_note(tags["c"]) == "gpt-6.3-astra confidence=0.00"


def test_the_source_name_is_read_and_kept_on_the_question(tmp_path: Path) -> None:
    """L-07: a test paper can be limited to chosen sources only if each question says its source."""
    path = tmp_path / "sources.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE questions (question_id, question_type, stem_md, original_qno,
                passage_id, chapter_id, source_id);
            CREATE TABLE assets (question_id, asset_id, role, file_path, sort_order,
                sha256, mime, original_format, option_label);
            CREATE TABLE passages (passage_id, text_md);
            CREATE TABLE quality (question_id, status, reasons_json);
            CREATE TABLE sources (source_id, name);
            INSERT INTO sources VALUES ('s1', 'Practice Series');
            INSERT INTO questions VALUES
                ('a','INT','First',1,NULL,1,'s1'), ('b','INT','Second',2,NULL,1,'gone');
        """)
    first, second = read_questions(path)
    assert (first.source_name, second.source_name) == ("Practice Series", None)
    assert map_question(first, lambda _: None).extras["src.name"] == "Practice Series"
    assert "src.name" not in map_question(second, lambda _: None).extras
