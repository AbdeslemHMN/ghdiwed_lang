"""Unit and integration tests for ghdiwd CLI flags (--emit-c and --rayan-mode)."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

import pytest

from src.cli import RAYAN_BANNER, RAYAN_DRAMATIC_FOOTER, RAYAN_SUCCESS_MSG, main

ROOT = Path(__file__).resolve().parent.parent
HELLO_FILE = ROOT / "examples" / "hello.ghdiwd"


class TestDefaultOutputUnchanged:
    def test_run_default_has_no_extra_output(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rc = main(["run", str(HELLO_FILE)])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert captured.out == "Hello, world!\n"
        assert "int main(void)" not in captured.out
        assert "RAYAN MODE" not in captured.out

    def test_build_default_is_silent_on_success(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out_bin = tmp_path / "hello_bin"
        rc = main(["build", str(HELLO_FILE), "-o", str(out_bin)])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.out == ""
        assert captured.err == ""
        assert out_bin.is_file()


class TestEmitCFlag:
    def test_build_emit_c_prints_c_and_builds_binary(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out_bin = tmp_path / "hello_emit"
        rc = main(["build", str(HELLO_FILE), "-o", str(out_bin), "--emit-c"])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert "int main(void)" in captured.out
        assert 'ghad_str("Hello, world!")' in captured.out
        assert out_bin.is_file()

        proc = subprocess.run([str(out_bin)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0
        assert proc.stdout == "Hello, world!\n"

    def test_run_emit_c_prints_c_then_program_output(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rc = main(["run", str(HELLO_FILE), "--emit-c"])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert "int main(void)" in captured.out
        assert captured.out.endswith("Hello, world!\n")


class TestRayanModeFlag:
    def test_build_rayan_mode_success(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out_bin = tmp_path / "hello_rayan"
        rc = main(["build", str(HELLO_FILE), "-o", str(out_bin), "--rayan-mode"])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert RAYAN_BANNER in captured.out
        assert RAYAN_SUCCESS_MSG in captured.out
        assert out_bin.is_file()

    def test_run_rayan_mode_success(self, capsys: pytest.CaptureFixture[str]) -> None:
        rc = main(["run", str(HELLO_FILE), "--rayan-mode"])
        captured = capsys.readouterr()
        assert rc == 0
        assert captured.err == ""
        assert RAYAN_BANNER in captured.out
        assert RAYAN_SUCCESS_MSG in captured.out
        assert captured.out.endswith("Hello, world!\n")

    def test_rayan_mode_dramatic_syntax_error(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        bad_file = tmp_path / "bad.ghdiwd"
        bad_file.write_text('ghdiwd "missing ya rayan"\nkhlas ghdiwd\n', encoding="utf-8")

        rc = main(["run", str(bad_file), "--rayan-mode"])
        captured = capsys.readouterr()
        assert rc == 1
        assert captured.out == ""
        assert captured.err.startswith("GHAD ERROR: [Line 1]")
        assert RAYAN_DRAMATIC_FOOTER in captured.err

    def test_rayan_mode_dramatic_runtime_error(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        err_file = tmp_path / "div0.ghdiwd"
        err_file.write_text("ya rayan\n  ghdiwd 1 / 0\nkhlas ghdiwd\n", encoding="utf-8")

        rc = main(["run", str(err_file), "--rayan-mode"])
        captured = capsys.readouterr()
        assert rc != 0
        assert captured.err.startswith("GHAD ERROR: [Line 2] Division by zero")
        assert RAYAN_DRAMATIC_FOOTER in captured.err

    def test_emit_c_and_rayan_mode_together(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        rc = main(["run", str(HELLO_FILE), "--emit-c", "--rayan-mode"])
        captured = capsys.readouterr()
        assert rc == 0
        assert "int main(void)" in captured.out
        assert RAYAN_BANNER in captured.out
        assert captured.out.endswith("Hello, world!\n")


class TestVSCodeExtensionFiles:
    def test_vscode_extension_json_valid(self) -> None:
        ext_dir = ROOT / "vscode-ghdiwd"
        pkg = json.loads((ext_dir / "package.json").read_text(encoding="utf-8"))
        lang_cfg = json.loads(
            (ext_dir / "language-configuration.json").read_text(encoding="utf-8")
        )
        grammar = json.loads(
            (ext_dir / "syntaxes" / "ghdiwd.tmLanguage.json").read_text(encoding="utf-8")
        )

        assert ".ghdiwd" in pkg["contributes"]["languages"][0]["extensions"]
        assert lang_cfg["comments"]["lineComment"] == "//"
        assert grammar["scopeName"] == "source.ghdiwd"
