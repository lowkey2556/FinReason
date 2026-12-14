"""Safe arithmetic evaluator built on ``ast`` (never calls ``eval``)."""

from __future__ import annotations

import ast
import math
import operator
from collections.abc import Callable

_BINOPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY: dict[type, Callable[[float], float]] = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "log": math.log,
    "exp": math.exp,
}
MAX_EXPONENT = 1000
MAX_LENGTH = 500


class CalculatorError(ValueError):
    """Raised for expressions the calculator refuses or cannot evaluate."""


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise CalculatorError("exponent too large")
        try:
            return _BINOPS[type(node.op)](left, right)
        except ZeroDivisionError as e:
            raise CalculatorError("division by zero") from e
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS and not node.keywords:
        return _FUNCS[node.func.id](*(_eval(a) for a in node.args))
    raise CalculatorError(f"unsupported expression element: {type(node).__name__}")


def calculate(expression: str) -> float:
    """Evaluates an arithmetic expression safely.

    Supports numbers, + - * / // % **, parentheses, and abs/round/min/max/sqrt/log/exp.
    Commas used as thousands separators (``1,00,000``) are not supported; pass plain numbers.

    Args:
        expression: The expression, e.g. ``"(1200000 - 75000) * 0.05"``.

    Returns:
        The numeric result.

    Raises:
        CalculatorError: If the expression is too long, malformed or uses anything else.
    """
    if len(expression) > MAX_LENGTH:
        raise CalculatorError("expression too long")
    try:
        tree = ast.parse(expression.replace("^", "**"), mode="eval")
    except SyntaxError as e:
        raise CalculatorError(f"syntax error: {e.msg}") from e
    result = _eval(tree)
    if isinstance(result, complex) or (isinstance(result, float) and not math.isfinite(result)):
        raise CalculatorError("non-finite result")
    return result
