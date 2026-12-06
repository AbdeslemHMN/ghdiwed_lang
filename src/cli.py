"""Command-line interface for the ghdiwd compiler."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

from src.codegen import generate_c
from src.lexer import GhadError
from src.parser import parse

RAYAN_BANNER = r"""
   _____ _    _ _____ _____ _    _ _____  
  / ____| |  | |  __ \_   _| |  | |  __ \ 
 | |  __| |__| | |  | || | | |  | | |  | |
 | | |_ |  __  | |  | || | | |  | | |  | |
 | |__| | |  | | |__| || |_| |__| | |__| |
  \_____|_|  |_|_____/_____|\____/|_____/ 
         ★ RAYAN MODE ACTIVATED ★
"""

RAYAN_SUCCESS_MSG = "YA RAYAN! Compilation succeeded — pure 100% certified GHAD energy!"
RAYAN_DRAMATIC_FOOTER = (
    "KHLAAS!! Rayan himself shook his head at this code. Fix it before it gets more ghad!"
)


def compile_file(
    source_path: Path,
    output_path: Path,
    *,
    emit_c: bool = False,
) -> None:
    """Compile a .ghdiwd source file into a native executable using gcc."""
    if not source_path.is_file():
        raise GhadError(f"Source file not found: '{source_path}'")

    source_text = source_path.read_text(encoding="utf-8")
    program = parse(source_text)
    c_code = generate_c(program)

    if emit_c:
        sys.stdout.write(c_code)
        if not c_code.endswith("\n"):
            sys.stdout.write("\n")
        sys.stdout.flush()

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ghdiwd_") as tmp_dir:
        c_file = Path(tmp_dir) / "program.c"
        c_file.write_text(c_code, encoding="utf-8")

        result = subprocess.run(
            ["gcc", "-std=c99", "-O2", "-o", str(output_path), str(c_file)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            err_detail = result.stderr.strip() or "gcc compilation failed"
            raise GhadError(f"C compilation failed: {err_detail}")


def run_file(
    source_path: Path,
    *,
    emit_c: bool = False,
    rayan_mode: bool = False,
) -> int:
    """Compile a .ghdiwd file to a temporary binary, run it, and clean up."""
    with tempfile.TemporaryDirectory(prefix="ghdiwd_run_") as tmp_dir:
        binary_path = Path(tmp_dir) / "ghdiwd_bin"
        compile_file(source_path, binary_path, emit_c=emit_c)

        if rayan_mode:
            sys.stdout.write(f"{RAYAN_BANNER}\n{RAYAN_SUCCESS_MSG}\n")
            sys.stdout.flush()

        proc = subprocess.run(
            [str(binary_path)],
            capture_output=True,
            text=True,
        )
        if proc.stdout:
            sys.stdout.write(proc.stdout)
            sys.stdout.flush()
        if proc.stderr:
            if rayan_mode and proc.returncode != 0:
                sys.stderr.write(f"{proc.stderr.rstrip()}\n{RAYAN_DRAMATIC_FOOTER}\n")
            else:
                sys.stderr.write(proc.stderr)
            sys.stderr.flush()
        return proc.returncode


def _add_common_flags(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument(
        "--emit-c",
        action="store_true",
        help="Print the generated C99 source code before compiling.",
    )
    subparser.add_argument(
        "--rayan-mode",
        action="store_true",
        help="Enable celebratory Rayan/ghad ASCII banner and dramatic error output.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ghdiwd",
        description="Compiler and runner for the ghdiwd programming language.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_cmd = subparsers.add_parser(
        "build",
        help="Compile a .ghdiwd file into a native binary.",
    )
    build_cmd.add_argument("file", type=Path, help="Path to the .ghdiwd source file.")
    build_cmd.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Path to the output executable.",
    )
    _add_common_flags(build_cmd)

    run_cmd = subparsers.add_parser(
        "run",
        help="Compile and immediately execute a .ghdiwd file.",
    )
    run_cmd.add_argument("file", type=Path, help="Path to the .ghdiwd source file.")
    _add_common_flags(run_cmd)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            compile_file(args.file, args.output, emit_c=args.emit_c)
            if args.rayan_mode:
                sys.stdout.write(f"{RAYAN_BANNER}\n{RAYAN_SUCCESS_MSG}\n")
                sys.stdout.flush()
            return 0
        if args.command == "run":
            return run_file(
                args.file,
                emit_c=args.emit_c,
                rayan_mode=args.rayan_mode,
            )
    except GhadError as exc:
        if args.rayan_mode:
            sys.stderr.write(f"{exc} — {RAYAN_DRAMATIC_FOOTER}\n")
        else:
            sys.stderr.write(f"{exc}\n")
        sys.stderr.flush()
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
