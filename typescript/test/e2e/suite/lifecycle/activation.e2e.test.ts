import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv, openAndShow, waitFor } from '../_helpers';

suite('Lifecycle - Activation, Commands, Restart & App Toggles', () => {
    const env = getE2eEnv();

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('activates cleanly against real Frappe Bench and registers all contributed commands', async () => {
        const api = await activateAndWaitForReady();
        assert.equal(api.getActiveBenchRoot(), env.benchDir);
        assert.equal(api.getActiveSite(), env.siteName);

        const ext = vscode.extensions.getExtension('saivineeth.frappe-vscode');
        assert.ok(ext, 'Expected saivineeth.frappe-vscode extension instance');
        const resolvedExtPath = path.resolve(ext.extensionPath);
        const resolvedRepoRoot = path.resolve(env.repoRoot);
        if (env.mode === 'packaged') {
            assert.notEqual(
                resolvedExtPath,
                resolvedRepoRoot,
                'Packaged E2E mode must load the unpacked VSIX, not the workspace checkout',
            );
            assert.ok(fs.existsSync(path.join(resolvedExtPath, 'dist', 'extension.js')));
            assert.ok(fs.existsSync(path.join(resolvedExtPath, 'python', 'lsp_server.py')));
            assert.ok(fs.existsSync(path.join(resolvedExtPath, 'bundled', 'libs')));
            assert.ok(fs.existsSync(path.join(resolvedExtPath, 'bundled', 'native', 'manifest.json')));
            assert.equal(
                fs.existsSync(path.join(resolvedExtPath, 'typescript')),
                false,
                'Packaged VSIX must not contain typescript/ sources',
            );
            assert.equal(
                fs.existsSync(path.join(resolvedExtPath, 'node_modules')),
                false,
                'Packaged VSIX must not contain node_modules/',
            );
        } else {
            assert.equal(resolvedExtPath, resolvedRepoRoot);
        }

        const requiredWebviewAssets = [
            path.join('dist', 'webview', 'frappe-webview.js'),
            path.join('dist', 'webview', 'frappe-webview.css'),
            path.join('dist', 'webview', 'view-bench-dashboard.js'),
            path.join('dist', 'webview', 'view-doctype-inspector.js'),
            path.join('dist', 'webview', 'view-doctype-graph.js'),
            path.join('dist', 'webview', 'view-site-workbench.js'),
        ];
        for (const relAsset of requiredWebviewAssets) {
            assert.ok(
                fs.existsSync(path.join(resolvedExtPath, relAsset)),
                `Active extension payload missing required React webview asset: ${relAsset}`,
            );
        }

        const pkgPath = path.join(resolvedExtPath, 'package.json');
        const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')) as {
            contributes: { commands: Array<{ command: string }> };
        };
        const contributedCommands = pkg.contributes.commands.map((c) => c.command);
        assert.ok(
            contributedCommands.length >= 58,
            `Expected >= 58 contributed commands, got ${contributedCommands.length}`,
        );

        const registered = new Set(await vscode.commands.getCommands(true));
        const missing = contributedCommands.filter((cmd) => !registered.has(cmd));
        assert.deepEqual(missing, [], `Missing registered commands in Extension Host: ${missing.join(', ')}`);
        assert.ok(
            registered.has('frappe-vscode.switchSite'),
            'frappe-vscode.switchSite must be registered for notebook cell status bar site switching',
        );

        const helper = api.getTreeViewHelper()!;
        assert.ok(helper.lastAppCount >= 2, `Expected >= 2 real apps (frappe + e2e_demo), got ${helper.lastAppCount}`);
        assert.ok(helper.lastDocTypeCount >= 50, `Expected real Frappe core DocTypes, got ${helper.lastDocTypeCount}`);
    });

    test('executes showLogs and refreshApps cleanly on live server', async () => {
        await activateAndWaitForReady();
        await vscode.commands.executeCommand('frappe-vscode.showLogs');
        await vscode.commands.executeCommand('frappe-vscode.refreshApps');
    });

    test('honors frappe-vscode.lsp.disabledApps dynamically and restores features on re-enable', async () => {
        await activateAndWaitForReady();
        const pyPath = path.join(env.e2eAppPkg, 'e2e_demo', 'doctype', 'e2e_demo_item', 'e2e_demo_item.py');
        const { doc } = await openAndShow(pyPath);
        const targetOffset = doc.getText().indexOf('E2E Demo Item') + 2;
        const pos = doc.positionAt(targetOffset);

        // Confirm hover works when e2e_demo is enabled
        const beforeHovers = await waitFor('initial hover before disabling e2e_demo', async () => {
            const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                'vscode.executeHoverProvider',
                doc.uri,
                pos,
            );
            return res && res.length > 0 ? res : undefined;
        });
        assert.ok(beforeHovers.length > 0);

        const cfg = vscode.workspace.getConfiguration('frappe-vscode');
        try {
            await cfg.update('lsp.disabledApps', ['e2e_demo'], vscode.ConfigurationTarget.Global);
            await waitFor(
                'hover suppressed when e2e_demo is in lsp.disabledApps',
                async () => {
                    const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                        'vscode.executeHoverProvider',
                        doc.uri,
                        pos,
                    );
                    const text = (res ?? [])
                        .flatMap((h) => h.contents)
                        .map((c) => (typeof c === 'string' ? c : c.value))
                        .join('\n');
                    return !text.includes('E2E Demo Item') ? true : undefined;
                },
                15_000,
                300,
            );
        } finally {
            await cfg.update('lsp.disabledApps', [], vscode.ConfigurationTarget.Global);
        }

        // Confirm hover returns after re-enabling
        const afterHovers = await waitFor('hover restored after re-enabling e2e_demo', async () => {
            const res = await vscode.commands.executeCommand<vscode.Hover[]>(
                'vscode.executeHoverProvider',
                doc.uri,
                pos,
            );
            const text = (res ?? [])
                .flatMap((h) => h.contents)
                .map((c) => (typeof c === 'string' ? c : c.value))
                .join('\n');
            return text.includes('E2E Demo Item') ? res : undefined;
        });
        assert.ok(afterHovers.length > 0);
    });

    test('restarts language server cleanly via frappe-vscode.restart and resumes serving requests', async () => {
        const api = await activateAndWaitForReady();
        await vscode.commands.executeCommand('frappe-vscode.restart');
        await waitFor(
            'LSP client running and re-initialized after restart',
            () => {
                const client = api.getClient();
                const helper = api.getTreeViewHelper();
                return client?.isRunning() && helper?.serverInitialized && !helper.isSourceIndexing ? true : undefined;
            },
            60_000,
            400,
        );
    });
});
