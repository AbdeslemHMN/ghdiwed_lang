/* Pyodide Web Worker for the ghdiwd online playground */

const PYODIDE_BASE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
const MODULES = [
  "__init__.py",
  "lexer.py",
  "ast_nodes.py",
  "parser.py",
  "interpreter.py",
  "codegen.py",
];

let pyodide = null;
let readyPromise = null;

async function initPyodide() {
  self.postMessage({ type: "status", text: "Loading Pyodide..." });
  importScripts(PYODIDE_BASE + "pyodide.js");
  pyodide = await loadPyodide({ indexURL: PYODIDE_BASE });

  self.postMessage({ type: "status", text: "Loading ghdiwd..." });
  pyodide.FS.mkdirTree("/home/pyodide/src");
  for (const mod of MODULES) {
    const resp = await fetch(`./ghdiwd_src/${mod}`);
    if (!resp.ok) {
      throw new Error(`Failed to fetch ./ghdiwd_src/${mod} (HTTP ${resp.status})`);
    }
    const text = await resp.text();
    pyodide.FS.writeFile(`/home/pyodide/src/${mod}`, text, { encoding: "utf8" });
  }

  pyodide.runPython(`
import importlib
import json
import sys

if "/home/pyodide" not in sys.path:
    sys.path.insert(0, "/home/pyodide")
importlib.invalidate_caches()

from src.parser import parse
from src.interpreter import interpret
from src.codegen import generate_c
from src.lexer import GhadError

def _ghdiwd_execute(source: str) -> str:
    c_code = ""
    try:
        program = parse(source)
        c_code = generate_c(program)
        output = interpret(program)
        return json.dumps({"ok": True, "output": output, "cCode": c_code})
    except GhadError as exc:
        return json.dumps({"ok": False, "error": str(exc), "cCode": c_code})
    except Exception as exc:
        return json.dumps({"ok": False, "error": f"GHAD ERROR: {exc}", "cCode": c_code})
`);

  self.postMessage({ type: "ready" });
}

readyPromise = initPyodide().catch((err) => {
  self.postMessage({ type: "init-error", error: String(err) });
});

self.onmessage = async (event) => {
  const msg = event.data;
  if (!msg || msg.type !== "run") return;

  await readyPromise;
  if (!pyodide) {
    self.postMessage({
      type: "result",
      id: msg.id,
      ok: false,
      error: "GHAD ERROR: Pyodide runtime failed to initialize.",
      cCode: "",
    });
    return;
  }

  try {
    const execFn = pyodide.globals.get("_ghdiwd_execute");
    const raw = execFn(msg.code);
    const parsed = JSON.parse(raw);
    self.postMessage({
      type: "result",
      id: msg.id,
      ...parsed,
    });
  } catch (err) {
    self.postMessage({
      type: "result",
      id: msg.id,
      ok: false,
      error: `GHAD ERROR: ${String(err)}`,
      cCode: "",
    });
  }
};
