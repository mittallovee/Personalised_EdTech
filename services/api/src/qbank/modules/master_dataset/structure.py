"""L-07. Plan parents before children and count concepts across the entire source."""

import sqlite3
from collections import Counter, defaultdict
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

from qbank.modules.master_dataset.reader import decoded

SUBJECTS = {"PHY": "Physics", "CHE": "Chemistry", "MAT": "Mathematics"}


@dataclass(frozen=True)
class Item:
    kind: str
    source_id: str
    name: str
    parent: str | None = None
    problem: str | None = None

    @property
    def group(self) -> str:
        return self.kind if self.kind in ("CONCEPT", "PASSAGE") else "SYLLABUS_NODE"


def chapter_class(level: object) -> str | None:
    """Match the class names used by the starter syllabuses."""
    value = str(level).strip()
    if value.isascii() and value.isdecimal() and len(value) <= 3 and int(value) > 0:
        return f"Class {int(value)}"
    return None


@dataclass
class Usage:
    names: dict[str, str] = field(default_factory=dict)
    subjects: dict[str, Counter[str]] = field(default_factory=lambda: defaultdict(Counter))
    chapters: Counter[tuple[str, str]] = field(default_factory=Counter)
    invalid: int = 0


def concept_usage(rows: Iterable[tuple[str | None, str | None, str | None]]) -> Usage:
    """One vote per question and normalised keyword, even when repeated in the list."""
    usage = Usage()
    for subject, chapter, raw in rows:
        if not raw:
            continue
        words = decoded(raw)
        if not isinstance(words, list):
            usage.invalid += 1
            continue
        seen: set[str] = set()
        for word in words:
            if not isinstance(word, str) or not word.strip():
                usage.invalid += 1
                continue
            name = " ".join(word.split())
            key = name.casefold()
            if key in seen:
                continue
            seen.add(key)
            usage.names.setdefault(key, name)
            if subject is not None and subject in SUBJECTS:
                usage.subjects[key][subject] += 1
            if chapter:
                usage.chapters[chapter, key] += 1
    return usage


def winner(counts: Counter[str]) -> str | None:
    """Do not invent a placement when the leading counts are equal."""
    top = counts.most_common(2)
    if not top or (len(top) == 2 and top[0][1] == top[1][1]):
        return None
    return top[0][0]


def concepts(usage: Usage, parents: dict[str, str], notes: Counter[str]) -> list[Item]:
    """Choose the discipline first, then the class within that discipline."""
    votes: dict[str, Counter[str]] = defaultdict(Counter)
    for (chapter, key), count in usage.chapters.items():
        if chapter in parents:
            votes[key][parents[chapter]] += count
    items = []
    for key, name in sorted(usage.names.items()):
        subjects = usage.subjects[key]
        subject = winner(subjects)
        if len(subjects) > 1:
            notes["other_subjects"] += len(subjects) - 1
        if not subject:
            reason = "subject_tie" if subjects else "missing_subject"
            items.append(Item("CONCEPT", key, name, problem=reason))
            continue
        choices = Counter(
            {p: n for p, n in votes[key].items() if p.startswith(f"subject:{subject}:")}
        )
        if not choices:
            choices.update({p for p in parents.values() if p.startswith(f"subject:{subject}:")})
        parent = winner(choices)
        reason = "class_tie" if choices else "missing_class"
        items.append(Item("CONCEPT", key, name, parent, None if parent else reason))
    return items


def _name(row: sqlite3.Row, column: str) -> str:
    value = row["name" if "name" in row.keys() else column]  # noqa: SIM118 (a Row tests values, not names)
    return value.strip() if isinstance(value, str) else ""


def read_structure(path: Path) -> tuple[list[Item], Counter[str]]:
    """A limit is applied after voting, so resuming cannot change the winning subject."""
    nodes: dict[str, Item] = {}
    parents: dict[str, str] = {}
    notes: Counter[str] = Counter()
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        db.row_factory = sqlite3.Row
        for row in db.execute("SELECT * FROM chapters ORDER BY chapter_id"):
            chapter = str(row["chapter_id"])
            subject = row["subject_id"]
            label = chapter_class(row["class_level"])
            key = f"chapter:{chapter}"
            name = _name(row, "chapter_name")
            if not label or subject not in SUBJECTS:
                reason = "missing_class" if not label else "unknown_subject"
                nodes[key] = Item("CHAPTER", key, name, problem=reason)
                continue
            root = f"class:{label}"
            parent = f"subject:{subject}:{label}"
            nodes[root] = Item("CLASS", root, label)
            nodes[parent] = Item("SUBJECT", parent, SUBJECTS[subject], root)
            nodes[key] = Item("CHAPTER", key, name, parent)
            parents[chapter] = parent
        for row in db.execute("SELECT * FROM topics ORDER BY topic_id"):
            key = f"topic:{row['topic_id']}"
            parent = f"chapter:{row['chapter_id']}"
            nodes[key] = Item("TOPIC", key, _name(row, "topic_name"), parent)
        rows = db.execute("""
            SELECT subject_id, CAST(chapter_id AS TEXT), concepts_json
            FROM questions ORDER BY question_id
        """)
        usage = concept_usage((s, c, raw) for s, c, raw in rows)
        if usage.invalid:
            notes["invalid_keyword"] = usage.invalid
        items = [*nodes.values(), *concepts(usage, parents, notes)]
        for pid, body in db.execute("SELECT passage_id, text_md FROM passages ORDER BY passage_id"):
            items.append(Item("PASSAGE", str(pid), body if isinstance(body, str) else ""))
    return items, notes
