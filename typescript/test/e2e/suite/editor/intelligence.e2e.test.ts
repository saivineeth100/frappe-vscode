import * as assert from 'node:assert/strict';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv, openAndShow, waitFor, withTempBenchFile } from '../_helpers';

suite('Editor - Language Intelligence (Completions, Hover, Navigation, Symbols, CodeLens, Inlays, Tokens)', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    async function assertQuotedCompletions(
        doc: vscode.TextDocument,
        line: number,
        needle: string,
        trigger: string | undefined,
        expected: string[],
        cursorOffsetInNeedle = 1,
    ): Promise<void> {
        const lineText = doc.lineAt(line).text;
        const startIdx = lineText.indexOf(needle);
        assert.ok(startIdx >= 0, `Could not find ${needle} on line ${line}: ${lineText}`);
        const pos = new vscode.Position(line, startIdx + cursorOffsetInNeedle);
        const list = await waitFor(
            `completions for ${needle} on line ${line}`,
            async () => {
                const res = await vscode.commands.executeCommand<vscode.CompletionList>(
                    'vscode.executeCompletionItemProvider',
                    doc.uri,
                    pos,
                    trigger,
                );
                return res && res.items.length > 0 ? res : undefined;
            },
            20_000,
            300,
        );
        const labels = list.items.map((i) => (typeof i.label === 'string' ? i.label : i.label.label));
        for (const exp of expected) {
            assert.ok(
                labels.includes(exp),
                `Expected '${exp}' inside ${needle} on line ${line}, got: ${JSON.stringify(labels.slice(0, 30))}`,
            );
            const item = list.items.find((i) => (typeof i.label === 'string' ? i.label : i.label.label) === exp)!;
            const ins = typeof item.insertText === 'string' ? item.insertText : (item.insertText?.value ?? exp);
            assert.ok(
                !ins.startsWith('"') && !ins.startsWith("'"),
                `Expected quote-safe insertText for '${exp}', got: ${JSON.stringify(ins)}`,
            );
        }
    }

    test('provides Python & JS completions for real Frappe core DocTypes, custom fields, dict-docs, filters & forms', async () => {
        const pyTemp = path.join(env.e2eAppPkg, '_e2e_tmp_completions.py');
        const pySrc = [
            'import frappe',
            'frappe.get_all("")',
            'frappe.get_all("E2E")',
            "frappe.get_all('Use')",
            'frappe.get_all("E2E Demo Item", fields=[""])',
            'frappe.get_doc({"doctype": "E2E Demo Item", ""})',
            'frappe.get_all("E2E Demo Item", filters=[["E2E Demo Item", ""]])',
            '',
        ].join('\n');

        await withTempBenchFile(pyTemp, pySrc, async (_fp, doc) => {
            await assertQuotedCompletions(doc, 1, '""', '"', ['Access Log', 'Activity Log']);
            await assertQuotedCompletions(doc, 2, '"E2E"', undefined, ['E2E Demo Item'], 4);
            await assertQuotedCompletions(doc, 3, "'Use'", undefined, ['User'], 4);
            await assertQuotedCompletions(doc, 4, '""', '"', ['item_code', 'amount', 'custom_priority']);
            await assertQuotedCompletions(doc, 5, '""}', '"', ['item_code', 'amount', 'custom_priority']);
            await assertQuotedCompletions(doc, 6, '""', '"', ['item_code', 'amount', 'custom_priority']);
        });

        const jsTemp = path.join(env.e2eAppPkg, '_e2e_tmp_completions.js');
        const jsSrc = [
            'frappe.ui.form.on("E2E")',
            'frappe.db.get_list("E2E Demo Item", { fields: [""] })',
            'frappe.ui.form.on("E2E Demo Item", { refresh(frm) { frm.set_value("", 1); } });',
            '',
        ].join('\n');

        await withTempBenchFile(jsTemp, jsSrc, async (_fp, doc) => {
            await assertQuotedCompletions(doc, 0, '"E2E"', undefined, ['E2E Demo Item'], 4);
            await assertQuotedCompletions(doc, 1, '""', '"', ['item_code', 'amount', 'custom_priority']);
            await assertQuotedCompletions(doc, 2, '""', '"', ['item_code', 'amount', 'custom_priority']);
        });
    });

    test('provides Hover (DocType, API, cron in hooks.py) and Signature Help', async () => {
        const pyPath = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item', 'e2e_demo_item.py');
        const { doc } = await openAndShow(pyPath);

        // Hover on "E2E Demo Item"
        const dtOffset = doc.getText().indexOf('E2E Demo Item') + 3;
        const dtHovers = await waitFor('DocType hover on E2E Demo Item', async () => {
            const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                'vscode.executeHoverProvider',
                doc.uri,
                doc.positionAt(dtOffset),
            );
            return res && res.length > 0 ? res : undefined;
        });
        const dtText = dtHovers
            .flatMap((h) => h.contents)
            .map((c) => (typeof c === 'string' ? c : c.value))
            .join('\n');
        assert.ok(dtText.includes('E2E Demo Item'), `Expected DocType hover, got: ${dtText}`);

        // Signature help inside frappe.get_all(...)
        const callOffset = doc.getText().indexOf('frappe.get_all(') + 'frappe.get_all('.length + 1;
        const sigHelp = await waitFor('SignatureHelp on frappe.get_all', async () => {
            const res = await vscode.commands.executeCommand<vscode.SignatureHelp>(
                'vscode.executeSignatureHelpProvider',
                doc.uri,
                doc.positionAt(callOffset),
            );
            return res && res.signatures.length > 0 ? res : undefined;
        });
        assert.ok(sigHelp.signatures.length > 0, 'Expected SignatureHelp for frappe.get_all');

        // Cron hover in hooks.py
        const hooksPath = path.join(env.e2eAppPkg, 'hooks.py');
        const { doc: hooksDoc } = await openAndShow(hooksPath);
        const cronOffset = hooksDoc.getText().indexOf('*/15 * * * *') + 2;
        const cronHovers = await waitFor('Cron hover in hooks.py', async () => {
            const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                'vscode.executeHoverProvider',
                hooksDoc.uri,
                hooksDoc.positionAt(cronOffset),
            );
            return res && res.length > 0 ? res : undefined;
        });
        const cronText = cronHovers
            .flatMap((h) => h.contents)
            .map((c) => (typeof c === 'string' ? c : c.value))
            .join('\n');
        assert.match(cronText, /15 minutes|Cron/i, `Expected cron schedule hover, got: ${cronText}`);
    });

    test('provides Go-to-Definition and Find References for DocTypes and hooks', async () => {
        const pyPath = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item', 'e2e_demo_item.py');
        const { doc } = await openAndShow(pyPath);
        const dtPos = doc.positionAt(doc.getText().indexOf('E2E Demo Item') + 2);

        const defs = await waitFor('Go-to-Definition on E2E Demo Item', async () => {
            const res = await vscode.commands.executeCommand<Array<vscode.Location | vscode.LocationLink>>(
                'vscode.executeDefinitionProvider',
                doc.uri,
                dtPos,
            );
            return res && res.length > 0 ? res : undefined;
        });
        const defPaths = defs.map((d) => ('targetUri' in d ? d.targetUri.fsPath : d.uri.fsPath));
        assert.ok(
            defPaths.some((p) => p.endsWith('e2e_demo_item.json') || p.endsWith('e2e_demo_item.py')),
            `Expected definition pointing to e2e_demo_item, got: ${JSON.stringify(defPaths)}`,
        );

        const refs = await waitFor('Find References on E2E Demo Item', async () => {
            const res = await vscode.commands.executeCommand<vscode.Location[]>(
                'vscode.executeReferenceProvider',
                doc.uri,
                dtPos,
            );
            return res && res.length > 0 ? res : undefined;
        });
        assert.ok(refs.length >= 2, `Expected >= 2 references for E2E Demo Item, got ${refs.length}`);

        // Hook dotted target Go-to-Definition in hooks.py
        const hooksPath = path.join(env.e2eAppPkg, 'hooks.py');
        const { doc: hooksDoc } = await openAndShow(hooksPath);
        const hookTargetOffset = hooksDoc.getText().indexOf('e2e_demo.api.get_demo_summary') + 5;
        const hookDefs = await waitFor('Go-to-Definition on hook target', async () => {
            const res = await vscode.commands.executeCommand<Array<vscode.Location | vscode.LocationLink>>(
                'vscode.executeDefinitionProvider',
                hooksDoc.uri,
                hooksDoc.positionAt(hookTargetOffset),
            );
            return res && res.length > 0 ? res : undefined;
        });
        const hookPaths = hookDefs.map((d) => ('targetUri' in d ? d.targetUri.fsPath : d.uri.fsPath));
        assert.ok(
            hookPaths.some((p) => p.endsWith('api.py')),
            `Expected hook target definition in api.py, got: ${JSON.stringify(hookPaths)}`,
        );
    });

    test('provides Document Symbols, Folding Ranges, CodeLenses, Inlay Hints, and Semantic Tokens', async () => {
        const dtDir = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item');
        const pyDoc = (await openAndShow(path.join(dtDir, 'e2e_demo_item.py'))).doc;
        const jsonDoc = (await openAndShow(path.join(dtDir, 'e2e_demo_item.json'))).doc;
        const jsDoc = (await openAndShow(path.join(dtDir, 'e2e_demo_item.js'))).doc;

        // Document Symbols on DocType JSON
        const jsonSymbols = await waitFor('DocumentSymbols on e2e_demo_item.json', async () => {
            const res = await vscode.commands.executeCommand<Array<vscode.DocumentSymbol | vscode.SymbolInformation>>(
                'vscode.executeDocumentSymbolProvider',
                jsonDoc.uri,
            );
            return Array.isArray(res) && res.length > 0 ? res : undefined;
        });
        assert.ok(jsonSymbols.length > 0);

        // Folding Ranges on DocType JSON
        const folds = await vscode.commands.executeCommand<vscode.FoldingRange[]>(
            'vscode.executeFoldingRangeProvider',
            jsonDoc.uri,
        );
        assert.ok(Array.isArray(folds) && folds.length > 0, 'Expected folding ranges on DocType JSON');

        // CodeLenses on .py, .json, .js
        for (const doc of [pyDoc, jsonDoc, jsDoc]) {
            const lenses = await waitFor(`CodeLenses on ${path.basename(doc.fileName)}`, async () => {
                const res = await vscode.commands.executeCommand<vscode.CodeLens[]>(
                    'vscode.executeCodeLensProvider',
                    doc.uri,
                );
                return Array.isArray(res) && res.length > 0 ? res : undefined;
            });
            const titles = lenses.map((l) => l.command?.title ?? '');
            assert.ok(
                titles.some((t) => t.includes('Frappe Hooks (E2E Demo Item):')),
                `Expected Frappe Hooks CodeLens on ${path.basename(doc.fileName)}, got: ${JSON.stringify(titles)}`,
            );
        }

        // Inlay Hints on bound DocType variable
        const inlayTemp = path.join(env.e2eAppPkg, '_e2e_tmp_inlays.py');
        const inlaySrc = [
            'import frappe',
            'def inspect():',
            '    doc = frappe.get_doc("E2E Demo Item", "E2E-ITEM-001")',
            '    return doc.item_code',
            '',
        ].join('\n');
        await withTempBenchFile(inlayTemp, inlaySrc, async (_fp, doc) => {
            const fullRange = new vscode.Range(0, 0, doc.lineCount, 0);
            const hints = await waitFor('InlayHints on bound DocType variable', async () => {
                const res = await vscode.commands.executeCommand<vscode.InlayHint[]>(
                    'vscode.executeInlayHintProvider',
                    doc.uri,
                    fullRange,
                );
                return Array.isArray(res) && res.length > 0 ? res : undefined;
            });
            const hintLabels = hints.map((h) =>
                typeof h.label === 'string' ? h.label : h.label.map((p) => p.value).join(''),
            );
            assert.ok(
                hintLabels.some((l) => l.includes('E2E Demo Item')),
                `Expected E2E Demo Item inlay hint, got: ${JSON.stringify(hintLabels)}`,
            );
        });

        // Semantic Tokens on api.py (frappeWhitelisted / frappeGuest) & e2e_demo_item.py (frappeDocType / frappeField)
        const apiPath = path.join(env.e2eAppPkg, 'api.py');
        const { doc: apiDoc } = await openAndShow(apiPath);
        const tokens = await waitFor('SemanticTokens on api.py', async () => {
            const res = await vscode.commands.executeCommand<vscode.SemanticTokens>(
                'vscode.provideDocumentSemanticTokens',
                apiDoc.uri,
            );
            return res && res.data.length > 0 ? res : undefined;
        });
        assert.ok(tokens.data.length >= 5, `Expected semantic tokens on api.py, got length ${tokens.data.length}`);
    });
});
