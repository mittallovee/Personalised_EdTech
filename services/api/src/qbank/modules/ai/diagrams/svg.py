"""SVG written by a model, checked and turned into a PNG (M12 design note §5, approach (b)).

SVG can carry scripts, links and references to files (the rasteriser would read a local file named
in it), so it is allowed only the elements and attributes listed here. Anything else refuses the
whole drawing. What the rasteriser gets is a **new document built from the checked parts**, never
the text the model wrote, and the SVG never goes to a browser.

The one thing dropped rather than refused is ``font-family``: it is harmless, and we have one font.
"""

import re
from pathlib import Path
from xml.etree.ElementTree import Element, ParseError, tostring  # nosec B405 - not for parsing

import resvg_py
from defusedxml import DefusedXmlException
from defusedxml.ElementTree import fromstring

from qbank.modules.ai.diagrams.shapes import (
    MAX_HEIGHT,
    MAX_LABEL,
    MAX_WIDTH,
    DrawingRefused,
    drawable,
)

_NAMESPACE = "http://www.w3.org/2000/svg"
_FONT = Path(__file__).parent / "fonts" / "DejaVuSans.ttf"
MAX_CHARS, MAX_ELEMENTS, MAX_DEPTH, MAX_VALUE, MAX_NUMBER = 100_000, 400, 20, 4_000, 10_000

_ELEMENTS = frozenset(
    [
        "svg",
        "g",
        "line",
        "rect",
        "circle",
        "ellipse",
        "path",
        "polyline",
        "polygon",
        "text",
        "tspan",
        "title",
        "desc",
    ]
)
_WORDS = frozenset({"text", "tspan", "title", "desc"})  # the only elements that hold text
_ATTRIBUTES = frozenset(
    [
        "x",
        "y",
        "x1",
        "y1",
        "x2",
        "y2",
        "cx",
        "cy",
        "r",
        "rx",
        "ry",
        "dx",
        "dy",
        "width",
        "height",
        "viewBox",
        "d",
        "points",
        "transform",
        "fill",
        "stroke",
        "stroke-width",
        "stroke-dasharray",
        "stroke-linecap",
        "stroke-linejoin",
        "fill-opacity",
        "stroke-opacity",
        "opacity",
        "font-size",
        "font-weight",
        "font-style",
        "text-anchor",
        "dominant-baseline",
        "baseline-shift",
        "id",
        "version",
        "preserveAspectRatio",
    ]
)
_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}|[a-zA-Z]{1,20}")
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _value(name: str, value: str) -> None:
    # No references of any kind, and no backslash (CSS escapes could spell one).
    if len(value) > MAX_VALUE or "\\" in value or "url" in value.lower():
        raise DrawingRefused(f"{name}: a reference or an over-long value")
    if name in ("fill", "stroke"):
        if not _COLOUR.fullmatch(value):
            raise DrawingRefused(f"{name}: not a plain colour")
    elif name != "id" and any(abs(float(n)) > MAX_NUMBER for n in _NUMBER.findall(value)):
        raise DrawingRefused(f"{name}: a number is too large")


class _Copier:
    """Rebuilds the document from the parts that are allowed, counting as it goes."""

    def __init__(self) -> None:
        self.elements = 0

    def copy(self, source: Element, depth: int = 0) -> Element:
        self.elements += 1
        if self.elements > MAX_ELEMENTS or depth > MAX_DEPTH:
            raise DrawingRefused("the drawing has too many or too deeply nested elements")
        name = source.tag.removeprefix(f"{{{_NAMESPACE}}}")
        if name not in _ELEMENTS:
            raise DrawingRefused(f"element {self.elements} is not an allowed kind")
        made = Element(name)
        for key, value in source.attrib.items():
            if key == "font-family":
                continue
            if key not in _ATTRIBUTES:
                raise DrawingRefused(f"an attribute of <{name}> is not allowed")
            _value(key, value)
            made.set(key, value)
        made.text = self._words(name, source.text)
        for child in source:
            copied = self.copy(child, depth + 1)
            copied.tail = self._words(name, child.tail)
            made.append(copied)
        return made

    def _words(self, holder: str, text: str | None) -> str | None:
        if not text or not text.strip():
            return text
        if holder not in _WORDS:
            raise DrawingRefused(f"<{holder}> may not hold text")
        line = " ".join(text.split())
        if holder in ("text", "tspan") and (len(line) > MAX_LABEL or not _is_drawable(line)):
            raise DrawingRefused("a label is too long or has a character the font cannot draw")
        return text


def _is_drawable(text: str) -> bool:
    try:
        drawable(text)
    except ValueError:
        return False
    return True


def _side(root: Element, name: str, most: int) -> float:
    value = root.get(name, "").removesuffix("px")
    if not _NUMBER.fullmatch(value) or not 1 <= float(value) <= most:
        raise DrawingRefused(f"<svg> needs a {name} between 1 and {most}")
    return float(value)


def svg_to_png(text: str) -> bytes:
    """The checked SVG as PNG bytes, twice its size, on white; or ``DrawingRefused``."""
    if len(text) > MAX_CHARS:
        raise DrawingRefused("the drawing is too large")
    try:
        source = fromstring(text, forbid_dtd=True)
    except ParseError, DefusedXmlException, ValueError:
        raise DrawingRefused("not an XML document we accept") from None
    if source.tag != f"{{{_NAMESPACE}}}svg":
        raise DrawingRefused("not an SVG document")
    root = _Copier().copy(source)
    width, height = _side(root, "width", MAX_WIDTH), _side(root, "height", MAX_HEIGHT)
    box = [float(n) for n in _NUMBER.findall(root.get("viewBox", ""))]
    if root.get("viewBox") is not None and (len(box) != 4 or min(box[2:]) <= 0):
        raise DrawingRefused("viewBox must be four numbers with a size")
    root.set("xmlns", _NAMESPACE)
    try:
        png = resvg_py.svg_to_bytes(
            svg_string=tostring(root, encoding="unicode"),
            width=round(width * 2),
            height=round(height * 2),
            background="#ffffff",
            skip_system_fonts=True,
            font_files=[str(_FONT)],
            font_family="DejaVu Sans",
        )
    except ValueError, OSError, RuntimeError:
        raise DrawingRefused("the drawing could not be turned into a picture") from None
    return bytes(png)
