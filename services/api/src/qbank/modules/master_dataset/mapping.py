"""L-07, M14 section 6. Keep bad keys visible and let the question rules judge them."""

import json
import re
from dataclasses import dataclass, field
from typing import Any

from qbank.core.errors import ValidationFailed
from qbank.modules.master_dataset.markdown import GENERIC_ALT, Blocks, Resolver, convert
from qbank.modules.master_dataset.reader import SourceQuestion, decoded
from qbank.modules.questions.public import Finding, Level, check_key, check_value, validate_content

TYPES = {
    "SCQ": "SCQ",
    "MCQ": "MULTI_CORRECT",
    "INT": "INTEGER",
    "NUM": "NUMERICAL",
    "MM": "MATCHING",
    "STMT": "MULTIPLE_STATEMENT",
    "AR": "ASSERTION_REASON",
}
# The dataset numbers options 1 to 4 or letters them A to D (either case); the app uses A to D.
_LABELS = {
    **{str(i): "ABCD"[i - 1] for i in range(1, 5)},
    **{c: c for c in "ABCD"},
    **{c.lower(): c for c in "ABCD"},
}
_BLOCKING = {
    "no_answer",
    "options_issue",
    "answer_out_of_limits",
    "text_garbled",
    "passage_unlinked",
    "shape_unparsed",
    "picture_refused",
}


@dataclass
class Mapped:
    content: dict[str, Any]
    flags: dict[str, dict[str, Any]] = field(default_factory=dict)
    extras: dict[str, Any] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    rules: set[str] = field(default_factory=set)

    def flag(self, name: str, note: str = "") -> None:
        key = "flag." + name
        check_key(key)
        if len(note) > 200:
            note = note[:188] + " [truncated]"
        value = {"blocking": name in _BLOCKING, "note": note}
        self.flags.setdefault(name, check_value(key, value))

    def put(self, key: str, value: Any) -> None:
        if value is None or value == "":
            return
        check_key(key)
        try:
            if key.startswith("src.") or key == "misconception":
                text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                limit = 500 if key == "misconception" else len(text)
                if len(text) > limit or len(json.dumps(value, ensure_ascii=False).encode()) >= 4096:
                    self.rules.add("extra_truncated")
                    text = text[: limit - 12]
                    while len(json.dumps(text, ensure_ascii=False).encode()) > 4070:
                        text = text[: len(text) * 3 // 4]
                    value = text + " [truncated]"
            self.extras[key] = check_value(key, value)
        except ValidationFailed, ValueError, RecursionError:
            self.flag("shape_unparsed", "Invalid extra " + key)


def _extras(s: SourceQuestion, m: Mapped) -> None:
    m.flag("tags_unreviewed")
    if not s.subject_id:
        m.flag("no_subject")
    if s.class_level is None:
        m.flag("no_class")
    if s.duplicate_of:
        m.flag("possible_duplicate")
    if s.status == "HELD":
        m.flag("held_by_checker", s.reasons_json or "")
    if s.passage_id:
        m.put("src.passage_id", s.passage_id)
        m.rules.add("passage_child")
        if s.passage_text is None:
            m.flag("passage_unlinked")
    elif s.question_type == "PARA":
        m.flag("passage_unlinked")
    m.put("src.id", s.question_id)
    m.put("src.paper", s.paper_id)
    m.put("src.name", s.source_name)
    m.put("src.original_qno", s.original_qno)
    m.put("src.tag_source", s.tag_source)
    m.put("src.tag_confidence", s.tag_confidence)
    concepts = decoded(s.concepts_json)
    m.put("src.concepts", s.concepts_json if concepts is None else concepts)
    m.put("time.est_s", s.est_time_sec)
    m.put("calc.use", s.calc_intensity)
    m.put("misconception", s.misconception)
    if s.skills_json:
        skills = decoded(s.skills_json)
        if skills != []:
            m.put("skills", skills or s.skills_json)
    if s.ncert_based is not None:
        m.put("ncert.based", {0: "NO", 1: "YES"}.get(s.ncert_based, "INVALID"))
    m.put("exam.level", "ADVANCED" if s.exam_relevance == "ADV" else s.exam_relevance)


def _decimal(text: str) -> str:
    if not re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return text
    whole, _, fraction = text.partition(".")
    return whole + "." + fraction.ljust(2, "0")


def _answer(kind: str, key: str, interval: str, m: Mapped) -> None:
    if not key and (not interval or kind != "NUMERICAL"):
        m.flag("no_answer")
        return
    m.put("answer.basis", "SOURCE_KEY")
    if interval and kind != "NUMERICAL":
        m.flag("answer_out_of_limits")
    if kind == "INTEGER":
        value = int(key) if re.fullmatch(r"-?\d{1,30}", key) else key
        m.content["answer"] = {"value": value}
    elif kind == "NUMERICAL":
        if interval:
            if key and re.fullmatch(r"-?\d+\.\d{3,}", key):
                m.flag("answer_out_of_limits", "Source key " + key)
            m.rules.add("range")
            match = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)", interval)
            if not match:
                m.flag("answer_out_of_limits")
                return
            lower, upper = map(_decimal, match.groups())
            m.content["answer"] = {"mode": "range", "lower": lower, "upper": upper}
        else:
            m.rules.add("exact")
            m.content["answer"] = {"mode": "exact", "value": _decimal(key)}
    elif kind != "UNKNOWN":
        labels = [part.strip() for part in key.split(",")]
        if any(label not in _LABELS for label in labels):
            m.flag("answer_out_of_limits")
        elif kind == "MULTI_CORRECT":
            m.content["answer"] = {"option_ids": [_LABELS[label] for label in labels]}
        elif len(labels) == 1:
            m.content["answer"] = {"option_id": _LABELS[key]}
        else:
            m.flag("answer_out_of_limits")


