"""Lexer for the ghdiwd programming language."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


class GhadError(Exception):
    """Error raised for lexical, syntax, or runtime issues in ghdiwd."""

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        if line is not None:
            formatted = f"GHAD ERROR: [Line {line}] {message}"
        else:
            formatted = f"GHAD ERROR: {message}"
        super().__init__(formatted)


class TokenType(Enum):
    # Keywords
    YA = auto()
    RAYAN = auto()
    GHAD = auto()
    GHAD_Q = auto()
    WELA = auto()
    DIR_GHAD = auto()
    GHDIWD = auto()
    KHLAS = auto()
    LES = auto()
    CREUX = auto()
    TRUE = auto()
    FALSE = auto()

    # Literals & Identifiers
    INT = auto()
    STRING = auto()
    IDENTIFIER = auto()

    # Arithmetic operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()

    # Comparison operators
    EQ = auto()
    NEQ = auto()
    LT = auto()
    LTE = auto()
    GT = auto()
    GTE = auto()

    # Logical operators
    AND = auto()
    OR = auto()
    BANG = auto()

    # Grouping
    LPAREN = auto()
    RPAREN = auto()

    # Structure
    NEWLINE = auto()
    EOF = auto()


KEYWORDS: dict[str, TokenType] = {
    "ya": TokenType.YA,
    "rayan": TokenType.RAYAN,
    "ghad": TokenType.GHAD,
    "ghad?": TokenType.GHAD_Q,
    "wela": TokenType.WELA,
    "dir_ghad": TokenType.DIR_GHAD,
    "ghdiwd": TokenType.GHDIWD,
    "khlas": TokenType.KHLAS,
    "les": TokenType.LES,
    "creux": TokenType.CREUX,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
}

ESCAPE_SEQUENCES: dict[str, str] = {
    '"': '"',
    "\\": "\\",
    "n": "\n",
    "t": "\t",
}


@dataclass(frozen=True)
class Token:
    """A single lexical token with 1-based line and column coordinates."""

    type: TokenType
    value: Any
    line: int
    column: int


class Lexer:
    """Converts ghdiwd source text into a list of Tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.length = len(source)
        self.pos = 0
        self.line = 1
        self.column = 1

    def _peek(self, offset: int = 0) -> str | None:
        idx = self.pos + offset
        if idx < self.length:
            return self.source[idx]
        return None

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _skip_comment(self) -> None:
        while self.pos < self.length and self.source[self.pos] not in ("\n", "\r"):
            self._advance()

    def _read_string(self, start_line: int, start_col: int) -> Token:
        self._advance()  # consume opening '"'
        chars: list[str] = []

        while self.pos < self.length:
            ch = self._peek()
            if ch == '"':
                self._advance()
                return Token(TokenType.STRING, "".join(chars), start_line, start_col)
            if ch in ("\n", "\r"):
                raise GhadError("Unclosed string literal", line=start_line, column=start_col)
            if ch == "\\":
                self._advance()
                esc = self._peek()
                if esc is None or esc in ("\n", "\r"):
                    raise GhadError("Unclosed string literal", line=start_line, column=start_col)
                if esc not in ESCAPE_SEQUENCES:
                    raise GhadError(
                        f"Invalid escape sequence '\\{esc}'",
                        line=self.line,
                        column=self.column,
                    )
                self._advance()
                chars.append(ESCAPE_SEQUENCES[esc])
            else:
                chars.append(self._advance())

        raise GhadError("Unclosed string literal", line=start_line, column=start_col)

    def _read_number(self, start_line: int, start_col: int) -> Token:
        start = self.pos
        while self.pos < self.length and self.source[self.pos].isdigit():
            self._advance()
        lexeme = self.source[start : self.pos]
        return Token(TokenType.INT, int(lexeme), start_line, start_col)

    def _read_identifier_or_keyword(self, start_line: int, start_col: int) -> Token:
        start = self.pos
        while self.pos < self.length and (
            self.source[self.pos].isascii()
            and (self.source[self.pos].isalnum() or self.source[self.pos] == "_")
        ):
            self._advance()

        lexeme = self.source[start : self.pos]
        if lexeme == "ghad" and self._peek() == "?":
            self._advance()
            lexeme = "ghad?"

        token_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
        if token_type == TokenType.TRUE:
            return Token(TokenType.TRUE, True, start_line, start_col)
        if token_type == TokenType.FALSE:
            return Token(TokenType.FALSE, False, start_line, start_col)
        return Token(token_type, lexeme, start_line, start_col)

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []

        while self.pos < self.length:
            ch = self._peek()
            assert ch is not None
            start_line = self.line
            start_col = self.column

            # Horizontal whitespace
            if ch in (" ", "\t"):
                self._advance()
                continue

            # Line endings (\r\n or \n)
            if ch == "\r":
                self._advance()
                if self._peek() == "\n":
                    self._advance()
                else:
                    self.line += 1
                    self.column = 1
                tokens.append(Token(TokenType.NEWLINE, "\n", start_line, start_col))
                continue

            if ch == "\n":
                self._advance()
                tokens.append(Token(TokenType.NEWLINE, "\n", start_line, start_col))
                continue

            # Comments or division
            if ch == "/":
                if self._peek(1) == "/":
                    self._skip_comment()
                    continue
                self._advance()
                tokens.append(Token(TokenType.SLASH, "/", start_line, start_col))
                continue

            # String literal
            if ch == '"':
                tokens.append(self._read_string(start_line, start_col))
                continue

            # Integer literal
            if ch.isascii() and ch.isdigit():
                tokens.append(self._read_number(start_line, start_col))
                continue

            # Identifiers and keywords
            if ch.isascii() and (ch.isalpha() or ch == "_"):
                tokens.append(self._read_identifier_or_keyword(start_line, start_col))
                continue

            # Two-character operators
            next_ch = self._peek(1)
            if ch == "=" and next_ch == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.EQ, "==", start_line, start_col))
                continue
            if ch == "!" and next_ch == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.NEQ, "!=", start_line, start_col))
                continue
            if ch == "<" and next_ch == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.LTE, "<=", start_line, start_col))
                continue
            if ch == ">" and next_ch == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.GTE, ">=", start_line, start_col))
                continue
            if ch == "&" and next_ch == "&":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.AND, "&&", start_line, start_col))
                continue
            if ch == "|" and next_ch == "|":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.OR, "||", start_line, start_col))
                continue

            # Single-character operators and delimiters
            single_tokens: dict[str, TokenType] = {
                "+": TokenType.PLUS,
                "-": TokenType.MINUS,
                "*": TokenType.STAR,
                "%": TokenType.PERCENT,
                "<": TokenType.LT,
                ">": TokenType.GT,
                "!": TokenType.BANG,
                "(": TokenType.LPAREN,
                ")": TokenType.RPAREN,
            }
            if ch in single_tokens:
                self._advance()
                tokens.append(Token(single_tokens[ch], ch, start_line, start_col))
                continue

            raise GhadError(
                f"Unexpected character '{ch}'",
                line=start_line,
                column=start_col,
            )

        tokens.append(Token(TokenType.EOF, None, self.line, self.column))
        return tokens


def tokenize(source: str) -> list[Token]:
    """Convenience function to tokenize ghdiwd source code."""
    return Lexer(source).tokenize()
