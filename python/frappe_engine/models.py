"""Pure-Python data models for the headless Frappe engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

CACHE_SCHEMA_VERSION = 1


def scrub(txt: str) -> str:
    """Return a Frappe-compatible snake_case identifier without importing frappe."""
    return str(txt).replace(" ", "_").replace("-", "_").lower()


@dataclass(frozen=True)
class BenchDiscovery:
    """Detected Frappe bench or single-app workspace layout."""

    mode: Literal["bench", "single_app", "none"]
    bench_root: str | None
    workspace_roots: tuple[str, ...]
    apps_dir: str | None
    sites_dir: str | None
    default_site: str | None
    python_version: tuple[int, int]
    app_order: tuple[str, ...]
    app_paths: dict[str, str] = field(default_factory=dict)
    app_versions: dict[str, str | None] = field(default_factory=dict)


@dataclass
class DocTypeField:
    """Normalized metadata for a single DocType field."""

    fieldname: str
    fieldtype: str
    label: str = ""
    options: str | None = None
    reqd: bool = False
    unique: bool = False
    read_only: bool = False
    hidden: bool = False
    default: str | None = None
    fetch_from: str | None = None
    depends_on: str | None = None
    mandatory_depends_on: str | None = None
    read_only_depends_on: str | None = None
    in_list_view: bool = False
    in_standard_filter: bool = False
    length: int | None = None
    precision: str | None = None
    permlevel: int = 0
    source: str = "base"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocTypeField":
        return cls(**data)


@dataclass
class DocTypeSchema:
    """Indexed DocType definition."""

    name: str
    module: str
    app_name: str
    dir_path: str
    json_path: str
    description: str | None = None
    issingle: bool = False
    istable: bool = False
    is_submittable: bool = False
    is_tree: bool = False
    autoname: str | None = None
    track_changes: bool = False
    fields: dict[str, DocTypeField] = field(default_factory=dict)
    links: list[dict[str, Any]] = field(default_factory=list)
    actions: list[dict[str, Any]] = field(default_factory=list)
    states: list[dict[str, Any]] = field(default_factory=list)
    permissions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["fields"] = {k: asdict(v) for k, v in self.fields.items()}
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocTypeSchema":
        raw_fields = data.get("fields") or {}
        fields = {
            fname: DocTypeField.from_dict(fdata) for fname, fdata in raw_fields.items()
        }
        return cls(
            name=data["name"],
            module=data["module"],
            app_name=data["app_name"],
            dir_path=data["dir_path"],
            json_path=data["json_path"],
            description=data.get("description"),
            issingle=bool(data.get("issingle", False)),
            istable=bool(data.get("istable", False)),
            is_submittable=bool(data.get("is_submittable", False)),
            is_tree=bool(data.get("is_tree", False)),
            autoname=data.get("autoname"),
            track_changes=bool(data.get("track_changes", False)),
            fields=fields,
            links=list(data.get("links") or []),
            actions=list(data.get("actions") or []),
            states=list(data.get("states") or []),
            permissions=list(data.get("permissions") or []),
        )


@dataclass
class ReportInfo:
    """Indexed Frappe Report definition."""

    name: str
    report_type: str | None
    module: str
    app_name: str
    dir_path: str
    json_path: str = ""
    is_standard: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ReportInfo":
        return cls(**data)


@dataclass
class ModuleInfo:
    """Indexed Frappe Module container."""

    name: str
    app_name: str
    path: str
    doctypes: dict[str, DocTypeSchema] = field(default_factory=dict)
    reports: dict[str, ReportInfo] = field(default_factory=dict)


@dataclass
class AppInfo:
    """Indexed Frappe App container."""

    name: str
    version: str | None
    path: str
    modules: dict[str, ModuleInfo] = field(default_factory=dict)


@dataclass(frozen=True)
class LiveBuffer:
    """Unsaved in-memory editor document overlay."""

    path: str
    uri: str
    language_id: str
    text: str
    version: int | None = None


@dataclass
class BenchSnapshot:
    """Immutable-by-convention bench snapshot swapped atomically on updates."""

    discovery: BenchDiscovery
    apps: dict[str, AppInfo]
    doctypes: dict[str, DocTypeSchema]
    doctype_lookup: dict[str, str]
    file_index: dict[str, tuple[str, str]] = field(default_factory=dict)
    file_payloads: dict[str, dict[str, Any]] = field(default_factory=dict)
