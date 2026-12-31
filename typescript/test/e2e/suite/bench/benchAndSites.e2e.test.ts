import * as assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { activateAndWaitForReady, getE2eEnv } from '../_helpers';

suite('Bench - Dashboard, Sites, Backups & Real Non-Destructive Bench Commands', () => {
    const env = getE2eEnv();

    suiteSetup(async () => {
        await activateAndWaitForReady();
    });

    suiteTeardown(async () => {
        await vscode.commands.executeCommand('workbench.action.closeAllEditors');
    });

    test('discovers real bench site(s) via frappe/availableSites and verifies real backup artifacts exist', async () => {
        const api = await activateAndWaitForReady();
        const client = api.getClient()!;

        const siteInfo = await client.sendRequest<{ sites?: string[]; defaultSite?: string }>(
            'frappe/availableSites',
            {},
        );
        assert.ok(Array.isArray(siteInfo.sites) && siteInfo.sites.includes(env.siteName), JSON.stringify(siteInfo));
        assert.equal(siteInfo.defaultSite, env.siteName);

        const backupsDir = path.join(env.benchDir, 'sites', env.siteName, 'private', 'backups');
        assert.ok(fs.existsSync(backupsDir), `Expected real backups directory at ${backupsDir}`);
        const sqlBackups = fs.readdirSync(backupsDir).filter((f) => f.endsWith('-database.sql.gz'));
        assert.ok(sqlBackups.length >= 1, `Expected real database backup in ${backupsDir}`);
    });

    test('opens Bench Dashboard cleanly and runs real bench clear-cache against live Redis', async () => {
        await vscode.commands.executeCommand('frappe-vscode.showBenchDashboard');
        await vscode.commands.executeCommand('frappe-vscode.showBenchDashboard');
        const dashboardTabs = vscode.window.tabGroups.all
            .flatMap((g) => g.tabs)
            .filter((t) => t.label === 'Frappe Bench Dashboard');
        assert.equal(
            dashboardTabs.length,
            1,
            `Expected single reused Frappe Bench Dashboard tab, found ${dashboardTabs.length}`,
        );

        // Tier-1 non-destructive command runs directly against the active site's real Redis without modal confirmation
        await vscode.commands.executeCommand('frappe-vscode.benchClearCache');
    });
});
