"""Installed app metadata for the editor's selected site."""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path


_SITE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
_APP = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
_MAX_CONFIG_BYTES = 256_000


@dataclass(frozen=True)
class SiteContext:
    site: str | None
    apps: tuple[str, ...]
    source: str


def _read_bounded_json_dict(expected_parent: Path, filename: str) -> dict | None:
    """Private bounded, symlink-safe JSON reader for site config metadata.

    Callers MUST extract only strictly validated non-secret identifiers
    (`installed_apps`, `default_site`); general source reads continue to reject
    `site_config.json` and `common_site_config.json`.
    """
    config = expected_parent / filename
    try:
        if expected_parent.resolve(strict=True) != expected_parent or config.resolve(strict=True) != config:
            return None
        initial = config.lstat()
        if not stat.S_ISREG(initial.st_mode) or initial.st_size > _MAX_CONFIG_BYTES:
            return None
        fd = os.open(
            config,
            os.O_RDONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
            | getattr(os, "O_BINARY", 0),
        )
        with os.fdopen(fd, "rb") as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(initial, opened):
                return None
            raw = handle.read(_MAX_CONFIG_BYTES + 1)
        if len(raw) > _MAX_CONFIG_BYTES:
            return None
        data = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def _site_config_apps(sites: Path, site: str) -> tuple[str, ...] | None:
    data = _read_bounded_json_dict(sites / site, "site_config.json")
    names = data.get("installed_apps") if data is not None else None
    if not isinstance(names, list) or any(not isinstance(name, str) or not _APP.fullmatch(name) for name in names):
        return None
    return tuple(dict.fromkeys(names))


def read_common_default_site(sites_dir: Path) -> str | None:
    """Read validated `default_site` from `sites/common_site_config.json` (Frappe v16 `bench use`)."""
    data = _read_bounded_json_dict(sites_dir, "common_site_config.json")
    raw = data.get("default_site") if data is not None else None
    if not isinstance(raw, str):
        return None
    candidate = raw.strip()
    if not candidate or ".." in candidate or not _SITE.fullmatch(candidate):
        return None
    return candidate


def resolve_site_context(sites_dir: str | None, site: str | None, bench_apps: tuple[str, ...]) -> SiteContext:
    from .security import safe_read_text

    if not sites_dir or not site or not _SITE.fullmatch(site) or ".." in site:
        return SiteContext(None, bench_apps, "bench")
    sites = Path(sites_dir)
    configured = _site_config_apps(sites, site)
    if configured is not None:
        return SiteContext(site, configured, "site_config")
    app_list = sites / site / "apps.txt"
    try:
        if app_list.resolve(strict=True) == app_list:
            names = [line.strip() for line in safe_read_text(app_list, (sites,), max_bytes=64_000).splitlines()]
            if all(not name or name.startswith("#") or _APP.fullmatch(name) for name in names):
                return SiteContext(site, tuple(dict.fromkeys(
                    name for name in names if name and not name.startswith("#")
                )), "site_apps")
    except (OSError, ValueError):
        pass
    return SiteContext(site, bench_apps, "bench")
