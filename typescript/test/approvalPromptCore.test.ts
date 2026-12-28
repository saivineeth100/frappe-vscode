import assert from 'node:assert/strict';
import test from 'node:test';
import {
    ApprovalDialogAction,
    parseApprovalDialogMessage,
    renderApprovalDialogHtml,
    renderApprovalErrorHtml,
    renderApprovalProgressHtml,
} from '../src/common/approvalPromptCore.ts';

test('renderApprovalDialogHtml builds a centered viewport-bounded VS Code-themed card with pinned footer and strict nonce CSP', () => {
    const html = renderApprovalDialogHtml(
        {
            title: 'Run Frappe Tests on "site1.local" <img src=x onerror=alert(1)>',
            confirmLabel: 'Run Tests',
            cancelLabel: 'Cancel',
            summary: 'frappe.tests.test_api::TestApi',
            contextFacts: [
                { label: 'Host', value: 'dev-container' },
                { label: 'Site', value: 'site1.local' },
                { label: 'Frappe', value: 'v16+' },
                { label: 'Bench', value: '/home/frappe/bench-data' },
            ],
            commandPreview:
                'bench --site site1.local --verbose run-tests --module frappe.tests.test_api --case TestApi',
            previewItems: [
                { label: 'frappe.tests.test_api::TestApi', description: '--case TestApi' },
                { label: 'frappe.tests.test_other', description: '--module frappe.tests.test_other' },
            ],
        },
        'vscode-webview://test-csp',
    );

    // Strict nonce CSP and VS Code theme variables
    assert.match(html, /Content-Security-Policy/);
    assert.match(html, /script-src 'nonce-[^']+'/);
    assert.match(html, /--vscode-editorWidget-background/);
    assert.match(html, /--vscode-button-background/);
    assert.match(html, /justify-content:\s*center/);
    assert.match(html, /align-items:\s*center/);

    // Viewport-bounded flex column keeps header & footer buttons visible even when bottom panel is open
    assert.match(html, /max-height:\s*calc\(100vh - 24px\)/);
    assert.match(html, /min-height:\s*0/);
    assert.match(html, /flex-shrink:\s*0/);

    // Escapes hostile HTML
    assert.ok(!html.includes('<img src=x onerror=alert(1)>'), 'Raw hostile HTML must be escaped');
    assert.ok(html.includes('&lt;img src=x onerror=alert(1)&gt;'));

    // Full command and metadata rendered without truncation
    assert.ok(html.includes('dev-container'));
    assert.ok(html.includes('/home/frappe/bench-data'));
    assert.ok(html.includes('--module frappe.tests.test_api --case TestApi'));
    assert.ok(html.includes('Run Tests'));
    assert.ok(html.includes('Cancel'));
});

test('renderApprovalDialogHtml caps long preview lists with overflow counter', () => {
    const many = Array.from({ length: 14 }, (_, idx) => ({
        label: `app.tests.test_${idx}`,
        description: `--module app.tests.test_${idx}`,
    }));
    const html = renderApprovalDialogHtml(
        {
            title: 'Confirm Test Run',
            confirmLabel: 'Run Tests',
            previewItems: many,
            maxPreviewItems: 5,
        },
        'vscode-webview://test-csp',
    );
    assert.ok(html.includes('app.tests.test_0'));
    assert.ok(html.includes('app.tests.test_4'));
    assert.ok(!html.includes('app.tests.test_5'));
    assert.match(html, /9 more/);
});

test('renderApprovalProgressHtml and renderApprovalErrorHtml render reusable live-progress and error views with strict CSP', () => {
    const progressHtml = renderApprovalProgressHtml(
        {
            title: 'Installing Dev Test Requirements',
            statusText: 'Running bench setup requirements --dev…',
            commandPreview: 'bench setup requirements --dev',
            initialLog: 'Collecting responses <ok>\n',
            cancellable: true,
        },
        'vscode-webview://test-csp',
    );
    assert.match(progressHtml, /script-src 'nonce-[^']+'/);
    assert.match(progressHtml, /--vscode-progressBar-background/);
    assert.ok(progressHtml.includes('Installing Dev Test Requirements'));
    assert.ok(progressHtml.includes('Collecting responses &lt;ok&gt;'));
    assert.ok(progressHtml.includes('appendLog'));
    assert.ok(progressHtml.includes('Cancel'));

    const errHtml = renderApprovalErrorHtml(
        {
            title: 'Failed to Install Dev Requirements',
            message: 'Process exited with code 1 <fatal>',
            logTail: 'ERROR: Could not find package',
        },
        'vscode-webview://test-csp',
    );
    assert.match(errHtml, /script-src 'nonce-[^']+'/);
    assert.ok(errHtml.includes('Process exited with code 1 &lt;fatal&gt;'));
    assert.ok(errHtml.includes('ERROR: Could not find package'));
    assert.ok(errHtml.includes('Close'));
});

test('parseApprovalDialogMessage validates closed message envelope strictly', () => {
    assert.equal(parseApprovalDialogMessage({ type: ApprovalDialogAction.Approve }), ApprovalDialogAction.Approve);
    assert.equal(parseApprovalDialogMessage({ type: ApprovalDialogAction.Cancel }), ApprovalDialogAction.Cancel);
    assert.equal(parseApprovalDialogMessage({ type: 'unknown' }), undefined);
    assert.equal(parseApprovalDialogMessage({ type: 'approve', extra: 1 }), undefined);
    assert.equal(parseApprovalDialogMessage(null), undefined);
});
