# `ghdiwd` VS Code Syntax Highlighting

Minimal VS Code extension providing syntax highlighting and language configuration for `.ghdiwd` files.

## Local Installation

Link this folder directly into your VS Code extensions directory:

```bash
ln -s "$(pwd)/vscode-ghdiwd" ~/.vscode/extensions/vscode-ghdiwd
```

*(On Windows PowerShell, copy the folder instead: `Copy-Item -Recurse .\vscode-ghdiwd "$env:USERPROFILE\.vscode\extensions\vscode-ghdiwd"`.)*

Then reload VS Code (**Ctrl+Shift+P** → `Developer: Reload Window`) and open any `.ghdiwd` file.
