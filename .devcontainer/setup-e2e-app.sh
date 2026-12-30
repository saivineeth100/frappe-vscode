#!/usr/bin/env bash
# Idempotently provision a real Frappe custom app (`e2e_demo`) inside the real
# Frappe Bench created by `.devcontainer/setup-bench.sh` for full-feature E2E testing.
set -euo pipefail
unset VIRTUAL_ENV

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BENCH_ROOT="${FRAPPE_E2E_BENCH:-/home/frappe/bench-data/frappe-bench}"
SITE_NAME="${FRAPPE_E2E_SITE:-frappe-vscode.localhost}"
APP_NAME="e2e_demo"

if [[ ! -f "$BENCH_ROOT/Procfile" || ! -d "$BENCH_ROOT/sites/$SITE_NAME" ]]; then
  echo "[devcontainer] Real bench missing; provisioning via setup-bench.sh..."
  bash "$SCRIPT_DIR/setup-bench.sh"
fi

cd "$BENCH_ROOT"

bench --site "$SITE_NAME" set-config -p allow_tests true
bench set-config -gp developer_mode 1

# Create real custom app via `bench new-app` if absent (or incomplete from a prior aborted run)
if [[ ! -f "$BENCH_ROOT/apps/$APP_NAME/pyproject.toml" ]]; then
  rm -rf "$BENCH_ROOT/apps/$APP_NAME"
  # Frappe v16 prompts: App Title, Description, Publisher, Email, License (lowercase),
  # Create GitHub Workflow [y/N], Branch Name [default].
  printf 'E2E Demo\nReal Frappe E2E test app\nFrappe VS Code\ne2e@example.com\nmit\nN\n\n' \
    | bench new-app "$APP_NAME" --no-git
fi

# Install app on real site if not already installed
installed_apps="$(bench --site "$SITE_NAME" list-apps)"
if ! printf '%s\n' "$installed_apps" | grep -Eq "^${APP_NAME}([[:space:]]|$)"; then
  bench --site "$SITE_NAME" install-app "$APP_NAME"
fi

# Seed real valid Frappe artifacts inside apps/e2e_demo using the real bench Python
"$BENCH_ROOT/env/bin/python" - "$BENCH_ROOT" "$APP_NAME" <<'PY'
import json
import pathlib
import sys

bench_root = pathlib.Path(sys.argv[1])
app_name = sys.argv[2]
pkg = bench_root / "apps" / app_name / app_name

def write(rel: str, content: str) -> None:
    target = pkg / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

write("modules.txt", "E2E Demo\n")
write("__init__.py", '__version__ = "0.1.0"\n')
write("e2e_demo/__init__.py", "")
write("e2e_demo/doctype/__init__.py", "")
write("e2e_demo/report/__init__.py", "")

# 1. Hooks with real doc_events, extend_doctype_class, override_whitelisted_methods,
#    scheduler_events (daily + valid cron), doctype_js, jinja methods, fixtures
write(
    "hooks.py",
    '''app_name = "e2e_demo"
app_title = "E2E Demo"
app_publisher = "Frappe VS Code"
app_description = "Real Frappe E2E test app"
app_email = "e2e@example.com"
app_license = "mit"

doc_events = {
    "E2E Demo Item": {
        "validate": "e2e_demo.e2e_demo.doctype.e2e_demo_item.e2e_demo_item.validate_item",
    }
}

extend_doctype_class = {
    "E2E Demo Item": ["e2e_demo.overrides.E2EDemoItemMixin"],
}

override_whitelisted_methods = {
    "e2e_demo.api.legacy_summary": "e2e_demo.api.get_demo_summary",
}

scheduler_events = {
    "daily": ["e2e_demo.tasks.daily_sync"],
    "cron": {
        "*/15 * * * *": ["e2e_demo.tasks.quarter_hour_sync"],
    },
}

doctype_js = {
    "E2E Demo Item": "public/js/e2e_demo_item_ext.js",
}

jinja = {
    "methods": ["e2e_demo.utils.format_demo_code"],
}

fixtures = [
    {"dt": "Custom Field", "filters": [["module", "=", "E2E Demo"]]},
]
''',
)

