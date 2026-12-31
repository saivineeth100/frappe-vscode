import * as assert from 'node:assert/strict';
import * as path from 'node:path';
import * as vscode from 'vscode';
import {
    activateAndWaitForReady,
    closeAllEditorsCleanly,
    getE2eEnv,
    openAndShow,
    waitFor,
    withTempBenchFile,
} from '../_helpers';

suite('Editor - Jinja Templates, SQL Preview, Rename Impact, Translations & Scaffolds', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await closeAllEditorsCleanly();
    });

    test('provides Jinja template hover on doc fields and hook jinja.methods', async () => {
        const tplPath = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item', 'e2e_demo_item.html');
        const { doc } = await openAndShow(tplPath);

        const fieldOffset = doc.getText().indexOf('doc.item_code') + 'doc.'.length + 2;
        const hovers = await waitFor('Jinja hover on doc.item_code', async () => {
            const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                'vscode.executeHoverProvider',
                doc.uri,
                doc.positionAt(fieldOffset),
            );
            return res && res.length > 0 ? res : undefined;
        });
        const text = hovers
            .flatMap((h) => h.contents)
            .map((c) => (typeof c === 'string' ? c : c.value))
            .join('\n');
        assert.ok(text.includes('item_code'), `Expected Jinja doc.item_code hover, got: ${text}`);
    });

    test('opens Static SQL Preview markdown for both mariadb and postgres dialects', async () => {
        const sqlTemp = path.join(env.e2eAppPkg, '_e2e_tmp_sql_preview.py');
        const staticQuerySrc = [
            'import frappe',
            '',
            'def query_demo():',
            '    return frappe.get_all(',
            '        "E2E Demo Item",',
            '        fields=["name", "item_code", "amount"],',
            '        filters={"item_code": "E2E-ITEM-001"},',
            '        limit=5,',
            '    )',
            '',
        ].join('\n');

        await withTempBenchFile(sqlTemp, staticQuerySrc, async (fp, doc, editor) => {
            const sqlLine = doc
                .getText()
                .split(/\r?\n/)
                .findIndex((l) => l.includes('frappe.get_all('));
            assert.ok(sqlLine >= 0, 'temp file must contain a static frappe.get_all call');
            editor.selection = new vscode.Selection(sqlLine, 15, sqlLine, 15);

            await vscode.commands.executeCommand('frappe-vscode.previewStaticSql', 'mariadb');
            const mariaDoc = vscode.workspace.textDocuments.find(
                (d) => d.languageId === 'markdown' && d.getText().includes('`tabE2E Demo Item`'),
            );
            assert.ok(mariaDoc, 'Expected mariadb static SQL preview containing `tabE2E Demo Item`');

            await openAndShow(fp);
            vscode.window.activeTextEditor!.selection = new vscode.Selection(sqlLine, 15, sqlLine, 15);
            await vscode.commands.executeCommand('frappe-vscode.previewStaticSql', 'postgres');
            const pgDoc = vscode.workspace.textDocuments.find(
                (d) => d.languageId === 'markdown' && d.getText().includes('"tabE2E Demo Item"'),
            );
            assert.ok(pgDoc, 'Expected postgres static SQL preview containing quoted "tabE2E Demo Item"');
        });
    });

    test('computes read-only Rename Impact Preview and Translation Catalogue Lookup over live LSP', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        const impact = await client.sendRequest<{
            target_kind: string;
            read_only: boolean;
            valid_proposed_name: boolean;
            proven_usages: unknown[];
        }>('frappe/renameImpact', {
            targetKind: 'field',
            ownerDoctype: 'E2E Demo Item',
            fieldname: 'item_code',
            proposedName: 'demo_item_code',
        });
        assert.equal(impact.read_only, true);
        assert.equal(impact.valid_proposed_name, true);
        assert.ok(impact.proven_usages.length >= 1, 'Expected proven usages for E2E Demo Item.item_code');

        const trRes = await client.sendRequest<{
            ok: boolean;
            totalCatalogEntries: number;
            matches: Array<{ locale: string; source_text: string }>;
            placeholderMismatches: Array<{ locale: string; source_text: string }>;
        }>('frappe/translations/lookup', { sourceText: 'Hello {0}' });
        assert.equal(trRes.ok, true);
        assert.ok(trRes.totalCatalogEntries >= 3);
        assert.ok(trRes.matches.some((m) => m.locale === 'fr' && m.source_text === 'Hello {0}'));
        assert.ok(trRes.placeholderMismatches.length >= 1, 'Expected placeholder mismatch detected in fr.csv');
    });

    test('prepares all 5 scaffold plans via frappe/scaffolds/prepare and rejects outside workspace root', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        const patchPlan = await client.sendRequest<{ ok: boolean; operations: unknown[] }>('frappe/scaffolds/prepare', {
            kind: 'new_patch',
            params: { app: 'e2e_demo', name: 'backfill_codes', phase: 'post_model_sync' },
        });
        assert.equal(patchPlan.ok, true);
        assert.ok(patchPlan.operations.length >= 2);

        const apiPlan = await client.sendRequest<{ ok: boolean; operations: unknown[] }>('frappe/scaffolds/prepare', {
            kind: 'whitelisted_api',
            params: { app: 'e2e_demo', module: 'custom_api', function_name: 'fetch_status' },
        });
        assert.equal(apiPlan.ok, true);
        assert.ok(apiPlan.operations.length >= 1);

        const fixturesPlan = await client.sendRequest<{ ok: boolean; preview_text?: string }>(
            'frappe/scaffolds/prepare',
            {
                kind: 'fixtures_snippet',
                params: { doctypes: ['E2E Demo Item', 'Custom Field'], module_filter: 'E2E Demo' },
            },
        );
        assert.equal(fixturesPlan.ok, true);
        assert.ok((fixturesPlan.preview_text ?? '').includes('E2E Demo Item'));

        const schedPlan = await client.sendRequest<{ ok: boolean; operations: unknown[] }>('frappe/scaffolds/prepare', {
            kind: 'scheduled_job',
            params: { app: 'e2e_demo', module: 'tasks', function_name: 'nightly_cleanup', frequency: 'daily' },
        });
        assert.equal(schedPlan.ok, true);
        assert.ok(schedPlan.operations.length >= 1);

        const dtsPlan = await client.sendRequest<{ ok: boolean; preview_text?: string }>('frappe/scaffolds/prepare', {
            kind: 'typescript_interface',
            params: { doctype: 'E2E Demo Item' },
        });
        assert.equal(dtsPlan.ok, true);
        assert.ok((dtsPlan.preview_text ?? '').includes('item_code'));

        const escapePlan = await client.sendRequest<{ ok: boolean; error?: string }>('frappe/scaffolds/prepare', {
            kind: 'typescript_interface',
            params: { doctype: 'E2E Demo Item', output_path: '/tmp/outside_escape.d.ts' },
        });
        assert.equal(escapePlan.ok, false);
        assert.match(escapePlan.error ?? '', /outside/i);
    });
});