def _options(raw: str | None, m: Mapped) -> dict[str, str]:
    options: dict[str, str] = {}
    data = decoded(raw)
    if isinstance(data, list):
        for entry in data:
            if not isinstance(entry, dict):
                m.flag("options_issue")
                continue
            label = _LABELS.get(str(entry.get("label")))
            text = entry.get("text_md")
            if not label or label in options or not isinstance(text, str) or not text.strip():
                m.flag("options_issue")
                continue
            options[label] = text.strip()
    if len(options) != 4 or len(set(options.values())) != 4:
        m.flag("options_issue")
    return dict(sorted(options.items()))


def _matching(stem: Blocks, options: dict[str, str], m: Mapped) -> bool:
    tables = [b for b in stem if b["kind"] == "table"]
    if len(tables) != 1 or len(options) != 4:
        return False
    left: dict[str, Blocks] = {}
    right: dict[str, Blocks] = {}
    for index, row in enumerate(tables[0]["rows"]):
        if len(row) not in (2, 4):
            return False
        first = row[0][0].get("text", "") if row[0] else ""
        if index == 0 and re.match(r"(?i)(list|column|left)\b", first):
            continue
        if len(row) == 4:
            cells: list[Blocks] = []
            for label_cell, value_cell in ((row[0], row[1]), (row[2], row[3])):
                if not label_cell and not value_cell:
                    cells.append([])
                    continue
                if len(label_cell) != 1 or not value_cell:
                    return False
                name = label_cell[0].get("text", "")
                value = value_cell[0].get("text", "")
                if not name or not value:
                    return False
                cell_text = {"kind": "paragraph", "text": f"{name} {value}"}
                cells.append([cell_text, *value_cell[1:]])
            row = cells
        for cell, column, pattern in zip(row, (left, right), (r"[IVX]+", r"[P-Z]"), strict=True):
            if not cell:
                continue
            text = cell[0].get("text", "")
            label = re.fullmatch(rf"\(?({pattern})(?:[.):-]\s*|\s+)(.+)", text)
            if not label or label[1] in column:
                return False
            column[label[1]] = [{"kind": "paragraph", "text": label[2]}, *cell[1:]]
    if not left or not right:
        return False
    choices = []
    for name, text in options.items():
        codes = text.split()
        if len(codes) != len(left) or set(codes) - right.keys():
            return False
        mapping = {item: [code] for item, code in zip(left, codes, strict=True)}
        choices.append({"id": name, "mapping": mapping})
    m.content["left"] = [{"id": k, "content": v} for k, v in left.items()]
    m.content["right"] = [{"id": k, "content": v} for k, v in right.items()]
    m.content["options"] = choices
    stem.remove(tables[0])
    return True


