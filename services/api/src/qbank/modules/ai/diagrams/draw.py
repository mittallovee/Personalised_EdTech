"""A checked drawing as a PNG: black on white, twice the canvas size.

It is painted at four times the canvas and scaled down, which smooths the edges. The font is
DejaVu Sans (``fonts/DejaVu-LICENSE.txt``), so the same description looks the same everywhere.
"""

import io
import math
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from qbank.modules.ai.diagrams import shapes as s

OUTPUT, PAINT = 2, 4
_FONT = Path(__file__).parent / "fonts" / "DejaVuSans.ttf"
_SIZES = {"small": 16, "normal": 20, "large": 26}
_INK, _PAPER = 0, 255
_Point = tuple[float, float]


@lru_cache(maxsize=8)
def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_FONT, size * PAINT)


def _along(a: _Point, b: _Point, t: float, side: float = 0) -> _Point:
    """The point ``t`` units from ``a`` towards ``b``, ``side`` units to the right of the way."""
    length = math.dist(a, b) or 1
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    return a[0] + ux * t - uy * side, a[1] + uy * t + ux * side


def _polar(center: _Point, radius: float, degrees: float) -> _Point:
    angle = math.radians(degrees)
    return center[0] + radius * math.cos(angle), center[1] - radius * math.sin(angle)


class _Pen:
    def __init__(self, image: Image.Image) -> None:
        self.draw = ImageDraw.Draw(image)

    def path(self, points: list[_Point], width: float = 2, dashed: bool = False) -> None:
        if dashed:
            for a, b in pairwise(points):
                length, start = math.dist(a, b), 0.0
                while start < length:
                    self.path([_along(a, b, start), _along(a, b, min(start + 8, length))], width)
                    start += 14
            return
        scaled = [(x * PAINT, y * PAINT) for x, y in points]
        self.draw.line(scaled, fill=_INK, width=round(width * PAINT), joint="curve")

    def filled(self, points: list[_Point]) -> None:
        self.draw.polygon([(x * PAINT, y * PAINT) for x, y in points], fill=_INK)

    def arc(self, center: _Point, radius: float, start: float, end: float) -> None:
        sweep = (end - start) % 360 or 360
        steps = max(2, round(sweep / 3))
        self.path([_polar(center, radius, start + sweep * i / steps) for i in range(steps + 1)])

    def head(self, tail: _Point, tip: _Point) -> None:
        back = _along(tip, tail, 13)
        self.filled([tip, _along(back, tail, 0, 6), _along(back, tail, 0, -6)])

    def text(self, at: _Point, text: str, size: str = "normal", anchor: str = "mm") -> None:
        where = (at[0] * PAINT, at[1] * PAINT)
        self.draw.text(where, text, fill=_INK, font=_font(_SIZES[size]), anchor=anchor)


def _zigzag(
    pen: _Pen, a: _Point, b: _Point, first: float, last: float, n: int, high: float
) -> None:
    """Straight leads from ``a`` and ``b`` with ``n`` teeth between ``first`` and ``last``."""
    step = (last - first) / (2 * n)
    teeth = [
        _along(a, b, first + step * i, high if i % 4 == 1 else -high) for i in range(1, 2 * n, 2)
    ]
    pen.path([a, _along(a, b, first), *teeth, _along(a, b, last), b])


def _plates(pen: _Pen, shape: s.Capacitor | s.Cell) -> None:
    a, b = shape.start, shape.end
    middle = math.dist(a, b) / 2
    # (distance from start, half height, thickness)
    plates = [(middle - 5, 16.0, 2.0), (middle + 5, 16.0, 2.0)]
    if isinstance(shape, s.Cell):
        plates = [(middle - 5, 9.0, 5.0), (middle + 5, 18.0, 2.0)]
    pen.path([a, _along(a, b, plates[0][0])])
    pen.path([_along(a, b, plates[1][0]), b])
    for at, half, width in plates:
        pen.path([_along(a, b, at, half), _along(a, b, at, -half)], width)


def _curve(x: float, y: float, height: float, bulge: float, edge: float) -> list[_Point]:
    """A vertical curve: ``x + edge`` at the two ends and ``x + edge + bulge`` in the middle."""
    return [
        (x + edge + bulge * (1 - t * t), y + t * height / 2)
        for t in (i / 20 for i in range(-20, 21))
    ]


def _lens(pen: _Pen, lens: s.Lens) -> None:
    (x, y), half = lens.center, max(6.0, lens.height / 12)
    edge, bulge = (0.0, half) if lens.kind == "convex" else (half, -half * 0.75)
    right = _curve(x, y, lens.height, bulge, edge)
    left = [(2 * x - px, py) for px, py in right]
    pen.path([*right, *reversed(left), right[0]])


