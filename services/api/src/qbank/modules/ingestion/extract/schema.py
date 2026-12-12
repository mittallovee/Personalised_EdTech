"""What the model must answer with for one page, and how it becomes question content (G-04).

The schema is locked in code (an edit to the prompt can never loosen it). Everything the model says
is untrusted: it is checked here for shape and size, converted into the same content the question
editor writes, and then checked by the same validators as a person's save. A printed answer that is
written with more precision than the answer rules allow is **flagged, never rounded**.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from qbank.modules.questions.public import QUESTION_TYPES, Finding, Level, validate_content

MOST_QUESTIONS_PER_PAGE = 40
MOST_KEY_ENTRIES_PER_PAGE = 200  # an answer key is dense: a page can list a whole paper
PAGE_KINDS = ("QUESTIONS", "ANSWER_KEY", "SOLUTIONS", "MIXED", "OTHER")
MOST_NUMBER = 12
MOST_SECTION = 40
MOST_TEXT = 6000
OPTION_IDS = ("A", "B", "C", "D")
_OPTION_KINDS = ("SCQ", "MULTI_CORRECT", "MATCHING", "ASSERTION_REASON", "MULTIPLE_STATEMENT")
TYPES = (
    "SCQ",
    "MULTI_CORRECT",
    "INTEGER",
    "SINGLE_DIGIT",
    "NUMERICAL",
    "MATCHING",
    "ASSERTION_REASON",
    "MULTIPLE_STATEMENT",
)
_BOX = {
    "type": ["object", "null"],
    "additionalProperties": False,
    "required": ["x", "y", "w", "h"],
    "properties": {k: {"type": "number", "minimum": 0, "maximum": 1} for k in "xywh"},
}
_TEXT = {"type": "string", "maxLength": MOST_TEXT}
_OPT_TEXT = {"type": ["string", "null"], "maxLength": MOST_TEXT}
_LIST = {"type": "array", "maxItems": 12, "items": _TEXT}


def schema() -> dict[str, Any]:
    question = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "question_type",
            "language",
            "stem",
            "options",
            "statements",
            "assertion",
            "reason",
            "left",
            "right",
            "matching_options",
            "answer_text",
            "solution",
            "region",
            "confidence",
            "handwritten",
            "notes",
            "number",
            "section",
        ],
        "properties": {
            "question_type": {"type": "string", "enum": list(TYPES)},
            "language": {"type": "string", "pattern": "^[a-z]{2,3}$"},
            "stem": _TEXT,
            "options": _LIST,
            "statements": _LIST,
            "assertion": _OPT_TEXT,
            "reason": _OPT_TEXT,
            "left": _LIST,
            "right": _LIST,
            "matching_options": {
                "type": "array",
                "maxItems": 4,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["id", "pairs"],
                    "properties": {
                        "id": {"type": "string", "enum": list(OPTION_IDS)},
                        "pairs": {
                            "type": "array",
                            "maxItems": 12,
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["left", "right"],
                                "properties": {
                                    "left": {"type": "integer", "minimum": 1, "maximum": 12},
                                    "right": {
                                        "type": "array",
                                        "maxItems": 12,
                                        "items": {"type": "integer", "minimum": 1, "maximum": 12},
                                    },
                                },
                            },
                        },
                    },
                },
            },
            "answer_text": {"type": ["string", "null"], "maxLength": 200},
            "solution": _OPT_TEXT,
            "region": _BOX,
            "confidence": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
            "handwritten": {"type": "boolean"},
            "notes": {"type": ["string", "null"], "maxLength": 500},
            "number": {"type": ["string", "null"], "maxLength": MOST_NUMBER},
            "section": {"type": ["string", "null"], "maxLength": MOST_SECTION},
        },
    }
    key_entry = {
        "type": "object",
        "additionalProperties": False,
        "required": ["number", "section", "answer_text", "solution", "confidence"],
        "properties": {
            "number": {"type": "string", "maxLength": MOST_NUMBER},
            "section": {"type": ["string", "null"], "maxLength": MOST_SECTION},
            "answer_text": {"type": ["string", "null"], "maxLength": 200},
            "solution": _OPT_TEXT,
            "confidence": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
        },
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "page_kind",
            "paper_title",
            "questions",
            "key_entries",
            "unreadable",
            "no_questions",
        ],
        "properties": {
            "page_kind": {"type": "string", "enum": list(PAGE_KINDS)},
            "paper_title": {"type": ["string", "null"], "maxLength": 200},
            "questions": {"type": "array", "maxItems": MOST_QUESTIONS_PER_PAGE, "items": question},
            "key_entries": {
                "type": "array",
                "maxItems": MOST_KEY_ENTRIES_PER_PAGE,
                "items": key_entry,
            },
            "unreadable": {
                "type": "array",
                "maxItems": 20,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["reason", "region"],
                    "properties": {"reason": {"type": "string", "maxLength": 300}, "region": _BOX},
                },
            },
            "no_questions": {"type": "boolean"},
        },
    }


class BadPage(Exception):
    """The model's answer for a page is not usable at all (not the shape asked for)."""


