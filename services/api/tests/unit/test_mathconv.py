"""Equations from Word and from the web as LaTeX (M9 9c/9d, T80, ADR-0029)."""

import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from qbank.core.mathconv import (
    MAX_DEPTH,
    MAX_INPUT_CHARS,
    Unsupported,
    mathml_to_latex,
    omml_to_latex,
)

CORPUS = json.loads(
    (Path(__file__).parent.parent / "fixtures" / "equations" / "corpus.json").read_text("utf-8")
)
MATHML = 'xmlns="http://www.w3.org/1998/Math/MathML"'
OMML = 'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'


def mathml(body: str) -> str:
    return f"<math {MATHML}>{body}</math>"


def word(body: str) -> ET.Element:
    return ET.fromstring(f"<m:oMath {OMML}>{body}</m:oMath>")  # noqa: S314 - our own text


def run(text: str) -> str:
    return f"<m:r><m:t>{text}</m:t></m:r>"


# --- The evaluation corpus: every equation converts, and the answer stays as reviewed -----------


@pytest.mark.parametrize("row", CORPUS, ids=[row["source"][:40] for row in CORPUS])
def test_every_corpus_equation_converts_to_the_reviewed_latex(row: dict[str, str]) -> None:
    assert omml_to_latex(ET.fromstring(row["omml"])) == row["omml_latex"]  # noqa: S314
    assert mathml_to_latex(row["mathml"]) == row["mathml_latex"]
    assert "UNSUPPORTED" not in row["omml_latex"] + row["mathml_latex"]


# --- Known inputs, known outputs ----------------------------------------------------------------


def test_a_fraction_a_power_and_a_root_from_the_web() -> None:
    text = mathml(
        "<mfrac><mi>a</mi><mn>2</mn></mfrac><mo>+</mo><msqrt><mi>x</mi></msqrt>"
        "<mo>=</mo><msup><mi>e</mi><mrow><mi>i</mi><mi>π</mi></mrow></msup>"
    )
    assert mathml_to_latex(text) == "\\frac{a}{2} + \\sqrt{x} = e^{i \\pi}"


def test_a_word_fraction_a_power_and_a_sum() -> None:
    body = (
        f"<m:f><m:num>{run('1')}</m:num><m:den>{run('2')}</m:den></m:f>"
        f"{run('mv')}<m:sSup><m:e>{run('v')}</m:e><m:sup>{run('2')}</m:sup></m:sSup>"
        '<m:nary><m:naryPr><m:chr m:val="∑"/></m:naryPr>'
        f"<m:sub>{run('i=1')}</m:sub><m:sup>{run('n')}</m:sup><m:e>{run('x')}</m:e></m:nary>"
    )
    assert omml_to_latex(word(body)) == "\\frac{1}{2} mv v^{2} \\sum_{i=1}^{n} x"


def test_function_names_are_upright_commands() -> None:
    assert mathml_to_latex(mathml("<mo>sin</mo><mi>x</mi>")) == "\\sin x"
    assert mathml_to_latex(mathml("<mi>sin</mi><mi>x</mi>")) == "\\sin x"


def test_a_bar_over_two_letters_covers_both() -> None:
    text = mathml("<mover><mrow><mi>A</mi><mi>B</mi></mrow><mo>¯</mo></mover>")
    assert mathml_to_latex(text) == "\\overline{A B}"


def test_brackets_around_a_bar_less_fraction_are_a_binomial() -> None:
    text = mathml('<mo>(</mo><mfrac linethickness="0"><mi>n</mi><mi>k</mi></mfrac><mo>)</mo>')
    assert mathml_to_latex(text) == "\\binom{n}{k}"


def test_text_in_an_equation_is_escaped() -> None:
    assert mathml_to_latex(mathml("<mtext>50% of $5</mtext>")) == "\\text{50\\% of \\$5}"


def test_invisible_characters_are_dropped() -> None:
    assert omml_to_latex(word(run("x​"))) == "x"


# --- What it must not do ------------------------------------------------------------------------


def test_a_construct_it_does_not_know_stops_the_whole_conversion() -> None:
    with pytest.raises(Unsupported):
        omml_to_latex(word(f"{run('x')}<m:borderBox><m:e/></m:borderBox>"))
    with pytest.raises(Unsupported):
        mathml_to_latex(mathml("<mglyph/>"))


def test_a_character_it_cannot_map_stops_the_conversion_rather_than_being_guessed() -> None:
    with pytest.raises(Unsupported):
        omml_to_latex(word(run("☃")))


def test_the_input_cannot_write_a_command_of_its_own() -> None:
    out = mathml_to_latex(mathml("<mi>x</mi><mtext>\\input{/etc/passwd}</mtext>"))
    assert out == "x \\text{\\textbackslash{}input\\{/etc/passwd\\}}"
    assert mathml_to_latex(mathml("<mi>\\</mi>")) == "\\backslash"


def test_a_name_in_an_operator_cannot_become_a_command() -> None:
    assert mathml_to_latex(mathml("<mo>write18</mo>")) == "write18"  # letters, no backslash
    assert mathml_to_latex(mathml("<mo>input</mo>")) == "\\mathrm{input}"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "plain text",
        "<html><body>hi</body></html>",
        "<math",
        "<!DOCTYPE math [<!ENTITY x SYSTEM 'file:///etc/passwd'>]><math><mi>&x;</mi></math>",
        '<!DOCTYPE math [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]><math><mi>&b;</mi></math>',
    ],
)
def test_text_that_is_not_safe_mathml_is_refused(text: str) -> None:
    with pytest.raises(ValueError):
        mathml_to_latex(text)


def test_a_very_long_paste_is_refused_before_it_is_read() -> None:
    with pytest.raises(ValueError, match="too long"):
        mathml_to_latex(mathml("<mi>x</mi>" * MAX_INPUT_CHARS))


def test_a_deeply_nested_paste_is_refused_quickly() -> None:
    nested = "<mrow>" * (MAX_DEPTH + 5) + "<mi>x</mi>" + "</mrow>" * (MAX_DEPTH + 5)
    started = time.monotonic()
    with pytest.raises(ValueError, match="too complicated"):
        mathml_to_latex(mathml(nested))
    assert time.monotonic() - started < 1


def test_an_equation_with_too_many_parts_is_refused() -> None:
    with pytest.raises(ValueError):
        mathml_to_latex(mathml("<mi>x</mi>" * 2_500))


def test_an_output_that_would_be_huge_is_refused() -> None:
    body = "<mtext>" + "a" * 5_000 + "</mtext><mtext>" + "b" * 5_000 + "</mtext>"
    with pytest.raises(Unsupported):
        mathml_to_latex(mathml(body))


def test_only_an_equation_element_is_converted() -> None:
    with pytest.raises(Unsupported):
        omml_to_latex(ET.fromstring(f"<m:r {OMML}><m:t>x</m:t></m:r>"))  # noqa: S314
