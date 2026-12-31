import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { REPO_ROOT } from '../_helpers/paths.ts';

const E2E_SUITE_DIR = path.join(REPO_ROOT, 'typescript', 'test', 'e2e', 'suite');
const E2E_HELPERS_PATH = path.join(E2E_SUITE_DIR, '_helpers.ts');
const AGENTS_MD_PATH = path.join(REPO_ROOT, 'AGENTS.md');

function collectE2eSuiteFiles(dir: string): string[] {
    const found: string[] = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const fullPath = path.join(dir, entry.name);
        if (entry.isDirectory()) {
            found.push(...collectE2eSuiteFiles(fullPath));
        } else if (entry.isFile() && entry.name.endsWith('.e2e.test.ts')) {
            found.push(fullPath);
        }
    }
    return found.sort();
}

test('E2E helpers export E2eTestContext and useE2eLifecycle with guaranteed finally cleanup', () => {
    const src = fs.readFileSync(E2E_HELPERS_PATH, 'utf-8');
    assert.match(src, /export class E2eTestContext\b/, '_helpers.ts must export E2eTestContext');
    assert.match(src, /export function useE2eLifecycle\b/, '_helpers.ts must export useE2eLifecycle');
    assert.match(
        src,
        /finally\s*\{[\s\S]*stopBenchWebServer[\s\S]*closeAllEditorsCleanly\(\)/,
        'E2eTestContext teardown must stop bench serve and close editors cleanly inside a finally block',
    );
});

test('every E2E suite uses top-level Mocha suite/test with useE2eLifecycle and no hand-rolled lifecycle boilerplate', () => {
    const files = collectE2eSuiteFiles(E2E_SUITE_DIR);
    assert.ok(files.length >= 10, `Expected >= 10 E2E suite files, found ${files.length}`);

    for (const file of files) {
        const rel = path.relative(REPO_ROOT, file);
        const src = fs.readFileSync(file, 'utf-8');

        assert.match(
            src,
            /^suite\(/m,
            `${rel}: must declare a top-level Mocha suite(...) so VS Code Test Explorer static discovery works`,
        );
        assert.match(src, /\btest\(/, `${rel}: must declare Mocha test(...) cases`);
        assert.match(
            src,
            /\buseE2eLifecycle\(/,
            `${rel}: must use useE2eLifecycle(...) instead of manual setup/teardown`,
        );
        assert.doesNotMatch(
            src,
            /\bsuiteSetup\(/,
            `${rel}: must not hand-roll suiteSetup(...) — let useE2eLifecycle(...) manage activation and setup`,
        );
        assert.doesNotMatch(
            src,
            /\bsuiteTeardown\(/,
            `${rel}: must not hand-roll suiteTeardown(...) — pass afterAll to useE2eLifecycle(...) instead`,
        );
        assert.doesNotMatch(
            src,
            /workbench\.action\.closeAllEditors/,
            `${rel}: must not call workbench.action.closeAllEditors directly — useE2eLifecycle handles editor cleanup`,
        );
        assert.doesNotMatch(
            src,
            /\bcloseAllEditorsCleanly\(/,
            `${rel}: must not call closeAllEditorsCleanly directly — useE2eLifecycle handles editor cleanup`,
        );
    }
});

test('AGENTS.md TDD section documents the useE2eLifecycle E2E pattern', () => {
    const agents = fs.readFileSync(AGENTS_MD_PATH, 'utf-8');
    assert.match(agents, /useE2eLifecycle/, 'AGENTS.md must document useE2eLifecycle for E2E suites');
    assert.match(
        agents,
        /suite\(.*test\(|top-level Mocha `suite\(\.\.\.\)`/,
        'AGENTS.md must warn against wrapping suite/test so VS Code Test Explorer discovery keeps working',
    );
});

test('.vscode-test.mjs uses --flag=value syntax for extensions-dir and user-data-dir so Debug mode opens a single folder', () => {
    const cfgPath = path.join(REPO_ROOT, '.vscode-test.mjs');
    const src = fs.readFileSync(cfgPath, 'utf-8');
    assert.match(
        src,
        /`--extensions-dir=\$\{extensionsDir\}`/,
        '.vscode-test.mjs must pass --extensions-dir=${extensionsDir} as a single arg (split args make Debug mode open an Untitled Workspace that blocks window close)',
    );
    assert.match(
        src,
        /`--user-data-dir=\$\{userDataDir\}`/,
        '.vscode-test.mjs must pass --user-data-dir=${userDataDir} as a single arg (split args make Debug mode open an Untitled Workspace that blocks window close)',
    );
});
