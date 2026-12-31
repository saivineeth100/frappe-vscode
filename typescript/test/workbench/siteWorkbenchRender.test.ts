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

test('SiteWorkbenchApp renders in-sync diff banner, multi-kind filter pills, Frappe exception/redirect-blocked badges, and peek edge states', () => {
    const baseInit = {
        activeMode: WorkbenchMode.Compare,
        site: 'dev.local',
        doctype: 'ToDo',
        endpoint: 'demo.api.ping',
        origin: 'http://localhost:8000',
    };

    // 1. Metadata Diff: 0 differences in-sync banner
    const inSyncHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Compare,
            onModeChange: () => {},
            compareResult: { ok: true, diffs: [] },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(inSyncHtml.includes('0 differences'));

    // 2. Metadata Diff: multiple diff kinds render kind filter pills
    const multiDiffHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Compare,
            onModeChange: () => {},
            compareResult: {
                ok: true,
                diffs: [
                    {
                        kind: 'added_in_live',
                        fieldname: 'custom_x',
                        workspace_present: false,
                        live_present: true,
                        live_value: 'Data',
                    },
                    {
                        kind: 'modified',
                        fieldname: 'status',
                        property_name: 'label',
                        workspace_present: true,
                        workspace_value: 'Status',
                        live_present: true,
                        live_value: 'State',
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
    assert.ok(multiDiffHtml.includes('All (2)'));
    assert.ok(multiDiffHtml.includes('added in live'));
    assert.ok(multiDiffHtml.includes('(absent)'));

    // 3a. Endpoint Workbench: Redirect Blocked + Truncated + Redacted Headers + Prepared Error
    const redirectEndpointHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Endpoint,
            onModeChange: () => {},
            preparedError: { ok: false, error: 'Request body exceeds cap' },
            endpointResponse: {
                ok: true,
                httpStatus: 302,
                businessOk: false,
                redirectBlocked: true,
                truncated: true,
                byteLength: 1024 * 1024,
                redactedResponseHeaders: { 'set-cookie': '<redacted>', 'x-custom': '1' },
                bodyPreview: '{"exc_type":"PermissionError"}',
            },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(redirectEndpointHtml.includes('Request body exceeds cap'));
    assert.ok(redirectEndpointHtml.includes('Redirect Blocked'));
    assert.ok(redirectEndpointHtml.includes('Truncated at 1 MiB'));
    assert.ok(redirectEndpointHtml.includes('&lt;redacted&gt;'));

    // 3b. Endpoint Workbench: HTTP 200 with Frappe Exception (businessOk=false)
    const excEndpointHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Endpoint,
            onModeChange: () => {},
            endpointResponse: {
                ok: true,
                httpStatus: 200,
                businessOk: false,
                redirectBlocked: false,
                truncated: false,
                byteLength: 32,
                redactedResponseHeaders: {},
                bodyPreview: '{"exc_type":"PermissionError"}',
            },
            peekStart: 0,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(excEndpointHtml.includes('Frappe Exception'));
    assert.ok(excEndpointHtml.includes('HTTP 200'));

    // 4. Record Peeker: empty rows + cancelled state + pagination with peekStart > 0
    const emptyPeekHtml = renderToStaticMarkup(
        React.createElement(SiteWorkbenchApp, {
            initialState: baseInit,
            activeMode: WorkbenchMode.Peek,
            onModeChange: () => {},
            peekResult: { ok: true, rows: [], truncated: true, byte_length: 0, start: 20 },
            peekStart: 20,
            onRunPeek: () => {},
            onRunCompare: () => {},
            onPrepareEndpoint: () => {},
            onSendEndpoint: () => {},
        }),
    );
    assert.ok(emptyPeekHtml.includes('Zero authorized rows returned'));
    assert.ok(emptyPeekHtml.includes('id="btn-peek-prev"'));
});
