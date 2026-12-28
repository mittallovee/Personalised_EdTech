"""Dataset Markdown subset to ADR-0016 blocks. No HTML or link interpretation."""

import re
from collections.abc import Callable
from functools import partial
from itertools import groupby
from typing import Any

type Resolver = Callable[[str], str | None]
type Blocks = list[dict[str, Any]]

IMAGE = re.compile(r"!\[([^\]\n]*)\]\(asset:([^\s)]+)\)")
_MATH = r"\$\$(?P<display>[\s\S]+?)\$\$|\$(?P<inline>[^$\n]+)\$"
# Pandoc writes ^superscript^ and ~subscript~, and neither holds a space. The base is the whole
# number or the one character before (an escaped bracket or bar counts as that character); a mark
# may also have none, as in ^238^U. A doubled mark (~~) is something else and is left alone.
# (?<!\d) and (?<![A-Za-z]): a number or a word is tried from its first character only, or a long
# one would be slow to read.
_WORD = r"(?<![A-Za-z])[A-Za-z]+|"


def _tokens(word: str) -> re.Pattern[str]:
    script = (
        r"(?P<base>\\[\[\])|]|(?<!\d)\d+(?:\.\d+)?|" + word + r"[^\s^~$\\{}%#&_*(\[=+\-,;:/<>])?"
        r"(?<!\\)(?P<mark>\^(?!\^)|~(?!~))(?!\{)"
        # A doubled backslash is refused inside a script: unescaped, it could close the math early.
        r"(?P<power>(?:\\[^\\]|[^~^$\s\\])+)(?P=mark)(?!(?P=mark))"
    )
    return re.compile(IMAGE.pattern + "|" + _MATH + "|" + script)


_TOKEN = _tokens(_WORD)
_EARLIER_TOKEN = _tokens("")  # one letter before the mark, so CH~3~ came out as C and H₃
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
# Word's subscript formatting around a whole equation leaves ~$...$~.
_WRAPPED_MATH = re.compile(
    rf"(?P<picture>{IMAGE.pattern})|(?<![\w~\\\]\)])~(?P<math>\$[^$\n]+\$)~(?![\w~])"
)
# Inline math written over several lines, known by the environment inside it.
_LONG_MATH = re.compile(
    r"(?<![\\$])\$(?!\$)(?=[^$]*?\\begin\{)(?:[^$\n]|\n(?![ \t\r]*\n))+\$(?!\$)"
)
_FUNCTIONS = (
    ("cosech", r"\operatorname{cosech}"),
    ("cosec", r"\operatorname{cosec}"),
    ("sech", r"\operatorname{sech}"),
    *((name, "\\" + name) for name in ("sinh", "cosh", "tanh", "coth")),
    *((name, "\\" + name) for name in ("sin", "cos", "tan", "cot", "sec", "csc")),
    *((name, "\\" + name) for name in ("log", "ln", "lim", "max", "exp", "det")),
)
# Not ml, mL, mV, hr or ns: those are also two variables (mL², πhr²) or orbital notation (ns²).
_UNITS = frozenset(
    [
        "min",  # \min is the smallest-of operator; a power of min is minutes
        *("cm", "mm", "km", "dm", "nm", "pm", "fm", "ms", "kg", "mol", "kJmol", "kcalmol", "Jmol"),
        *("rad", "deg", "Nm", "atm", "ohm", "cms", "kgm", "eV", "Hz"),
    ]
)
_ELEMENT = (
    "(?:He|Li|Be|Ne|Na|Mg|Al|Si|Cl|Ar|Ca|Sc|Ti|Cr|Mn|Fe|Co|Ni|Cu|Zn|Ga|Ge|As|Se|Br|Kr|Rb|Sr|Zr"
    "|Nb|Mo|Tc|Ru|Rh|Pd|Ag|Cd|In|Sn|Sb|Te|Xe|Cs|Ba|La|Ce|Pr|Nd|Pm|Sm|Eu|Gd|Tb|Dy|Ho|Er|Tm|Yb"
    "|Lu|Hf|Ta|Re|Os|Ir|Pt|Au|Hg|Tl|Pb|Bi|Po|At|Rn|Fr|Ra|Ac|Th|Pa|Np|Pu|Am|Ph|Me|Et"
    "|H|B|C|N|O|F|P|S|K|V|Y|I|W|U|D)"
)
_ELEMENTS = re.compile(f"{_ELEMENT}+")
# A whole chemical formula: elements, counts, charges and brackets, such as C~2~H~5~OH.
_FORMULA = re.compile(  # the dashes are the ones the dataset types as charges
    rf"(?:{_ELEMENT}|\d|~\d+~|\^\d?[+–−-]\d?\^|\\[\[\]]|[()\[\].·+=→–−-])+"  # noqa: RUF001
)
_CHARGE = re.compile(r"\d?[+–−-]\d?")  # noqa: RUF001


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


