import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import { createRequire } from 'node:module';
import * as path from 'node:path';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { renderBenchDashboardHtml } from '../../src/views/bench_dashboard_html.ts';
import { DashboardTab } from '../../src/views/bench_dashboard/protocol.ts';
import type { BenchDashboardState, DashboardBackupRow } from '../../src/views/bench_dashboard/state.ts';
import { BenchDashboardApp } from '../../webview/bench-dashboard/App.tsx';

function buildReadyState(overrides?: Partial<BenchDashboardState>): BenchDashboardState {
    const backups: DashboardBackupRow[] = Array.from({ length: 12 }, (_, idx) => ({
        timestamp: `20261226_1200${String(idx).padStart(2, '0')}`,
        dbPath: `/benches/dev/sites/dev.local/private/backups/b${idx}.sql.gz`,
        dbSizeBytes: 1024 * (idx + 1),
        hasFiles: idx % 2 === 0,
    }));

    return {
        viewState: 'ready',
        generation: 4,
        benchRoot: '/benches/dev',
        activeSite: 'dev.local',
        cliDefaultSite: 'dev.local',
        availableSites: ['dev.local', 'test.local'],
        defaultDbType: 'mariadb',
        developerMode: true,
        maintenanceMode: false,
        externalServerDetected: true,
        webserverPort: 8005,
        watcherRunning: false,
        lastUpdatedAt: '2026-12-27T09:00:00Z',
        sites: [
            {
                name: 'dev.local',
                isActive: true,
                isCliDefault: true,
                dbType: 'mariadb',
                hostName: 'http://dev.local:8005',
                developerMode: { value: true, provenance: 'site_config.json' },
                maintenanceMode: { value: false, provenance: 'default' },
                pauseScheduler: { value: undefined, provenance: 'unknown' },
                hostMappingLine: '127.0.0.1 dev.local',
                hostMappingCommand: 'bench --site dev.local add-to-hosts',
                backups: backups.slice(0, 10),
                backupDiskSpaceOk: true,
            },
            {
                name: 'test.local',
                isActive: false,
                isCliDefault: false,
                dbType: 'postgres',
                developerMode: { value: false, provenance: 'site_config.json' },
                maintenanceMode: { value: true, provenance: 'common_site_config.json' },
                pauseScheduler: { value: true, provenance: 'site_config.json' },
                hostMappingLine: '127.0.0.1 test.local',
                hostMappingCommand: 'bench --site test.local add-to-hosts',
                backups: [],
                backupDiskSpaceOk: true,
            },
        ],
        processes: [{ id: 'pg-1', operation: 'watch', status: 'running', pid: 4321, owned: true }],
        apps: [
            {
                name: 'frappe',
                version: '15.40.0',
                installedOnSite: true,
                gitBranch: 'version-15',
                gitDirty: false,
                editorDisabledWorkspace: false,
                editorDisabledSite: false,
            },
            {
                name: 'my_app',
                version: '1.0.0',
                installedOnSite: true,
                gitBranch: 'main',
                gitDirty: true,
                editorDisabledWorkspace: false,
                editorDisabledSite: true,
            },
        ],
        healthChecks: [
            {
                id: 'python',
                label: 'Python Interpreter',
                status: 'healthy',
                detail: 'Python 3.12.4',
            },
            {
                id: 'redis',
                label: 'Redis Cache',
                status: 'unhealthy',
                detail: 'Connection refused',
                repairHint: 'Start redis-server or check common_site_config.json',
            },
        ],
        extraPathsAvailable: true,
        fixturesPreviews: {
            my_app: { hasFixturesDeclaration: true, summary: 'Target: apps/my_app/my_app/fixtures' },
        },
        activity: [
            {
                id: 'act-1',
                label: 'Migrate (dev.local)',
                site: 'dev.local',
                status: 'succeeded',
                startedAt: 1000,
                durationMs: 2400,
                detail: 'Migrated cleanly',
            },
        ],
        ...overrides,
    };
}

test('renderBenchDashboardHtml emits strict nonce CSP, bundle assets, and escapes untrusted title/state', () => {
    const html = renderBenchDashboardHtml(
        buildReadyState({ benchRoot: '/benches/<script>evil()</script>' }),
        { csp: "default-src 'none'; script-src 'nonce-abc123'", nonce: 'abc123' },
        { scriptUri: 'vscode-webview://1/bench-dashboard.js', styleUri: 'vscode-webview://1/bench-dashboard.css' },
    );

    assert.ok(html.includes('Content-Security-Policy'));
    assert.ok(html.includes('nonce="abc123"'));
    assert.ok(html.includes('src="vscode-webview://1/bench-dashboard.js"'));
    assert.ok(html.includes('href="vscode-webview://1/bench-dashboard.css"'));
    assert.ok(html.includes('id="root"'));
    assert.ok(!html.includes('<script>evil()</script>'));
});

