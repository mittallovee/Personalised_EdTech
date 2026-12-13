"""Which files belong together, and what each one is (M9 9f, G-07). Pure rules, no AI call.

The page reading (prompt v2) says what each page is and, if a header shows one, the title or code of
the paper. From that:

- a file's **role** is what most of its pages are: questions (``PAPER``), an answer key (``KEY``),
  solutions (``SOLUTIONS``); a file with several kinds is ``MIXED``; anything else ``OTHER``;
- files are put in one group when they carry the **same paper title** once the words that only say
  what kind of file it is ("Answer Key", "Solutions", "Paper") are taken away.

**Numbers alone never join files**: "question 1" appears in every paper. A file with no title stays
by itself and says why, and a person can always put it where it belongs (the spec: pairing is not a
prerequisite for processing, and a wrong group must be cheap to fix).
"""

import re
import unicodedata
from collections import Counter
from collections.abc import Sequence

ROLES = ("PAPER", "KEY", "SOLUTIONS", "MIXED", "OTHER")
# Words that say what kind of file it is, not which paper: "JEE Main 2024 Shift 1" and
# "JEE Main 2024 Shift 1 - Answer Key" are the same paper.
_KIND_WORDS = frozenset(
    {
        "answer",
        "answers",
        "key",
        "keys",
        "solution",
        "solutions",
        "sol",
        "ans",
        "paper",
        "questions",
    }
)
MOST_KEY = 200


def title_key(title: str | None) -> str | None:
    """The title as a lookup key: lower case, no accents or punctuation, one space between words,
    without the kind-of-file words. None when nothing is left (no title, or only such words)."""
    if not title:
        return None
    folded = unicodedata.normalize("NFKD", title)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch)).lower()
    words = [w for w in re.split(r"[^\w]+", folded) if w and w not in _KIND_WORDS]
    key = " ".join(words)[:MOST_KEY]
    return key or None


def best_title(titles: Sequence[str | None]) -> str | None:
    """The title most pages agree on (by key), in its first spelling; None if no page had one."""
    seen: dict[str, str] = {}
    counts: Counter[str] = Counter()
    for title in titles:
        key = title_key(title)
        if key is None or title is None:
            continue
        seen.setdefault(key, " ".join(title.split()))
        counts[key] += 1
    if not counts:
        return None
    top = max(counts.values())
    first = next(key for key in counts if counts[key] == top)  # ties: the earliest page wins
    return seen[first]


def role_of(kinds: Sequence[str | None]) -> tuple[str, str]:
    """(role, evidence) of a file from the kind of each of its pages (None: a page not read)."""
    count = Counter(kind or "OTHER" for kind in kinds)
    questions, keys, solutions, mixed = (
        count["QUESTIONS"],
        count["ANSWER_KEY"],
        count["SOLUTIONS"],
        count["MIXED"],
    )
    parts = []
    for number, name in (
        (questions, "of questions"),
        (keys, "of an answer key"),
        (solutions, "of solutions"),
        (mixed, "of questions with answers"),
    ):
        if number:
            parts.append(f"{number} page{'s' if number != 1 else ''} {name}")
    evidence = ", ".join(parts) or "no page could be read as questions, a key or solutions"
    kinds_present = sum(1 for number in (questions, keys, solutions, mixed) if number)
    if mixed or kinds_present > 1:
        return "MIXED", evidence
    if questions:
        return "PAPER", evidence
    if keys:
        return "KEY", evidence
    if solutions:
        return "SOLUTIONS", evidence
    return "OTHER", evidence
