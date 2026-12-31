import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
    FieldFilterMode,
    filterInspectorFields,
    InspectorTab,
    type DocTypeInspectorPayload,
} from '../../src/views/doctype_inspector/protocol.ts';
import { renderDocTypeInspectorHtml, tokenizeInspectorPayload } from '../../src/views/doctype_inspector_html.ts';
import { DocTypeInspectorApp } from '../../webview/doctype-inspector/DocTypeInspectorApp.tsx';

function buildSamplePayload(overrides?: Partial<DocTypeInspectorPayload>): DocTypeInspectorPayload {
    return {
        doctype: 'Sales Invoice',
        app_name: 'erpnext',
        module: 'Accounts',
        istable: false,
        issingle: false,
        is_submittable: true,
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
                {
                    fieldname: 'items',
                    fieldtype: 'Table',
                    label: 'Items',
                    options: 'Sales Invoice Item',
                    reqd: true,
                    is_custom: false,
                    source_app: 'erpnext',
                },
                {
                    fieldname: 'custom_ref',
                    fieldtype: 'Data',
                    label: 'Custom Ref',
                    options: '',
                    reqd: false,
                    is_custom: true,
                    source_app: 'custom_app',
                },
                {
                    fieldname: 'runtime_flag',
                    fieldtype: 'Runtime',
                    label: 'Runtime (controller)',
                    options: '',
                    reqd: false,
                    is_custom: false,
                    is_runtime: true,
                    runtime_source: 'controller',
                    file_path: '/bench/apps/erpnext/si.py',
                    line: 42,
                    source_app: 'erpnext',
                },
            ],
            property_overrides: 2,
            hooks: {
                doc_events: [
                    { app: 'custom_app', event: 'validate', target: 'custom_app.validate', file: '/a/hooks.py' },
                ],
                override_doctype_class: [{ app: 'custom_app', target: 'custom_app.CustomSI', file: '/a/hooks.py' }],
                extend_doctype_class: [{ app: 'custom_app', target: 'custom_app.SalesInvoiceExt' }],
                workflow: [{ app: 'erpnext', target: 'Invoice Approval' }],
                client_scripts: [],
                permission_hooks: [],
                has_ambiguous_chain: true,
            },
            files: [
                { label: 'Schema JSON', path: '/a/si.json' },
                { label: 'Controller', path: '/a/si.py' },
                { label: 'Client Script', path: '/a/si.js' },
            ],
            tests: [{ label: 'test_si.py', path: '/a/test_si.py', status: 'passed' }],
            graph: {
                root: 'Sales Invoice',
                nodes: [
                    { id: 'Sales Invoice', app: 'erpnext', module: 'Accounts' },
                    { id: 'Customer', app: 'erpnext', module: 'Selling' },
                ],
                edges: [
                    { from: 'Sales Invoice', to: 'Customer', fieldname: 'customer', fieldtype: 'Link' },
                    { from: 'Sales Invoice', to: 'Sales Invoice Item', fieldname: 'items', fieldtype: 'Table' },
                ],
                incoming: [{ from: 'Payment Entry', fieldname: 'reference_name', fieldtype: 'Dynamic Link' }],
                truncated: false,
            },
        },
        ...overrides,
    };
}

