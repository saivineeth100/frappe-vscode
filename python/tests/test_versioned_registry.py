"""Comprehensive tests for the modular version-aware Frappe registry and delta engine."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import tempfile
import unittest

PYTHON_DIR = pathlib.Path(__file__).resolve().parent.parent
REPO_ROOT = PYTHON_DIR.parent
BUNDLED_LIBS_DIR = REPO_ROOT / "bundled" / "libs"

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))
if BUNDLED_LIBS_DIR.is_dir() and str(BUNDLED_LIBS_DIR) not in sys.path:
    sys.path.append(str(BUNDLED_LIBS_DIR))

from frappe_engine import (  # pylint: disable=import-error,wrong-import-position
    ArgRole,
    ArgSpec,
    BASELINE_VERSION,
    CompletionGroup,
    DEFAULT_REGISTRY,
    DeprecationInfo,
    DocFieldProperty,
    DocMethodPatch,
    DocMethodSpec,
    EventPatch,
    EventSpec,
    FrappeEngine,
    FrappeSemanticTokenizer,
    FrappeValidator,
    FrappeVersion,
    HookPatch,
    HookShape,
    HookSpec,
    JSArgSpec,
    JSMethodPatch,
    JSMethodSpec,
    JSScope,
    MethodPatch,
    MethodSpec,
    PermissionType,
    QueueName,
    RemovalInfo,
    VersionDelta,
    analyze_js,
    analyze_python,
    build_registry,
    evaluate_hooks_text,
    extract_hooks_cursor_context,
    extract_js_cursor_context,
    get_registry,
    parse_frappe_version,
)


def _write(path: pathlib.Path, content: str) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _build_test_bench(root: pathlib.Path, frappe_version: str = "16.1.0") -> FrappeEngine:
    _write(root / "Procfile", "web: bench serve\n")
    _write(root / "sites" / "apps.txt", "frappe\nmy_app\n")
    _write(root / "apps" / "frappe" / "frappe" / "__init__.py", f'__version__ = "{frappe_version}"\n')
    _write(root / "apps" / "frappe" / "frappe" / "modules.txt", "Core\n")
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "doctype" / "system_settings" / "system_settings.json",
        json.dumps(
            {
                "name": "System Settings",
                "module": "Core",
                "issingle": 1,
                "fields": [
                    {"fieldname": "country", "fieldtype": "Data"},
                    {"fieldname": "time_zone", "fieldtype": "Data"},
                ],
            }
        ),
    )
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice" / "sales_invoice.json",
        json.dumps(
            {
                "name": "Sales Invoice",
                "module": "Core",
                "issingle": 0,
                "fields": [
                    {"fieldname": "customer", "fieldtype": "Data"},
                    {"fieldname": "status", "fieldtype": "Select"},
                    {"fieldname": "items", "fieldtype": "Table", "options": "Sales Invoice Item"},
                ],
            }
        ),
    )
    _write(
        root / "apps" / "frappe" / "frappe" / "core" / "doctype" / "sales_invoice_item" / "sales_invoice_item.json",
        json.dumps(
            {
                "name": "Sales Invoice Item",
                "module": "Core",
                "istable": 1,
                "fields": [
                    {"fieldname": "item_code", "fieldtype": "Data"},
                    {"fieldname": "qty", "fieldtype": "Float"},
                ],
            }
        ),
    )
    _write(root / "apps" / "my_app" / "my_app" / "__init__.py", '__version__ = "1.0.0"\n')
    _write(root / "apps" / "my_app" / "my_app" / "hooks.py", 'app_name = "my_app"\n')

    engine = FrappeEngine(storage_dir=str(root / ".cache"))
    engine.initialize([str(root)], configured_bench_path=str(root))
    return engine


class TestVersionParsingAndEnums(unittest.TestCase):
    """Verify StrEnum compatibility and Frappe version string parsing."""

    def test_str_enums_are_str_compatible(self) -> None:
        self.assertEqual(ArgRole.DOCTYPE, "doctype")
        self.assertEqual(ArgRole.SINGLE_DOCTYPE, "single_doctype")
        self.assertEqual(HookShape.DOC_EVENTS, "doc_events")
        self.assertEqual(CompletionGroup.ORM, "orm")
        self.assertEqual(JSScope.FRM, "frm")
        self.assertEqual(PermissionType.READ, "read")
        self.assertEqual(QueueName.LONG, "long")
        self.assertEqual(DocFieldProperty.READ_ONLY, "read_only")
        self.assertIn("doctype", {ArgRole.DOCTYPE})

    def test_parse_frappe_version(self) -> None:
        self.assertIsNone(parse_frappe_version(None))
        self.assertIsNone(parse_frappe_version(""))
        self.assertIsNone(parse_frappe_version("auto"))
        self.assertIsNone(parse_frappe_version("AUTO"))

        v16 = parse_frappe_version("16.2.1")
        self.assertEqual(v16, FrappeVersion(16, 2, 1))
        self.assertEqual(parse_frappe_version("v16"), FrappeVersion(16, 0, 0))
        self.assertEqual(parse_frappe_version("version-15"), FrappeVersion(15, 0, 0))
        self.assertEqual(parse_frappe_version("16.0.0-dev").major, 16)
        self.assertEqual(parse_frappe_version(15), FrappeVersion(15, 0, 0))
        self.assertEqual(parse_frappe_version((17, 1)), FrappeVersion(17, 1, 0))

        dev = parse_frappe_version("develop")
        self.assertIsNotNone(dev)
        assert dev is not None
        self.assertTrue(dev.is_develop)


class TestV16BaselineRegistry(unittest.TestCase):
    """Verify baseline v16 registry richness, consistency, and tracker sync."""

    def test_v16_baseline_specs_and_derived_sets(self) -> None:
        self.assertEqual(BASELINE_VERSION, 16)
        self.assertEqual(DEFAULT_REGISTRY.resolved_major, 16)
        self.assertFalse(DEFAULT_REGISTRY.clamped)

        reg = DEFAULT_REGISTRY
        # Expanded Python coverage from .tmp/intellisense/
        for name in (
            "frappe.get_doc",
            "frappe.get_lazy_doc",
            "frappe.read_doc",
            "frappe.get_docs",
            "frappe.get_single",
            "frappe.get_single_value",
            "frappe.db.get_single_value",
            "frappe.db.set_single_value",
            "frappe.db.bulk_insert",
            "frappe.db.bulk_update",
            "frappe.has_permission",
            "frappe.permissions.add_permission",
            "frappe.share.add",
            "frappe.client.get_value",
            "frappe.realtime.publish_to_doc",
            "frappe.utils.get_url_to_form",
            "frappe.qb.DocType",
            "frappe.qb.get_query",
        ):
            self.assertIn(name, reg.py_methods)

        # Single DocType calls derived cleanly
        self.assertIn("frappe.db.get_single_value", reg.single_doctype_calls)
        self.assertIn("frappe.db.set_single_value", reg.single_doctype_calls)
        self.assertIn("frappe.get_single", reg.single_doctype_calls)
        self.assertNotIn("frappe.get_doc", reg.single_doctype_calls)

        # Date utility false positives are NOT registered as DocType APIs
        self.assertNotIn("frappe.utils.get_first_day", reg.py_methods)
        self.assertNotIn("frappe.utils.get_last_day", reg.py_methods)

        # Document instance methods
        for dname in ("get", "set", "db_set", "append", "has_value_changed", "check_permission", "discard"):
            self.assertIn(dname, reg.doc_methods)

        # JS client API methods
        for jname in (
            "frappe.ui.form.on",
            "frappe.db.get_list",
            "frappe.db.get_single_value",
            "frappe.call",
            "frappe.xcall",
            "frm.set_value",
            "frm.set_df_property",
            "frm.add_child",
            "frm.clear_table",
            "frappe.model.with_doctype",
            "frappe.meta.get_field",
        ):
            self.assertIn(jname, reg.js_methods)

        # Hooks specs
        self.assertIn("extend_doctype_class", reg.hooks)
        self.assertIsNotNone(reg.hooks["jenv"].deprecation)
        self.assertEqual(reg.hooks["jenv"].deprecation.replaced_by, "jinja")

    def test_coverage_tracker_matches_intellisense_sources(self) -> None:
        intellisense = REPO_ROOT / ".tmp" / "intellisense"
        tracker_cov = intellisense / "tracker_registry_coverage.md"
        py_tracker = intellisense / "tracker_python_api.md"
        js_tracker = intellisense / "tracker_js_api.md"
        if not (tracker_cov.is_file() and py_tracker.is_file() and js_tracker.is_file()):
            self.skipTest(".tmp/intellisense trackers not present")

        bt = chr(96)
        cov_txt = tracker_cov.read_text(encoding="utf-8")
        py_src = re.findall(r"^- \[[ xX]\] " + bt + r"([^" + bt + r"]+)" + bt, py_tracker.read_text(encoding="utf-8"), re.M)
        js_src = re.findall(r"^- \[[ xX]\] " + bt + r"([^" + bt + r"]+)" + bt, js_tracker.read_text(encoding="utf-8"), re.M)

        for name in py_src:
            self.assertIn(f"`{name}`", cov_txt, f"Python method {name} missing from coverage tracker")
        for name in js_src:
            self.assertIn(f"`{name}`", cov_txt, f"JS method {name} missing from coverage tracker")


class TestBidirectionalVersionDeltas(unittest.TestCase):
    """Verify prev (backward) and next (forward) multi-hop delta chains: add/remove/modify/deprecate."""

    def test_alias_inheritance_overlays_and_tombstones(self):
        base = DEFAULT_REGISTRY
        self.assertIn("not** check", base.py_methods["frappe.db.get_all"].summary)
        self.assertNotEqual(base.py_methods["frappe.get_all"].alias_of, "frappe.get_list")
        self.assertIn("docname", base.py_methods["frappe.set_value"].kwargs)
        self.assertIn("name", base.py_methods["frappe.client.set_value"].kwargs)
        self.assertIsNone(base.js_methods["frappe.request.call"].alias_of)
        delta = VersionDelta(16, 17, py_methods_modify={
            "frappe.db.get_list": MethodPatch(summary="Alias summary"),
            "frappe.get_list": MethodPatch(kwargs_add=("extra",), aliases_add=("frappe.list_rows",),
                deprecation=DeprecationInfo("17", replaced_by="frappe.db.get_list")),
        })
        reg = build_registry(17, deltas=(delta,))
        alias = reg.py_methods["frappe.db.get_list"]
        self.assertIn("extra", alias.kwargs)
        self.assertEqual(alias.summary, "Alias summary")
        self.assertIsNone(alias.deprecation)
        self.assertTrue(reg.py_methods["frappe.list_rows"].signature.startswith("def list_rows("))
        removal = VersionDelta(17, 18, py_methods_remove={"frappe.db.get_list": RemovalInfo(removed_in="18")},
            py_methods_modify={"frappe.get_list": MethodPatch(summary="Independent", propagate_to_aliases=False)})
        reg = build_registry(18, deltas=(delta, removal))
        self.assertIn("frappe.db.get_list", reg.removed_py_methods)
        self.assertNotIn("frappe.db.get_list", reg.py_methods["frappe.get_list"].aliases)
        self.assertNotEqual(reg.py_methods["frappe.list_rows"].summary, "Independent")

    def test_document_and_javascript_alias_lifecycle(self):
        first = VersionDelta(16, 17,
            doc_methods_modify={"append": DocMethodPatch(aliases_add=("add_row",))},
            js_methods_modify={"frappe.call": JSMethodPatch(aliases_add=("frappe.invoke",))})
        second = VersionDelta(17, 18,
            doc_methods_modify={"append": DocMethodPatch(aliases_remove=frozenset({"add_row"}))},
            js_methods_remove={"frappe.call": RemovalInfo(removed_in="18")})
        active = build_registry(17, deltas=(first,))
        self.assertTrue(active.doc_methods["add_row"].signature.startswith("def add_row("))
        self.assertEqual(active.js_method_aliases["frappe.invoke"], "frappe.call")
        self.assertTrue(active.js_methods["frappe.invoke"].overloads[0].startswith("frappe.invoke("))
        later = build_registry(18, deltas=(first, second))
        self.assertNotIn("add_row", later.doc_methods)
        self.assertIn("append", later.doc_methods)
        self.assertIsNone(later.js_methods["frappe.invoke"].alias_of)
        self.assertIn("frappe.call", later.removed_js_methods)

    def _sample_deltas(self) -> tuple[VersionDelta, ...]:
        v16_to_v15 = VersionDelta(
            from_version=16,
            to_version=15,
            description="Backward delta v16 -> v15",
            py_methods_add=(
                MethodSpec(
                    name="frappe.legacy_v15_helper",
                    args=(ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=("doctype",)),),
                    completion_group=CompletionGroup.DOCTYPE,
                ),
            ),
            py_methods_remove={
                "frappe.get_lazy_doc": RemovalInfo(
                    introduced_in="16",
                    reason="Lazy loading added in v16",
                    replaced_by="frappe.get_doc",
                ),
            },
            py_methods_modify={
                "frappe.get_all": MethodPatch(
                    kwargs_remove=frozenset({"offset", "strict"}),
                    deprecated_kwargs_remove=frozenset({"limit_start"}),
                ),
            },
            doc_methods_remove={
                "discard": RemovalInfo(introduced_in="16"),
            },
            js_methods_remove={
                "frm.discard": RemovalInfo(introduced_in="16"),
            },
            hooks_remove={
                "extend_doctype_class": RemovalInfo(
                    introduced_in="16",
                    replaced_by="override_doctype_class",
                ),
            },
            hooks_modify={
                "jenv": HookPatch(deprecation=None),
            },
            doc_events_remove={
                "before_discard": RemovalInfo(introduced_in="16"),
                "on_discard": RemovalInfo(introduced_in="16"),
            },
            flags={"deprecate_cur_frm": True},
        )

        v16_to_v17 = VersionDelta(
            from_version=16,
            to_version=17,
            description="Forward delta v16 -> v17",
            py_methods_add=(
                MethodSpec(
                    name="frappe.v17_batch_load",
                    args=(
                        ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=("doctype",)),
                        ArgSpec(ArgRole.FIELDS, pos=1, kwargs=("fields",)),
                    ),
                    kwargs=("doctype", "fields", "batch_size"),
                    completion_group=CompletionGroup.ORM,
                    since="17",
                ),
            ),
            py_methods_remove={
                "frappe.db.get_singles_value": RemovalInfo(
                    removed_in="17",
                    replaced_by="frappe.db.get_single_value",
                ),
            },
            py_methods_modify={
                "frappe.db.get_value": MethodPatch(
                    kwargs_add=("v17_fast_path",),
                    deprecation=DeprecationInfo(since="17", reason="Test deprecation", replaced_by="frappe.get_value"),
                ),
            },
            doc_methods_add=(
                DocMethodSpec(name="v17_snapshot", summary="v17 doc snapshot"),
            ),
            doc_methods_modify={
                "db_set": DocMethodPatch(kwargs_add=("v17_atomic",)),
            },
            js_methods_add=(
                JSMethodSpec(
                    name="frm.v17_panel",
                    scope=JSScope.FRM,
                    args=(JSArgSpec(ArgRole.FIELD, pos=0),),
                    doctype_from_enclosing_form=True,
                ),
            ),
            js_methods_modify={
                "frm.set_value": JSMethodPatch(summary="Updated in v17"),
            },
            hooks_add=(
                HookSpec("v17_custom_pipeline", HookShape.CALLABLE, "New v17 hook", since="17"),
            ),
            doc_events_add=(
                EventSpec("after_archive", "Runs after archiving", is_controller_lifecycle=True, since="17"),
            ),
            doc_events_modify={
                "validate": EventPatch(description="Validate document (v17)"),
            },
            scheduler_events_add=(
                EventSpec("every_minute", "Runs every minute", since="17"),
            ),
            js_hooks_add=(
                EventSpec("after_archive", "JS form archive hook", since="17"),
            ),
            kwargs_meta_add={"batch_size": {}},
        )

        v17_to_v18 = VersionDelta(
            from_version=17,
            to_version=18,
            description="Second forward hop v17 -> v18",
            hooks_add=(
                HookSpec("v18_ai_hooks", HookShape.METADATA, "New v18 hook", since="18"),
            ),
        )
        return (v16_to_v15, v16_to_v17, v17_to_v18)

    def test_prev_delta_v15_add_remove_modify_and_tombstones(self) -> None:
        deltas = self._sample_deltas()
        reg15 = build_registry("15.40.0", deltas=deltas)

        self.assertEqual(reg15.resolved_major, 15)
        self.assertFalse(reg15.clamped)
        self.assertEqual(reg15.supported_majors, (15, 16, 17, 18))

        # Additions
        self.assertIn("frappe.legacy_v15_helper", reg15.py_methods)
        self.assertIn("frappe.legacy_v15_helper", reg15.doctype_completion_calls)

        # Deletions + tombstones
        self.assertNotIn("frappe.get_lazy_doc", reg15.py_methods)
        self.assertIn("frappe.get_lazy_doc", reg15.removed_py_methods)
        self.assertEqual(reg15.removed_py_methods["frappe.get_lazy_doc"].replaced_by, "frappe.get_doc")
        self.assertNotIn("discard", reg15.doc_methods)
        self.assertNotIn("frm.discard", reg15.js_methods)
        self.assertNotIn("extend_doctype_class", reg15.hooks)
        self.assertIn("extend_doctype_class", reg15.removed_hooks)
        self.assertNotIn("before_discard", reg15.doc_event_names)
        self.assertIn("before_discard", reg15.removed_doc_events)

        # Modifications
        get_all_15 = reg15.py_methods["frappe.get_all"]
        self.assertNotIn("offset", get_all_15.kwargs)
        self.assertNotIn("strict", get_all_15.kwargs)
        self.assertEqual(get_all_15.deprecated_kwargs, ())
        self.assertIsNone(reg15.hooks["jenv"].deprecation)

    def test_next_multihop_v17_v18_and_boundary_clamping(self) -> None:
        deltas = self._sample_deltas()
        reg17 = build_registry("17.0.0", deltas=deltas)
        self.assertEqual(reg17.resolved_major, 17)
        self.assertIn("frappe.v17_batch_load", reg17.py_methods)
        self.assertIn("frappe.v17_batch_load", reg17.orm_completion_calls)
        self.assertNotIn("frappe.db.get_singles_value", reg17.py_methods)
        self.assertIn("frappe.db.get_singles_value", reg17.removed_py_methods)
        self.assertIn("v17_fast_path", reg17.py_methods["frappe.db.get_value"].kwargs)
        self.assertIsNotNone(reg17.py_methods["frappe.db.get_value"].deprecation)
        self.assertIn("v17_snapshot", reg17.doc_methods)
        self.assertIn("v17_atomic", reg17.doc_methods["db_set"].kwargs)
        self.assertIn("frm.v17_panel", reg17.js_methods)
        self.assertIn("frm.v17_panel", reg17.js_frm_field_callees)
        self.assertEqual(reg17.js_methods["frm.set_value"].summary, "Updated in v17")
        self.assertIn("v17_custom_pipeline", reg17.hooks)
        self.assertIn("after_archive", reg17.doc_event_names)
        self.assertIn("after_archive", reg17.lifecycle_method_names)
        self.assertEqual(reg17.doc_events["validate"].description, "Validate document (v17)")
        self.assertIn("every_minute", reg17.scheduler_event_names)
        self.assertIn("after_archive", reg17.js_lifecycle_hook_names)
        self.assertIn("batch_size", reg17.kwarg_completion_meta)

        # Multi-hop to v18 inherits v17 + adds v18
        reg18 = build_registry("18.0.0", deltas=deltas)
        self.assertEqual(reg18.resolved_major, 18)
        self.assertIn("v17_custom_pipeline", reg18.hooks)
        self.assertIn("v18_ai_hooks", reg18.hooks)

        # Develop resolves to highest registered major (18)
        reg_dev = build_registry("develop", deltas=deltas)
        self.assertEqual(reg_dev.resolved_major, 18)
        self.assertFalse(reg_dev.clamped)

        # Clamping outside supported range
        reg_old = build_registry("13.0.0", deltas=deltas)
        self.assertEqual(reg_old.resolved_major, 15)
        self.assertTrue(reg_old.clamped)

        reg_future = build_registry("20.0.0", deltas=deltas)
        self.assertEqual(reg_future.resolved_major, 18)
        self.assertTrue(reg_future.clamped)


class TestEndToEndVersionedDiagnosticsAndAnalysis(unittest.TestCase):
    """Verify engine version resolution, diagnostics, semantic tokens, and JS/Python analysis."""

    def test_v16_diagnostics_deprecated_kwarg_hook_and_non_single_doctype(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = _build_test_bench(pathlib.Path(tmp), frappe_version="16.2.0")
            try:
                self.assertEqual(engine.get_frappe_version(), "16.2.0")
                self.assertEqual(engine.get_registry().resolved_major, 16)

                validator = FrappeValidator(engine)

                # 1. Deprecated kwarg `limit_start` on frappe.get_all
                diags_kw = validator.validate_snippet(
                    'import frappe\nfrappe.get_all("Sales Invoice", fields=["customer"], limit_start=10)\n',
                    "python",
                )
                kw_rules = {d.rule_id for d in diags_kw}
                self.assertIn("FRAPPE_DEPRECATED_KWARG", kw_rules)
                self.assertTrue(any("offset" in (d.suggested_fix or "") for d in diags_kw))

                # 2. Non-Single DocType passed to frappe.db.get_single_value
                diags_single = validator.validate_snippet(
                    'import frappe\nfrappe.db.get_single_value("Sales Invoice", "customer")\n',
                    "python",
                )
                self.assertIn("FRAPPE_NON_SINGLE_DOCTYPE", {d.rule_id for d in diags_single})

                # Valid Single DocType passes cleanly
                diags_single_ok = validator.validate_snippet(
                    'import frappe\nfrappe.db.get_single_value("System Settings", "country")\n',
                    "python",
                )
                self.assertEqual(diags_single_ok, [])

                # 3. Deprecated hook `jenv` in hooks.py
                diags_hook = validator.validate_snippet(
                    'app_name = "my_app"\njenv = {"methods": []}\n',
                    "python",
                    file_path="hooks.py",
                )
                self.assertIn("FRAPPE_DEPRECATED_HOOK", {d.rule_id for d in diags_hook})
                self.assertTrue(any("jinja" in (d.suggested_fix or "") for d in diags_hook))

                # 4. Newly covered v16 APIs: frappe.get_lazy_doc, frappe.db.set_single_value, doc.db_set
                py_code = (
                    "import frappe\n"
                    'doc = frappe.get_lazy_doc("Sales Invoice", "SI-0001")\n'
                    'doc.db_set("customer", "Acme")\n'
                    'doc.append("items", {"item_code": "ITEM-1"})\n'
                    'frappe.db.set_single_value("System Settings", "country", "India")\n'
                )
                self.assertEqual(validator.validate_snippet(py_code, "python"), [])
                tokenizer = FrappeSemanticTokenizer(engine)
                spans = tokenizer.tokenize_python(py_code)
                self.assertIn("frappeDocType", {s.token_type for s in spans})
                self.assertIn("frappeField", {s.token_type for s in spans})
            finally:
                engine.close()

    def test_custom_version_delta_triggers_unavailable_diagnostics_and_overrides(self) -> None:
        v15_delta = VersionDelta(
            from_version=16,
            to_version=15,
            py_methods_remove={
                "frappe.get_lazy_doc": RemovalInfo(
                    introduced_in="16",
                    replaced_by="frappe.get_doc",
                ),
            },
            js_methods_remove={
                "frm.discard": RemovalInfo(introduced_in="16"),
            },
            hooks_remove={
                "extend_doctype_class": RemovalInfo(
                    introduced_in="16",
                    replaced_by="override_doctype_class",
                ),
            },
            doc_events_remove={
                "before_discard": RemovalInfo(introduced_in="16"),
            },
        )
        reg15 = build_registry(15, deltas=(v15_delta,))

        with tempfile.TemporaryDirectory() as tmp:
            engine = _build_test_bench(pathlib.Path(tmp), frappe_version="16.0.0")
            try:
                engine.set_frappe_version("15")
                self.assertEqual(engine.get_frappe_version(), "15")

                engine.set_registry_override(reg15)
                self.assertEqual(engine.get_registry().resolved_major, 15)

                validator = FrappeValidator(engine)

                # Python unavailable API in v15
                py_diags = validator.validate_snippet(
                    'import frappe\nfrappe.get_lazy_doc("Sales Invoice", "SI-1")\n',
                    "python",
                )
                self.assertIn("FRAPPE_UNAVAILABLE_IN_VERSION", {d.rule_id for d in py_diags})

                # JS unavailable API in v15
                js_diags = validator.validate_snippet(
                    'frappe.ui.form.on("Sales Invoice", { refresh(frm) { frm.discard(); } });',
                    "javascript",
                )
                self.assertIn("FRAPPE_UNAVAILABLE_IN_VERSION", {d.rule_id for d in js_diags})

                # hooks.py unavailable hook & doc_event in v15
                hooks_diags = validator.validate_snippet(
                    (
                        'app_name = "my_app"\n'
                        'extend_doctype_class = {"Sales Invoice": ["my_app.Mixin"]}\n'
                        'doc_events = {"Sales Invoice": {"before_discard": "my_app.on_disc"}}\n'
                    ),
                    "python",
                    file_path="hooks.py",
                )
                unavail = [d for d in hooks_diags if d.rule_id == "FRAPPE_UNAVAILABLE_IN_VERSION"]
                self.assertEqual(len(unavail), 2)

                # hooks cursor context respects versioned registry
                ctx = extract_hooks_cursor_context(
                    'extend_doctype_class = {"Sal', 1, 28, registry=reg15
                )
                self.assertIsNone(ctx)
            finally:
                engine.close()

    def test_js_spec_driven_cursor_contexts(self) -> None:
        code_df_prop = 'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) {\n    frm.set_df_property("customer", "req\n  }\n});\n'
        ctx_prop = extract_js_cursor_context(code_df_prop, 3, len('    frm.set_df_property("customer", "req'))
        self.assertIsNotNone(ctx_prop)
        assert ctx_prop is not None
        self.assertEqual(ctx_prop.kind, "docfield_property")
        self.assertEqual(ctx_prop.prefix, "req")

        code_table = 'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) {\n    frm.clear_table("ite\n  }\n});\n'
        ctx_tbl = extract_js_cursor_context(code_table, 3, len('    frm.clear_table("ite'))
        self.assertIsNotNone(ctx_tbl)
        assert ctx_tbl is not None
        self.assertEqual(ctx_tbl.kind, "frm_table_field")
        self.assertEqual(ctx_tbl.doctype, "Sales Invoice")

        code_single = 'frappe.db.get_single_value("Sys'
        ctx_single = extract_js_cursor_context(code_single, 1, len(code_single))
        self.assertIsNotNone(ctx_single)
        assert ctx_single is not None
        self.assertEqual(ctx_single.kind, "db_single_doctype")


def _apply_text_edits(source: str, edits: list) -> str:
    """Apply LSP TextEdit list to *source* to verify exact quick-fix output."""
    lines = source.splitlines(keepends=True)
    # Convert (line, char) to absolute offset
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln))

    def _to_off(pos) -> int:
        if pos.line >= len(lines):
            return len(source)
        return offsets[pos.line] + min(pos.character, len(lines[pos.line]))

    result = source
    for edit in sorted(edits, key=lambda e: (_to_off(e.range.start), _to_off(e.range.end)), reverse=True):
        s = _to_off(edit.range.start)
        e = _to_off(edit.range.end)
        result = result[:s] + edit.new_text + result[e:]
    return result


class TestLspCompletionsHoverQuickFixesAndEdgeCases(unittest.TestCase):
    """End-to-end LSP tests for completions, suggestions, hover, quick fixes, and edge cases."""

    def setUp(self) -> None:
        import lsp_server  # pylint: disable=import-outside-toplevel
        import frappe_vscode  # pylint: disable=import-outside-toplevel

        self.lsp_server = lsp_server
        self.frappe_vscode = frappe_vscode
        self._tmp = tempfile.TemporaryDirectory()
        self.bench_root = pathlib.Path(self._tmp.name)
        self._orig_engine = frappe_vscode.FRAPPE_PARSER.engine
        self._orig_dep_engine = frappe_vscode.DEP_INSPECTOR.engine
        self._orig_router_engine = frappe_vscode.ROUTER._engine  # pylint: disable=protected-access
        self._orig_global = dict(lsp_server.TOOL_SERVER.global_settings)
        self._orig_ws = dict(lsp_server.TOOL_SERVER.workspace_settings)

        self.engine = _build_test_bench(self.bench_root, frappe_version="16.2.0")
        frappe_vscode.FRAPPE_PARSER.engine = self.engine
        frappe_vscode.FRAPPE_PARSER.sync_from_snapshot(self.engine.get_snapshot())
        frappe_vscode.DEP_INSPECTOR.engine = self.engine
        frappe_vscode.ROUTER._engine = self.engine  # pylint: disable=protected-access

    def tearDown(self) -> None:
        self.engine.close()
        self.frappe_vscode.FRAPPE_PARSER.engine = self._orig_engine
        self.frappe_vscode.DEP_INSPECTOR.engine = self._orig_dep_engine
        self.frappe_vscode.ROUTER._engine = self._orig_router_engine  # pylint: disable=protected-access
        self.lsp_server.TOOL_SERVER.global_settings.clear()
        self.lsp_server.TOOL_SERVER.global_settings.update(self._orig_global)
        self.lsp_server.TOOL_SERVER.workspace_settings.clear()
        self.lsp_server.TOOL_SERVER.workspace_settings.update(self._orig_ws)
        self._tmp.cleanup()

    def _complete(self, code: str, line_0: int, char_0: int, *, lang: str = "python", filename: str = "demo.py"):
        import lsprotocol.types as lsp  # pylint: disable=import-outside-toplevel

        uri = (self.bench_root / "apps" / "my_app" / "my_app" / filename).as_uri()
        snap_doc = self.lsp_server._DocSnapshot(uri=uri, source=code, language_id=lang)  # pylint: disable=protected-access
        params = lsp.CompletionParams(
            text_document=lsp.TextDocumentIdentifier(uri=uri),
            position=lsp.Position(line=line_0, character=char_0),
        )
        return self.lsp_server._compute_completion(params, snap_doc)  # pylint: disable=protected-access

    def _hover(self, code: str, line_0: int, char_0: int, *, lang: str = "python", filename: str = "hooks.py"):
        import lsprotocol.types as lsp  # pylint: disable=import-outside-toplevel

        uri = (self.bench_root / "apps" / "my_app" / "my_app" / filename).as_uri()
        snap_doc = self.lsp_server._DocSnapshot(uri=uri, source=code, language_id=lang)  # pylint: disable=protected-access
        params = lsp.HoverParams(
            text_document=lsp.TextDocumentIdentifier(uri=uri),
            position=lsp.Position(line=line_0, character=char_0),
        )
        return self.lsp_server._compute_hover(params, snap_doc)  # pylint: disable=protected-access

    def _quick_fixes(self, code: str, *, lang: str = "python", filename: str = "demo.py"):
        import lsprotocol.types as lsp  # pylint: disable=import-outside-toplevel

        file_path = self.bench_root / "apps" / "my_app" / "my_app" / filename
        uri = file_path.as_uri()
        validator = FrappeValidator(self.engine)
        val_lang = "javascript" if lang.startswith("javascript") else "python"
        items = validator.validate_snippet(code, val_lang, file_path=str(file_path))
        sev_map = {
            "error": lsp.DiagnosticSeverity.Error,
            "warning": lsp.DiagnosticSeverity.Warning,
            "info": lsp.DiagnosticSeverity.Information,
        }
        lsp_diags = [
            lsp.Diagnostic(
                range=lsp.Range(
                    start=lsp.Position(line=max(0, d.line - 1), character=max(0, d.col)),
                    end=lsp.Position(line=max(0, d.end_line - 1), character=max(0, d.end_col)),
                ),
                severity=sev_map.get(d.severity, lsp.DiagnosticSeverity.Warning),
                code=d.rule_id,
                source="frappe-vscode",
                message=d.message,
            )
            for d in items
        ]
        snap_doc = self.lsp_server._DocSnapshot(uri=uri, source=code, language_id=lang)  # pylint: disable=protected-access
        params = lsp.CodeActionParams(
            text_document=lsp.TextDocumentIdentifier(uri=uri),
            range=lsp.Range(start=lsp.Position(line=0, character=0), end=lsp.Position(line=0, character=0)),
            context=lsp.CodeActionContext(diagnostics=lsp_diags),
        )
        return uri, lsp_diags, self.lsp_server._compute_code_actions(params, snap_doc)  # pylint: disable=protected-access

    def test_controller_event_child_tokens_and_versioned_document_methods(self):
        from frappe_engine import SchemaMerger, extract_call_at_position
        merger = SchemaMerger(self.engine)
        for code, context in [
            ('class SalesInvoice:\n    def test(self):\n        self.get("cus', {"controller_doctype": {"SalesInvoice": "Sales Invoice"}}),
            ('def handler(doc, method):\n    doc.db_set("cus', {"doc_event_doctypes": {"handler": "Sales Invoice"}}),
        ]:
            with self.subTest(code=code):
                line = code.splitlines()[-1]
                ctx = extract_call_at_position(code, len(code.splitlines()), len(line), schema_merger=merger, **context)
                self.assertEqual((ctx.doctype_arg, ctx.is_doc_method), ("Sales Invoice", True))
        prefix = 'import frappe\ninv = frappe.get_doc("Sales Invoice", "SI-1")\n'
        code = prefix + 'inv.extend("items", [{"item_code": "A"}])\ninv.get("items", {"qty": 1})\nrow = inv.append("items", {})\nrow.item_code\n'
        spans = FrappeSemanticTokenizer(self.engine).tokenize_python(code)
        for line, field in [(2, "item_code"), (3, "qty"), (5, "item_code")]:
            self.assertIn((line, code.splitlines()[line].index(field), "frappeField"),
                          [(s.line, s.start_char, s.token_type) for s in spans])
        removed = VersionDelta(16, 15, doc_methods_remove={"discard": RemovalInfo(introduced_in="16")})
        self.engine.set_registry_override(build_registry(15, deltas=(removed,)))
        validator = FrappeValidator(self.engine)
        self.assertIn("FRAPPE_UNAVAILABLE_IN_VERSION", {d.rule_id for d in validator.validate_snippet(prefix + "inv.discard()", "python")})
        self.assertIn("not available", self._hover(prefix + "inv.discard()", 2, 6, filename="demo.py").contents.value)
        patched = VersionDelta(16, 17, doc_methods_modify={"save": DocMethodPatch(
            deprecation=DeprecationInfo("16", reason="Test method deprecation"),
            deprecated_kwargs_add=(("ignore_version", DeprecationInfo("16", reason="Test kwarg deprecation")),),
        )})
        self.engine.set_registry_override(build_registry(17, deltas=(patched,)))
        items = validator.validate_snippet(prefix + "inv.save(ignore_version=True)", "python")
        self.assertEqual({d.rule_id for d in items}, {"FRAPPE_DEPRECATED_API", "FRAPPE_DEPRECATED_KWARG"})

    def test_signature_offsets_separators_and_nested_defaults(self):
        from frappe_engine import parse_method_signature, resolve_active_parameter
        label = 'def example(a="\\U0001f680", /, mixed: tuple[str, int] = ("a,b", 3), *args, x=None, **kwargs)'
        label = label.replace("\\U0001f680", chr(0x1f680))
        sig = parse_method_signature(label)
        self.assertTrue(sig.params[0].positional_only)
        self.assertTrue(sig.params[3].keyword_only)
        for p in sig.params:
            raw = label.encode("utf-16-le")[p.start*2:p.end*2].decode("utf-16-le")
            self.assertEqual(raw, p.label)
        for idx, key, want in [(1, None, 0), (7, None, 2), (3, "x", 3), (2, "a", 4), (2, "foo", 4)]:
            self.assertEqual(resolve_active_parameter(sig, idx, key), want)
        self.assertIsNone(parse_method_signature("placeholder"))
        self.assertIsNone(parse_method_signature("def incomplete(a, b"))

    def test_document_filter_order_and_keyword_completions(self):
        prefix = 'import frappe\ninv = frappe.get_doc("Sales Invoice", "SI-1")\n'
        cases = [
            ('inv.get("cus', "customer"),
            ('inv.db_s', "db_set"),
            ('frappe.get_doc(inv).get("cus', "customer"),
            ('inv.extend(key="items", value=[{"item_', "item_code"),
            ('frappe.get_list("Sales Invoice", filters=[["customer", "v|"]])', None),
            ('inv.extend(value=[{"item_|": 0}], key="items")', "item_code"),
            ('inv.db_set({"cus', "customer"),
            ('inv.db_set({"customer": "cus', None),
            ('inv.append("ite', "items"),
            ('inv.append("items", {"item_', "item_code"),
            ('inv.extend("items", [{"item_', "item_code"),
            ('inv.get("items", {"item_', "item_code"),
            ('inv.precision("q|", "items")', "qty"),
            ('inv.check_permission("r', "read"),
            ('inv.run_method("val', "validate"),
            ('inv.save(ign', "ignore_version"),
            ('frappe.get_list(filters={}, doctype="Sales Invoice", fields=["cus', "customer"),
            ('frappe.get_all("Sales Invoice", filters=[["a", "=", 1], ["b", "=", 2], ["cus', "customer"),
            ('frappe.get_all("Sales Invoice", filters={"cus', "customer"),
            ('frappe.get_all("Sales Invoice", filters={"customer": "cus', None),
            ('frappe.get_all("Sales Invoice", filters={"status": ["', "between"),
            ('frappe.get_all("Sales Invoice", filters=[["Sales Invoice Item", "item_', "item_code"),
            ('frappe.get_all("Sales Invoice", filters=[["Sales Invoice Item", "item_code", "', "="),
            ('frappe.get_all("Sales Invoice", filters=[["status", "', "like"),
            ('frappe.get_all("Sales Invoice", filters=[["status", "=", "', None),
            ('frappe.get_all("Sales Invoice", filters=[["status", "in", ["', None),
            ('frappe.get_all("Sales Invoice", order_by="creation desc, cus', "customer"),
            ('frappe.get_all("Sales Invoice", order_by="customer d', "desc"),
            ('frappe.get_all("Sales Invoice", group_by="cus', "customer"),
            ('frappe.get_query(table="Sales Invoice", fields=["cus', "customer"),
            ('frappe.db.set_value("Sales Invoice", "SI-1", {"cus', "customer"),
            ('frappe.db.set_value("Sales Invoice", "SI-1", {"customer": "cus', None),
            ('row = inv.append("items", {})\nrow.get("item_', "item_code"),
            ('row = inv.getone("items")\nrow.get("item_', "item_code"),
            ('saved = frappe.copy_doc(inv).insert().reload()\nsaved.get("cus', "customer"),
            ('for row in inv.get("items"):\n    row.get("item_', "item_code"),
        ]
        for tail, want in cases:
            with self.subTest(tail=tail):
                before = prefix + tail.split("|")[0]
                result = self._complete(prefix + tail.replace("|", ""), before.count("\n"),
                                        len(before.split("\n")[-1]))
                if want is None:
                    self.assertIsNone(result)
                else:
                    self.assertIn(want, [x.label for x in result.items] if result else [])
        code = prefix + 'inv.db_set("status", value=1, '
        labels = [i.label for i in self._complete(code, 2, len(code.splitlines()[-1])).items]
        self.assertIn("notify", labels)
        self.assertNotIn("fieldname", labels)
        self.assertNotIn("value", labels)

    def test_document_diagnostics_and_false_positive_guards(self):
        prefix = 'import frappe\ninv = frappe.get_doc("Sales Invoice", "SI-1")\n'
        cases = [
            ('inv.append("customer", {})', "FRAPPE_INVALID_TABLE_FIELD", "customer"),
            ('inv.append("missing", {})', "FRAPPE_UNKNOWN_FIELD", "missing"),
            ('inv.get("bogus")', "FRAPPE_UNKNOWN_FIELD", "bogus"),
            ('inv.extend("items", [{"bogus": 1}])', "FRAPPE_UNKNOWN_FIELD", "Sales Invoice Item"),
            ('inv.get("items", {"bogus": 1})', "FRAPPE_UNKNOWN_FIELD", "Sales Invoice Item"),
            ('inv.precision("bogus", "items")', "FRAPPE_UNKNOWN_FIELD", "Sales Invoice Item"),
            ('row = inv.append("items", {})\nrow.db_set("bogus", 1)', "FRAPPE_UNKNOWN_FIELD", "Sales Invoice Item"),
            ('frappe.get_list("Sales Invoice", fields=["customer"], parent_doctype="Missing")',
             "FRAPPE_UNKNOWN_DOCTYPE", "Missing"),
        ]
        validator = FrappeValidator(self.engine)
        for tail, rule, message in cases:
            with self.subTest(tail=tail):
                items = validator.validate_snippet(prefix + tail, "python")
                self.assertEqual([d.rule_id for d in items], [rule])
                self.assertIn(message, items[0].message)
        valid = ['inv.get("customer", "default")', 'inv.get("doctype")', 'inv.get("__islocal")',
                 'inv.set_onload("anything", 1)', 'inv.get_onload("anything")',
                 'inv.precision("qty", "items")', 'obj.get("bogus")',
                 'frappe.get_docs("Sales Invoice").get("bogus")',
                 'frappe.qb.DocType("Sales Invoice").get("bogus")',
                 'inv.getone("customer").get("bogus")',
                 'frappe.get_all("Sales Invoice", fields=["customer"], parent_doctype="System Settings")']
        self.assertEqual(validator.validate_snippet(prefix + "\n".join(valid), "python"), [])

    def test_native_signature_and_hover_dispatch(self):
        import lsprotocol.types as lsp
        python_prefix = 'import frappe as f\ninv = f.get_doc("Sales Invoice", "SI-1")\n'
        js_prefix = 'frappe.ui.form.on("Sales Invoice", {refresh(frm) { '
        cases = [
            ("python", python_prefix + 'inv.append("items", |)', 1, "Sales Invoice Item"),
            ("python", python_prefix + 'f.db.get_value("Sales Invoice", |)', 1, "Sales Invoice"),
            ("python", python_prefix + 'f.get_list("Sales Invoice", fields=helper(|))', None, None),
            ("python", python_prefix + 'len(|)', None, None),
            ("javascript", js_prefix + 'frm.set_df_property("customer", |); }});', 1, "Sales Invoice"),
            ("javascript", 'frappe.db.get_value("Sales Invoice", {name:"SI-1"}, |)', 2, "Sales Invoice"),
            ("javascript", 'frappe.call(helper(|))', None, None),
            ("javascript", 'console.log(|)', None, None),
            ("javascript", 'frappe.call("app.method", |)', 1, ""),
            ("javascript", 'frappe.call({method: "app.method", args: {value: nested(|)}})', None, None),
            ("python", python_prefix + 'f.get_list("Sales Invoice", filters=handlers[0](|))', None, None),
        ]
        for lang, sample, active, doc in cases:
            with self.subTest(sample=sample):
                before, after = sample.split("|")
                position = lsp.Position(before.count("\n"), len(before.split("\n")[-1]))
                snap = self.lsp_server._DocSnapshot("file:///demo", before+after, lang)
                params = lsp.SignatureHelpParams(lsp.TextDocumentIdentifier(snap.uri), position)
                result = self.lsp_server._compute_signature_help(params, snap)
                if active is None:
                    self.assertIsNone(result)
                else:
                    self.assertEqual(result.active_parameter, active)
                    self.assertIn(doc, result.signatures[result.active_signature].documentation or "")
        for lang, sample, want in [
            ("python", python_prefix + 'f.get_|all("Sales Invoice")', "permissions"),
            ("python", python_prefix + 'inv.db_|set("status", "Open")', "db_set"),
            ("python", python_prefix + 'inv.cus|tomer', "Sales Invoice.customer"),
            ("javascript", js_prefix + 'frm.doc.cus|tomer; }});', "Sales Invoice.customer"),
            ("javascript", js_prefix + 'frm.set_df_|property("customer"); }});', "set_df_property"),
            ("python", python_prefix + 'other.cus|tomer', None),
        ]:
            with self.subTest(sample=sample):
                before, after = sample.split("|")
                result = self._hover(before+after, before.count("\n"), len(before.split("\n")[-1]),
                                    lang=lang, filename="demo")
                if want is None:
                    self.assertIsNone(result)
                else:
                    self.assertIn(want, result.contents.value)

    def test_python_completions_single_doctype_permissions_queues_and_deprecated_kwargs(self) -> None:
        import lsprotocol.types as lsp  # pylint: disable=import-outside-toplevel

        # 1. Single DocType filtering on frappe.db.get_single_value & frappe.get_single
        c_single = self._complete('import frappe\nfrappe.db.get_single_value("', 1, 28)
        labels_single = {item.label for item in c_single.items}
        self.assertIn("System Settings", labels_single)
        self.assertNotIn("Sales Invoice", labels_single)

        c_get_single = self._complete('import frappe\nfrappe.get_single("', 1, 19)
        labels_get_single = {item.label for item in c_get_single.items}
        self.assertIn("System Settings", labels_get_single)
        self.assertNotIn("Sales Invoice", labels_get_single)

        # 2. Field completion on frappe.db.set_single_value (ArgRole.FIELD_VALUE_MAP)
        c_sval = self._complete('import frappe\nfrappe.db.set_single_value("System Settings", "', 1, 47)
        self.assertIn("country", {item.label for item in c_sval.items})

        # 3. PermissionType enum completions on frappe.has_permission
        c_perm = self._complete('import frappe\nfrappe.has_permission("Sales Invoice", "r', 1, 41)
        perm_labels = {item.label for item in c_perm.items}
        self.assertIn("read", perm_labels)
        self.assertIn("report", perm_labels)
        self.assertNotIn("write", perm_labels)

        # 4. QueueName enum completions on frappe.enqueue_doc
        c_queue = self._complete('import frappe\nfrappe.enqueue_doc("Sales Invoice", "SI-1", "submit", "l', 1, 56)
        self.assertEqual([item.label for item in c_queue.items], ["long"])

        # 5. Deprecated kwarg completion (limit_start) tagged Deprecated and sorted after non-deprecated
        c_kw = self._complete('import frappe\nfrappe.get_all("Sales Invoice", lim', 1, 35)
        kw_by_label = {item.label: item for item in c_kw.items}
        self.assertIn("limit", kw_by_label)
        self.assertIn("limit_start", kw_by_label)
        self.assertIsNone(kw_by_label["limit"].tags)
        self.assertEqual(kw_by_label["limit_start"].tags, [lsp.CompletionItemTag.Deprecated])
        self.assertGreater(kw_by_label["limit_start"].sort_text, kw_by_label["limit"].sort_text)

        # v16 `offset` kwarg suggested
        c_off = self._complete('import frappe\nfrappe.get_all("Sales Invoice", off', 1, 35)
        self.assertIn("offset", {item.label for item in c_off.items})

        # 6. Attribute completions after frappe.get_lazy_doc
        c_attr = self._complete('import frappe\ndoc = frappe.get_lazy_doc("Sales Invoice", "SI-1")\ndoc.cus', 2, 7)
        self.assertIn("customer", {item.label for item in c_attr.items})

    def test_dynamic_version_delta_updates_router_and_completions(self) -> None:
        v17_delta = VersionDelta(
            from_version=16,
            to_version=17,
            py_methods_add=(
                MethodSpec(
                    name="frappe.v17_stream_docs",
                    args=(
                        ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=("doctype",)),
                        ArgSpec(ArgRole.FIELDS, pos=1, kwargs=("fields",)),
                    ),
                    kwargs=("doctype", "fields", "stream_batch"),
                    completion_group=CompletionGroup.ORM,
                    since="17",
                ),
            ),
            py_methods_remove={
                "frappe.get_lazy_doc": RemovalInfo(removed_in="17", replaced_by="frappe.get_doc"),
            },
            kwargs_meta_add={"stream_batch": {}},
        )
        reg17 = build_registry(17, deltas=(v17_delta,))
        self.engine.set_registry_override(reg17)

        # Router dynamically picks up new v17 method and drops removed one
        self.assertIsNotNone(self.frappe_vscode.ROUTER.get_handler("frappe.v17_stream_docs"))
        self.assertIsNone(self.frappe_vscode.ROUTER.get_handler("frappe.get_lazy_doc"))

        # DocType, Field, and new v17 kwarg completions all work automatically
        c_dt = self._complete('import frappe\nfrappe.v17_stream_docs("Sal', 1, 27)
        self.assertIn("Sales Invoice", {item.label for item in c_dt.items})

        c_kw = self._complete('import frappe\nfrappe.v17_stream_docs("Sales Invoice", stream', 1, 46)
        self.assertIn("stream_batch", {item.label for item in c_kw.items})

    def test_hooks_completions_and_hover_with_deprecation_and_deltas(self) -> None:
        import lsprotocol.types as lsp  # pylint: disable=import-outside-toplevel

        # Deprecated hook completion in hooks.py
        c_hook = self._complete("jen", 0, 3, filename="hooks.py")
        by_lbl = {item.label: item for item in c_hook.items}
        self.assertIn("jenv", by_lbl)
        self.assertEqual(by_lbl["jenv"].tags, [lsp.CompletionItemTag.Deprecated])

        # Hover on deprecated hook shows Deprecated notice and replacement
        h_jenv = self._hover("jenv = {}\n", 0, 2, filename="hooks.py")
        self.assertIsNotNone(h_jenv)
        assert h_jenv is not None
        self.assertIn("Deprecated", h_jenv.contents.value)
        self.assertIn("jinja", h_jenv.contents.value)

        # Hover on v16 hook shows since: `v16`
        h_ext = self._hover("extend_doctype_class = {}\n", 0, 4, filename="hooks.py")
        self.assertIsNotNone(h_ext)
        assert h_ext is not None
        self.assertIn("v16", h_ext.contents.value)

        # Version delta removing/adding hooks, doc_events, and scheduler_events updates completions
        v17_delta = VersionDelta(
            from_version=16,
            to_version=17,
            hooks_remove={"extend_doctype_class": RemovalInfo(removed_in="17")},
            doc_events_add=(EventSpec("after_archive", "Runs after archive", since="17"),),
            doc_events_remove={"before_discard": RemovalInfo(removed_in="17")},
            scheduler_events_add=(EventSpec("every_minute", "Runs every minute", since="17"),),
        )
        self.engine.set_registry_override(build_registry(17, deltas=(v17_delta,)))

        c_hooks_17 = self._complete("extend_", 0, 7, filename="hooks.py")
        self.assertNotIn("extend_doctype_class", {i.label for i in c_hooks_17.items})

        c_dev = self._complete('doc_events = {"Sales Invoice": {"', 0, 33, filename="hooks.py")
        dev_labels = {i.label for i in c_dev.items}
        self.assertIn("after_archive", dev_labels)
        self.assertNotIn("before_discard", dev_labels)

        c_sched = self._complete('scheduler_events = {"every', 0, 26, filename="hooks.py")
        self.assertIn("every_minute", {i.label for i in c_sched.items})

    def test_js_completions_single_doctype_table_field_docfield_prop_and_lifecycle_delta(self) -> None:
        # 1. Single DocType only for frappe.db.get_single_value
        c_js_single = self._complete('frappe.db.get_single_value("', 0, 28, lang="javascript", filename="si.js")
        js_single_labels = {i.label for i in c_js_single.items}
        self.assertIn("System Settings", js_single_labels)
        self.assertNotIn("Sales Invoice", js_single_labels)

        # 2. DocField properties for frm.set_df_property 2nd arg
        js_prop = 'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) {\n    frm.set_df_property("customer", "read\n  }\n});\n'
        c_prop = self._complete(js_prop, 2, len('    frm.set_df_property("customer", "read'), lang="javascript", filename="si.js")
        prop_labels = {i.label for i in c_prop.items}
        self.assertIn("read_only", prop_labels)
        self.assertIn("read_only_depends_on", prop_labels)
        self.assertNotIn("hidden", prop_labels)

        # 3. Table fields ONLY for frm.clear_table and frm.add_child
        js_tbl = 'frappe.ui.form.on("Sales Invoice", {\n  refresh(frm) {\n    frm.clear_table("\n  }\n});\n'
        c_tbl = self._complete(js_tbl, 2, len('    frm.clear_table("'), lang="javascript", filename="si.js")
        tbl_labels = {i.label for i in c_tbl.items}
        self.assertIn("items", tbl_labels)
        self.assertNotIn("customer", tbl_labels)

        # 4. Field completions on frappe.meta.get_field
        c_meta = self._complete('frappe.meta.get_field("Sales Invoice", "cus', 0, 43, lang="javascript", filename="si.js")
        self.assertIn("customer", {i.label for i in c_meta.items})

        # 5. Version delta adding a JS lifecycle hook appears in handler_key completions
        v17_js_delta = VersionDelta(
            from_version=16,
            to_version=17,
            js_hooks_add=(EventSpec("after_archive", "JS form archive hook", since="17"),),
        )
        self.engine.set_registry_override(build_registry(17, deltas=(v17_js_delta,)))
        js_handler = 'frappe.ui.form.on("Sales Invoice", {\n  after_\n});\n'
        c_handler = self._complete(js_handler, 1, len("  after_"), lang="javascript", filename="si.js")
        self.assertIn("after_archive", {i.label for i in c_handler.items})

    def test_quick_fixes_for_deprecated_kwarg_hook_api_unavailable_and_cur_frm(self) -> None:
        # 1. Multiline FRAPPE_DEPRECATED_KWARG quick fix: limit_start -> offset
        py_multi = (
            "import frappe\n"
            "rows = frappe.get_all(\n"
            '    "Sales Invoice",\n'
            '    fields=["customer"],\n'
            "    limit_start=20,\n"
            ")\n"
        )
        uri, diags, actions = self._quick_fixes(py_multi)
        self.assertIn("FRAPPE_DEPRECATED_KWARG", {str(d.code) for d in diags})
        pref = next((a for a in actions if a.is_preferred and "offset" in a.title), None)
        self.assertIsNotNone(pref)
        assert pref is not None
        fixed = _apply_text_edits(py_multi, pref.edit.changes[uri])
        self.assertIn("    offset=20,\n", fixed)
        self.assertNotIn("limit_start", fixed)
        # Re-validating the fixed code produces 0 diagnostics
        self.assertEqual(FrappeValidator(self.engine).validate_snippet(fixed, "python"), [])

        # 2. FRAPPE_DEPRECATED_HOOK quick fix: jenv -> jinja
        hooks_src = 'app_name = "my_app"\njenv = {"methods": []}\n'
        uri_h, _, actions_h = self._quick_fixes(hooks_src, filename="hooks.py")
        pref_h = next((a for a in actions_h if a.is_preferred and "jinja" in a.title), None)
        self.assertIsNotNone(pref_h)
        assert pref_h is not None
        fixed_h = _apply_text_edits(hooks_src, pref_h.edit.changes[uri_h])
        self.assertEqual(fixed_h, 'app_name = "my_app"\njinja = {"methods": []}\n')

        # 3. FRAPPE_UNAVAILABLE_IN_VERSION quick fixes (Python API & hooks.py)
        v15_delta = VersionDelta(
            from_version=16,
            to_version=15,
            py_methods_remove={
                "frappe.get_lazy_doc": RemovalInfo(introduced_in="16", replaced_by="frappe.get_doc"),
            },
            hooks_remove={
                "extend_doctype_class": RemovalInfo(
                    introduced_in="16", replaced_by="override_doctype_class"
                ),
            },
        )
        self.engine.set_registry_override(build_registry(15, deltas=(v15_delta,)))

        py_unavail = 'import frappe\ndoc = frappe.get_lazy_doc("Sales Invoice", "SI-1")\n'
        uri_u, _, actions_u = self._quick_fixes(py_unavail)
        pref_u = next((a for a in actions_u if a.is_preferred and "frappe.get_doc" in a.title), None)
        self.assertIsNotNone(pref_u)
        assert pref_u is not None
        self.assertEqual(
            _apply_text_edits(py_unavail, pref_u.edit.changes[uri_u]),
            'import frappe\ndoc = frappe.get_doc("Sales Invoice", "SI-1")\n',
        )

        hooks_unavail = 'app_name = "my_app"\nextend_doctype_class = {"Sales Invoice": "my_app.M"}\n'
        uri_hu, _, actions_hu = self._quick_fixes(hooks_unavail, filename="hooks.py")
        pref_hu = next((a for a in actions_hu if a.is_preferred and "override_doctype_class" in a.title), None)
        self.assertIsNotNone(pref_hu)
        assert pref_hu is not None
        self.assertIn(
            'override_doctype_class = {"Sales Invoice": "my_app.M"}',
            _apply_text_edits(hooks_unavail, pref_hu.edit.changes[uri_hu]),
        )

        # 4. FRAPPE_DEPRECATED_CUR_FRM quick fix: cur_frm -> frm + // frappe-ignore secondary action
        self.engine.set_registry_override(None)
        js_src = 'frappe.ui.form.on("Sales Invoice", { refresh(frm) { cur_frm.refresh(); } });\n'
        uri_j, _, actions_j = self._quick_fixes(js_src, lang="javascript", filename="si.js")
        pref_j = next((a for a in actions_j if a.is_preferred and "`frm`" in a.title), None)
        self.assertIsNotNone(pref_j)
        assert pref_j is not None
        self.assertEqual(
            _apply_text_edits(js_src, pref_j.edit.changes[uri_j]),
            'frappe.ui.form.on("Sales Invoice", { refresh(frm) { frm.refresh(); } });\n',
        )
        self.assertTrue(any("// frappe-ignore: FRAPPE_DEPRECATED_CUR_FRM" in a.title for a in actions_j))

        # 5. Inline `# frappe-ignore` suppresses new diagnostic codes
        suppressed = (
            "import frappe\n"
            'frappe.get_all("Sales Invoice", limit_start=5)  # frappe-ignore: FRAPPE_DEPRECATED_KWARG\n'
        )
        self.assertEqual(FrappeValidator(self.engine).validate_snippet(suppressed, "python"), [])

    def test_edge_cases_aliases_dynamic_args_immutability_malformed_versions_and_settings(self) -> None:
        validator = FrappeValidator(self.engine)

        # 1. Aliased imports & from-imports resolve canonically for diagnostics
        aliased = 'import frappe as f\nf.get_all("Sales Invoice", limit_start=1)\n'
        self.assertIn("FRAPPE_DEPRECATED_KWARG", {d.rule_id for d in validator.validate_snippet(aliased, "python")})

        v15_delta = VersionDelta(
            from_version=16,
            to_version=15,
            py_methods_remove={"frappe.get_lazy_doc": RemovalInfo(introduced_in="16", replaced_by="frappe.get_doc")},
        )
        self.engine.set_registry_override(build_registry(15, deltas=(v15_delta,)))
        from_imp = 'from frappe import get_lazy_doc\nget_lazy_doc("Sales Invoice", "SI-1")\n'
        self.assertIn("FRAPPE_UNAVAILABLE_IN_VERSION", {d.rule_id for d in validator.validate_snippet(from_imp, "python")})
        self.engine.set_registry_override(None)

        # 2. Dynamic DocType variable never false-positives NON_SINGLE or UNKNOWN_DOCTYPE
        dyn_py = 'import frappe\ndef f(dt):\n    return frappe.db.get_single_value(dt, "country")\n'
        self.assertEqual(validator.validate_snippet(dyn_py, "python"), [])

        # 3. Field value map dict validates keys accurately
        fvm_py = 'import frappe\nfrappe.db.set_value("Sales Invoice", "SI-1", {"customer": "A", "bogus_col": 1})\n'
        fvm_diags = validator.validate_snippet(fvm_py, "python")
        self.assertEqual([d.rule_id for d in fvm_diags], ["FRAPPE_UNKNOWN_FIELD"])
        self.assertIn("bogus_col", fvm_diags[0].message)

        # 4. bulk_update outer docname keys do NOT false-positive as unknown fields
        bulk_py = 'import frappe\nfrappe.db.bulk_update("Sales Invoice", {"SI-0001": {"customer": "A"}})\n'
        self.assertEqual(validator.validate_snippet(bulk_py, "python"), [])

        # 5. Date utility `dt` parameter does NOT false-positive as DocType
        date_py = 'import frappe\nfrappe.utils.get_first_day("2026-01-01")\n'
        self.assertEqual(validator.validate_snippet(date_py, "python"), [])

        # 6. VersionedRegistry maps are strictly immutable
        with self.assertRaises(TypeError):
            DEFAULT_REGISTRY.py_methods["frappe.hack"] = None  # type: ignore[index]
        with self.assertRaises(TypeError):
            DEFAULT_REGISTRY.hooks["hack"] = None  # type: ignore[index]

        # 7. Malformed versions never crash and fall back to v16 baseline
        for weird in ("not-a-version", "   ", 0, -5, ()):
            self.assertIsNone(parse_frappe_version(weird))
            self.assertEqual(get_registry(weird).resolved_major, 16)

        # 8. Multi-hop remove-then-re-add clears tombstone; patching absent symbol is a safe no-op
        d1 = VersionDelta(
            from_version=16,
            to_version=17,
            py_methods_remove={"frappe.get_lazy_doc": RemovalInfo(removed_in="17")},
            py_methods_modify={"frappe.does_not_exist": MethodPatch(summary="noop")},
        )
        d2 = VersionDelta(
            from_version=17,
            to_version=18,
            py_methods_add=(MethodSpec(name="frappe.get_lazy_doc", summary="re-added in v18"),),
        )
        reg18 = build_registry(18, deltas=(d1, d2))
        self.assertIn("frappe.get_lazy_doc", reg18.py_methods)
        self.assertNotIn("frappe.get_lazy_doc", reg18.removed_py_methods)

        # 9. Broken / half-typed Python, JS, and hooks.py snippets never raise during completion
        for snippet, lno, ch, lang, fn in (
            ('import frappe\nfrappe.db.get_single_value("', 1, 27, "python", "a.py"),
            ('frappe.ui.form.on("Sales Invoice", { refresh(frm) { frm.set_df_property("customer", "', 0, 85, "javascript", "a.js"),
            ('doc_events = {"Sales Invoice": {"', 0, 33, "python", "hooks.py"),
        ):
            self._complete(snippet, lno, ch, lang=lang, filename=fn)

        # 10. _resolve_frappe_version setting precedence
        self.lsp_server.TOOL_SERVER.global_settings["frappeVersion"] = "15"
        self.lsp_server.TOOL_SERVER.workspace_settings["ws1"] = {"frappeVersion": "14"}
        self.assertEqual(self.lsp_server._resolve_frappe_version({"frappeVersion": "17"}), "17")  # pylint: disable=protected-access
        self.assertEqual(self.lsp_server._resolve_frappe_version({}), "15")  # pylint: disable=protected-access
        self.lsp_server.TOOL_SERVER.global_settings["frappeVersion"] = "auto"
        self.assertEqual(self.lsp_server._resolve_frappe_version({}), "14")  # pylint: disable=protected-access
        self.lsp_server.TOOL_SERVER.workspace_settings["ws1"] = {"frappeVersion": "auto"}
        self.assertIsNone(self.lsp_server._resolve_frappe_version({}))  # pylint: disable=protected-access

    def test_older_unregistered_version_clamps_gracefully_without_future_deprecation_noise(self) -> None:
        # Simulate opening a Frappe v14 bench while v15/v16 registries are registered
        self.engine.set_frappe_version("14.50.0")
        reg = self.engine.get_registry()
        self.assertTrue(reg.clamped)
        self.assertEqual(reg.resolved_major, min(reg.supported_majors))
        self.assertEqual(self.engine.get_frappe_major_version(), 14)

        validator = FrappeValidator(self.engine)

        # Core IntelliSense still works cleanly on v14
        c_dt = self._complete('import frappe\nfrappe.get_all("Sal', 1, 19)
        self.assertIn("Sales Invoice", {i.label for i in c_dt.items})

        # v16-only deprecation (`limit_start` -> `offset`) does NOT warn or strikethrough on v14
        diags_v14_kw = validator.validate_snippet(
            'import frappe\nfrappe.get_all("Sales Invoice", fields=["customer"], limit_start=10)\n',
            "python",
        )
        self.assertEqual(diags_v14_kw, [])

        c_kw_v14 = self._complete('import frappe\nfrappe.get_all("Sales Invoice", lim', 1, 35)
        kw_by_lbl = {i.label: i for i in c_kw_v14.items}
        self.assertIn("limit_start", kw_by_lbl)
        self.assertIsNone(kw_by_lbl["limit_start"].tags)

        # v15-only hook deprecation (`is_frappe_above_v13`, since="15") does NOT warn on v14
        diags_v14_hook15 = validator.validate_snippet(
            'app_name = "my_app"\nis_frappe_above_v13 = True\n',
            "python",
            file_path="hooks.py",
        )
        self.assertEqual(diags_v14_hook15, [])

        # v14 hook deprecation (`jenv`, since="14") DOES still warn on v14
        diags_v14_jenv = validator.validate_snippet(
            'app_name = "my_app"\njenv = {}\n',
            "python",
            file_path="hooks.py",
        )
        self.assertIn("FRAPPE_DEPRECATED_HOOK", {d.rule_id for d in diags_v14_jenv})

        # On v13, neither `jenv` (since="14") nor `cur_frm` (>=14) warns
        self.engine.set_frappe_version("13.58.0")
        self.assertEqual(
            validator.validate_snippet('app_name = "my_app"\njenv = {}\n', "python", file_path="hooks.py"),
            [],
        )
        self.assertEqual(
            validator.validate_snippet(
                'frappe.ui.form.on("Sales Invoice", { refresh(frm) { cur_frm.refresh(); } });',
                "javascript",
            ),
            [],
        )
        # Hover on `jenv` under v13 omits the Deprecated line
        h_v13 = self._hover("jenv = {}\n", 0, 2, filename="hooks.py")
        self.assertIsNotNone(h_v13)
        assert h_v13 is not None
        self.assertNotIn("Deprecated", h_v13.contents.value)


class TestRegistryQualificationAndF021(unittest.TestCase):
    """Verify v15/v16/v17 deltas, diagnostic version qualification, and F021 inventory."""

    def test_v15_backward_delta_and_v17_forward_delta(self) -> None:
        from frappe_engine.registry.versions.v15 import DELTA as V15_DELTA
        from frappe_engine.registry.versions.v17 import DELTA as V17_DELTA

        reg15 = get_registry("15.40.0")
        reg16 = get_registry("16.0.0")

        self.assertFalse(reg15.clamped)
        self.assertEqual(reg15.resolved_major, 15)
        self.assertTrue(reg15.version_qualified)
        self.assertTrue(reg16.version_qualified)

        # v16-only APIs/hooks/events are absent in v15 with explicit RemovalInfo tombstones.
        self.assertNotIn("frappe.get_lazy_doc", reg15.py_methods)
        self.assertIn("frappe.get_lazy_doc", reg15.removed_py_methods)
        self.assertNotIn("extend_doctype_class", reg15.hooks)
        self.assertIn("extend_doctype_class", reg15.removed_hooks)
        self.assertNotIn("before_discard", reg15.doc_events)
        self.assertIn("before_discard", reg15.removed_doc_events)
        self.assertIn("frappe.get_lazy_doc", reg16.py_methods)
        self.assertIn("extend_doctype_class", reg16.hooks)

        # Forward v17 delta resolves cleanly when supplied.
        reg17 = build_registry("17.0.0", deltas=(V15_DELTA, V17_DELTA))
        self.assertEqual(reg17.resolved_major, 17)
        self.assertFalse(reg17.clamped)
        self.assertTrue(reg17.version_qualified)

    def test_diagnostic_version_qualification_vs_editor_clamping(self) -> None:
        reg_unknown = get_registry(None)
        self.assertFalse(reg_unknown.clamped)
        self.assertFalse(reg_unknown.version_qualified)

        reg_v14 = get_registry("14.0.0")
        self.assertTrue(reg_v14.clamped)
        self.assertFalse(reg_v14.version_qualified)

        reg_v15 = get_registry("15")
        reg_v16 = get_registry("16")
        self.assertEqual(len(reg_v15.semantic_digest), 64)
        self.assertNotEqual(reg_v15.semantic_digest, reg_v16.semantic_digest)

    def test_f021_authoritative_inventory_consistency(self) -> None:
        reg = DEFAULT_REGISTRY
        summary = reg.inventory_summary()
        self.assertGreater(summary["py_methods"], 50)
        self.assertGreater(summary["doc_methods"], 15)
        self.assertGreater(summary["js_methods"], 20)
        self.assertGreater(summary["hooks"], 30)
        for name, spec in reg.py_methods.items():
            self.assertEqual(spec.name, name)
            for arg in spec.args:
                self.assertIsInstance(arg.role, ArgRole)
        for name, spec in reg.js_methods.items():
            self.assertEqual(spec.name, name)
            for arg in spec.args:
                self.assertIsInstance(arg.role, ArgRole)


if __name__ == "__main__":
    unittest.main()
