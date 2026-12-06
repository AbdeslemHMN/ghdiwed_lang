"""Unit tests for the ghdiwd compiler frontend (lexer, AST, parser)."""

from __future__ import annotations

import pytest

from src.ast_nodes import (
    BinaryOp,
    BoolLiteral,
    Identifier,
    IfStmt,
    IntLiteral,
    LoopStmt,
    NoOpStmt,
    OutputStmt,
    Program,
    StringLiteral,
    UnaryOp,
    VarStmt,
)
from src.lexer import GhadError, TokenType, tokenize
from src.parser import parse


# ---------------------------------------------------------------------------
# Lexer tests
# ---------------------------------------------------------------------------


class TestLexer:
    def test_line_and_column_tracking(self) -> None:
        source = "// header comment\nya rayan\n  rayan x ghad 42 // inline\nkhlas ghdiwd"
        tokens = tokenize(source)
        non_nl = [t for t in tokens if t.type not in (TokenType.NEWLINE, TokenType.EOF)]

        assert [(t.type, t.value, t.line, t.column) for t in non_nl] == [
            (TokenType.YA, "ya", 2, 1),
            (TokenType.RAYAN, "rayan", 2, 4),
            (TokenType.RAYAN, "rayan", 3, 3),
            (TokenType.IDENTIFIER, "x", 3, 9),
            (TokenType.GHAD, "ghad", 3, 11),
            (TokenType.INT, 42, 3, 16),
            (TokenType.KHLAS, "khlas", 4, 1),
            (TokenType.GHDIWD, "ghdiwd", 4, 7),
        ]

    def test_all_keywords_and_ghad_question(self) -> None:
        source = "ya rayan ghad ghad? wela dir_ghad ghdiwd khlas les creux true false"
        tokens = tokenize(source)
        types = [t.type for t in tokens if t.type != TokenType.EOF]
        assert types == [
            TokenType.YA,
            TokenType.RAYAN,
            TokenType.GHAD,
            TokenType.GHAD_Q,
            TokenType.WELA,
            TokenType.DIR_GHAD,
            TokenType.GHDIWD,
            TokenType.KHLAS,
            TokenType.LES,
            TokenType.CREUX,
            TokenType.TRUE,
            TokenType.FALSE,
        ]
        # Verify bool token values are Python bools
        assert tokens[-3].value is True
        assert tokens[-2].value is False

    def test_string_escapes_and_crlf(self) -> None:
        source = 'ya rayan\r\n  ghdiwd "a\\nb\\tc\\"\\\\"\r\nkhlas ghdiwd\r\n'
        tokens = tokenize(source)
        str_tok = next(t for t in tokens if t.type == TokenType.STRING)
        assert str_tok.value == 'a\nb\tc"\\'
        assert str_tok.line == 2
        assert str_tok.column == 10

    def test_lexer_errors_have_ghad_error_prefix_and_line(self) -> None:
        cases = [
            ('ya rayan\n  ghdiwd "unterminated\nkhlas ghdiwd', 2),
            ('ya rayan\n  ghdiwd "bad\\qescape"\nkhlas ghdiwd', 2),
            ("ya rayan\n  rayan x = 5\nkhlas ghdiwd", 2),
            ("ya rayan\n  ghdiwd true & false\nkhlas ghdiwd", 2),
            ("ya rayan\n  ghdiwd @\nkhlas ghdiwd", 2),
        ]
        for source, expected_line in cases:
            with pytest.raises(GhadError) as exc_info:
                tokenize(source)
            msg = str(exc_info.value)
            assert msg.startswith(f"GHAD ERROR: [Line {expected_line}]")


# ---------------------------------------------------------------------------
# Valid programs
# ---------------------------------------------------------------------------


