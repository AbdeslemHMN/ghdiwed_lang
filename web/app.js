/* ghdiwd Web Playground Controller */

const EXAMPLES = {
  hello: `// Hello World in ghdiwd
ya rayan
  ghdiwd "Hello, world!"
khlas ghdiwd
`,
  loop: `// Print numbers 1 through 5
ya rayan
  rayan i ghad 1
  dir_ghad i <= 5
    ghdiwd i
    rayan i ghad i + 1
  khlas
khlas ghdiwd
`,
  fizzbuzz: `// FizzBuzz from 1 to 100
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
`,
};

const RAYAN_BANNER = `   _____ _    _ _____ _____ _    _ _____
  / ____| |  | |  __ \\_   _| |  | |  __ \\
 | |  __| |__| | |  | || | | |  | | |  | |
 | | |_ |  __  | |  | || | | |  | | |  | |
 | |__| | |  | | |__| || |_| |__| | |__| |
  \\_____|_|  |_|_____/_____|\\____/|_____/
         ★ RAYAN MODE ACTIVATED ★`;

const RAYAN_SUCCESS = "YA RAYAN! Execution succeeded — pure 100% certified GHAD energy!";
const RAYAN_DRAMATIC_FOOTER =
  "KHLAAS!! Rayan himself shook his head at this code. Fix it before it gets more ghad!";

// DOM Elements
const editor = document.getElementById("code-editor");
const highlightCode = document.getElementById("highlight-code");
const highlightLayer = document.getElementById("highlight-layer");
const lineNumbers = document.getElementById("line-numbers");
const cursorPos = document.getElementById("cursor-pos");
const exampleSelect = document.getElementById("example-select");
const runBtn = document.getElementById("run-btn");
const stopBtn = document.getElementById("stop-btn");
const rayanToggle = document.getElementById("rayan-toggle");
const shareBtn = document.getElementById("share-btn");
const statusPill = document.getElementById("status-pill");
const terminalOutput = document.getElementById("terminal-output");
const cOutput = document.getElementById("c-output");
const execTimeEl = document.getElementById("exec-time");
const clearBtn = document.getElementById("clear-btn");
const copyCBtn = document.getElementById("copy-c-btn");
const toastEl = document.getElementById("toast");
const tabs = document.querySelectorAll(".tab");

let worker = null;
let workerReady = false;
let isRunning = false;
let runCounter = 0;
let activeRunId = null;
let runStartTime = 0;
let lastCCode = "";

// --- Status & Toast ---

function setStatus(text, kind) {
  statusPill.textContent = text;
  statusPill.className = `status-pill status-${kind}`;
}

let toastTimer = null;
function showToast(message) {
  toastEl.textContent = message;
  toastEl.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2200);
}

// --- URL Hash Sharing (#code=...) ---

