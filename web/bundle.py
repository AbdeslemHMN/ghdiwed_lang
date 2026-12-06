"""Bundle ghdiwd Python compiler modules into web/ghdiwd_src/ for static hosting."""

from __future__ import annotations

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
DEST_DIR = Path(__file__).resolve().parent / "ghdiwd_src"

MODULES = [
    "__init__.py",
    "lexer.py",
    "ast_nodes.py",
    "parser.py",
    "interpreter.py",
    "codegen.py",
]


def bundle() -> Path:
    """Copy the required compiler modules from src/ into web/ghdiwd_src/."""
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    for name in MODULES:
        src_file = SRC_DIR / name
        if not src_file.is_file():
            raise FileNotFoundError(f"Missing compiler module: {src_file}")
        shutil.copy2(src_file, DEST_DIR / name)
    return DEST_DIR


if __name__ == "__main__":
    out = bundle()
    print(f"Bundled {len(MODULES)} modules into {out}")
