import assert from 'node:assert/strict';
import test from 'node:test';
import {
    buildDeskUrl,
    buildExplorerChildren,
    filterExplorerApps,
    type ExplorerAppNode,
} from '../src/explorer/frappeExplorerCore.ts';

const SAMPLE_APPS: ExplorerAppNode[] = [
    {
        Name: 'erpnext',
        Version: '15.0.0',
        Modules: {
            Selling: {
                Name: 'Selling',
                DocTypes: {
                    'Sales Invoice': {
                        Name: 'Sales Invoice',
                        Path: '/bench/apps/erpnext/erpnext/selling/doctype/sales_invoice',
                        issingle: false,
                        istable: false,
                        Fields: {
                            customer: { fieldname: 'customer', fieldtype: 'Link', options: 'Customer' },
                        },
                    },
                    'Sales Invoice Item': {
                        Name: 'Sales Invoice Item',
                        Path: '/bench/apps/erpnext/erpnext/selling/doctype/sales_invoice_item',
                        issingle: false,
                        istable: true,
                        Fields: {},
                    },
                    'Selling Settings': {
                        Name: 'Selling Settings',
                        Path: '/bench/apps/erpnext/erpnext/selling/doctype/selling_settings',
                        issingle: true,
                        istable: false,
                        Fields: {},
                    },
                },
                Reports: {
                    'Sales Summary': {
                        Name: 'Sales Summary',
                        Path: '/bench/apps/erpnext/erpnext/selling/report/sales_summary',
                        ReportType: 'Script Report',
                    },
                },
            },
        },
    },
];

test('F015 Frappe Explorer builds lazy app -> module -> doctype/report -> field tree and filters unexpanded items', () => {
    const roots = buildExplorerChildren(SAMPLE_APPS, undefined);
    assert.equal(roots.length, 1);
    assert.equal(roots[0].kind, 'app');
    assert.equal(roots[0].label, 'erpnext');

    const modules = buildExplorerChildren(SAMPLE_APPS, roots[0]);
    assert.equal(modules.length, 1);
    assert.equal(modules[0].kind, 'module');

    const items = buildExplorerChildren(SAMPLE_APPS, modules[0]);
    const labels = items.map((i) => i.label);
    assert.ok(labels.includes('Sales Invoice'));
    assert.ok(labels.includes('Sales Summary'));

    const siNode = items.find((i) => i.label === 'Sales Invoice')!;
    const fields = buildExplorerChildren(SAMPLE_APPS, siNode);
    assert.equal(fields.length, 1);
    assert.equal(fields[0].kind, 'field');
    assert.equal(fields[0].label, 'customer');

    // Server-side/lazy search across unexpanded items
    const hits = filterExplorerApps(SAMPLE_APPS, 'summary');
    assert.equal(hits.length, 1);
    assert.equal(hits[0].kind, 'report');
    assert.equal(hits[0].label, 'Sales Summary');
});

test('F016 Desk Quick-Open builds verified routes and refuses standalone pages for child tables', () => {
    const listUrl = buildDeskUrl({
        origin: 'http://site1.local:8000',
        doctype: 'Sales Invoice',
        routeKind: 'list',
        istable: false,
        issingle: false,
    });
    assert.equal(listUrl.ok, true);
    assert.equal(listUrl.url, 'http://site1.local:8000/app/sales-invoice');

    const formUrl = buildDeskUrl({
        origin: 'http://site1.local:8000/',
        doctype: 'Sales Invoice',
        routeKind: 'form',
        recordId: 'SINV/2026/001',
        istable: false,
        issingle: false,
    });
    assert.equal(formUrl.ok, true);
    assert.equal(formUrl.url, 'http://site1.local:8000/app/sales-invoice/SINV%2F2026%2F001');

    const customizeUrl = buildDeskUrl({
        origin: 'http://site1.local:8000',
        doctype: 'Sales Invoice',
        routeKind: 'customize',
    });
    assert.equal(customizeUrl.ok, true);
    assert.equal(customizeUrl.url, 'http://site1.local:8000/app/customize-form?doc_type=Sales%20Invoice');

    const permUrl = buildDeskUrl({
        origin: 'http://site1.local:8000',
        doctype: 'Sales Invoice',
        routeKind: 'permissions',
    });
    assert.equal(permUrl.ok, true);
    assert.equal(permUrl.url, 'http://site1.local:8000/app/permission-manager?doctype=Sales%20Invoice');

    // Child tables MUST NOT get fabricated standalone Desk list/form pages
    const childList = buildDeskUrl({
        origin: 'http://site1.local:8000',
        doctype: 'Sales Invoice Item',
        routeKind: 'list',
        istable: true,
    });
    assert.equal(childList.ok, false);
    assert.match(childList.reason ?? '', /child table/i);
});
