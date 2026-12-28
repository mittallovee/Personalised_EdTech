r"""LaTeX equations as inline MathML, for export (Q-06): the reverse of the M9 converter (ADR-0029).

Small and plain, with no dependency. It knows the constructs school physics and mathematics use and
**refuses everything else** (``UnsupportedLatex``), so an export never shows a wrong or half
converted equation. The input is question text, which is untrusted: every element written is named
in this file and every character from the input is escaped, so no input can write markup.
"""

# ruff: noqa: RUF001 - the tables hold the mathematical characters themselves

from html import escape

MAX_INPUT_CHARS = 6_000
MAX_DEPTH = 30

_GREEK_NAMES = (
    "alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu"
    " xi pi rho sigma varsigma tau upsilon phi varphi chi psi omega"
    " Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega"
)
_GREEK = dict(zip(_GREEK_NAMES.split(), "αβγδϵεζηθϑικλμνξπρσςτυϕφχψωΓΔΘΛΞΠΣΦΨΩ", strict=True))
_IDENTIFIERS = {"infty": "∞", "hbar": "ℏ", "ell": "ℓ", "emptyset": "∅", "partial": "∂",
                "nabla": "∇", "AA": "Å"}  # fmt: skip
_OPERATORS = {
    "times": "×", "cdot": "⋅", "pm": "±", "mp": "∓", "div": "÷", "le": "≤", "leq": "≤",
    "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈", "sim": "∼", "simeq": "≃",
    "equiv": "≡", "cong": "≅", "propto": "∝", "to": "→", "rightarrow": "→", "leftarrow": "←",
    "leftrightarrow": "↔", "Rightarrow": "⇒", "Leftarrow": "⇐", "Leftrightarrow": "⇔",
    "longrightarrow": "⟶", "rightleftharpoons": "⇌", "uparrow": "↑", "downarrow": "↓",
    "in": "∈", "notin": "∉", "subset": "⊂", "supset": "⊃", "subseteq": "⊆", "supseteq": "⊇",
    "cup": "∪", "cap": "∩", "forall": "∀", "exists": "∃", "therefore": "∴", "because": "∵",
    "perp": "⊥", "parallel": "∥", "angle": "∠", "triangle": "△", "ldots": "…", "dots": "…",
    "cdots": "⋯", "surd": "√", "langle": "⟨", "rangle": "⟩", "circ": "∘", "otimes": "⊗",
    "oplus": "⊕", "ll": "≪", "gg": "≫", "star": "⋆", "ast": "∗", "mid": "∣", "prime": "′",
    "{": "{", "}": "}", "%": "%", "&": "&", "#": "#", "$": "$", "_": "_", "|": "‖",
    "backslash": "\\", "wedge": "∧", "vee": "∨", "neg": "¬", "square": "□", "bullet": "∙",
    "odot": "⊙", "vdots": "⋮", "ddots": "⋱", "rightleftarrows": "⇄", "frown": "⌢",
    "varrho": "ϱ", "nearrow": "↗", "searrow": "↘",
    "leftrightharpoons": "⇋", "lbrack": "[", "rbrack": "]", "lbrace": "{", "rbrace": "}",
}  # fmt: skip
_LARGE = {"sum": "∑", "prod": "∏", "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮",
          "bigcup": "⋃", "bigcap": "⋂"}  # fmt: skip
_UNDER_OVER = frozenset({"sum", "prod", "bigcup", "bigcap", "lim", "max", "min", "sup", "inf"})
_FUNCTION_NAMES = (
    "sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh coth log ln lg exp lim max min"
    " sup inf det dim ker deg gcd arg Pr hom"
)
_FUNCTIONS = frozenset(_FUNCTION_NAMES.split())
_SPACES = {",": "0.167em", ":": "0.222em", ";": "0.278em", " ": "0.333em", "quad": "1em",
           "qquad": "2em", "!": "-0.167em", "\n": "0.333em"}  # fmt: skip
