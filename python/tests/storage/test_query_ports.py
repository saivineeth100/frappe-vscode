"""Unit & contract tests for overlay-aware semantic query ports (Plan 03-B.2)."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from frappe_engine.dependency_tracking import DependencyKind, collect_observations
from frappe_engine.queries import (
    ChildParentKind,
    OverlayRegistry,
    QueryCoverage,
    SemanticQueryService,
)
from frappe_engine.storage.sqlite_store import (
    AppRow,
    CustomizationRow,
    DocTypeRow,
    EntitySearchKind,
    FieldRow,
    FileContribution,
    FileRow,
    HookRow,
    ParseStatus,
    PatchRow,
    ReferenceRow,
    SqliteStore,
    SymbolRow,
)


def _seed_store(store: SqliteStore) -> None:
    store.upsert_app(AppRow("frappe", "frappe", "/b/apps/frappe", "core", "15.0.0", 0))
    store.upsert_app(AppRow("app_a", "app_a", "/b/apps/app_a", "custom", "1.0.0", 1))
    store.upsert_app(AppRow("app_b", "app_b", "/b/apps/app_b", "custom", "1.0.0", 2))

    # Base DocType in frappe
    dt_path = "/b/apps/frappe/frappe/core/doctype/todo/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(dt_path, "frappe", "doctype_json", "frappe/core/doctype/todo/todo.json", 1, 1, 10, 100, "d1"),
            doctypes=(
                DocTypeRow(dt_path, "ToDo", "frappe", "Core", False, False, False, False, '{"name":"ToDo"}'),
            ),
            fields=(
                FieldRow(dt_path, "ToDo", 0, "description", "Text Editor", "Description", None, True, None),
                FieldRow(dt_path, "ToDo", 1, "status", "Select", "Status", "Open\nClosed", False, None),
            ),
            references=(
                ReferenceRow(dt_path, 0, "ToDo", "doctype", "User", "link_field", "exact", 0, 5),
            ),
        )
    )

    # Custom Field + Property Setter from app_a
    ca_path = "/b/apps/app_a/app_a/custom/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(ca_path, "app_a", "customization_json", "app_a/custom/todo.json", 1, 2, 10, 100, "d2"),
            customizations=(
                CustomizationRow(ca_path, 0, "ToDo", "custom_field", "custom_priority", None, '{"fieldtype":"Data","label":"Priority A"}'),
                CustomizationRow(ca_path, 1, "ToDo", "property_setter", "status", "label", '"Status A"'),
            ),
            hooks=(
                HookRow(ca_path, 0, "doc_events", "ToDo", "validate", "app_a.todo.validate", "function", 3, False),
            ),
            patches=(
                PatchRow(ca_path, 0, "app_a", "post_model_sync", "app_a.patches.p1", "app_a.patches.p1", 1, False),
            ),
            symbols=(
                SymbolRow(ca_path, 0, "app_a.todo", "app_a.todo.validate", "validate", None, "function", 1, 5, "(doc, method)", True, False),
            ),
        )
    )

    # Competing Property Setter from app_b
    cb_path = "/b/apps/app_b/app_b/custom/todo.json"
    store.upsert_file_contribution(
        FileContribution(
            file=FileRow(cb_path, "app_b", "customization_json", "app_b/custom/todo.json", 1, 3, 10, 100, "d3"),
            customizations=(
                CustomizationRow(cb_path, 0, "ToDo", "property_setter", "status", "label", '"Status B"'),
            ),
            hooks=(
                HookRow(cb_path, 0, "doc_events", "ToDo", "validate", "app_b.todo.validate", "function", 4, False),
            ),
        )
    )


class TestSemanticQueryPorts(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.store = SqliteStore(pathlib.Path(self._tmp.name) / "q.sqlite")
        _seed_store(self.store)
        self.overlays = OverlayRegistry()
        self.queries = SemanticQueryService(self.store, overlays=self.overlays, index_complete=True)

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def test_effective_schema_respects_site_scoped_app_order(self) -> None:
        # Order: frappe -> app_a -> app_b => app_b wins on status.label
        res1 = self.queries.get_effective_schema("ToDo", app_order=("frappe", "app_a", "app_b"))
        self.assertEqual(res1.coverage, QueryCoverage.PRESENT)
        assert res1.value is not None
        fields1 = {f.fieldname: f for f in res1.value.fields}
        self.assertIn("custom_priority", fields1)
        self.assertEqual(fields1["status"].label, "Status B")

        # Reverse order: frappe -> app_b -> app_a => app_a wins on status.label
        res2 = self.queries.get_effective_schema("ToDo", app_order=("frappe", "app_b", "app_a"))
        assert res2.value is not None
        fields2 = {f.fieldname: f for f in res2.value.fields}
        self.assertEqual(fields2["status"].label, "Status A")

    def test_overlay_masks_disk_rows_without_persisting_to_sqlite(self) -> None:
        dt_path = "/b/apps/frappe/frappe/core/doctype/todo/todo.json"
        overlay_contrib = FileContribution(
            file=FileRow(dt_path, "frappe", "doctype_json", "frappe/core/doctype/todo/todo.json", None, None, 99, 120, "overlay-1"),
            doctypes=(
                DocTypeRow(dt_path, "ToDo", "frappe", "Core", False, False, True, False, '{"name":"ToDo"}'),
            ),
            fields=(
                FieldRow(dt_path, "ToDo", 0, "unsaved_field", "Data", "Unsaved Field", None, False, None),
            ),
        )
        self.overlays.set_overlay(dt_path, overlay_contrib)

        # Query sees overlay (unsaved_field replaces description/status; is_submittable=True)
        res = self.queries.get_effective_schema("ToDo", app_order=("frappe",))
        assert res.value is not None
        self.assertTrue(res.value.doctype.is_submittable)
        field_names = {f.fieldname for f in res.value.fields}
        self.assertEqual(field_names, {"unsaved_field"})

        # Clear overlay -> original disk rows immediately restored!
        self.overlays.clear_overlay(dt_path)
        res_disk = self.queries.get_effective_schema("ToDo", app_order=("frappe",))
        assert res_disk.value is not None
        self.assertFalse(res_disk.value.doctype.is_submittable)
        self.assertEqual({f.fieldname for f in res_disk.value.fields}, {"description", "status"})

    def test_keyset_pagination_without_offset(self) -> None:
        # Insert 5 more DocTypes to paginate cleanly
        for i in range(5):
            fp = f"/b/apps/app_a/app_a/doctype/item_{i}/item_{i}.json"
            self.store.upsert_file_contribution(
                FileContribution(
                    file=FileRow(fp, "app_a", "doctype_json", f"app_a/doctype/item_{i}/item_{i}.json", 1, 10 + i, 1, 50, f"di{i}"),
                    doctypes=(DocTypeRow(fp, f"Item {i}", "app_a", "Stock", False, False, False, False, "{}"),),
                )
            )
        p1 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2)
        self.assertEqual(len(p1.items), 2)
        self.assertIsNotNone(p1.next_cursor)

        p2 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2, after_cursor=p1.next_cursor)
        self.assertEqual(len(p2.items), 2)
        self.assertIsNotNone(p2.next_cursor)

        p3 = self.queries.list_children(ChildParentKind.APP_DOCTYPES, "app_a", limit=2, after_cursor=p2.next_cursor)
        self.assertEqual(len(p3.items), 1)
        self.assertIsNone(p3.next_cursor)

        all_keys = [i.key for i in (*p1.items, *p2.items, *p3.items)]
        self.assertEqual(all_keys, ["Item 0", "Item 1", "Item 2", "Item 3", "Item 4"])

    def test_absent_vs_unknown_coverage_and_observation_recording(self) -> None:
        with collect_observations() as obs:
            hit = self.queries.get_doctype("ToDo")
            miss = self.queries.get_doctype("NoSuchDocType")
            sym = self.queries.get_symbol("app_a.todo.validate")
            hooks = self.queries.get_hooks("doc_events", doctype_key="ToDo")
            patches = self.queries.get_patches("app_a")

        self.assertEqual(hit.coverage, QueryCoverage.PRESENT)
        self.assertEqual(miss.coverage, QueryCoverage.ABSENT)
        self.assertEqual(sym.coverage, QueryCoverage.PRESENT)
        self.assertEqual(len(hooks.value or ()), 2)
        self.assertEqual(len(patches.value or ()), 1)

        kinds = {k[0] for k in obs}
        self.assertIn(DependencyKind.DOCTYPE, kinds)
        self.assertIn(DependencyKind.SYMBOL, kinds)
        self.assertIn(DependencyKind.HOOK, kinds)
        self.assertIn(DependencyKind.PATCH, kinds)

        # Incomplete index reports UNKNOWN rather than ABSENT on misses
        partial_q = SemanticQueryService(self.store, index_complete=False)
        unknown_miss = partial_q.get_doctype("NoSuchDocType")
        self.assertEqual(unknown_miss.coverage, QueryCoverage.UNKNOWN)

    def test_search_entities_references_and_relationships(self) -> None:
        hits = self.queries.search_entities("ToDo", entity_kind=EntitySearchKind.DOCTYPE, limit=10)
        self.assertEqual(len(hits.items), 1)
        self.assertEqual(hits.items[0].entity_key, "ToDo")

        refs = self.queries.get_references("doctype", "User", limit=10)
        self.assertEqual(len(refs.items), 1)
        self.assertEqual(refs.items[0].source_entity, "ToDo")

        counts = self.queries.count_references_by_role("doctype", "User")
        self.assertEqual(sum(counts.values()), 1)

        rels = self.queries.get_relationships("ToDo")
        self.assertEqual(len(rels.value or ()), 1)


if __name__ == "__main__":
    unittest.main()
