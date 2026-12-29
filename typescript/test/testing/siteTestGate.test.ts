import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    checkSiteAllowTests,
    collectAppDevDependencies,
    findMissingPythonPackages,
    isValidSiteName,
    parseBenchDevDependenciesFromPyproject,
    parseDevRequirementsTxt,
    readAllowTestsConfig,
    SiteAllowTestsState,
} from '../../src/testing/siteTestGate.ts';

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
        fs.writeFileSync(
            path.join(siteDir, 'site_config.json'),
            JSON.stringify({ allow_tests: true, db_password: 'secret' }),
        );

        assert.equal(await checkSiteAllowTests(tmp, 'dev.local'), SiteAllowTestsState.Enabled);
        assert.equal(await checkSiteAllowTests(tmp, '../escape'), SiteAllowTestsState.Unknown);

        fs.writeFileSync(path.join(siteDir, 'site_config.json'), JSON.stringify({ allow_tests: false }));
        assert.equal(await checkSiteAllowTests(tmp, 'dev.local'), SiteAllowTestsState.Disabled);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('parseBenchDevDependenciesFromPyproject and parseDevRequirementsTxt mirror bench setup requirements --dev', async () => {
    const toml = [
        '[project]',
        'name = "frappe"',
        '',
        '[tool.bench.dev-dependencies]',
        'coverage = "~=7.14.1"',
        'unittest-xml-reporting = "~=4.0.0"',
        '"responses" = "==0.23.1" # http mocking',
        '# commented_pkg = "1.0"',
        '',
        '[tool.ruff]',
        'line-length = 110',
    ].join('\n');

    assert.deepEqual(parseBenchDevDependenciesFromPyproject(toml), ['coverage', 'unittest-xml-reporting', 'responses']);

    const reqTxt = [
        '# dev deps',
        '-r other.txt',
        'freezegun>=1.5.0',
        'Responses==0.26.3 ; python_version >= "3.10"',
        'faker[dev]~=20.0',
    ].join('\n');
    assert.deepEqual(parseDevRequirementsTxt(reqTxt), ['freezegun', 'Responses', 'faker']);

    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-dev-deps-'));
    try {
        fs.writeFileSync(path.join(tmp, 'pyproject.toml'), toml);
        fs.writeFileSync(path.join(tmp, 'dev-requirements.txt'), reqTxt);
        const collected = await collectAppDevDependencies([tmp]);
        assert.deepEqual(collected, ['coverage', 'faker', 'freezegun', 'responses', 'unittest-xml-reporting']);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('findMissingPythonPackages checks installed distributions in one async call without shell', async () => {
    const missing = await findMissingPythonPackages(
        '/bench/env/bin/python',
        ['responses', 'coverage', 'unittest-xml-reporting'],
        async (_py, args) => {
            assert.equal(args[0], '-c');
            assert.deepEqual(args.slice(2), ['responses', 'coverage', 'unittest-xml-reporting']);
            return { status: 0, stdout: JSON.stringify(['responses', 'unittest-xml-reporting']) };
        },
    );
    assert.deepEqual(missing, ['responses', 'unittest-xml-reporting']);

    const empty = await findMissingPythonPackages('/bench/env/bin/python', [], async () => {
        throw new Error('must not spawn when package list is empty');
    });
    assert.deepEqual(empty, []);
});