function encodeCode(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = "";
  bytes.forEach((b) => {
    bin += String.fromCharCode(b);
  });
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function decodeCode(b64) {
  const padded = b64.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((b64.length + 3) % 4);
  const bin = atob(padded);
  const bytes = Uint8Array.from(bin, (ch) => ch.charCodeAt(0));
  return new TextDecoder().decode(bytes);
}

function loadCodeFromHash() {
  const hash = window.location.hash;
  if (!hash.startsWith("#code=")) return null;
  try {
    return decodeCode(hash.slice(6));
  } catch {
    return null;
  }
}

// --- Syntax Highlighting for ghdiwd ---

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

const TOKEN_RE =
  /(\/\/[^\n]*)|("(?:\\["\\nt]|[^"\\\n])*")|(\bya[ \t]+rayan\b|\bkhlas[ \t]+ghdiwd\b)|(\bghad\?(?!\w)|\b(?:wela|dir_ghad|khlas|les[ \t]+creux)\b)|(\b(?:rayan|ghad|ghdiwd)\b)|(\b(?:true|false)\b)|(\b[0-9]+\b)|(==|!=|<=|>=|&&|\|\||[+\-*/%<>!])/g;

function highlightGhdiwd(code) {
  let out = "";
  let lastIndex = 0;
  TOKEN_RE.lastIndex = 0;

  let match;
  while ((match = TOKEN_RE.exec(code)) !== null) {
    if (match.index > lastIndex) {
      out += escapeHtml(code.slice(lastIndex, match.index));
    }
    const raw = escapeHtml(match[0]);
    if (match[1]) out += `<span class="tok-comment">${raw}</span>`;
    else if (match[2]) out += `<span class="tok-string">${raw}</span>`;
    else if (match[3]) out += `<span class="tok-kw-prog">${raw}</span>`;
    else if (match[4]) out += `<span class="tok-kw-ctrl">${raw}</span>`;
    else if (match[5]) out += `<span class="tok-kw">${raw}</span>`;
    else if (match[6]) out += `<span class="tok-bool">${raw}</span>`;
    else if (match[7]) out += `<span class="tok-num">${raw}</span>`;
    else if (match[8]) out += `<span class="tok-op">${raw}</span>`;
    lastIndex = TOKEN_RE.lastIndex;
  }

  if (lastIndex < code.length) {
    out += escapeHtml(code.slice(lastIndex));
  }
  // Trailing newline keeps scroll height aligned with textarea
  return out + "\n";
}

function updateEditorView() {
  const code = editor.value;
  highlightCode.innerHTML = highlightGhdiwd(code);

  const count = code.split("\n").length;
  let nums = "";
  for (let i = 1; i <= count; i++) {
    nums += i + (i < count ? "\n" : "");
  }
  lineNumbers.textContent = nums;
  updateCursorPosition();
}

function updateCursorPosition() {
  const pos = editor.selectionStart || 0;
  const before = editor.value.slice(0, pos);
  const lines = before.split("\n");
  cursorPos.textContent = `Ln ${lines.length}, Col ${lines[lines.length - 1].length + 1}`;
}

function syncScroll() {
  highlightLayer.scrollTop = editor.scrollTop;
  highlightLayer.scrollLeft = editor.scrollLeft;
  lineNumbers.scrollTop = editor.scrollTop;
}

// --- Worker Lifecycle ---

function startWorker() {
  if (worker) {
    worker.terminate();
  }
  workerReady = false;
  isRunning = false;
  activeRunId = null;
  runBtn.disabled = true;
  stopBtn.disabled = true;
  setStatus("Loading Pyodide...", "loading");

  if (window.location.protocol === "file:") {
    setStatus("Use HTTP server", "error");
    terminalOutput.innerHTML = `<span class="err-text">GHAD ERROR: Cannot load Web Worker from file:// URL.\nStart a local server and open http://localhost:8000 instead:\n\n  python3 -m http.server -d web 8000</span>`;
    return;
  }

  try {
    worker = new Worker("./worker.js?v=2");
  } catch (err) {
    setStatus("Worker failed", "error");
    terminalOutput.innerHTML = `<span class="err-text">GHAD ERROR: Failed to start Web Worker: ${escapeHtml(String(err))}</span>`;
    return;
  }

  worker.onmessage = (event) => {
    const msg = event.data;
    if (!msg) return;

    if (msg.type === "status") {
      setStatus(msg.text, "loading");
      return;
    }

    if (msg.type === "ready") {
      workerReady = true;
      runBtn.disabled = false;
      setStatus("Ready", "ready");
      return;
    }

    if (msg.type === "init-error") {
      setStatus("Load failed", "error");
      terminalOutput.innerHTML = `<span class="err-text">GHAD ERROR: Failed to initialize Pyodide.\n${escapeHtml(msg.error)}</span>`;
      return;
    }

    if (msg.type === "result" && msg.id === activeRunId) {
      isRunning = false;
      activeRunId = null;
      runBtn.disabled = false;
      stopBtn.disabled = true;
      setStatus("Ready", "ready");

      const elapsed = Math.round(performance.now() - runStartTime);
      execTimeEl.textContent = `${elapsed} ms`;
      renderResult(msg);
    }
  };

  worker.onerror = (err) => {
    isRunning = false;
    activeRunId = null;
    runBtn.disabled = !workerReady;
    stopBtn.disabled = true;
    setStatus("Worker error", "error");
    terminalOutput.innerHTML = `<span class="err-text">GHAD ERROR: Worker error: ${escapeHtml(err.message || String(err))}</span>`;
  };
}

function renderResult(msg) {
  lastCCode = msg.cCode || "";
  if (lastCCode) {
    cOutput.textContent = lastCCode;
  } else {
    cOutput.innerHTML = `<span class="muted">No C code generated (fix syntax errors first).</span>`;
  }

  const rayanMode = rayanToggle.checked;

  if (msg.ok) {
    let html = "";
    if (rayanMode) {
      html += `<span class="rayan-banner">${escapeHtml(RAYAN_BANNER)}</span>\n`;
      html += `<span class="rayan-success">${escapeHtml(RAYAN_SUCCESS)}</span>\n\n`;
    }
    if (msg.output) {
      html += escapeHtml(msg.output);
    } else if (!rayanMode) {
      html += `<span class="muted">(Program exited with no output)</span>`;
    }
    terminalOutput.innerHTML = html;
  } else {
    let errText = msg.error || "GHAD ERROR: Unknown error";
    if (rayanMode) {
      errText += `\n${RAYAN_DRAMATIC_FOOTER}`;
    }
    terminalOutput.innerHTML = `<span class="err-text">${escapeHtml(errText)}</span>`;
  }
}

function runCode() {
  if (!workerReady || isRunning) return;
  isRunning = true;
  activeRunId = ++runCounter;
  runStartTime = performance.now();
  runBtn.disabled = true;
  stopBtn.disabled = false;
  execTimeEl.textContent = "";
  setStatus("Running...", "running");
  terminalOutput.innerHTML = `<span class="muted">Running...</span>`;

  worker.postMessage({
    type: "run",
    id: activeRunId,
    code: editor.value,
  });
}

function stopExecution() {
  if (!isRunning) return;
  terminalOutput.innerHTML = `<span class="err-text">GHAD ERROR: Execution stopped by user.</span>`;
  execTimeEl.textContent = "stopped";
  startWorker();
}

// --- Event Listeners ---

editor.addEventListener("input", updateEditorView);
editor.addEventListener("scroll", syncScroll);
editor.addEventListener("click", updateCursorPosition);
editor.addEventListener("keyup", updateCursorPosition);

editor.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    runCode();
    return;
  }
  if (e.key === "Tab") {
    e.preventDefault();
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    editor.value = editor.value.slice(0, start) + "  " + editor.value.slice(end);
    editor.selectionStart = editor.selectionEnd = start + 2;
    updateEditorView();
  }
});

