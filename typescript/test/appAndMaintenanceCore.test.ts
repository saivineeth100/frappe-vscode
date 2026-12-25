import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildGetAppArgv,
    buildInstallAppArgv,
    buildNewAppArgv,
    buildUninstallAppArgv,
    inspectBenchAppInventory,
    sanitizeRemoteUrlForDisplay,
    validateNewAppName,
} from '../src/commands/app_commands.ts';
import {
    SaveNudgeCoalescer,
    buildConsoleArgv,
    buildMaintenanceRecipeArgv,
    classifySavedFileNudge,
} from '../src/commands/maintenance_commands.ts';

test('validateNewAppName, sanitizeRemoteUrlForDisplay, and app argv builders enforce F004/F014 safety', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-apps-'));
    try {
        fs.mkdirSync(path.join(tmp, 'apps', 'existing_app'), { recursive: true });

        assert.equal(validateNewAppName(tmp, 'my_custom_app').ok, true);
        assert.equal(validateNewAppName(tmp, 'existing_app').ok, false);
        assert.equal(validateNewAppName(tmp, 'Bad-App-Name').ok, false);
        assert.equal(validateNewAppName(tmp, '../escape').ok, false);

        assert.equal(
            sanitizeRemoteUrlForDisplay('https://user:ghp_secret123@github.com/org/my_app.git'),
            'https://github.com/org/my_app.git',
        );

        assert.deepEqual(buildGetAppArgv('https://github.com/org/my_app.git', 'version-15'), [
            'get-app',
            '--branch',
            'version-15',
            'https://github.com/org/my_app.git',
        ]);
        assert.deepEqual(buildInstallAppArgv('site1.local', 'my_custom_app'), [
            '--site',
            'site1.local',
            'install-app',
            'my_custom_app',
        ]);
        assert.deepEqual(buildUninstallAppArgv('site1.local', 'my_custom_app'), [
            '--site',
            'site1.local',
            'uninstall-app',
            'my_custom_app',
            '--yes',
        ]);
        assert.deepEqual(buildNewAppArgv('my_custom_app'), ['new-app', 'my_custom_app']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('inspectBenchAppInventory keeps local repo presence separate from per-site installed apps (F004)', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-inv-'));
    try {
        fs.mkdirSync(path.join(tmp, 'apps', 'frappe'), { recursive: true });
        fs.mkdirSync(path.join(tmp, 'apps', 'erpnext'), { recursive: true });
        fs.mkdirSync(path.join(tmp, 'apps', 'custom_app', '.git'), { recursive: true });
        fs.writeFileSync(path.join(tmp, 'apps', 'custom_app', '.git', 'HEAD'), 'ref: refs/heads/develop\n');
        fs.mkdirSync(path.join(tmp, 'sites', 'site1.local'), { recursive: true });
        fs.writeFileSync(path.join(tmp, 'sites', 'site1.local', 'apps.txt'), 'frappe\nerpnext\n');

        const inv = inspectBenchAppInventory(tmp, 'site1.local');
        assert.deepEqual(inv.repoApps.map((a) => a.name).sort(), ['custom_app', 'erpnext', 'frappe']);
        assert.equal(inv.repoApps.find((a) => a.name === 'custom_app')?.gitBranch, 'develop');
        assert.deepEqual(inv.siteInstalledApps, ['frappe', 'erpnext']);
        assert.equal(inv.siteInstalledKnown, true);

        // Missing site apps.txt marks siteInstalledKnown = false (unknown, not empty proof)
        const unknownSite = inspectBenchAppInventory(tmp, 'other.local');
        assert.equal(unknownSite.siteInstalledKnown, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('buildMaintenanceRecipeArgv and buildConsoleArgv produce typed argv for F006 and F007', () => {
    assert.deepEqual(buildMaintenanceRecipeArgv({ kind: 'clear-cache', site: 'site1.local' }), [
        '--site',
        'site1.local',
        'clear-cache',
    ]);
    assert.deepEqual(buildMaintenanceRecipeArgv({ kind: 'clear-website-cache', site: 'site1.local' }), [
        '--site',
        'site1.local',
        'clear-website-cache',
    ]);
    assert.deepEqual(buildMaintenanceRecipeArgv({ kind: 'build', app: 'erpnext' }), ['build', '--app', 'erpnext']);
    assert.deepEqual(buildMaintenanceRecipeArgv({ kind: 'migrate', site: 'site1.local' }), [
        '--site',
        'site1.local',
        'migrate',
    ]);
    assert.deepEqual(buildMaintenanceRecipeArgv({ kind: 'export-fixtures', site: 'site1.local', app: 'my_app' }), [
        '--site',
        'site1.local',
        'export-fixtures',
        '--app',
        'my_app',
    ]);

    assert.deepEqual(buildConsoleArgv({ kind: 'python', site: 'site1.local' }), ['--site', 'site1.local', 'console']);
    assert.deepEqual(buildConsoleArgv({ kind: 'db', site: 'site1.local', dbType: 'postgres' }), [
        '--site',
        'site1.local',
        'postgres',
    ]);
    assert.deepEqual(buildConsoleArgv({ kind: 'db', site: 'site1.local', dbType: 'mariadb' }), [
        '--site',
        'site1.local',
        'mariadb',
    ]);
});

test('classifySavedFileNudge and SaveNudgeCoalescer emit advisory-only nudges and suppress build when owned watch active (F013)', async () => {
    const bench = '/benches/dev';
    const hooksNudge = classifySavedFileNudge('/benches/dev/apps/my_app/my_app/hooks.py', bench, {
        ownedWatchActive: false,
    });
    assert.equal(hooksNudge?.recipe, 'clear-cache');
    assert.equal(hooksNudge?.advisoryOnly, true);

    const doctypeNudge = classifySavedFileNudge(
        '/benches/dev/apps/my_app/my_app/module/doctype/my_doc/my_doc.json',
        bench,
        { ownedWatchActive: false },
    );
    assert.equal(doctypeNudge?.recipe, 'migrate');

    const assetNudge = classifySavedFileNudge('/benches/dev/apps/my_app/my_app/public/js/app.bundle.js', bench, {
        ownedWatchActive: false,
    });
    assert.equal(assetNudge?.recipe, 'build');

    // Owned active watch suppresses redundant build nudge only
    const suppressedAsset = classifySavedFileNudge('/benches/dev/apps/my_app/my_app/public/js/app.bundle.js', bench, {
        ownedWatchActive: true,
    });
    assert.equal(suppressedAsset, undefined);

    // Coalescer debounces bursts and respects dismissals
    const emitted: string[] = [];
    const coalescer = new SaveNudgeCoalescer((nudge) => emitted.push(`${nudge.recipe}:${nudge.app ?? ''}`), {
        debounceMs: 20,
    });
    coalescer.enqueue(hooksNudge!);
    coalescer.enqueue(hooksNudge!);
    await new Promise((resolve) => setTimeout(resolve, 40));
    assert.deepEqual(emitted, ['clear-cache:my_app']);

    coalescer.dismiss('clear-cache', 'my_app');
    coalescer.enqueue(hooksNudge!);
    await new Promise((resolve) => setTimeout(resolve, 40));
    assert.equal(emitted.length, 1);
    coalescer.dispose();
});
