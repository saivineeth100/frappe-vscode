import * as assert from 'node:assert/strict';
import * as cp from 'node:child_process';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as os from 'node:os';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { useE2eLifecycle, waitForSingleWebviewTab } from '../_helpers';

function extractIsolatedHarness(repoRoot: string): string {
    const src = fs.readFileSync(path.join(repoRoot, 'typescript', 'src', 'notebook', 'frappeNotebookCore.ts'), 'utf8');
    const match = src.match(/export const ISOLATED_CELL_HARNESS = `([\s\S]*?)`\.trim\(\);/);
    assert.ok(match, 'Could not locate ISOLATED_CELL_HARNESS in frappeNotebookCore.ts');
    return match[1]
        .replace('${JSON.stringify(FRAPPE_NB_RESULT_MARKER)}', JSON.stringify('__FRAPPE_NB_RESULT__:'))
        .replace('${JSON.stringify(FRAPPE_NB_ERROR_MARKER)}', JSON.stringify('__FRAPPE_NB_ERROR__:'))
        .trim();
}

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
    const ctx = useE2eLifecycle({ withWebServer: true });
    const { env } = ctx;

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
        assert.ok(introCell.document.getText().includes('Table / Chart / JSON'));
        assert.ok(introCell.document.getText().includes('display('));
        assert.equal(introCell.outputs.length, 0);
        assert.equal(codeCell.kind, vscode.NotebookCellKind.Code);
        assert.equal(codeCell.document.languageId, 'python');
        assert.ok(codeCell.document.getText().includes('import frappe'), 'Starter cell must include import frappe');
        assert.ok(codeCell.document.getText().includes('frappe.get_list'));
        assert.ok(
            !codeCell.document.getText().includes(env.siteName),
            'Starter notebook cell must never hardcode active site name',
        );
        assert.equal(codeCell.outputs.length, 0);
    });

    test('registers notebook renderer bundle, export/revoke commands, and strips outputs on serializer round-trip', async () => {
        const commands = new Set(await vscode.commands.getCommands(true));
        assert.ok(commands.has('frappe-vscode.exportSiteNotebook'), 'exportSiteNotebook must be registered');
        assert.ok(commands.has('frappe-vscode.revokeNotebookSession'), 'revokeNotebookSession must be registered');
        await vscode.commands.executeCommand('frappe-vscode.revokeNotebookSession');

        const ext = vscode.extensions.getExtension('saivineeth.frappe-vscode');
        assert.ok(ext, 'Expected saivineeth.frappe-vscode extension to be loaded');
        const pkg = ext.packageJSON as {
            contributes?: {
                notebookRenderer?: Array<{
                    id: string;
                    entrypoint: string;
                    mimeTypes: string[];
                    requiresMessaging?: string;
                }>;
            };
        };
        const renderer = (pkg.contributes?.notebookRenderer ?? []).find((r) => r.id === 'frappe-vscode.table-renderer');
        assert.ok(renderer, 'Expected frappe-vscode.table-renderer contribution');
        assert.deepEqual(renderer.mimeTypes, ['application/vnd.frappe-vscode.table+json']);
        assert.equal(renderer.requiresMessaging, 'never');
        const entryFile = path.join(ext.extensionPath, renderer.entrypoint);
        assert.ok(fs.existsSync(entryFile), `Renderer bundle missing at ${entryFile}`);

        // Verify serializer writes strictly {version:1, cells:[{id,language,source}]} with zero outputs/secrets
        const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-nb-e2e-'));
        try {
            const target = path.join(tmpDir, 'roundtrip.frappenb');
            fs.writeFileSync(
                target,
                JSON.stringify({
                    version: 1,
                    site: env.siteName,
                    secret: 'should_not_survive',
                    cells: [
                        { id: 'c1', language: 'markdown', source: '# Notes', outputs: ['leaked'] },
                        { id: 'c2', language: 'python', source: 'import frappe\n1 + 1', outputs: ['leaked2'] },
                    ],
                }),
                'utf8',
            );
            const doc = await vscode.workspace.openNotebookDocument(vscode.Uri.file(target));
            assert.equal(doc.cellCount, 2);
            assert.equal(doc.cellAt(0).outputs.length, 0);
            assert.equal(doc.cellAt(1).outputs.length, 0);
            const edit = new vscode.WorkspaceEdit();
            edit.set(doc.uri, [vscode.NotebookEdit.updateCellMetadata(0, { id: 'c1', leaked: 'strip_me' })]);
            assert.equal(await vscode.workspace.applyEdit(edit), true);
            await doc.save();
            const saved = JSON.parse(fs.readFileSync(target, 'utf8')) as {
                version: number;
                cells: Array<Record<string, unknown>>;
            } & Record<string, unknown>;
            assert.equal(saved.version, 1);
            assert.equal('site' in saved, false, 'Serializer must never persist site binding');
            assert.equal('secret' in saved, false, 'Serializer must never persist extra metadata');
            for (const cell of saved.cells) {
                assert.deepEqual(Object.keys(cell).sort(), ['id', 'language', 'source']);
            }
        } finally {
            fs.rmSync(tmpDir, { recursive: true, force: true });
        }
    });

    test('executes notebook harness against real MariaDB site for records, SQL tuples, get_doc, and display()', function () {
        const harnessFile = path.join(env.repoRoot, 'typescript', 'src', 'notebook', 'frappeNotebookCore.ts');
        if (!fs.existsSync(harnessFile)) {
            this.skip();
        }
        const harness = extractIsolatedHarness(env.repoRoot);
        const cellCode = [
            'import frappe',
            'display(frappe.db.sql("SELECT name, item_code FROM `tabE2E Demo Item` LIMIT 5"), title="SQL", columns=["name", "item_code"])',
            'display(frappe.get_doc("E2E Demo Item", "E2E-ITEM-001"), title="Doc")',
            'frappe.get_list("E2E Demo Item", fields=["name", "item_code", "amount"], limit_page_length=10)',
        ].join('\n');
        const proc = cp.spawnSync(env.pythonExe, ['-c', harness, env.siteName], {
            cwd: path.join(env.benchDir, 'sites'),
            input: cellCode,
            encoding: 'utf8',
            timeout: 20_000,
        });
        assert.equal(proc.status, 0, `Harness failed against real site: ${proc.stderr || proc.stdout}`);
        const envelopes = proc.stdout
            .split(/\r?\n/)
            .filter((ln) => ln.startsWith('__FRAPPE_NB_RESULT__:'))
            .map(
                (ln) =>
                    JSON.parse(ln.slice('__FRAPPE_NB_RESULT__:'.length)) as {
                        kind: string;
                        table: { shape: string; title?: string; columns: Array<{ name: string }>; rows: unknown[][] };
                    },
            );
        assert.equal(envelopes.length, 3, `Expected 3 structured outputs (2 display + trailing), got: ${proc.stdout}`);
        assert.equal(envelopes[0].table.shape, 'tuples');
        assert.equal(envelopes[0].table.title, 'SQL');
        assert.equal(envelopes[1].table.shape, 'key-value');
        assert.equal(envelopes[1].table.title, 'Doc');
        assert.equal(envelopes[2].table.shape, 'records');
        assert.ok(
            envelopes[2].table.rows.some((r) => r.includes('E2E-ITEM-001')),
            `Expected seeded E2E-ITEM-001 in real MariaDB notebook table: ${JSON.stringify(envelopes[2].table)}`,
        );
    });

    test('opens Site Workbench modes and runs real MariaDB peekRecords, compareMetadata & live bench serve endpoint', async () => {
        const client = ctx.client;

        // Open all 3 workbench modes with TreeNode-shaped and string arguments; must reuse a single panel
        await vscode.commands.executeCommand('frappe-vscode.peekRecords', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await waitForSingleWebviewTab('Frappe Live-Site Workbench');
        await vscode.commands.executeCommand('frappe-vscode.compareSiteMetadata', {
            entityName: 'E2E Demo Item',
            label: 'E2E Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.openEndpointWorkbench', 'e2e_demo.api.public_ping');
        await waitForSingleWebviewTab('Frappe Live-Site Workbench');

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