test('BenchDashboardApp renders 6 accessible tabs, Overview status cards, and activity strip', () => {
    const markup = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState(),
            initialTab: 'overview',
            onAction: () => {},
        }),
    );

    assert.ok(markup.includes('role="tablist"'));
    for (const label of ['Overview', 'Sites', 'Apps', 'Processes', 'Maintenance', 'Health']) {
        assert.ok(markup.includes(label), `Missing tab ${label}`);
    }
    assert.ok(markup.includes('Developer Mode'));
    assert.ok(markup.includes('Maintenance Mode'));
    assert.ok(markup.includes('port 8005'));
    assert.ok(markup.includes('Recent activity'));
    assert.ok(markup.includes('Migrate (dev.local)'));
});

test('BenchDashboardApp Sites tab renders explicit row target actions, Unknown mode, capped backups, and disabled Drop button', () => {
    const markup = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState(),
            initialTab: 'sites',
            initialSelectedSite: 'test.local',
            onAction: () => {},
        }),
    );

    assert.ok(markup.includes('Migrate test.local'));
    assert.ok(markup.includes('Clear Cache'));
    assert.ok(markup.includes('127.0.0.1 test.local'));
    assert.ok(markup.includes('Danger zone'));
    assert.match(markup, /disabled=""[^>]*>Drop test\.local<\/button>|<button[^>]*disabled=""[^>]*>Drop test\.local/);

    const devMarkup = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState(),
            initialTab: 'sites',
            initialSelectedSite: 'dev.local',
            onAction: () => {},
        }),
    );
    assert.ok(devMarkup.includes('Unknown'), 'Unknown scheduler mode must render as Unknown, never Off');
    const verifyCount = (devMarkup.match(/>Verify</g) ?? []).length;
    assert.equal(verifyCount, 10, 'Backups table must be capped at 10 entries');
});

test('BenchDashboardApp Apps, Processes, Maintenance, and Health tabs render expected management controls', () => {
    const appsHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state: buildReadyState(), initialTab: 'apps', onAction: () => {} }),
    );
    assert.ok(appsHtml.includes('main (dirty)'));
    assert.ok(appsHtml.includes('New App'));
    assert.ok(appsHtml.includes('Get App'));
    assert.ok(appsHtml.includes('Editor features'));

    const procHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState(),
            initialTab: 'processes',
            onAction: () => {},
        }),
    );
    assert.ok(procHtml.includes('External (unowned)'));
    assert.ok(procHtml.includes('port 8005'));
    assert.ok(procHtml.includes('Output'));
    assert.ok(procHtml.includes('Stop'));

    const maintHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState(),
            initialTab: 'maintenance',
            onAction: () => {},
        }),
    );
    assert.ok(maintHtml.includes('Reload Doc'));
    assert.ok(maintHtml.includes('Export Fixtures'));
    assert.ok(maintHtml.includes('confirms'));

    const healthHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state: buildReadyState(), initialTab: 'health', onAction: () => {} }),
    );
    assert.ok(healthHtml.includes('Python Interpreter'));
    assert.ok(healthHtml.includes('Start redis-server'));
    assert.ok(healthHtml.includes('Copy extraPaths'));
});

test('BenchDashboardApp escapes hostile untrusted strings and renders distinct empty/unavailable states', () => {
    const hostile = buildReadyState({
        benchRoot: '/benches/<script>alert(1)</script>',
        healthChecks: [{ id: 'python', label: '<img src=x onerror=alert(1)>', status: 'healthy', detail: '<b>ok</b>' }],
    });
    const html = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state: hostile, initialTab: 'health', onAction: () => {} }),
    );
    assert.ok(!html.includes('<script>alert(1)</script>'));
    assert.ok(html.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
    assert.ok(!html.includes('<img src=x onerror=alert(1)>'));

    const unavail = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, {
            state: buildReadyState({
                viewState: 'unavailable',
                benchRoot: undefined,
                sites: [],
                availableSites: [],
                apps: [],
                processes: [],
                healthChecks: [],
                statusMessage: 'No Frappe Bench detected in this workspace.',
            }),
            initialTab: 'overview',
            onAction: () => {},
        }),
    );
    assert.ok(unavail.includes('No Frappe Bench detected'));
});

