# `ghdiwd` Programming Language

`ghdiwd` is a fun, dynamically typed, imperative programming language and native compiler inspired by Rayan's catchphrase **"ghad"**.

Every `.ghdiwd` program is compiled through a full Python 3 compiler pipeline into standalone C99 code and built into a native executable via `gcc`:

```text
source.ghdiwd  ──▶  Lexer  ──▶  Recursive-Descent Parser (AST)  ──▶  C99 Codegen  ──▶  gcc  ──▶  Native Binary
```

See [SPEC.md](SPEC.md) for the complete formal language specification and EBNF grammar.

---

## Prerequisites

- **Python 3.10+**
- **GCC** (C compiler supporting C99)

### Installing `gcc`

#### Linux

- **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install -y build-essential python3 python3-venv
  ```
- **Fedora:**
  ```bash
  sudo dnf install -y gcc python3
  ```
- **Arch Linux:**
  ```bash
  sudo pacman -S --needed gcc python
  ```

#### macOS

Install Apple's Command Line Tools (provides `gcc`/`clang`):

```bash
xcode-select --install
```

Or install GNU GCC via Homebrew:

```bash
brew install gcc
```

#### Windows

Choose one of the following options:

1. **MSYS2 / MinGW-w64 (Native Windows):**
   - Download and install [MSYS2](https://www.msys2.org/).
   - Open the **MSYS2 UCRT64** terminal and install GCC:
     ```bash
     pacman -S --needed mingw-w64-ucrt-x86_64-gcc
     ```
   - Add `C:\msys64\ucrt64\bin` to your Windows **System Environment Variables → Path** (or in PowerShell for the current session: `$env:Path += ";C:\msys64\ucrt64\bin"`).
   - Open a new terminal and verify with `gcc --version`.
2. **WSL (Windows Subsystem for Linux):**
   - Run `wsl --install` in an Administrator PowerShell, then follow the **Ubuntu / Debian** Linux instructions above.

---

## Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd ghdiwd-lang
   ```

2. **Create a virtual environment:**
   - Linux / macOS:
     ```bash
     python3 -m venv .venv
     ```
   - Windows:
     ```powershell
     python -m venv .venv
     ```

3. **Activate the virtual environment:**
   - **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     ```
   - **Windows PowerShell:**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows CMD:**
     ```cmd
     .venv\Scripts\activate.bat
     ```

4. **Install `ghdiwd` in editable mode (and `pytest` for tests):**
   ```bash
   pip install -e .
   pip install pytest
   ```

Verify the CLI is available:
```bash
ghdiwd --help
```

---

## Language Quick Reference & Use Cases

### Syntax Reference

| Feature | Syntax | Notes |
|---|---|---|
| Program delimiters | `ya rayan` ... `khlas ghdiwd` | Required start and end of every program |
| Variables | `rayan <name> ghad <expr>` | Dynamically typed (`int`, `string`, `bool`); declares or reassigns |
| Output | `ghdiwd <expr>` | Prints value followed by a newline |
| Conditionals | `ghad? <cond>` ... `wela` ... `khlas` | `wela` (`else`) branch is optional; `<cond>` must be `bool` |
| Loops | `dir_ghad <cond>` ... `khlas` | While-style loop; `<cond>` must be `bool` |
| No-Op | `les creux` | Explicit placeholder statement that does nothing |
| Comments | `// comment` | Single-line comment to end of line |
| Error format | `GHAD ERROR: [Line <n>] <msg>` | Mandatory prefix for all lexical, syntax, and runtime errors |

### Use Case 1: Hello World (`examples/hello.ghdiwd`)

```text
// Hello World in ghdiwd
ya rayan
  ghdiwd "Hello, world!"
khlas ghdiwd
```

Run it:
```bash
ghdiwd run examples/hello.ghdiwd
```

Expected output:
```text
Hello, world!
```

### Use Case 2: Counting Loop (`examples/loop.ghdiwd`)

```text
// Print numbers 1 through 5
ya rayan
  rayan i ghad 1
  dir_ghad i <= 5
    ghdiwd i
    rayan i ghad i + 1
  khlas
khlas ghdiwd
```

Run it:
```bash
ghdiwd run examples/loop.ghdiwd
```

Expected output:
```text
1
2
3
4
5
```

### Use Case 3: FizzBuzz (`examples/fizzbuzz.ghdiwd`)

```text
// FizzBuzz from 1 to 100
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
```

Run it:
```bash
ghdiwd run examples/fizzbuzz.ghdiwd
```

Expected output (100 lines, `1` through `100`):
```text
1
2
Fizz
4
Buzz
...
14
FizzBuzz
...
98
Fizz
Buzz
```

---

## CLI Usage

### Run a program directly (compile, execute, clean up temp files)

```bash
ghdiwd run examples/hello.ghdiwd
```

### Build a standalone native executable

- **Linux / macOS:**
  ```bash
  ghdiwd build examples/hello.ghdiwd -o hello_bin
  ./hello_bin
  ```
- **Windows (PowerShell / CMD):**
  ```powershell
  ghdiwd build examples/hello.ghdiwd -o hello_bin.exe
  .\hello_bin.exe
  ```

### Custom Flags

