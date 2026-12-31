"""Automated documentation parity, link, anchor, and registry audit (Plan 10 Task 10.1)."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

AUTHORITATIVE_FILES: tuple[str, ...] = (
    "README.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "SUPPORT.md",
    "AGENTS.md",
    ".devcontainer/README.md",
    "docs/index.md",
    "docs/getting-started.md",
    "docs/features.md",
    "docs/reference.md",
    "docs/troubleshooting.md",
    "docs/bench-and-sites.md",
    "docs/editor-intelligence.md",
    "docs/snippets-and-scaffolding.md",
    "docs/templates.md",
    "docs/explorer-and-doctype-inspector.md",
    "docs/testing-debugging-and-logs.md",
    "docs/live-site-workbench.md",
    "docs/ai.md",
    "docs/ci-validation.md",
    "docs/diagnostics/README.md",
    "docs/diagnostics/configuration.md",
    "docs/diagnostics/quick-actions.md",
    "developer-docs/README.md",
    "developer-docs/architecture.md",
    "developer-docs/protocols.md",
    "developer-docs/source-index.md",
    "developer-docs/security.md",
    "developer-docs/bench-and-explorer.md",
    "developer-docs/editor-intelligence.md",
    "developer-docs/snippets-and-scaffolding.md",
    "developer-docs/templates.md",
    "developer-docs/testing-debugging-and-logs.md",
    "developer-docs/live-site-workbench.md",
    "developer-docs/ai.md",
    "developer-docs/ci-validation.md",
    "developer-docs/diagnostics/README.md",
    "developer-docs/diagnostics/architecture.md",
    "developer-docs/diagnostics/configuration.md",
    "developer-docs/diagnostics/validation.md",
    "developer-docs/diagnostics/quick-actions.md",
    "developer-docs/diagnostics/testing.md",
    "developer-docs/environment.md",
    "developer-docs/dev.md",
    "developer-docs/registry.md",
    "developer-docs/registry-maintenance.md",
    "developer-docs/verification-and-release.md",
    "developer-docs/release-procedure.md",
    "developer-docs/publish.md",
    "skills/frappe-workspace.instructions.md",
)

ALLOWED_FRAPPE_ENV_VARS: frozenset[str] = frozenset(
    {
        "FRAPPE_BRANCH",
        "FRAPPE_VERSION",
        "FRAPPE_DEV_VENV",
        "FRAPPE_E2E_BENCH",
        "FRAPPE_E2E_SITE",
        "FRAPPE_E2E_GREP",
        "FRAPPE_E2E_VSIX",
        "FRAPPE_E2E_MODE",
    }
)

_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
_HTML_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']')
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def gfm_slugify(heading: str) -> str:
    """Compute GitHub-Flavored Markdown heading slug."""
    h = heading.strip().lower()
    h = re.sub(r"`([^`]*)`", r"\1", h)
    h = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", h)
    h = re.sub(r"[^\w\s-]", "", h)
    return h.replace(" ", "-")


def extract_anchors(path: pathlib.Path) -> set[str]:
    """Return all heading slugs and explicit HTML anchors defined in *path*."""
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    in_fence = False
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in _HTML_ANCHOR_RE.finditer(line):
            anchors.add(match.group(1))
        heading_match = _HEADING_RE.match(line)
        if heading_match:
            base = gfm_slugify(heading_match.group(2))
            if base in counts:
                counts[base] += 1
                anchors.add(f"{base}-{counts[base]}")
            else:
                counts[base] = 0
                anchors.add(base)
    return anchors


def collect_markdown_files(repo_root: pathlib.Path) -> list[pathlib.Path]:
    """Collect active markdown files checked for relative links and heading anchors."""
    roots = [
        repo_root / name
        for name in (
            "README.md",
            "CHANGELOG.md",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "SUPPORT.md",
            "AGENTS.md",
            ".devcontainer/README.md",
        )
        if (repo_root / name).is_file()
    ]
    for sub in ("docs", "developer-docs", "skills"):
        sub_dir = repo_root / sub
        if sub_dir.is_dir():
            roots.extend(sorted(sub_dir.rglob("*.md")))
    return roots


def collect_registered_lsp_routes(repo_root: pathlib.Path) -> set[str]:
    """Return all registered custom ``frappe/*`` LSP feature routes in Python server modules."""
    routes: set[str] = set()
    candidates = [repo_root / "python" / "lsp_server.py"]
    lsp_pkg = repo_root / "python" / "frappe_lsp"
    if lsp_pkg.is_dir():
        candidates.extend(sorted(lsp_pkg.glob("*.py")))
    for path in candidates:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in re.finditer(r'\.feature\(\s*["\'](frappe/[A-Za-z0-9_/-]+)["\']', text):
            routes.add(match.group(1))
    return routes


def collect_emitted_lsp_notifications(repo_root: pathlib.Path) -> set[str]:
    """Return all server-to-client ``frappe/*`` LSP notifications emitted by Python server modules."""
    notifications: set[str] = set()
    candidates = [
        repo_root / "python" / "lsp_server.py",
        repo_root / "python" / "frappe_vscode" / "frappe_parser.py",
    ]
    lsp_pkg = repo_root / "python" / "frappe_lsp"
    if lsp_pkg.is_dir():
        candidates.extend(sorted(lsp_pkg.glob("*.py")))
    notify_re = re.compile(
        r'protocol\.notify\s*(?:\(\s*|,\s*)["\'](frappe/[A-Za-z0-9_/-]+)["\']',
        re.DOTALL,
    )
    for path in candidates:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in notify_re.finditer(text):
            notifications.add(match.group(1))
    return notifications


def verify_links_and_anchors(repo_root: pathlib.Path) -> list[str]:
    """Verify zero broken relative links or heading anchors across active docs."""
    errors: list[str] = []
    anchor_cache: dict[pathlib.Path, set[str]] = {}

    def _anchors(target: pathlib.Path) -> set[str]:
        if target not in anchor_cache:
            anchor_cache[target] = extract_anchors(target)
        return anchor_cache[target]

    for md in collect_markdown_files(repo_root):
        rel_md = md.relative_to(repo_root).as_posix()
        in_fence = False
        for lineno, line in enumerate(
            md.read_text(encoding="utf-8", errors="ignore").splitlines(), 1
        ):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            stripped = re.sub(r"`[^`]*`", "", line)
            for match in _LINK_RE.finditer(stripped):
                raw = match.group(1).strip().split()[0]
                if raw.startswith(("http://", "https://", "mailto:", "vscode:", "command:")):
                    continue
                if raw.startswith("#"):
                    target_file = md
                    anchor: str | None = raw[1:]
                else:
                    if "#" in raw:
                        rel_part, anchor = raw.split("#", 1)
                    else:
                        rel_part, anchor = raw, None
                    target_file = (md.parent / rel_part).resolve()
                    if not target_file.exists():
                        errors.append(f"Broken relative link in {rel_md}:{lineno} -> {raw}")
                        continue
                if anchor and target_file.is_file() and target_file.suffix == ".md":
                    if anchor not in _anchors(target_file):
                        errors.append(f"Broken anchor in {rel_md}:{lineno} -> {raw}")
    return errors


def _ensure_python_paths(repo_root: pathlib.Path) -> None:
    for entry in (str(repo_root / "python"), str(repo_root / "bundled" / "libs")):
        if entry not in sys.path:
            sys.path.insert(0, entry)


def verify_docs_parity(repo_root: pathlib.Path) -> list[str]:
    """Run all Plan 10 / 10b / 10c documentation parity and integrity checks."""
    errors: list[str] = []
    repo_root = repo_root.resolve()
    _ensure_python_paths(repo_root)

    # 1. Authoritative inventory
    for rel in AUTHORITATIVE_FILES:
        if not (repo_root / rel).is_file():
            errors.append(f"Missing authoritative documentation file: {rel}")

    skill_files = sorted((repo_root / "skills").glob("*/SKILL.md"))
    if len(skill_files) != 5:
        errors.append(f"Expected 5 skills/*/SKILL.md files, found {len(skill_files)}")

    # 2. Links and anchors
    errors.extend(verify_links_and_anchors(repo_root))

    # Load corpora
    docs_corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted((repo_root / "docs").rglob("*.md"))
    )
    devdocs_corpus = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted((repo_root / "developer-docs").rglob("*.md"))
    )
    reference_doc = (repo_root / "docs" / "reference.md").read_text(encoding="utf-8", errors="ignore")
    protocols_doc = (repo_root / "developer-docs" / "protocols.md").read_text(
        encoding="utf-8", errors="ignore"
    )

    # 3. package.json contributions parity (commands, titles, duplicates, menus/when, settings & scopes, views, notebooks, tokens)
    pkg: dict[str, Any] = json.loads((repo_root / "package.json").read_text(encoding="utf-8"))
    contributes: dict[str, Any] = pkg.get("contributes", {})

    seen_cmd_ids: set[str] = set()
    for cmd in contributes.get("commands", []):
        cmd_id = str(cmd["command"])
        if cmd_id in seen_cmd_ids:
            errors.append(f"Duplicate contributed command ID in package.json: {cmd_id}")
        seen_cmd_ids.add(cmd_id)
        cat = str(cmd.get("category") or "").strip()
        raw_title = str(cmd.get("title") or "").strip()
        if raw_title.startswith("Frappe: "):
            errors.append(f"Command title should use category='Frappe' instead of prefix: {cmd_id} ({raw_title})")
        full_title = f"{cat}: {raw_title}" if cat else raw_title
        if cmd_id not in docs_corpus:
            errors.append(f"Command missing from docs/: {cmd_id}")
        if cmd_id not in devdocs_corpus:
            errors.append(f"Command missing from developer-docs/: {cmd_id}")
        if full_title and full_title not in reference_doc:
            errors.append(f"Command title mismatch or missing in docs/reference.md: {cmd_id} ({full_title})")

    # Validate contributes.menus command references and when clauses
    for menu_name, entries in (contributes.get("menus", {}) or {}).items():
        if not isinstance(entries, list):
            errors.append(f"package.json menus.{menu_name} is not a list")
            continue
        for idx, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"package.json menus.{menu_name}[{idx}] is not an object")
                continue
            menu_cmd = str(entry.get("command") or "").strip()
            if menu_cmd and menu_cmd.startswith("frappe-vscode.") and menu_cmd not in seen_cmd_ids:
                errors.append(f"package.json menus.{menu_name} references undeclared command: {menu_cmd}")
            if "when" in entry:
                when_val = entry.get("when")
                if not isinstance(when_val, str) or not when_val.strip():
                    errors.append(f"package.json menus.{menu_name}[{idx}] has empty/non-string when clause")
                elif "frappe_apps" in when_val:
                    errors.append(f"package.json menus.{menu_name}[{idx}] references retired view frappe_apps")

    for setting, schema in (contributes.get("configuration", {}).get("properties", {}) or {}).items():
        if setting not in docs_corpus:
            errors.append(f"Setting missing from docs/: {setting}")
        if setting not in devdocs_corpus:
            errors.append(f"Setting missing from developer-docs/: {setting}")
        scope = str(schema.get("scope") or "window")
        ref_match = re.search(rf"`{re.escape(setting)}`[^\n]+", reference_doc)
        if not ref_match or f"`{scope}`" not in ref_match.group(0):
            errors.append(f"Setting scope mismatch in docs/reference.md: {setting} (expected `{scope}`)")

    for container in (contributes.get("views", {}) or {}).values():
        for view in container:
            view_id = str(view["id"])
            if view_id not in docs_corpus:
                errors.append(f"View missing from docs/: {view_id}")
            if view_id not in devdocs_corpus:
                errors.append(f"View missing from developer-docs/: {view_id}")

    for nb in contributes.get("notebooks", []):
        nb_type = str(nb["type"])
        if nb_type not in docs_corpus:
            errors.append(f"Notebook missing from docs/: {nb_type}")
        if nb_type not in devdocs_corpus:
            errors.append(f"Notebook missing from developer-docs/: {nb_type}")

    for st in contributes.get("semanticTokenTypes", []):
        st_id = str(st["id"])
        if st_id not in docs_corpus:
            errors.append(f"Semantic token type missing from docs/: {st_id}")
        if st_id not in devdocs_corpus:
            errors.append(f"Semantic token type missing from developer-docs/: {st_id}")

    for sm in contributes.get("semanticTokenModifiers", []):
        sm_id = str(sm["id"])
        if sm_id not in docs_corpus:
            errors.append(f"Semantic token modifier missing from docs/: {sm_id}")
        if sm_id not in devdocs_corpus:
            errors.append(f"Semantic token modifier missing from developer-docs/: {sm_id}")

    # 3b. Native snippet prefixes parity
    snippets_dir = repo_root / "snippets"
    if snippets_dir.is_dir():
        for sp in sorted(snippets_dir.glob("*.json")):
            sdata = json.loads(sp.read_text(encoding="utf-8"))
            for entry in sdata.values():
                prefix = str(entry.get("prefix") or "").strip()
                if not prefix:
                    continue
                if prefix not in docs_corpus:
                    errors.append(f"Snippet prefix missing from docs/: {prefix} ({sp.name})")
                if prefix not in devdocs_corpus:
                    errors.append(f"Snippet prefix missing from developer-docs/: {prefix} ({sp.name})")

    # 3c. Registered custom frappe/* LSP methods & emitted notifications parity
    for route in sorted(collect_registered_lsp_routes(repo_root)):
        if route not in protocols_doc:
            errors.append(f"Registered LSP route missing from developer-docs/protocols.md: {route}")
    for notif in sorted(collect_emitted_lsp_notifications(repo_root)):
        if notif not in protocols_doc:
            errors.append(f"Emitted LSP notification missing from developer-docs/protocols.md: {notif}")

    # 4. MCP tools, resources, prompts parity
    from mcp_protocol import McpProtocolRouter

    router = McpProtocolRouter(None, allow_bench_execution=True)  # type: ignore[arg-type]
    tools_resp = router.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    res_resp = router.handle_request({"jsonrpc": "2.0", "id": 2, "method": "resources/list", "params": {}})
    prompts_resp = router.handle_request({"jsonrpc": "2.0", "id": 3, "method": "prompts/list", "params": {}})

    for tool in tools_resp["result"]["tools"]:
        name = str(tool["name"])
        if name not in docs_corpus:
            errors.append(f"MCP tool missing from docs/: {name}")
        if name not in devdocs_corpus:
            errors.append(f"MCP tool missing from developer-docs/: {name}")

    for res in res_resp["result"]["resources"]:
        uri = str(res["uri"])
        if uri not in docs_corpus:
            errors.append(f"MCP resource URI missing from docs/: {uri}")
        if uri not in devdocs_corpus:
            errors.append(f"MCP resource URI missing from developer-docs/: {uri}")

    for prompt in prompts_resp["result"]["prompts"]:
        name = str(prompt["name"])
        if name not in docs_corpus:
            errors.append(f"MCP prompt missing from docs/: {name}")
        if name not in devdocs_corpus:
            errors.append(f"MCP prompt missing from developer-docs/: {name}")

    # 5. 89 FR-* rules, 103 branches, 50 upstream selectors, and 56 frappe.fix.* quick actions parity
    from frappe_engine.diagnostics.fixes.registry import FixRegistry
    from frappe_engine.diagnostics.registry import RuleRegistry

    rule_reg = RuleRegistry.discover_builtin_rules()
    all_rules = list(rule_reg.all_rules())
    rule_ids = sorted(spec.id for spec in all_rules)
    if len(rule_ids) != 89:
        errors.append(f"Expected 89 built-in FR-* rules, found {len(rule_ids)}")

    all_branches = [b for r in all_rules for b in getattr(r, "branches", ())]
    unique_selectors = {s for b in all_branches for s in getattr(b, "upstream_selectors", ())}
    if len(all_branches) != 103:
        errors.append(f"Expected 103 built-in diagnostic branches, found {len(all_branches)}")
    if len(unique_selectors) != 50:
        errors.append(f"Expected 50 unique upstream_selectors, found {len(unique_selectors)}")

    arch_doc = (repo_root / "developer-docs/diagnostics/architecture.md").read_text(encoding="utf-8")
    ver_doc = (repo_root / "developer-docs/verification-and-release.md").read_text(encoding="utf-8")
    changelog_doc = (repo_root / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"{len(all_branches)} detection branches" not in arch_doc:
        errors.append(
            f"developer-docs/diagnostics/architecture.md missing exact branch count ({len(all_branches)} detection branches)"
        )
    if f"{len(all_branches)} branches" not in ver_doc or f"{len(unique_selectors)} unique" not in ver_doc:
        errors.append(
            "developer-docs/verification-and-release.md missing exact branch/selector counts"
        )
    if f"{len(all_branches)} branches" not in changelog_doc or f"{len(unique_selectors)} unique" not in changelog_doc:
        errors.append("CHANGELOG.md missing exact branch/selector counts (103 branches, 50 unique)")

    docs_rules = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted((repo_root / "docs/diagnostics/rules").glob("*.md"))
    )
    dev_rules = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted((repo_root / "developer-docs/diagnostics/rules").glob("*.md"))
    )
    for rid in rule_ids:
        if rid not in docs_rules:
            errors.append(f"Diagnostic rule missing from docs/diagnostics/rules/: {rid}")
        if rid not in dev_rules:
            errors.append(f"Diagnostic rule missing from developer-docs/diagnostics/rules/: {rid}")

    fix_reg = FixRegistry.discover_builtin_providers()
    fix_ids = sorted(spec.action_id for spec in fix_reg.all_providers())
    if len(fix_ids) != 56:
        errors.append(f"Expected 56 built-in frappe.fix.* actions, found {len(fix_ids)}")

    docs_qa = (repo_root / "docs/diagnostics/quick-actions.md").read_text(encoding="utf-8")
    dev_qa = (repo_root / "developer-docs/diagnostics/quick-actions.md").read_text(encoding="utf-8")
    for fid in fix_ids:
        if fid not in docs_qa:
            errors.append(f"Quick action ID missing from docs/diagnostics/quick-actions.md: {fid}")
        if fid not in dev_qa:
            errors.append(f"Quick action ID missing from developer-docs/diagnostics/quick-actions.md: {fid}")

    # 6. Zero legacy FRAPPE_* codes, zero ghost requirements/ paths, zero stale branch/selector/allocation claims
    stale_counts_re = re.compile(
        r"\b(?:"
        r"(?:127|97)\s+(?:detection\s+|coverage\s+)?branches"
        r"|97\s+total"
        r"|92\s+(?:ordinary|configurable)"
        r"|9\s+(?:unique\s+)?(?:upstream\s+)?(?:Semgrep\s+)?selector(?:\s+assignments|s)?"
        r"|50/58"
        r"|58\s+(?:selector|assignments?)"
        r"|741\s+allocations"
        r")\b"
    )
    for p in (
        [
            repo_root / "README.md",
            repo_root / "CHANGELOG.md",
        ]
        + sorted((repo_root / "docs").rglob("*.md"))
        + sorted((repo_root / "developer-docs").rglob("*.md"))
        + sorted((repo_root / "skills").rglob("*.md"))
    ):
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(repo_root).as_posix()
        for match in re.finditer(r"\bFRAPPE_[A-Z0-9_]+\b", txt):
            token = match.group(0)
            if token not in ALLOWED_FRAPPE_ENV_VARS:
                errors.append(f"Legacy FRAPPE_* code in {rel}: {token}")
        for match in re.finditer(r"(?<![A-Za-z0-9_-])requirements/[A-Za-z0-9._/-]+", txt):
            errors.append(f"Ghost requirements/ path in {rel}: {match.group(0)}")
        stale_match = stale_counts_re.search(txt)
        if stale_match:
            errors.append(f"Stale branch/selector/allocation count in {rel}: {stale_match.group(0)!r}")

    # 7. CHANGELOG parity with package.json version & zero stale Planned roadmap
    changelog = changelog_doc
    pkg_version = str(pkg.get("version") or "").strip()
    if f"## [{pkg_version}]" not in changelog:
        errors.append(f"CHANGELOG.md missing section for package.json version [{pkg_version}]")
    if re.search(r"^###\s+Planned\b", changelog, re.MULTILINE):
        errors.append("CHANGELOG.md still contains stale '### Planned' section")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Frappe VS Code documentation parity")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args(argv)

    errors = verify_docs_parity(pathlib.Path(args.repo_root))
    if errors:
        for err in errors:
            sys.stderr.write(f"ERROR: {err}\n")
        return 1
    print("OK: documentation parity, link, anchor, and registry checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