_ACCENTS = {"vec": "→", "overrightarrow": "→", "hat": "^", "widehat": "^", "tilde": "~",
            "bar": "¯", "overline": "¯", "dot": "˙", "ddot": "¨", "breve": "˘",
            "check": "ˇ"}  # fmt: skip
_VARIANTS = {"mathrm": "normal", "mathbf": "bold", "mathit": "italic",
             "mathbb": "double-struck", "mathcal": "script"}  # fmt: skip
_DELIMITERS = {"(": "(", ")": ")", "[": "[", "]": "]", "|": "|", ".": "", "\\{": "{",
               "\\}": "}", "\\|": "‖", "\\langle": "⟨", "\\rangle": "⟩", "\\lfloor": "⌊",
               "\\rfloor": "⌋", "\\lceil": "⌈", "\\rceil": "⌉", "\\lbrack": "[",
               "\\rbrack": "]", "\\lbrace": "{", "\\rbrace": "}", "\\vert": "|", "\u2329": "⟨",
               "\u232a": "⟩", "\u3008": "⟨", "\u3009": "⟩"}  # fmt: skip
_ENVIRONMENTS = {"matrix": ("", ""), "pmatrix": ("(", ")"), "bmatrix": ("[", "]"),
                 "Bmatrix": ("{", "}"), "vmatrix": ("|", "|"), "Vmatrix": ("‖", "‖"),
                 "cases": ("{", ""), "aligned": ("", ""), "array": ("", "")}  # fmt: skip
_LABELLED_ARROWS = {"xrightarrow": "→", "xleftarrow": "←", "xrightleftharpoons": "⇌"}
_PLAIN_OPERATORS = "+=<>()[]|,.;:!?/*-"
_MINUSES = "-–−"  # a hyphen, an en dash and a minus sign: the dataset writes all three
# The commands that end a list of items, as opposed to the characters "}", "]" and "&" that do.
_ENDING_COMMANDS = frozenset({"\\", "right", "end", "middle"})
_TEXT_ESCAPES = {"\\textbackslash{}": "\\", "\\textasciicircum{}": "^",
                 "\\textasciitilde{}": "~", "\\{": "{", "\\}": "}", "\\%": "%", "\\&": "&",
                 "\\#": "#", "\\$": "$", "\\_": "_"}  # fmt: skip


class UnsupportedLatex(Exception):
    """A construct this converter does not know: nothing is converted."""


def _tag(name: str, *children: str, **attributes: str) -> str:
    written = "".join(f' {key}="{escape(value)}"' for key, value in attributes.items())
    return f"<{name}{written}>{''.join(children)}</{name}>"


def _leaf(name: str, text: str, **attributes: str) -> str:
    return _tag(name, escape(text), **attributes)


def _row(items: list[str]) -> str:
    return items[0] if len(items) == 1 else _tag("mrow", *items)


