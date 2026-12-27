import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { renderDocTypeInspectorHtml, type DocTypeInspectorPayload } from '../../src/views/doctype_inspector_html.ts';
import { WebviewRegistry, WebviewSession } from '../../src/views/webview_session.ts';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');

test('F074 & F085 MCP server contributions, 10 tools / 3 resources / 3 prompts, and 5 Chat Skills are wired', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8'));

    // F074 MCP contribution
    const mcpProviders = pkg?.contributes?.mcpServerDefinitionProviders as Array<{ id: string }> | undefined;
    assert.ok(Array.isArray(mcpProviders) && mcpProviders.some((p) => p.id === 'frappe-vscode.mcp'));

    // Verify all 10 documented MCP tools exist in python/mcp_protocol.py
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

    // F085 Chat instructions & 5 skills exist on disk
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

test('SLA-4 Webview lifecycle memory check: 1,000 open/close cycles stay <= 64 MiB settled heap growth', () => {
    const samplePayload: DocTypeInspectorPayload = {
        doctype: 'Sales Invoice',
        app_name: 'erpnext',
        module: 'Selling',
        read_only_static: true,
        tabs: {
            fields: Array.from({ length: 20 }, (_, i) => ({
                fieldname: `field_${i}`,
                fieldtype: 'Data',
                label: `Field ${i}`,
                options: '',
                reqd: false,
                is_custom: false,
                source_app: 'erpnext',
            })),
            property_overrides: 0,
            hooks: {
                doc_events: [],
                override_doctype_class: [],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: false,
            },
            files: [],
            tests: [],
            graph: { root: 'Sales Invoice', nodes: [], edges: [], truncated: false },
        },
    };

    const registry = new WebviewRegistry();
    const beforeHeap = process.memoryUsage().heapUsed;

    for (let i = 0; i < 1000; i += 1) {
        const session = new WebviewSession({
            viewId: `inspector-${i}`,
            allowedMessageTypes: ['compareSiteMetadata'],
            postMessage: () => undefined,
        });
        registry.register(session);
        assert.equal(registry.activeCount, 1);
        const html = renderDocTypeInspectorHtml(samplePayload, 'vscode-webview:');
        assert.ok(html.length > 0);
        session.dispose();
        registry.unregister(session.viewId);
        assert.equal(registry.activeCount, 0);
    }

    const afterHeap = process.memoryUsage().heapUsed;
    const growthMiB = Math.max(0, (afterHeap - beforeHeap) / (1024 * 1024));
    assert.equal(registry.activeCount, 0);
    assert.ok(growthMiB <= 64, `SLA-4 breached: 1,000 webview cycles grew heap by ${growthMiB.toFixed(2)} MiB`);
});
