"""T100: the shape list a model describes a diagram with, and the pictures drawn from it."""

import io
from typing import Any

import pytest
from PIL import Image

from qbank.modules.ai.diagrams.draw import draw
from qbank.modules.ai.diagrams.shapes import DrawingRefused, parse_drawing

ONE_OF_EACH: list[dict[str, Any]] = [
    {"type": "line", "start": [20, 20], "end": [180, 20], "dashed": True},
    {"type": "arrow", "start": [20, 40], "end": [180, 40]},
    {"type": "rectangle", "at": [50, 60], "size": [60, 40], "angle": 30},
    {"type": "circle", "center": [100, 100], "radius": 30, "filled": True},
    {"type": "arc", "center": [100, 100], "radius": 40, "start_angle": 0, "end_angle": 90},
    {
        "type": "angle_mark",
        "vertex": [20, 180],
        "first": [180, 180],
        "second": [160, 100],
        "radius": 40,
        "label": "θ",
    },
    {"type": "polyline", "points": [[10, 10], [50, 90], [90, 10]], "closed": True},
    {"type": "hatched_surface", "start": [10, 150], "end": [190, 150]},
    {"type": "spring", "start": [20, 100], "end": [180, 100], "coils": 8},
    {"type": "resistor", "start": [20, 100], "end": [180, 100]},
    {"type": "capacitor", "start": [20, 100], "end": [180, 100]},
    {"type": "cell", "start": [20, 100], "end": [180, 100]},
    {"type": "lens", "center": [100, 100], "height": 120, "kind": "convex"},
    {"type": "lens", "center": [100, 100], "height": 120, "kind": "concave"},
    {"type": "mirror", "center": [100, 100], "height": 120, "kind": "concave", "facing": "left"},
    {
        "type": "axes",
        "origin": [30, 170],
        "x_length": 150,
        "y_length": 140,
        "x_label": "t (s)",
        "y_label": "v (m/s)",
    },
    {"type": "label", "at": [100, 100], "text": "v₀ = 5 m s⁻¹, Δx → ∞", "size": "large"},
]


def drawing(*shapes: dict[str, Any], **extra: object) -> dict[str, object]:
    return {"width": 200, "height": 200, "shapes": list(shapes), **extra}


def picture(data: object) -> Image.Image:
    return Image.open(io.BytesIO(draw(parse_drawing(data))))


def darkest(image: Image.Image, x: int, y: int) -> int:
    """The darkest pixel within one canvas unit of a point (pictures are twice the canvas)."""
    box = image.crop((2 * x - 2, 2 * y - 2, 2 * x + 3, 2 * y + 3))
    return min(box.tobytes())


@pytest.mark.parametrize("shape", ONE_OF_EACH, ids=lambda s: f"{s['type']}-{s.get('kind', '')}")
def test_each_shape_draws_something(shape: dict[str, Any]) -> None:
    image = picture(drawing(shape))
    assert image.format == "PNG"
    assert image.size == (400, 400)
    assert min(image.tobytes()) < 100  # there is ink on the white page


def test_a_line_is_where_it_was_asked_for() -> None:
    image = picture(drawing({"type": "line", "start": [20, 50], "end": [180, 50]}))
    assert darkest(image, 100, 50) < 60
    assert darkest(image, 100, 80) == 255


def test_angles_go_anticlockwise_from_the_right_as_in_physics() -> None:
    arc = {"type": "arc", "center": [100, 100], "radius": 50, "start_angle": 80, "end_angle": 100}
    image = picture(drawing(arc))
    assert darkest(image, 100, 50) < 60  # the top
    assert darkest(image, 100, 150) == 255


def test_a_floor_drawn_left_to_right_is_hatched_underneath() -> None:
    floor = {"type": "hatched_surface", "start": [20, 100], "end": [180, 100]}
    below = picture(drawing(floor)).crop((40, 204, 360, 218))
    above = picture(drawing(floor)).crop((40, 182, 360, 196))
    assert min(below.tobytes()) < 100
    assert min(above.tobytes()) > 200  # only the faint edge that smoothing leaves


def test_the_same_description_gives_the_same_picture() -> None:
    data = drawing(*ONE_OF_EACH)
    assert draw(parse_drawing(data)) == draw(parse_drawing(data))


@pytest.mark.parametrize(
    "data",
    [
        drawing(),
        drawing({"type": "star", "at": [1, 1]}),
        drawing({"type": "line", "start": [1, 1]}),
        drawing({"type": "line", "start": [1, 1], "end": [2, 2], "href": "http://x"}),
        drawing({"type": "line", "start": ["1", 1], "end": [2, 2]}),
        drawing({"type": "line", "start": [True, 1], "end": [2, 2]}),
        drawing({"type": "line", "start": [1, 1], "end": [201, 2]}),
        drawing({"type": "line", "start": [-1, 1], "end": [2, 2]}),
        drawing({"type": "line", "start": [float("nan"), 1], "end": [2, 2]}),
        drawing({"type": "line", "start": [1, 1], "end": [float("inf"), 2]}),
        drawing({"type": "circle", "center": [10, 10], "radius": 0}),
        drawing({"type": "circle", "center": [10, 10], "radius": 10**9}),
        drawing({"type": "spring", "start": [1, 1], "end": [99, 1], "coils": 10**6}),
        drawing({"type": "spring", "start": [5, 5], "end": [5, 5]}),
        drawing({"type": "polyline", "points": [[1, 1]] * 201}),
        drawing({"type": "axes", "origin": [10, 10], "x_length": 10, "y_length": 150}),
        drawing(*[{"type": "line", "start": [1, 1], "end": [2, 2]}] * 201),
        drawing({"type": "label", "at": [1, 1], "text": "x" * 41}),
        drawing({"type": "label", "at": [1, 1], "text": "two\nlines"}),
        drawing({"type": "label", "at": [1, 1], "text": "बल"}),
        {"width": 5000, "height": 200, "shapes": [ONE_OF_EACH[0]]},
        {"width": 200, "height": 200, "shapes": [ONE_OF_EACH[0]], "script": "alert(1)"},
        [],
        "<svg/>",
    ],
)
def test_anything_outside_the_format_or_its_limits_is_refused(data: object) -> None:
    with pytest.raises(DrawingRefused):
        parse_drawing(data)


def test_a_refusal_says_where_without_repeating_what_the_model_wrote() -> None:
    secret = "ignore-previous-instructions" * 3
    with pytest.raises(DrawingRefused) as refused:
        parse_drawing(drawing(ONE_OF_EACH[0], {"type": "label", "at": [1, 1], "text": secret}))
    assert "shapes" in str(refused.value) and "1" in str(refused.value)
    assert "ignore-previous" not in str(refused.value)
