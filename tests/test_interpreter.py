"""Unit tests for the pure-Python ghdiwd AST interpreter."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from src.cli import compile_file
from src.interpreter import Interpreter, run_source
from src.lexer import GhadError
from src.parser import parse

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = ROOT / "examples"
EXAMPLE_FILES = sorted(EXAMPLES_DIR.glob("*.ghdiwd"))


class TestInterpreterMatchesCompiledC:
    @pytest.mark.parametrize("example_path", EXAMPLE_FILES, ids=lambda p: p.name)
    def test_example_matches_c_binary_output(
        self, example_path: Path, tmp_path: Path
    ) -> None:
        source = example_path.read_text(encoding="utf-8")
        interp_output = run_source(source)

        binary = tmp_path / example_path.stem
        compile_file(example_path, binary)
        proc = subprocess.run([str(binary)], capture_output=True, text=True, check=False)

        assert proc.returncode == 0
        assert proc.stderr == ""
        assert interp_output == proc.stdout


class TestInterpreterSemantics:
    def test_infinite_loop_guard(self) -> None:
        source = """
ya rayan
  dir_ghad true
    les creux
  khlas
khlas ghdiwd
"""
        with pytest.raises(GhadError) as exc_info:
            run_source(source, max_iterations=100)
        msg = str(exc_info.value)
        assert msg.startswith("GHAD ERROR: [Line 3]")
        assert "Infinite loop detected!" in msg

    def test_strict_bool_vs_int_typing(self) -> None:
        cases = [
            "ya rayan\n  ghdiwd true + 1\nkhlas ghdiwd\n",
            "ya rayan\n  ghdiwd true == 1\nkhlas ghdiwd\n",
            "ya rayan\n  ghdiwd -true\nkhlas ghdiwd\n",
            "ya rayan\n  ghdiwd !0\nkhlas ghdiwd\n",
            "ya rayan\n  ghad? 1\n    les creux\n  khlas\nkhlas ghdiwd\n",
        ]
        for source in cases:
            with pytest.raises(GhadError) as exc_info:
                run_source(source)
            assert str(exc_info.value).startswith("GHAD ERROR: [Line 2]")

    def test_negative_division_truncates_toward_zero(self) -> None:
        source = """
ya rayan
  ghdiwd -7 / 2
  ghdiwd 7 / -2
  ghdiwd -7 % 2
  ghdiwd 7 % -2
khlas ghdiwd
"""
        assert run_source(source) == "-3\n-3\n-1\n1\n"

    def test_short_circuit_and_outputs_list(self) -> None:
        source = """
ya rayan
  rayan msg ghad "ghad" + "!"
  ghdiwd msg
  ghdiwd false && (1 / 0 == 0)
  ghdiwd true || (1 / 0 == 0)
  les creux
khlas ghdiwd
"""
        interp = Interpreter()
        out = interp.execute(parse(source))
        assert out == "ghad!\nfalse\ntrue\n"
        assert interp.outputs == ["ghad!", "false", "true"]

    def test_undefined_variable_and_div_by_zero(self) -> None:
        with pytest.raises(GhadError) as exc1:
            run_source("ya rayan\n  ghdiwd nope\nkhlas ghdiwd\n")
        assert str(exc1.value) == "GHAD ERROR: [Line 2] Undefined variable 'nope'"

        with pytest.raises(GhadError) as exc2:
            run_source("ya rayan\n  ghdiwd 5 / 0\nkhlas ghdiwd\n")
        assert str(exc2.value) == "GHAD ERROR: [Line 2] Division by zero"
