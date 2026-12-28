import test from 'node:test';
import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath } from 'node:url';
import { EffectGateway, redactSecrets } from '../src/commands/effects';
import { isVerifiedMethodUrl } from '../src/views/site_workbench_core';
import { buildDeskUrl } from '../src/explorer/frappeExplorerCore';
import { FrappeMajorVersion, TestNodeKind } from '../src/testing/frappeTestCore';
import { planTestRun, RunSelectorKind } from '../src/testing/testSelectionPlanner';
import { probeDebugpyImportable } from '../src/commands/debug_commands';

const TEST_DIR = path.dirname(fileURLToPath(import.meta.url));

test('10c.2 #1: redactSecrets strips Git URL userinfo and KV/JSON token/secret/private_key/passwd keys', () => {
    const url = 'git clone https://user:ghp_secret123@github.com/org/repo.git';
    const redUrl = redactSecrets(url);
    assert.ok(!redUrl.includes('ghp_secret123'), `Expected password redacted, got: ${redUrl}`);
    assert.ok(!redUrl.includes('user:'), `Expected userinfo redacted, got: ${redUrl}`);
    assert.ok(redUrl.includes('github.com/org/repo.git'));

    const tokenUrl = 'https://ghp_onlytoken999@github.com/org/repo.git';
    assert.ok(!redactSecrets(tokenUrl).includes('ghp_onlytoken999'));

    const kv = 'access_token=tok_abc private_key="pem_xyz" secret=s123 passwd=pw456 token=t789';
    const redKv = redactSecrets(kv);
    for (const leaked of ['tok_abc', 'pem_xyz', 's123', 'pw456', 't789']) {
        assert.ok(!redKv.includes(leaked), `Expected ${leaked} redacted in: ${redKv}`);
    }
});

test('10c.2 #2: isVerifiedMethodUrl and buildDeskUrl block query, hash, backslash, and userinfo bypasses', () => {
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping'), true);
    assert.equal(isVerifiedMethodUrl('https://demo.local:8443/api/method/my_app.api.run_job'), true);

    // Verified bypasses from Plan 10c audit
    assert.equal(isVerifiedMethodUrl('http://localhost:8000?x=/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000#/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000\\api\\resource\\User/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://user:pass@localhost:8000/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping?cmd=1'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping#frag'), false);

    // buildDeskUrl origin validation must also reject query, hash, backslash, userinfo, and extra path
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000?x=1', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000#frag', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(
        buildDeskUrl({ origin: 'http://user:pass@localhost:8000', doctype: 'User', routeKind: 'list' }).ok,
        false,
    );
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000\\evil', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000', doctype: 'User', routeKind: 'list' }).ok, true);
});

test('10c.2 #5: EffectGateway.executeFinite honours pre-aborted and mid-modal aborted AbortSignal', async () => {
    let runCalls = 0;
    const gateway = new EffectGateway(
        {
            runFinite: async () => {
                runCalls += 1;
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('not used');
            },
        },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => true,
        },
    );

    const preAborted = new AbortController();
    preAborted.abort();
    const res1 = await gateway.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench',
            site: 'demo.local',
            operation: 'clear-cache',
            executable: 'bench',
            argv: ['--site', 'demo.local', 'clear-cache'],
            summary: 'Clear cache',
        },
        preAborted.signal,
    );
    assert.equal(res1.status, 'rejected');
    assert.equal(runCalls, 0);

    // Abort while awaiting Tier-2 modal confirmation
    const midAbort = new AbortController();
    const gateway2 = new EffectGateway(
        {
            runFinite: async () => {
                runCalls += 1;
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('not used');
            },
        },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => {
                midAbort.abort();
                return true;
            },
        },
    );
    const res2 = await gateway2.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench',
            site: 'demo.local',
            operation: 'migrate',
            executable: 'bench',
            argv: ['--site', 'demo.local', 'migrate'],
            summary: 'Migrate',
        },
        midAbort.signal,
    );
    assert.equal(res2.status, 'rejected');
    assert.equal(runCalls, 0);
});

