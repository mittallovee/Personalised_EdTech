"""Which extras exist and what each may hold (M14 design note section 5, M14-D4, M14-D5).

An extra is a note on a question kept outside its text. Three kinds of key:

- **registered labels** (below): a fixed list, each with a type and limits, copied with a question;
- **flags** (``flag.<name>``): ``{"blocking": true|false, "note": "..."}``; an open blocking flag
  stops Submit and Publish (finding ``OPEN_BLOCKING_FLAG``, added with the filters);
- **free notes** under ``src.``, ``qc.`` or ``tmp.``: any small JSON value, never copied.

Any other key is refused, so a typo cannot create a label nobody will find. Pure functions: no
database here.
"""

import json
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from qbank.core.errors import ValidationFailed

MAX_KEY = 60
MAX_VALUE_BYTES = 4096
FREE_NAMESPACES = ("src.", "qc.", "tmp.")
FLAG_PREFIX = "flag."
SOURCES = ("PERSON", "LOADER", "AI")
_KEY = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)*$")
_FLAG_NOTE_MAX = 200
_TAG_MAX = 40


class Kind(StrEnum):
    INT = "INT"  # a whole number between ``low`` and ``high``
    ENUM = "ENUM"  # one of ``allowed``
    TEXT = "TEXT"  # text up to ``high`` characters
    TAGS = "TAGS"  # up to ``high`` short tags


@dataclass(frozen=True)
class Label:
    key: str
    kind: Kind
    meaning: str
    low: int = 0
    high: int = 0
    allowed: tuple[str, ...] = ()
    copied: bool = True  # carried to another coaching with the question (M14-D4)


LABELS: dict[str, Label] = {
    label.key: label
    for label in (
        Label("time.est_s", Kind.INT, "Estimated seconds to solve", low=10, high=3600),
        Label("calc.use", Kind.ENUM, "Calculator intensity", allowed=("LOW", "MEDIUM", "HIGH")),
        Label("skills", Kind.TAGS, "What the question trains", high=5),
        Label("misconception", Kind.TEXT, "The wrong idea this question exposes", high=500),
        Label(
            "ncert.based", Kind.ENUM, "Taken from the textbook", allowed=("YES", "NO", "UNKNOWN")
        ),
        Label(
            "exam.level",
            Kind.ENUM,
            "The exam it is pitched at",
            allowed=("MAIN", "ADVANCED", "BOTH", "NEET", "OTHER"),
        ),
        Label(
            "answer.basis",
            Kind.ENUM,
            "Why we believe the answer",
            allowed=("SOURCE_KEY", "HUMAN_CHECKED", "AI_SOLVED", "UNKNOWN"),
        ),
        Label("steps.typical", Kind.INT, "Number of steps in the solution", low=1, high=30),
        Label("syllabus.year", Kind.TEXT, "The syllabus version it belongs to", high=20),
    )
}


def _bad_key(message: str, code: str) -> ValidationFailed:
    return ValidationFailed(message, code=code)


def check_key(key: str) -> None:
    """Refuse a key that is malformed or in no known place."""
    if len(key) > MAX_KEY or not _KEY.match(key):
        raise _bad_key(
            "A key is lower-case letters, digits and underscores in parts joined by dots,"
            f" at most {MAX_KEY} characters.",
            "EXTRA_KEY_INVALID",
        )
    if key in LABELS:
        return
    if key.startswith(FLAG_PREFIX) and len(key) > len(FLAG_PREFIX):
        return
    if key.startswith(FREE_NAMESPACES) and key.split(".", 1)[1]:
        return
    raise _bad_key(
        "Unknown key. Use a registered label, flag.<name>, or a note under src., qc. or tmp.",
        "EXTRA_KEY_UNKNOWN",
    )


def _bad_value(key: str, why: str) -> ValidationFailed:
    return ValidationFailed(
        f"The value of {key} is not allowed: {why}.", code="EXTRA_VALUE_INVALID"
    )


def _check_label(label: Label, value: Any) -> Any:
    key = label.key
    if label.kind is Kind.INT:
        if isinstance(value, bool) or not isinstance(value, int):
            raise _bad_value(key, "a whole number is needed")
        if not label.low <= value <= label.high:
            raise _bad_value(key, f"between {label.low} and {label.high}")
        return value
    if label.kind is Kind.ENUM:
        if value not in label.allowed:
            raise _bad_value(key, "one of " + ", ".join(label.allowed))
        return value
    if label.kind is Kind.TEXT:
        if not isinstance(value, str) or not value.strip() or len(value) > label.high:
            raise _bad_value(key, f"text of 1 to {label.high} characters")
        return value.strip()
    if not isinstance(value, list) or not 1 <= len(value) <= label.high:
        raise _bad_value(key, f"1 to {label.high} tags")
    tags = [t.strip().lower() if isinstance(t, str) else "" for t in value]
    if any(not t or len(t) > _TAG_MAX for t in tags):
        raise _bad_value(key, f"tags are text of 1 to {_TAG_MAX} characters")
    return sorted(set(tags))


def _check_flag(key: str, value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - {"blocking", "note"}:
        raise _bad_value(key, 'use {"blocking": true or false, "note": "optional text"}')
    blocking = value.get("blocking")
    note = value.get("note", "")
    if not isinstance(blocking, bool):
        raise _bad_value(key, '"blocking" must be true or false')
    if not isinstance(note, str) or len(note) > _FLAG_NOTE_MAX:
        raise _bad_value(key, f'"note" is text up to {_FLAG_NOTE_MAX} characters')
    return {"blocking": blocking, "note": note.strip()}


def check_value(key: str, value: Any) -> Any:
    """The value to store for ``key`` (cleaned), or a ``ValidationFailed``. ``check_key`` first."""
    if value is None:
        raise _bad_value(key, "use delete to remove a note")
    if key in LABELS:
        return _check_label(LABELS[key], value)
    if key.startswith(FLAG_PREFIX):
        return _check_flag(key, value)
    try:
        size = len(json.dumps(value, ensure_ascii=False).encode())
    except TypeError, ValueError:
        raise _bad_value(key, "it is not JSON") from None
    if size > MAX_VALUE_BYTES:
        raise ValidationFailed(
            f"The value of {key} is over {MAX_VALUE_BYTES} bytes.", code="EXTRA_VALUE_TOO_LARGE"
        )
    return value


def is_copied(key: str) -> bool:
    """Registered labels travel with a copied question; flags and free notes never do."""
    label = LABELS.get(key)
    return label is not None and label.copied