# 2. Child Table DocType: E2E Demo Item Row
write(
    "e2e_demo/doctype/e2e_demo_item_row/e2e_demo_item_row.json",
    json.dumps(
        {
            "actions": [],
            "creation": "2026-01-01 00:00:00.000000",
            "doctype": "DocType",
            "editable_grid": 1,
            "engine": "InnoDB",
            "field_order": ["row_label", "qty"],
            "fields": [
                {"fieldname": "row_label", "fieldtype": "Data", "in_list_view": 1, "label": "Row Label", "reqd": 1},
                {"fieldname": "qty", "fieldtype": "Int", "in_list_view": 1, "label": "Qty", "default": "1"},
            ],
            "istable": 1,
            "links": [],
            "modified": "2026-01-01 00:00:00.000000",
            "modified_by": "Administrator",
            "module": "E2E Demo",
            "name": "E2E Demo Item Row",
            "owner": "Administrator",
            "permissions": [],
            "sort_field": "creation",
            "sort_order": "DESC",
            "states": [],
        },
        indent=2,
    )
    + "\n",
)
write("e2e_demo/doctype/e2e_demo_item_row/__init__.py", "")
write(
    "e2e_demo/doctype/e2e_demo_item_row/e2e_demo_item_row.py",
    "from frappe.model.document import Document\n\n\nclass E2EDemoItemRow(Document):\n    pass\n",
)

# 3. Main DocType: E2E Demo Item
write(
    "e2e_demo/doctype/e2e_demo_item/e2e_demo_item.json",
    json.dumps(
        {
            "actions": [],
            "autoname": "field:item_code",
            "creation": "2026-01-01 00:00:00.000000",
            "doctype": "DocType",
            "engine": "InnoDB",
            "field_order": ["item_code", "owner_user", "amount", "items"],
            "fields": [
                {"fieldname": "item_code", "fieldtype": "Data", "label": "Item Code", "reqd": 1, "unique": 1},
                {"fieldname": "owner_user", "fieldtype": "Link", "label": "Owner User", "options": "User"},
                {"fieldname": "amount", "fieldtype": "Currency", "label": "Amount"},
                {"fieldname": "items", "fieldtype": "Table", "label": "Items", "options": "E2E Demo Item Row"},
            ],
            "links": [],
            "modified": "2026-01-01 00:00:00.000000",
            "modified_by": "Administrator",
            "module": "E2E Demo",
            "name": "E2E Demo Item",
            "owner": "Administrator",
            "permissions": [
                {
                    "create": 1,
                    "delete": 1,
                    "email": 1,
                    "export": 1,
                    "print": 1,
                    "read": 1,
                    "report": 1,
                    "role": "System Manager",
                    "share": 1,
                    "write": 1,
                }
            ],
            "sort_field": "creation",
            "sort_order": "DESC",
            "states": [],
        },
        indent=2,
    )
    + "\n",
)
write("e2e_demo/doctype/e2e_demo_item/__init__.py", "")
write(
    "e2e_demo/doctype/e2e_demo_item/e2e_demo_item.py",
    '''import frappe
from frappe.model.document import Document


class E2EDemoItem(Document):
    def validate(self):
        rows = frappe.get_all(
            "E2E Demo Item",
            fields=["name", "item_code", "amount"],
            filters={"item_code": self.item_code},
            limit=5,
        )
        return rows


def validate_item(doc, method=None):
    return frappe.get_value("E2E Demo Item", doc.name, "item_code")
''',
)
write(
    "e2e_demo/doctype/e2e_demo_item/e2e_demo_item.js",
    '''frappe.ui.form.on("E2E Demo Item", {
    refresh(frm) {
        frm.set_value("item_code", "DEMO-01");
    },
});
''',
)
write(
    "e2e_demo/doctype/e2e_demo_item/test_e2e_demo_item.py",
    '''import frappe
from frappe.tests import IntegrationTestCase


class TestE2EDemoItem(IntegrationTestCase):
    def test_item_code_exists_in_meta(self):
        meta = frappe.get_meta("E2E Demo Item")
        self.assertTrue(meta.has_field("item_code"))
        self.assertTrue(meta.has_field("owner_user"))
''',
)

