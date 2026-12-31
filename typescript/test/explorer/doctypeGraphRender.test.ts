import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
    computeGraphLayout,
    filterGraphEdges,
    GraphEdgeKind,
    GraphViewMode,
    type TokenizedDocTypeGraphPayload,
} from '../../src/views/doctype_graph/protocol.ts';
import { DocTypeGraphApp } from '../../webview/doctype-graph/DocTypeGraphApp.tsx';

function buildGraphPayload(overrides?: Partial<TokenizedDocTypeGraphPayload>): TokenizedDocTypeGraphPayload {
    return {
        center: {
            doctype: 'Sales Invoice',
            app: 'erpnext',
            module: 'Accounts',
            istable: false,
            issingle: false,
            is_submittable: true,
            is_tree: false,
            field_count: 142,
            openToken: 'nav:center-si',
        },
        incoming: [
            {
                source_doctype: 'Payment Entry',
                app: 'erpnext',
                fieldname: 'reference_name',
                fieldtype: 'Dynamic Link',
                source: 'base',
                is_custom: false,
            },
            {
                source_doctype: 'Custom Ledger',
                app: 'custom_app',
                fieldname: 'custom_invoice',
                fieldtype: 'Link',
                source: 'custom',
                is_custom: true,
            },
        ],
        outgoing: [
            {
                fieldname: 'customer',
                label: 'Customer',
                fieldtype: 'Link',
                target_doctype: 'Customer',
                source: 'base',
                is_custom: false,
            },
            {
                fieldname: 'items',
                label: 'Items',
                fieldtype: 'Table',
                target_doctype: 'Sales Invoice Item',
                source: 'base',
                is_custom: false,
            },
        ],
        customizations: {
            custom_fields_by_app: { custom_app: 3 },
            property_setter_count: 2,
            doc_events_count: 1,
            override_count: 1,
            client_script_count: 2,
        },
        counts: {
            totalIncoming: 2,
            shownIncoming: 2,
            totalOutgoing: 2,
            shownOutgoing: 2,
            truncated: false,
            maxNodes: 200,
            maxEdges: 1000,
        },
        ...overrides,
    };
}

test('computeGraphLayout dynamically expands canvasHeight for 18 rows without clipping nodes', () => {
    const manyIn = Array.from({ length: 18 }, (_, i) => ({
        source_doctype: `Source ${i}`,
        app: 'erpnext',
        fieldname: `field_${i}`,
        fieldtype: 'Link',
        source: 'base',
        is_custom: false,
    }));
    const layout = computeGraphLayout(manyIn, []);
    assert.ok(layout.canvasHeight > 700, `Expected dynamic canvasHeight > 700, got ${layout.canvasHeight}`);
    const lastNode = layout.incomingNodes[layout.incomingNodes.length - 1];
    assert.ok(
        lastNode.y + lastNode.height < layout.canvasHeight,
        'Last incoming node must fit strictly inside dynamic canvasHeight',
    );
    assert.equal(layout.incomingNodes.length, 18);
});

test('filterGraphEdges supports customOnly, kindFilter (including Table MultiSelect), and searchQuery', () => {
    const payload = buildGraphPayload();
    const onlyCustom = filterGraphEdges(payload.incoming, (x) => x.source_doctype, {
        customOnly: true,
        kindFilter: GraphEdgeKind.All,
        searchQuery: '',
    });
    assert.equal(onlyCustom.length, 1);
    assert.equal(onlyCustom[0].source_doctype, 'Custom Ledger');

    const onlyTables = filterGraphEdges(
        [
            ...payload.outgoing,
            {
                fieldname: 'tags',
                label: 'Tags',
                fieldtype: 'Table MultiSelect',
                target_doctype: 'Tag Link',
                source: 'base',
                is_custom: false,
            },
        ],
        (x) => x.target_doctype,
        { customOnly: false, kindFilter: GraphEdgeKind.Table, searchQuery: '' },
    );
    assert.equal(onlyTables.length, 2);

    const searchMatch = filterGraphEdges(payload.outgoing, (x) => x.target_doctype, {
        customOnly: false,
        kindFilter: GraphEdgeKind.All,
        searchQuery: 'customer',
    });
    assert.equal(searchMatch.length, 1);
});

