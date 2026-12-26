"""Read a bounded batch of questions and their pictures from the owner's SQLite file."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass, fields, replace
from itertools import batched, islice
from pathlib import Path
from typing import Any

from qbank.modules.master_dataset.markdown import IMAGE


@dataclass(frozen=True)
class Asset:
    asset_id: str
    role: str
    alt_text: str | None = None
    file_path: str | None = None
    sha256: str | None = None
    mime: str | None = None
    original_format: str | None = None
    option_label: str | None = None


def decoded(raw: str | None) -> Any:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError, RecursionError:
        return None


@dataclass(frozen=True)
class SourceQuestion:
    question_id: str
    question_type: str
    stem_md: str
    correct_answer: str | None = None
    options_json: str | None = None
    answer_range: str | None = None
    solution_md: str | None = None
    passage_id: str | None = None
    passage_text: str | None = None
    paper_id: str | None = None
    original_qno: int | None = None
    subject_id: str | None = None
    class_level: int | None = None
    difficulty: int | None = None
    bloom_level: str | None = None
    est_time_sec: int | None = None
    calc_intensity: str | None = None
    skills_json: str | None = None
    concepts_json: str | None = None
    misconception: str | None = None
    ncert_based: int | None = None
    exam_relevance: str | None = None
    tag_source: str | None = None
    tag_confidence: float | None = None
    duplicate_of: str | None = None
    status: str | None = None
    reasons_json: str | None = None
    assets: tuple[Asset, ...] = ()
    shared: frozenset[str] = frozenset()
    chapter_id: str | None = None
    source_id: str | None = None
    source_name: str | None = None
    section: str | None = None
    has_diagram: int | None = None
    prerequisites_json: str | None = None
    marks_correct: str | None = None
    marks_wrong: str | None = None
    pyq_similar: int | None = None
    ordinal: int | None = None
    referenced: tuple[Asset, ...] = ()

    def picture_ids(self) -> set[str]:
        return set(self.references()) | {a.asset_id for a in self.assets if a.role == "PRINTED"}

    def references(self) -> list[str]:
        fields = [self.stem_md, self.solution_md, self.passage_text]
        options = decoded(self.options_json)
        if isinstance(options, list):
            fields.extend(o.get("text_md") for o in options if isinstance(o, dict))
        return [m[2] for s in fields if isinstance(s, str) for m in IMAGE.finditer(s)]


_QUESTIONS = """
SELECT c.status, c.reasons_json, p.text_md AS passage_text, r.ordinal, q.*
FROM questions q
LEFT JOIN quality c USING (question_id)
LEFT JOIN passages p ON p.passage_id = q.passage_id
LEFT JOIN (
    SELECT question_id, row_number() OVER (
        PARTITION BY passage_id ORDER BY original_qno, question_id
    ) AS ordinal
    FROM questions WHERE passage_id IS NOT NULL
) r USING (question_id)
ORDER BY q.question_id
"""
_ASSETS = """
SELECT * FROM assets
WHERE question_id IN (SELECT value FROM json_each(?))
   OR asset_id IN (SELECT value FROM json_each(?))
ORDER BY question_id, sort_order, asset_id
"""


# Project known fields only. Older rehearsals omit the optional columns.
_COLUMNS = {f.name for f in fields(SourceQuestion)} - {"assets", "shared", "referenced"}
_ASSET_COLUMNS = {f.name for f in fields(Asset)}


def _question(row: sqlite3.Row) -> SourceQuestion:
    data = {k: v for k, v in dict(row).items() if k in _COLUMNS}
    data["stem_md"] = data.get("stem_md") or ""
    ids = ("question_id", "chapter_id", "passage_id", "source_id")
    for key in (*ids, "marks_correct", "marks_wrong"):
        if data.get(key) is not None:
            data[key] = str(data[key])
    return SourceQuestion(**data)


_PRINTED = "SELECT question_id FROM assets WHERE role = 'PRINTED'"
_COUNT = (
    "SELECT count(*) FROM questions WHERE (? IS NULL OR CAST(chapter_id AS TEXT) = ?)"
    " AND (? = 0 OR question_id NOT IN (SELECT question_id FROM assets WHERE role = 'PRINTED'))"
)


def _source_names(db: sqlite3.Connection) -> dict[str, str]:
    """The dataset's source names by id. Small rehearsal files may have no such table."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'sources'").fetchone():
        return {}
    rows = db.execute("SELECT source_id, name FROM sources")
    return {str(row["source_id"]): row["name"] for row in rows if row["name"]}


def question_count(path: Path, chapter: str | None, text_only: bool = False) -> int:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute(_COUNT, (chapter, chapter, int(text_only))).fetchone()
        return int(row[0])


def read_questions(
    path: Path,
    limit: int | None = None,
    only_chapter: str | None = None,
    text_only: bool = False,
) -> Iterator[SourceQuestion]:
    """Limit questions before joining pictures. A passage can refer to another row's asset."""
    if limit is not None and limit < 0:
        raise ValueError("Negative limit")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        # Questions that are only a picture of the page (their text is unreadable) can be left out.
        printed = {r[0] for r in db.execute(_PRINTED)} if text_only else set()
        # Rank passage children before filtering so a rehearsal cannot renumber them.
        selected = (
            row
            for row in db.execute(_QUESTIONS)
            if (
                only_chapter is None
                or (row["chapter_id"] is not None and str(row["chapter_id"]) == only_chapter)
            )
            and row["question_id"] not in printed
        )
        names = _source_names(db)
        for rows in batched(islice(selected, limit), 256, strict=False):
            batch = [_question(row) for row in rows]
            batch = [replace(s, source_name=names.get(s.source_id or "")) for s in batch]
            refs = {s.question_id: s.references() for s in batch}
            ids = {key for keys in refs.values() for key in keys}
            params = json.dumps(list(refs)), json.dumps(sorted(ids))
            owned: dict[str, list[Asset]] = defaultdict(list)
            found: dict[str, Asset] = {}
            for row in db.execute(_ASSETS, params):
                data = {k: v for k, v in dict(row).items() if k in _ASSET_COLUMNS}
                data["asset_id"] = str(data["asset_id"])
                asset = Asset(**data)
                owned[str(row["question_id"])].append(asset)
                found[asset.asset_id] = asset
            for src in batch:
                shared = frozenset(k for k in refs[src.question_id] if k in found)
                yield replace(
                    src,
                    assets=tuple(owned[src.question_id]),
                    shared=shared,
                    referenced=tuple(found[k] for k in sorted(shared)),
                )