@dataclass(frozen=True, slots=True)
class Candidate:
    ordinal: int
    region: dict[str, float] | None
    raw: dict[str, Any]
    content: dict[str, Any]
    findings: list[dict[str, str]]
    confidence: str
    warnings: list[str] = field(default_factory=list)
    printed_number: str | None = None  # as the page prints it ("12", "Q.12", "12."); text
    section: str | None = None


@dataclass(frozen=True, slots=True)
class KeyEntry:
    """One line of an answer-key or solutions page, as read. Evidence only: never written into a
    question; matching it to a candidate is a later, separate step (M9 9g)."""

    ordinal: int
    number: str
    section: str | None
    answer_text: str | None
    solution_text: str | None
    confidence: str


@dataclass(frozen=True, slots=True)
class PageReading:
    candidates: list[Candidate]
    unreadable: list[dict[str, Any]]
    no_questions: bool
    page_kind: str = "QUESTIONS"
    paper_title: str | None = None
    entries: list[KeyEntry] = field(default_factory=list)


def _blocks(text: str | None) -> list[dict[str, str]]:
    """Paragraphs of plain text: a blank line starts a new one. Maths stays as the model wrote it
    between ``\\(`` and ``\\)``; a mistake in it is a finding, not something guessed at here."""
    parts = [part.strip() for part in re.split(r"\n\s*\n", text or "") if part.strip()]
    return [{"kind": "paragraph", "text": part} for part in parts] or [
        {"kind": "paragraph", "text": ""}
    ]


def text_blocks(text: str | None) -> list[dict[str, str]]:
    """Paragraphs of plain text as question content blocks (for a solution read from a key)."""
    return _blocks(text)


def _letters(text: str) -> list[str]:
    found = re.findall(r"\b([A-D])\b", text.upper())
    return list(dict.fromkeys(found))


def _two_places(raw: str) -> str | None:
    """A decimal exactly as printed with two places, or None if it needs more (never rounded)."""
    try:
        value = Decimal(raw.strip().replace(",", "."))
    except InvalidOperation:
        return None
    if value.as_tuple().exponent < -2:  # type: ignore[operator]
        return None
    return format(value.quantize(Decimal("0.01")), "f")


def _answer(kind: str, text: str | None, warnings: list[str]) -> dict[str, Any] | None:
    if text is None or not text.strip():
        return None
    printed = text.strip()
    if kind in ("SCQ", "MATCHING", "ASSERTION_REASON", "MULTIPLE_STATEMENT"):
        letters = _letters(printed)
        if len(letters) == 1:
            return {"option_id": letters[0]}
    elif kind == "MULTI_CORRECT":
        letters = _letters(printed)
        if letters:
            return {"option_ids": letters}
    elif kind in ("INTEGER", "SINGLE_DIGIT"):
        if re.fullmatch(r"-?\d{1,6}", printed):
            return {"value": int(printed)}
    elif kind == "NUMERICAL":
        pieces = re.split(r"\s*(?:to|\u2013|\u2014|-(?=\s))\s*", printed)
        if len(pieces) == 2:
            lower, upper = _two_places(pieces[0]), _two_places(pieces[1])
            if lower is not None and upper is not None:
                return {"mode": "range", "lower": lower, "upper": upper}
        elif len(pieces) == 1:
            exact = _two_places(printed)
            if exact is not None:
                return {"mode": "exact", "value": exact}
        if re.search(r"\d\.\d{3,}", printed):
            warnings.append("OVERPRECISE_ANSWER")  # more places than allowed: shown, never rounded
            return None
    warnings.append("ANSWER_NOT_READ")
    return None


def answer_from_text(
    kind: str, text: str | None, *, digits_are_options: bool = False
) -> tuple[dict[str, Any] | None, list[str]]:
    """An answer as printed (on a page or in a key) as the answer the editor stores, with the
    warnings the reading gives. ``digits_are_options``: for an answer key, where "1" to "4" often
    mean the options A to D, so "2" or "(2)" is option B (only for questions with options)."""
    printed = text
    if digits_are_options and text is not None and kind in _OPTION_KINDS:
        cleaned = text.strip()
        if re.fullmatch(r"\(?[1-4]\)?", cleaned):
            printed = OPTION_IDS[int(cleaned.strip("()")) - 1]
        elif kind == "MULTI_CORRECT" and re.fullmatch(r"[1-4](\s*[,;&]?\s*[1-4])*", cleaned):
            printed = ", ".join(OPTION_IDS[int(d) - 1] for d in re.findall(r"[1-4]", cleaned))
    warnings: list[str] = []
    return _answer(kind, printed, warnings), warnings


def _items(texts: list[str], prefix: str) -> list[dict[str, Any]]:
    return [{"id": f"{prefix}{n}", "content": _blocks(t)} for n, t in enumerate(texts, start=1)]


