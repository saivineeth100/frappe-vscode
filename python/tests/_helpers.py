"""Shared path and fixture helpers for the Python test suite."""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Literal

TESTS_DIR = pathlib.Path(__file__).resolve().parent
PYTHON_DIR = TESTS_DIR.parent
REPO_ROOT = PYTHON_DIR.parent
BUNDLED_LIBS_DIR = PYTHON_DIR.parent / "bundled" / "libs"


def ensure_python_paths() -> None:
    """Ensure ``python/`` and ``bundled/libs/`` precede ``site-packages`` on ``sys.path``."""
    target_paths: list[str] = [str(PYTHON_DIR)]
    if BUNDLED_LIBS_DIR.is_dir():
        target_paths.append(str(BUNDLED_LIBS_DIR))

    target_resolved = {pathlib.Path(p).resolve() for p in target_paths}
    sys.path[:] = [
        p for p in sys.path if not p or pathlib.Path(p).resolve() not in target_resolved
    ]
    for idx, path_str in enumerate(target_paths):
        sys.path.insert(idx, path_str)


ensure_python_paths()

from frappe_engine.diagnostics.models import (  # noqa: E402
    BranchRef,
    CapturedSourceIdentity,
    DiagnosticFinding,
    DiagnosticSeverity,
    Evidence,
    EvidenceField,
    FindingKey,
    ProofOrigin,
    SourceRole,
    SubjectKind,
)
from frappe_engine.models import (  # noqa: E402
    AnalysisSource,
    BufferRevision,
    DiskRevision,
    SourceLanguage,
    digest_source_text,
)
from frappe_engine.spans import SourceSpan  # noqa: E402


def make_analysis_source(
    path: str,
    text: str,
    lang: SourceLanguage = SourceLanguage.PYTHON,
    *,
    origin: Literal["disk", "live_editor"] = "disk",
) -> AnalysisSource:
    """Create a deterministic ``AnalysisSource`` for unit and integration tests."""
    digest = digest_source_text(text)
    if origin == "live_editor":
        rev: DiskRevision | BufferRevision = BufferRevision(
            document_instance=1,
            editor_version=1,
            change_generation=1,
            text_digest=digest,
        )
    else:
        rev = DiskRevision(
            canonical_path=path,
            dev=0,
            ino=0,
            mtime_ns=0,
            size_bytes=len(text.encode("utf-8")),
            byte_digest=digest,
            text_digest=digest,
        )
    return AnalysisSource(
        canonical_path=path,
        origin=origin,
        language=lang,
        text=text,
        revision=rev,
        source_generation=1,
    )


def make_test_finding(
    src: AnalysisSource,
    rule_id: str,
    span: SourceSpan,
    message: str = "Issue",
    fields: dict[str, str] | None = None,
) -> DiagnosticFinding:
    """Create a synthetic ``DiagnosticFinding`` for focused unit tests."""
    ident = CapturedSourceIdentity(
        canonical_path=src.canonical_path,
        origin=src.origin,
        language=src.language,
        role=next(iter(SourceRole)),
        text_digest=digest_source_text(src.text),
        revision=src.revision,
        engine_epoch=1,
        source_generation=src.source_generation,
    )
    ev_fields = tuple(EvidenceField(name=k, value=v) for k, v in (fields or {}).items())
    return DiagnosticFinding(
        key=FindingKey(rule_id=rule_id, source=ident, subject_span=span, discriminator="test"),
        primary_span=span,
        severity=DiagnosticSeverity.WARNING,
        message=message,
        evidence=(
            Evidence(
                branch=BranchRef(rule_id=rule_id, branch="0"),
                kind=SubjectKind.CALL,
                subject_span=span,
                primary_span=span,
                suppression_span=span,
                discriminator="test",
                proof_origin=next(iter(ProofOrigin)),
                fields=ev_fields,
            ),
        ),
    )


