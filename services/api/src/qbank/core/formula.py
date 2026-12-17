"""A small, safe calculator for answer formulas (Q-08), in exact decimals.

The formula is typed by a person, so it is never run as Python: it is parsed, and only numbers,
the declared names, ``+ - * / **``, brackets and the functions below are worked out, with
``Decimal`` throughout (never floating point). Anything else is refused.
"""

import ast
from collections.abc import Callable, Mapping
from decimal import Decimal, DecimalException, localcontext

MAX_CHARS = 200
MAX_EXPONENT = 12
_PI = Decimal("3.14159265358979323846264338327950288419716939937510")
_TWO_PI = _PI * 2


class FormulaError(Exception):
    """The formula cannot be used; the message is for the person who wrote it."""


def _reduced(x: Decimal) -> Decimal:
    x %= _TWO_PI
    if x > _PI:
        x -= _TWO_PI
    elif x < -_PI:
        x += _TWO_PI
    return x


def _series(x: Decimal, term: Decimal, start: int) -> Decimal:
    """The Taylor series of sine (``start`` 1) or cosine (``start`` 0), for a reduced angle."""
    total, n = term, start
    for _ in range(60):
        term *= -x * x / ((n + 1) * (n + 2))
        n += 2
        total += term
    return total


def _sin(x: Decimal) -> Decimal:
    x = _reduced(x)
    return _series(x, x, 1)


def _cos(x: Decimal) -> Decimal:
    return _series(_reduced(x), Decimal(1), 0)


_FUNCTIONS: dict[str, Callable[[Decimal], Decimal]] = {
    "sqrt": lambda x: x.sqrt(),
    "exp": lambda x: x.exp(),
    "ln": lambda x: x.ln(),
    "log10": lambda x: x.log10(),
    "abs": abs,
    "sin": _sin,
    "cos": _cos,
    "tan": lambda x: _sin(x) / _cos(x),
    "rad": lambda x: x * _PI / 180,  # degrees to radians
}
RESERVED = frozenset({*_FUNCTIONS, "pi"})


def _value(node: ast.expr, names: Mapping[str, Decimal]) -> Decimal:
    match node:
        case ast.Constant(value=int() | float() as number) if not isinstance(number, bool):
            # repr gives back the digits typed for any number a person writes in a formula
            return Decimal(repr(number))
        case ast.Name(id="pi"):
            return _PI
        case ast.Name(id=name) if name in names:
            return names[name]
        case ast.Name(id=name):
            raise FormulaError(f"'{name}' is not one of the values.")
        case ast.UnaryOp(op=ast.USub(), operand=inner):
            return -_value(inner, names)
        case ast.UnaryOp(op=ast.UAdd(), operand=inner):
            return _value(inner, names)
        case ast.BinOp(left=left, op=op, right=right):
            a, b = _value(left, names), _value(right, names)
            match op:
                case ast.Add():
                    return a + b
                case ast.Sub():
                    return a - b
                case ast.Mult():
                    return a * b
                case ast.Div():
                    return a / b
                case ast.Pow() if abs(b) <= MAX_EXPONENT:
                    return a**b
                case ast.Pow():
                    raise FormulaError(f"A power can be at most {MAX_EXPONENT}.")
        case ast.Call(func=ast.Name(id=name), args=[argument], keywords=[]) if name in _FUNCTIONS:
            return _FUNCTIONS[name](_value(argument, names))
    raise FormulaError("Use numbers, the value names, + - * / **, brackets and the functions.")


def parse(formula: str) -> ast.expr:
    if len(formula) > MAX_CHARS:
        raise FormulaError(f"A formula can be at most {MAX_CHARS} characters.")
    try:
        return ast.parse(formula.strip(), mode="eval").body
    except SyntaxError, ValueError, RecursionError, MemoryError:
        raise FormulaError("The formula could not be read.") from None


def evaluate(expression: ast.expr, names: Mapping[str, Decimal]) -> Decimal:
    with localcontext() as context:
        context.prec = 40
        context.Emax, context.Emin = 100, -100
        try:
            result = _value(expression, names)
        except DecimalException, ZeroDivisionError:
            raise FormulaError("These values give no number.") from None
        if not result.is_finite():
            raise FormulaError("These values give no number.")
        return result
