"""L-07 dry run. Only bounded codes and counts leave this module."""

from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from qbank.modules.master_dataset.mapping import TYPES, map_question
from qbank.modules.master_dataset.reader import SourceQuestion, read_questions
from qbank.modules.questions.public import Level


def summarize(rows: Iterable[SourceQuestion]) -> dict[str, Any]:
    """Count findings separately from flags. Incomplete drafts can be structurally valid."""
    total = passed = complete = missing = blocked = 0
    types: Counter[str] = Counter()
    rules: Counter[str] = Counter()
    blocking: Counter[str] = Counter()
    notes: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    incomplete: Counter[str] = Counter()
    unconverted: Counter[str] = Counter()
    for src in rows:
        total += 1
        kind = src.question_type
        if kind not in TYPES and kind != "PARA":
            kind = "UNKNOWN"
        types[kind] += 1
        known = src.shared.union(a.asset_id for a in src.assets)
        pictures = {k: str(uuid5(NAMESPACE_URL, k)) for k in known}
        mapped = map_question(src, pictures.get)
        absent = sum(key not in known for key in src.references())
        if absent:
            missing += absent
            mapped.flag("picture_refused")
        rules.update(mapped.rules)
        for name, flag in mapped.flags.items():
            counts = blocking if flag["blocking"] else notes
            counts[name] += 1
        if any(f["blocking"] for f in mapped.flags.values()):
            blocked += 1
        if mapped.flags.keys() & {"shape_unparsed", "text_garbled", "picture_refused"}:
            unconverted[kind] += 1
        failures = [f.code for f in mapped.findings if f.level == Level.ERROR]
        gaps = [f.code for f in mapped.findings if f.level == Level.INCOMPLETE]
        errors.update(failures)
        incomplete.update(gaps)
        if not failures:
            passed += 1
            if not gaps:
                complete += 1
    return {
        "total": total,
        "types": dict(types),
        "rules": dict(rules),
        "blocking": dict(blocking),
        "notes": dict(notes),
        "blocked": blocked,
        "unconverted": dict(unconverted),
        "missing_pictures": missing,
        "validator_passed": passed,
        "complete": complete,
        "errors": dict(errors.most_common(10)),
        "incomplete": dict(incomplete.most_common(10)),
    }


def dry_run(path: Path, limit: int | None = None) -> dict[str, Any]:
    """Read the SQLite source once, without opening the application database."""
    return summarize(read_questions(path, limit))
