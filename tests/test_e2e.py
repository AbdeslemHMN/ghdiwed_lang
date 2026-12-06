"""End-to-end tests compiling and executing ghdiwd programs via gcc."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from src.cli import main

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def _expected_fizzbuzz() -> str:
    lines: list[str] = []
    for n in range(1, 101):
        if n % 15 == 0:
            lines.append("FizzBuzz")
        elif n % 3 == 0:
            lines.append("Fizz")
        elif n % 5 == 0:
            lines.append("Buzz")
        else:
            lines.append(str(n))
    return "\n".join(lines) + "\n"


class TestExamplePrograms:
    def test_hello_run(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["run", str(EXAMPLES / "hello.ghdiwd")])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert captured.out == "Hello, world!\n"

    def test_loop_run(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["run", str(EXAMPLES / "loop.ghdiwd")])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert captured.out == "1\n2\n3\n4\n5\n"

    def test_fizzbuzz_run(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["run", str(EXAMPLES / "fizzbuzz.ghdiwd")])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert captured.out == _expected_fizzbuzz()

    def test_build_and_execute_native_binary(self, tmp_path: Path) -> None:
        out_bin = tmp_path / "fizzbuzz_bin"
        rc = main(["build", str(EXAMPLES / "fizzbuzz.ghdiwd"), "-o", str(out_bin)])
        assert rc == 0
        assert out_bin.is_file()

        proc = subprocess.run([str(out_bin)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0
        assert proc.stderr == ""
        assert proc.stdout == _expected_fizzbuzz()


class TestRuntimeFeaturesAndErrors:
    def test_dynamic_types_strings_short_circuit_and_les_creux(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        src_file = tmp_path / "features.ghdiwd"
        src_file.write_text(
            """ya rayan
  rayan int ghad 10
  ghdiwd int
  rayan int ghad "ghad" + "!"
  ghdiwd int
  ghdiwd false && (1 / 0 == 0)
  ghdiwd true || (1 / 0 == 0)
  ghad? true
    les creux
  khlas
khlas ghdiwd
""",
            encoding="utf-8",
        )
        rc = main(["run", str(src_file)])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert captured.out == "10\nghad!\nfalse\ntrue\n"

    @pytest.mark.parametrize(
        ("body", "expected_line", "expected_substr"),
        [
            ("ghdiwd 10 / 0", 2, "Division by zero"),
            ('ghdiwd 1 + "a"', 2, "Type mismatch"),
            ("ghad? 42\n    ghdiwd 1\n  khlas", 2, "Expected boolean"),
            ("ghdiwd missing_var", 2, "Undefined variable 'missing_var'"),
        ],
    )
    def test_runtime_errors_format(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
        body: str,
        expected_line: int,
        expected_substr: str,
    ) -> None:
        src_file = tmp_path / "err.ghdiwd"
        src_file.write_text(f"ya rayan\n  {body}\nkhlas ghdiwd\n", encoding="utf-8")

        rc = main(["run", str(src_file)])
        captured = capsys.readouterr()
        assert rc != 0
        assert captured.err.startswith(f"GHAD ERROR: [Line {expected_line}]")
        assert expected_substr in captured.err