test('filterInspectorFields filters by mode, query, requiredOnly, and fieldtype accurately', () => {
    const tokenized = tokenizeInspectorPayload(buildSamplePayload(), (fp) => `nav:${fp.length}`);
    const fields = tokenized.tabs.fields;

    assert.equal(
        filterInspectorFields(fields, {
            mode: FieldFilterMode.Effective,
            query: '',
            requiredOnly: false,
            fieldtype: '',
        }).length,
        4,
    );
    assert.equal(
        filterInspectorFields(fields, { mode: FieldFilterMode.Base, query: '', requiredOnly: false, fieldtype: '' })
            .length,
        3,
    );
    assert.equal(
        filterInspectorFields(fields, { mode: FieldFilterMode.Custom, query: '', requiredOnly: false, fieldtype: '' })
            .length,
        1,
    );
    assert.equal(
        filterInspectorFields(fields, { mode: FieldFilterMode.Effective, query: '', requiredOnly: true, fieldtype: '' })
            .length,
        2,
    );
    assert.equal(
        filterInspectorFields(fields, {
            mode: FieldFilterMode.Effective,
            query: 'custom_app',
            requiredOnly: false,
            fieldtype: '',
        }).length,
        1,
    );
    assert.equal(
        filterInspectorFields(fields, {
            mode: FieldFilterMode.Effective,
            query: '',
            requiredOnly: false,
            fieldtype: 'Table',
        }).length,
        1,
    );
});

test('tokenizeInspectorPayload replaces all filesystem paths with opaque tokens and never leaks raw paths in actions', () => {
    const tokenized = tokenizeInspectorPayload(buildSamplePayload(), (fp) => `nav:${fp.length}`);
    assert.equal(tokenized.tabs.files[0].openToken, 'nav:10');
    assert.equal(tokenized.tabs.tests[0].openToken, 'nav:13');
    assert.equal(tokenized.tabs.hooks.docEvents[0].openToken, 'nav:11');
    assert.equal(tokenized.tabs.fields[3].openToken, 'nav:25');
});

test('renderDocTypeInspectorHtml emits strict nonce CSP, active-chunk preload, and escapes title', () => {
    const html = renderDocTypeInspectorHtml(
        buildSamplePayload({ doctype: 'Sales <script>alert(1)</script>' }),
        'vscode-webview:',
        InspectorTab.Fields,
        {
            assets: {
                scriptUri: 'vscode-webview://1/frappe-webview.js',
                styleUri: 'vscode-webview://1/frappe-webview.css',
                assetBaseUri: 'vscode-webview://1/',
                chunkUri: 'vscode-webview://1/view-doctype-inspector.js',
            },
        },
    );
    assert.match(html, /script-src 'nonce-[A-Za-z0-9+/=]+'/);
    assert.match(
        html,
        /rel="preload" as="script" nonce="[A-Za-z0-9+/=]+" href="vscode-webview:\/\/1\/view-doctype-inspector\.js"/,
    );
    assert.ok(html.includes('data-view="doctype-inspector"'));
    assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
});

test('DocTypeInspectorApp renders 5 accessible tabs, trait badges, clean action labels, and escapes hostile input', () => {
    const tokenized = tokenizeInspectorPayload(
        buildSamplePayload({ doctype: 'Sales <img src=x onerror=alert(1)>' }),
        (fp) => `nav:${fp.length}`,
    );

    const fieldsMarkup = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: tokenized,
            activeTab: InspectorTab.Fields,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(fieldsMarkup.includes('role="tablist"'));
    assert.ok(fieldsMarkup.includes('Submittable'));
    assert.ok(fieldsMarkup.includes('Interactive Graph'));
    assert.ok(fieldsMarkup.includes('Compare with Live Site'));
    assert.ok(fieldsMarkup.includes('Open in Desk'));
    assert.ok(!fieldsMarkup.includes('(F069)'), 'Must not show internal feature IDs in user-facing buttons');
    assert.ok(!fieldsMarkup.includes('(F070)'), 'Must not show internal feature IDs in user-facing buttons');
    assert.ok(!fieldsMarkup.includes('(F016)'), 'Must not show internal feature IDs in user-facing buttons');
    assert.ok(!fieldsMarkup.includes('<img src=x onerror=alert(1)>'));
    assert.ok(fieldsMarkup.includes('id="field-search"'));
    assert.ok(fieldsMarkup.includes('id="tab-fields"'));
    assert.ok(fieldsMarkup.includes('Customer'));
    assert.ok(fieldsMarkup.includes('Custom (custom_app)'));
    assert.ok(fieldsMarkup.includes('Runtime (controller)'));

    const hooksMarkup = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: tokenized,
            activeTab: InspectorTab.Hooks,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(hooksMarkup.includes('id="tab-hooks"'));
    assert.ok(hooksMarkup.includes('extend_doctype_class'));
    assert.ok(hooksMarkup.includes('Workflows'));
    assert.ok(hooksMarkup.includes('ambiguous'));

    const filesMarkup = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: tokenized,
            activeTab: InspectorTab.Files,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(filesMarkup.includes('id="tab-files"'));
    assert.ok(filesMarkup.includes('Schema JSON'));

    const testsMarkup = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: tokenized,
            activeTab: InspectorTab.Tests,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(testsMarkup.includes('id="tab-tests"'));
    assert.ok(testsMarkup.includes('Reveal in Test Explorer'));
    assert.ok(testsMarkup.includes('test_si.py'));

    const graphMarkup = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: tokenized,
            activeTab: InspectorTab.Graph,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(graphMarkup.includes('id="tab-graph"'));
    assert.ok(graphMarkup.includes('Payment Entry'));
    assert.ok(graphMarkup.includes('Dynamic Link'));
});

