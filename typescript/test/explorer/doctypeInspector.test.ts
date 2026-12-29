import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { renderDocTypeInspectorHtml, type DocTypeInspectorPayload } from '../../src/views/doctype_inspector_html.ts';
import { createWebviewPanelOptions } from '../../src/views/webview_session.ts';
import { REPO_ROOT, TS_SRC_DIR } from '../_helpers/paths.ts';

test('F063 5-Tab DocType Inspector enforces retainContextWhenHidden=false, strict CSP, escaping, and explicit F069 handoff', () => {
    const opts = createWebviewPanelOptions();
    assert.equal(opts.retainContextWhenHidden, false);

    const payload: DocTypeInspectorPayload = {
        doctype: 'Sales Invoice <script>alert(1)</script>',
        app_name: 'erpnext',
        module: 'Selling',
        read_only_static: true,
        tabs: {
            fields: [
                {
                    fieldname: 'customer',
                    fieldtype: 'Link',
                    label: 'Customer',
                    options: 'Customer',
                    reqd: true,
                    is_custom: false,
                    source_app: 'erpnext',
                },
            ],
            property_overrides: 0,
            hooks: {
                doc_events: [],
                override_doctype_class: [],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: false,
            },
            files: [{ label: 'Schema JSON', path: '/bench/apps/erpnext/sales_invoice.json' }],
            tests: [],
            graph: {
                root: 'Sales Invoice',
                nodes: [{ id: 'Customer', app: 'erpnext', module: 'Selling' }],
                edges: [{ from: 'Sales Invoice', to: 'Customer', fieldname: 'customer', fieldtype: 'Link' }],
                truncated: false,
            },
        },
    };

    const html = renderDocTypeInspectorHtml(payload, 'vscode-webview:');
    assert.match(html, /script-src 'nonce-[A-Za-z0-9+/=]+'/);
    assert.ok(!html.includes('<script>alert(1)</script>'), 'XSS payload must be escaped');
    assert.match(html, /role="tablist"/);
    assert.match(html, /id="tab-fields"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-hooks"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-files"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-tests"[^>]*role="tabpanel"/);
    assert.match(html, /id="tab-graph"[^>]*role="tabpanel"/);
    assert.match(html, /aria-selected/);
    assert.match(html, /ArrowRight/);
    assert.match(html, /compareSiteMetadata/);
    assert.match(html, /vscode\.getState\(\)/);
});

test('renderDocTypeInspectorHtml renders search, modes, opaque tokens, extend/workflow hooks, and incoming graph', () => {
    const html = renderDocTypeInspectorHtml(
        {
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
        },
        'vscode-webview:',
        'fields',
        { tokenForPath: (fp) => `nav:${fp.length}` },
    );

    assert.match(html, /id="field-search"/);
    assert.match(html, /data-field-mode="effective"/);
    assert.match(html, /data-field-mode="base"/);
    assert.match(html, /data-field-mode="custom"/);
    assert.match(html, /data-open-token="nav:/);
    assert.doesNotMatch(html, /data-open-file="\/a\/si\.json"/);
    assert.match(html, /extend_doctype_class/);
    assert.match(html, /Workflows/);
    assert.match(html, /Payment Entry/);
    assert.match(html, /Dynamic Link/);
    assert.match(html, /Reveal/);
});

test('SLA-4 zero retainContextWhenHidden: true anywhere in typescript/src and apps_webview.ts is retired', () => {
    const offenders: string[] = [];
    const frappeAppsOffenders: string[] = [];
    const walk = (dir: string) => {
        for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
            const full = path.join(dir, entry.name);
            if (entry.isDirectory()) {
                walk(full);
            } else if (entry.name.endsWith('.ts')) {
                const content = fs.readFileSync(full, 'utf8');
                if (/retainContextWhenHidden\s*:\s*true/.test(content)) {
                    offenders.push(path.relative(TS_SRC_DIR, full));
                }
                if (content.includes('frappe_apps')) {
                    frappeAppsOffenders.push(path.relative(TS_SRC_DIR, full));
                }
            }
        }
    };
    walk(TS_SRC_DIR);
    assert.deepEqual(offenders, [], `Found forbidden retainContextWhenHidden: true in ${offenders.join(', ')}`);
    assert.deepEqual(
        frappeAppsOffenders,
        [],
        `Found retired frappe_apps references in typescript/src/: ${frappeAppsOffenders.join(', ')}`,
    );
    assert.equal(
        fs.existsSync(path.join(TS_SRC_DIR, 'views', 'apps_webview.ts')),
        false,
        'Legacy apps_webview.ts must be retired',
    );
    const pkg = fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8');
    assert.equal(pkg.includes('frappe_apps'), false, 'package.json must not reference retired frappe_apps view');
});
