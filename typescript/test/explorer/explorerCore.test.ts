import assert from 'node:assert/strict';
import test from 'node:test';
import {
    buildDeskUrl,
    buildExplorerChildren,
    computeExplorerViewChrome,
    filterExplorerApps,
    loadAllPaginatedItems,
    mapPaginatedItemsToTreeNodes,
    type ExplorerAppNode,
} from '../../src/explorer/frappeExplorerCore.ts';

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

test('F015 computeExplorerViewChrome surfaces loading, indexing, error, empty, search, and category summaries', () => {
    assert.deepEqual(
        computeExplorerViewChrome({
            serverInitialized: false,
            sourceIndexPending: false,
            loadingMessage: 'Loading Frappe apps...',
            browseCategory: 'all',
            searchQuery: '',
            searchCategory: 'all',
            appCount: 0,
            visibleAppCount: 0,
            totalDocTypes: 0,
            totalReports: 0,
            totalHooks: 0,
        }),
        { description: 'Indexing...', message: 'Loading Frappe apps...' },
    );

    assert.deepEqual(
        computeExplorerViewChrome({
            serverInitialized: false,
            sourceIndexPending: false,
            errorMessage: 'Failed to load Frappe apps. Check Output for details.',
            browseCategory: 'all',
            searchQuery: '',
            searchCategory: 'all',
            appCount: 0,
            visibleAppCount: 0,
            totalDocTypes: 0,
            totalReports: 0,
            totalHooks: 0,
        }),
        { description: 'Error', message: 'Failed to load Frappe apps. Check Output for details.' },
    );

    const sourceIndexing = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: true,
        loadingMessage: 'Indexing Python and JavaScript files...',
        browseCategory: 'all',
        searchQuery: '',
        searchCategory: 'all',
        appCount: 2,
        visibleAppCount: 2,
        totalDocTypes: 40,
        totalReports: 5,
        totalHooks: 4,
    });
    assert.match(sourceIndexing.description ?? '', /Indexing source/i);
    assert.equal(sourceIndexing.message, 'Indexing Python and JavaScript files...');

    const emptyBench = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'all',
        searchQuery: '',
        searchCategory: 'all',
        appCount: 0,
        visibleAppCount: 0,
        totalDocTypes: 0,
        totalReports: 0,
        totalHooks: 0,
    });
    assert.equal(emptyBench.description, '0 apps');
    assert.equal(emptyBench.message, 'No Frappe apps found in bench.');

    const noMatches = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'all',
        searchQuery: 'missing_xyz',
        searchCategory: 'all',
        searchResultCount: 0,
        appCount: 2,
        visibleAppCount: 2,
        totalDocTypes: 40,
        totalReports: 5,
        totalHooks: 4,
    });
    assert.match(noMatches.description ?? '', /0 matches/i);
    assert.equal(noMatches.message, 'No matches for "missing_xyz"');

    const activeSearch = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'all',
        searchQuery: 'Sales',
        searchCategory: 'doctype',
        searchResultCount: 12,
        searchHasMore: true,
        appCount: 2,
        visibleAppCount: 2,
        totalDocTypes: 40,
        totalReports: 5,
        totalHooks: 4,
    });
    assert.match(activeSearch.description ?? '', /12\+ matches/);
    assert.match(activeSearch.message ?? '', /"Sales"/);
    assert.match(activeSearch.message ?? '', /DocTypes/);

    const readyAll = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'all',
        searchQuery: '',
        searchCategory: 'all',
        appCount: 3,
        visibleAppCount: 3,
        totalDocTypes: 142,
        totalReports: 18,
        totalHooks: 9,
    });
    assert.equal(readyAll.description, '3 apps · 142 DT');
    assert.equal(readyAll.message, undefined);

    const readyHooks = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'hook',
        searchQuery: '',
        searchCategory: 'all',
        appCount: 3,
        visibleAppCount: 2,
        totalDocTypes: 142,
        totalReports: 18,
        totalHooks: 9,
    });
    assert.equal(readyHooks.description, 'Hooks · 2 apps · 9 hooks');
    assert.match(readyHooks.message ?? '', /Hooks/);

    const emptyReports = computeExplorerViewChrome({
        serverInitialized: true,
        sourceIndexPending: false,
        browseCategory: 'report',
        searchQuery: '',
        searchCategory: 'all',
        appCount: 2,
        visibleAppCount: 0,
        totalDocTypes: 10,
        totalReports: 0,
        totalHooks: 1,
    });
    assert.match(emptyReports.message ?? '', /No reports found/i);
});

