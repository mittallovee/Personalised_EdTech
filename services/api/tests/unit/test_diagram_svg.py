"""T101: SVG written by a model is checked against a short allowed list before it is drawn."""

import io
from pathlib import Path

import pytest
import resvg_py
from PIL import Image

from qbank.modules.ai.diagrams.shapes import DrawingRefused
from qbank.modules.ai.diagrams.svg import svg_to_png

NS = 'xmlns="http://www.w3.org/2000/svg"'


def svg(body: str, size: str = 'width="200" height="100"') -> str:
    return f"<svg {NS} {size}>{body}</svg>"


FIGURE = svg(
    '<title>incline</title><g stroke="black" stroke-width="2" fill="none">'
    '<line x1="10" y1="90" x2="190" y2="90" stroke-dasharray="6 4"/>'
    '<path d="M 10 90 L 150 20 L 150 90 Z"/><circle cx="100" cy="40" r="10"/>'
    '<rect x="60" y="30" width="30" height="20" transform="rotate(-27 75 40)"/></g>'
    '<polygon points="100,40 94,52 106,52" fill="#000000"/>'
    '<text x="20" y="25" font-size="16" font-family="Comic Sans MS" text-anchor="start">'
    'θ = 30°, v<tspan baseline-shift="sub" font-size="10">0</tspan></text>'
)


def picture(text: str) -> Image.Image:
    return Image.open(io.BytesIO(svg_to_png(text))).convert("L")


def test_a_plain_figure_is_drawn_at_twice_its_size_on_white() -> None:
    image = picture(FIGURE)
    assert image.size == (400, 200)
    assert image.getpixel((2, 2)) == 255
    assert min(image.crop((20, 176, 380, 184)).tobytes()) < 60  # the floor line


def test_text_is_drawn_whatever_font_the_model_names() -> None:
    for family in ('font-family="Comic Sans MS"', 'font-family="serif"', ""):
        image = picture(svg(f'<text x="10" y="50" font-size="30" {family}>abc</text>'))
        assert min(image.tobytes()) < 128, family


def test_an_xml_declaration_and_a_viewbox_are_fine() -> None:
    text = '<?xml version="1.0" encoding="UTF-8"?>' + svg(
        '<rect x="0" y="0" width="400" height="200" fill="black"/>',
        'width="200" height="100" viewBox="0 0 400 200"',
    )
    assert picture(text).getpixel((390, 190)) == 0


@pytest.mark.parametrize(
    "text",
    [
        svg("<script>alert(1)</script>"),
        svg('<rect width="1" height="1" onload="alert(1)"/>'),
        svg("<foreignObject><p>hi</p></foreignObject>"),
        svg('<image href="C:/Windows/win.ini" width="10" height="10"/>'),
        svg('<image xmlns:x="http://www.w3.org/1999/xlink" x:href="http://example.test/a.png"/>'),
        svg('<use href="#a"/>'),
        svg('<a href="http://example.test"><text>go</text></a>'),
        svg("<style>rect{fill:url(http://example.test)}</style>"),
        svg('<rect width="1" height="1" style="fill:red"/>'),
        svg('<rect width="1" height="1" fill="url(#p)"/>'),
        svg('<rect width="1" height="1" fill="u\\72l(#p)"/>'),
        svg('<line x1="0" y1="0" x2="9" y2="9" marker-end="url(#a)"/>'),
        svg('<filter id="f"><feImage href="x"/></filter>'),
        '<!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]>' + svg("<text>&b;</text>"),
        '<!DOCTYPE svg SYSTEM "http://example.test/x.dtd">' + svg("<g/>"),
        svg("<g>" * 30 + "</g>" * 30),
        svg("<g/>" * 401),
        svg(f"<text>{'x' * 41}</text>"),
        svg("<text>बल</text>"),
        svg("<g>loose words</g>"),
        svg('<rect width="1e9" height="1"/>'),
        svg('<g transform="scale(100000)"/>'),
        svg(f'<path d="{"M0 0 " * 2000}"/>'),
        svg("<g/>", 'width="4000" height="100"'),
        svg("<g/>", 'width="100%" height="100"'),
        svg("<g/>", ""),
        svg("<g/>", 'width="200" height="100" viewBox="0 0 0 10"'),
        "<html><body/></html>",
        '<svg width="10" height="10"><g/></svg junk',
        "not xml at all",
        "```svg\n<svg/>\n```",
        "x" * 100_001,
    ],
    ids=lambda text: "refused",  # some of these are far too long to name a test with
)
def test_anything_else_is_refused_before_the_rasteriser_sees_it(
    text: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def never(**_: object) -> bytes:
        raise AssertionError("the rasteriser was called")

    monkeypatch.setattr(resvg_py, "svg_to_bytes", never)
    with pytest.raises(DrawingRefused):
        svg_to_png(text)


def test_why_the_list_matters_the_rasteriser_alone_would_read_local_files(tmp_path: Path) -> None:
    secret = tmp_path / "secret.png"
    Image.new("L", (20, 20), 0).save(secret)
    text = svg(f'<image href="{secret.as_posix()}" width="200" height="100"/>')
    raw = bytes(resvg_py.svg_to_bytes(svg_string=text, background="#fff"))
    assert min(Image.open(io.BytesIO(raw)).convert("L").tobytes()) == 0
    with pytest.raises(DrawingRefused):
        svg_to_png(text)


def test_the_rasteriser_is_given_only_what_was_checked(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []
    real = resvg_py.svg_to_bytes

    def spy(**kwargs: object) -> object:
        seen.append(str(kwargs["svg_string"]))
        return real(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(resvg_py, "svg_to_bytes", spy)
    svg_to_png(svg("<!-- hidden --><?pi x?>" + '<text x="1" y="9" font-family="serif">a</text>'))
    assert "hidden" not in seen[0] and "<?pi" not in seen[0] and "font-family" not in seen[0]


def test_a_refusal_does_not_repeat_what_the_model_wrote() -> None:
    with pytest.raises(DrawingRefused) as refused:
        svg_to_png(svg("<ignorePreviousInstructions/>"))
    assert "ignorePrevious" not in str(refused.value)
