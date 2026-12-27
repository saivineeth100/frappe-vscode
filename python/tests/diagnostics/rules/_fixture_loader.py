"""Shared loader for Plan 04 per-category diagnostic fixture files (Task 06b.6)."""

from __future__ import annotations

import json
import pathlib
from typing import Any

from frappe_engine.diagnostics.context import ValidationRequest
from frappe_engine.diagnostics.models import DiagnosticResult
from frappe_engine.diagnostics.policy import HostDiagnosticConfig
from frappe_engine.diagnostics.service import ValidationService
from frappe_engine.models import (
    AnalysisSource,
    BufferRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.registry import get_registry

FIXTURES_DIR = pathlib.Path(__file__).resolve().parents[1] / "fixtures"

_LANG_MAP: dict[str, SourceLanguage] = {
    "python": SourceLanguage.PYTHON,
    "javascript": SourceLanguage.JAVASCRIPT,
    "json": SourceLanguage.JSON,
    "patches": SourceLanguage.PATCHES,
}


def load_category_fixture(category: str) -> dict[str, Any]:
    """Load and validate ``python/tests/diagnostics/fixtures/<category>.json``."""
    path = FIXTURES_DIR / f"{category}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing diagnostic fixture file: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("category") != category:
        raise ValueError(f"Invalid fixture header in {path}")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"Fixture {path} must contain a non-empty 'cases' list")
    return data


def run_fixture_case(
    case: dict[str, Any],
    *,
    service: ValidationService | None = None,
    lookup: Any | None = None,
) -> DiagnosticResult:
    """Execute one declarative fixture case through :class:`ValidationService`."""
    svc = service or ValidationService()
    lang = _LANG_MAP[case["language"]]
    code = str(case["code"])
    rel_path = str(case.get("rel_path") or f"my_app/sample.{lang.value}")
    canonical_path = str(case.get("canonical_path") or f"/b/apps/my_app/{rel_path}")
    app_name = case.get("app_name", "my_app")
    frappe_version = case.get("frappe_version")
    registry = get_registry(frappe_version) if frappe_version else get_registry("16.0.0")

    host_cfg = HostDiagnosticConfig()
    if case.get("enable_rules"):
        from frappe_engine.diagnostics.models import DiagnosticSeverity
        from frappe_engine.diagnostics.policy import RuleOverride

        host_cfg = HostDiagnosticConfig(
            rules={
                r: RuleOverride(enabled=True, severity=DiagnosticSeverity.WARNING)
                for r in case["enable_rules"]
            },
        )

    src = AnalysisSource(
        canonical_path=canonical_path,
        origin="live_editor",
        language=lang,
        text=code,
        revision=BufferRevision(1, 1, 1, digest_source_text(code)),
        source_generation=1,
    )
    req = ValidationRequest(
        source=src,
        app_name=app_name,
        rel_path=rel_path,
        host_config=host_cfg,
        registry=registry,
        lookup=lookup,
    )
    return svc.validate(req)
