"""C code generator for the ghdiwd programming language."""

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
from src.lexer import GhadError

C_RUNTIME = r"""#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef enum {
    GHAD_UNDEF = 0,
    GHAD_INT,
    GHAD_STRING,
    GHAD_BOOL
} GhadType;

typedef struct {
    GhadType type;
    union {
        int64_t i;
        const char *s;
        bool b;
    } as;
} GhadValue;

static void ghad_error(int line, const char *msg) {
    if (line > 0) {
        fprintf(stderr, "GHAD ERROR: [Line %d] %s\n", line, msg);
    } else {
        fprintf(stderr, "GHAD ERROR: %s\n", msg);
    }
    exit(1);
}

static GhadValue ghad_int(int64_t val) {
    GhadValue v;
    v.type = GHAD_INT;
    v.as.i = val;
    return v;
}

static GhadValue ghad_str(const char *val) {
    GhadValue v;
    v.type = GHAD_STRING;
    v.as.s = val;
    return v;
}

static GhadValue ghad_bool(bool val) {
    GhadValue v;
    v.type = GHAD_BOOL;
    v.as.b = val;
    return v;
}

static GhadValue ghad_var_get(GhadValue v, const char *name, int line) {
    if (v.type == GHAD_UNDEF) {
        char buf[256];
        snprintf(buf, sizeof(buf), "Undefined variable '%s'", name);
        ghad_error(line, buf);
    }
    return v;
}

static bool ghad_as_bool(GhadValue v, int line) {
    if (v.type != GHAD_BOOL) {
        ghad_error(line, "Expected boolean value");
    }
    return v.as.b;
}

static void ghad_print(GhadValue v, int line) {
    switch (v.type) {
        case GHAD_INT:
            printf("%" PRId64 "\n", v.as.i);
            break;
        case GHAD_STRING:
            printf("%s\n", v.as.s);
            break;
        case GHAD_BOOL:
            printf("%s\n", v.as.b ? "true" : "false");
            break;
        default:
            ghad_error(line, "Cannot print undefined value");
            break;
    }
}

static GhadValue ghad_neg(GhadValue v, int line) {
    if (v.type != GHAD_INT) {
        ghad_error(line, "Unary '-' requires an integer operand");
    }
    return ghad_int(-v.as.i);
}

static GhadValue ghad_not(GhadValue v, int line) {
    if (v.type != GHAD_BOOL) {
        ghad_error(line, "Unary '!' requires a boolean operand");
    }
    return ghad_bool(!v.as.b);
}

static GhadValue ghad_add(GhadValue a, GhadValue b, int line) {
    if (a.type == GHAD_INT && b.type == GHAD_INT) {
        return ghad_int(a.as.i + b.as.i);
    }
    if (a.type == GHAD_STRING && b.type == GHAD_STRING) {
        size_t la = strlen(a.as.s);
        size_t lb = strlen(b.as.s);
        char *buf = (char *)malloc(la + lb + 1);
        if (!buf) {
            ghad_error(line, "Out of memory during string concatenation");
        }
        memcpy(buf, a.as.s, la);
        memcpy(buf + la, b.as.s, lb + 1);
        return ghad_str(buf);
    }
    ghad_error(line, "Type mismatch for '+' operator");
    return ghad_int(0);
}

static GhadValue ghad_sub(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '-' requires integer operands");
    }
    return ghad_int(a.as.i - b.as.i);
}

static GhadValue ghad_mul(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '*' requires integer operands");
    }
    return ghad_int(a.as.i * b.as.i);
}

static GhadValue ghad_div(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '/' requires integer operands");
    }
    if (b.as.i == 0) {
        ghad_error(line, "Division by zero");
    }
    return ghad_int(a.as.i / b.as.i);
}

static GhadValue ghad_mod(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '%' requires integer operands");
    }
    if (b.as.i == 0) {
        ghad_error(line, "Modulo by zero");
    }
    return ghad_int(a.as.i % b.as.i);
}

static GhadValue ghad_lt(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '<' requires integer operands");
    }
    return ghad_bool(a.as.i < b.as.i);
}

static GhadValue ghad_lte(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '<=' requires integer operands");
    }
    return ghad_bool(a.as.i <= b.as.i);
}

static GhadValue ghad_gt(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '>' requires integer operands");
    }
    return ghad_bool(a.as.i > b.as.i);
}

static GhadValue ghad_gte(GhadValue a, GhadValue b, int line) {
    if (a.type != GHAD_INT || b.type != GHAD_INT) {
        ghad_error(line, "Operator '>=' requires integer operands");
    }
    return ghad_bool(a.as.i >= b.as.i);
}

static bool ghad_values_equal(GhadValue a, GhadValue b, int line) {
    if (a.type != b.type) {
        ghad_error(line, "Type mismatch in equality comparison");
    }
    switch (a.type) {
        case GHAD_INT:
            return a.as.i == b.as.i;
        case GHAD_STRING:
            return strcmp(a.as.s, b.as.s) == 0;
        case GHAD_BOOL:
            return a.as.b == b.as.b;
        default:
            ghad_error(line, "Cannot compare undefined values");
            return false;
    }
}

static GhadValue ghad_eq(GhadValue a, GhadValue b, int line) {
    return ghad_bool(ghad_values_equal(a, b, line));
}

static GhadValue ghad_neq(GhadValue a, GhadValue b, int line) {
    return ghad_bool(!ghad_values_equal(a, b, line));
}
"""


