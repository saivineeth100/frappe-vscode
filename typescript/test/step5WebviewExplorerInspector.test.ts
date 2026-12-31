import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { buildQuickMenuEntries } from '../src/commands/bench_ui';
import { mapPaginatedItemsToTreeNodes } from '../src/explorer/frappeExplorerCore';
import {
    InspectorTab,
    renderDocTypeInspectorHtml,
    tokenizeInspectorPayload,
} from '../src/views/doctype_inspector_html';
import {
    isAuthorizedWorkspacePath,
    MAX_WEBVIEW_INGRESS_BYTES,
    validateClosedMessage,
    WebviewRegistry,
    WebviewSession,
} from '../src/views/webview_session';
import { DocTypeInspectorApp } from '../webview/doctype-inspector/DocTypeInspectorApp.tsx';

test('Step 5: validateClosedMessage rejects extra top-level keys and oversized ingress payloads', () => {
    const allowed = new Set(['refresh', 'openFile']);

    const valid = validateClosedMessage({ type: 'refresh', generation: 2, payload: { tab: 'fields' } }, allowed);
    assert.equal(valid.ok, true);

    const extraKey = validateClosedMessage({ type: 'refresh', malicious: true }, allowed);
    assert.equal(extraKey.ok, false);
    assert.match(extraKey.reason ?? '', /Unexpected envelope key/i);

    const oversized = validateClosedMessage(
        { type: 'openFile', payload: { blob: 'x'.repeat(MAX_WEBVIEW_INGRESS_BYTES + 64) } },
        allowed,
    );
    assert.equal(oversized.ok, false);
    assert.match(oversized.reason ?? '', /exceeds/i);
});

test('Step 5: WebviewSession enforces queue cap (B08), opaque nav tokens, and aggregate registry cap (B09)', async () => {
    const registry = new WebviewRegistry(4, 1024);
    const posted: unknown[] = [];
    const sessionA = new WebviewSession({
        viewId: 'view-a',
        allowedMessageTypes: ['ping'],
        postMessage: (m) => posted.push(m),
        maxQueueDepth: 2,
        maxDtoBytes: 800,
    });
    const sessionB = new WebviewSession({
        viewId: 'view-b',
        allowedMessageTypes: ['ping'],
        postMessage: (m) => posted.push(m),
        maxQueueDepth: 2,
        maxDtoBytes: 800,
    });
    registry.register(sessionA);
    registry.register(sessionB);

    // Opaque navigation tokens resolve only registered targets, never leak paths, and vanish on dispose
    const tok = sessionA.registerNavigationToken({ filePath: '/bench/apps/erpnext/doc.py', line: 12 });
    assert.ok(typeof tok === 'string' && tok.length >= 6 && !tok.includes('erpnext'));
    assert.deepEqual(sessionA.resolveNavigationToken(tok), { filePath: '/bench/apps/erpnext/doc.py', line: 12 });
    assert.equal(sessionA.resolveNavigationToken('nav:unknown'), undefined);

    // B08: bounded incoming queue depth
    let release!: () => void;
    const gate = new Promise<void>((r) => {
        release = r;
    });
    const p1 = sessionA.handleBoundedMessage({ type: 'ping' }, () => gate);
    const p2 = sessionA.handleBoundedMessage({ type: 'ping' }, () => gate);
    const rejected = await sessionA.handleBoundedMessage({ type: 'ping' }, () => undefined);
    assert.equal(rejected.ok, false);
    assert.match(rejected.reason ?? '', /queue cap/i);
    release();
    await Promise.all([p1, p2]);

    // B09: aggregate registry DTO byte budget across views
    const genA = sessionA.nextGeneration();
    const resA = sessionA.postProjection(genA, { data: 'a'.repeat(600) });
    assert.equal(resA.status, 'posted');

    const genB = sessionB.nextGeneration();
    const resB = sessionB.postProjection(genB, { data: 'b'.repeat(600) });
    assert.equal(resB.status, 'oversized');
    assert.equal(resB.limit, 1024);

    // Disposing sessionA frees its bytes in aggregate cap and clears tokens
    sessionA.dispose();
    assert.equal(sessionA.resolveNavigationToken(tok), undefined);
    const resB2 = sessionB.postProjection(genB, { data: 'b'.repeat(600) });
    assert.equal(resB2.status, 'posted');
});

