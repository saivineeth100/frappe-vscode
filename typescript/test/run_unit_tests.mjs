import { spawnSync } from 'node:child_process';
import * as fs from 'node:fs';
import * as path from 'node:path';
import { fileURLToPath } from 'node:url';

const TEST_ROOT = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(TEST_ROOT, '..', '..');

function collectUnitTestFiles(dir) {
    const results = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const fullPath = path.join(dir, entry.name);
        if (entry.isDirectory()) {
            if (entry.name === 'e2e' || entry.name === '_helpers') {
                continue;
            }
            results.push(...collectUnitTestFiles(fullPath));
        } else if (entry.isFile() && entry.name.endsWith('.test.ts')) {
            results.push(fullPath);
        }
    }
    return results.sort();
}

const files = collectUnitTestFiles(TEST_ROOT);
if (files.length === 0) {
    console.error(`No unit test files found under ${TEST_ROOT}`);
    process.exit(1);
}

const extraArgs = process.argv.slice(2);
const result = spawnSync(
    process.execPath,
    ['--import', './typescript/test/resolve_ts.mjs', '--test', ...extraArgs, ...files],
    {
        cwd: REPO_ROOT,
        stdio: 'inherit',
    },
);

process.exit(result.status ?? 1);
