"""Dependency tracking for background diagnostics."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json

_TOUCHED: ContextVar[set[tuple[str, str]] | None] = ContextVar("frappe_diagnostic_inputs", default=None)


def depend_on(kind: str, name: str) -> None:
    names = _TOUCHED.get()
    if names is not None:
        names.add((kind, name.strip().lower() if kind == "doctype" else name))


@contextmanager
def collect_inputs():
    names = set()
    token = _TOUCHED.set(names)
    try:
        yield names
    finally:
        _TOUCHED.reset(token)


def input_signature(snapshot, kind: str, name: str):
    if kind == "doctype":
        schema = snapshot.get_doctype(name)
        return snapshot.editor_schemas.fingerprints.get(schema.name) if schema and snapshot.editor_schemas else None
    if kind == "symbols":
        node = snapshot.get_python_module(name)
        return snapshot.file_payloads.get(node.file_path, {}).get("digest") if node else None
    if kind == "bindings":
        return json.dumps(snapshot.bindings_by_module.get(name), sort_keys=True)
    if kind == "file":
        return snapshot.file_payloads.get(name, {}).get("digest")
    if kind == "patches":
        app = snapshot.apps.get(name)
        if app:
            import os
            path = os.path.normcase(os.path.join(app.path, app.name, "patches.txt"))
            return snapshot.file_payloads.get(path, {}).get("text")
        return None
    if kind == "hooks":
        return snapshot.hooks_signature
    if kind == "hook_names":
        return snapshot.hook_names_signature
    return None