test('DocTypeInspectorApp renders progressive row windowing (>80 fields), Child Table/Single badges, truncated graph notice, and empty states', () => {
    const manyFields = Array.from({ length: 120 }, (_, idx) => ({
        fieldname: `field_${idx}`,
        fieldtype: 'Data',
        label: `Field ${idx}`,
        options: '',
        reqd: idx % 10 === 0,
        is_custom: false,
        source_app: 'erpnext',
    }));
    const bigPayload = tokenizeInspectorPayload(
        buildSamplePayload({
            istable: true,
            issingle: true,
            is_submittable: false,
            tabs: {
                ...buildSamplePayload().tabs,
                fields: manyFields,
                hooks: {
                    doc_events: [],
                    override_doctype_class: [],
                    extend_doctype_class: [],
                    workflow: [],
                    client_scripts: [],
                    permission_hooks: [],
                    has_ambiguous_chain: false,
                },
                files: [],
                tests: [],
                graph: {
                    root: 'Sales Invoice',
                    nodes: [],
                    edges: [],
                    incoming: [],
                    truncated: true,
                },
            },
        }),
        (fp) => `nav:${fp.length}`,
    );

    const fieldsHtml = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: bigPayload,
            activeTab: InspectorTab.Fields,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(fieldsHtml.includes('Child Table'), 'Should show Child Table badge when isTable=true');
    assert.ok(fieldsHtml.includes('Single'), 'Should show Single badge when isSingle=true');
    assert.ok(
        fieldsHtml.includes('Showing <strong>80</strong> of <strong>120</strong>'),
        'Should progressively window >80 fields',
    );
    assert.ok(fieldsHtml.includes('Load More'), 'Should render Load More button');
    assert.ok(fieldsHtml.includes('Show All (120)'), 'Should render Show All button');

    for (const tab of [InspectorTab.Hooks, InspectorTab.Files, InspectorTab.Tests, InspectorTab.Graph]) {
        const html = renderToStaticMarkup(
            React.createElement(DocTypeInspectorApp, {
                payload: bigPayload,
                activeTab: tab,
                onSelectTab: () => {},
                onAction: () => {},
            }),
        );
        assert.ok(html.includes(`id="tab-${tab}"`), `Empty ${tab} tab must render cleanly`);
    }

    const graphHtml = renderToStaticMarkup(
        React.createElement(DocTypeInspectorApp, {
            payload: bigPayload,
            activeTab: InspectorTab.Graph,
            onSelectTab: () => {},
            onAction: () => {},
        }),
    );
    assert.ok(graphHtml.includes('(bounded preview)'), 'Should warn when graph payload is truncated');
});