# 4. Single DocType: E2E Demo Settings
write(
    "e2e_demo/doctype/e2e_demo_settings/e2e_demo_settings.json",
    json.dumps(
        {
            "actions": [],
            "creation": "2026-01-01 00:00:00.000000",
            "doctype": "DocType",
            "engine": "InnoDB",
            "field_order": ["default_prefix", "enable_sync"],
            "fields": [
                {"fieldname": "default_prefix", "fieldtype": "Data", "label": "Default Prefix"},
                {"fieldname": "enable_sync", "fieldtype": "Check", "label": "Enable Sync"},
            ],
            "issingle": 1,
            "links": [],
            "modified": "2026-01-01 00:00:00.000000",
            "modified_by": "Administrator",
            "module": "E2E Demo",
            "name": "E2E Demo Settings",
            "owner": "Administrator",
            "permissions": [
                {"create": 1, "read": 1, "role": "System Manager", "write": 1}
            ],
            "sort_field": "creation",
            "sort_order": "DESC",
            "states": [],
        },
        indent=2,
    )
    + "\n",
)
write("e2e_demo/doctype/e2e_demo_settings/__init__.py", "")
write(
    "e2e_demo/doctype/e2e_demo_settings/e2e_demo_settings.py",
    "from frappe.model.document import Document\n\n\nclass E2EDemoSettings(Document):\n    pass\n",
)

# 5. Fixture Custom Field on E2E Demo Item
write(
    "fixtures/custom_field.json",
    json.dumps(
        [
            {
                "doctype": "Custom Field",
                "name": "E2E Demo Item-custom_priority",
                "dt": "E2E Demo Item",
                "fieldname": "custom_priority",
                "fieldtype": "Select",
                "label": "Custom Priority",
                "options": "Low\nMedium\nHigh",
                "insert_after": "amount",
                "modified": "2026-01-01 00:00:00.000000",
                "module": "E2E Demo",
            }
        ],
        indent=2,
    )
    + "\n",
)

# 6. Public JS asset referenced by doctype_js
write(
    "public/js/e2e_demo_item_ext.js",
    '''frappe.ui.form.on("E2E Demo Item", {
    item_code(frm) {
        if (frm.doc.item_code) {
            frm.set_value("custom_priority", "High");
        }
    },
});
''',
)

# 7. Whitelisted & Guest API endpoints, overrides, tasks, utils
write(
    "api.py",
    '''import frappe


@frappe.whitelist()
def get_demo_summary(item_code: str = "DEMO-01") -> dict:
    return {"item_code": item_code, "count": frappe.db.count("E2E Demo Item")}


@frappe.whitelist()
def legacy_summary(item_code: str = "DEMO-01") -> dict:
    return {"item_code": item_code}


@frappe.whitelist(allow_guest=True)
def public_ping() -> dict:
    return {"status": "pong", "app": "e2e_demo"}


def seed_e2e_record() -> str:
    if not frappe.db.exists("E2E Demo Item", "E2E-ITEM-001"):
        doc = frappe.get_doc(
            {
                "doctype": "E2E Demo Item",
                "item_code": "E2E-ITEM-001",
                "owner_user": "Administrator",
                "amount": 42.5,
            }
        )
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
    return "E2E-ITEM-001"
''',
)
write(
    "overrides.py",
    '''class E2EDemoItemMixin:
    def compute_tag(self):
        return f"TAG-{self.item_code}"
''',
)
write(
    "tasks.py",
    '''def daily_sync():
    return "daily_ok"


def quarter_hour_sync():
    return "cron_ok"
''',
)
write(
    "utils.py",
    '''def format_demo_code(code: str) -> str:
    return f"[{code}]"
''',
)

# 8. Click custom bench command
write(
    "commands/__init__.py",
    '''import click
from frappe.commands import pass_context


@click.command("e2e-sync")
@click.option("--dry-run", is_flag=True, default=False, help="Preview sync without writing.")
@pass_context
def e2e_sync(context, dry_run: bool = False):
    """Run E2E demo synchronization command."""
    click.echo(f"e2e-sync dry_run={dry_run} sites={context.sites}")


commands = [e2e_sync]
''',
)