class TestValidPrograms:
    def test_empty_program(self) -> None:
        program = parse("ya rayan\nkhlas ghdiwd")
        assert isinstance(program, Program)
        assert program.statements == []

    def test_hello_world_from_spec(self) -> None:
        source = """
// Hello World in ghdiwd
ya rayan
  ghdiwd "Hello, world!"
khlas ghdiwd
// trailing comment
"""
        program = parse(source)
        assert program.statements == [
            OutputStmt(expression=StringLiteral(value="Hello, world!", line=4), line=4)
        ]

    def test_counting_loop_from_spec(self) -> None:
        source = """
// Print numbers 1 through 5
ya rayan
  rayan i ghad 1
  dir_ghad i <= 5
    ghdiwd i
    rayan i ghad i + 1
  khlas
khlas ghdiwd
"""
        program = parse(source)
        assert len(program.statements) == 2
        assert isinstance(program.statements[0], VarStmt)
        assert program.statements[0].name == "i"
        assert program.statements[0].value == IntLiteral(1, line=4)

        loop = program.statements[1]
        assert isinstance(loop, LoopStmt)
        assert loop.condition == BinaryOp(
            operator="<=",
            left=Identifier("i", line=5),
            right=IntLiteral(5, line=5),
            line=5,
        )
        assert len(loop.body) == 2
        assert isinstance(loop.body[0], OutputStmt)
        assert isinstance(loop.body[1], VarStmt)

    def test_fizzbuzz_from_spec(self) -> None:
        source = """
ya rayan
  rayan n ghad 1
  dir_ghad n <= 100
    ghad? n % 15 == 0
      ghdiwd "FizzBuzz"
    wela
      ghad? n % 3 == 0
        ghdiwd "Fizz"
      wela
        ghad? n % 5 == 0
          ghdiwd "Buzz"
        wela
          ghdiwd n
        khlas
      khlas
    khlas
    rayan n ghad n + 1
  khlas
khlas ghdiwd
"""
        program = parse(source)
        assert len(program.statements) == 2
        loop = program.statements[1]
        assert isinstance(loop, LoopStmt)
        assert len(loop.body) == 2

        outer_if = loop.body[0]
        assert isinstance(outer_if, IfStmt)
        assert outer_if.else_branch is not None
        mid_if = outer_if.else_branch[0]
        assert isinstance(mid_if, IfStmt)
        assert mid_if.else_branch is not None
        inner_if = mid_if.else_branch[0]
        assert isinstance(inner_if, IfStmt)
        assert inner_if.else_branch is not None
        assert isinstance(inner_if.else_branch[0], OutputStmt)

    def test_les_creux_noop(self) -> None:
        source = """
ya rayan
  les creux
  ghad? true
    les creux
  wela
    les creux
  khlas
khlas ghdiwd
"""
        program = parse(source)
        assert isinstance(program.statements[0], NoOpStmt)
        if_stmt = program.statements[1]
        assert isinstance(if_stmt, IfStmt)
        assert len(if_stmt.then_branch) == 1
        assert isinstance(if_stmt.then_branch[0], NoOpStmt)
        assert if_stmt.else_branch is not None
        assert len(if_stmt.else_branch) == 1
        assert isinstance(if_stmt.else_branch[0], NoOpStmt)


# ---------------------------------------------------------------------------
# Nested conditionals & loops
# ---------------------------------------------------------------------------


class TestNestedControlFlow:
    def test_if_without_else_nested_in_loop_and_if(self) -> None:
        source = """
ya rayan
  rayan x ghad 0
  dir_ghad x < 3
    ghad? x == 1
      dir_ghad false
        les creux
      khlas
    khlas
    rayan x ghad x + 1
  khlas
khlas ghdiwd
"""
        program = parse(source)
        outer_loop = program.statements[1]
        assert isinstance(outer_loop, LoopStmt)
        inner_if = outer_loop.body[0]
        assert isinstance(inner_if, IfStmt)
        assert inner_if.else_branch is None
        assert len(inner_if.then_branch) == 1
        inner_loop = inner_if.then_branch[0]
        assert isinstance(inner_loop, LoopStmt)
        assert len(inner_loop.body) == 1
        assert isinstance(inner_loop.body[0], NoOpStmt)


# ---------------------------------------------------------------------------
# Operator precedence & associativity
# ---------------------------------------------------------------------------


