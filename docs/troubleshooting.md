# Troubleshooting

[Home](index.md) · [Getting started](getting-started.md)

| Problem | What to check |
|---|---|
| No apps in the sidebar | Open the correct bench or app workspace. Check `frappe-vscode.benchPath`, then restart or refresh the extension. |
| Missing completion or field suggestions | Check the selected site, available app source and exported metadata. Refresh apps after relevant changes. |
| Python version error | Use the supported Python environment or configure the interpreter override. |
| Unexpected diagnostic | Check the code, relevant framework version and available metadata; distinguish a definite error from a review notice. Check the installed diagnostic catalogue. |
| AI client cannot connect | Check the AI & MCP view, whether MCP is enabled and the configuration supplied to the client. |

## Report a problem

Open View → Output and select Frappe Framework Support for VS Code. Include the extension version, Frappe version, workspace type and a minimal example when reporting a problem. Remove credentials and private business data from logs.

[Report an issue](https://github.com/saivineeth100/frappe-vscode/issues) · [Ask for help](https://github.com/saivineeth100/frappe-vscode/discussions)

## Index or cache unavailable

An incompatible cache, another unverified writer or insufficient disk space can prevent indexing and validation. Do not manually remove a live SQLite WAL/SHM file or site data. Check the exact host and cache identity, close only owned work normally and use the qualified index maintenance action when available.

Unknown coverage is not a clean validation result.
