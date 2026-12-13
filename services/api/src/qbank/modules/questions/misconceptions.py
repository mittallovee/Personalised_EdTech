"""Misconception tags (Q-05): a wrong option may name the mistake it targets.

``misconception`` is an optional short text on an option. It is never required, so questions written
before it stay as they are; once some wrong options have one, the others are pointed out.
"""

from qbank.modules.questions.blocks import as_dict
from qbank.modules.questions.findings import Findings, at_index, at_key

FIELD = "misconception"
MOST_CHARS = 200


def check_misconceptions(content: dict[str, object], out: Findings) -> None:
    options = content.get("options")
    if not isinstance(options, list):
        return
    answer = as_dict(content.get("answer")) or {}
    chosen = answer.get("option_ids")
    correct = chosen if isinstance(chosen, list) else [answer.get("option_id")]
    tagged = 0
    untagged: list[str] = []  # paths of wrong options that have no tag
    for index, option in enumerate(options):
        obj = as_dict(option)
        if obj is None:
            continue
        where = at_key(at_index("options", index), FIELD)
        value = obj.get(FIELD)
        is_correct = obj.get("id") in correct
        if value is None or (isinstance(value, str) and not value.strip()):
            if not is_correct:
                untagged.append(where)
            continue
        if not isinstance(value, str) or len(value) > MOST_CHARS:
            out.error(
                where,
                "MISCONCEPTION_INVALID",
                f"The mistake an option targets is text of at most {MOST_CHARS} characters.",
            )
        elif is_correct:
            out.warning(
                where,
                "CORRECT_OPTION_HAS_MISCONCEPTION",
                "A correct option should not name a mistake.",
            )
        else:
            tagged += 1
    if tagged and any(c is not None for c in correct):
        for where in untagged:
            out.warning(
                where,
                "MISCONCEPTION_MISSING",
                "The other wrong options name the mistake they target; this one does not.",
            )