test('F015 mapPaginatedItemsToTreeNodes formats app badges, custom field provenance, and expandable hooks', () => {
    const nodes = mapPaginatedItemsToTreeNodes(
        [
            {
                kind: 'app',
                name: 'erpnext',
                version: '15.2.0',
                path: '/bench/apps/erpnext',
                appKind: 'installed',
                moduleCount: 4,
                doctypeCount: 25,
                reportCount: 6,
                hookCount: 3,
            },
            {
                kind: 'hooks_group',
                name: 'Hooks',
                app: 'erpnext',
                hookCount: 3,
            },
            {
                kind: 'hook',
                name: 'doc_events',
                app: 'erpnext',
                appKind: 'installed',
                filePath: '/bench/apps/erpnext/erpnext/hooks.py',
                line: 12,
                entryCount: 4,
                customUsageCount: 1,
                hasChildren: true,
            },
            {
                kind: 'hook_entry',
                name: 'Sales Invoice · validate',
                hookName: 'doc_events',
                app: 'custom_app',
                appKind: 'custom',
                target: 'custom_app.handlers.validate_si',
                filePath: '/bench/apps/custom_app/custom_app/hooks.py',
                line: 42,
                detailKind: 'registration',
            },
            {
                kind: 'field',
                name: 'custom_ref',
                fieldtype: 'Link',
                options: 'Customer',
                label: 'Custom Ref',
                doctype: 'Sales Invoice',
                app: 'erpnext',
                module: 'Accounts',
                reqd: true,
                isCustom: true,
                source: 'custom_field:custom_app',
                sourceApp: 'custom_app',
            },
        ],
        { browseCategory: 'all' },
    );

    const [appNode, hooksGroupNode, hookNode, hookEntryNode, fieldNode] = nodes;
    assert.equal(appNode.kind, 'app');
    assert.match(appNode.description ?? '', /v15\.2\.0/);
    assert.match(appNode.description ?? '', /Installed/);
    assert.match(appNode.description ?? '', /4 mod/);
    assert.match(appNode.description ?? '', /25 DT/);
    assert.match(appNode.description ?? '', /3 hk/);
    assert.match(appNode.tooltip ?? '', /Installed/);

    assert.equal(hooksGroupNode.kind, 'hooks_group');
    assert.equal(hooksGroupNode.id, 'hooks:erpnext');
    assert.equal(hooksGroupNode.hasChildren, true);
    assert.match(hooksGroupNode.description ?? '', /3 hooks/);

    assert.equal(hookNode.kind, 'hook');
    assert.equal(hookNode.hasChildren, true);
    assert.equal(hookNode.hookName, 'doc_events');
    assert.equal(hookNode.line, 12);
    assert.match(hookNode.description ?? '', /Custom 1/);

    assert.equal(hookEntryNode.kind, 'hook_entry');
    assert.equal(hookEntryNode.hasChildren, false);
    assert.equal(hookEntryNode.filePath, '/bench/apps/custom_app/custom_app/hooks.py');
    assert.equal(hookEntryNode.line, 42);
    assert.match(hookEntryNode.description ?? '', /custom_app\.handlers\.validate_si/);

    assert.equal(fieldNode.kind, 'field');
    assert.equal(fieldNode.fieldtype, 'Link');
    assert.equal(fieldNode.isCustom, true);
    assert.equal(fieldNode.sourceApp, 'custom_app');
    assert.match(fieldNode.description ?? '', /Link → Customer/);
    assert.match(fieldNode.description ?? '', /\*/);
    assert.match(fieldNode.description ?? '', /Custom · custom_app/);
});