exampleSelect.addEventListener("change", () => {
  const key = exampleSelect.value;
  if (EXAMPLES[key]) {
    editor.value = EXAMPLES[key];
    updateEditorView();
  }
});

runBtn.addEventListener("click", runCode);
stopBtn.addEventListener("click", stopExecution);

clearBtn.addEventListener("click", () => {
  terminalOutput.innerHTML = `<span class="muted">Cleared.</span>`;
  execTimeEl.textContent = "";
});

copyCBtn.addEventListener("click", async () => {
  if (!lastCCode) {
    showToast("Run a program first to generate C code.");
    return;
  }
  try {
    await navigator.clipboard.writeText(lastCCode);
    showToast("Generated C copied to clipboard!");
  } catch {
    showToast("Could not access clipboard.");
  }
});

shareBtn.addEventListener("click", async () => {
  const encoded = encodeCode(editor.value);
  const url = `${window.location.origin}${window.location.pathname}#code=${encoded}`;
  window.history.replaceState(null, "", `#code=${encoded}`);
  try {
    await navigator.clipboard.writeText(url);
    showToast("Shareable link copied to clipboard!");
  } catch {
    showToast("URL updated with shareable #code link!");
  }
});

tabs.forEach((tabBtn) => {
  tabBtn.addEventListener("click", () => {
    const target = tabBtn.dataset.tab;
    tabs.forEach((t) => {
      const active = t.dataset.tab === target;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", String(active));
    });
    document.getElementById("tab-output").classList.toggle("active", target === "output");
    document.getElementById("tab-c-code").classList.toggle("active", target === "c-code");
    copyCBtn.classList.toggle("hidden", target !== "c-code");
  });
});

// --- Initialize ---

const sharedCode = loadCodeFromHash();
editor.value = sharedCode !== null ? sharedCode : EXAMPLES.hello;
updateEditorView();
startWorker();
