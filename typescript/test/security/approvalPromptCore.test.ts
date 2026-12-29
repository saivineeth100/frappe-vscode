import assert from 'node:assert/strict';
import test from 'node:test';
import {
    ApprovalDialogAction,
    ApprovalInputKind,
    parseApprovalDialogMessage,
    parseApprovalFormMessage,
    renderApprovalDialogHtml,
    renderApprovalErrorHtml,
    renderApprovalProgressHtml,
    renderApprovalResultHtml,
} from '../../src/common/approvalPromptCore.ts';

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

test('renderApprovalDialogHtml renders inline input fields and validation errors with escaping', () => {
    const html = renderApprovalDialogHtml(
        {
            title: 'Execute frappe.apps.set_app_as_default',
            confirmLabel: 'Proceed',
            inputs: [
                {
                    name: 'app_name',
                    label: 'app_name <script>x</script>',
                    hint: 'str · required',
                    placeholder: 'Enter app_name',
                    required: true,
                    value: 'erpnext" onmouseover="alert(1)',
                },
            ],
            validationError: 'Missing required <b>app_name</b>',
        },
        'vscode-webview://test-csp',
    );
    assert.match(html, /script-src 'nonce-[^']+'/);
    assert.ok(!html.includes('<script>x</script>'));
    assert.ok(html.includes('&lt;script&gt;x&lt;/script&gt;'));
    assert.ok(!html.includes('erpnext" onmouseover="alert(1)'));
    assert.ok(html.includes('&quot;'));
    assert.ok(!html.includes('<b>app_name</b>'));
    assert.ok(html.includes('Missing required &lt;b&gt;app_name&lt;/b&gt;'));
    assert.match(html, /name="app_name"/);
    assert.match(html, /class="error-banner"/);
});

test('parseApprovalFormMessage strictly validates declared input keys and string values', () => {
    const allowed = new Set(['app_name', 'limit']);
    assert.deepEqual(parseApprovalFormMessage({ type: 'approve', values: { app_name: 'erpnext' } }, allowed), {
        action: ApprovalDialogAction.Approve,
        values: { app_name: 'erpnext' },
    });
    assert.deepEqual(parseApprovalFormMessage({ type: 'cancel' }, allowed), {
        action: ApprovalDialogAction.Cancel,
    });
    assert.equal(parseApprovalFormMessage({ type: 'approve', values: { extra: 'x' } }, allowed), undefined);
    assert.equal(parseApprovalFormMessage({ type: 'approve', values: { app_name: 123 } }, allowed), undefined);
    assert.equal(parseApprovalFormMessage({ type: 'approve', extra: 1 }, allowed), undefined);
    assert.equal(parseApprovalFormMessage(null, allowed), undefined);
});

test('renderApprovalResultHtml renders response output, empty placeholder, truncation note, and strict CSP', () => {
    const withOutput = renderApprovalResultHtml(
        {
            title: 'bench execute succeeded',
            summary: 'frappe.apps.set_app_as_default on site1.local',
            commandPreview: 'bench --site site1.local execute frappe.apps.set_app_as_default',
            output: '{"ok": true, "msg": "<hi>"}',
            omittedBytes: 256,
        },
        'vscode-webview://test-csp',
    );
    assert.match(withOutput, /script-src 'nonce-[^']+'/);
    assert.ok(!withOutput.includes('<hi>'));
    assert.ok(withOutput.includes('&lt;hi&gt;'));
    assert.match(withOutput, /256 bytes omitted/);
    assert.ok(withOutput.includes('Close'));

    const empty = renderApprovalResultHtml(
        {
            title: 'bench execute succeeded',
            output: '',
        },
        'vscode-webview://test-csp',
    );
    assert.match(empty, /\(no output returned\)/);
});

test('renderApprovalDialogHtml supports checkbox, select, password, number, textarea, and extraAction', () => {
    const html = renderApprovalDialogHtml(
        {
            title: 'Run bench deploy',
            confirmLabel: 'Proceed',
            extraAction: { id: ApprovalDialogAction.Terminal, label: 'Run in Terminal' },
            inputs: [
                { name: 'dry_run', label: 'dry_run', kind: ApprovalInputKind.Checkbox, checked: true },
                {
                    name: 'mode',
                    label: 'mode',
                    kind: ApprovalInputKind.Select,
                    options: [
                        { label: 'on', value: 'on' },
                        { label: 'off <x>', value: 'off <x>' },
                    ],
                    value: 'on',
                },
                { name: 'password', label: 'password', kind: ApprovalInputKind.Password, required: true },
                {
                    name: 'workers',
                    label: 'workers',
                    kind: ApprovalInputKind.Number,
                    min: 1,
                    max: 16,
                    step: '1',
                    value: '4',
                },
                { name: 'tags', label: 'tags', kind: ApprovalInputKind.Textarea, value: 'a\nb' },
            ],
        },
        'vscode-webview://test-csp',
    );
    assert.match(html, /type="checkbox"[^>]*checked/);
    assert.match(html, /<select[^>]*name="mode"/);
    assert.ok(html.includes('&lt;x&gt;'));
    assert.ok(!html.includes('off <x>'));
    assert.match(html, /name="password"[^>]*type="password"/);
    assert.match(html, /name="workers"[^>]*type="number"[^>]*min="1"[^>]*max="16"[^>]*step="1"/);
    assert.match(html, /<textarea[^>]*name="tags"/);
    assert.ok(html.includes('id="btn-terminal"'));
    assert.ok(html.includes('Run in Terminal'));
    assert.ok(html.includes("el.type === 'checkbox'"));
});

test('parseApprovalFormMessage accepts terminal extraAction with validated field values', () => {
    const allowed = new Set(['state', 'dry_run']);
    assert.deepEqual(
        parseApprovalFormMessage({ type: 'terminal', values: { state: 'on', dry_run: 'true' } }, allowed),
        { action: ApprovalDialogAction.Terminal, values: { state: 'on', dry_run: 'true' } },
    );
    assert.equal(parseApprovalFormMessage({ type: 'terminal', values: { bad: 'x' } }, allowed), undefined);
    assert.equal(parseApprovalDialogMessage({ type: ApprovalDialogAction.Terminal }), ApprovalDialogAction.Terminal);
});

test('renderApprovalDialogHtml renders infoActionLabel link and parseApprovalFormMessage accepts info action', () => {
    const html = renderApprovalDialogHtml(
        {
            title: 'bench migrate',
            confirmLabel: 'Proceed',
            infoActionLabel: 'View Command Info →',
        },
        'vscode-webview://test',
    );
    assert.ok(html.includes('id="btn-info"'));
    assert.ok(html.includes('View Command Info →'));
    assert.deepEqual(parseApprovalFormMessage({ type: 'info' }, new Set()), { action: ApprovalDialogAction.Info });
    assert.equal(parseApprovalFormMessage({ type: 'info', extra: 1 }, new Set()), undefined);
    assert.equal(parseApprovalDialogMessage({ type: ApprovalDialogAction.Info }), ApprovalDialogAction.Info);
});
