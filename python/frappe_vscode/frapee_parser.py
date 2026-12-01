import os
import json
import time

import asyncio
from collections import OrderedDict

import lsprotocol.types as lsp
from frappe_vscode.models.frappe_app import (
    FrappeApp,
    FrappeDocType,
    FrappeDocTypeField,
    FrappeModule,
    FrappeReport,
)


import frappe


def _log(lsp_server, message: str, msg_type: lsp.MessageType = lsp.MessageType.Info) -> None:
    if lsp_server is not None:
        lsp_server.window_log_message(lsp.LogMessageParams(type=msg_type, message=message))


class FrappeParser:
    FrappeApps: dict[str, FrappeApp]
    FrappeDocTypes: dict[str, FrappeDocType]
    FrappeDocTypeNames: OrderedDict[str, str]
    BenchLocation: str

    def __init__(self):
        self.FrappeApps = {}
        self.FrappeDocTypeNames = OrderedDict()
        self.FrappeDocTypes = {}
        self.BenchLocation = None

    async def Intialize(self, benchLocation: str, LSP_SERVER):
        start_time = time.perf_counter()
        self.FrappeApps = {}
        self.FrappeDocTypeNames = OrderedDict()
        self.FrappeDocTypes = {}
        self.BenchLocation = benchLocation
        apps_json_path = os.path.join(self.BenchLocation, "sites", "apps.json")
        if not os.path.exists(apps_json_path):
            _log(
                LSP_SERVER,
                f"apps.json not found at {apps_json_path}; skipping app walk.",
                lsp.MessageType.Warning,
            )
            LSP_SERVER.protocol.notify(
                "frappe/parser_intiliazed", {"appCount": 0, "docTypeCount": 0}
            )
            return
        apps: dict = json.loads(
            frappe.read_file(
                apps_json_path,
                raise_not_found=True,
            )
        )
        app_names = list(apps.keys())
        _log(
            LSP_SERVER,
            f"Walking {len(app_names)} Frappe app(s) from {apps_json_path}: {', '.join(app_names)}",
        )
        for index, app_name in enumerate(app_names, start=1):
            app_start = time.perf_counter()
            app_dict = apps.get(app_name) or {}
            app = FrappeApp(
                app_name,
                app_dict.get("version"),
                os.path.join(self.BenchLocation, "apps", app_name),
            )
            progress_msg = (
                f"Loading Frappe apps ({index}/{len(app_names)}: {app_name})..."
            )
            _log(
                LSP_SERVER,
                f"[{index}/{len(app_names)}] Walking app '{app_name}' (version: {app.Version})...",
            )
            if LSP_SERVER is not None:
                LSP_SERVER.protocol.notify(
                    "frappe/parser_progress", {"message": progress_msg}
                )
            await asyncio.sleep(0)
            self.FrappeApps.setdefault(app_name, app)
            await self._intializeModules(app, LSP_SERVER)
            doc_count = sum(len(m.DocTypes) for m in app.Modules.values())
            rep_count = sum(len(m.Reports) for m in app.Modules.values())
            _log(
                LSP_SERVER,
                f"[{index}/{len(app_names)}] Finished app '{app_name}': "
                f"{len(app.Modules)} module(s), {doc_count} DocType(s), {rep_count} report(s) "
                f"in {time.perf_counter() - app_start:.2f}s",
            )
        self.FrappeDocTypeNames = get_ordered_dict(self.FrappeDocTypeNames)

        _log(
            LSP_SERVER,
            f"Frappe parser done: {len(self.FrappeApps)} app(s), "
            f"{len(self.FrappeDocTypes)} DocType(s) indexed in {time.perf_counter() - start_time:.2f}s.",
        )
        LSP_SERVER.protocol.notify(
            "frappe/parser_intiliazed",
            {
                "appCount": len(self.FrappeApps),
                "docTypeCount": len(self.FrappeDocTypes),
            },
        )

    async def _intializeModules(self, app: FrappeApp, LSP_SERVER=None):
        main_module_path = os.path.join(app.Path, app.Name)
        app_modules_path = os.path.join(main_module_path, "modules.txt")
        contents: str = frappe.read_file(app_modules_path)
        if not contents:
            _log(
                LSP_SERVER,
                f"No modules.txt found for app '{app.Name}' at {app_modules_path}.",
                lsp.MessageType.Warning,
            )
            return
        modules = contents.splitlines()
        for module_name in modules:
            module_name = module_name.strip()
            if not module_name:
                continue
            module_path = os.path.join(main_module_path, frappe.scrub(module_name))
            module = FrappeModule(module_name, app.Name, module_path)
            app.Modules.setdefault(module_name, module)
            await self._intializeDocTypes(module)
            await self._intializeReports(module)
            await asyncio.sleep(0)
        app.Modules = get_ordered_dict(app.Modules)

    async def _intializeDocTypes(self, module: FrappeModule):

        doc_type_parent_dir = os.path.join(module.Path, "doctype")
        dirs = get_directories_os_scandir(doc_type_parent_dir)

        for dir in dirs:
            doc_type_dir = os.path.join(doc_type_parent_dir, dir)
            doc_type_json_file = os.path.join(doc_type_dir, f"{dir}.json")
            json_text = frappe.read_file(doc_type_json_file)
            if json_text is None:
                continue
            doc_type_json = json.loads(json_text)
            doc_type_fields: list = doc_type_json.get("fields", [])
            doc_type_name: str = doc_type_json.get("name")
            if not doc_type_name:
                continue
            doc_type = FrappeDocType(
                doc_type_name, module.Name, module.AppName, doc_type_dir
            )
            doc_type.description = doc_type_json.get("description")
            module.DocTypes.setdefault(doc_type_name, doc_type)
            self.FrappeDocTypes.setdefault(doc_type_name, doc_type)
            self.FrappeDocTypeNames.setdefault(
                doc_type_name.lower().strip(), doc_type_name
            )
            for doc_type_field in doc_type_fields:
                field_type = doc_type_field.get("fieldtype")
                if field_type in ["Section Break", "Tab Break", "Column Break"]:
                    continue
                field_name = doc_type_field.get("fieldname")
                field = FrappeDocTypeField(
                    field_name,
                    field_type,
                    doc_type_field.get("label"),
                    bool(doc_type_field.get("reqd")),
                )
                doc_type.Fields.setdefault(field_name, field)
            doc_type.Fields = get_ordered_dict(doc_type.Fields)
        module.DocTypes = get_ordered_dict(module.DocTypes)

    async def _intializeReports(self, module: FrappeModule):
        report_parent_dir = os.path.join(module.Path, "report")
        dirs = get_directories_os_scandir(report_parent_dir)

        for dir in dirs:
            report_dir = os.path.join(report_parent_dir, dir)
            report_json_file = os.path.join(report_dir, f"{dir}.json")
            json_text = frappe.read_file(report_json_file)
            if json_text is None:
                continue
            report_json = json.loads(json_text)
            report_name: str = report_json.get("report_name")
            if not report_name:
                continue
            report = FrappeReport(
                report_name,
                report_json.get("report_type"),
                module.Name,
                module.AppName,
                report_dir,
            )
            report.IsStandard = report_json.get("is_standard", "No") == "Yes"
            module.Reports.setdefault(report_name, report)
        module.Reports = get_ordered_dict(module.Reports)

    def searchDocTypes(self, query: str, max_count=10):
        normalized_query = query.lower().strip()
        results = []
        counter = 0
        for normalized_string, original_string in self.FrappeDocTypeNames.items():
            if not (
                normalized_string.startswith(normalized_query)
                or normalized_query in normalized_string
            ):
                continue
            counter += 1
            results.append(original_string)
            if not counter == max_count:
                continue
            return results
        return results


def get_directories_os_scandir(path):
    directories = []
    if not os.path.exists(path):
        return directories
    for entry in os.scandir(path):
        if entry.is_dir() and not entry.name.startswith("__"):
            directories.append(entry.name)
    return directories


def get_ordered_dict(dict: OrderedDict[str, any]):
    ordered_dict = OrderedDict(sorted(dict.items()))
    return ordered_dict
