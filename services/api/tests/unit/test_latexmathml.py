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
        r"\begin{tabular}{c} a \end{tabular}",
        "a & b",
        "a $ b",
        "a \x00 b",
        r"\cancel{x}",  # printing x without the stroke would change the meaning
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


@pytest.mark.parametrize(
    "source",
    [
        # A command inside a cell is not the end of the row.
        r"\left\{ \begin{matrix}\frac{\sin x}{x}, & x\ne0 \\ 1, & x=0\end{matrix} \right.",
        r"\left( \begin{matrix}4 & \alpha \\ -5 & 0\end{matrix} \right)",
        r"\begin{array}{l}\left( i \right)alc.KOH \\ \left( ii \right)NaNH_{2}\end{array}",
        r"\frac{1}{\sqrt{\{x\}}} + x_{\{531\}}",
    ],
)
def test_commands_and_escaped_braces_inside_cells_and_groups(source: str) -> None:
    root = ElementTree.fromstring(latex_to_mathml(source))
    assert "\\" not in "".join(root.itertext())


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # The dashes and signs the dataset types as characters.
        ("s^{–1}", "<msup><mi>s</mi><mrow><mo>−</mo><mn>1</mn></mrow></msup>"),
        ("a − b", "<mi>a</mi><mo>−</mo><mi>b</mi>"),
        ("H_{\xad2}", "<msub><mi>H</mi><mn>2</mn></msub>"),  # a soft hyphen shows nothing
        ("A∣B→C∈D", "<mi>A</mi><mo>∣</mo><mi>B</mi><mo>→</mo><mi>C</mi><mo>∈</mo><mi>D</mi>"),
        ("90°", "<mn>90</mn><mo>°</mo>"),
        # Primes, typed as such, with a letter before them or not.
        ("'a'", "<mo>′</mo><msup><mi>a</mi><mo>′</mo></msup>"),
        ('f"(0)', "<msup><mi>f</mi><mo>″</mo></msup><mo>(</mo><mn>0</mn><mo>)</mo>"),
        (r"\square", "<mo>□</mo>"),
        (r"\vdots … ½", "<mo>⋮</mo><mo>…</mo><mo>½</mo>"),
        (r"\mathcal{E}", '<mstyle mathvariant="script"><mi>E</mi></mstyle>'),
        (r"\boxed{x}", '<mrow style="border:1px solid;padding:0 2px"><mi>x</mi></mrow>'),
        (r"\underbrace{a}_{n}", "<munder><munder><mi>a</mi><mo>⏟</mo></munder><mi>n</mi></munder>"),
        (r"\overbrace{a}^{n}", "<mover><mover><mi>a</mi><mo>⏞</mo></mover><mi>n</mi></mover>"),
        (r"\overset{a}{=}", "<mover><mo>=</mo><mi>a</mi></mover>"),
        (r"\underset{a}{=}", "<munder><mo>=</mo><mi>a</mi></munder>"),
        (r"\lbrack x\rbrack", "<mo>[</mo><mi>x</mi><mo>]</mo>"),
        (r"a\mspace{9mu}b", '<mi>a</mi><mspace width="0.500em"></mspace><mi>b</mi>'),
        (r"\AA", "<mi>Å</mi>"),
        (r"\text{{\AA}}", "<mtext>Å</mtext>"),
        (r"a \\ b", '<mi>a</mi><mspace linebreak="newline" width="1em"></mspace><mi>b</mi>'),
        (
            r"\left| x \middle| y \right.",
            '<mrow><mo stretchy="true">|</mo><mi>x</mi><mo stretchy="true">|</mo><mi>y</mi></mrow>',
        ),
    ],
)
def test_more_of_what_the_dataset_writes(source: str, expected: str) -> None:
    assert inner(source) == expected


@pytest.mark.parametrize(
    "source",
    [
        r"\boxed" * 333 + "1",  # commands without braces still nest
        r"\mspace{" + "9" * 400 + "mu}",
        r"\begin{array}{c@{=}c}x&1\end{array}",  # the column style carries the "="
        r"\begin{array}{c|c}a&b\end{array}",
    ],
)
def test_input_that_would_crash_or_change_meaning_is_refused(source: str) -> None:
    with pytest.raises(UnsupportedLatex):
        latex_to_mathml(source)


def test_the_labels_of_an_equilibrium_arrow_stay_on_the_arrow() -> None:
    assert inner(r"A\xrightleftharpoons[k]{c}B") == (
        '<mi>A</mi><munderover><mo stretchy="true">⇌</mo><mi>k</mi><mi>c</mi></munderover>'
        "<mi>B</mi>"
    )
    assert inner(r"A\xrightleftharpoons B") == "<mi>A</mi><mo>⇌</mo><mi>B</mi>"
