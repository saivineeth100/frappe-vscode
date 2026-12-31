import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import {
    applyPeekResultPagination,
    WorkbenchMode,
    type PeekPaginationState,
} from '../../src/views/site_workbench/protocol.ts';
import { renderSiteWorkbenchHtml } from '../../src/views/site_workbench_core.ts';
import { SiteWorkbenchApp } from '../../webview/site-workbench/SiteWorkbenchApp.tsx';

test('applyPeekResultPagination never advances peekStart on cancelled or failed result', () => {
    const initial: PeekPaginationState = { peekStart: 0, pendingPeekStart: 20 };

    const cancelled = applyPeekResultPagination(initial, { ok: false, cancelled: true, error: 'Cancelled' });
    assert.equal(cancelled.peekStart, 0);
    assert.equal(cancelled.pendingPeekStart, null);

    const failed = applyPeekResultPagination(initial, { ok: false, error: 'Denied' });
    assert.equal(failed.peekStart, 0);
    assert.equal(failed.pendingPeekStart, null);

    const succeeded = applyPeekResultPagination(initial, { ok: true, rows: [], start: 20 });
    assert.equal(succeeded.peekStart, 20);
    assert.equal(succeeded.pendingPeekStart, null);
});

test('renderSiteWorkbenchHtml emits strict nonce CSP, active-chunk preload, and escapes initial state', () => {
    const html = renderSiteWorkbenchHtml(
        {
            activeMode: WorkbenchMode.Endpoint,
            site: 'dev.local',
            doctype: '<script>alert(1)</script>',
            endpoint: 'demo.api.ping',
            origin: 'http://localhost:8000',
        },
        'vscode-webview:',
        {
            assets: {
                scriptUri: 'vscode-webview://1/frappe-webview.js',
                styleUri: 'vscode-webview://1/frappe-webview.css',
                assetBaseUri: 'vscode-webview://1/',
                chunkUri: 'vscode-webview://1/view-site-workbench.js',
            },
        },
    );
    assert.match(html, /script-src 'nonce-[A-Za-z0-9+/=]+'/);
    assert.match(
        html,
        /rel="preload" as="script" nonce="[A-Za-z0-9+/=]+" href="vscode-webview:\/\/1\/view-site-workbench\.js"/,
    );
    assert.ok(html.includes('data-view="site-workbench"'));
    assert.ok(html.includes('data-initial-mode="endpoint"'));
    assert.ok(!html.includes('<script>alert(1)</script>'));
});

test('SiteWorkbenchApp renders all 3 accessible tabs, clean labels, structured tables, and escapes hostile strings', () => {
    const baseInit = {
        activeMode: WorkbenchMode.Peek,
        site: 'dev.local',
        doctype: 'Sales <script>alert(1)</script>',
        endpoint: 'demo.api.ping',
        origin: 'http://localhost:8000',
    };

    const peekHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Peek,
            onModeChange: () => {},
            peekResult: {
                ok: true,
                rows: [{ name: 'SINV-001', customer: '<b>Acme</b>' }],
                byte_length: 120,
                start: 0,
            },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(peekHtml.includes('role="tablist"'));
    assert.ok(peekHtml.includes('Record Peeker'));
    assert.ok(peekHtml.includes('Metadata Diff'));
    assert.ok(peekHtml.includes('HTTP Endpoint'));
    assert.ok(!peekHtml.includes('(F067)'));
    assert.ok(!peekHtml.includes('(F069)'));
    assert.ok(!peekHtml.includes('(F080)'));
    assert.ok(!peekHtml.includes('<script>alert(1)</script>'));
    assert.ok(!peekHtml.includes('<b>Acme</b>'));
    assert.ok(peekHtml.includes('SINV-001'));
    assert.ok(peekHtml.includes('id="btn-peek-next"'));

    const compareHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Compare,
            onModeChange: () => {},
            compareResult: {
                ok: true,
                diffs: [
                    {
                        kind: 'changed',
                        fieldname: 'customer',
                        property_name: 'label',
                        workspace_present: true,
                        workspace_value: 'Customer',
                        live_present: true,
                        live_value: 'Client',
                    },
                ],
            },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(compareHtml.includes('id="table-compare"'));
    assert.ok(compareHtml.includes('customer'));
    assert.ok(compareHtml.includes('Client'));

    const endpointHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Endpoint,
            onModeChange: () => {},
            preparedTicket: {
                confirmationId: 'ticket-abc',
                url: 'http://localhost:8000/api/method/demo.api.ping',
                method: 'POST',
                site: 'dev.local',
                dottedEndpoint: 'demo.api.ping',
                resolvedEndpoint: 'custom.api.ping_override',
                body: '{}',
            },
            endpointResponse: {
                ok: true,
                httpStatus: 200,
                businessOk: true,
                redirectBlocked: false,
                truncated: false,
                byteLength: 18,
                redactedResponseHeaders: { 'content-type': 'application/json' },
                bodyPreview: '{"message":"pong"}',
            },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(endpointHtml.includes('id="ep-auth"'));
    assert.ok(endpointHtml.includes('custom.api.ping_override'));
    assert.ok(endpointHtml.includes('Business OK'));
    assert.ok(endpointHtml.includes('pong'));
});
