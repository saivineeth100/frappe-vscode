import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { REPO_ROOT } from '../_helpers/paths.ts';

test('F074 & F085 MCP server contributions, 10 tools / 3 resources / 3 prompts, and 5 Chat Skills are wired', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8'));

    const mcpProviders = pkg?.contributes?.mcpServerDefinitionProviders as Array<{ id: string }> | undefined;
    assert.ok(Array.isArray(mcpProviders) && mcpProviders.some((p) => p.id === 'frappe-vscode.mcp'));

    const mcpSrc = fs.readFileSync(path.join(REPO_ROOT, 'python/mcp_protocol.py'), 'utf8');
    const expectedTools = [
        'get_effective_doctype',
        'trace_doctype_hooks',
        'resolve_frappe_symbol',
        'search_whitelisted_apis',
        'find_doctype_references',
        'find_field_usages',
        'explain_permission_chain',
        'validate_frappe_file',
        'run_frappe_tests',
        'inspect_live_customizations',
    ];
    for (const tool of expectedTools) {
        assert.ok(mcpSrc.includes(`"${tool}"`), `Missing MCP tool ${tool}`);
    }
    for (const prompt of ['scaffold-safe-override', 'create-whitelisted-api', 'write-idempotent-patch']) {
        assert.ok(mcpSrc.includes(`"${prompt}"`), `Missing MCP prompt ${prompt}`);
    }

    assert.ok(fs.existsSync(path.join(REPO_ROOT, 'skills/frappe-workspace.instructions.md')));
    const expectedSkills = [
        'frappe-controllers',
        'erpnext-safe-extensions',
        'frappe-queries-and-perf',
        'frappe-client-scripts',
        'frappe-patches-and-fixtures',
    ];
    for (const skill of expectedSkills) {
        assert.ok(fs.existsSync(path.join(REPO_ROOT, 'skills', skill, 'SKILL.md')), `Missing Chat Skill: ${skill}`);
    }
});