test('DocTypeGraphApp renders Graph and List views, zoom controls, trait badges, and escapes hostile strings', () => {
    const hostile = buildGraphPayload({
        center: {
            ...buildGraphPayload().center,
            doctype: 'Sales <script>alert(1)</script>',
        },
    });

    const graphHtml = renderToStaticMarkup(
        React.createElement(DocTypeGraphApp, {
            graphData: hostile,
            uiState: {
                viewMode: GraphViewMode.Graph,
                showIncoming: true,
                showOutgoing: true,
                customOnly: false,
                kindFilter: GraphEdgeKind.All,
                searchQuery: '',
            },
            onUiStateChange: () => {},
            onCenter: () => {},
            onOpenPath: () => {},
            onInspectDocType: () => {},
        }),
    );
    assert.ok(!graphHtml.includes('<script>alert(1)</script>'));
    assert.ok(graphHtml.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
    assert.ok(graphHtml.includes('Submittable'));
    assert.ok(graphHtml.includes('Inspect DocType'));
    assert.ok(graphHtml.includes('role="img"'));
    assert.ok(graphHtml.includes('Fit'));
    assert.ok(graphHtml.includes('Reset'));

    const listHtml = renderToStaticMarkup(
        React.createElement(DocTypeGraphApp, {
            graphData: buildGraphPayload(),
            uiState: {
                viewMode: GraphViewMode.List,
                showIncoming: true,
                showOutgoing: true,
                customOnly: false,
                kindFilter: GraphEdgeKind.All,
                searchQuery: '',
            },
            onUiStateChange: () => {},
            onCenter: () => {},
            onOpenPath: () => {},
            onInspectDocType: () => {},
        }),
    );
    assert.ok(listHtml.includes('Accessible Relationship List'));
    assert.ok(listHtml.includes('Payment Entry'));
    assert.ok(listHtml.includes('Sales Invoice Item'));
});

test('computeGraphLayout handles empty edges, dual-direction positioning, and long fieldname truncation', () => {
    const emptyLayout = computeGraphLayout([], []);
    assert.equal(emptyLayout.canvasHeight, 520);
    assert.equal(emptyLayout.incomingNodes.length, 0);
    assert.equal(emptyLayout.outgoingNodes.length, 0);

    const longField = 'very_long_custom_reference_fieldname_exceeding_cap';
    const layout = computeGraphLayout(
        [
            {
                source_doctype: 'Source A',
                app: 'erpnext',
                fieldname: longField,
                fieldtype: 'Link',
                source: 'base',
                is_custom: false,
            },
        ],
        [
            {
                fieldname: longField,
                label: 'Long',
                fieldtype: 'Table',
                target_doctype: 'Target B',
                source: 'base',
                is_custom: false,
            },
        ],
    );
    assert.ok(layout.incomingNodes[0].labelText.endsWith('…'));
    assert.ok(layout.outgoingNodes[0].labelText.endsWith('…'));
    assert.ok(layout.incomingNodes[0].x < layout.centerX);
    assert.ok(layout.outgoingNodes[0].x > layout.centerX);
});

test('DocTypeGraphApp renders Child Table/Single/Tree badges, customization counts, truncation notice, and empty state', () => {
    const truncatedPayload = buildGraphPayload({
        center: {
            ...buildGraphPayload().center,
            istable: true,
            issingle: true,
            is_tree: true,
        },
        counts: {
            totalIncoming: 30,
            shownIncoming: 18,
            totalOutgoing: 25,
            shownOutgoing: 18,
            truncated: true,
            maxNodes: 200,
            maxEdges: 1000,
        },
    });
    const html = renderToStaticMarkup(
        React.createElement(DocTypeGraphApp, {
            graphData: truncatedPayload,
            uiState: {
                viewMode: GraphViewMode.Graph,
                showIncoming: true,
                showOutgoing: true,
                customOnly: false,
                kindFilter: GraphEdgeKind.All,
                searchQuery: '',
            },
            onUiStateChange: () => {},
            onCenter: () => {},
            onOpenPath: () => {},
            onInspectDocType: () => {},
        }),
    );
    assert.ok(html.includes('Child Table'));
    assert.ok(html.includes('Single'));
    assert.ok(html.includes('Tree'));
    assert.ok(html.includes('Switch to List View'));
    assert.ok(html.includes('Custom: 3'));
    assert.ok(html.includes('PS: 2'));
    assert.ok(html.includes('1 ev'));

    const emptyHtml = renderToStaticMarkup(
        React.createElement(DocTypeGraphApp, {
            graphData: buildGraphPayload({ incoming: [], outgoing: [] }),
            uiState: {
                viewMode: GraphViewMode.List,
                showIncoming: true,
                showOutgoing: true,
                customOnly: false,
                kindFilter: GraphEdgeKind.All,
                searchQuery: 'no-such-doctype',
            },
            onUiStateChange: () => {},
            onCenter: () => {},
            onOpenPath: () => {},
            onInspectDocType: () => {},
        }),
    );
    assert.ok(emptyHtml.includes('No matching relationships'));
    assert.ok(emptyHtml.includes('Reset Filters'));
});
