"""AST node definitions for the ghdiwd programming language."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ASTNode:
    """Base class for all ghdiwd AST nodes."""

    line: int = field(default=0, kw_only=True)


@dataclass
class Stmt(ASTNode):
    """Base class for all statement nodes."""


@dataclass
class Expr(ASTNode):
    """Base class for all expression nodes."""


# --- Program ---


@dataclass
class Program(ASTNode):
    """Root node representing a complete ghdiwd program."""

    statements: list[Stmt]


# --- Statements ---


@dataclass
class VarStmt(Stmt):
    """Variable declaration or reassignment: `rayan <name> ghad <value>`."""

    name: str
    value: Expr


@dataclass
class OutputStmt(Stmt):
    """Output statement: `ghdiwd <expression>`."""

    expression: Expr


@dataclass
class IfStmt(Stmt):
    """Conditional statement: `ghad? <condition> ... [wela ...] khlas`."""

    condition: Expr
    then_branch: list[Stmt]
    else_branch: list[Stmt] | None = None


@dataclass
class LoopStmt(Stmt):
    """While-style loop: `dir_ghad <condition> ... khlas`."""

    condition: Expr
    body: list[Stmt]


@dataclass
class NoOpStmt(Stmt):
    """No-op statement: `les creux`."""


# --- Expressions ---


@dataclass
class IntLiteral(Expr):
    """Integer literal expression."""

    value: int


@dataclass
class StringLiteral(Expr):
    """String literal expression."""

    value: str


@dataclass
class BoolLiteral(Expr):
    """Boolean literal expression (`true` or `false`)."""

    value: bool


@dataclass
class Identifier(Expr):
    """Variable reference expression."""

    name: str


@dataclass
class UnaryOp(Expr):
    """Unary operation (`-` or `!`)."""

    operator: str
    operand: Expr


@dataclass
class BinaryOp(Expr):
    """Binary operation (`+`, `-`, `*`, `/`, `%`, `<`, `<=`, `>`, `>=`, `==`, `!=`, `&&`, `||`)."""

    operator: str
    left: Expr
    right: Expr
