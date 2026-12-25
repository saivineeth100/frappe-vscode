import assert from 'node:assert/strict';
import test from 'node:test';
import {
    renderDocTypeInspectorHtml,
    type DocTypeInspectorPayload,
} from '../../src/views/doctype_inspector_html.ts';
import { createWebviewPanelOptions } from '../../src/views/webview_session.ts';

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
    assert.match(html, /compareSiteMetadata/);
    assert.match(html, /vscode\.getState\(\)/);
});
