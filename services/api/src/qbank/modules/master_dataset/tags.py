"""L-07. AI-made tags for dataset questions (topic, concepts, difficulty, Bloom), read from a file.

The file has one JSON object per line: ``source_id`` (the dataset's question id), ``topic`` (a topic
name of the chapter), ``primary`` and ``secondary`` (concept names), ``difficulty`` (1 to 10),
``bloom``, ``confidence`` and optionally ``tagger`` (which AI made the tag). Names are looked up in
the Master's lists; a concept name that is not there yet is created under the question's subject.
Nothing here reads question text.
"""

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

MIN_CONFIDENCE = 0.0


@dataclass(frozen=True)
class Tag:
    topic: str = ""
    primary: str = ""
    secondary: tuple[str, ...] = ()
    difficulty: int | None = None
    bloom: str | None = None
    confidence: float = 0.0
    tagger: str = ""


def _text(value: object) -> str:
    return " ".join(value.split())[:200] if isinstance(value, str) else ""


def read_tags(path: Path) -> dict[str, Tag]:
    """Bad lines are skipped; the last line for a question wins."""
    found: dict[str, Tag] = {}
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict) or not isinstance(row.get("source_id"), str):
                continue
            secondary = row.get("secondary")
            difficulty = row.get("difficulty")
            confidence = row.get("confidence")
            found[row["source_id"]] = Tag(
                topic=_text(row.get("topic")),
                primary=_text(row.get("primary")),
                secondary=tuple(
                    n for n in (_text(s) for s in secondary if isinstance(s, str)) if n
                )[:6]
                if isinstance(secondary, list)
                else (),
                difficulty=difficulty
                if isinstance(difficulty, int)
                and not isinstance(difficulty, bool)
                and 1 <= difficulty <= 10
                else None,
                bloom=row["bloom"] if isinstance(row.get("bloom"), str) else None,
                confidence=float(confidence)
                if isinstance(confidence, int | float) and not isinstance(confidence, bool)
                else 0.0,
                tagger=_text(row.get("tagger"))[:40],
            )
    return found


def topic_index(source: Path) -> dict[tuple[str, str], str]:
    """(chapter id, topic name in lower case) -> the topic's source key ("topic:ID")."""
    index: dict[tuple[str, str], str] = {}
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for topic, chapter, name in db.execute("SELECT topic_id, chapter_id, name FROM topics"):
            if isinstance(name, str):
                index[str(chapter), " ".join(name.split()).casefold()] = f"topic:{topic}"
    return index
