import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildQuickMenuEntries,
    buildSiteStatusBarPresentation,
    computeDisabledAppsUpdate,
    suggestCrossAppExtraPaths,
} from '../../src/commands/bench_ui.ts';

test('suggestCrossAppExtraPaths returns read-only canonical app roots and rejects symlink escapes (F012)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-bench-ui-'));
    const outside = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-outside-'));
    try {
        const appsDir = path.join(tmp, 'apps');
        fs.mkdirSync(path.join(appsDir, 'frappe'), { recursive: true });
        fs.mkdirSync(path.join(appsDir, 'erpnext'), { recursive: true });
        fs.symlinkSync(outside, path.join(appsDir, 'escaped_app'));

        const suggestion = suggestCrossAppExtraPaths(tmp, ['frappe', 'erpnext', 'escaped_app', 'missing_app']);
        assert.equal(suggestion.readOnly, true);
        assert.deepEqual(suggestion.extraPaths.map((p) => path.basename(p)).sort(), ['erpnext', 'frappe']);
        assert.ok(suggestion.rejected.some((r) => r.app === 'escaped_app'));
        assert.ok(suggestion.rejected.some((r) => r.app === 'missing_app'));
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
        fs.rmSync(outside, { recursive: true, force: true });
    }
});

test('buildSiteStatusBarPresentation reflects active site, CLI default, unavailable, and source-only states (F011)', () => {
    const selected = buildSiteStatusBarPresentation({
        benchRoot: '/benches/dev-bench',
        mode: 'bench',
        activeSite: 'site2.local',
        cliDefaultSite: 'site1.local',
        siteState: 'selected',
        siteAppsSource: 'site',
    });
    assert.equal(selected.visible, true);
    assert.ok(selected.text.includes('dev-bench'));
    assert.ok(selected.text.includes('site2.local'));
    assert.ok(selected.tooltip.includes('CLI default: site1.local'));

    const unavailable = buildSiteStatusBarPresentation({
        benchRoot: '/benches/dev-bench',
        mode: 'bench',
        activeSite: undefined,
        cliDefaultSite: 'site1.local',
        siteState: 'unavailable',
        siteAppsSource: 'bench',
    });
    assert.equal(unavailable.visible, true);
    assert.match(unavailable.text, /Unavailable/i);

    const sourceOnly = buildSiteStatusBarPresentation({
        benchRoot: undefined,
        mode: 'single_app',
        activeSite: undefined,
        cliDefaultSite: undefined,
        siteState: 'source_only',
        siteAppsSource: 'bench',
    });
    assert.equal(sourceOnly.visible, false);
});

test('computeDisabledAppsUpdate preserves inherited workspace exclusions when toggling per-site apps (F084)', () => {
    const siteUpdate = computeDisabledAppsUpdate({
        forSite: true,
        site: 'site1.local',
        workspaceDisabled: ['legacy_app'],
        disabledBySite: { 'site1.local': ['noisy_app'], 'site2.local': ['other_app'] },
        selectedLabels: ['legacy_app', 'beta_app'],
    });
    assert.equal(siteUpdate.settingKey, 'lsp.disabledAppsBySite');
    assert.deepEqual(siteUpdate.value, {
        'site1.local': ['beta_app'],
        'site2.local': ['other_app'],
    });

    const wsUpdate = computeDisabledAppsUpdate({
        forSite: false,
        site: 'site1.local',
        workspaceDisabled: ['legacy_app'],
        disabledBySite: {},
        selectedLabels: ['erpnext', 'legacy_app'],
    });
    assert.equal(wsUpdate.settingKey, 'lsp.disabledApps');
    assert.deepEqual(wsUpdate.value, ['erpnext', 'legacy_app']);
});

test('buildQuickMenuEntries exposes cohesive Bench, Site, Diagnostics, and AI actions (F087)', () => {
    const entries = buildQuickMenuEntries('frappe-vscode', { isBenchWorkspace: true });
    const cmds = new Set(entries.map((e) => e.command));
    assert.ok(cmds.has('frappe-vscode.showBenchDashboard'));
    assert.ok(cmds.has('frappe-vscode.switchSite'));
    assert.ok(cmds.has('frappe-vscode.manageSite'));
    assert.ok(cmds.has('frappe-vscode.checkEnvironmentHealth'));
    assert.ok(cmds.has('frappe-vscode.findDocType'));
    assert.ok(cmds.has('frappe-vscode.reindexBench'));
});

test('buildQuickMenuEntries exposes inspector, debugpy, workbench, bench, and scaffold commands', () => {
    const entries = buildQuickMenuEntries('frappe-vscode', { isBenchWorkspace: true });
    const cmds = new Set(entries.map((e) => e.command));
    for (const required of [
        'frappe-vscode.openDocTypeInspector',
        'frappe-vscode.showDocTypeGraph',
        'frappe-vscode.openInDesk',
        'frappe-vscode.debugFrappe',
        'frappe-vscode.peekRecords',
        'frappe-vscode.compareSiteMetadata',
        'frappe-vscode.openEndpointWorkbench',
        'frappe-vscode.manageApps',
        'frappe-vscode.benchMigrate',
        'frappe-vscode.benchBuild',
        'frappe-vscode.benchClearCache',
        'frappe-vscode.benchConsole',
        'frappe-vscode.newScheduledJob',
        'frappe-vscode.generateFixturesSnippet',
        'frappe-vscode.generateTypeScriptInterface',
        'frappe-vscode.previewRenameImpact',
        'frappe-vscode.lookupTranslations',
        'frappe-vscode.cancelWorkspaceValidation',
        'frappe-vscode.clearDiagnosticCache',
        'frappe-vscode.showIndexStatistics',
    ]) {
        assert.ok(cmds.has(required), `Quick menu missing ${required}`);
    }
});