test('10c.2 #7: planTestRun does not widen parameterized case subset to full module', () => {
    const tree = [
        {
            id: 'app:my_app',
            kind: TestNodeKind.App,
            appName: 'my_app',
            children: [
                {
                    id: 'file:calc',
                    kind: TestNodeKind.File,
                    appName: 'my_app',
                    moduleDotted: 'my_app.tests.test_calc',
                    children: [
                        {
                            id: 'cls:TestCalc',
                            kind: TestNodeKind.Class,
                            appName: 'my_app',
                            moduleDotted: 'my_app.tests.test_calc',
                            className: 'TestCalc',
                            children: [
                                {
                                    id: 'f::TestCalc::test_add',
                                    kind: TestNodeKind.Method,
                                    appName: 'my_app',
                                    moduleDotted: 'my_app.tests.test_calc',
                                    className: 'TestCalc',
                                    runtimeNames: ['test_add_0_case1', 'test_add_1_case2'],
                                    children: [
                                        {
                                            id: 'f::TestCalc::test_add[case1]',
                                            kind: TestNodeKind.Case,
                                            appName: 'my_app',
                                            moduleDotted: 'my_app.tests.test_calc',
                                            className: 'TestCalc',
                                            runtimeNames: ['test_add_0_case1'],
                                            children: [],
                                        },
                                        {
                                            id: 'f::TestCalc::test_add[case2]',
                                            kind: TestNodeKind.Case,
                                            appName: 'my_app',
                                            moduleDotted: 'my_app.tests.test_calc',
                                            className: 'TestCalc',
                                            runtimeNames: ['test_add_1_case2'],
                                            children: [],
                                        },
                                    ],
                                },
                                {
                                    id: 'f::TestCalc::test_other',
                                    kind: TestNodeKind.Method,
                                    appName: 'my_app',
                                    moduleDotted: 'my_app.tests.test_calc',
                                    className: 'TestCalc',
                                    runtimeNames: ['test_other'],
                                    children: [],
                                },
                            ],
                        },
                    ],
                },
            ],
        },
    ];
    const plan = planTestRun(
        tree,
        ['f::TestCalc::test_add[case1]', 'f::TestCalc::test_add[case2]'],
        new Set(),
        FrappeMajorVersion.V15,
    );
    assert.equal(plan.invocations.length, 1);
    const sel = plan.invocations[0].selector;
    assert.equal(sel.kind, RunSelectorKind.Case);
    if (sel.kind === RunSelectorKind.Case) {
        assert.equal(sel.caseName, 'TestCalc');
        assert.deepEqual(sel.tests, ['test_add_0_case1', 'test_add_1_case2']);
    }
});

test('10c.2 #8: probeDebugpyImportable is async (no spawnSync)', async () => {
    const src = fs.readFileSync(path.resolve(TEST_DIR, '../src/commands/debug_commands.ts'), 'utf8');
    assert.ok(!src.includes('spawnSync'), 'debug_commands.ts must not use blocking spawnSync');

    const resultPromise = probeDebugpyImportable('/bench/env/bin/python', async () => ({ status: 0 }));
    assert.ok(resultPromise instanceof Promise, 'probeDebugpyImportable must return a Promise');
    const result = await resultPromise;
    assert.equal(result.importable, true);
});

test('10c.2 #3,#4,#6,#8,#9: security & lifecycle guards present in VS Code host modules', () => {
    const wbSrc = fs.readFileSync(path.resolve(TEST_DIR, '../src/views/site_workbench.ts'), 'utf8');
    const nbSrc = fs.readFileSync(path.resolve(TEST_DIR, '../src/notebook/frappeNotebook.ts'), 'utf8');
    const inspSrc = fs.readFileSync(path.resolve(TEST_DIR, '../src/features/registerInspectorFeature.ts'), 'utf8');
    const actSrc = fs.readFileSync(path.resolve(TEST_DIR, '../src/diagnostics/actions.ts'), 'utf8');

    // #6: EPIPE handler on child.stdin
    assert.ok(nbSrc.includes("child.stdin?.on('error'"), 'frappeNotebook.ts must handle child.stdin error');
    // #9: no hardcoded hostId: 'local'
    assert.ok(!actSrc.includes("hostId: 'local'"), "actions.ts must use vscode.env.remoteName || 'local'");
    // #3: Workspace Trust checks on runPeek and runCompare
    const peekSection = wbSrc.slice(
        wbSrc.indexOf("if (type === 'runPeek')"),
        wbSrc.indexOf("if (type === 'runCompare')"),
    );
    const compareSection = wbSrc.slice(
        wbSrc.indexOf("if (type === 'runCompare')"),
        wbSrc.indexOf("if (type === 'prepareEndpoint')"),
    );
    assert.ok(peekSection.includes('vscode.workspace.isTrusted'), 'runPeek must check vscode.workspace.isTrusted');
    assert.ok(
        compareSection.includes('vscode.workspace.isTrusted'),
        'runCompare must check vscode.workspace.isTrusted',
    );
    // #4: switchMode must return before nextGeneration()
    assert.ok(
        wbSrc.indexOf("if (type === 'switchMode')") < wbSrc.indexOf('const gen = session.nextGeneration()'),
        'switchMode must return before calling session.nextGeneration()',
    );
    // #8: debugFrappe must check vscode.workspace.isTrusted
    const debugSection = inspSrc.slice(inspSrc.indexOf('debugFrappe'), inspSrc.indexOf('debugFrappe') + 600);
    assert.ok(debugSection.includes('vscode.workspace.isTrusted'), 'debugFrappe must check vscode.workspace.isTrusted');
});
