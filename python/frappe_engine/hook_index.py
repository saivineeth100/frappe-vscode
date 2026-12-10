"""File contributions and reverse dependencies for traced hooks."""

from __future__ import annotations

from dataclasses import dataclass

from .index import SnapshotMap
from .models import HookRegistrationUsage, TracedHookCallSite


@dataclass(frozen=True)
class FileHooks:
    app: str
    module: str
    app_kind: str
    direct: tuple
    usages: tuple
    definitions: dict
    candidates: dict

    @classmethod
    def from_payload(cls, path, app, app_kind, payload):
        module = payload.get("mod") or app
        direct = tuple(
            TracedHookCallSite(
                hook_name=item["h"], app_name=app, app_kind=app_kind, module=module,
                symbol=item.get("sym"), file_path=path, line=item.get("l", 1), col=item.get("c", 0),
                access_kind=item.get("k", "direct"), doctypes=tuple(item.get("dts", ())),
                default_raw=item.get("def"), inferred_type=item.get("typ"),
                app_name_arg=item.get("app"), call_expr=item.get("expr", ""),
            )
            for item in ({"h": entry} if isinstance(entry, str) else entry for entry in payload.get("hooks", ()))
            if item.get("h")
        )
        usages = tuple(
            HookRegistrationUsage(item["h"], app, app_kind, path, item.get("l", 1),
                                  tuple(item.get("dts", ())), tuple(item.get("t", ())))
            for item in payload.get("hook_usages", ()) if item.get("h")
        )
        definitions = {f"{module}.{item['q']}": (item["i"], item["p"])
                       for item in payload.get("hook_wrappers", ())}
        candidates = {}
        for call in payload.get("wrapper_candidates", ()):
            candidates.setdefault(call["callee"], []).append(call)
        return cls(app, module, app_kind, direct, usages, definitions, candidates)

    def resolve(self, path, definitions):
        sites = list(self.direct)
        seen = {(site.hook_name, site.line, site.col) for site in sites}
        for callee, calls in self.candidates.items():
            sources = definitions.get(callee)
            if not sources:
                continue
            index, parameter = sources[max(sources)]
            for call in calls:
                args = call["pos"]
                value = call["kw"].get(parameter) or (args[index] if index < len(args) else None)
                if not value or not value.strip():
                    continue
                key = (value.strip(), call["line"], call["col"])
                if key in seen:
                    continue
                seen.add(key)
                sites.append(TracedHookCallSite(
                    hook_name=key[0], app_name=self.app, app_kind=self.app_kind,
                    module=self.module, symbol=call["symbol"], file_path=path, line=key[1], col=key[2],
                    access_kind="wrapper", call_expr=call["expr"],
                ))
        return tuple(sites)


@dataclass(frozen=True)
class HookTraceIndex:
    files: SnapshotMap
    wrappers: SnapshotMap
    callers: SnapshotMap
    sites_by_path: SnapshotMap
    sites_by_name: SnapshotMap
    usages_by_name: SnapshotMap
    names_by_doctype: SnapshotMap
    doctypes_by_name: SnapshotMap
    traces: SnapshotMap
    changed_names: frozenset[str] = frozenset()

    @classmethod
    def empty(cls):
        return cls(*(SnapshotMap() for _ in range(9)))

    def apply(self, updates, ranks, doctype_lookup, changed_doctypes, assemble, *, empty_doctypes_changed=False):
        files, definitions, callers = self.files.copy(), self.wrappers.copy(), self.callers.copy()
        sites_by_path, sites = self.sites_by_path.copy(), self.sites_by_name.copy()
        usages, names_by_doctype = self.usages_by_name.copy(), self.names_by_doctype.copy()
        doctypes_by_name, traces = self.doctypes_by_name.copy(), self.traces.copy()

        def update_buckets(index, path, old, new, changes):
            for key in old.keys() | new.keys():
                if old.get(key) == new.get(key):
                    continue
                if key not in changes:
                    changes[key] = dict(index.get(key, {}))
                bucket = changes[key]
                if key in new:
                    bucket[path] = new[key]
                else:
                    bucket.pop(path, None)

        def publish(index, changes):
            for key, bucket in changes.items():
                if bucket:
                    index[key] = bucket
                else:
                    index.pop(key, None)

        definition_delta, caller_delta, usage_delta = {}, {}, {}
        affected_paths = set(updates)
        for path, entry in updates.items():
            old = files.pop(path, None)
            if entry is not None:
                files[path] = entry
            update_buckets(definitions, path, old.definitions if old else {}, entry.definitions if entry else {}, definition_delta)
            update_buckets(callers, path, old.candidates if old else {}, entry.candidates if entry else {}, caller_delta)
            old_usages = {usage.hook_name: usage for usage in old.usages} if old else {}
            new_usages = {usage.hook_name: usage for usage in entry.usages} if entry else {}
            update_buckets(usages, path, old_usages, new_usages, usage_delta)

        publish(definitions, definition_delta)
        publish(callers, caller_delta)
        publish(usages, usage_delta)
        for callee in definition_delta:
            affected_paths.update(self.callers.get(callee, {}))
            affected_paths.update(callers.get(callee, {}))

        site_delta = {}
        for path in affected_paths:
            old = sites_by_path.pop(path, ())
            entry = files.get(path)
            new = entry.resolve(path, definitions) if entry else ()
            if new:
                sites_by_path[path] = new

            def group(records):
                by_name = {}
                for site in records:
                    by_name.setdefault(site.hook_name, []).append(site)
                return by_name

            update_buckets(sites, path, group(old), group(new), site_delta)
        publish(sites, site_delta)
        affected_names = set(site_delta) | usage_delta.keys()
        for name in changed_doctypes:
            affected_names.update(names_by_doctype.get(name, ()))
        if empty_doctypes_changed:
            for names in names_by_doctype.values():
                affected_names.update(names)

        changed_names = set()
        for name in affected_names:
            calls = [(ranks[site.app_name], site) for entries in sites.get(name, {}).values() for site in entries]
            registrations = [(ranks[usage.app_name], usage) for usage in usages.get(name, {}).values()]
            info = assemble(calls, {name: registrations}, doctype_lookup=doctype_lookup).get(name)
            old_info = traces.get(name)
            if info != old_info:
                changed_names.add(name)
                if info is None:
                    traces.pop(name)
                else:
                    traces[name] = info

            old_doctypes = doctypes_by_name.pop(name, frozenset())
            referenced = frozenset(dt.strip().lower() for _, entry in calls + registrations for dt in entry.doctypes)
            if referenced:
                doctypes_by_name[name] = referenced
            for doctype in old_doctypes | referenced:
                names = names_by_doctype.get(doctype, frozenset())
                names = names | {name} if doctype in referenced else names - {name}
                if names:
                    names_by_doctype[doctype] = names
                else:
                    names_by_doctype.pop(doctype, None)

        return HookTraceIndex(files, definitions, callers, sites_by_path, sites, usages,
                              names_by_doctype, doctypes_by_name, traces, frozenset(changed_names))
