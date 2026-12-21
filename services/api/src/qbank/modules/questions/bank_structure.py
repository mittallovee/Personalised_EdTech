"""Structure of the revision shown in the bank (L-05). Drafts need not be valid."""

from dataclasses import dataclass

from qbank.modules.questions.bank_text import BankText, bank_text
from qbank.modules.questions.blocks import IMAGE, as_dict
from qbank.modules.questions.validate import (
    ASSERTION_REASON,
    MATCHING,
    MULTI_CORRECT,
    MULTIPLE_STATEMENT,
    SCQ,
)

_WITH_OPTIONS = (SCQ, MULTI_CORRECT, ASSERTION_REASON, MULTIPLE_STATEMENT, MATCHING)


@dataclass(frozen=True, slots=True)
class StructureFacts:
    option_count: int | None
    statement_count: int | None
    list_rows: int | None
    list_cols: int | None
    has_picture: bool
    text: BankText

    @property
    def char_count(self) -> int:
        return len(self.text.stem_text)


def _count(value: object) -> int | None:
    return len(value) if isinstance(value, list) else None


def _has_picture(content: object) -> bool:
    # Like image_refs, walk the whole revision, even beyond the search text cap.
    # A draft image block counts even before it has a readable asset id.
    stack = [content]
    seen: set[int] = set()
    while stack:
        value = stack.pop()
        if not isinstance(value, (dict, list)) or id(value) in seen:
            continue
        seen.add(id(value))
        if isinstance(value, dict):
            if value.get("kind") == IMAGE:
                return True
            stack.extend(value.values())
        else:
            stack.extend(value)
    return False


def structure_facts(content: object) -> StructureFacts:
    """Count list slots independently, keeping unknown dimensions distinct from empty lists."""
    obj = as_dict(content) or {}
    kind = obj.get("question_type")
    return StructureFacts(
        option_count=_count(obj.get("options")) if kind in _WITH_OPTIONS else None,
        statement_count=_count(obj.get("statements")) if kind == MULTIPLE_STATEMENT else None,
        list_rows=_count(obj.get("left")) if kind == MATCHING else None,
        list_cols=_count(obj.get("right")) if kind == MATCHING else None,
        has_picture=_has_picture(obj),
        text=bank_text(obj),
    )