def to_content(item: dict[str, Any], warnings: list[str]) -> dict[str, Any]:
    """One model-read question as the content the editor stores (labels are left for tagging)."""
    kind = item["question_type"]
    content: dict[str, Any] = {
        "schema_version": 1,
        "question_type": kind,
        "language": item["language"],
        "stem": _blocks(item["stem"]),
    }
    if kind in ("SCQ", "MULTI_CORRECT", "ASSERTION_REASON", "MULTIPLE_STATEMENT"):
        content["options"] = [
            {"id": OPTION_IDS[n], "content": _blocks(t)}
            for n, t in enumerate(item["options"][: len(OPTION_IDS)])
        ]
    if kind == "ASSERTION_REASON":
        content["assertion"] = _blocks(item["assertion"])
        content["reason"] = _blocks(item["reason"])
    if kind == "MULTIPLE_STATEMENT":
        content["statements"] = _items(item["statements"], "S")
    if kind == "MATCHING":
        content["left"] = _items(item["left"], "L")
        content["right"] = _items(item["right"], "R")
        content["options"] = [
            {
                "id": option["id"],
                "mapping": {
                    f"L{p['left']}": [f"R{r}" for r in p["right"]] for p in option["pairs"]
                },
            }
            for option in item["matching_options"]
        ]
    answer = _answer(kind, item["answer_text"], warnings)
    if answer is not None:
        content["answer"] = answer
    if item["solution"]:
        content["solution"] = _blocks(item["solution"])
    return content


def _short(value: Any, most: int) -> str | None:
    """A short label (a number, a section, a title) with its spaces tidied, cut to ``most``
    characters; None when there is nothing."""
    if not isinstance(value, str):
        return None
    cleaned = " ".join(value.split())[:most]
    return cleaned or None


def _entries(raw: Any, unreadable: list[dict[str, Any]]) -> list[KeyEntry]:
    """The key and solution lines of a page. A line with no number cannot be matched to anything, so
    it is not kept as an entry, but it is **not silently lost**: it is reported as unreadable."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MOST_KEY_ENTRIES_PER_PAGE:
        raise BadPage("key_entries")
    out: list[KeyEntry] = []
    for item in raw:
        if not isinstance(item, dict):
            raise BadPage("key_entry")
        number = _short(item.get("number"), MOST_NUMBER)
        answer = _short(item.get("answer_text"), 200)
        solution = item.get("solution")
        solution = (
            solution.strip()[:MOST_TEXT] if isinstance(solution, str) and solution.strip() else None
        )
        if number is None:
            if answer or solution:
                unreadable.append(
                    {
                        "reason": "A line of the answer key or solutions had no question number.",
                        "region": None,
                    }
                )
            continue
        confidence = item.get("confidence")
        out.append(
            KeyEntry(
                ordinal=len(out) + 1,
                number=number,
                section=_short(item.get("section"), MOST_SECTION),
                answer_text=answer,
                solution_text=solution,
                confidence=confidence if confidence in ("HIGH", "MEDIUM", "LOW") else "LOW",
            )
        )
    return out


def read_page(data: dict[str, Any]) -> PageReading:
    """The model's answer for one page as candidates. Raises ``BadPage`` for an answer that is not
    the shape asked for at all (the schema makes that rare); a single odd question is kept with its
    findings rather than dropped, so a person decides."""
    questions = data.get("questions")
    if not isinstance(questions, list) or len(questions) > MOST_QUESTIONS_PER_PAGE:
        raise BadPage("questions")
    out: list[Candidate] = []
    for ordinal, item in enumerate(questions, start=1):
        if not isinstance(item, dict) or item.get("question_type") not in QUESTION_TYPES:
            raise BadPage("question")
        warnings: list[str] = []
        if item.get("handwritten") is True:
            warnings.append("HANDWRITTEN")
        if item.get("confidence") == "LOW":
            warnings.append("LOW_CONFIDENCE")
        content = to_content(item, warnings)
        findings = [
            {"path": f.path, "code": f.code, "level": f.level.value, "message": f.message}
            for f in validate_content(content)
            if f.level in (Level.ERROR, Level.INCOMPLETE, Level.WARNING)
        ]
        region = item.get("region")
        out.append(
            Candidate(
                ordinal=ordinal,
                region=region if isinstance(region, dict) else None,
                raw=item,
                content=content,
                findings=findings,
                confidence=str(item.get("confidence", "LOW")),
                warnings=warnings,
                printed_number=_short(item.get("number"), MOST_NUMBER),
                section=_short(item.get("section"), MOST_SECTION),
            )
        )
    unreadable = [u for u in data.get("unreadable") or [] if isinstance(u, dict)]
    entries = _entries(data.get("key_entries"), unreadable)
    # Answers shaped like the first version of the format carry none of the new fields: a page
    # that listed questions was a page of questions, any other was nothing we can say more about.
    page_kind = data.get("page_kind")
    if page_kind is None:
        page_kind = "QUESTIONS" if out else "OTHER"
    if page_kind not in PAGE_KINDS:
        raise BadPage("page_kind")
    return PageReading(
        out,
        unreadable,
        bool(data.get("no_questions")),
        page_kind=page_kind,
        paper_title=_short(data.get("paper_title"), 200),
        entries=entries,
    )


__all__ = [
    "BadPage",
    "Candidate",
    "Finding",
    "KeyEntry",
    "PageReading",
    "answer_from_text",
    "read_page",
    "schema",
    "text_blocks",
    "to_content",
]
