import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import { redactSecrets } from '../../src/commands/effects.ts';
import { buildDeskUrl } from '../../src/explorer/frappeExplorerCore.ts';
import { isVerifiedMethodUrl } from '../../src/views/site_workbench_core.ts';
import { isAuthorizedWorkspacePath } from '../../src/views/webview_session.ts';
import { TS_SRC_DIR } from '../_helpers/paths.ts';

test('redactSecrets strips Git URL userinfo and KV/JSON token/secret/private_key/passwd keys', () => {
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

test('isVerifiedMethodUrl and buildDeskUrl block query, hash, backslash, and userinfo bypasses', () => {
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping'), true);
    assert.equal(isVerifiedMethodUrl('https://demo.local:8443/api/method/my_app.api.run_job'), true);

    assert.equal(isVerifiedMethodUrl('http://localhost:8000?x=/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000#/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000\\api\\resource\\User/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://user:pass@localhost:8000/api/method/frappe.ping'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping?cmd=1'), false);
    assert.equal(isVerifiedMethodUrl('http://localhost:8000/api/method/frappe.ping#frag'), false);

    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000?x=1', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000#frag', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(
        buildDeskUrl({ origin: 'http://user:pass@localhost:8000', doctype: 'User', routeKind: 'list' }).ok,
        false,
    );
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000\\evil', doctype: 'User', routeKind: 'list' }).ok, false);
    assert.equal(buildDeskUrl({ origin: 'http://localhost:8000', doctype: 'User', routeKind: 'list' }).ok, true);
});

test('isAuthorizedWorkspacePath blocks out-of-root paths, symlink escapes, and sensitive secret files', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-auth-'));
    const outside = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-outside-'));
    try {
        const appFile = path.join(tmp, 'apps', 'demo', 'demo.py');
        const siteConfig = path.join(tmp, 'sites', 'site1.local', 'site_config.json');
        const envFile = path.join(tmp, '.env');
        const outsideSecret = path.join(outside, 'passwd.txt');
        fs.mkdirSync(path.dirname(appFile), { recursive: true });
        fs.mkdirSync(path.dirname(siteConfig), { recursive: true });
        fs.writeFileSync(appFile, '# ok\n');
        fs.writeFileSync(siteConfig, '{"db_password":"secret"}');
        fs.writeFileSync(envFile, 'SECRET=1');
        fs.writeFileSync(outsideSecret, 'nope');

        const symlinkEscape = path.join(tmp, 'apps', 'demo', 'escape.py');
        fs.symlinkSync(outsideSecret, symlinkEscape);

        assert.equal(isAuthorizedWorkspacePath(appFile, [tmp]).ok, true);
        assert.equal(isAuthorizedWorkspacePath(siteConfig, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(envFile, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(outsideSecret, [tmp]).ok, false);
        assert.equal(isAuthorizedWorkspacePath(symlinkEscape, [tmp]).ok, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
        fs.rmSync(outside, { recursive: true, force: true });
    }
});

test('security and lifecycle guards remain enforced in VS Code host modules', () => {
    const wbSrc = fs.readFileSync(path.join(TS_SRC_DIR, 'views', 'site_workbench.ts'), 'utf8');
    const nbSrc = fs.readFileSync(path.join(TS_SRC_DIR, 'notebook', 'frappeNotebook.ts'), 'utf8');
    const inspSrc = fs.readFileSync(path.join(TS_SRC_DIR, 'features', 'registerInspectorFeature.ts'), 'utf8');
    const actSrc = fs.readFileSync(path.join(TS_SRC_DIR, 'diagnostics', 'actions.ts'), 'utf8');

    assert.ok(nbSrc.includes("child.stdin?.on('error'"), 'frappeNotebook.ts must handle child.stdin error');
    assert.ok(!actSrc.includes("hostId: 'local'"), "actions.ts must use vscode.env.remoteName || 'local'");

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
    assert.ok(
        wbSrc.indexOf("if (type === 'switchMode')") < wbSrc.indexOf('const gen = session.nextGeneration()'),
        'switchMode must return before calling session.nextGeneration()',
    );
    const debugSection = inspSrc.slice(inspSrc.indexOf('debugFrappe'), inspSrc.indexOf('debugFrappe') + 600);
    assert.ok(debugSection.includes('vscode.workspace.isTrusted'), 'debugFrappe must check vscode.workspace.isTrusted');
});
