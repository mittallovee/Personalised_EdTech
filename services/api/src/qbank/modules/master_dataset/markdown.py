"""Dataset Markdown subset to ADR-0016 blocks. No HTML or link interpretation."""

import re
from collections.abc import Callable
from itertools import groupby
from typing import Any

type Resolver = Callable[[str], str | None]
type Blocks = list[dict[str, Any]]

IMAGE = re.compile(r"!\[([^\]\n]*)\]\(asset:([^\s)]+)\)")
_TOKEN = re.compile(
    IMAGE.pattern
    + r"|\$\$(?P<display>[\s\S]+?)\$\$|\$(?P<inline>[^$\n]+)\$"
    + r"|(?P<base>[a-zA-Z0-9)\]])(?P<mark>[\^~])(?P<power>[^~^$\n]+)(?P=mark)"
)
GENERIC_ALT = "Figure"  # the dataset has no picture descriptions; a person can improve it later
_ESCAPE = re.compile(r"\\(.?)", re.DOTALL)
_PUNCTUATION = "`*_{}[]()#+-.!|~^<>$"
_EMPHASIS = re.compile(r"(\*{1,2})([^\s*](?:[^*\n]*[^\s*])?)\1")
_ITEM = re.compile(r"^(?:[-*+]|\d+[.)])\s+(.+)$")


def _unescape(value: str) -> str:
    """Markdown escapes (``\\_``) become the plain character. A backslash that is really a
    backslash is doubled, which is how paragraph text writes one."""

    def fix(match: re.Match[str]) -> str:
        char = match[1]
        if char and char in _PUNCTUATION:
            return char
        return "\\\\" if char == "\\" else "\\\\" + char

    return _ESCAPE.sub(fix, value)


def _kind(line: str) -> str:
    if "|" in line.strip().strip("|") and "$$" not in line:
        return "table"
    if _ITEM.match(line):
        return "ordered" if line[0].isdigit() else "bullet"
    return "text" if line else "blank"


def convert(text: str | None, resolve_asset: Resolver) -> tuple[Blocks, list[str]]:
    """Return blocks and loss codes, including refusals by the picture resolver."""
    notes: list[str] = []
    blocks: Blocks = []

    def inline(line: str) -> Blocks:
        result: Blocks = []
        parts: list[str] = []

        def flush() -> None:
            value = "".join(parts).strip()
            if value:
                result.append({"kind": "paragraph", "text": value})
            parts.clear()

        def plain(value: str) -> None:
            cleaned = _EMPHASIS.sub(r"\2", value)
            if cleaned != value:
                notes.append("formatting_lost")
            parts.append(_unescape(cleaned))

        end = 0
        for match in _TOKEN.finditer(line):
            plain(line[end : match.start()])
            end = match.end()
            if match[2]:
                flush()
                try:
                    asset = resolve_asset(match[2])
                except Exception:
                    asset = None
                if not asset:
                    notes.append("picture_refused")
                result.append(
                    {"kind": "image", "asset_id": asset, "alt_text": match[1] or GENERIC_ALT}
                )
            elif r"\href" in match[0] or "<script" in match[0].lower():
                parts.append(match[0])
            elif match["display"]:
                flush()
                result.append({"kind": "equation", "format": "latex", "source": match["display"]})
            elif match["inline"]:
                parts.append(r"\(" + match["inline"] + r"\)")
            else:
                op = "^" if match["mark"] == "^" else "_"
                parts.append(rf"\({match['base']}{op}{{{match['power']}}}\)")
        plain(line[end:])
        flush()
        return result

    try:
        lines = (line.strip() for line in (text or "").splitlines())
        for kind, group in groupby(lines, _kind):
            chunk = list(group)
            if kind == "table" and len(chunk) > 1:
                rows = []
                for line in chunk:
                    cells = line.removeprefix("|").removesuffix("|").split("|")
                    if not all(re.fullmatch(r":?-+:?", cell.strip()) for cell in cells):
                        rows.append([inline(cell.strip()) for cell in cells])
                blocks.append({"kind": "table", "rows": rows})
            elif kind in ("ordered", "bullet"):
                items = [inline(_ITEM.sub(r"\1", line)) for line in chunk]
                blocks.append({"kind": "list", "ordered": kind == "ordered", "items": items})
            elif kind != "blank":
                blocks.extend(inline("\n".join(chunk)))
    except Exception:
        # Preserve malformed fragments as text so one row cannot stop the scan.
        return [{"kind": "paragraph", "text": str(text)}], [*notes, "shape_unparsed"]
    return blocks, notes