def _escape_c_string(text: str) -> str:
    """Escape a Python string as a valid C99 double-quoted string literal."""
    out: list[str] = ['"']
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _c_var_name(name: str) -> str:
    """Prefix user variable names so they cannot collide with C keywords."""
    return f"v_{name}"


class CCodeGenerator:
    """Compiles a ghdiwd Program AST into a standalone C99 source file."""

    def __init__(self) -> None:
        self._lines: list[str] = []
        self._indent = 0

    def _emit(self, line: str = "") -> None:
        if line:
            self._lines.append(f"{'    ' * self._indent}{line}")
        else:
            self._lines.append("")

    def _collect_vars_from_stmts(self, stmts: list[Stmt], found: set[str]) -> None:
        for stmt in stmts:
            if isinstance(stmt, VarStmt):
                found.add(stmt.name)
                self._collect_vars_from_expr(stmt.value, found)
            elif isinstance(stmt, OutputStmt):
                self._collect_vars_from_expr(stmt.expression, found)
            elif isinstance(stmt, IfStmt):
                self._collect_vars_from_expr(stmt.condition, found)
                self._collect_vars_from_stmts(stmt.then_branch, found)
                if stmt.else_branch is not None:
                    self._collect_vars_from_stmts(stmt.else_branch, found)
            elif isinstance(stmt, LoopStmt):
                self._collect_vars_from_expr(stmt.condition, found)
                self._collect_vars_from_stmts(stmt.body, found)

    def _collect_vars_from_expr(self, expr: Expr, found: set[str]) -> None:
        if isinstance(expr, Identifier):
            found.add(expr.name)
        elif isinstance(expr, UnaryOp):
            self._collect_vars_from_expr(expr.operand, found)
        elif isinstance(expr, BinaryOp):
            self._collect_vars_from_expr(expr.left, found)
            self._collect_vars_from_expr(expr.right, found)

    def generate(self, program: Program) -> str:
        """Generate complete C99 source code for a ghdiwd Program."""
        self._lines = []
        self._indent = 0

        variables: set[str] = set()
        self._collect_vars_from_stmts(program.statements, variables)

        self._emit("int main(void) {")
        self._indent += 1

        for var_name in sorted(variables):
            self._emit(f"GhadValue {_c_var_name(var_name)} = {{ .type = GHAD_UNDEF }};")
        if variables:
            self._emit()

        for stmt in program.statements:
            self._gen_stmt(stmt)

        self._emit("return 0;")
        self._indent -= 1
        self._emit("}")

        return C_RUNTIME + "\n" + "\n".join(self._lines) + "\n"

    def _gen_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarStmt):
            expr_code = self._gen_expr(stmt.value)
            self._emit(f"{_c_var_name(stmt.name)} = {expr_code};")
            return

        if isinstance(stmt, OutputStmt):
            expr_code = self._gen_expr(stmt.expression)
            self._emit(f"ghad_print({expr_code}, {stmt.line});")
            return

        if isinstance(stmt, IfStmt):
            cond_code = self._gen_expr(stmt.condition)
            self._emit(f"if (ghad_as_bool({cond_code}, {stmt.line})) {{")
            self._indent += 1
            for s in stmt.then_branch:
                self._gen_stmt(s)
            self._indent -= 1
            if stmt.else_branch is not None:
                self._emit("} else {")
                self._indent += 1
                for s in stmt.else_branch:
                    self._gen_stmt(s)
                self._indent -= 1
            self._emit("}")
            return

        if isinstance(stmt, LoopStmt):
            cond_code = self._gen_expr(stmt.condition)
            self._emit(f"while (ghad_as_bool({cond_code}, {stmt.line})) {{")
            self._indent += 1
            for s in stmt.body:
                self._gen_stmt(s)
            self._indent -= 1
            self._emit("}")
            return

        if isinstance(stmt, NoOpStmt):
            self._emit("/* les creux */ (void)0;")
            return

        raise GhadError(f"Unsupported AST statement: {type(stmt).__name__}", line=stmt.line)

    def _gen_expr(self, expr: Expr) -> str:
        if isinstance(expr, IntLiteral):
            return f"ghad_int(INT64_C({expr.value}))"

        if isinstance(expr, StringLiteral):
            return f"ghad_str({_escape_c_string(expr.value)})"

        if isinstance(expr, BoolLiteral):
            return f"ghad_bool({'true' if expr.value else 'false'})"

        if isinstance(expr, Identifier):
            c_name = _c_var_name(expr.name)
            return f"ghad_var_get({c_name}, {_escape_c_string(expr.name)}, {expr.line})"

        if isinstance(expr, UnaryOp):
            operand = self._gen_expr(expr.operand)
            if expr.operator == "-":
                return f"ghad_neg({operand}, {expr.line})"
            if expr.operator == "!":
                return f"ghad_not({operand}, {expr.line})"
            raise GhadError(f"Unknown unary operator '{expr.operator}'", line=expr.line)

        if isinstance(expr, BinaryOp):
            left = self._gen_expr(expr.left)
            right = self._gen_expr(expr.right)
            if expr.operator == "&&":
                return (
                    f"(ghad_as_bool({left}, {expr.line}) "
                    f"? ghad_bool(ghad_as_bool({right}, {expr.line})) "
                    f": ghad_bool(false))"
                )
            if expr.operator == "||":
                return (
                    f"(ghad_as_bool({left}, {expr.line}) "
                    f"? ghad_bool(true) "
                    f": ghad_bool(ghad_as_bool({right}, {expr.line})))"
                )
            op_map = {
                "+": "ghad_add",
                "-": "ghad_sub",
                "*": "ghad_mul",
                "/": "ghad_div",
                "%": "ghad_mod",
                "<": "ghad_lt",
                "<=": "ghad_lte",
                ">": "ghad_gt",
                ">=": "ghad_gte",
                "==": "ghad_eq",
                "!=": "ghad_neq",
            }
            helper = op_map.get(expr.operator)
            if helper is None:
                raise GhadError(f"Unknown binary operator '{expr.operator}'", line=expr.line)
            return f"{helper}({left}, {right}, {expr.line})"

        raise GhadError(f"Unsupported AST expression: {type(expr).__name__}", line=expr.line)


def generate_c(program: Program) -> str:
    """Convenience function to compile a Program AST into C99 code."""
    return CCodeGenerator().generate(program)