def _is_formula(token: str) -> bool:
    """A chemical formula with a count in it. No formula writes a count of one, so C~1~V~1~ is
    physics."""
    token = token.strip(",;:.?")
    return (
        "~1~" not in token
        and re.search(r"~\d+~", token) is not None
        and _FORMULA.fullmatch(token) is not None
        and len(re.findall(_ELEMENT, token)) > 1
    )


def _word_base(word: str, mark: str, power: str, formula: bool) -> tuple[str, str]:
    """(text left in front, TeX base) for the letters before a mark."""
    if len(word) == 1:
        upright = formula and _ELEMENTS.fullmatch(word)
        return "", rf"\mathrm{{{word}}}" if upright else word
    for name, command in _FUNCTIONS:
        if mark == "~" and name != "log":  # only a logarithm takes a subscript
            continue
        if word.endswith(name) and len(word) - len(name) <= 1:  # xsin is x times sin
            return word.removesuffix(name), command
        if word[:-1] == name:  # cosx² is cos of x²
            return "", f"{command} {word[-1]}"
    if mark == "^":
        chemistry = _CHARGE.fullmatch(power) is not None
    else:  # CH₃, but not the 1 of a physics label
        chemistry = power.isdigit() and power != "1"
    chemical = _ELEMENTS.fullmatch(word) and (formula or chemistry or not word.isupper())
    if chemical or word in _UNITS or len(word) > 3:
        return "", rf"\mathrm{{{word}}}"
    return "", word  # variables written together, as in ax²


def _script(base: str | None, mark: str, power: str, *, formula: bool, earlier: bool) -> str:
    """One base with its superscript or subscript, as inline math."""
    base = base.removeprefix("\\") if base else ""
    # Markdown escapes inside the script become the plain character, except those TeX needs.
    power = re.sub(r"\\([^A-Za-z{}%#&_$ ])", r"\1", power)
    if not earlier and mark == "~" and not power.strip(",.;:"):  # a raised dot is a radical
        return base + power  # a comma typed as a subscript is a comma
    power = re.sub(r"(?<!\\)([%#&])", r"\\\1", power)
    front = ""
    if not earlier and base.isascii() and base.isalpha():
        front, base = _word_base(base, mark, power, formula)
    op = "^" if mark == "^" else "_"
    return rf"{front}\({base or '{}'}{op}{{{power}}}\)"


def _on_one_line(match: re.Match[str]) -> str:
    """Unless it holds a % comment, which runs to the end of its line."""
    if re.search(r"(?<!\\)%", match[0]):
        return match[0]
    return " ".join(match[0].splitlines())


def _cells(line: str) -> list[str]:
    """A table row cut at its bars, but not at a bar inside math or a picture name."""
    cells = [""]
    for index, part in enumerate(_PROTECTED.split(line)):  # the odd parts are math and pictures
        first, *rest = [part] if index % 2 else part.split("|")
        cells[-1] += first
        cells += rest
    return cells


def _kind(line: str, *, earlier: bool) -> str:
    bare = line if earlier else _PROTECTED.sub("x", line)
    if "|" in bare.strip().strip("|") and "$$" not in line:
        return "table"
    if _ITEM.match(line):
        return "ordered" if line[0].isdigit() else "bullet"
    return "text" if line else "blank"


def convert(
    text: str | None, resolve_asset: Resolver, *, earlier: bool = False
) -> tuple[Blocks, list[str]]:
    """Return blocks and loss codes, including refusals by the picture resolver.

    ``earlier`` converts as the version before this one did, so that ``correct-loaded`` can tell
    text it wrote itself from text a person wrote.
    """
    token_pattern = _EARLIER_TOKEN if earlier else _TOKEN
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
        if not earlier:
            line = _WRAPPED_MATH.sub(lambda m: m["picture"] or m["math"], line)
        labelled = "~1~" in line  # P~1~, P~2~: these are labels, not counts of atoms
        end = stop = 0
        formula = False
        for match in token_pattern.finditer(line):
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
                if not earlier and match.start() >= stop:  # once for each word
                    start = line.rfind(" ", 0, match.start()) + 1
                    stop = line.find(" ", match.end())
                    stop = stop if stop >= 0 else len(line)
                    formula = not labelled and _is_formula(line[start:stop])
                parts.append(
                    _script(
                        match["base"],
                        match["mark"],
                        match["power"],
                        formula=formula,
                        earlier=earlier,
                    )
                )
        plain(line[end:], last=True)
        flush()
        return result

    try:
        source = text or ""
        if not earlier:  # one equation, one line: otherwise it is cut apart below
            source = _LONG_MATH.sub(_on_one_line, source)
        lines = (line.strip() for line in source.splitlines())
        for kind, group in groupby(lines, partial(_kind, earlier=earlier)):
            chunk = list(group)
            if kind == "table" and len(chunk) > 1:
                rows = []
                for line in chunk:
                    inner = line.removeprefix("|").removesuffix("|")
                    cells = inner.split("|") if earlier else _cells(inner)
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
