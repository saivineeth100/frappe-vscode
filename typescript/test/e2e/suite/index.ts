import * as fs from 'node:fs';
import * as path from 'node:path';
import Mocha from 'mocha';

export function run(): Promise<void> {
    const mocha = new Mocha({
        ui: 'tdd',
        color: true,
        timeout: 60_000,
    });

    const testsRoot = __dirname;
    const files = fs
        .readdirSync(testsRoot)
        .filter((f) => f.endsWith('.e2e.test.js'))
        .sort();

    for (const file of files) {
        mocha.addFile(path.resolve(testsRoot, file));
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
