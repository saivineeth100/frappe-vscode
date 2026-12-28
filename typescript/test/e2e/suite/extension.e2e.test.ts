import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';

async function waitFor<T>(
    label: string,
    predicate: () => Promise<T | undefined> | T | undefined,
    timeoutMs: number = 30_000,
    intervalMs: number = 250,
): Promise<T> {
    const deadline = Date.now() + timeoutMs;
    let lastError: unknown;
    while (Date.now() < deadline) {
        try {
            const value = await predicate();
            if (value !== undefined) {
                return value;
            }
        } catch (err) {
            lastError = err;
        }
        await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }
    throw new Error(
        `Timed out after ${timeoutMs}ms waiting for ${label}${lastError ? ` (last error: ${lastError})` : ''}`,
    );
}

suite('Frappe VS Code - Real Extension Host E2E Integration Suite', () => {
    const benchDir = process.env.FRAPPE_E2E_BENCH!;
    const repoRoot = process.env.FRAPPE_E2E_REPO_ROOT!;

    suiteSetup(async () => {
        assert.ok(benchDir && fs.existsSync(benchDir), `Expected FRAPPE_E2E_BENCH fixture directory: ${benchDir}`);
        assert.ok(repoRoot && fs.existsSync(repoRoot), `Expected FRAPPE_E2E_REPO_ROOT directory: ${repoRoot}`);

        const ext = vscode.extensions.getExtension('saivineeth.frappe-vscode');
        assert.ok(ext, 'Expected saivineeth.frappe-vscode extension to be discovered by Extension Host');
        await ext.activate();
        assert.equal(ext.isActive, true, 'Extension must activate cleanly');
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('registers every command contributed in package.json inside the real Extension Host', async () => {
        const pkgPath = path.join(repoRoot, 'package.json');
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')) as {
            contributes: { commands: Array<{ command: string }> };
        };
        const contributedCommands = pkg.contributes.commands.map((c) => c.command);
        assert.ok(
            contributedCommands.length >= 50,
            `Expected >= 50 contributed commands, got ${contributedCommands.length}`,
        );

        const registered = new Set(await vscode.commands.getCommands(true));
        const missing = contributedCommands.filter((cmd) => !registered.has(cmd));
        assert.deepEqual(missing, [], `Missing registered commands in Extension Host: ${missing.join(', ')}`);
    });

    test('starts real Python LSP server, indexes bench, and publishes diagnostics & code actions', async () => {
        const pyPath = path.join(
            benchDir,
            'apps',
            'demo_app',
            'demo_app',
            'demo_app',
            'doctype',
            'demo_item',
            'demo_item.py',
        );
        const doc = await vscode.workspace.openTextDocument(vscode.Uri.file(pyPath));
        await vscode.window.showTextDocument(doc);

        const diagnostics = await waitFor(
            'frappe-vscode diagnostics on demo_item.py',
            () => {
                const diags = vscode.languages.getDiagnostics(doc.uri).filter((d) => d.source === 'frappe');
                return diags.length > 0 ? diags : undefined;
            },
            40_000,
            300,
        );

        const codes = diagnostics.map((d) =>
            typeof d.code === 'object' && d.code !== null ? String(d.code.value) : String(d.code ?? ''),
        );
        assert.ok(
            codes.includes('FR-SEC-001') && codes.includes('FR-DT-001'),
            `Expected both FR-SEC-001 and FR-DT-001 from live LSP server, got: ${JSON.stringify(codes)}`,
        );

        const firstDiag = diagnostics[0];
        const actions = await waitFor(
            'LSP code actions on demo_item.py',
            async () => {
                const res = await vscode.commands.executeCommand<Array<vscode.CodeAction | vscode.Command>>(
                    'vscode.executeCodeActionProvider',
                    doc.uri,
                    firstDiag.range,
                );
                return Array.isArray(res) ? res : undefined;
            },
            15_000,
            300,
        );
        assert.ok(Array.isArray(actions), 'executeCodeActionProvider must return an array');
    });

    test('provides live LSP hover, completions, JSON/patches document symbols, and patches.txt diagnostics', async () => {
        const pyPath = path.join(
            benchDir,
            'apps',
            'demo_app',
            'demo_app',
            'demo_app',
            'doctype',
            'demo_item',
            'demo_item.py',
        );
        const pyDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(pyPath));
        await vscode.window.showTextDocument(pyDoc);

        // Position inside "Demo Item" in frappe.get_all("Demo Item", ...)
        const targetOffset = pyDoc.getText().indexOf('Demo Item') + 2;
        const pos = pyDoc.positionAt(targetOffset);

        const hovers = await waitFor(
            'LSP hover on Demo Item',
            async () => {
                const result = await vscode.commands.executeCommand<vscode.Hover[]>(
                    'vscode.executeHoverProvider',
                    pyDoc.uri,
                    pos,
                );
                return result && result.length > 0 ? result : undefined;
            },
            20_000,
            300,
        );
        const hoverText = hovers
            .flatMap((h) => h.contents)
            .map((c) => (typeof c === 'string' ? c : c.value))
            .join('\n');
        assert.ok(hoverText.includes('Demo Item'), `Expected DocType hover for Demo Item, got: ${hoverText}`);

        const completions = await vscode.commands.executeCommand<vscode.CompletionList>(
            'vscode.executeCompletionItemProvider',
            pyDoc.uri,
            pos,
            '"',
        );
        assert.ok(completions && Array.isArray(completions.items), 'Expected CompletionList from live LSP server');
        const dtLabels = completions.items.map((i) => (typeof i.label === 'string' ? i.label : i.label.label));
        assert.ok(
            dtLabels.includes('Demo Item'),
            `Expected 'Demo Item' completion inside quotes, got: ${JSON.stringify(dtLabels)}`,
        );

        // Verify quoted-string ("..." and '...') completions for DocTypes, fields, dict-docs, 4-tuple filters & JS
        const snippetPy = path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'completion_e2e.py');
        const snippetSrc = [
            'import frappe',
            'frappe.get_all("")',
            "frappe.get_all('')",
            'frappe.get_all("Demo Item", fields=[""])',
            'frappe.get_doc({"doctype": "Demo Item", ""})',
            'frappe.get_all("Demo Item", filters=[[""]])',
            '',
        ].join('\n');
        fs.writeFileSync(snippetPy, snippetSrc, 'utf-8');
        const snipDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(snippetPy));
        await vscode.window.showTextDocument(snipDoc);

        const checkQuoted = async (
            doc: vscode.TextDocument,
            line: number,
            needle: string,
            trigger: string,
            expected: string[],
        ) => {
            const lineText = doc.lineAt(line).text;
            const col = lineText.indexOf(needle) + 1;
            assert.ok(col > 0, `Could not find ${needle} on line ${line}: ${lineText}`);
            const p = new vscode.Position(line, col);
            const list = await waitFor(
                `completions for ${needle} on line ${line}`,
                async () => {
                    const res = await vscode.commands.executeCommand<vscode.CompletionList>(
                        'vscode.executeCompletionItemProvider',
                        doc.uri,
                        p,
                        trigger,
                    );
                    return res && res.items.length > 0 ? res : undefined;
                },
                15_000,
                300,
            );
            const labels = list.items.map((i) => (typeof i.label === 'string' ? i.label : i.label.label));
            for (const exp of expected) {
                assert.ok(
                    labels.includes(exp),
                    `Expected '${exp}' inside ${needle} on line ${line}, got: ${JSON.stringify(labels)}`,
                );
                const item = list.items.find((i) => (typeof i.label === 'string' ? i.label : i.label.label) === exp)!;
                const ins = typeof item.insertText === 'string' ? item.insertText : (item.insertText?.value ?? exp);
                assert.ok(
                    !ins.startsWith('"') && !ins.startsWith("'"),
                    `Expected quote-safe insertText for '${exp}', got: ${JSON.stringify(ins)}`,
                );
            }
        };

        await checkQuoted(snipDoc, 1, '""', '"', ['Demo Item', 'User']);
        await checkQuoted(snipDoc, 2, "''", "'", ['Demo Item', 'User']);
        await checkQuoted(snipDoc, 3, '""', '"', ['item_code', 'amount']);
        await checkQuoted(snipDoc, 4, '""}', '"', ['item_code', 'amount']);
        await checkQuoted(snipDoc, 5, '""', '"', ['item_code', 'User']);

        // Verify CodeLenses on demo_item.py, demo_item.json, and demo_item.js
        const checkCodeLenses = async (doc: vscode.TextDocument, expectedSubstrings: string[]) => {
            const lenses = await waitFor(
                `CodeLenses on ${path.basename(doc.fileName)}`,
                async () => {
                    const res = await vscode.commands.executeCommand<vscode.CodeLens[]>(
                        'vscode.executeCodeLensProvider',
                        doc.uri,
                    );
                    return Array.isArray(res) && res.length > 0 ? res : undefined;
                },
                15_000,
                300,
            );
            const titles = lenses.map((l) => l.command?.title ?? '');
            for (const sub of expectedSubstrings) {
                assert.ok(
                    titles.some((t) => t.includes(sub)),
                    `Expected CodeLens containing '${sub}' on ${path.basename(doc.fileName)}, got: ${JSON.stringify(titles)}`,
                );
            }
        };

        await checkCodeLenses(pyDoc, ['Frappe Hooks (Demo Item):', 'py usage']);

        // Verify Frappe Document Outline (F082) on DocType JSON schema
        const jsonPath = path.join(
            benchDir,
            'apps',
            'demo_app',
            'demo_app',
            'demo_app',
            'doctype',
            'demo_item',
            'demo_item.json',
        );
        const jsonDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(jsonPath));
        await vscode.window.showTextDocument(jsonDoc);
        const jsonSymbols = await waitFor(
            'LSP DocumentSymbols on demo_item.json',
            async () => {
                const res = await vscode.commands.executeCommand<
                    Array<vscode.DocumentSymbol | vscode.SymbolInformation>
                >('vscode.executeDocumentSymbolProvider', jsonDoc.uri);
                return Array.isArray(res) && res.length > 0 ? res : undefined;
            },
            15_000,
            300,
        );
        assert.ok(jsonSymbols.length > 0, 'Expected Frappe DocumentSymbol outline entries on demo_item.json');
        await checkCodeLenses(jsonDoc, ['Frappe Hooks (Demo Item):', 'py usage']);

        // Verify quoted-string JS completions & CodeLenses on demo_item.js
        const jsPath = path.join(
            benchDir,
            'apps',
            'demo_app',
            'demo_app',
            'demo_app',
            'doctype',
            'demo_item',
            'demo_item.js',
        );
        const jsDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(jsPath));
        await vscode.window.showTextDocument(jsDoc);
        const jsSnippetPath = path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'completion_e2e.js');
        fs.writeFileSync(
            jsSnippetPath,
            [
                'frappe.ui.form.on("")',
                'frappe.db.get_list("Demo Item", { fields: [""] })',
                'frappe.ui.form.on("Demo Item", { refresh(frm) { frm.set_value("", 1); } });',
                '',
            ].join('\n'),
            'utf-8',
        );
        const jsSnipDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(jsSnippetPath));
        await vscode.window.showTextDocument(jsSnipDoc);
        await checkQuoted(jsSnipDoc, 0, '""', '"', ['Demo Item', 'User']);
        await checkQuoted(jsSnipDoc, 1, '""', '"', ['item_code', 'amount']);
        await checkQuoted(jsSnipDoc, 2, '""', '"', ['item_code', 'amount']);
        await checkCodeLenses(jsDoc, ['Frappe Hooks (Demo Item):', 'py usage']);

        // Verify patches.txt diagnostics from live LSP server:
        // FR-PT-001 = Invalid registered patch, FR-PT-002 = Duplicate patch registration in patches.txt
        const patchesPath = path.join(benchDir, 'apps', 'demo_app', 'demo_app', 'patches.txt');
        const patchesDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(patchesPath));
        await vscode.window.showTextDocument(patchesDoc);

        const patchDiags = await waitFor(
            'frappe-vscode diagnostics on patches.txt',
            () => {
                const diags = vscode.languages.getDiagnostics(patchesDoc.uri).filter((d) => d.source === 'frappe');
                return diags.length > 0 ? diags : undefined;
            },
            20_000,
            300,
        );
        const patchCodes = patchDiags.map((d) =>
            typeof d.code === 'object' && d.code !== null ? String(d.code.value) : String(d.code ?? ''),
        );
        assert.ok(
            patchCodes.includes('FR-PT-001'),
            `Expected FR-PT-001 (Invalid registered patch) on patches.txt, got: ${JSON.stringify(patchCodes)}`,
        );
        assert.ok(
            patchCodes.includes('FR-PT-002'),
            `Expected FR-PT-002 (Duplicate patch registration in patches.txt), got: ${JSON.stringify(patchCodes)}`,
        );
    });

    test('opens .frappenb notebook cleanly via registered serializer without executing cells', async () => {
        const nbPath = path.join(benchDir, 'sample.frappenb');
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

    test('opens Bench Dashboard, DocType Inspector, DocType Graph, Site Workbench, and Static SQL Preview cleanly', async () => {
        const pyPath = path.join(
            benchDir,
            'apps',
            'demo_app',
            'demo_app',
            'demo_app',
            'doctype',
            'demo_item',
            'demo_item.py',
        );
        const pyDoc = await vscode.workspace.openTextDocument(vscode.Uri.file(pyPath));
        const editor = await vscode.window.showTextDocument(pyDoc);

        // Place cursor on the frappe.get_all(...) line for Static SQL Preview (F068)
        const sqlLine = pyDoc
            .getText()
            .split(/\r?\n/)
            .findIndex((l) => l.includes('frappe.get_all('));
        assert.ok(sqlLine >= 0, 'Fixture demo_item.py must contain a frappe.get_all call');
        editor.selection = new vscode.Selection(sqlLine, 16, sqlLine, 16);

        await vscode.commands.executeCommand('frappe-vscode.previewStaticSql', 'mariadb');
        const mdDocs = vscode.workspace.textDocuments.filter((d) => d.languageId === 'markdown');
        const previewDoc = mdDocs.find((d) => d.getText().includes('tabDemo Item'));
        assert.ok(
            previewDoc,
            `frappe-vscode.previewStaticSql must open a markdown preview containing generated SQL for tabDemo Item. active=${vscode.window.activeTextEditor?.document.uri.toString()} mdDocs=${JSON.stringify(mdDocs.map((d) => d.getText().slice(0, 300)))}`,
        );

        await vscode.commands.executeCommand('frappe-vscode.showBenchDashboard');
        await vscode.commands.executeCommand('frappe-vscode.openDocTypeInspector', 'Demo Item');
        await vscode.commands.executeCommand('frappe-vscode.showDocTypeGraph', 'Demo Item');
        // Exercise Explorer view/item/context TreeNode-shaped arguments as well as string arguments
        await vscode.commands.executeCommand('frappe-vscode.peekRecords', {
            entityName: 'Demo Item',
            label: 'Demo Item',
        });
        await vscode.commands.executeCommand('frappe-vscode.compareSiteMetadata', {
            entityName: 'Demo Item',
            label: 'Demo Item',
        });
        await vscode.commands.executeCommand(
            'frappe-vscode.openEndpointWorkbench',
            'demo_app.demo_app.api.get_demo_summary',
        );

        assert.ok(vscode.window.tabGroups.all.length > 0, 'Webview panels and editor tabs should open cleanly');
    });
});
