"""Q-06: LaTeX to MathML."""

# ruff: noqa: RUF001 - the expected MathML holds the real minus sign

import re
from pathlib import Path

import pytest
from defusedxml import ElementTree

from qbank.core.latexmathml import UnsupportedLatex, latex_to_mathml

_CORPUS = Path(__file__).parents[1] / "fixtures" / "equations_export" / "latex_corpus.txt"
CORPUS = [line for line in _CORPUS.read_text(encoding="utf-8").splitlines() if line]


@pytest.mark.parametrize("source", CORPUS)
def test_every_corpus_equation_becomes_well_formed_mathml(source: str) -> None:
    root = ElementTree.fromstring(latex_to_mathml(source))
    assert root.tag == "{http://www.w3.org/1998/Math/MathML}math"
    assert "\\" not in "".join(root.itertext())  # no command is left as text


def inner(source: str) -> str:
    return latex_to_mathml(source).split(">", 1)[1].rsplit("</math>", 1)[0]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (r"\frac{a}{2}", "<mfrac><mi>a</mi><mn>2</mn></mfrac>"),
        (r"x_{1}^{2}", "<msubsup><mi>x</mi><mn>1</mn><mn>2</mn></msubsup>"),
        (r"\sqrt[3]{x}", "<mroot><mi>x</mi><mn>3</mn></mroot>"),
        (r"\sum_{1}^{n}", "<munderover><mo>∑</mo><mn>1</mn><mi>n</mi></munderover>"),
        (r"\vec{F}", '<mover accent="true"><mi>F</mi><mo>→</mo></mover>'),
        (
            r"A \xrightarrow{\Delta} B",
            '<mi>A</mi><mover><mo stretchy="true">→</mo><mi>Δ</mi></mover><mi>B</mi>',
        ),
        (
            r"\xrightarrow[cat]{heat}",
            '<munderover><mo stretchy="true">→</mo><mrow><mi>c</mi><mi>a</mi><mi>t</mi></mrow>'
            "<mrow><mi>h</mi><mi>e</mi><mi>a</mi><mi>t</mi></mrow></munderover>",
        ),
        ("9.8 - 1", "<mn>9.8</mn><mo>−</mo><mn>1</mn>"),
        (r"a < b", "<mi>a</mi><mo>&lt;</mo><mi>b</mi>"),
        (r"\text{a & <b>}", "<mtext>a &amp; &lt;b&gt;</mtext>"),
    ],
)
def test_shapes(source: str, expected: str) -> None:
    assert inner(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        r"\input{secret}",
        r"\href{http://x}{y}",
        r"\frac{a}",
        r"{a",
        r"a}",
        r"\left( a",
        r"\begin{array}{c} a \end{array}",
        "a & b",
        "{" * 40 + "}" * 40,
    ],
)
def test_what_it_does_not_know_is_refused(source: str) -> None:
    with pytest.raises(UnsupportedLatex):
        latex_to_mathml(source)


@pytest.mark.parametrize(
    "source",
    [r"25\operatorname{^{\circ}C}", r"\operatorname{\pi } r", r"\operatorname{log_{10}} 100"],
)
def test_mathematics_inside_operatorname_is_read_not_printed_as_code(source: str) -> None:
    written = latex_to_mathml(source)
    shown = re.sub(r"<[^>]+>", "", written)
    assert not set("\\^_{}") & set(shown), shown