test('mapPaginatedItemsToTreeNodes formats clean command labels, commandId, and grouped scheduler jobs', () => {
    const browseNodes = mapPaginatedItemsToTreeNodes(
        [
            {
                kind: 'command',
                name: 'migrate',
                commandName: 'migrate',
                app: 'frappe',
                origin: 'installed',
                help: 'Run patches and sync schema.',
                filePath: '/bench/apps/frappe/frappe/commands/site.py',
                line: 25,
                isExported: true,
            },
            {
                kind: 'scheduler_group',
                name: 'Every 5 minutes',
                app: 'frappe',
                parentKey: 'scheduler:frappe/cron:0/5 * * * *',
                cronExpr: '0/5 * * * *',
                cronValid: true,
                jobCount: 4,
                nextRunsUtc: ['2026-12-28T12:05:00+00:00'],
            },
            {
                kind: 'hook_entry',
                hookName: 'scheduler_events',
                name: 'flush',
                target: 'frappe.email.queue.flush',
                app: 'frappe',
                filePath: '/bench/apps/frappe/frappe/hooks.py',
                line: 100,
                cronExpr: '0/5 * * * *',
                cronDescription: 'Every 5 minutes',
                cronValid: true,
                nextRunsUtc: ['2026-12-28T12:05:00+00:00'],
            },
        ],
        { browseCategory: 'all', isSearch: false },
    );
    const [cmdNode, schedGroup, schedJob] = browseNodes;
    // Inside app browse view, do NOT repeat "Installed · frappe"
    assert.equal(cmdNode.description, 'Run patches and sync schema.');
    assert.equal(cmdNode.commandId, 'installed:frappe:migrate:/bench/apps/frappe/frappe/commands/site.py:25');

    assert.equal(schedGroup.kind, 'scheduler_group');
    assert.equal(schedGroup.hasChildren, true);
    assert.equal(schedGroup.description, '0/5 * * * * · 4 jobs');
    assert.match(schedGroup.tooltip ?? '', /Next runs \(UTC\)/);

    assert.equal(schedJob.label, 'flush');
    assert.equal(schedJob.description, 'frappe.email.queue.flush');
    assert.equal(schedJob.targetCallable, 'frappe.email.queue.flush');

    // In search view, include origin + app badge
    const [searchCmd] = mapPaginatedItemsToTreeNodes(
        [
            {
                kind: 'command',
                name: 'migrate',
                commandName: 'migrate',
                app: 'frappe',
                origin: 'installed',
                filePath: '/bench/apps/frappe/frappe/commands/site.py',
                line: 25,
                isExported: true,
            },
        ],
        { browseCategory: 'all', isSearch: true },
    );
    assert.equal(searchCmd.description, 'Installed · frappe');
});

test('F015 paginated explorer loader follows nextCursor and breaks on repeated cursor', async () => {
    const seenRequests: Array<{ dataType: string; cursor?: string }> = [];
    const items = await loadAllPaginatedItems<{ name: string }>(
        async (req) => {
            seenRequests.push(req);
            if (!req.cursor) {
                return { items: [{ name: 'a' }, { name: 'b' }], nextCursor: 'c2' };
            }
            return { items: [{ name: 'c' }], nextCursor: null };
        },
        { dataType: 'app-summary' },
    );
    assert.deepEqual(
        items.map((i) => i.name),
        ['a', 'b', 'c'],
    );
    assert.equal(seenRequests.length, 2);
    assert.equal(seenRequests[0].dataType, 'app-summary');
    assert.equal(seenRequests[1].cursor, 'c2');

    let stuckCalls = 0;
    const stuckItems = await loadAllPaginatedItems(
        async () => {
            stuckCalls += 1;
            return { items: [{ name: `item-${stuckCalls}` }], nextCursor: 'stuck-cursor' };
        },
        { dataType: 'children' },
        32,
    );
    assert.equal(stuckCalls, 2, 'Should stop immediately upon seeing a duplicate cursor');
    assert.equal(stuckItems.length, 2);
});

test('mapPaginatedItemsToTreeNodes supports all 6 FTS5 kinds plus file children', () => {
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
