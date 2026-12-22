# Getting started

[Home](index.md) · [Features](features.md)

## Install and open your workspace

1. Install [Frappe Framework Support for VS Code](https://marketplace.visualstudio.com/items?itemName=saivineeth.frappe-vscode) and the required Microsoft Python extension.
2. Open your Frappe Bench or app workspace in VS Code. When working in WSL or a Dev Container, open the workspace in that environment.
3. Select the Python environment for your bench. The extension requires VS Code 1.109 or later within the 1.x supported range and Python 3.11–3.14. Check the release notes for supported Frappe versions and host combinations. The intended v15/v16 support is not a substitute for verified compatibility of the installed build.
4. Open the Frappe Apps view to explore available DocTypes. Choose the active site where your workspace supports site selection.

## If your bench is not detected

In VS Code Settings, search for `frappe-vscode.benchPath`. Set it to the absolute path of your bench in the environment where VS Code is running. For example:

```json
{
  "frappe-vscode.benchPath": "/home/frappe/frappe-bench"
}
```

Use the extension's restart command if required. If the interpreter is wrong, review the selected Python interpreter or the `frappe-vscode.interpreter` override.

Leave `frappe-vscode.frappeVersion` on `auto` where possible. Set the correct version explicitly only if detection is incorrect.

## Your first task

Open a Python controller or JavaScript form script. Try typing a DocType name in a supported Frappe API. Use the completion list to choose an existing DocType, then try field completion or go to its definition.

[Explore features](features.md) · [Troubleshooting](troubleshooting.md)

## Index and cache

The extension keeps its source index in a SQLite cache, so it can look up files and symbols without loading the whole workspace into memory. Unsaved edits are visible only to the relevant active editor context; they are not written to the durable index.

If the cache needs rebuilding, only the identified extension-owned cache may be rebuilt when its schema history and ownership are known. Application source and site data are never removed. If the cache cannot be safely opened or rebuilt, analysis is marked unavailable or incomplete.
