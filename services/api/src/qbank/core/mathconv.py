"""Equations from Word (OMML) and from the web (MathML) as LaTeX (M9 9c and 9d, D-06, ADR-0029).

Small, plain Python with no program to run and nothing to install: a tree of elements in, a string
of LaTeX out. It handles what physics and mathematics papers use (fractions, powers and indices,
roots, sums and integrals, brackets, limits, accents, matrices, Greek letters and operators); a
construct it does not know **stops the conversion** (``Unsupported``) instead of being guessed, so
the caller can keep the equation as flagged text exactly as before.

Safe by construction: the output is built only from the commands written in this file and from the
characters of the input **after** each has been mapped or escaped, so no input can write a command
of its own; the XML of a pasted equation is read with ``defusedxml`` (no entities, no external
files) and bounded in size, depth and number of elements.
"""

# ruff: noqa: RUF001 - the tables below are exactly the look-alike characters Word and the web send

import re
from xml.etree.ElementTree import Element  # nosec B405 - a type only; parsing uses defusedxml

from defusedxml import ElementTree as SafeET

MAX_INPUT_CHARS = 20_000
MAX_ELEMENTS = 2_000
MAX_DEPTH = 40
MAX_OUTPUT_CHARS = 6_000

_M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
_MATHML = "{http://www.w3.org/1998/Math/MathML}"


class Unsupported(Exception):
    """A construct this converter does not know: the equation is not converted at all."""


# --- Characters ---------------------------------------------------------------------------------

_GREEK = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "ϵ": "epsilon",
    "ζ": "zeta", "η": "eta", "θ": "theta", "ϑ": "vartheta", "ι": "iota", "κ": "kappa",
    "λ": "lambda", "μ": "mu", "ν": "nu", "ξ": "xi", "π": "pi", "ρ": "rho", "σ": "sigma",
    "ς": "varsigma", "τ": "tau", "υ": "upsilon", "φ": "phi", "ϕ": "varphi", "χ": "chi",
    "ψ": "psi", "ω": "omega", "Γ": "Gamma", "Δ": "Delta", "Θ": "Theta", "Λ": "Lambda",
    "Ξ": "Xi", "Π": "Pi", "Σ": "Sigma", "Φ": "Phi", "Ψ": "Psi", "Ω": "Omega",
    "µ": "mu",
}  # fmt: skip
_SYMBOLS = {
    "×": "\\times", "·": "\\cdot", "⋅": "\\cdot", "±": "\\pm", "∓": "\\mp", "÷": "\\div",
    "≤": "\\le", "≥": "\\ge", "≠": "\\ne", "≈": "\\approx", "∼": "\\sim", "≃": "\\simeq",
    "≡": "\\equiv", "∝": "\\propto", "∞": "\\infty", "∂": "\\partial", "∇": "\\nabla",
    "→": "\\to", "←": "\\leftarrow", "↔": "\\leftrightarrow", "⇒": "\\Rightarrow",
    "⇐": "\\Leftarrow", "⇔": "\\Leftrightarrow", "⟶": "\\longrightarrow", "↑": "\\uparrow",
    "↓": "\\downarrow", "∈": "\\in", "∉": "\\notin", "⊂": "\\subset", "⊃": "\\supset",
    "⊆": "\\subseteq", "⊇": "\\supseteq", "∪": "\\cup", "∩": "\\cap", "∅": "\\emptyset",
    "∀": "\\forall", "∃": "\\exists", "∴": "\\therefore", "∵": "\\because", "°": "^{\\circ}",
    "ℏ": "\\hbar", "ℓ": "\\ell", "′": "'", "″": "''", "−": "-", "–": "-", "—": "-",
    "⊥": "\\perp", "∥": "\\parallel", "∠": "\\angle", "△": "\\triangle", "…": "\\ldots",
    "⋯": "\\cdots", "√": "\\surd", "∑": "\\sum", "∏": "\\prod", "∫": "\\int", "∬": "\\iint",
    "∭": "\\iiint", "∮": "\\oint", "∗": "*", "⟨": "\\langle", "⟩": "\\rangle", "∘": "\\circ",
    "⊗": "\\otimes", "⊕": "\\oplus", "≪": "\\ll", "≫": "\\gg", "≅": "\\cong", "⋆": "\\star",
    "ℝ": "\\mathbb{R}", "ℕ": "\\mathbb{N}", "ℤ": "\\mathbb{Z}", "ℚ": "\\mathbb{Q}",
    "ℂ": "\\mathbb{C}", " ": "\\ ", " ": "\\,", " ": "\\ ", " ": "\\;",
}  # fmt: skip
_PLAIN_SPECIAL = {
    "\\": "\\backslash ", "{": "\\{", "}": "\\}", "%": "\\%", "&": "\\&", "#": "\\#",
    "$": "\\$", "_": "\\_", "^": "\\wedge ", "~": "\\sim ",
}  # fmt: skip
_FUNCTIONS = frozenset(
    [
        "sin",
        "cos",
        "tan",
        "cot",
        "sec",
        "csc",
        "arcsin",
        "arccos",
        "arctan",
        "sinh",
        "cosh",
        "tanh",
        "coth",
        "log",
        "ln",
        "lg",
        "exp",
        "lim",
        "max",
        "min",
        "sup",
        "inf",
        "det",
        "dim",
        "ker",
        "deg",
        "gcd",
        "arg",
        "Pr",
        "hom",
    ]
)
_ACCENTS = {
    "̂": "hat", "^": "hat", "ˆ": "hat", "̃": "tilde", "~": "tilde", "˜": "tilde",
    "̄": "bar", "¯": "bar", "‾": "bar", "̇": "dot", "˙": "dot",
    "̈": "ddot", "¨": "ddot", "⃗": "vec", "→": "vec", "̆": "breve",
    "˘": "breve", "̌": "check", "ˇ": "check",
}  # fmt: skip
_DELIMITERS = {
    "(": "(", ")": ")", "[": "[", "]": "]", "{": "\\{", "}": "\\}", "|": "|", "‖": "\\|",
    "⌊": "\\lfloor", "⌋": "\\rfloor", "⌈": "\\lceil", "⌉": "\\rceil", "⟨": "\\langle",
    "⟩": "\\rangle", "〈": "\\langle", "〉": "\\rangle", "": ".",
}  # fmt: skip
_NARY = {"∑": "\\sum", "∏": "\\prod", "∫": "\\int", "∬": "\\iint", "∭": "\\iiint", "∮": "\\oint",
         "⋃": "\\bigcup", "⋂": "\\bigcap"}  # fmt: skip
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200d\u2060-\u2064\ufeff]")