def _typed(s: SourceQuestion, m: Mapped, resolve: Resolver, *, earlier: bool) -> None:
    def blocks(text: str | None) -> Blocks:
        result, notes = convert(text, resolve, earlier=earlier)
        for note in notes:
            m.flag(note)
        return result

    content = m.content
    kind = content["question_type"]
    stem = s.stem_md
    content["solution"] = blocks(s.solution_md)
    options: dict[str, str] = {}
    if kind not in ("INTEGER", "NUMERICAL", "UNKNOWN"):
        options = _options(s.options_json, m)
        if kind != "MATCHING":
            content["options"] = [{"id": k, "content": blocks(v)} for k, v in options.items()]
    if kind == "MULTIPLE_STATEMENT":
        parts = re.split(r"(?im)^[ \t]*(?:statement\s*)?\(?(?:\d+|[ivx]+)[.):]\s+", stem)
        if len(parts) >= 3 and all(part.strip() for part in parts[1:]):
            stem = parts[0]
            content["statements"] = [
                {"id": f"S{i}", "content": blocks(part)} for i, part in enumerate(parts[1:], 1)
            ]
        else:
            m.flag("shape_unparsed")
    elif kind == "ASSERTION_REASON":
        match = re.fullmatch(
            r"(?is)(.*?)\bassertion\s*(?:\(A\))?\s*:\s*(.+?)\breason\s*(?:\(R\))?\s*:\s*(.+)",
            stem,
        )
        if match and match[2].strip() and match[3].strip():
            stem = match[1]
            content["assertion"] = blocks(match[2])
            content["reason"] = blocks(match[3])
        else:
            m.flag("shape_unparsed")
    content["stem"] = blocks(stem)
    if kind == "MATCHING" and not _matching(content["stem"], options, m):
        m.flag("shape_unparsed")


def _validate(m: Mapped) -> None:
    m.findings = validate_content(m.content)
    for finding in m.findings:
        if finding.code in ("OPTIONS_IDENTICAL", "OPTIONS_SAME_VALUE", "OPTION_EMPTY"):
            m.flag("options_issue")
        elif finding.level == Level.ERROR:
            if finding.path.startswith("answer"):
                m.flag("answer_out_of_limits", finding.code)
            else:
                m.flag("shape_unparsed", finding.code)
        elif finding.code in ("LEFT_COUNT", "RIGHT_COUNT", "STATEMENTS_COUNT", "ITEM_EMPTY"):
            m.flag("shape_unparsed", finding.code)


def map_question(src: SourceQuestion, resolve_asset: Resolver, *, earlier: bool = False) -> Mapped:
    """Convert one draft without inventing catalogue or passage revision ids.

    ``earlier``: the text as the converter before this one wrote it (see ``convert``).
    """
    key = (src.correct_answer or "").strip()
    interval = (src.answer_range or "").strip()
    kind = TYPES.get(src.question_type, "UNKNOWN")
    if src.question_type == "PARA":
        options = decoded(src.options_json)
        if isinstance(options, list) and options:
            kind = "MULTI_CORRECT" if "," in key else "SCQ"
        elif interval or re.fullmatch(r"-?\d+\.\d+", key):
            kind = "NUMERICAL"
    metadata = {"difficulty": src.difficulty, "bloom_level": src.bloom_level}
    m = Mapped({"schema_version": 1, "question_type": kind, "metadata": metadata})
    m.rules.add(kind)
    if kind == "UNKNOWN":
        m.flag("shape_unparsed")
    _extras(src, m)
    _answer(kind, key, interval, m)
    pictures = [a for a in src.assets if a.role == "PRINTED"]
    if pictures:
        m.rules.add("printed")
        m.flag("text_garbled")
        m.put("src.text_md", src.stem_md)
        m.content["stem"] = []
        for picture in pictures:
            asset = resolve_asset(picture.asset_id)
            if not asset:
                m.flag("picture_refused")
            image = {
                "kind": "image",
                "asset_id": asset,
                "alt_text": picture.alt_text or GENERIC_ALT,
            }
            m.content["stem"].append(image)
        if kind in ("SCQ", "MULTI_CORRECT", "ASSERTION_REASON"):
            # The picture is the question and shows the options. Typed options stay when they are
            # four good ones; otherwise four stand-ins, so the answer key still points at real
            # options (the question is blocked by `text_garbled` until someone retypes it).
            trial = Mapped({})
            typed = _options(src.options_json, trial)
            if trial.flags:
                typed = {name: f"Option {name} (shown in the picture)" for name in "ABCD"}
                m.rules.add("options_in_picture")
            m.content["options"] = [
                {"id": k, "content": convert(v, resolve_asset, earlier=earlier)[0]}
                for k, v in typed.items()
            ]
    else:
        _typed(src, m, resolve_asset, earlier=earlier)
    structured = kind in ("ASSERTION_REASON", "MULTIPLE_STATEMENT", "MATCHING")
    if not m.content.get("stem") and not structured:
        m.flag("shape_unparsed")
    if not m.content.get("solution"):
        m.flag("no_solution")
    _validate(m)
    return m
