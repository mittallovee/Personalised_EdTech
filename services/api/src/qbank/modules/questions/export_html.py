"""Questions as one HTML page with native MathML, for pasting into QBG software (Q-06).

Each question is followed directly by its solution, with anchors between the two. The page is
built from the typed blocks only: every piece of text is escaped, there is no script, style sheet,
font or data attribute, and an equation that cannot be converted stops the export (nothing is
written half converted). Pictures are put inside the page.
"""

import base64
from collections.abc import Callable
from html import escape
from typing import Any
from uuid import UUID

from qbank.core.latexmathml import latex_to_mathml

PictureLoader = Callable[[UUID], tuple[str, bytes]]  # content type and bytes
PictureSize = Callable[[UUID], tuple[int, int]]  # width and height to show it at, in CSS pixels


def inline_html(text: str) -> str:
    r"""Paragraph text: ``\( ... \)`` becomes MathML, ``\\`` is one backslash, the rest escaped."""
    out: list[str] = []
    plain: list[str] = []
    i = 0
    while i < len(text):
        pair = text[i : i + 2]
        if pair == "\\\\":
            plain.append("\\")
            i += 2
        elif pair == "\\(":
            end = i + 2
            while end < len(text) and text[end : end + 2] != "\\)":
                end += 2 if text[end] == "\\" else 1
            out.append(escape("".join(plain)))
            plain = []
            out.append(latex_to_mathml(text[i + 2 : end]))
            i = end + 2
        else:
            plain.append(text[i])
            i += 1
    out.append(escape("".join(plain)))
    return "".join(out).replace("\n", "<br>")


def blocks_html(blocks: object, picture: PictureLoader, size: PictureSize | None = None) -> str:
    out: list[str] = []
    for block in blocks if isinstance(blocks, list) else []:
        kind = block.get("kind")
        if kind == "paragraph":
            out.append(f"<p>{inline_html(str(block.get('text', '')))}</p>")
        elif kind == "equation":
            out.append(f"<p>{latex_to_mathml(str(block.get('source', '')), block=True)}</p>")
        elif kind == "image":
            content_type, data = picture(UUID(str(block.get("asset_id"))))
            encoded = base64.b64encode(data).decode("ascii")
            alt = escape(str(block.get("alt_text") or ""))
            shown = ""
            if size is not None:
                width, height = size(UUID(str(block.get("asset_id"))))
                shown = f' width="{width}" height="{height}"'
            out.append(
                f'<p><img src="data:{escape(content_type)};base64,{encoded}" alt="{alt}"{shown}>'
            )
            if block.get("caption"):
                out.append(f"<br>{escape(str(block['caption']))}")
            out.append("</p>")
        elif kind == "table":
            rows = "".join(
                "<tr>"
                + "".join(f"<td>{blocks_html(cell, picture, size)}</td>" for cell in row)
                + "</tr>"
                for row in block.get("rows", [])
            )
            out.append(f'<table border="1">{rows}</table>')
        elif kind == "list":
            tag = "ol" if block.get("ordered") else "ul"
            items = "".join(
                f"<li>{blocks_html(item, picture, size)}</li>" for item in block.get("items", [])
            )
            out.append(f"<{tag}>{items}</{tag}>")
    return "".join(out)


def _entries(
    content: dict[str, Any], field: str, picture: PictureLoader, size: PictureSize | None = None
) -> str:
    """Options, matching items or statements: each with its label."""
    out = []
    for entry in content.get(field) or []:
        label = escape(str(entry.get("id", "")))
        mapping = entry.get("mapping")
        if isinstance(mapping, dict):
            body = (
                "<p>"
                + escape(
                    "; ".join(f"{left} → {', '.join(right)}" for left, right in mapping.items())
                )
                + "</p>"
            )
        else:
            body = blocks_html(entry.get("content"), picture, size)
        out.append(f"<div><p><b>({label})</b></p><div>{body}</div></div>")
    return "".join(out)


def answer_text(answer: object) -> str:
    if not isinstance(answer, dict):
        return ""
    if answer.get("option_id"):
        return f"({answer['option_id']})"
    if answer.get("option_ids"):
        return ", ".join(f"({one})" for one in answer["option_ids"])
    if answer.get("mode") == "range":
        return f"{answer.get('lower')} to {answer.get('upper')}"
    return str(answer.get("value", ""))


def question_html(
    number: int,
    code: str,
    content: dict[str, Any],
    picture: PictureLoader,
    passage: object = None,
) -> str:
    """One question (under its passage, if it has one) and, directly after it, its solution."""
    parts = [f'<h2 id="q{number}">Question {number}</h2><p>{escape(code)}</p>']
    if passage:
        parts.append(f"<p><b>Passage</b></p>{blocks_html(passage, picture)}")
    parts.append(blocks_html(content.get("stem"), picture))
    for field, heading in (("assertion", "Assertion"), ("reason", "Reason")):
        if content.get(field):
            parts.append(f"<p><b>{heading}</b></p>{blocks_html(content[field], picture)}")
    for field in ("statements", "left", "right", "options"):
        parts.append(_entries(content, field, picture))
    parts.append(
        f'<p><a href="#s{number}">Solution</a></p>'
        f'<h3 id="s{number}">Solution {number}</h3>'
        f"<p><b>Correct Answer: {escape(answer_text(content.get('answer')))}</b></p>"
    )
    solution = blocks_html(content.get("solution"), picture)
    if solution:
        parts.append(f"<p><b>Detailed Solution</b></p>{solution}")
    parts.append(f'<p><a href="#q{number}">Back to question {number}</a></p>')
    return "".join(parts)


def page_html(questions: list[str]) -> str:
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        "<title>Questions</title></head><body>" + "\n".join(questions) + "</body></html>\n"
    )