Both `build` and `run` support two extra flags:

- **`--emit-c`**: Prints the generated C99 source code before compiling.
  ```bash
  ghdiwd run examples/hello.ghdiwd --emit-c
  ghdiwd build examples/hello.ghdiwd -o hello_bin --emit-c
  ```
- **`--rayan-mode`**: Prints a celebratory Rayan/ghad ASCII banner on success, or an extra-dramatic `GHAD ERROR` message on failure.
  ```bash
  ghdiwd run examples/hello.ghdiwd --rayan-mode
  ghdiwd build examples/hello.ghdiwd -o hello_bin --rayan-mode
  ```

You can also combine both flags (`--emit-c --rayan-mode`).

---

## VS Code Syntax Highlighting Setup

The `vscode-ghdiwd/` directory contains a minimal VS Code extension for `.ghdiwd` files (keywords, strings, numbers, booleans, operators, `//` comments, and auto-closing quotes/parentheses).

### Install Locally

- **Linux / macOS (symlink):**
  ```bash
  mkdir -p ~/.vscode/extensions
  ln -s "$(pwd)/vscode-ghdiwd" ~/.vscode/extensions/vscode-ghdiwd
  ```
- **Windows (PowerShell — copy):**
  ```powershell
  New-Item -ItemType Directory -Force "$env:USERPROFILE\.vscode\extensions" | Out-Null
  Copy-Item -Recurse -Force .\vscode-ghdiwd "$env:USERPROFILE\.vscode\extensions\vscode-ghdiwd"
  ```

### Reload & Verify

1. Open the Command Palette in VS Code (**Ctrl+Shift+P** on Windows/Linux, **Cmd+Shift+P** on macOS).
2. Run **`Developer: Reload Window`**.
3. Open `examples/fizzbuzz.ghdiwd` and confirm the bottom-right language status bar displays **`ghdiwd`** with full syntax highlighting.

---

## Online Playground

The `web/` folder contains a 100% client-side online IDE and playground powered by **Pyodide** inside a Web Worker — no backend server required. It runs your `ghdiwd` code directly in the browser, displays generated C99 code, supports **Rayan Mode**, and lets you share snippets via URL hashes (`#code=...`).

### Run Locally

1. (Optional, after editing `src/*.py`) Re-bundle the compiler modules into `web/ghdiwd_src/`:
   ```bash
   python3 web/bundle.py
   ```
2. Start a local static file server:
   ```bash
   python3 -m http.server -d web 8000
   ```
3. Open [http://localhost:8000](http://localhost:8000) in your browser and press **▶ Run** (`Ctrl+Enter`).

### Deploy to GitHub Pages (Free)

Because `web/` is completely self-contained (with bundled Python modules in `web/ghdiwd_src/`), you can deploy it directly:

1. Push your repository to GitHub (make sure `web/ghdiwd_src/` is committed).
2. In your GitHub repo, go to **Settings → Pages**.
3. Under **Build and deployment**, set **Source** to **GitHub Actions** (or use a static workflow uploading `./web`) — or deploy via **Vercel** by setting the project's **Root Directory** to `web` with no build command.

---

## Running the Test Suite

Run all tests with:

```bash
pytest -v
```

### Test Coverage

- **`tests/test_frontend.py`**: Tests the lexer (line/column tracking, keywords, `ghad?`, string escapes, CRLF, lexical `GHAD ERROR`s), AST construction, valid programs, nested `ghad?`/`dir_ghad` blocks, `les creux`, operator precedence/associativity, and syntax errors with line numbers.
- **`tests/test_interpreter.py`**: Tests the pure-Python AST interpreter (`src/interpreter.py`), verifying exact output parity with the compiled C binaries on all files in `examples/`, the infinite-loop guard (`GHAD ERROR: Infinite loop detected!`), strict `bool` vs `int` typing, and negative division truncation.
- **`tests/test_e2e.py`**: Compiles and executes `examples/hello.ghdiwd`, `examples/loop.ghdiwd`, and `examples/fizzbuzz.ghdiwd` via both `ghdiwd run` and `ghdiwd build -o`, verifies dynamic typing, string concatenation, short-circuit `&&`/`||`, `les creux`, and checks runtime `GHAD ERROR` output.
- **`tests/test_cli.py`**: Verifies `--emit-c`, `--rayan-mode` (success, syntax errors, and runtime errors), default output cleanliness, and VS Code extension JSON validity.

---

## Troubleshooting

- **`gcc` is not recognized / not found (Windows):**
  Make sure `C:\msys64\ucrt64\bin` (or your MinGW `bin` folder) is added to your system `PATH`, then restart your terminal and verify with `gcc --version`.
- **VS Code shows `Plain Text` instead of `ghdiwd`:**
  Ensure the file ends with `.ghdiwd`, confirm `vscode-ghdiwd/package.json` exists inside `~/.vscode/extensions/vscode-ghdiwd/`, and run **`Developer: Reload Window`**.
- **PowerShell blocks `.venv\Scripts\Activate.ps1`:**
  Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell, then retry activation.
- **`ghdiwd: command not found`:**
  Make sure your virtual environment is activated and you ran `pip install -e .` from the repository root.