def _mirror(pen: _Pen, mirror: s.Mirror) -> None:
    (x, y), depth = mirror.center, mirror.height / 8
    behind = 1 if mirror.facing == "left" else -1
    bend = {"plane": 0.0, "concave": 1.0, "convex": -1.0}[mirror.kind] * behind * depth
    face = _curve(x, y, mirror.height, bend, -bend)
    pen.path(face, 3)
    for px, py in face[2::4]:
        pen.path([(px, py), (px + 8 * behind, py + 6)], 1.5)


def _angle_mark(pen: _Pen, mark: s.AngleMark) -> None:
    vx, vy = mark.vertex
    first, second = (
        math.degrees(math.atan2(vy - py, px - vx)) for px, py in (mark.first, mark.second)
    )
    if (second - first) % 360 > 180:  # always the smaller of the two angles
        first, second = second, first
    pen.arc(mark.vertex, mark.radius, first, second)
    if mark.label:
        middle = first + ((second - first) % 360) / 2
        pen.text(_polar(mark.vertex, mark.radius + 22, middle), mark.label)


def _axes(pen: _Pen, axes: s.Axes) -> None:
    x, y = axes.origin
    for tip in ((x + axes.x_length, y), (x, y - axes.y_length)):
        pen.path([axes.origin, tip])
        pen.head(axes.origin, tip)
    if axes.x_label:
        pen.text((x + axes.x_length - 24, y + 18), axes.x_label)
    if axes.y_label:
        # From the left edge, so a long label never lies across the axis.
        pen.text((x + 10, y - axes.y_length + 10), axes.y_label, anchor="lm")


def _shape(pen: _Pen, shape: s.Shape) -> None:
    match shape:
        case s.Line():
            pen.path([shape.start, shape.end], dashed=shape.dashed)
        case s.Arrow():
            # The shaft stops inside the head, so the tip stays sharp.
            short = _along(shape.end, shape.start, min(8, math.dist(shape.start, shape.end)))
            pen.path([shape.start, short], dashed=shape.dashed)
            pen.head(shape.start, shape.end)
        case s.Rectangle():
            (x, y), (w, h) = shape.at, shape.size
            turn = math.radians(-shape.angle)
            cos, sin = math.cos(turn), math.sin(turn)
            corners = [
                (x + w / 2 + dx * cos - dy * sin, y + h / 2 + dx * sin + dy * cos)
                for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))
            ]
            pen.path([*corners, corners[0], corners[1]])
        case s.Circle():
            if shape.filled:
                pen.filled([_polar(shape.center, shape.radius, d) for d in range(0, 360, 3)])
            pen.arc(shape.center, shape.radius, 0, 360)
        case s.Arc():
            pen.arc(shape.center, shape.radius, shape.start_angle, shape.end_angle)
        case s.AngleMark():
            _angle_mark(pen, shape)
        case s.Polyline():
            closing = shape.points[:1] if shape.closed else []
            pen.path([*shape.points, *closing], dashed=shape.dashed)
        case s.HatchedSurface():
            a, b = shape.start, shape.end
            pen.path([a, b], 3)
            for i in range(int(math.dist(a, b) // 12) + 1):
                pen.path([_along(a, b, 12 * i), _along(a, b, 12 * i - 6, 9)], 1.5)
        case s.Spring():
            length = math.dist(shape.start, shape.end)
            _zigzag(pen, shape.start, shape.end, length * 0.1, length * 0.9, shape.coils, 10)
        case s.Resistor():
            length = math.dist(shape.start, shape.end)
            half = min(30.0, length / 2)
            _zigzag(pen, shape.start, shape.end, length / 2 - half, length / 2 + half, 4, 9)
        case s.Capacitor() | s.Cell():
            _plates(pen, shape)
        case s.Lens():
            _lens(pen, shape)
        case s.Mirror():
            _mirror(pen, shape)
        case s.Axes():
            _axes(pen, shape)
        case s.Label():
            pen.text(shape.at, shape.text, shape.size)


def draw(drawing: s.Drawing) -> bytes:
    """The drawing as PNG bytes."""
    image = Image.new("L", (drawing.width * PAINT, drawing.height * PAINT), _PAPER)
    pen = _Pen(image)
    for shape in drawing.shapes:
        _shape(pen, shape)
    out = io.BytesIO()
    smaller = (drawing.width * OUTPUT, drawing.height * OUTPUT)
    image.resize(smaller, Image.Resampling.LANCZOS).save(out, "PNG")
    return out.getvalue()