def _chars(text: str) -> str:
    """Characters of a run of math text as LaTeX: Greek and symbols mapped, specials escaped."""
    out: list[str] = []
    for ch in _CONTROL.sub("", text):
        if ch in _GREEK:
            out.append(f"\\{_GREEK[ch]} ")
        elif ch in _SYMBOLS:
            out.append(_SYMBOLS[ch] + (" " if _SYMBOLS[ch].startswith("\\") else ""))
        elif ch in _PLAIN_SPECIAL:
            out.append(_PLAIN_SPECIAL[ch])
        elif ch.isascii() or ch.isalpha() or ch.isdigit():
            out.append(ch)
        else:
            raise Unsupported(f"the character U+{ord(ch):04X}")
    return "".join(out).strip() if out else ""


_TEXT_SPECIAL = {
    "\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "%": "\\%", "&": "\\&", "#": "\\#",
    "$": "\\$", "_": "\\_", "^": "\\textasciicircum{}", "~": "\\textasciitilde{}",
}  # fmt: skip


def _word(text: str) -> str:
    """A run of upright text: ``\\text{...}`` with every special character escaped."""
    cleaned = _CONTROL.sub("", text).replace("\u00a0", " ")
    return "\\text{" + "".join(_TEXT_SPECIAL.get(ch, ch) for ch in cleaned) + "}"


def _group(latex: str) -> str:
    """A script or an argument in braces; a single character needs none, but braces are harmless."""
    return "{" + latex + "}"


def _fenced(left: str, right: str, items: list[str], sep: str) -> str:
    opening = _DELIMITERS.get(left)
    closing = _DELIMITERS.get(right)
    if opening is None or closing is None:
        raise Unsupported("an unknown bracket")
    sep_latex = _chars(sep) if sep else ","
    return f"\\left{opening} " + f" {sep_latex} ".join(items) + f" \\right{closing}"


def _check_size(output: str) -> str:
    if len(output) > MAX_OUTPUT_CHARS:
        raise Unsupported("the equation is too long")
    return output


# --- OMML (Word) --------------------------------------------------------------------------------


