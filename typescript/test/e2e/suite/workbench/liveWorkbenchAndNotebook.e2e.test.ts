import * as assert from 'node:assert/strict';
import type { ChildProcess } from 'node:child_process';
import * as http from 'node:http';
import * as path from 'node:path';
import * as vscode from 'vscode';
import {
    activateAndWaitForReady,
    closeAllEditorsCleanly,
    ensureLiveBenchWebServer,
    getE2eEnv,
    stopBenchWebServer,
} from '../_helpers';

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
    let webServerChild: ChildProcess | undefined;

    suiteSetup(async () => {
        await activateAndWaitForReady();
        const live = await ensureLiveBenchWebServer(env.benchDir, env.webOrigin);
        webServerChild = live.child;
    });

    suiteTeardown(async () => {
        stopBenchWebServer(webServerChild);
        webServerChild = undefined;
        await closeAllEditorsCleanly();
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
    });

    test('opens Site Workbench modes and runs real MariaDB peekRecords, compareMetadata & live bench serve endpoint', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        // Open all 3 workbench modes with TreeNode-shaped and string arguments
        await vscode.commands.executeCommand('frappe-vscode.peekRecords', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.compareSiteMetadata', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.openEndpointWorkbench', 'e2e_demo.api.public_ping');
        assert.ok(vscode.window.tabGroups.all.length > 0);

        // Real live read against MariaDB via confirmed LSP route
        const peekRes = await client.sendRequest<{
            ok: boolean;
            rows?: Array<{ item_code?: string; name?: string }>;
            error?: string;
        }>('frappe/live/peekRecords', {
            site: env.siteName,
            doctype: 'E2E Demo Item',
            fields: ['name', 'item_code', 'amount'],
            limit: 10,
            execute: true,
            userConfirmed: true,
        });
        assert.equal(peekRes.ok, true, `Expected live peekRecords to succeed: ${JSON.stringify(peekRes)}`);
        assert.ok(
            (peekRes.rows ?? []).some((r) => r.item_code === 'E2E-ITEM-001' || r.name === 'E2E-ITEM-001'),
            `Expected seeded E2E-ITEM-001 row from real MariaDB, got: ${JSON.stringify(peekRes.rows)}`,
        );

        // Real live metadata diff against MariaDB
        const cmpRes = await client.sendRequest<{ ok: boolean; error?: string }>('frappe/live/compareMetadata', {
            site: env.siteName,
            doctype: 'E2E Demo Item',
            execute: true,
            userConfirmed: true,
        });
        assert.equal(cmpRes.ok, true, `Expected live compareMetadata to succeed: ${JSON.stringify(cmpRes)}`);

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