test('webpack webviewConfig replaces process.env.NODE_ENV and avoids eval or CSP-blocked sourceMappingURL', () => {
    const req = createRequire(import.meta.url);
    const configs = req(path.resolve(process.cwd(), 'webpack.config.js')) as Array<{
        target?: string;
        mode?: string;
        devtool?: string | false;
    }>;
    const webviewCfg = configs.find((c) => c.target === 'web');
    assert.ok(webviewCfg, 'Expected web target config in webpack.config.js');
    assert.notEqual(webviewCfg.mode, 'none', 'mode: none leaves React process.env.NODE_ENV undefined in browser');
    assert.ok(
        typeof webviewCfg.devtool !== 'string' || !webviewCfg.devtool.includes('eval'),
        'Webview devtool must not use eval (violates strict nonce CSP)',
    );

    const webviewDist = path.resolve(process.cwd(), 'dist', 'webview');
    const builtBundle = path.join(webviewDist, 'frappe-webview.js');
    if (fs.existsSync(builtBundle)) {
        const expectedAssets = [
            'frappe-webview.js',
            'frappe-webview.css',
            'view-bench-dashboard.js',
            'view-doctype-inspector.js',
            'view-doctype-graph.js',
            'view-site-workbench.js',
        ];
        for (const asset of expectedAssets) {
            const assetPath = path.join(webviewDist, asset);
            assert.ok(fs.existsSync(assetPath), `Missing built webview asset: ${asset}`);
            if (asset.endsWith('.js')) {
                const raw = fs.readFileSync(assetPath, 'utf8');
                assert.equal(
                    /\bprocess\.env\b/.test(raw),
                    false,
                    `Compiled webview bundle ${asset} must not reference process.env`,
                );
            }
        }
    }

    const css = fs.readFileSync(path.resolve(process.cwd(), 'typescript', 'webview', 'shared', 'styles.css'), 'utf8');
    assert.equal(
        /\bbutton\.fb-btn\b/.test(css),
        false,
        'button.fb-btn must not override .fb-btn-secondary/.fb-btn-ghost',
    );
    assert.ok(css.includes('body.vscode-dark'), 'styles.css must define dark-theme tokens');
    assert.ok(css.includes('body.vscode-light'), 'styles.css must define light-theme tokens');
});

test('renderBenchDashboardHtml renders strict CSP, escaped untrusted text, accessible tabs, and distinct states (F010)', () => {
    const state: BenchDashboardState = {
        viewState: 'ready',
        generation: 3,
        benchRoot: '/benches/<script>evil()</script>',
        activeSite: 'site1.local',
        cliDefaultSite: 'site1.local',
        availableSites: ['site1.local'],
        processes: [],
        apps: [{ name: 'frappe', installedOnSite: true }],
        healthChecks: [{ id: 'python', label: 'Python Interpreter', status: 'healthy', detail: 'Python 3.12.4' }],
    };

    const html = renderBenchDashboardHtml(
        state,
        {
            csp: "default-src 'none'; script-src 'nonce-abc123'",
            nonce: 'abc123',
        },
        {
            scriptUri: 'vscode-webview://1/bench-dashboard.js',
            styleUri: 'vscode-webview://1/bench-dashboard.css',
        },
    );
    assert.ok(html.includes('Content-Security-Policy'));
    assert.ok(html.includes('nonce="abc123"'));
    assert.ok(!html.includes('<script>evil()</script>'));
    assert.ok(html.includes('&lt;script&gt;evil()&lt;/script&gt;'));

    const appMarkup = renderToStaticMarkup(React.createElement(BenchDashboardApp, { state, onAction: () => {} }));
    assert.ok(appMarkup.includes('role="tablist"'));
    assert.ok(!appMarkup.includes('<script>evil()</script>'));
    assert.ok(appMarkup.includes('&lt;script&gt;evil()&lt;/script&gt;'));
});

test('Bench Dashboard React UI renders modes, external process badge, git status, webserver_port, and WAI-ARIA tabs', () => {
    const state: BenchDashboardState = {
        viewState: 'ready',
        generation: 7,
        benchRoot: '/benches/dev',
        activeSite: 'dev.local',
        cliDefaultSite: 'dev.local',
        availableSites: ['dev.local'],
        developerMode: true,
        maintenanceMode: false,
        externalServerDetected: true,
        webserverPort: 8005,
        processes: [],
        apps: [{ name: 'my_app', version: '1.0.0', installedOnSite: true, gitBranch: 'main', gitDirty: true }],
        healthChecks: [],
    };
    const overviewHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Overview, onAction: () => {} }),
    );
    const sitesHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Sites, onAction: () => {} }),
    );
    const appsHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Apps, onAction: () => {} }),
    );
    const procHtml = renderToStaticMarkup(
        React.createElement(BenchDashboardApp, { state, initialTab: DashboardTab.Processes, onAction: () => {} }),
    );

    assert.match(overviewHtml, /Developer Mode/);
    assert.match(overviewHtml, /Maintenance Mode/);
    assert.match(overviewHtml, /Open Desk/);
    assert.match(overviewHtml, /Python Console/);
    assert.match(overviewHtml, /role="tablist"/);
    assert.match(sitesHtml, /Backup dev\.local/);
    assert.match(sitesHtml, /Danger zone/);
    assert.match(appsHtml, /main \(dirty\)/);
    assert.match(procHtml, /External \(unowned\)/);
    assert.ok(procHtml.includes('port 8005'), 'Dashboard HTML should show configured webserver_port');
});
