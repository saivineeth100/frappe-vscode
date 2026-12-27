"""Bidirectional version-aware registry resolver and immutable VersionedRegistry view."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from types import MappingProxyType
from typing import Any

from .constants import BASELINE_BUILTIN_TABLES, DEFAULT_REGISTRY_FLAGS, KWARG_COMPLETION_META
from .hooks import DOC_EVENT_CATALOG, HOOK_SPEC_LIST, SCHEDULER_EVENT_CATALOG
from .js_apis import JS_LIFECYCLE_EVENT_SPECS, JS_METHOD_SPECS
from .py_client_perms import PY_CLIENT_PERMS_METHOD_SPECS
from .py_core import PY_CORE_METHOD_SPECS
from .py_db import PY_DB_METHOD_SPECS
from .py_doc import DOC_METHOD_SPECS
from .py_runtime_utils import PY_RUNTIME_UTILS_METHOD_SPECS
from .types import (
    UNSET,
    ArgRole,
    CompletionGroup,
    DeprecationInfo,
    DocMethodPatch,
    DocMethodSpec,
    EventPatch,
    EventSpec,
    FrappeVersion,
    HookPatch,
    HookShape,
    HookSpec,
    JSMethodPatch,
    JSMethodSpec,
    JSScope,
    MethodPatch,
    MethodSpec,
    RemovalInfo,
    VersionDelta,
    parse_frappe_version,
)
from .versions import BASELINE_VERSION, VERSION_DELTAS


# ---------------------------------------------------------------------------
# Patch Application Helpers
# ---------------------------------------------------------------------------


def _merge_tuple_items(
    existing: tuple[str, ...],
    add: tuple[str, ...],
    remove: frozenset[str],
) -> tuple[str, ...]:
    items = [x for x in existing if x not in remove]
    for item in add:
        if item not in items:
            items.append(item)
    return tuple(items)


def _merge_deprecated_kwargs(
    existing: tuple[tuple[str, DeprecationInfo], ...],
    add: tuple[tuple[str, DeprecationInfo], ...],
    remove: frozenset[str],
) -> tuple[tuple[str, DeprecationInfo], ...]:
    mapping = {k: v for k, v in existing if k not in remove}
    for k, v in add:
        mapping[k] = v
    return tuple(mapping.items())


def _apply_method_patch(spec: MethodSpec, patch: MethodPatch) -> MethodSpec:
    if patch.args_replace is not None:
        new_args = patch.args_replace
    else:
        filtered = [
            a
            for a in spec.args
            if a.role not in patch.args_remove_roles
            and not (patch.args_remove_kwargs and any(kw in patch.args_remove_kwargs for kw in a.kwargs))
        ]
        new_args = tuple(filtered) + patch.args_add

    new_kwargs = _merge_tuple_items(spec.kwargs, patch.kwargs_add, patch.kwargs_remove)
    new_fw_kwargs = (spec.framework_kwargs - patch.framework_kwargs_remove) | patch.framework_kwargs_add
    new_dep_kwargs = _merge_deprecated_kwargs(
        spec.deprecated_kwargs, patch.deprecated_kwargs_add, patch.deprecated_kwargs_remove
    )

    updates: dict[str, Any] = {
        "args": new_args,
        "kwargs": new_kwargs,
        "framework_kwargs": new_fw_kwargs,
        "deprecated_kwargs": new_dep_kwargs,
    }
    for field_name in (
        "returns_doc",
        "allows_dict_doc",
        "n_plus_one_in_loop",
        "require_whitelist",
        "is_commit",
        "completion_group",
        "summary",
        "overloads",
        "signature",
        "return_type",
        "source_ref",
        "deprecation",
        "since",
        "track_call_sites",
    ):
        val = getattr(patch, field_name)
        if val is not UNSET:
            updates[field_name] = val
    return replace(spec, **updates)


def _apply_doc_method_patch(spec: DocMethodSpec, patch: DocMethodPatch) -> DocMethodSpec:
    if patch.args_replace is not None:
        new_args = patch.args_replace
    else:
        filtered = [a for a in spec.args if a.role not in patch.args_remove_roles]
        new_args = tuple(filtered) + patch.args_add

    new_kwargs = _merge_tuple_items(spec.kwargs, patch.kwargs_add, patch.kwargs_remove)
    new_dep_kwargs = _merge_deprecated_kwargs(
        spec.deprecated_kwargs, patch.deprecated_kwargs_add, patch.deprecated_kwargs_remove
    )

    updates: dict[str, Any] = {
        "args": new_args,
        "kwargs": new_kwargs,
        "deprecated_kwargs": new_dep_kwargs,
    }
    for field_name in (
        "returns_doc",
        "returns_child_doc",
        "summary",
        "signature",
        "return_type",
        "deprecation",
        "since",
    ):
        val = getattr(patch, field_name)
        if val is not UNSET:
            updates[field_name] = val
    return replace(spec, **updates)


def _apply_js_method_patch(spec: JSMethodSpec, patch: JSMethodPatch) -> JSMethodSpec:
    if patch.args_replace is not None:
        new_args = patch.args_replace
    else:
        filtered = [a for a in spec.args if a.role not in patch.args_remove_roles]
        new_args = tuple(filtered) + patch.args_add

    updates: dict[str, Any] = {"args": new_args}
    for field_name in (
        "scope",
        "doctype_from_enclosing_form",
        "doctype_from_dict_prop",
        "supports_cdt_arg",
        "require_whitelist",
        "summary",
        "overloads",
        "signature",
        "deprecation",
        "since",
        "track_call_sites",
    ):
        val = getattr(patch, field_name)
        if val is not UNSET:
            updates[field_name] = val
    return replace(spec, **updates)


def _apply_hook_patch(spec: HookSpec, patch: HookPatch) -> HookSpec:
    updates: dict[str, Any] = {}
    for field_name in ("shape", "description", "tracked_by_evaluator", "snippet", "since", "deprecation"):
        val = getattr(patch, field_name)
        if val is not UNSET:
            updates[field_name] = val
    return replace(spec, **updates)


def _apply_event_patch(spec: EventSpec, patch: EventPatch) -> EventSpec:
    updates: dict[str, Any] = {}
    for field_name in ("description", "is_controller_lifecycle", "since", "deprecation"):
        val = getattr(patch, field_name)
        if val is not UNSET:
            updates[field_name] = val
    return replace(spec, **updates)


# ---------------------------------------------------------------------------
# Resolved Immutable Registry View
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VersionedRegistry:
    """Resolved, immutable Frappe API & hooks registry for a target Frappe version."""

    requested_version: str | None
    resolved_major: int
    baseline_major: int
    clamped: bool
    supported_majors: tuple[int, ...]

    # Active specs
    py_methods: Mapping[str, MethodSpec]
    doc_methods: Mapping[str, DocMethodSpec]
    js_methods: Mapping[str, JSMethodSpec]
    hooks: Mapping[str, HookSpec]
    doc_events: Mapping[str, EventSpec]
    scheduler_events: Mapping[str, EventSpec]
    js_lifecycle_hooks: Mapping[str, EventSpec]
    kwarg_completion_meta: Mapping[str, dict[str, Any]]
    flags: Mapping[str, Any]

    # Tombstones for version-mismatch diagnostics
    removed_py_methods: Mapping[str, RemovalInfo]
    removed_doc_methods: Mapping[str, RemovalInfo]
    removed_js_methods: Mapping[str, RemovalInfo]
    removed_hooks: Mapping[str, RemovalInfo]
    removed_doc_events: Mapping[str, RemovalInfo]
    removed_scheduler_events: Mapping[str, RemovalInfo]
    removed_js_lifecycle_hooks: Mapping[str, RemovalInfo]

    # Derived Python sets (single source of truth; never hand-maintained)
    tracked_frappe_calls: frozenset[str]
    doctype_taking_calls: frozenset[str]
    single_doctype_calls: frozenset[str]
    doc_returning_calls: frozenset[str]
    callable_taking_calls: frozenset[str]
    field_taking_calls: frozenset[str]
    orm_completion_calls: frozenset[str]
    doctype_completion_calls: frozenset[str]

    # Derived hook & event sets
    known_hook_names: frozenset[str]
    tracked_hook_names: frozenset[str]
    hook_doctype_map_keys: frozenset[str]
    hook_asset_map_keys: frozenset[str]
    hook_callable_target_keys: frozenset[str]
    doc_event_names: frozenset[str]
    lifecycle_method_names: frozenset[str]
    scheduler_event_names: frozenset[str]
    js_lifecycle_hook_names: frozenset[str]

    # Derived JS sets
    js_frm_field_callees: frozenset[str]
    js_doctype_callees: frozenset[str]
    js_callable_callees: frozenset[str]
    js_tracked_calls: frozenset[str]

    # Core internal non-DocType tables (versioned via VersionDelta)
    builtin_tables: frozenset[str] = frozenset()

    @property
    def version_qualified(self) -> bool:
        """Return True when the requested Frappe version resolved directly without clamping.

        Diagnostic version-specific rules check ``version_qualified`` so unknown
        or clamped versions withhold speculative version-mismatch findings while
        editor completion continues using the nearest supported registry.
        """
        return self.requested_version is not None and not self.clamped

    @property
    def semantic_digest(self) -> str:
        """Return a deterministic domain-separated SHA-256 digest of this resolved registry."""
        from ..models import DOMAIN_CONTEXT, domain_digest_structured

        return domain_digest_structured(
            DOMAIN_CONTEXT,
            {
                "resolved_major": self.resolved_major,
                "baseline_major": self.baseline_major,
                "clamped": self.clamped,
                "version_qualified": self.version_qualified,
                "py_methods": sorted(self.py_methods.keys()),
                "doc_methods": sorted(self.doc_methods.keys()),
                "js_methods": sorted(self.js_methods.keys()),
                "hooks": sorted(self.hooks.keys()),
                "doc_events": sorted(self.doc_events.keys()),
                "scheduler_events": sorted(self.scheduler_events.keys()),
                "removed_py_methods": sorted(self.removed_py_methods.keys()),
                "removed_hooks": sorted(self.removed_hooks.keys()),
                "removed_doc_events": sorted(self.removed_doc_events.keys()),
                "builtin_tables": sorted(self.builtin_tables),
            },
        )

    def inventory_summary(self) -> dict[str, int]:
        """Return counts of active specifications across the authoritative F021 inventory."""
        return {
            "py_methods": len(self.py_methods),
            "doc_methods": len(self.doc_methods),
            "js_methods": len(self.js_methods),
            "hooks": len(self.hooks),
            "doc_events": len(self.doc_events),
            "scheduler_events": len(self.scheduler_events),
            "js_lifecycle_hooks": len(self.js_lifecycle_hooks),
        }

    @property
    def py_method_aliases(self):
        return MappingProxyType({n: s.alias_of for n, s in self.py_methods.items() if s.alias_of})

    @property
    def js_method_aliases(self):
        return MappingProxyType({n: s.alias_of for n, s in self.js_methods.items() if s.alias_of})

    def get_py_method(self, name: str) -> MethodSpec | None:
        return self.py_methods.get(name)

    def get_doc_method(self, name: str) -> DocMethodSpec | None:
        return self.doc_methods.get(name)

    def get_js_method(self, name: str) -> JSMethodSpec | None:
        return self.js_methods.get(name)

    def get_hook(self, name: str) -> HookSpec | None:
        return self.hooks.get(name)

    def get_removed_py_method(self, name: str) -> RemovalInfo | None:
        return self.removed_py_methods.get(name)

    def get_removed_js_method(self, name: str) -> RemovalInfo | None:
        return self.removed_js_methods.get(name)

    def get_removed_hook(self, name: str) -> RemovalInfo | None:
        return self.removed_hooks.get(name)


def _rewrite_alias_signature(canonical: str, alias: str, signature: str) -> str:
    if signature.startswith("def "):
        canonical, alias = canonical.split(".")[-1], alias.split(".")[-1]
    return signature.replace(canonical + "(", alias + "(", 1)


def _alias(spec, name):
    updates = dict(name=name, alias_of=spec.name, aliases=(),
                   signature=_rewrite_alias_signature(spec.name, name, spec.signature))
    if hasattr(spec, "overloads"):
        updates["overloads"] = tuple(_rewrite_alias_signature(spec.name, name, sig)
                                     for sig in spec.overloads)
    if spec.deprecation and spec.deprecation.replaced_by == name:
        updates["deprecation"] = None
    return replace(spec, **updates)


def _unlink(active, name):
    old = active.pop(name, None)
    owner = getattr(old, "alias_of", None)
    if owner in active:
        spec = active[owner]
        active[owner] = replace(spec, aliases=tuple(a for a in spec.aliases if a != name))
    # Removing only the canonical name keeps surviving names independent.
    for alias in getattr(old, "aliases", ()):
        active[alias] = replace(active[alias], alias_of=None)


def _register(active, removed, spec):
    _unlink(active, spec.name)
    active[spec.name] = spec
    removed.pop(spec.name, None)
    for name in getattr(spec, "aliases", ()):
        if name in active:
            raise ValueError(f"Duplicate registry alias {name}")
        active[name] = _alias(spec, name)
        removed.pop(name, None)


def _expand(specs):
    active = {}
    for spec in specs:
        if spec.name in active:
            raise ValueError(f"Duplicate registry method {spec.name}")
        _register(active, {}, spec)
    return active


def _baseline_state() -> dict[str, Any]:
    py_list: tuple[MethodSpec, ...] = (
        *PY_DB_METHOD_SPECS,
        *PY_CORE_METHOD_SPECS,
        *PY_CLIENT_PERMS_METHOD_SPECS,
        *PY_RUNTIME_UTILS_METHOD_SPECS,
    )
    return {
        "py_methods": _expand(py_list),
        "doc_methods": _expand(DOC_METHOD_SPECS),
        "js_methods": _expand(JS_METHOD_SPECS),
        "hooks": {s.name: s for s in HOOK_SPEC_LIST},
        "doc_events": {s.name: s for s in DOC_EVENT_CATALOG},
        "scheduler_events": {s.name: s for s in SCHEDULER_EVENT_CATALOG},
        "js_lifecycle_hooks": {s.name: s for s in JS_LIFECYCLE_EVENT_SPECS},
        "kwarg_completion_meta": {k: dict(v) for k, v in KWARG_COMPLETION_META.items()},
        "flags": dict(DEFAULT_REGISTRY_FLAGS),
        "builtin_tables": set(BASELINE_BUILTIN_TABLES),
        "removed_py_methods": {},
        "removed_doc_methods": {},
        "removed_js_methods": {},
        "removed_hooks": {},
        "removed_doc_events": {},
        "removed_scheduler_events": {},
        "removed_js_lifecycle_hooks": {},
    }


def _apply_delta_to_state(state: dict[str, Any], delta: VersionDelta) -> None:
    def _apply_bucket(
        active_key: str,
        removed_key: str,
        adds: tuple[Any, ...],
        removes: dict[str, RemovalInfo],
        modifies: dict[str, Any],
        patch_fn: Any,
    ) -> None:
        active = state[active_key]
        removed = state[removed_key]
        for spec in adds:
            _register(active, removed, spec)
        for name, info in removes.items():
            _unlink(active, name)
            removed[name] = info
        # Merge shared changes first, then overlay explicit per-name changes.
        for name in sorted(modifies, key=lambda n: bool(getattr(active.get(n), "alias_of", None))):
            if name not in active:
                continue
            patch = modifies[name]
            spec = active[name] = patch_fn(active[name], patch)
            if not hasattr(spec, "aliases") or spec.alias_of:
                continue
            aliases = _merge_tuple_items(spec.aliases, patch.aliases_add, patch.aliases_remove)
            for alias in set(spec.aliases) - set(aliases):
                active.pop(alias)
            active[name] = replace(spec, aliases=aliases)
            for alias in aliases:
                if alias not in spec.aliases:
                    if alias in active:
                        raise ValueError(f"Duplicate registry alias {alias}")
                    active[alias] = _alias(spec, alias)
                    removed.pop(alias, None)
                elif patch.propagate_to_aliases:
                    inherited = patch
                    if getattr(patch.deprecation, "replaced_by", None) == alias:
                        inherited = replace(inherited, deprecation=None)
                    if patch.signature is not UNSET:
                        inherited = replace(inherited, signature=_rewrite_alias_signature(name, alias, patch.signature))
                    if getattr(patch, "overloads", UNSET) is not UNSET:
                        inherited = replace(inherited, overloads=tuple(_rewrite_alias_signature(name, alias, sig)
                                                                       for sig in patch.overloads))
                    active[alias] = patch_fn(active[alias], inherited)

    _apply_bucket(
        "py_methods",
        "removed_py_methods",
        delta.py_methods_add,
        delta.py_methods_remove,
        delta.py_methods_modify,
        _apply_method_patch,
    )
    _apply_bucket(
        "doc_methods",
        "removed_doc_methods",
        delta.doc_methods_add,
        delta.doc_methods_remove,
        delta.doc_methods_modify,
        _apply_doc_method_patch,
    )
    _apply_bucket(
        "js_methods",
        "removed_js_methods",
        delta.js_methods_add,
        delta.js_methods_remove,
        delta.js_methods_modify,
        _apply_js_method_patch,
    )
    _apply_bucket(
        "hooks",
        "removed_hooks",
        delta.hooks_add,
        delta.hooks_remove,
        delta.hooks_modify,
        _apply_hook_patch,
    )
    _apply_bucket(
        "doc_events",
        "removed_doc_events",
        delta.doc_events_add,
        delta.doc_events_remove,
        delta.doc_events_modify,
        _apply_event_patch,
    )
    _apply_bucket(
        "scheduler_events",
        "removed_scheduler_events",
        delta.scheduler_events_add,
        delta.scheduler_events_remove,
        delta.scheduler_events_modify,
        _apply_event_patch,
    )
    _apply_bucket(
        "js_lifecycle_hooks",
        "removed_js_lifecycle_hooks",
        delta.js_hooks_add,
        delta.js_hooks_remove,
        delta.js_hooks_modify,
        _apply_event_patch,
    )

    for kw in delta.kwargs_meta_remove:
        state["kwarg_completion_meta"].pop(kw, None)
    for kw, meta in delta.kwargs_meta_add.items():
        state["kwarg_completion_meta"][kw] = dict(meta)

    state["flags"].update(delta.flags)
    state["builtin_tables"].update(delta.builtin_tables_add)
    state["builtin_tables"].difference_update(delta.builtin_tables_remove)


def _find_delta_path(
    start_major: int,
    target_major: int,
    deltas: Sequence[VersionDelta],
) -> tuple[list[VersionDelta], int, bool, tuple[int, ...]]:
    """Find shortest directional delta chain from *start_major* toward *target_major*.

    Returns ``(path, resolved_major, clamped, supported_majors)``.
    """
    adj: dict[int, list[VersionDelta]] = {}
    for d in deltas:
        adj.setdefault(d.from_version, []).append(d)

    # BFS from baseline to discover all reachable versions and shortest paths
    paths: dict[int, list[VersionDelta]] = {start_major: []}
    queue: deque[int] = deque([start_major])
    while queue:
        cur = queue.popleft()
        for d in adj.get(cur, ()):
            if d.to_version not in paths:
                paths[d.to_version] = [*paths[cur], d]
                queue.append(d.to_version)

    supported = tuple(sorted(paths.keys()))
    if target_major in paths:
        return paths[target_major], target_major, False, supported

    # Clamp to nearest supported boundary
    if target_major < supported[0]:
        resolved = supported[0]
    elif target_major > supported[-1]:
        resolved = supported[-1]
    else:
        # Pick closest supported major <= target_major if there's a gap
        lower = [v for v in supported if v <= target_major]
        resolved = lower[-1] if lower else supported[0]
    return paths[resolved], resolved, True, supported


def _freeze_state(
    state: dict[str, Any],
    *,
    requested_version: str | None,
    resolved_major: int,
    baseline_major: int,
    clamped: bool,
    supported_majors: tuple[int, ...],
) -> VersionedRegistry:
    py_methods: dict[str, MethodSpec] = state["py_methods"]
    doc_methods: dict[str, DocMethodSpec] = state["doc_methods"]
    js_methods: dict[str, JSMethodSpec] = state["js_methods"]
    hooks: dict[str, HookSpec] = state["hooks"]
    doc_events: dict[str, EventSpec] = state["doc_events"]
    scheduler_events: dict[str, EventSpec] = state["scheduler_events"]
    js_lifecycle_hooks: dict[str, EventSpec] = state["js_lifecycle_hooks"]

    tracked_frappe_calls = frozenset(
        name for name, spec in py_methods.items() if spec.track_call_sites
    )
    doctype_taking_calls = frozenset(
        name for name, spec in py_methods.items() if spec.has_doctype_role()
    )
    single_doctype_calls = frozenset(
        name for name, spec in py_methods.items() if spec.is_single_doctype_only()
    )
    doc_returning_calls = frozenset(
        name for name, spec in py_methods.items() if spec.returns_doc
    )
    callable_taking_calls = frozenset(
        name for name, spec in py_methods.items() if spec.has_role(ArgRole.CALLABLE)
    )
    field_taking_calls = frozenset(
        name
        for name, spec in py_methods.items()
        if spec.has_role(ArgRole.FIELD)
        or spec.has_role(ArgRole.FIELDS)
        or spec.has_role(ArgRole.FIELD_VALUE_MAP)
        or spec.has_role(ArgRole.TABLE_FIELD)
    )
    orm_completion_calls = frozenset(
        name for name, spec in py_methods.items() if spec.completion_group == CompletionGroup.ORM
    )
    doctype_completion_calls = frozenset(
        name
        for name, spec in py_methods.items()
        if spec.completion_group == CompletionGroup.DOCTYPE
    )

    known_hook_names = frozenset(hooks.keys())
    tracked_hook_names = frozenset(
        name for name, spec in hooks.items() if spec.tracked_by_evaluator
    )
    hook_doctype_map_keys = frozenset(
        name
        for name, spec in hooks.items()
        if spec.shape
        in (
            HookShape.DOC_EVENTS,
            HookShape.DOCTYPE_CLASS_MAP,
            HookShape.DOCTYPE_CALLABLE_MAP,
            HookShape.DOCTYPE_ASSET_MAP,
        )
    )
    hook_asset_map_keys = frozenset(
        name for name, spec in hooks.items() if spec.shape == HookShape.DOCTYPE_ASSET_MAP
    )
    hook_callable_target_keys = frozenset(
        name for name, spec in hooks.items() if spec.shape == HookShape.CALLABLE
    )

    doc_event_names = frozenset(doc_events.keys())
    lifecycle_method_names = frozenset(
        name for name, ev in doc_events.items() if ev.is_controller_lifecycle
    )
    scheduler_event_names = frozenset(scheduler_events.keys())
    js_lifecycle_hook_names = frozenset(js_lifecycle_hooks.keys())

    js_frm_field_callees = frozenset(
        name
        for name, spec in js_methods.items()
        if spec.scope == JSScope.FRM
        and (
            spec.has_role(ArgRole.FIELD)
            or spec.has_role(ArgRole.FIELDS)
            or spec.has_role(ArgRole.TABLE_FIELD)
            or spec.has_role(ArgRole.FIELD_VALUE_MAP)
        )
    )
    js_doctype_callees = frozenset(
        name for name, spec in js_methods.items() if spec.has_doctype_role()
    )
    js_callable_callees = frozenset(
        name for name, spec in js_methods.items() if spec.has_role(ArgRole.CALLABLE)
    )
    js_tracked_calls = frozenset(
        name for name, spec in js_methods.items() if spec.track_call_sites
    )

    return VersionedRegistry(
        requested_version=requested_version,
        resolved_major=resolved_major,
        baseline_major=baseline_major,
        clamped=clamped,
        supported_majors=supported_majors,
        py_methods=MappingProxyType(py_methods),
        doc_methods=MappingProxyType(doc_methods),
        js_methods=MappingProxyType(js_methods),
        hooks=MappingProxyType(hooks),
        doc_events=MappingProxyType(doc_events),
        scheduler_events=MappingProxyType(scheduler_events),
        js_lifecycle_hooks=MappingProxyType(js_lifecycle_hooks),
        kwarg_completion_meta=MappingProxyType(state["kwarg_completion_meta"]),
        flags=MappingProxyType(state["flags"]),
        removed_py_methods=MappingProxyType(state["removed_py_methods"]),
        removed_doc_methods=MappingProxyType(state["removed_doc_methods"]),
        removed_js_methods=MappingProxyType(state["removed_js_methods"]),
        removed_hooks=MappingProxyType(state["removed_hooks"]),
        removed_doc_events=MappingProxyType(state["removed_doc_events"]),
        removed_scheduler_events=MappingProxyType(state["removed_scheduler_events"]),
        removed_js_lifecycle_hooks=MappingProxyType(state["removed_js_lifecycle_hooks"]),
        tracked_frappe_calls=tracked_frappe_calls,
        doctype_taking_calls=doctype_taking_calls,
        single_doctype_calls=single_doctype_calls,
        doc_returning_calls=doc_returning_calls,
        callable_taking_calls=callable_taking_calls,
        field_taking_calls=field_taking_calls,
        orm_completion_calls=orm_completion_calls,
        doctype_completion_calls=doctype_completion_calls,
        known_hook_names=known_hook_names,
        tracked_hook_names=tracked_hook_names,
        hook_doctype_map_keys=hook_doctype_map_keys,
        hook_asset_map_keys=hook_asset_map_keys,
        hook_callable_target_keys=hook_callable_target_keys,
        doc_event_names=doc_event_names,
        lifecycle_method_names=lifecycle_method_names,
        scheduler_event_names=scheduler_event_names,
        js_lifecycle_hook_names=js_lifecycle_hook_names,
        js_frm_field_callees=js_frm_field_callees,
        js_doctype_callees=js_doctype_callees,
        js_callable_callees=js_callable_callees,
        js_tracked_calls=js_tracked_calls,
        builtin_tables=frozenset(state["builtin_tables"]),
    )


def build_registry(
    version: str | int | tuple[int, ...] | FrappeVersion | None = None,
    *,
    deltas: Sequence[VersionDelta] | None = None,
    baseline_version: int = BASELINE_VERSION,
) -> VersionedRegistry:
    """Build a :class:`VersionedRegistry` for *version* using *deltas* (defaults to ``VERSION_DELTAS``)."""
    active_deltas = VERSION_DELTAS if deltas is None else tuple(deltas)
    parsed = parse_frappe_version(version)
    requested_str = str(parsed) if parsed is not None else (str(version) if isinstance(version, str) and version.strip() else None)

    if parsed is None:
        target_major = baseline_version
    elif parsed.is_develop:
        _, _, _, supported = _find_delta_path(baseline_version, baseline_version, active_deltas)
        target_major = supported[-1]
    else:
        target_major = parsed.major

    path, resolved_major, clamped, supported = _find_delta_path(
        baseline_version, target_major, active_deltas
    )
    state = _baseline_state()
    for delta in path:
        _apply_delta_to_state(state, delta)

    return _freeze_state(
        state,
        requested_version=requested_str,
        resolved_major=resolved_major,
        baseline_major=baseline_version,
        clamped=clamped,
        supported_majors=supported,
    )


@lru_cache(maxsize=32)
def _cached_registry(normalized_key: str | None) -> VersionedRegistry:
    return build_registry(normalized_key)


def get_registry(
    version: str | int | tuple[int, ...] | FrappeVersion | None = None,
) -> VersionedRegistry:
    """Return a cached :class:`VersionedRegistry` for *version* (defaults to v16 baseline)."""
    parsed = parse_frappe_version(version)
    if parsed is None:
        return _cached_registry(None)
    if parsed.is_develop:
        return _cached_registry("develop")
    return _cached_registry(str(parsed.major))