class TestOperatorPrecedence:
    @staticmethod
    def _parse_expr(expr_src: str):
        program = parse(f"ya rayan\n  ghdiwd {expr_src}\nkhlas ghdiwd")
        stmt = program.statements[0]
        assert isinstance(stmt, OutputStmt)
        return stmt.expression

    def test_multiplication_binds_tighter_than_addition(self) -> None:
        expr = self._parse_expr("1 + 2 * 3")
        assert isinstance(expr, BinaryOp)
        assert expr.operator == "+"
        assert expr.left == IntLiteral(1, line=2)
        assert expr.right == BinaryOp(
            operator="*",
            left=IntLiteral(2, line=2),
            right=IntLiteral(3, line=2),
            line=2,
        )

    def test_parentheses_override_precedence(self) -> None:
        expr = self._parse_expr("(1 + 2) * 3")
        assert isinstance(expr, BinaryOp)
        assert expr.operator == "*"
        assert expr.left == BinaryOp(
            operator="+",
            left=IntLiteral(1, line=2),
            right=IntLiteral(2, line=2),
            line=2,
        )
        assert expr.right == IntLiteral(3, line=2)

    def test_left_associativity_subtraction_and_factors(self) -> None:
        expr = self._parse_expr("10 - 3 - 2")
        assert isinstance(expr, BinaryOp)
        assert expr.operator == "-"
        assert expr.left == BinaryOp(
            operator="-",
            left=IntLiteral(10, line=2),
            right=IntLiteral(3, line=2),
            line=2,
        )
        assert expr.right == IntLiteral(2, line=2)

        expr2 = self._parse_expr("20 / 4 * 2 % 3")
        assert isinstance(expr2, BinaryOp)
        assert expr2.operator == "%"
        assert isinstance(expr2.left, BinaryOp)
        assert expr2.left.operator == "*"
        assert isinstance(expr2.left.left, BinaryOp)
        assert expr2.left.left.operator == "/"

    def test_unary_right_associativity_and_precedence(self) -> None:
        expr = self._parse_expr("--5")
        assert expr == UnaryOp(
            operator="-",
            operand=UnaryOp(operator="-", operand=IntLiteral(5, line=2), line=2),
            line=2,
        )

        expr2 = self._parse_expr("!false && -2 * 3 == -6")
        assert isinstance(expr2, BinaryOp)
        assert expr2.operator == "&&"
        assert expr2.left == UnaryOp("!", BoolLiteral(False, line=2), line=2)
        assert isinstance(expr2.right, BinaryOp)
        assert expr2.right.operator == "=="
        assert expr2.right.left == BinaryOp(
            operator="*",
            left=UnaryOp("-", IntLiteral(2, line=2), line=2),
            right=IntLiteral(3, line=2),
            line=2,
        )

    def test_logical_or_lower_than_and_comparison(self) -> None:
        expr = self._parse_expr("a < 1 || b >= 2 && c != 3")
        assert isinstance(expr, BinaryOp)
        assert expr.operator == "||"
        assert isinstance(expr.left, BinaryOp)
        assert expr.left.operator == "<"
        assert isinstance(expr.right, BinaryOp)
        assert expr.right.operator == "&&"
        assert isinstance(expr.right.left, BinaryOp)
        assert expr.right.left.operator == ">="
        assert isinstance(expr.right.right, BinaryOp)
        assert expr.right.right.operator == "!="


# ---------------------------------------------------------------------------
# Syntax errors
# ---------------------------------------------------------------------------


class TestSyntaxErrors:
    @pytest.mark.parametrize(
        ("source", "expected_line"),
        [
            ('ghdiwd "no header"\nkhlas ghdiwd', 1),
            ("ya\n  ghdiwd 1\nkhlas ghdiwd", 1),
            ("ya rayan\n  ghdiwd 1\n", 3),
            ("ya rayan\n  ghdiwd 1\nkhlas\n", 3),
            ("ya rayan\nkhlas ghdiwd\nghd 1\n", 3),
            ("ya rayan\n  rayan 123 ghad 1\nkhlas ghdiwd", 2),
            ("ya rayan\n  rayan x 1\nkhlas ghdiwd", 2),
            ("ya rayan\n  ghdiwd\nkhlas ghdiwd", 2),
            ("ya rayan\n  ghad? true\n    ghdiwd 1\nkhlas ghdiwd", 4),
            ("ya rayan\n  dir_ghad true\n    ghdiwd 1\nkhlas ghdiwd", 4),
            ("ya rayan\n  ghdiwd (1 + 2\nkhlas ghdiwd", 2),
            ("ya rayan\n  les\nkhlas ghdiwd", 2),
            ("ya rayan\n  wela\nkhlas ghdiwd", 2),
        ],
    )
    def test_invalid_syntax_raises_ghad_error_with_line(
        self, source: str, expected_line: int
    ) -> None:
        with pytest.raises(GhadError) as exc_info:
            parse(source)
        msg = str(exc_info.value)
        assert msg.startswith(f"GHAD ERROR: [Line {expected_line}]"), f"Got: {msg}"