def make_mini_bench(tmp: pathlib.Path, *, frappe_ver: str = "15.0.0") -> pathlib.Path:
    """Create a realistic isolated mini Frappe bench for Python unit tests."""
    bench = tmp / "bench"
    sites = bench / "sites"
    sites.mkdir(parents=True, exist_ok=True)
    (sites / "apps.txt").write_text("frappe\ndemo_app\n", encoding="utf-8")
    (sites / "common_site_config.json").write_text("{}", encoding="utf-8")

    frappe_pkg = bench / "apps" / "frappe" / "frappe"
    (frappe_pkg / "core" / "doctype" / "user").mkdir(parents=True, exist_ok=True)
    (frappe_pkg / "__init__.py").write_text(f"__version__ = '{frappe_ver}'\n", encoding="utf-8")
    (frappe_pkg / "hooks.py").write_text("app_name = 'frappe'\n", encoding="utf-8")
    (frappe_pkg / "core" / "doctype" / "user" / "user.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "User",
                "module": "Core",
                "fields": [
                    {"fieldname": "email", "fieldtype": "Data", "label": "Email", "reqd": 1},
                ],
            }
        ),
        encoding="utf-8",
    )

    app_pkg = bench / "apps" / "demo_app" / "demo_app"
    (app_pkg / "demo_module" / "doctype" / "demo_doc").mkdir(parents=True, exist_ok=True)
    (app_pkg / "demo_module" / "report" / "demo_summary").mkdir(parents=True, exist_ok=True)
    (app_pkg / "demo_module" / "custom").mkdir(parents=True, exist_ok=True)
    (app_pkg / "fixtures").mkdir(parents=True, exist_ok=True)
    (app_pkg / "patches").mkdir(parents=True, exist_ok=True)
    (app_pkg / "__init__.py").write_text("__version__ = '1.0.0'\n", encoding="utf-8")
    (app_pkg / "modules.txt").write_text("Demo Module\n", encoding="utf-8")

    (app_pkg / "demo_module" / "doctype" / "demo_doc" / "demo_doc.json").write_text(
        json.dumps(
            {
                "doctype": "DocType",
                "name": "Demo Doc",
                "module": "Demo Module",
                "fields": [
                    {"fieldname": "title", "fieldtype": "Data", "label": "Title", "reqd": 1},
                ],
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "demo_module" / "report" / "demo_summary" / "demo_summary.json").write_text(
        json.dumps(
            {
                "doctype": "Report",
                "report_name": "Demo Summary",
                "ref_doctype": "Demo Doc",
                "report_type": "Script Report",
                "module": "Demo Module",
                "is_standard": "Yes",
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "hooks.py").write_text(
        "app_name = 'demo_app'\n"
        "doc_events = {\n"
        "    'Demo Doc': {\n"
        "        'validate': 'demo_app.api.on_validate',\n"
        "    }\n"
        "}\n"
        "override_doctype_class = {\n"
        "    'Demo Doc': 'demo_app.overrides.CustomDemoDoc',\n"
        "}\n"
        "override_whitelisted_methods = {\n"
        "    'frappe.ping': 'demo_app.api.custom_ping',\n"
        "}\n"
        "doctype_js = {\n"
        "    'Demo Doc': 'public/js/demo_doc.js',\n"
        "}\n",
        encoding="utf-8",
    )
    (app_pkg / "fixtures" / "custom_field.json").write_text(
        json.dumps(
            [
                {
                    "doctype": "Custom Field",
                    "dt": "Demo Doc",
                    "fieldname": "custom_tag",
                    "fieldtype": "Data",
                    "label": "Custom Tag",
                },
                {
                    "doctype": "Property Setter",
                    "doc_type": "Demo Doc",
                    "field_name": "title",
                    "property": "label",
                    "value": "Document Title",
                },
            ]
        ),
        encoding="utf-8",
    )
    (app_pkg / "demo_module" / "custom" / "user.json").write_text(
        json.dumps(
            {
                "doctype": "User",
                "custom_fields": [
                    {
                        "dt": "User",
                        "fieldname": "custom_badge",
                        "fieldtype": "Data",
                        "label": "Custom Badge",
                    }
                ],
                "property_setters": [],
            }
        ),
        encoding="utf-8",
    )
    (app_pkg / "patches.txt").write_text(
        "[pre_model_sync]\n"
        "demo_app.patches.v1_init\n"
        "[post_model_sync]\n"
        "demo_app.patches.v2_backfill\n",
        encoding="utf-8",
    )
    (app_pkg / "patches" / "v1_init.py").write_text("def execute():\n    pass\n", encoding="utf-8")
    (app_pkg / "patches" / "v2_backfill.py").write_text("def execute():\n    pass\n", encoding="utf-8")
    (app_pkg / "api.py").write_text(
        "import frappe\n"
        "def on_validate(doc, method=None):\n"
        "    frappe.throw('Untranslated')\n"
        "    return frappe.db.get_value('Demo Doc', doc.name, 'title')\n"
        "@frappe.whitelist()\n"
        "def custom_ping():\n"
        "    return 'pong'\n",
        encoding="utf-8",
    )
    (app_pkg / "README.txt").write_text("hello bench\n", encoding="utf-8")
    return bench
