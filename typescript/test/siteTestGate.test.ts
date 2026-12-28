import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    checkSiteAllowTests,
    isValidSiteName,
    readAllowTestsConfig,
    SiteAllowTestsState,
} from '../src/testing/siteTestGate.ts';

test('readAllowTestsConfig applies site_config precedence over common_site_config safely', () => {
    assert.equal(readAllowTestsConfig('{"allow_tests": true}', undefined), SiteAllowTestsState.Enabled);
    assert.equal(readAllowTestsConfig('{"allow_tests": 1}', undefined), SiteAllowTestsState.Enabled);
    assert.equal(readAllowTestsConfig('{}', '{"allow_tests": true}'), SiteAllowTestsState.Enabled);
    assert.equal(readAllowTestsConfig('{"allow_tests": false}', '{"allow_tests": true}'), SiteAllowTestsState.Disabled);
    assert.equal(readAllowTestsConfig('{}', '{}'), SiteAllowTestsState.Disabled);
    assert.equal(readAllowTestsConfig(undefined, undefined), SiteAllowTestsState.Unknown);
    assert.equal(readAllowTestsConfig('{broken json', undefined), SiteAllowTestsState.Unknown);
});

test('isValidSiteName blocks path traversal and checkSiteAllowTests reads files under benchRoot/sites', async () => {
    assert.equal(isValidSiteName('site1.local'), true);
    assert.equal(isValidSiteName('../etc'), false);
    assert.equal(isValidSiteName('a/b'), false);
    assert.equal(isValidSiteName('a\\b'), false);
    assert.equal(isValidSiteName(''), false);

    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-site-gate-'));
    try {
        const siteDir = path.join(tmp, 'sites', 'dev.local');
        fs.mkdirSync(siteDir, { recursive: true });
        fs.writeFileSync(path.join(siteDir, 'site_config.json'), JSON.stringify({ allow_tests: true, db_password: 'secret' }));

        assert.equal(await checkSiteAllowTests(tmp, 'dev.local'), SiteAllowTestsState.Enabled);
        assert.equal(await checkSiteAllowTests(tmp, '../escape'), SiteAllowTestsState.Unknown);

        fs.writeFileSync(path.join(siteDir, 'site_config.json'), JSON.stringify({ allow_tests: false }));
        assert.equal(await checkSiteAllowTests(tmp, 'dev.local'), SiteAllowTestsState.Disabled);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});