test('Step 5: isAuthorizedWorkspacePath blocks out-of-root paths, symlink escapes, and sensitive secret files', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-step5-auth-'));
    const outside = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-step5-outside-'));
    try {
        const appFile = path.join(tmp, 'apps', 'demo', 'demo.py');
        const siteConfig = path.join(tmp, 'sites', 'site1.local', 'site_config.json');
        const envFile = path.join(tmp, '.env');
        const outsideSecret = path.join(outside, 'passwd.txt');
        fs.mkdirSync(path.dirname(appFile), { recursive: true });
        fs.mkdirSync(path.dirname(siteConfig), { recursive: true });
        fs.writeFileSync(appFile, '# ok\n');
        fs.writeFileSync(siteConfig, '{"db_password":"secret"}');
        fs.writeFileSync(envFile, 'SECRET=1');
        fs.writeFileSync(outsideSecret, 'nope');

        const symlinkEscape = path.join(tmp, 'apps', 'demo', 'escape.py');
        fs.symlinkSync(outsideSecret, symlinkEscape);

        assert.equal(isAuthorizedWorkspacePath(appFile, [tmp]).ok, true);
        assert.equal(isAuthorizedWorkspacePath(siteConfig, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(envFile, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(outsideSecret, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(symlinkEscape, [tmp]).ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
        fs.rmSync(outside, { recursive: true, force: true });
    }
});

test('Step 5: mapPaginatedItemsToTreeNodes supports all 6 FTS5 kinds plus file children', () => {
    const nodes = mapPaginatedItemsToTreeNodes([
        { kind: 'doctype', name: 'Sales Invoice', app: 'erpnext', module: 'Accounts', dirPath: '/apps/si' },
        { kind: 'field', name: 'customer', fieldtype: 'Link', options: 'Customer', doctype: 'Sales Invoice' },
        { kind: 'symbol', name: 'validate_party', app: 'erpnext', filePath: '/apps/si/si.py', line: 44 },
        { kind: 'endpoint', name: 'erpnext.api.get_party', app: 'erpnext', filePath: '/apps/api.py', line: 10 },
        { kind: 'hook', name: 'doc_events.Sales Invoice', app: 'erpnext', filePath: '/apps/hooks.py', line: 20 },
        { kind: 'report', name: 'General Ledger', app: 'erpnext', module: 'Accounts', dirPath: '/apps/gl' },
        { kind: 'file', name: 'hooks.py', label: 'App Hooks', app: 'erpnext', filePath: '/apps/hooks.py' },
    ]);
    assert.deepEqual(
        nodes.map((n) => n.kind),
        ['doctype', 'field', 'symbol', 'endpoint', 'hook', 'report', 'file'],
    );
    assert.equal(nodes[2].line, 44);
    assert.equal(nodes[6].filePath, '/apps/hooks.py');
});

test('Step 5: DocType Inspector renders search, modes, opaque tokens, extend/workflow hooks, and incoming graph', () => {
    const payload = {
        doctype: 'Sales Invoice',
        app_name: 'erpnext',
        module: 'Accounts',
        is_submittable: true,
        read_only_static: true,
        tabs: {
            fields: [
                {
                    fieldname: 'customer',
                    label: 'Customer',
                    fieldtype: 'Link',
                    options: 'Customer',
                    reqd: true,
                    is_custom: false,
                    source_app: 'erpnext',
                },
                {
                    fieldname: 'custom_ref',
                    label: 'Custom Ref',
                    fieldtype: 'Data',
                    options: '',
                    reqd: false,
                    is_custom: true,
                    source_app: 'custom',
                },
            ],
            property_overrides: 1,
            hooks: {
                doc_events: [{ app: 'custom', event: 'validate', target: 'custom.validate', file: '/a/hooks.py' }],
                override_doctype_class: [],
                extend_doctype_class: [{ app: 'custom', target: 'custom.SalesInvoiceExt' }],
                workflow: [{ app: 'erpnext', target: 'Invoice Approval' }],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: false,
            },
            files: [
                { label: 'Schema (.json)', path: '/a/si.json' },
                { label: 'Controller (.py)', path: '/a/si.py' },
                { label: 'Client Script (.js)', path: '/a/si.js' },
            ],
            tests: [{ label: 'test_si.py', path: '/a/test_si.py', status: 'passed' }],
            graph: {
                root: 'Sales Invoice',
                nodes: [
                    { id: 'Sales Invoice', app: 'erpnext', module: 'Accounts' },
                    { id: 'Customer', app: 'erpnext', module: 'Selling' },
                ],
                edges: [{ from: 'Sales Invoice', to: 'Customer', fieldname: 'customer', fieldtype: 'Link' }],
                incoming: [{ from: 'Payment Entry', fieldname: 'reference_name', fieldtype: 'Dynamic Link' }],
                truncated: false,
            },
        },
    };
    const shellHtml = renderDocTypeInspectorHtml(payload, 'vscode-webview:', InspectorTab.Fields);
    assert.match(shellHtml, /data-view="doctype-inspector"/);

    const tokenized = tokenizeInspectorPayload(payload, (fp) => `nav:${fp.length}`);
    const renderTab = (tab: (typeof InspectorTab)[keyof typeof InspectorTab]) =>
        renderToStaticMarkup(
            React.createElement(DocTypeInspectorApp, {
                payload: tokenized,
                activeTab: tab,
                onSelectTab: () => {},
                onAction: () => {},
            }),
        );

    const fieldsHtml = renderTab(InspectorTab.Fields);
    assert.match(fieldsHtml, /id="field-search"/);
    assert.match(fieldsHtml, /data-field-mode="effective"/);
    assert.match(fieldsHtml, /data-field-mode="base"/);
    assert.match(fieldsHtml, /data-field-mode="custom"/);
    assert.match(fieldsHtml, /data-open-token="nav:/);
    assert.doesNotMatch(fieldsHtml, /data-open-file="\/a\/si\.json"/);

    const hooksHtml = renderTab(InspectorTab.Hooks);
    assert.match(hooksHtml, /extend_doctype_class/);
    assert.match(hooksHtml, /Workflows/);

    const testsHtml = renderTab(InspectorTab.Tests);
    assert.match(testsHtml, /Reveal/);

    const graphHtml = renderTab(InspectorTab.Graph);
    assert.match(graphHtml, /Payment Entry/);
    assert.match(graphHtml, /Dynamic Link/);
});

test('Step 5: buildQuickMenuEntries exposes inspector, debugpy, workbench, bench, and scaffold commands', () => {
    const entries = buildQuickMenuEntries('frappe-vscode', { isBenchWorkspace: true });
    const cmds = new Set(entries.map((e) => e.command));
    for (const required of [
        'frappe-vscode.openDocTypeInspector',
        'frappe-vscode.showDocTypeGraph',
        'frappe-vscode.openInDesk',
        'frappe-vscode.debugFrappe',
        'frappe-vscode.peekRecords',
        'frappe-vscode.compareSiteMetadata',
        'frappe-vscode.openEndpointWorkbench',
        'frappe-vscode.manageApps',
        'frappe-vscode.benchMigrate',
        'frappe-vscode.benchBuild',
        'frappe-vscode.benchClearCache',
        'frappe-vscode.benchConsole',
        'frappe-vscode.newScheduledJob',
        'frappe-vscode.generateFixturesSnippet',
        'frappe-vscode.generateTypeScriptInterface',
        'frappe-vscode.previewRenameImpact',
        'frappe-vscode.lookupTranslations',
        'frappe-vscode.cancelWorkspaceValidation',
        'frappe-vscode.clearDiagnosticCache',
        'frappe-vscode.showIndexStatistics',
    ]) {
        assert.ok(cmds.has(required), `Quick menu missing ${required}`);
    }
});
