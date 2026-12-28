"""Filters on extras, for the question list and for deleting one key from many questions
(M14 design note section 5, L-02).

Four kinds, all of which must hold (they are combined with AND):
``extra=key:value`` (the extra equals the text, or is a list holding it), ``has_extra=key``,
``flag=name`` (the flag is set, open or not) and ``no_flag=name`` (it is not set). Every key goes
through the registry first, so a typo is a 422 rather than an empty result.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, and_, exists, func, literal_column, not_, or_, select
from sqlalchemy.orm import aliased

from qbank.core.errors import ValidationFailed
from qbank.modules.questions.extras_registry import FLAG_PREFIX, check_key
from qbank.modules.questions.models import QuestionExtra, QuestionMaster


@dataclass(frozen=True)
class ExtraFilter:
    equals: tuple[tuple[str, str], ...] = ()
    has: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()
    no_flags: tuple[str, ...] = ()

    def is_empty(self) -> bool:
        return not (self.equals or self.has or self.flags or self.no_flags)


def parse(
    extra: list[str] | None = None,
    has_extra: list[str] | None = None,
    flag: list[str] | None = None,
    no_flag: list[str] | None = None,
) -> ExtraFilter:
    """Build a filter from the query parameters, refusing a malformed or unknown key."""
    equals: list[tuple[str, str]] = []
    for item in extra or []:
        key, sep, value = item.partition(":")
        if not sep or not value or "\x00" in value:
            raise ValidationFailed(
                "Write extra=key:value, for example extra=calc.use:HIGH.",
                code="EXTRA_FILTER_INVALID",
            )
        check_key(key)
        equals.append((key, value))
    for key in has_extra or []:
        check_key(key)
    for name in [*(flag or []), *(no_flag or [])]:
        check_key(FLAG_PREFIX + name)
    return ExtraFilter(
        tuple(equals), tuple(has_extra or ()), tuple(flag or ()), tuple(no_flag or ())
    )


def _has_key(
    key: str,
    more: Callable[[Any], ColumnElement[bool]] | None = None,
    *,
    org: Any = QuestionMaster.organization_id,
    master: Any = QuestionMaster.id,
) -> ColumnElement[bool]:
    """The question has an extra with this key (and ``more`` holds of it). The extras table is
    aliased so the check still works when the outer query also reads ``question_extras``.
    ``org`` and ``master`` are the outer query's columns for the coaching and the question."""
    x = aliased(QuestionExtra)
    conditions_ = [
        x.organization_id == org,
        x.master_id == master,
        x.key == key,
    ]
    if more is not None:
        conditions_.append(more(x))
    return exists(select(1).where(*conditions_))


def _equals(value: str) -> Callable[[Any], ColumnElement[bool]]:
    def check(x: Any) -> ColumnElement[bool]:
        as_text: ColumnElement[str] = x.value.op("#>>")(literal_column("'{}'"))
        is_plain = func.jsonb_typeof(x.value).in_(("string", "number", "boolean"))
        in_list = and_(func.jsonb_typeof(x.value) == "array", x.value.has_key(value))
        return or_(and_(is_plain, as_text == value), in_list)

    return check


def conditions(
    filter_: ExtraFilter,
    *,
    org: Any = QuestionMaster.organization_id,
    master: Any = QuestionMaster.id,
) -> list[ColumnElement[bool]]:
    """The ``WHERE`` parts that say a question matches the filter, on ``question_masters`` or, with
    ``org`` and ``master``, on any query with those two columns (the bank's index)."""
    on = {"org": org, "master": master}
    parts: list[ColumnElement[bool]] = [_has_key(k, _equals(v), **on) for k, v in filter_.equals]
    parts.extend(_has_key(key, **on) for key in filter_.has)
    parts.extend(_has_key(FLAG_PREFIX + name, **on) for name in filter_.flags)
    parts.extend(not_(_has_key(FLAG_PREFIX + name, **on)) for name in filter_.no_flags)
    return parts


# The names other modules use (through ``questions.public``).
extras_conditions = conditions
parse_extras_filter = parse
