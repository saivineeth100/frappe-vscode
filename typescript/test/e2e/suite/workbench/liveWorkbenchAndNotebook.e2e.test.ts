import * as assert from 'node:assert/strict';
import * as http from 'node:http';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv } from '../_helpers';

function httpGetJson(url: string): Promise<{ status: number; body: Record<string, unknown> }> {
    return new Promise((resolve, reject) => {
        const req = http.get(url, { timeout: 10_000 }, (res) => {
            const chunks: Buffer[] = [];
            res.on('data', (c) => chunks.push(Buffer.from(c)));
            res.on('end', () => {
                const raw = Buffer.concat(chunks).toString('utf-8');
                try {
                    resolve({ status: res.statusCode ?? 0, body: JSON.parse(raw) as Record<string, unknown> });
                } catch (err) {
                    reject(new Error(`Non-JSON response (${res.statusCode}): ${raw.slice(0, 300)} (${err})`));
                }
            });
        });
        req.on('error', reject);
        req.on('timeout', () => req.destroy(new Error(`Timed out GET ${url}`)));
    });
}

suite('Workbench - .frappenb Notebooks & Live-Site Workbench (MariaDB + bench serve)', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('opens .frappenb notebook cleanly via registered serializer without executing cells and creates new notebook', async () => {
        const nbPath = path.join(env.benchDir, 'sample.frappenb');
        const nbDoc = await vscode.workspace.openNotebookDocument(vscode.Uri.file(nbPath));
        assert.equal(nbDoc.notebookType, 'frappe-vscode.notebook');
        assert.equal(nbDoc.cellCount, 2);
        assert.equal(nbDoc.cellAt(0).document.languageId, 'python');
        assert.equal(nbDoc.cellAt(0).outputs.length, 0, 'Opening a .frappenb notebook must never execute cells');
        assert.equal(nbDoc.cellAt(1).kind, vscode.NotebookCellKind.Markup);

        await vscode.commands.executeCommand('frappe-vscode.newSiteNotebook');
        const created = vscode.workspace.notebookDocuments.find(
            (doc) => doc.notebookType === 'frappe-vscode.notebook' && doc.isUntitled,
        );
        assert.ok(created, 'frappe-vscode.newSiteNotebook must create an untitled frappe-vscode.notebook document');
        assert.equal(created.cellCount, 2, 'New Site Notebook starter template must include 2 cells');
        const introCell = created.cellAt(0);
        const codeCell = created.cellAt(1);
        assert.equal(introCell.kind, vscode.NotebookCellKind.Markup);
        assert.equal(introCell.document.languageId, 'markdown');
        assert.ok(introCell.document.getText().includes('# Frappe Site Notebook'));
        assert.equal(introCell.outputs.length, 0);
        assert.equal(codeCell.kind, vscode.NotebookCellKind.Code);
        assert.equal(codeCell.document.languageId, 'python');
        assert.ok(codeCell.document.getText().includes('frappe.get_list'));
        assert.ok(
            !codeCell.document.getText().includes(env.siteName),
            'Starter notebook cell must never hardcode active site name',
        );
        assert.equal(codeCell.outputs.length, 0);
    });

    test('opens Site Workbench modes and runs real MariaDB peekRecords, compareMetadata & live bench serve endpoint', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        // Open all 3 workbench modes with TreeNode-shaped and string arguments; must reuse a single panel
        await vscode.commands.executeCommand('frappe-vscode.peekRecords', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.compareSiteMetadata', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.openEndpointWorkbench', 'e2e_demo.api.public_ping');
        const workbenchTabs = vscode.window.tabGroups.all
            .flatMap((g) => g.tabs)
            .filter((t) => t.label === 'Frappe Live-Site Workbench');
        assert.equal(
            workbenchTabs.length,
            1,
            `Expected single reused Frappe Live-Site Workbench tab, found ${workbenchTabs.length}`,
        );

        // Real live read against MariaDB via confirmed LSP route
        const peekRes = await client.sendRequest<{
            ok: boolean;
            rows?: Array<{ item_code?: string; name?: string }>;
            start?: number;
            byte_length?: number;
            error?: string;
        }>('frappe/live/peekRecords', {
            site: env.siteName,
            doctype: 'E2E Demo Item',
            fields: ['name', 'item_code', 'amount'],
            limit: 10,
            start: 0,
            execute: true,
            userConfirmed: true,
        });
        assert.equal(peekRes.ok, true, `Expected live peekRecords to succeed: ${JSON.stringify(peekRes)}`);
        assert.equal(peekRes.start, 0);
        assert.equal(typeof peekRes.byte_length, 'number');
        assert.ok(
            (peekRes.rows ?? []).some((r) => r.item_code === 'E2E-ITEM-001' || r.name === 'E2E-ITEM-001'),
            `Expected seeded E2E-ITEM-001 row from real MariaDB, got: ${JSON.stringify(peekRes.rows)}`,
        );

        // Real live metadata diff against MariaDB
        const cmpRes = await client.sendRequest<{
            ok: boolean;
            diffs?: unknown[];
            summary?: Record<string, unknown>;
            error?: string;
        }>('frappe/live/compareMetadata', {
            site: env.siteName,
            doctype: 'E2E Demo Item',
            execute: true,
            userConfirmed: true,
        });
        assert.equal(cmpRes.ok, true, `Expected live compareMetadata to succeed: ${JSON.stringify(cmpRes)}`);
        assert.ok(Array.isArray(cmpRes.diffs), 'compareMetadata must return diffs array for MetadataDiffTab');

        // Prepare endpoint + verify live bench serve responds to whitelisted guest endpoint
        const prepRes = await client.sendRequest<{
            ok: boolean;
            url?: string;
            resolved_endpoint?: string;
            override_targets?: string[];
        }>('frappe/live/prepareEndpoint', {
            origin: env.webOrigin,
            site: env.siteName,
            principal: 'Guest',
            dottedEndpoint: 'e2e_demo.api.public_ping',
            verb: 'GET',
        });
        assert.equal(prepRes.ok, true, `Expected prepareEndpoint ok: ${JSON.stringify(prepRes)}`);
        assert.ok(prepRes.url?.endsWith('/api/method/e2e_demo.api.public_ping'));

        const httpRes = await httpGetJson(prepRes.url!);
        assert.equal(httpRes.status, 200);
        const msg = httpRes.body.message as { status?: string; app?: string } | undefined;
        assert.equal(msg?.status, 'pong');
        assert.equal(msg?.app, 'e2e_demo');
    });
});