# 9. Script Report
write(
    "e2e_demo/report/e2e_sales_report/e2e_sales_report.json",
    json.dumps(
        {
            "creation": "2026-01-01 00:00:00.000000",
            "doctype": "Report",
            "is_standard": "Yes",
            "modified": "2026-01-01 00:00:00.000000",
            "modified_by": "Administrator",
            "module": "E2E Demo",
            "name": "E2E Sales Report",
            "owner": "Administrator",
            "ref_doctype": "E2E Demo Item",
            "report_name": "E2E Sales Report",
            "report_type": "Script Report",
            "roles": [{"role": "System Manager"}],
        },
        indent=2,
    )
    + "\n",
)
write("e2e_demo/report/e2e_sales_report/__init__.py", "")
write(
    "e2e_demo/report/e2e_sales_report/e2e_sales_report.py",
    '''from frappe import _


def execute(filters=None):
    columns = [
        {"label": _("Item Code"), "fieldname": "item_code", "fieldtype": "Data", "width": 160},
        {"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 120},
    ]
    return columns, []
''',
)
write(
    "e2e_demo/report/e2e_sales_report/e2e_sales_report.js",
    '''frappe.query_reports["E2E Sales Report"] = {
    filters: [
        {
            fieldname: "owner_user",
            label: __("Owner User"),
            fieldtype: "Link",
            options: "User",
        },
    ],
};
''',
)

# 10. Jinja Template associated with E2E Demo Item
write(
    "e2e_demo/doctype/e2e_demo_item/e2e_demo_item.html",
    '''{% macro render_badge(val) %}<span class="badge">{{ val }}</span>{% endmacro %}
<div class="demo-item">
  <h1>{{ doc.item_code }}</h1>
  <p>{{ format_demo_code(doc.item_code) }} - {{ frappe.format_value(doc.amount, {"fieldtype": "Currency"}) }}</p>
  {% for row in doc.items %}
    <div>{{ row.row_label }} ({{ row.qty }})</div>
  {% endfor %}
</div>
''',
)

# 11. Translation catalog with valid entries + 1 placeholder mismatch for F079 testing
write(
    "translations/fr.csv",
    '"Item Code","Code Article"\n"Hello {0}","Bonjour"\n"Amount","Montant"\n',
)

# 12. Valid patch module + valid patches.txt (keeps `bench migrate` 100% green)
write("patches/__init__.py", "")
write("patches/v1_0/__init__.py", "")
write(
    "patches/v1_0/init_demo.py",
    "def execute():\n    pass\n",
)
write(
    "patches.txt",
    "[pre_model_sync]\n[post_model_sync]\ne2e_demo.patches.v1_0.init_demo\n",
)

# 13. Sample .frappenb notebook at bench root
nb_path = bench_root / "sample.frappenb"
nb_path.write_text(
    json.dumps(
        {
            "version": 1,
            "cells": [
                {"id": "cell-1", "language": "python", "source": 'frappe.get_list("E2E Demo Item", limit_page_length=2)'},
                {"id": "cell-2", "language": "markdown", "source": "# E2E Demo Scratchpad"},
            ],
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
print("Seeded real e2e_demo app artifacts cleanly.")
PY

# Migrate real site so DocTypes & Custom Field exist in real MariaDB
bench --site "$SITE_NAME" migrate

# Seed at least one real E2E Demo Item record in MariaDB for live peekRecords E2E
bench --site "$SITE_NAME" execute e2e_demo.api.seed_e2e_record

# Ensure at least one real backup exists under sites/<site>/private/backups/
if ! ls "$BENCH_ROOT/sites/$SITE_NAME/private/backups/"*-database.sql.gz >/dev/null 2>&1; then
  bench --site "$SITE_NAME" backup
fi

# Ensure bench/logs/web.log exists with a realistic traceback line pointing to e2e_demo_item.py
mkdir -p "$BENCH_ROOT/logs"
if [[ ! -f "$BENCH_ROOT/logs/web.log" ]]; then
  cat > "$BENCH_ROOT/logs/web.log" <<EOF
INFO frappe-e2e boot site=$SITE_NAME
ERROR Traceback (most recent call last):
  File "$BENCH_ROOT/apps/$APP_NAME/$APP_NAME/$APP_NAME/doctype/e2e_demo_item/e2e_demo_item.py", line 7, in validate
    rows = frappe.get_all("E2E Demo Item")
EOF
fi

echo "Real E2E Frappe app ($APP_NAME) is migrated and ready on $SITE_NAME at $BENCH_ROOT."
