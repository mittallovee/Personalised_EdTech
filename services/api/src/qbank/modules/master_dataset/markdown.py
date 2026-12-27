"""Dataset Markdown subset to ADR-0016 blocks. No HTML or link interpretation."""

import re
from collections.abc import Callable
from itertools import groupby
from typing import Any

type Resolver = Callable[[str], str | None]
type Blocks = list[dict[str, Any]]

IMAGE = re.compile(r"!\[([^\]\n]*)\]\(asset:([^\s)]+)\)")
_MATH = r"\$\$(?P<display>[\s\S]+?)\$\$|\$(?P<inline>[^$\n]+)\$"
# Pandoc writes ^superscript^ and ~subscript~, and neither holds a space. The base is the whole
# number or the one character before (an escaped bracket or bar counts as that character); a mark
# may also have none, as in ^238^U. A doubled mark (~~) is something else and is left alone.
_SCRIPT = (
    # (?<!\d): a number is tried from its first digit only, or a long one would be slow to read.
    r"(?P<base>\\[\[\])|]|(?<!\d)\d+(?:\.\d+)?|[^\s^~$\\{}%#&_*(\[=+\-,;:/<>])?"
    r"(?<!\\)(?P<mark>\^(?!\^)|~(?!~))(?!\{)"
    # A doubled backslash is refused inside a script: unescaped, it could close the math early.
    r"(?P<power>(?:\\[^\\]|[^~^$\s\\])+)(?P=mark)(?!(?P=mark))"
)
_TOKEN = re.compile(IMAGE.pattern + "|" + _MATH + "|" + _SCRIPT)
GENERIC_ALT = "Figure"  # the dataset has no picture descriptions; a person can improve it later
_ESCAPE = re.compile(r"\\(.?)", re.DOTALL)
# A lone backslash at a line's end is Markdown's "break the line here"; a pair is one written
# backslash. The line break itself is kept, so only the odd backslash goes.
_BREAK = re.compile(r"(?<!\\)((?:\\\\)*)\\(?=\n)")
_BREAK_AT_END = re.compile(r"(?<!\\)((?:\\\\)*)\\(?=\n|\Z)")
_PUNCTUATION = "`*_{}[]()#+-.!|~^<>$"
# Pictures and math are read whole: nothing inside them is emphasis or a script to tidy.
_WHOLE = r"!\[[^\]\n]*\]\(asset:[^\s)]+\)|\$\$[\s\S]+?\$\$|\$[^$\n]+\$"
_PROTECTED = re.compile(f"({_WHOLE})")
# ^n^^-1^ is one superscript written in two pieces (usually italic letter, then upright digits).
# A mark that is doubled at the start (~~) is something else.
_SPLIT_SCRIPT = re.compile(
    r"(?<![\\^~])([\^~])((?:\\[^\\]|[^~^$\s\\])+)\1\1((?:\\[^\\]|[^~^$\s\\])+)\1"
)
_EMPHASIS = re.compile(
    rf"(?P<keep>{_WHOLE})"
    r"|(?<!\\)(?P<stars>\*{1,2})(?![\s*])"
    rf"(?P<words>(?:{_WHOLE}|[^*\n$]|(?!{_WHOLE})\$)+?)"
    r"(?<![\s\\])(?P=stars)"
)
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


def _without_emphasis(line: str) -> str:
    """Italic and bold marks go before anything else is read: ``*x*^2^`` is x squared."""

    def keep_words(match: re.Match[str]) -> str:
        return match["keep"] or match["words"]

    while (cleaned := _EMPHASIS.sub(keep_words, line)) != line:
        line = cleaned
    return line


def _joined_scripts(line: str) -> str:
    parts = _PROTECTED.split(line)  # the odd parts are math and pictures
    for index in range(0, len(parts), 2):
        while (joined := _SPLIT_SCRIPT.sub(r"\1\2\3\1", parts[index])) != parts[index]:
            parts[index] = joined
    return "".join(parts)


def _script(base: str | None, mark: str, power: str) -> str:
    """One base with its superscript or subscript, as inline math."""
    base = base.removeprefix("\\") if base else "{}"
    # Markdown escapes inside the script become the plain character, except those TeX needs.
    power = re.sub(r"\\([^A-Za-z{}%#&_$ ])", r"\1", power)
    power = re.sub(r"(?<!\\)([%#&])", r"\\\1", power)
    op = "^" if mark == "^" else "_"
    return rf"\({base}{op}{{{power}}}\)"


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

        def plain(value: str, *, last: bool = False) -> None:
            breaks = _BREAK_AT_END if last else _BREAK
            parts.append(_unescape(breaks.sub(r"\1", value)))

        cleaned = _without_emphasis(line)
        if cleaned != line:
            notes.append("formatting_lost")
        line = _joined_scripts(cleaned)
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
                parts.append(_script(match["base"], match["mark"], match["power"]))
        plain(line[end:], last=True)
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
