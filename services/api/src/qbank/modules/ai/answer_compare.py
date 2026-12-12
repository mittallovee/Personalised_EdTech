"""Does a model's answer agree with the stored key? (Q-01). Pure; anything unreadable disagrees,
so a doubt goes to a person."""

from decimal import Decimal, InvalidOperation
from typing import Any


def _number(value: object) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        found = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    return found if found.is_finite() else None


def _range(answer: dict[str, Any]) -> tuple[Decimal, Decimal] | None:
    if answer.get("mode") == "range":
        low, high = _number(answer.get("lower")), _number(answer.get("upper"))
    else:
        low = high = _number(answer.get("value"))
    return (low, high) if low is not None and high is not None else None


def answers_agree(question_type: str, key: object, answer: object) -> bool:
    if not isinstance(key, dict) or not isinstance(answer, dict):
        return False
    if question_type == "MULTI_CORRECT":
        stored, given = key.get("option_ids"), answer.get("option_ids")
        if not isinstance(stored, list) or not isinstance(given, list) or not stored:
            return False
        return set(map(str, stored)) == set(map(str, given))
    if question_type == "NUMERICAL":
        stored_range, given_range = _range(key), _range(answer)
        if stored_range is None or given_range is None:
            return False
        # The whole of the model's answer must lie in what the key accepts.
        return stored_range[0] <= given_range[0] and given_range[1] <= stored_range[1]
    if question_type in ("INTEGER", "SINGLE_DIGIT"):
        stored_value = _number(key.get("value"))
        return stored_value is not None and stored_value == _number(answer.get("value"))
    return bool(key.get("option_id")) and key.get("option_id") == answer.get("option_id")
