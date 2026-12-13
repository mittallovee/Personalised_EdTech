"""The shape list a model describes a diagram with (M12 design note §5, approach (a)).

The description is data from a model, so it is trusted for nothing: an unknown shape, an unknown
field, a wrong type or anything over a limit refuses the whole drawing. Nothing is guessed or
repaired.

Coordinates are canvas units with (0, 0) at the top left. Angles are degrees **anticlockwise from
the right**, as in a physics diagram.
"""

import json
import math
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator

MAX_WIDTH, MAX_HEIGHT, MIN_SIDE = 1200, 900, 100
MAX_SHAPES = 200
MAX_POINTS = 200
MAX_LABEL = 40

# The characters the bundled font draws and a physics label needs: basic and accented Latin (with
# degree, plus-minus, times), Greek, dashes, primes, super- and subscripts, arrows and maths.
_DRAWABLE = (
    (0x20, 0x7E), (0xA0, 0xFF), (0x391, 0x3C9), (0x3D1, 0x3D6), (0x2013, 0x2014), (0x2032, 0x2033),
    (0x2070, 0x209C), (0x2100, 0x214F), (0x2190, 0x21FF), (0x2200, 0x22FF),
)  # fmt: skip


class DrawingRefused(Exception):
    """The description cannot be drawn. The message says where and why, never what was written."""


def _drawable(text: str) -> str:
    if not all(any(low <= ord(c) <= high for low, high in _DRAWABLE) for c in text):
        raise ValueError("has a character the diagram font cannot draw")
    return text


Number = Annotated[float, Field(allow_inf_nan=False)]
Coordinate = Annotated[float, Field(ge=0, le=MAX_WIDTH, allow_inf_nan=False)]
Point = tuple[Coordinate, Coordinate]
Length = Annotated[float, Field(gt=0, le=MAX_WIDTH, allow_inf_nan=False)]
Angle = Annotated[float, Field(ge=-360, le=360, allow_inf_nan=False)]
Text = Annotated[str, Field(min_length=1, max_length=MAX_LABEL), AfterValidator(_drawable)]


class _Shape(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class _Segment(_Shape):
    start: Point
    end: Point

    @model_validator(mode="after")
    def _has_length(self) -> Self:
        if math.dist(self.start, self.end) < 1:
            raise ValueError("start and end are the same point")
        return self


class Line(_Segment):
    type: Literal["line"]
    dashed: bool = False


class Arrow(_Segment):
    type: Literal["arrow"]
    dashed: bool = False


class Rectangle(_Shape):
    type: Literal["rectangle"]
    at: Point  # top left, before turning
    size: tuple[Length, Length]
    angle: Angle = 0  # turned about its centre


class Circle(_Shape):
    type: Literal["circle"]
    center: Point
    radius: Length
    filled: bool = False


class Arc(_Shape):
    type: Literal["arc"]
    center: Point
    radius: Length
    start_angle: Angle
    end_angle: Angle


class AngleMark(_Shape):
    """A small arc showing the angle at ``vertex`` between the lines to two other points."""

    type: Literal["angle_mark"]
    vertex: Point
    first: Point
    second: Point
    radius: Length = 30
    label: Text | None = None

    @model_validator(mode="after")
    def _has_arms(self) -> Self:
        if min(math.dist(self.vertex, self.first), math.dist(self.vertex, self.second)) < 1:
            raise ValueError("the vertex is on one of the other points")
        return self


class Polyline(_Shape):
    type: Literal["polyline"]
    points: Annotated[list[Point], Field(min_length=2, max_length=MAX_POINTS)]
    closed: bool = False
    dashed: bool = False


class HatchedSurface(_Segment):
    """A wall or floor. The hatching is on your right walking from start to end."""

    type: Literal["hatched_surface"]


class Spring(_Segment):
    type: Literal["spring"]
    coils: Annotated[int, Field(ge=2, le=30)] = 8


class Resistor(_Segment):
    type: Literal["resistor"]


class Capacitor(_Segment):
    type: Literal["capacitor"]


class Cell(_Segment):
    """The long thin plate (positive) is the one nearer ``end``."""

    type: Literal["cell"]


class Lens(_Shape):
    type: Literal["lens"]
    center: Point
    height: Length
    kind: Literal["convex", "concave"]


class Mirror(_Shape):
    type: Literal["mirror"]
    center: Point
    height: Length
    kind: Literal["plane", "concave", "convex"]
    facing: Literal["left", "right"]  # the side of the reflecting surface


class Axes(_Shape):
    type: Literal["axes"]
    origin: Point
    x_length: Length  # to the right
    y_length: Length  # upwards
    x_label: Text | None = None
    y_label: Text | None = None


class Label(_Shape):
    type: Literal["label"]
    at: Point  # the middle of the text
    text: Text
    size: Literal["small", "normal", "large"] = "normal"


Shape = Annotated[
    Line | Arrow | Rectangle | Circle | Arc | AngleMark | Polyline | HatchedSurface | Spring
    | Resistor | Capacitor | Cell | Lens | Mirror | Axes | Label,
    Field(discriminator="type"),
]  # fmt: skip


def _points(shape: BaseModel) -> list[tuple[float, float]]:
    """Every point a shape names, which must all be on the canvas."""
    if isinstance(shape, Polyline):
        return list(shape.points)
    found = [
        getattr(shape, name)
        for name in ("start", "end", "at", "center", "vertex", "first", "second", "origin")
        if hasattr(shape, name)
    ]
    if isinstance(shape, Axes):
        x, y = shape.origin
        found += [(x + shape.x_length, y), (x, y - shape.y_length)]
    return found


class Drawing(_Shape):
    width: Annotated[int, Field(ge=MIN_SIDE, le=MAX_WIDTH)]
    height: Annotated[int, Field(ge=MIN_SIDE, le=MAX_HEIGHT)]
    shapes: Annotated[list[Shape], Field(min_length=1, max_length=MAX_SHAPES)]

    @model_validator(mode="after")
    def _on_the_canvas(self) -> Self:
        for index, shape in enumerate(self.shapes):
            if any(not (0 <= x <= self.width and 0 <= y <= self.height) for x, y in _points(shape)):
                raise ValueError(f"shape {index} goes outside the canvas")
        return self


def parse_drawing(data: object) -> Drawing:
    """The checked drawing, or ``DrawingRefused`` saying which part is wrong."""
    try:
        # Read as JSON so that strict mode still takes a list of two numbers as a point.
        return Drawing.model_validate_json(json.dumps(data))
    except ValidationError as error:
        first = error.errors(include_url=False, include_input=False)[0]
        where = ".".join(str(part) for part in first["loc"]) or "the drawing"
        # An unknown shape's message quotes the name the model wrote, so it is replaced.
        why = "unknown shape" if first["type"] == "union_tag_invalid" else first["msg"]
        raise DrawingRefused(f"{where}: {why}") from None
    except TypeError, ValueError, RecursionError:
        raise DrawingRefused("the drawing: not a JSON object we can read") from None
