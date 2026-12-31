import * as fs from 'node:fs';
import * as path from 'node:path';
import Mocha from 'mocha';

function collectE2eTestFiles(dir: string): string[] {
    const found: string[] = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        const fullPath = path.join(dir, entry.name);
        if (entry.isDirectory()) {
            found.push(...collectE2eTestFiles(fullPath));
        } else if (entry.isFile() && entry.name.endsWith('.e2e.test.js')) {
            found.push(fullPath);
        }
    }
    return found.sort();
}

export function run(): Promise<void> {
    const grep = process.env.FRAPPE_E2E_GREP?.trim();
    const mocha = new Mocha({
        ui: 'tdd',
        color: true,
        timeout: 120_000,
        ...(grep ? { grep } : {}),
    });

    const testsRoot = __dirname;
    const files = collectE2eTestFiles(testsRoot);
    if (files.length === 0) {
        return Promise.reject(new Error(`No *.e2e.test.js files found under ${testsRoot}`));
    }

    for (const file of files) {
        mocha.addFile(path.resolve(file));
    }

    return new Promise((resolve, reject) => {
        mocha.run((failures) => {
            if (failures > 0) {
                reject(new Error(`${failures} VS Code Extension Host E2E test(s) failed.`));
            } else {
                resolve();
            }
        });
    });
}
