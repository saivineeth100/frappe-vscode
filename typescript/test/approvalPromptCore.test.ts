import assert from 'node:assert/strict';
import test from 'node:test';
import {
    ApprovalItemRole,
    buildApprovalQuickPickModel,
    resolveApprovalSelection,
} from '../src/common/approvalPromptCore.ts';

test('buildApprovalQuickPickModel constructs themed QuickPick action & context items without native modal', () => {
    const model = buildApprovalQuickPickModel({
        title: 'Run Frappe Tests on site1.local',
        confirmLabel: 'Run Tests',
        confirmIcon: 'play',
        cancelLabel: 'Cancel',
        summary: 'Run 2 test invocation(s)',
        contextFacts: [
            { label: 'Host', value: 'local' },
            { label: 'Site', value: 'site1.local' },
            { label: 'Bench', value: '/workspace/bench' },
            { label: 'Frappe', value: 'v15' },
        ],
        commandPreview: 'bench --site site1.local --verbose run-tests --app erpnext --module erpnext.tests.test_a',
        previewItems: [
            { label: 'erpnext.tests.test_a::TestA', description: '--case TestA --test test_one' },
            { label: 'erpnext.tests.test_b', description: '--module erpnext.tests.test_b' },
        ],
    });

    assert.equal(model.title, 'Run Frappe Tests on site1.local');
    assert.match(model.placeholder, /site1\.local/);
    assert.match(model.placeholder, /v15/);

    const confirmItem = model.items.find((i) => i.role === ApprovalItemRole.Confirm);
    const cancelItem = model.items.find((i) => i.role === ApprovalItemRole.Cancel);
    const infoItems = model.items.filter((i) => i.role === ApprovalItemRole.Info);

    assert.ok(confirmItem, 'Expected Confirm action item');
    assert.equal(confirmItem.label, '$(play) Run Tests');
    assert.match(confirmItem.detail ?? '', /run-tests/);

    assert.ok(cancelItem, 'Expected Cancel action item');
    assert.equal(cancelItem.label, '$(close) Cancel');

    assert.equal(infoItems.length, 2);
    assert.equal(resolveApprovalSelection(confirmItem), 'approve');
    assert.equal(resolveApprovalSelection(cancelItem), 'cancel');
    assert.equal(resolveApprovalSelection(infoItems[0]), 'ignore');
    assert.equal(resolveApprovalSelection(undefined), 'cancel');
});

test('buildApprovalQuickPickModel truncates long preview lists with overflow indicator', () => {
    const many = Array.from({ length: 15 }, (_, idx) => ({
        label: `app.tests.test_${idx}`,
        description: `--module app.tests.test_${idx}`,
    }));
    const model = buildApprovalQuickPickModel({
        title: 'Confirm Test Run',
        confirmLabel: 'Run Tests',
        previewItems: many,
        maxPreviewItems: 5,
    });

    const infoItems = model.items.filter((i) => i.role === ApprovalItemRole.Info);
    assert.equal(infoItems.length, 6);
    assert.match(infoItems[5].label, /10 more/);
});
