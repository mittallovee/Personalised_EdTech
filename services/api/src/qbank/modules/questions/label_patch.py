"""Changing only some labels of a question's content (D-17, bulk label editing). Pure."""

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from qbank.modules.questions.blocks import as_dict


def patched_content(
    content: dict[str, Any],
    labels: Mapping[str, object],
    *,
    add_concepts: Sequence[str] = (),
) -> dict[str, Any]:
    """``content`` with ``labels`` set in its metadata; the original is not touched.

    A label given as ``None`` is removed; a label not given stays as it is. ``add_concepts`` is
    appended to the other concepts. A concept that becomes the main one leaves the others.
    """
    patched = copy.deepcopy(content)
    meta = dict(as_dict(patched.get("metadata")) or {})
    for field, value in labels.items():
        if value is None:
            meta.pop(field, None)
        else:
            meta[field] = copy.deepcopy(value)
    if add_concepts or "primary_concept_id" in labels:
        others = meta.get("secondary_concept_ids")
        others = list(others) if isinstance(others, list) else []
        others += [concept for concept in add_concepts if concept not in others]
        others = [concept for concept in others if concept != meta.get("primary_concept_id")]
        if others or "secondary_concept_ids" in meta:
            meta["secondary_concept_ids"] = others
    patched["metadata"] = meta
    return patched
