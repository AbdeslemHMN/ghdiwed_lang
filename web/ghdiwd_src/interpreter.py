"""Pure-Python AST interpreter for the ghdiwd programming language."""

from __future__ import annotations

from typing import Union

from src.ast_nodes import (
    BinaryOp,
    BoolLiteral,
    Expr,
    Identifier,
    IfStmt,
    IntLiteral,
    LoopStmt,
    NoOpStmt,
    OutputStmt,
    Program,
    Stmt,
    StringLiteral,
    UnaryOp,
    VarStmt,
)
from src.lexer import GhadError
from src.parser import parse

GhadRuntimeValue = Union[int, str, bool]


def _is_int(val: GhadRuntimeValue) -> bool:
    return type(val) is int


def _is_bool(val: GhadRuntimeValue) -> bool:
    return type(val) is bool


def _is_str(val: GhadRuntimeValue) -> bool:
    return type(val) is str


def _c_div(a: int, b: int) -> int:
    """Integer division truncating toward zero (matches C99 int64_t /)."""
    q = abs(a) // abs(b)
    return -q if (a < 0) ^ (b < 0) else q


def _c_mod(a: int, b: int) -> int:
    """Integer remainder matching C99 int64_t %."""
    return a - _c_div(a, b) * b


def _format_value(val: GhadRuntimeValue) -> str:
    if _is_bool(val):
        return "true" if val else "false"
    return str(val)


class Interpreter:
    """Tree-walking AST interpreter for ghdiwd with loop-iteration protection."""

    def __init__(self, max_iterations: int = 10_000) -> None:
        self.max_iterations = max_iterations
        self.env: dict[str, GhadRuntimeValue] = {}
        self.outputs: list[str] = []
        self._loop_steps = 0

    def execute(self, program: Program) -> str:
        """Execute a Program AST and return captured stdout as a string."""
        self.env = {}
        self.outputs = []
        self._loop_steps = 0

        for stmt in program.statements:
            self._exec_stmt(stmt)

        if not self.outputs:
            return ""
        return "\n".join(self.outputs) + "\n"

    def _exec_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarStmt):
            self.env[stmt.name] = self._eval_expr(stmt.value)
            return

        if isinstance(stmt, OutputStmt):
            val = self._eval_expr(stmt.expression)
            self.outputs.append(_format_value(val))
            return

        if isinstance(stmt, IfStmt):
            cond = self._eval_expr(stmt.condition)
            if not _is_bool(cond):
                raise GhadError("Expected boolean value", line=stmt.line)
            branch = stmt.then_branch if cond else stmt.else_branch
            if branch is not None:
                for inner in branch:
                    self._exec_stmt(inner)
            return

        if isinstance(stmt, LoopStmt):
            while True:
                cond = self._eval_expr(stmt.condition)
                if not _is_bool(cond):
                    raise GhadError("Expected boolean value", line=stmt.line)
                if not cond:
                    break
                self._loop_steps += 1
                if self._loop_steps > self.max_iterations:
                    raise GhadError("Infinite loop detected!", line=stmt.line)
                for inner in stmt.body:
                    self._exec_stmt(inner)
            return

        if isinstance(stmt, NoOpStmt):
            return

        raise GhadError(f"Unsupported AST statement: {type(stmt).__name__}", line=stmt.line)

    def _eval_expr(self, expr: Expr) -> GhadRuntimeValue:
        if isinstance(expr, IntLiteral):
            return expr.value

        if isinstance(expr, StringLiteral):
            return expr.value

        if isinstance(expr, BoolLiteral):
            return expr.value

        if isinstance(expr, Identifier):
            if expr.name not in self.env:
                raise GhadError(f"Undefined variable '{expr.name}'", line=expr.line)
            return self.env[expr.name]

        if isinstance(expr, UnaryOp):
            operand = self._eval_expr(expr.operand)
            if expr.operator == "-":
                if not _is_int(operand):
                    raise GhadError("Unary '-' requires an integer operand", line=expr.line)
                return -operand  # type: ignore[operator]
            if expr.operator == "!":
                if not _is_bool(operand):
                    raise GhadError("Unary '!' requires a boolean operand", line=expr.line)
                return not operand
            raise GhadError(f"Unknown unary operator '{expr.operator}'", line=expr.line)

        if isinstance(expr, BinaryOp):
            return self._eval_binary(expr)

        raise GhadError(f"Unsupported AST expression: {type(expr).__name__}", line=expr.line)

    def _eval_binary(self, expr: BinaryOp) -> GhadRuntimeValue:
        op = expr.operator

        # Short-circuit logical operators
        if op == "&&":
            left = self._eval_expr(expr.left)
            if not _is_bool(left):
                raise GhadError("Expected boolean value", line=expr.line)
            if not left:
                return False
            right = self._eval_expr(expr.right)
            if not _is_bool(right):
                raise GhadError("Expected boolean value", line=expr.line)
            return right

        if op == "||":
            left = self._eval_expr(expr.left)
            if not _is_bool(left):
                raise GhadError("Expected boolean value", line=expr.line)
            if left:
                return True
            right = self._eval_expr(expr.right)
            if not _is_bool(right):
                raise GhadError("Expected boolean value", line=expr.line)
            return right

        left = self._eval_expr(expr.left)
        right = self._eval_expr(expr.right)

        if op == "+":
            if _is_int(left) and _is_int(right):
                return left + right  # type: ignore[operator]
            if _is_str(left) and _is_str(right):
                return left + right  # type: ignore[operator]
            raise GhadError("Type mismatch for '+' operator", line=expr.line)

        if op == "-":
            if not (_is_int(left) and _is_int(right)):
                raise GhadError("Operator '-' requires integer operands", line=expr.line)
            return left - right  # type: ignore[operator]

        if op == "*":
            if not (_is_int(left) and _is_int(right)):
                raise GhadError("Operator '*' requires integer operands", line=expr.line)
            return left * right  # type: ignore[operator]

        if op == "/":
            if not (_is_int(left) and _is_int(right)):
                raise GhadError("Operator '/' requires integer operands", line=expr.line)
            if right == 0:
                raise GhadError("Division by zero", line=expr.line)
            return _c_div(left, right)  # type: ignore[arg-type]

        if op == "%":
            if not (_is_int(left) and _is_int(right)):
                raise GhadError("Operator '%' requires integer operands", line=expr.line)
            if right == 0:
                raise GhadError("Modulo by zero", line=expr.line)
            return _c_mod(left, right)  # type: ignore[arg-type]

        if op in ("<", "<=", ">", ">="):
            if not (_is_int(left) and _is_int(right)):
                raise GhadError(f"Operator '{op}' requires integer operands", line=expr.line)
            if op == "<":
                return left < right  # type: ignore[operator]
            if op == "<=":
                return left <= right  # type: ignore[operator]
            if op == ">":
                return left > right  # type: ignore[operator]
            return left >= right  # type: ignore[operator]

        if op in ("==", "!="):
            if type(left) is not type(right):
                raise GhadError("Type mismatch in equality comparison", line=expr.line)
            return (left == right) if op == "==" else (left != right)

        raise GhadError(f"Unknown binary operator '{op}'", line=expr.line)


def interpret(program: Program, max_iterations: int = 10_000) -> str:
    """Execute a Program AST and return captured stdout."""
    return Interpreter(max_iterations=max_iterations).execute(program)


def run_source(source: str, max_iterations: int = 10_000) -> str:
    """Parse and interpret ghdiwd source code in pure Python."""
    return interpret(parse(source), max_iterations=max_iterations)