def _local(element: Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _child(element: Element, name: str) -> Element | None:
    return element.find(f"{_M}{name}")


def _val(element: Element | None, name: str, default: str = "") -> str:
    """The value of a property such as ``<m:chr m:val="∑"/>`` inside ``element``."""
    if element is None:
        return default
    node = element.find(f"{_M}{name}")
    if node is None:
        return default
    return node.get(f"{_M}val", default)


def _omml_seq(parent: Element | None) -> str:
    """The contents of an element (``m:e``, ``m:num``, ``m:sup``...) as LaTeX."""
    if parent is None:
        return ""
    out: list[str] = []
    for child in parent:
        name = _local(child)
        if name.endswith("Pr"):
            continue  # properties are read by the element they belong to
        out.append(_omml_node(child))
    return " ".join(part for part in out if part)


def _omml_run(run: Element) -> str:
    text = "".join(t.text or "" for t in run.findall(f"{_M}t"))
    properties = _child(run, "rPr")
    style = _val(properties, "sty")
    plain = _val(properties, "nor") in ("1", "on", "true") or style == "p"
    if _val(properties, "nor") in ("1", "on", "true"):
        return _word(text)
    body = _chars(text)
    if not body:
        return ""
    if text in _FUNCTIONS:
        return f"\\{text}"
    if plain and len(text) > 1 and text.isalpha():
        return f"\\mathrm{{{text}}}"
    if style in ("b", "bi") and text.isalpha():
        return f"\\mathbf{{{text}}}"
    return body


def _omml_node(node: Element) -> str:
    name = _local(node)
    match name:
        case "r":
            return _omml_run(node)
        case "oMath" | "e" | "num" | "den" | "sub" | "sup" | "lim" | "deg" | "fName":
            return _omml_seq(node)
        case "f":
            kind = _val(_child(node, "fPr"), "type", "bar")
            num, den = _omml_seq(_child(node, "num")), _omml_seq(_child(node, "den"))
            if kind == "noBar":
                return f"\\binom{_group(num)}{_group(den)}"
            if kind == "lin":
                return f"{num} / {den}"
            return f"\\frac{_group(num)}{_group(den)}"
        case "sSup":
            return f"{_base(node)}^{_group(_omml_seq(_child(node, 'sup')))}"
        case "sSub":
            return f"{_base(node)}_{_group(_omml_seq(_child(node, 'sub')))}"
        case "sSubSup":
            sub, sup = _omml_seq(_child(node, "sub")), _omml_seq(_child(node, "sup"))
            return f"{_base(node)}_{_group(sub)}^{_group(sup)}"
        case "sPre":
            sub, sup = _omml_seq(_child(node, "sub")), _omml_seq(_child(node, "sup"))
            return f"{{}}_{_group(sub)}^{_group(sup)} {_base(node)}"
        case "rad":
            hidden = _val(_child(node, "radPr"), "degHide") in ("1", "on", "true")
            degree = _omml_seq(_child(node, "deg"))
            body = _omml_seq(_child(node, "e"))
            return (
                f"\\sqrt{body and _group(body)}"
                if hidden or not degree
                else (f"\\sqrt[{degree}]{_group(body)}")
            )
        case "nary":
            properties = _child(node, "naryPr")
            symbol = _val(properties, "chr", "∫")
            command = _NARY.get(symbol)
            if command is None:
                raise Unsupported("an unknown big operator")
            sub = (
                ""
                if _val(properties, "subHide") in ("1", "on", "true")
                else _omml_seq(_child(node, "sub"))
            )
            sup = (
                ""
                if _val(properties, "supHide") in ("1", "on", "true")
                else _omml_seq(_child(node, "sup"))
            )
            scripts = (f"_{_group(sub)}" if sub else "") + (f"^{_group(sup)}" if sup else "")
            return f"{command}{scripts} {_omml_seq(_child(node, 'e'))}".strip()
        case "d":
            properties = _child(node, "dPr")
            left = _val(properties, "begChr", "(")
            right = _val(properties, "endChr", ")")
            sep = _val(properties, "sepChr", ",")
            elements = node.findall(f"{_M}e")
            items = [_omml_seq(e) for e in elements]
            if (left, right) == ("(", ")") and len(items) == 1 and items[0].startswith("\\binom"):
                return items[0]  # Word draws a binomial as a bar-less fraction in brackets
            return _fenced(left, right, items, sep)
        case "func":
            function = _omml_seq(_child(node, "fName"))
            return f"{_function_name(function)} {_omml_seq(_child(node, 'e'))}".strip()
        case "limLow":
            return f"{_limit_base(node)}_{_group(_omml_seq(_child(node, 'lim')))}"
        case "limUpp":
            return f"{_limit_base(node)}^{_group(_omml_seq(_child(node, 'lim')))}"
        case "acc":
            mark = _val(_child(node, "accPr"), "chr", "̂")
            command = _ACCENTS.get(mark)
            if command is None:
                raise Unsupported("an unknown accent")
            return f"\\{command}{_group(_omml_seq(_child(node, 'e')))}"
        case "bar":
            position = _val(_child(node, "barPr"), "pos", "top")
            command = "underline" if position == "bot" else "overline"
            return f"\\{command}{_group(_omml_seq(_child(node, 'e')))}"
        case "box" | "phant":
            return _omml_seq(_child(node, "e"))
        case "m":
            rows = [
                " & ".join(_omml_seq(cell) for cell in row.findall(f"{_M}e"))
                for row in node.findall(f"{_M}mr")
            ]
            return "\\begin{matrix} " + " \\\\ ".join(rows) + " \\end{matrix}"
        case "eqArr":
            rows = [_omml_seq(cell) for cell in node.findall(f"{_M}e")]
            return "\\begin{aligned} " + " \\\\ ".join(rows) + " \\end{aligned}"
        case _:
            raise Unsupported(f"the element {name}")


def _base(node: Element) -> str:
    base = _omml_seq(_child(node, "e"))
    return _group(base) if " " in base else (base or "{}")


def _limit_base(node: Element) -> str:
    base = _omml_seq(_child(node, "e"))
    if re.fullmatch(r"[A-Za-z]+", base) and base in _FUNCTIONS:
        return f"\\{base}"
    return _group(base) if " " in base else base


def _function_name(latex: str) -> str:
    name = latex.replace("\\mathrm{", "").replace("}", "").strip()
    if name in _FUNCTIONS:
        return f"\\{name}"
    if re.fullmatch(r"[A-Za-z]+", name):
        return f"\\operatorname{{{name}}}"
    return latex


def omml_to_latex(element: Element) -> str:
    """One Word equation (``m:oMath``) as LaTeX, or ``Unsupported``."""
    if element.tag != f"{_M}oMath":
        raise Unsupported("not an equation")
    return _check_size(" ".join(_omml_seq(element).split()))


# --- MathML (the web) ---------------------------------------------------------------------------


def _mathml_children(node: Element) -> list[Element]:
    return [child for child in node if isinstance(child.tag, str)]


def _text_of(node: Element) -> str:
    return "".join(node.itertext())


def _mathml_seq(nodes: list[Element]) -> str:
    parts: list[str] = []
    index = 0
    while index < len(nodes):
        node = nodes[index]
        window = nodes[index : index + 3]
        if len(window) == 3 and _is_binomial(window):
            top, bottom = (_mathml_node(k) for k in _mathml_children(window[1]))
            parts.append(f"\\binom{_group(top)}{_group(bottom)}")
            index += 3
            continue
        text = _mathml_node(node)
        if text:
            parts.append(text)
        index += 1
    return " ".join(parts)


def _is_binomial(window: list[Element]) -> bool:
    """Brackets around a fraction without a bar are a binomial: ( n over k )."""
    opening, middle, closing = window
    return (
        opening.tag.rsplit("}", 1)[-1] == "mo"
        and _text_of(opening).strip() == "("
        and middle.tag.rsplit("}", 1)[-1] == "mfrac"
        and middle.get("linethickness") == "0"
        and closing.tag.rsplit("}", 1)[-1] == "mo"
        and _text_of(closing).strip() == ")"
    )


def _mathml_node(node: Element) -> str:
    name = node.tag.rsplit("}", 1)[-1]
    kids = _mathml_children(node)
    match name:
        case "math" | "mrow" | "mstyle" | "mpadded" | "mphantom" | "semantics" | "mtd":
            if name == "semantics" and kids:
                kids = kids[:1]  # the presentation; the annotations are other people's text
            return _mathml_seq(kids)
        case "annotation" | "annotation-xml":
            return ""
        case "mi":
            text = _text_of(node).strip()
            if len(text) > 1 and text.isalpha():
                return (
                    _function_name(f"\\mathrm{{{text}}}")
                    if text in _FUNCTIONS
                    else (f"\\mathrm{{{text}}}")
                )
            return _chars(text)
        case "mn":
            return _chars(_text_of(node).strip())
        case "mo":
            return _mathml_operator(_text_of(node).strip())
        case "mtext":
            return _word(_text_of(node))
        case "mspace":
            return "\\ "
        case "mfrac":
            top, bottom = _two(kids)
            if node.get("linethickness") == "0":
                return f"\\binom{_group(top)}{_group(bottom)}"
            return f"\\frac{_group(top)}{_group(bottom)}"
        case "msqrt":
            return f"\\sqrt{_group(_mathml_seq(kids))}"
        case "mroot":
            body, degree = _two(kids)
            return f"\\sqrt[{degree}]{_group(body)}"
        case "msup":
            base, sup = _two(kids)
            return f"{_wrap(base)}^{_group(sup)}"
        case "msub":
            base, sub = _two(kids)
            return f"{_wrap(base)}_{_group(sub)}"
        case "msubsup":
            if len(kids) != 3:
                raise Unsupported("a malformed element")
            base, sub, sup = (_mathml_node(k) for k in kids)
            return f"{_wrap(base)}_{_group(sub)}^{_group(sup)}"
        case "munder" | "mover":
            return _mathml_over_under(name, kids)
        case "munderover":
            if len(kids) != 3:
                raise Unsupported("a malformed element")
            base, under, over = (_mathml_node(k) for k in kids)
            return f"{_wrap(base)}_{_group(under)}^{_group(over)}"
        case "mfenced":
            opening, closing = node.get("open", "("), node.get("close", ")")
            separators = node.get("separators", ",")
            items = [_mathml_node(k) for k in kids]
            return _fenced(opening, closing, items, separators[:1])
        case "mtable":
            rows = []
            for row in kids:
                if row.tag.rsplit("}", 1)[-1] != "mtr":
                    raise Unsupported("a malformed table")
                rows.append(" & ".join(_mathml_node(cell) for cell in _mathml_children(row)))
            return "\\begin{matrix} " + " \\\\ ".join(rows) + " \\end{matrix}"
        case _:
            raise Unsupported(f"the element {name}")


def _two(kids: list[Element]) -> tuple[str, str]:
    if len(kids) != 2:
        raise Unsupported("a malformed element")
    return _mathml_node(kids[0]), _mathml_node(kids[1])


def _wrap(latex: str) -> str:
    return _group(latex) if " " in latex.strip() else (latex or "{}")


def _mathml_operator(text: str) -> str:
    if len(text) > 1 and text.isalpha():  # "sin", "lim": written as operators by some programs
        return f"\\{text}" if text in _FUNCTIONS else f"\\mathrm{{{text}}}"
    if text in ("(", ")", "[", "]", "|", ","):
        return text
    if text in _DELIMITERS and text:
        return _DELIMITERS[text]
    if text in _NARY:
        return _NARY[text]
    return _chars(text)


def _mathml_over_under(name: str, kids: list[Element]) -> str:
    if len(kids) != 2:
        raise Unsupported("a malformed element")
    base, mark = kids
    mark_text = _text_of(mark).strip()
    accent = _ACCENTS.get(mark_text) if name == "mover" and len(mark_text) == 1 else None
    if accent == "bar" and len(_text_of(base).strip()) > 1:
        accent = "overline"  # a bar over several characters covers all of them
    if accent:
        return f"\\{accent}{_group(_mathml_node(base))}"
    if name == "mover" and mark_text in ("¯", "‾", "―"):
        return f"\\overline{_group(_mathml_node(base))}"
    if name == "munder" and mark_text in ("_", "¯", "‾"):
        return f"\\underline{_group(_mathml_node(base))}"
    text_base = _text_of(base).strip()
    head = f"\\{text_base}" if text_base in _FUNCTIONS else _wrap(_mathml_node(base))
    script = "^" if name == "mover" else "_"
    return f"{head}{script}{_group(_mathml_node(mark))}"


def _depth_and_count(root: Element) -> tuple[int, int]:
    deepest, count = 0, 0
    stack = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        count += 1
        deepest = max(deepest, depth)
        if count > MAX_ELEMENTS or depth > MAX_DEPTH:
            break
        stack.extend((child, depth + 1) for child in node)
    return deepest, count


def mathml_to_latex(text: str) -> str:
    """Presentation MathML (as pasted from a web page or Word's "Copy as MathML") as LaTeX.

    Raises ``ValueError`` for text that is not safe or not MathML at all, and ``Unsupported`` for a
    construct it does not know.
    """
    if len(text) > MAX_INPUT_CHARS:
        raise ValueError("The pasted equation is too long.")
    try:
        root = SafeET.fromstring(text.strip(), forbid_dtd=True)
    except Exception:
        raise ValueError("This is not MathML.") from None
    if root.tag.rsplit("}", 1)[-1] != "math":
        raise ValueError("This is not MathML.")
    deepest, count = _depth_and_count(root)
    if count > MAX_ELEMENTS or deepest > MAX_DEPTH:
        raise ValueError("The pasted equation is too complicated.")
    return _check_size(" ".join(_mathml_node(root).split()))
