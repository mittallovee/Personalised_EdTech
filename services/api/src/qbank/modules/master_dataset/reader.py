"""Read a bounded batch of questions and their pictures from the owner's SQLite file."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from qbank.modules.master_dataset.markdown import IMAGE


@dataclass(frozen=True)
class Asset:
    asset_id: str
    role: str
    alt_text: str | None = None
    file_path: str | None = None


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

    def references(self) -> list[str]:
        fields = [self.stem_md, self.solution_md, self.passage_text]
        options = decoded(self.options_json)
        if isinstance(options, list):
            fields.extend(o.get("text_md") for o in options if isinstance(o, dict))
        return [m[2] for s in fields if isinstance(s, str) for m in IMAGE.finditer(s)]


_QUESTIONS = """
SELECT q.question_id, q.question_type, coalesce(q.stem_md, '') AS stem_md,
       q.correct_answer, q.options_json, q.answer_range, q.solution_md,
       q.passage_id, p.text_md AS passage_text, q.paper_id, q.original_qno,
       q.subject_id, q.class_level, q.difficulty, q.bloom_level, q.est_time_sec,
       q.calc_intensity, q.skills_json, q.concepts_json, q.misconception,
       q.ncert_based, q.exam_relevance, q.tag_source, q.tag_confidence,
       q.duplicate_of, c.status, c.reasons_json
FROM questions q
LEFT JOIN quality c USING (question_id)
LEFT JOIN passages p ON p.passage_id = q.passage_id
ORDER BY q.question_id LIMIT ?
"""
_ASSETS = """
SELECT question_id, asset_id, role, alt_text, file_path FROM assets
WHERE question_id IN (SELECT value FROM json_each(?))
   OR asset_id IN (SELECT value FROM json_each(?))
ORDER BY question_id, sort_order, asset_id
"""


def read_questions(path: Path, limit: int | None = None) -> Iterator[SourceQuestion]:
    """Limit questions before joining pictures. A passage can refer to another row's asset."""
    if limit is not None and limit < 0:
        raise ValueError("Negative limit")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        cursor = db.execute(_QUESTIONS, (-1 if limit is None else limit,))
        while rows := cursor.fetchmany(256):
            batch = [SourceQuestion(**dict(row)) for row in rows]
            refs = {s.question_id: s.references() for s in batch}
            ids = {key for keys in refs.values() for key in keys}
            params = json.dumps(list(refs)), json.dumps(sorted(ids))
            owned: dict[str, list[Asset]] = defaultdict(list)
            found: set[str] = set()
            for owner, key, role, alt, path_text in db.execute(_ASSETS, params):
                owned[owner].append(Asset(key, role, alt, path_text))
                found.add(key)
            for src in batch:
                shared = frozenset(found.intersection(refs[src.question_id]))
                yield replace(src, assets=tuple(owned[src.question_id]), shared=shared)
