import * as assert from 'node:assert/strict';
import * as path from 'node:path';
import * as vscode from 'vscode';
import {
    activateAndWaitForReady,
    getDiagnosticCodes,
    getE2eEnv,
    openAndShow,
    waitFor,
    withTempBenchFile,
} from '../_helpers';

suite('Diagnostics - Live Rules, Suppression, CodeActions, Fix All & Policy Settings', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.workspace
            .getConfiguration('frappe-vscode')
            .update('diagnostics.enabled', true, vscode.ConfigurationTarget.Global);
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('publishes live Python diagnostics (FR-SEC-001, FR-DT-001), honors inline # frappe-ignore, and provides CodeActions', async () => {
        const diagTemp = path.join(env.e2eAppPkg, '_e2e_tmp_diags.py');
        const badSrc = [
            'import frappe',
            '',
            'def run(code: str):',
            '    bad_sql = frappe.db.sql(f"SELECT name FROM `tabE2E Demo Item` WHERE item_code = \'{code}\'")',
            '    missing = frappe.get_value("NonExistentE2EDocType", "x", "name")',
            '    return bad_sql, missing',
            '',
        ].join('\n');

        await withTempBenchFile(diagTemp, badSrc, async (_fp, doc, editor) => {
            const codes = await waitFor(
                'FR-SEC-001 and FR-DT-001 diagnostics on _e2e_tmp_diags.py',
                () => {
                    const found = getDiagnosticCodes(doc.uri);
                    return found.includes('FR-SEC-001') && found.includes('FR-DT-001') ? found : undefined;
                },
                30_000,
                300,
            );
            assert.ok(codes.includes('FR-SEC-001'));
            assert.ok(codes.includes('FR-DT-001'));

            const secDiag = vscode.languages
                .getDiagnostics(doc.uri)
                .find(
                    (d) =>
                        d.source === 'frappe' &&
                        String(typeof d.code === 'object' ? d.code.value : d.code) === 'FR-SEC-001',
                )!;
            const actions = await waitFor('CodeActions for FR-SEC-001', async () => {
                const res = await vscode.commands.executeCommand<Array<vscode.CodeAction | vscode.Command>>(
                    'vscode.executeCodeActionProvider',
                    doc.uri,
                    secDiag.range,
                );
                return Array.isArray(res) && res.length > 0 ? res : undefined;
            });
            assert.ok(actions.length > 0);

            // Live unsaved edit adding inline suppression clears FR-DT-001 immediately
            const missingLine = doc
                .getText()
                .split(/\r?\n/)
                .findIndex((l) => l.includes('NonExistentE2EDocType'));
            await editor.edit((eb) => {
                const endPos = doc.lineAt(missingLine).range.end;
                eb.insert(endPos, '  # frappe-ignore: FR-DT-001');
            });

            await waitFor(
                'FR-DT-001 suppressed by inline # frappe-ignore',
                () => {
                    const updated = getDiagnosticCodes(doc.uri);
                    return !updated.includes('FR-DT-001') && updated.includes('FR-SEC-001') ? true : undefined;
                },
                20_000,
                300,
            );
        });
    });

    test('applies safe-local quick fixes via frappe-vscode.fixAllDiagnostics', async () => {
        const fixTemp = path.join(env.e2eAppPkg, '_e2e_tmp_fixall.py');
        const fixableSrc = [
            'import frappe',
            '',
            'def read_setting():',
            '    return frappe.db.get_value("E2E Demo Settings", None, "default_prefix")',
            '',
        ].join('\n');

        await withTempBenchFile(fixTemp, fixableSrc, async (_fp, doc) => {
            await waitFor(
                'FR-DT-004 diagnostic on Single DocType get_value',
                () => {
                    const codes = getDiagnosticCodes(doc.uri);
                    return codes.includes('FR-DT-004') ? codes : undefined;
                },
                25_000,
                300,
            );

            await vscode.commands.executeCommand('frappe-vscode.fixAllDiagnostics');
            await waitFor(
                'fixAllDiagnostics rewrites frappe.db.get_value to get_single_value',
                () => (doc.getText().includes('get_single_value') ? true : undefined),
                15_000,
                250,
            );
            assert.ok(doc.getText().includes('get_single_value'));
        });
    });

    test('publishes diagnostics on unsaved patches.txt (FR-PT-001, FR-PT-002) and restores cleanly', async () => {
        const patchesPath = path.join(env.e2eAppPkg, 'patches.txt');
        const { doc, editor } = await openAndShow(patchesPath);
        const originalText = doc.getText();
        const brokenPatches = [
            '[pre_model_sync]',
            'e2e_demo.patches.v1_0.nonexistent_patch',
            '[post_model_sync]',
            'e2e_demo.patches.v1_0.nonexistent_patch',
            '',
        ].join('\n');

        try {
            const fullRange = new vscode.Range(0, 0, doc.lineCount, 0);
            await editor.edit((eb) => eb.replace(fullRange, brokenPatches));
            const patchCodes = await waitFor(
                'FR-PT-001 and FR-PT-002 on unsaved patches.txt',
                () => {
                    const codes = getDiagnosticCodes(doc.uri);
                    return codes.includes('FR-PT-001') && codes.includes('FR-PT-002') ? codes : undefined;
                },
                25_000,
                300,
            );
            assert.ok(patchCodes.includes('FR-PT-001'));
            assert.ok(patchCodes.includes('FR-PT-002'));
        } finally {
            const restoreRange = new vscode.Range(0, 0, doc.lineCount, 0);
            await editor.edit((eb) => eb.replace(restoreRange, originalText));
            await doc.save();
        }
    });

    test('toggles diagnostics.enabled setting and runs workspace validation & cancellation commands', async () => {
        const diagTemp = path.join(env.e2eAppPkg, '_e2e_tmp_toggle.py');
        const badSrc = 'import frappe\ndef f():\n    return frappe.get_value("MissingToggleDT", "1", "name")\n';

        await withTempBenchFile(diagTemp, badSrc, async (_fp, doc) => {
            await waitFor('FR-DT-001 before disabling diagnostics', () =>
                getDiagnosticCodes(doc.uri).includes('FR-DT-001') ? true : undefined,
            );

            const cfg = vscode.workspace.getConfiguration('frappe-vscode');
            try {
                await cfg.update('diagnostics.enabled', false, vscode.ConfigurationTarget.Global);
                await waitFor(
                    'diagnostics cleared when diagnostics.enabled is false',
                    () => (getDiagnosticCodes(doc.uri).length === 0 ? true : undefined),
                    20_000,
                    300,
                );
            } finally {
                await cfg.update('diagnostics.enabled', true, vscode.ConfigurationTarget.Global);
            }

            await waitFor(
                'FR-DT-001 restored when diagnostics.enabled is true',
                () => (getDiagnosticCodes(doc.uri).includes('FR-DT-001') ? true : undefined),
                20_000,
                300,
            );
        });

        await vscode.commands.executeCommand('frappe-vscode.validateWorkspace');
        await vscode.commands.executeCommand('frappe-vscode.cancelWorkspaceValidation');
    });
});
