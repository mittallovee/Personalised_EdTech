"""``[[name]]`` placeholders of template questions (Q-08): finding and filling them."""

import re
from collections.abc import Mapping
from typing import Any

from qbank.modules.questions.findings import Findings

_PLACEHOLDER = re.compile(r"\[\[([a-z][a-z0-9_]{0,15})\]\]")


def placeholders(value: object) -> set[str]:
    """Every name used in any text of ``value``."""
    if isinstance(value, str):
        return set(_PLACEHOLDER.findall(value))
    if isinstance(value, dict):
        value = list(value.values())
    if not isinstance(value, list):
        return set()
    return set[str]().union(*(placeholders(part) for part in value))


def fill(value: Any, values: Mapping[str, str]) -> Any:
    """A copy of ``value`` with each placeholder replaced; unknown names are left."""
    if isinstance(value, str):
        return _PLACEHOLDER.sub(lambda m: values.get(m[1], m[0]), value)
    if isinstance(value, list):
        return [fill(part, values) for part in value]
    if isinstance(value, dict):
        return {key: fill(part, values) for key, part in value.items()}
    return value


def check_placeholders(content: dict[str, object], out: Findings) -> None:
    """A template itself is not a finished question: it cannot be sent for review."""
    names = placeholders({k: v for k, v in content.items() if k != "metadata"})
    if names:
        out.incomplete(
            "stem",
            "TEMPLATE_PLACEHOLDER",
            "This is a template: the text still has "
            + ", ".join(f"[[{name}]]" for name in sorted(names))
            + ". Make versions from it instead of sending it.",
        )
