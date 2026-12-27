"""Safe Source Rename-Impact Preview (F076, C12/C07) — strictly read-only analysis.

Never mutates files, never performs blind text replacement, and never runs schema migrations.
Reuses :class:`NavigationService` to partition owner-scoped proven usages, uncertain dynamic
candidates, generated `.d.ts` artifacts, and schema/migration notes.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Any
from pygls import uris

from frappe_engine.bench_graph import FrappeEngine
from frappe_engine.security import safe_read_text
from frappe_vscode.navigation_service import NavigationService

_VALID_FIELDNAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_VALID_DOCTYPE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _-]*$")


@dataclass(frozen=True, slots=True)
class ImpactUsage:
    file_path: str
    line: int
    col: int
    provenance: str


@dataclass(frozen=True, slots=True)
class RenameImpactReport:
    """Strictly read-only rename-impact preview report."""

    target_kind: str  # "doctype" | "field"
    owner_doctype: str
    fieldname: str | None
    proposed_name: str
    read_only: bool
    valid_proposed_name: bool
    validation_error: str | None
    proven_usages: tuple[ImpactUsage, ...]
    uncertain_candidates: tuple[ImpactUsage, ...]
    generated_artifacts: tuple[str, ...]
    migration_notes: tuple[str, ...]
    coverage_complete: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_kind": self.target_kind,
            "owner_doctype": self.owner_doctype,
            "fieldname": self.fieldname,
            "proposed_name": self.proposed_name,
            "read_only": self.read_only,
            "valid_proposed_name": self.valid_proposed_name,
            "validation_error": self.validation_error,
            "proven_usages": [
                {
                    "file_path": u.file_path,
                    "line": u.line,
                    "col": u.col,
                    "provenance": u.provenance,
                }
                for u in self.proven_usages
            ],
            "uncertain_candidates": [
                {
                    "file_path": u.file_path,
                    "line": u.line,
                    "col": u.col,
                    "provenance": u.provenance,
                }
                for u in self.uncertain_candidates
            ],
            "generated_artifacts": list(self.generated_artifacts),
            "migration_notes": list(self.migration_notes),
            "coverage_complete": self.coverage_complete,
        }


def _find_generated_dts_artifacts(
    engine: FrappeEngine, owner_doctype: str
) -> tuple[str, ...]:
    """Scan authorized app directories for generated `.d.ts` files referencing *owner_doctype*."""
    snap = engine.get_snapshot()
    roots = list(snap.discovery.app_paths.values())
    if not roots:
        return ()
    norm_roots = tuple(roots)
    found: list[str] = []
    marker = f"DocType: {owner_doctype}"
    for app_root in roots:
        if not os.path.isdir(app_root):
            continue
        for dirpath, dirnames, filenames in os.walk(app_root):
            dirnames[:] = [
                d for d in dirnames if d not in (".git", "node_modules", "__pycache__", ".venv")
            ]
            for fn in filenames:
                if not fn.endswith(".d.ts"):
                    continue
                full = os.path.join(dirpath, fn)
                try:
                    text = safe_read_text(full, norm_roots)
                except Exception:
                    continue
                if marker in text:
                    found.append(full)
    return tuple(sorted(found))


def preview_rename_impact(
    engine: FrappeEngine,
    *,
    target_kind: str,
    owner_doctype: str,
    proposed_name: str,
    fieldname: str | None = None,
) -> RenameImpactReport:
    """Compute a strictly read-only rename-impact preview for a DocType or owner-scoped field."""
    if target_kind == "field":
        if not _VALID_FIELDNAME_RE.match(proposed_name or ""):
            return RenameImpactReport(
                target_kind=target_kind,
                owner_doctype=owner_doctype,
                fieldname=fieldname,
                proposed_name=proposed_name,
                read_only=True,
                valid_proposed_name=False,
                validation_error=(
                    f"Proposed fieldname `{proposed_name}` must be lowercase snake_case starting with a letter."
                ),
                proven_usages=(),
                uncertain_candidates=(),
                generated_artifacts=(),
                migration_notes=(),
                coverage_complete=False,
            )
    elif target_kind == "doctype":
        if not _VALID_DOCTYPE_RE.match(proposed_name or ""):
            return RenameImpactReport(
                target_kind=target_kind,
                owner_doctype=owner_doctype,
                fieldname=None,
                proposed_name=proposed_name,
                read_only=True,
                valid_proposed_name=False,
                validation_error=f"Proposed DocType name `{proposed_name}` is invalid.",
                proven_usages=(),
                uncertain_candidates=(),
                generated_artifacts=(),
                migration_notes=(),
                coverage_complete=False,
            )

    nav = NavigationService(engine)
    if target_kind == "field" and fieldname:
        ref_report = nav.find_field_references(owner_doctype, fieldname)
        notes = (
            f"Renaming field `{owner_doctype}.{fieldname}` -> `{proposed_name}` requires a schema migration patch (`frappe.model.rename_field`).",
            "Review Custom Fields, Property Setters, Print Formats, Reports, and Client Scripts referencing this field.",
        )
    else:
        ref_report = nav.find_doctype_references(owner_doctype)
        notes = (
            f"Renaming DocType `{owner_doctype}` -> `{proposed_name}` requires `frappe.rename_doc('DocType', ...)` and updating hooks/fixtures.",
            "Review Link/Table options, Workspace shortcuts, and Permissions referencing this DocType.",
        )

    def _to_usages(locs: tuple[Any, ...], prov: str) -> tuple[ImpactUsage, ...]:
        out: list[ImpactUsage] = []
        for loc in locs:
            fs_path = uris.to_fs_path(loc.uri) or loc.uri
            out.append(
                ImpactUsage(
                    file_path=fs_path,
                    line=loc.range.start.line + 1,
                    col=loc.range.start.character,
                    provenance=prov,
                )
            )
        return tuple(out)

    generated = _find_generated_dts_artifacts(engine, owner_doctype)
    return RenameImpactReport(
        target_kind=target_kind,
        owner_doctype=owner_doctype,
        fieldname=fieldname,
        proposed_name=proposed_name,
        read_only=True,
        valid_proposed_name=True,
        validation_error=None,
        proven_usages=_to_usages(ref_report.proven, "proven"),
        uncertain_candidates=_to_usages(ref_report.uncertain, "uncertain"),
        generated_artifacts=generated,
        migration_notes=notes,
        coverage_complete=ref_report.coverage_complete,
    )
