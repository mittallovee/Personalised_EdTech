"""Free checks for mistakes that are certain or likely from the content alone (Q-03).

They run with every other validator, on each save and read, so a person sees them at once and
before paying for an AI run. An ``error`` is used only where no correct question can look like
that; anything that depends on wording is a ``warning``. Nothing here raises on bad input.
"""

import json
import re
from decimal import Decimal

from qbank.modules.questions.blocks import as_dict, has_content
from qbank.modules.questions.findings import Findings, at_index, at_key

_SPACES = re.compile(r"\s+")
_PLAIN_NUMBER = re.compile(r"-?\d{1,15}(\.\d{1,15})?")
# "answer is (C)", "correct option: B". English only, and only a capital letter A to D.
_NAMED_ANSWER = re.compile(
    r"(?i:correct\s+(?:option|answer)\s+is|answer\s+is|answer\s*[:=])\s*[(\[]?([A-D])(?![A-Za-z0-9])"
)


def _key(value: object) -> str:
    """Content reduced to what a reader sees, so spacing alone does not make two things differ.

    Letter case is kept: ``m`` and ``M`` are different quantities.
    """
    if isinstance(value, dict):
        if value.get("kind") == "equation":
            return "equation:" + _SPACES.sub("", str(value.get("source", "")))
        return json.dumps({str(k): _key(v) for k, v in value.items()}, sort_keys=True)
    if isinstance(value, list):
        return json.dumps([_key(item) for item in value])
    if isinstance(value, str):
        return _SPACES.sub(" ", value).strip()
    return json.dumps(value)


def _entries(content: dict[str, object], field: str) -> list[tuple[int, dict[str, object]]]:
    value = content.get(field)
    if not isinstance(value, list):
        return []
    return [(i, obj) for i, item in enumerate(value[:20]) if (obj := as_dict(item)) is not None]


def _plain_number(blocks: object) -> Decimal | None:
    """The number an option holds, if it holds nothing but one number."""
    if not isinstance(blocks, list) or len(blocks) != 1:
        return None
    block = as_dict(blocks[0])
    if block is None:
        return None
    text = block.get("text") if block.get("kind") == "paragraph" else block.get("source")
    if not isinstance(text, str):
        return None
    text = text.strip().removeprefix("\\(").removesuffix("\\)").strip()
    return Decimal(text) if _PLAIN_NUMBER.fullmatch(text) else None


def _check_same_content(content: dict[str, object], out: Findings) -> None:
    seen: dict[str, str] = {}
    numbers: dict[Decimal, str] = {}
    for index, option in _entries(content, "options"):
        name = str(option.get("id", index + 1))
        where = at_index("options", index)
        blocks = option.get("content")
        if isinstance(blocks, list) and has_content(blocks):
            key = _key(blocks)
            if key in seen:
                out.error(
                    at_key(where, "content"),
                    "OPTIONS_IDENTICAL",
                    f"Option {name} says the same as option {seen[key]}.",
                )
                continue
            seen[key] = name
            number = _plain_number(blocks)
            if number is not None:
                if number in numbers:
                    out.warning(
                        at_key(where, "content"),
                        "OPTIONS_SAME_VALUE",
                        f"Option {name} is the same number as option {numbers[number]}.",
                    )
                numbers.setdefault(number, name)
        mapping = as_dict(option.get("mapping"))
        if mapping:
            key = _key(
                {k: sorted(map(str, v)) if isinstance(v, list) else v for k, v in mapping.items()}
            )
            if key in seen:
                out.error(
                    at_key(where, "mapping"),
                    "MAPPING_IDENTICAL",
                    f"Option {name} matches the same way as option {seen[key]}.",
                )
            seen.setdefault(key, name)


def _check_same_entries(content: dict[str, object], field: str, out: Findings) -> None:
    seen: set[str] = set()
    for index, item in _entries(content, field):
        blocks = item.get("content")
        if not (isinstance(blocks, list) and has_content(blocks)):
            continue
        key = _key(blocks)
        if key in seen:
            out.warning(
                at_key(at_index(field, index), "content"),
                "ITEMS_IDENTICAL",
                "This entry says the same as another one in the list.",
            )
        seen.add(key)


def _check_solution_names_the_key(content: dict[str, object], out: Findings) -> None:
    answer = as_dict(content.get("answer"))
    chosen = answer.get("option_id") if answer is not None else None
    solution = content.get("solution")
    if not isinstance(chosen, str) or not isinstance(solution, list):
        return
    ids = {option.get("id") for _, option in _entries(content, "options")}
    text = " ".join(
        str(block.get("text", "")) for item in solution if (block := as_dict(item)) is not None
    )
    named = _NAMED_ANSWER.findall(text)
    if named and named[-1] in ids and named[-1] != chosen:
        out.warning(
            "answer.option_id",
            "SOLUTION_NAMES_OTHER_OPTION",
            f"The solution says the answer is {named[-1]}, but the key is {chosen}.",
        )


def check_rules(content: dict[str, object], out: Findings) -> None:
    _check_same_content(content, out)
    for field in ("statements", "left", "right"):
        _check_same_entries(content, field, out)
    _check_solution_names_the_key(content, out)
