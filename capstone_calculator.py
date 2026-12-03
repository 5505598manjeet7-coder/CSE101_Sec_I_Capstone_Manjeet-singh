#!/usr/bin/env python3
"""
AetherCalc Python Engine
A safe, standalone scientific & standard calculator module and interactive CLI.
Run directly: python calculator.py
"""

from __future__ import annotations

import ast
import math
import operator as op
from typing import Callable, Dict, List, Union

Number = Union[int, float]


class CalculationError(Exception):
    """Raised when a mathematical or syntax error occurs."""


class ScientificCalculator:
    """Safe expression evaluator supporting arithmetic, powers, and math functions."""

    BINARY_OPS: Dict[type, Callable[[float, float], float]] = {
        ast.Add: op.add,
        ast.Sub: op.sub,
        ast.Mult: op.mul,
        ast.Div: op.truediv,
        ast.FloorDiv: op.floordiv,
        ast.Mod: op.mod,
        ast.Pow: op.pow,
    }

    UNARY_OPS: Dict[type, Callable[[float], float]] = {
        ast.UAdd: op.pos,
        ast.USub: op.neg,
    }

    CONSTANTS: Dict[str, float] = {
        "PI": math.pi,
        "E": math.e,
        "TAU": math.tau,
    }

    def __init__(self, angle_mode: str = "DEG") -> None:
        self.angle_mode = angle_mode.upper() if angle_mode.upper() in ("DEG", "RAD") else "DEG"
        self.memory: float = 0.0
        self.history: List[str] = []

    def _to_radians(self, angle: float) -> float:
        return math.radians(angle) if self.angle_mode == "DEG" else angle

    def _from_radians(self, radians_val: float) -> float:
        return math.degrees(radians_val) if self.angle_mode == "DEG" else radians_val

    def _functions(self) -> Dict[str, Callable[..., float]]:
        return {
            "sin": lambda x: math.sin(self._to_radians(x)),
            "cos": lambda x: math.cos(self._to_radians(x)),
            "tan": lambda x: math.tan(self._to_radians(x)),
            "asin": lambda x: self._from_radians(math.asin(x)),
            "acos": lambda x: self._from_radians(math.acos(x)),
            "atan": lambda x: self._from_radians(math.atan(x)),
            "sqrt": math.sqrt,
            "cbrt": lambda x: math.copysign(abs(x) ** (1.0 / 3.0), x),
            "log": math.log10,
            "log10": math.log10,
            "ln": math.log,
            "abs": abs,
            "fact": self._factorial,
            "factorial": self._factorial,
            "round": round,
        }

    @staticmethod
    def _factorial(n: float) -> float:
        if n < 0 or int(n) != n:
            raise CalculationError("Factorial requires a non-negative integer.")
        if n > 170:
            raise CalculationError("Overflow: factorial value too large.")
        return float(math.factorial(int(n)))

    @staticmethod
    def _normalize(expression: str) -> str:
        expr = expression.strip()
        replacements = {
            "×": "*",
            "÷": "/",
            "−": "-",
            "^": "**",
            "π": "PI",
        }
        for old, new in replacements.items():
            expr = expr.replace(old, new)
        return expr

    def evaluate(self, expression: str) -> float:
        cleaned = self._normalize(expression)
        if not cleaned:
            raise CalculationError("Empty expression.")

        try:
            tree = ast.parse(cleaned, mode="eval")
        except SyntaxError as exc:
            raise CalculationError("Invalid syntax.") from exc

        result = self._eval_node(tree.body)
        if isinstance(result, float) and (math.isnan(result) or math.isinf(result)):
            raise CalculationError("Math domain or overflow error.")

        entry = f"{expression.strip()} = {self.format_number(result)}"
        self.history.append(entry)
        return result

    def _eval_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)

        if isinstance(node, ast.Name):
            if node.id in self.CONSTANTS:
                return self.CONSTANTS[node.id]
            raise CalculationError(f"Unknown identifier: {node.id}")

        if isinstance(node, ast.UnaryOp) and type(node.op) in self.UNARY_OPS:
            operand = self._eval_node(node.operand)
            return self.UNARY_OPS[type(node.op)](operand)

        if isinstance(node, ast.BinOp) and type(node.op) in self.BINARY_OPS:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise CalculationError("Cannot divide by zero.")
            return self.BINARY_OPS[type(node.op)](left, right)

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            funcs = self._functions()
            func_name = node.func.id
            if func_name not in funcs:
                raise CalculationError(f"Unsupported function: {func_name}")
            args = [self._eval_node(arg) for arg in node.args]
            try:
                return float(funcs[func_name](*args))
            except (ValueError, ZeroDivisionError, OverflowError) as exc:
                raise CalculationError(f"Math error in {func_name}()") from exc

        raise CalculationError("Unsupported expression construct.")

    @staticmethod
    def format_number(value: float) -> str:
        rounded = round(value, 12)
        if rounded.is_integer():
            return str(int(rounded))
        return f"{rounded:g}"


def run_cli() -> None:
    calc = ScientificCalculator(angle_mode="DEG")
    print("=== AetherCalc Python CLI ===")
    print("Type expressions (e.g., 2 + 3 * 4, sin(30), sqrt(144), 2^8).")
    print("Commands: mode deg|rad, history, clear, exit\n")

    while True:
        try:
            raw = input("calc> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not raw:
            continue
        lower = raw.lower()
        if lower in ("exit", "quit"):
            print("Goodbye!")
            break
        if lower == "history":
            for item in calc.history:
                print(" ", item)
            continue
        if lower.startswith("mode "):
            target = lower.split()[1].upper()
            if target in ("DEG", "RAD"):
                calc.angle_mode = target
                print(f"Angle mode set to {calc.angle_mode}")
            else:
                print("Use 'mode deg' or 'mode rad'")
            continue

        try:
            val = calc.evaluate(raw)
            print("=", calc.format_number(val))
        except CalculationError as err:
            print("Error:", err)


if __name__ == "__main__":
    run_cli()