class _Parser:
    def __init__(self, source: str) -> None:
        self.s = source
        self.i = 0
        self.depth = 0

    def end(self) -> bool:
        return self.i >= len(self.s)

    def space(self) -> None:
        while not self.end() and self.s[self.i].isspace():
            self.i += 1

    def command(self) -> str:
        """The name after a backslash at the current position: letters, or one other character."""
        self.i += 1
        if self.end():
            raise UnsupportedLatex("a backslash at the end")
        start = self.i
        while not self.end() and self.s[self.i].isascii() and self.s[self.i].isalpha():
            self.i += 1
        if self.i == start:
            self.i += 1
        return self.s[start : self.i]

    def peek_command(self) -> str | None:
        if self.end() or self.s[self.i] != "\\":
            return None
        here = self.i
        name = self.command()
        self.i = here
        return name

    def sequence(self, stops: tuple[str, ...]) -> list[str]:
        """Items up to one of ``stops`` (``}``, ``]``, ``&``, ``\\``, ``right``, ``end``) or the
        end; the stop itself is left for the caller."""
        self.depth += 1
        if self.depth > MAX_DEPTH:
            raise UnsupportedLatex("too deeply nested")
        items: list[str] = []
        while True:
            self.space()
            if self.end():
                break
            name = self.peek_command()
            if name is not None:
                if name in stops and name in _ENDING_COMMANDS:
                    break
            elif self.s[self.i] in stops:
                break
            items.append(self.scripted())
        self.depth -= 1
        return items

    def group(self) -> str:
        """One argument: a braced group, or the next single thing."""
        self.space()
        if self.end():
            raise UnsupportedLatex("a missing argument")
        if self.s[self.i] == "{":
            self.i += 1
            items = self.sequence(("}",))
            self.expect("}")
            return _tag("mrow", *items) if len(items) != 1 else items[0]
        if self.s[self.i].isdigit():  # as in \frac12, one digit each
            self.i += 1
            return _leaf("mn", self.s[self.i - 1])
        self.depth += 1  # \boxed\boxed\boxed… nests without a single brace
        if self.depth > MAX_DEPTH:
            raise UnsupportedLatex("too deeply nested")
        item = self.atom()[0]
        self.depth -= 1
        return item

    def expect(self, wanted: str) -> None:
        self.space()
        if not self.s.startswith(wanted, self.i):
            raise UnsupportedLatex(f"a missing {wanted}")
        self.i += len(wanted)

    def raw_group(self) -> str:
        """The characters inside braces, as they are written (for ``\\text`` and names)."""
        self.expect("{")
        start, level = self.i, 0
        while not self.end():
            char = self.s[self.i]
            if char == "\\":
                self.i += 2
                continue
            if char == "{":
                level += 1
            elif char == "}":
                if level == 0:
                    self.i += 1
                    return self.s[start : self.i - 1]
                level -= 1
            self.i += 1
        raise UnsupportedLatex("a missing }")

    def scripted(self) -> str:
        base, under_over = self.atom()
        below = above = None
        primes = ""
        while True:
            self.space()
            if self.end():
                break
            char = self.s[self.i]
            if char in "'\"":
                primes += "′" if char == "'" else "″"
                self.i += 1
            elif char == "_" and below is None:
                self.i += 1
                below = self.group()
            elif char == "^" and above is None:
                self.i += 1
                above = self.group()
            elif self.peek_command() in ("limits", "nolimits"):
                under_over = self.command() == "limits"
            else:
                break
        if primes:
            mark = _leaf("mo", "″" if primes == "′′" else primes)
            above = mark if above is None else _tag("mrow", mark, above)
        if below is not None and above is not None:
            return _tag("munderover" if under_over else "msubsup", base, below, above)
        if below is not None:
            return _tag("munder" if under_over else "msub", base, below)
        if above is not None:
            return _tag("mover" if under_over else "msup", base, above)
        return base

    def atom(self) -> tuple[str, bool]:
        """One element, and whether its limits go under and over it."""
        char = self.s[self.i]
        if char == "\\":
            return self.from_command(self.command())
        if char == "{":
            return self.group(), False
        if char in "^_":  # a script with nothing before it, as in {}^{14}C
            return _tag("mrow"), False
        self.i += 1
        if char.isdigit():
            start = self.i - 1
            while not self.end() and (
                self.s[self.i].isdigit()
                or (self.s[self.i] == "." and self.s[self.i + 1 : self.i + 2].isdigit())
            ):
                self.i += 1
            return _leaf("mn", self.s[start : self.i]), False
        if char.isalpha():
            return _leaf("mi", char), False
        if char == "~":
            return _tag("mspace", width=_SPACES[" "]), False
        if char in "'\"":  # a quotation mark, or a prime with nothing before it
            return _leaf("mo", "′" if char == "'" else "″"), False
        if char in _MINUSES:
            return _leaf("mo", "−"), False
        # A sign typed as itself (→, ∈, °, …) is shown as itself; it is escaped like any input.
        # An ASCII character not named above ($, `, a stray }) means broken source: refused.
        if char in _PLAIN_OPERATORS or (not char.isascii() and char.isprintable()):
            return _leaf("mo", char), False
        raise UnsupportedLatex(f"the character {char!r}")

    def from_command(self, name: str) -> tuple[str, bool]:
        if name in _GREEK:
            return _leaf("mi", _GREEK[name]), False
        if name in _IDENTIFIERS:
            return _leaf("mi", _IDENTIFIERS[name]), False
        if name in _LARGE:
            return _leaf("mo", _LARGE[name]), name in _UNDER_OVER
        if name in _OPERATORS:
            return _leaf("mo", _OPERATORS[name]), False
        if name in _FUNCTIONS:
            return _leaf("mi", name), name in _UNDER_OVER
        if name in _SPACES:
            return _tag("mspace", width=_SPACES[name]), False
        if name in ("frac", "dfrac", "tfrac"):
            top = self.group()
            return _tag("mfrac", top, self.group()), False
        if name == "binom":
            top = self.group()
            stack = _tag("mfrac", top, self.group(), linethickness="0")
            return _tag("mrow", _leaf("mo", "("), stack, _leaf("mo", ")")), False
        if name == "sqrt":
            self.space()
            if not self.end() and self.s[self.i] == "[":
                self.i += 1
                degree = _row(self.sequence(("]",)))
                self.expect("]")
                return _tag("mroot", self.group(), degree), False
            return _tag("msqrt", self.group()), False
        if name in _LABELLED_ARROWS:  # reaction arrows: text above (and below)
            self.space()
            if name == "xrightleftharpoons" and (self.end() or self.s[self.i] not in "[{"):
                return _leaf("mo", _LABELLED_ARROWS[name]), False
            below: str | None = None
            if not self.end() and self.s[self.i] == "[":
                self.i += 1
                below = _row(self.sequence(("]",)))
                self.expect("]")
            above = self.group()
            arrow = _leaf("mo", _LABELLED_ARROWS[name], stretchy="true")
            if below is None:
                return _tag("mover", arrow, above), False
            return _tag("munderover", arrow, below, above), False
        if name in _ACCENTS:
            mark = _leaf("mo", _ACCENTS[name])
            return _tag("mover", self.group(), mark, accent="true"), False
        if name == "underline":
            return _tag("munder", self.group(), _leaf("mo", "_")), False
        if name == "underbrace":  # True: its label, written as a subscript, goes underneath
            return _tag("munder", self.group(), _leaf("mo", "⏟")), True
        if name == "overbrace":
            return _tag("mover", self.group(), _leaf("mo", "⏞")), True
        if name in ("overset", "underset"):
            mark = self.group()
            return _tag("mover" if name == "overset" else "munder", self.group(), mark), False
        if name == "boxed":  # a border by style: browsers do not draw MathML's <menclose>
            return _tag("mrow", self.group(), style="border:1px solid;padding:0 2px"), False
        if name == "mspace":
            written = self.raw_group().strip()
            amount = written.removesuffix("mu")
            if amount == written or not amount.isascii() or not amount.isdigit() or len(amount) > 3:
                raise UnsupportedLatex("a space that is not in mu")
            return _tag("mspace", width=f"{int(amount) / 18:.3f}em"), False
        if name == "\\":  # a line break outside a table
            return _tag("mspace", linebreak="newline", width="1em"), False
        if name in ("text", "textrm", "mbox"):
            return self.text(self.raw_group()), False
        if name == "operatorname":
            start = self.i
            raw = self.raw_group()
            if not any(c in raw for c in "\\^_{"):
                return _leaf("mi", raw, mathvariant="normal"), False
            self.i = start  # a degree sign or another command inside: read it as mathematics
            return _tag("mstyle", self.group(), mathvariant="normal"), False
        if name in _VARIANTS:
            return _tag("mstyle", self.group(), mathvariant=_VARIANTS[name]), False
        if name == "left":
            return self.fenced(), False
        if name == "begin":
            return self.environment(self.raw_group()), False
        raise UnsupportedLatex(f"\\{name}")

    def text(self, raw: str) -> str:
        raw = raw.replace("{\\AA}", "Å").replace("\\AA", "Å")
        for written, meant in _TEXT_ESCAPES.items():
            raw = raw.replace(written, "\x00" + str(ord(meant)) + "\x00")
        if any(c in raw for c in "\\{}$"):
            raise UnsupportedLatex("a command inside \\text")
        parts = raw.split("\x00")
        plain = "".join(chr(int(p)) if n % 2 else p for n, p in enumerate(parts))
        return _leaf("mtext", plain)

    def delimiter(self) -> str:
        self.space()
        if self.end():
            raise UnsupportedLatex("a missing bracket")
        if self.s[self.i] == "\\":
            written = "\\" + self.command()
        else:
            written = self.s[self.i]
            self.i += 1
        if written not in _DELIMITERS:
            raise UnsupportedLatex(f"the bracket {written}")
        return _DELIMITERS[written]

    def fenced(self) -> str:
        opening = self.delimiter()
        inside = self.sequence(("right", "middle"))
        while self.peek_command() == "middle":
            self.command()
            between = self.delimiter()
            inside.append(_leaf("mo", between, stretchy="true"))
            inside += self.sequence(("right", "middle"))
        if self.peek_command() != "right":
            raise UnsupportedLatex("\\left without \\right")
        self.command()
        closing = self.delimiter()
        return _tag(
            "mrow",
            _leaf("mo", opening, stretchy="true") if opening else "",
            *inside,
            _leaf("mo", closing, stretchy="true") if closing else "",
        )

    def environment(self, name: str) -> str:
        if name not in _ENVIRONMENTS:
            raise UnsupportedLatex(f"the environment {name}")
        # Array columns are shown centred. Anything else in the style (rules, @{=}) would be lost.
        if name == "array" and not set(self.raw_group()) <= set("lcr "):
            raise UnsupportedLatex("an array column style")
        rows: list[str] = []
        cells: list[str] = []
        while True:
            cells.append(_tag("mtd", *self.sequence(("&", "\\", "end"))))
            following = self.peek_command()
            if not self.end() and self.s[self.i] == "&":
                self.i += 1
                continue
            if following == "\\":
                self.command()
                rows.append(_tag("mtr", *cells))
                cells = []
                continue
            if following == "end":
                self.command()
                if self.raw_group() != name:
                    raise UnsupportedLatex("\\begin and \\end that do not match")
                break
            raise UnsupportedLatex(f"\\begin{{{name}}} without \\end")
        if cells != [_tag("mtd")]:  # a trailing \\ makes no extra row
            rows.append(_tag("mtr", *cells))
        table = _tag("mtable", *rows)
        opening, closing = _ENVIRONMENTS[name]
        if not opening and not closing:
            return table
        return _tag(
            "mrow",
            _leaf("mo", opening, stretchy="true"),
            table,
            _leaf("mo", closing, stretchy="true") if closing else "",
        )


def latex_to_mathml(source: str, *, block: bool = False) -> str:
    """``source`` as one ``<math>`` element, or ``UnsupportedLatex``."""
    if len(source) > MAX_INPUT_CHARS:
        raise UnsupportedLatex("the equation is too long")
    parser = _Parser(source.replace("\xad", ""))  # a soft hyphen shows nothing
    items = parser.sequence(())
    attributes = {"xmlns": "http://www.w3.org/1998/Math/MathML"}
    if block:
        attributes["display"] = "block"
    return _tag("math", *items, **attributes)
