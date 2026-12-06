"""Recursive descent parser for the ghdiwd programming language."""

from __future__ import annotations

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
from src.lexer import GhadError, Token, TokenType, tokenize


class Parser:
    """Recursive descent parser that builds a ghdiwd AST from tokens."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.type != TokenType.EOF:
            self.pos += 1
        return tok

    def _match(self, *types: TokenType) -> Token | None:
        if self._current().type in types:
            return self._advance()
        return None

    def _expect(self, token_type: TokenType, message: str) -> Token:
        tok = self._current()
        if tok.type != token_type:
            raise GhadError(message, line=tok.line, column=tok.column)
        return self._advance()

    def _skip_newlines(self) -> None:
        while self._current().type == TokenType.NEWLINE:
            self._advance()

    def _expect_newline(self, context: str) -> None:
        tok = self._current()
        if tok.type != TokenType.NEWLINE:
            raise GhadError(
                f"Expected newline after {context}, got '{tok.value}'",
                line=tok.line,
                column=tok.column,
            )
        self._skip_newlines()

    def parse(self) -> Program:
        """Parse a full ghdiwd program."""
        self._skip_newlines()

        ya_tok = self._expect(TokenType.YA, "Program must start with 'ya rayan'")
        self._expect(TokenType.RAYAN, "Expected 'rayan' after 'ya' at program start")
        self._expect_newline("'ya rayan'")

        statements = self._parse_stmt_list(stop_types={TokenType.KHLAS, TokenType.EOF})

        if self._current().type != TokenType.KHLAS:
            tok = self._current()
            raise GhadError(
                "Program must end with 'khlas ghdiwd'",
                line=tok.line,
                column=tok.column,
            )
        self._advance()  # consume 'khlas'
        self._expect(
            TokenType.GHDIWD,
            "Expected 'ghdiwd' after 'khlas' to end program",
        )

        self._skip_newlines()
        if self._current().type != TokenType.EOF:
            tok = self._current()
            raise GhadError(
                f"Unexpected token '{tok.value}' after 'khlas ghdiwd'",
                line=tok.line,
                column=tok.column,
            )

        return Program(statements=statements, line=ya_tok.line)

    def _parse_stmt_list(self, stop_types: set[TokenType]) -> list[Stmt]:
        statements: list[Stmt] = []
        self._skip_newlines()
        while self._current().type not in stop_types:
            statements.append(self._parse_statement())
            self._skip_newlines()
        return statements

    def _parse_statement(self) -> Stmt:
        tok = self._current()
        if tok.type == TokenType.RAYAN:
            return self._parse_var_stmt()
        if tok.type == TokenType.GHDIWD:
            return self._parse_output_stmt()
        if tok.type == TokenType.GHAD_Q:
            return self._parse_if_stmt()
        if tok.type == TokenType.DIR_GHAD:
            return self._parse_loop_stmt()
        if tok.type == TokenType.LES:
            return self._parse_noop_stmt()

        raise GhadError(
            f"Unexpected token '{tok.value}' at start of statement",
            line=tok.line,
            column=tok.column,
        )

    def _parse_var_stmt(self) -> VarStmt:
        start_tok = self._advance()  # consume 'rayan'
        name_tok = self._expect(
            TokenType.IDENTIFIER,
            "Expected variable name after 'rayan'",
        )
        self._expect(
            TokenType.GHAD,
            f"Expected 'ghad' after variable name '{name_tok.value}'",
        )
        value = self._parse_expression()
        self._expect_newline("variable assignment")
        return VarStmt(name=name_tok.value, value=value, line=start_tok.line)

    def _parse_output_stmt(self) -> OutputStmt:
        start_tok = self._advance()  # consume 'ghdiwd'
        expr = self._parse_expression()
        self._expect_newline("output statement")
        return OutputStmt(expression=expr, line=start_tok.line)

    def _parse_if_stmt(self) -> IfStmt:
        start_tok = self._advance()  # consume 'ghad?'
        condition = self._parse_expression()
        self._expect_newline("'ghad?' condition")

        then_branch = self._parse_stmt_list(
            stop_types={TokenType.WELA, TokenType.KHLAS, TokenType.EOF}
        )

        else_branch: list[Stmt] | None = None
        if self._current().type == TokenType.WELA:
            self._advance()  # consume 'wela'
            self._expect_newline("'wela'")
            else_branch = self._parse_stmt_list(
                stop_types={TokenType.KHLAS, TokenType.EOF}
            )

        if self._current().type != TokenType.KHLAS:
            tok = self._current()
            raise GhadError(
                f"Unclosed 'ghad?' block starting at line {start_tok.line}: expected 'khlas'",
                line=tok.line,
                column=tok.column,
            )
        khlas_tok = self._advance()  # consume 'khlas'
        if self._current().type == TokenType.GHDIWD:
            raise GhadError(
                f"Unclosed 'ghad?' block starting at line {start_tok.line}: encountered 'khlas ghdiwd' before closing block",
                line=khlas_tok.line,
                column=khlas_tok.column,
            )
        self._expect_newline("'khlas'")

        return IfStmt(
            condition=condition,
            then_branch=then_branch,
            else_branch=else_branch,
            line=start_tok.line,
        )

    def _parse_loop_stmt(self) -> LoopStmt:
        start_tok = self._advance()  # consume 'dir_ghad'
        condition = self._parse_expression()
        self._expect_newline("'dir_ghad' condition")

        body = self._parse_stmt_list(stop_types={TokenType.KHLAS, TokenType.EOF})

        if self._current().type != TokenType.KHLAS:
            tok = self._current()
            raise GhadError(
                f"Unclosed 'dir_ghad' loop starting at line {start_tok.line}: expected 'khlas'",
                line=tok.line,
                column=tok.column,
            )
        khlas_tok = self._advance()  # consume 'khlas'
        if self._current().type == TokenType.GHDIWD:
            raise GhadError(
                f"Unclosed 'dir_ghad' loop starting at line {start_tok.line}: encountered 'khlas ghdiwd' before closing loop",
                line=khlas_tok.line,
                column=khlas_tok.column,
            )
        self._expect_newline("'khlas'")

        return LoopStmt(condition=condition, body=body, line=start_tok.line)

    def _parse_noop_stmt(self) -> NoOpStmt:
        start_tok = self._advance()  # consume 'les'
        self._expect(TokenType.CREUX, "Expected 'creux' after 'les'")
        self._expect_newline("'les creux'")
        return NoOpStmt(line=start_tok.line)

    # --- Expressions (lowest to highest precedence) ---

    def _parse_expression(self) -> Expr:
        return self._parse_logic_or()

    def _parse_logic_or(self) -> Expr:
        expr = self._parse_logic_and()
        while (op := self._match(TokenType.OR)) is not None:
            right = self._parse_logic_and()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_logic_and(self) -> Expr:
        expr = self._parse_equality()
        while (op := self._match(TokenType.AND)) is not None:
            right = self._parse_equality()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_equality(self) -> Expr:
        expr = self._parse_comparison()
        while (op := self._match(TokenType.EQ, TokenType.NEQ)) is not None:
            right = self._parse_comparison()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_comparison(self) -> Expr:
        expr = self._parse_term()
        while (
            op := self._match(TokenType.LT, TokenType.LTE, TokenType.GT, TokenType.GTE)
        ) is not None:
            right = self._parse_term()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_term(self) -> Expr:
        expr = self._parse_factor()
        while (op := self._match(TokenType.PLUS, TokenType.MINUS)) is not None:
            right = self._parse_factor()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_factor(self) -> Expr:
        expr = self._parse_unary()
        while (op := self._match(TokenType.STAR, TokenType.SLASH, TokenType.PERCENT)) is not None:
            right = self._parse_unary()
            expr = BinaryOp(operator=op.value, left=expr, right=right, line=op.line)
        return expr

    def _parse_unary(self) -> Expr:
        if (op := self._match(TokenType.MINUS, TokenType.BANG)) is not None:
            operand = self._parse_unary()
            return UnaryOp(operator=op.value, operand=operand, line=op.line)
        return self._parse_primary()

    def _parse_primary(self) -> Expr:
        tok = self._current()

        if tok.type == TokenType.INT:
            self._advance()
            return IntLiteral(value=tok.value, line=tok.line)

        if tok.type == TokenType.STRING:
            self._advance()
            return StringLiteral(value=tok.value, line=tok.line)

        if tok.type in (TokenType.TRUE, TokenType.FALSE):
            self._advance()
            return BoolLiteral(value=tok.value, line=tok.line)

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(name=tok.value, line=tok.line)

        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expression()
            self._expect(TokenType.RPAREN, "Expected ')' to close parenthesized expression")
            return expr

        raise GhadError(
            f"Expected expression, got '{tok.value}'",
            line=tok.line,
            column=tok.column,
        )


def parse(source: str) -> Program:
    """Lex and parse ghdiwd source code into a Program AST."""
    tokens = tokenize(source)
    return Parser(tokens).parse()
