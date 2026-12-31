import assert from 'node:assert/strict';
import test from 'node:test';
import { FrappeMajorVersion } from '../../src/testing/frappeTestCore.ts';
import {
    attributeTestOutcomes,
    createLiveTestResultStream,
    detectRunnerNotice,
    extractFailureLine,
    parseBenchTestOutput,
    parseJUnitXml,
    RunnerNoticeKind,
    shouldUseJUnitXml,
    TestOutcomeStatus,
} from '../../src/testing/testResultParser.ts';

test('parseJUnitXml parses xmlrunner pass, failure, error, skip reason, and durations cleanly', () => {
    const xml = `<?xml version="1.0" encoding="UTF-8"?>
<testsuites>
  <testsuite name="erpnext.tests.test_inv.TestA-2026" tests="4" time="1.250" failures="1" errors="1" skipped="1">
    <testcase classname="erpnext.tests.test_inv.TestA" name="test_ok" time="0.125"/>
    <testcase classname="erpnext.tests.test_inv.TestA" name="test_fail" time="0.250">
      <failure type="AssertionError" message="1 != 2"><![CDATA[Traceback:
  File "/bench/apps/erpnext/erpnext/tests/test_inv.py", line 42, in test_fail
    self.assertEqual(1, 2)
AssertionError: 1 != 2]]></failure>
    </testcase>
    <testcase classname="erpnext.tests.test_inv.TestA" name="test_err" time="0.050">
      <error type="RuntimeError" message="boom &amp; crash">RuntimeError: boom &amp; crash</error>
    </testcase>
    <testcase classname="erpnext.tests.test_inv.TestA" name="test_skip" time="0.001">
      <skipped type="skip" message="fixture &lt;disabled&gt;"/>
    </testcase>
  </testsuite>
</testsuites>`;

    const parsed = parseJUnitXml(xml);
    assert.equal(parsed.testsRan, 4);

    const attributed = attributeTestOutcomes(
        [
            { id: '1', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_ok' },
            { id: '2', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_fail' },
            { id: '3', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_err' },
            { id: '4', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_skip' },
        ],
        parsed,
        0,
    );

    assert.equal(attributed.byId.get('1')?.status, TestOutcomeStatus.Passed);
    assert.equal(attributed.byId.get('1')?.durationMs, 125);
    assert.equal(attributed.byId.get('2')?.status, TestOutcomeStatus.Failed);
    assert.match(attributed.byId.get('2')?.message ?? '', /AssertionError: 1 != 2/);
    assert.equal(attributed.byId.get('3')?.status, TestOutcomeStatus.Errored);
    assert.match(attributed.byId.get('3')?.message ?? '', /boom & crash/);
    assert.equal(attributed.byId.get('4')?.status, TestOutcomeStatus.Skipped);
    assert.equal(attributed.byId.get('4')?.message, 'fixture <disabled>');
});

test('parseBenchTestOutput (v14/v15) separates same-named methods across classes and never lets exit 0 override FAIL', () => {
    // Python 3.11+ verbose unittest format + v15 non-CI exit code 0 on failure
    const out = [
        'test_ok (erpnext.tests.test_inv.TestA.test_ok) ... ok',
        "test_skip (erpnext.tests.test_inv.TestA.test_skip) ... skipped 'slow test'",
        'test_ok (erpnext.tests.test_inv.TestB.test_ok) ... FAIL',
        '',
        '======================================================================',
        'FAIL: test_ok (erpnext.tests.test_inv.TestB.test_ok)',
        '----------------------------------------------------------------------',
        'Traceback (most recent call last):',
        '  File "/bench/apps/erpnext/erpnext/tests/test_inv.py", line 88, in test_ok',
        '    self.assertTrue(False)',
        'AssertionError: False is not true',
        '',
        '----------------------------------------------------------------------',
        'Ran 3 tests in 0.420s',
        '',
        'FAILED (failures=1, skipped=1)',
    ].join('\n');

    const parsed = parseBenchTestOutput(out, FrappeMajorVersion.V15);
    assert.equal(parsed.testsRan, 3);
    assert.equal(parsed.sawFailedSummary, true);

    const attributed = attributeTestOutcomes(
        [
            { id: 'a_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_ok' },
            { id: 'a_skip', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_skip' },
            { id: 'b_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestB', runtimeName: 'test_ok' },
        ],
        parsed,
        0, // v15 returns exit 0 locally even when tests fail!
    );

    assert.equal(attributed.byId.get('a_ok')?.status, TestOutcomeStatus.Passed);
    assert.equal(attributed.byId.get('a_skip')?.status, TestOutcomeStatus.Skipped);
    assert.equal(attributed.byId.get('a_skip')?.message, 'slow test');
    assert.equal(attributed.byId.get('b_ok')?.status, TestOutcomeStatus.Failed);
    assert.match(attributed.byId.get('b_ok')?.message ?? '', /AssertionError: False is not true/);
});

test('parseBenchTestOutput (v16) parses ANSI FrappeTestResult class headers, symbols, durations, and FAIL blocks', () => {
    const out = [
        '\x1b[36m\x1b[1m\nRunning 3 unit tests for erpnext\x1b[0m',
        '',
        'erpnext.tests.test_inv.TestA',
        '   \x1b[32m ✔ \x1b[0m test_ok (2.35s)',
        '   \x1b[37m = \x1b[0m test_skip',
        '',
        'erpnext.tests.test_inv.TestB',
        '   \x1b[31m ✖ \x1b[0m test_ok',
        '',
        '======================================================================',
        '\x1b[41m FAIL \x1b[0m test_ok (erpnext.tests.test_inv.TestB.test_ok)',
        '----------------------------------------------------------------------',
        'Traceback (most recent call last):',
        '  File "/bench/apps/erpnext/erpnext/tests/test_inv.py", line 91, in test_ok',
        '    self.assertEqual(1, 2)',
        'AssertionError: 1 != 2',
        '',
        '----------------------------------------------------------------------',
        'Ran 3 tests in 2.410s',
        '',
        'FAILED (failures=1, skipped=1)',
    ].join('\n');

    const parsed = parseBenchTestOutput(out, FrappeMajorVersion.V16);
    const attributed = attributeTestOutcomes(
        [
            { id: 'a_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_ok' },
            { id: 'a_skip', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_skip' },
            { id: 'b_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestB', runtimeName: 'test_ok' },
        ],
        parsed,
        1,
    );

    assert.equal(attributed.byId.get('a_ok')?.status, TestOutcomeStatus.Passed);
    assert.equal(attributed.byId.get('a_ok')?.durationMs, 2350);
    assert.equal(attributed.byId.get('a_skip')?.status, TestOutcomeStatus.Skipped);
    assert.equal(attributed.byId.get('b_ok')?.status, TestOutcomeStatus.Failed);
    assert.match(attributed.byId.get('b_ok')?.message ?? '', /AssertionError: 1 != 2/);
});

test('attributeTestOutcomes never auto-passes on exit 0 with 0 tests or unattributed skips, and detects runner notices & failure line', () => {
    const disabled = detectRunnerNotice(
        'Testing is disabled for the site!\nYou can enable tests by entering following command:\nbench --site s set-config allow_tests true',
    );
    assert.equal(disabled?.kind, RunnerNoticeKind.TestingDisabled);

    const missingXml = detectRunnerNotice('xmlrunner not found. Please install it to use XML output.');
    assert.equal(missingXml?.kind, RunnerNoticeKind.XmlRunnerMissing);

    const missingDep = detectRunnerNotice(
        '  File "test_actions.py", line 6, in <module>\n    import responses\nModuleNotFoundError: No module named \'responses\'\n',
    );
    assert.equal(missingDep?.kind, RunnerNoticeKind.MissingDependency);
    assert.match(missingDep?.message ?? '', /responses/);
    assert.match(missingDep?.message ?? '', /bench setup requirements --dev/);

    const zero = parseBenchTestOutput('Ran 0 tests in 0.001s\n\nOK\n', FrappeMajorVersion.V15);
    const zeroAttr = attributeTestOutcomes(
        [{ id: 'm1', moduleDotted: 'a.test_x', className: 'TestX', runtimeName: 'test_one' }],
        zero,
        0,
    );
    assert.equal(zeroAttr.byId.get('m1')?.status, TestOutcomeStatus.Errored);

    // Non-verbose output with OK (skipped=1) cannot prove which of 2 tests passed vs skipped
    const ambiguousSkip = parseBenchTestOutput('.s\nRan 2 tests in 0.05s\n\nOK (skipped=1)\n', FrappeMajorVersion.V15);
    const skipAttr = attributeTestOutcomes(
        [
            { id: 'm1', moduleDotted: 'a.test_x', className: 'TestX', runtimeName: 'test_one' },
            { id: 'm2', moduleDotted: 'a.test_x', className: 'TestX', runtimeName: 'test_two' },
        ],
        ambiguousSkip,
        0,
    );
    assert.equal(skipAttr.byId.get('m1')?.status, TestOutcomeStatus.Errored);
    assert.equal(skipAttr.byId.get('m2')?.status, TestOutcomeStatus.Errored);

    // Traceback line extraction picks the deepest frame matching the test file
    const tb = [
        'Traceback (most recent call last):',
        '  File "/bench/apps/erpnext/erpnext/tests/test_inv.py", line 25, in test_helper_call',
        '    self.check()',
        '  File "/bench/apps/erpnext/erpnext/tests/test_inv.py", line 51, in check',
        '    self.assertEqual(1, 2)',
        '  File "/usr/lib/python3.12/unittest/case.py", line 893, in assertEqual',
        '    assertion_func(first, second, msg=msg)',
    ].join('\n');
    assert.equal(extractFailureLine(tb, '/bench/apps/erpnext/erpnext/tests/test_inv.py'), 51);
});

test('shouldUseJUnitXml disables JUnit on Frappe v16+ so native live FrappeTestResult streams instead of dots', () => {
    assert.equal(shouldUseJUnitXml(FrappeMajorVersion.V14), true);
    assert.equal(shouldUseJUnitXml(FrappeMajorVersion.V15), true);
    assert.equal(shouldUseJUnitXml(FrappeMajorVersion.V16), false);
    assert.equal(shouldUseJUnitXml(FrappeMajorVersion.Unknown), false);
});

test('createLiveTestResultStream emits per-test pass/fail/skip and class-start events live across split chunks', () => {
    const leaves = [
        { id: 'a_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_ok' },
        { id: 'a_skip', moduleDotted: 'erpnext.tests.test_inv', className: 'TestA', runtimeName: 'test_skip' },
        { id: 'b_ok', moduleDotted: 'erpnext.tests.test_inv', className: 'TestB', runtimeName: 'test_ok' },
    ];

    // v16 streaming across split chunks
    const startedClasses: string[][] = [];
    const liveEvents: Array<{ id: string; status: string; durationMs?: number }> = [];
    const streamV16 = createLiveTestResultStream(leaves, FrappeMajorVersion.V16, {
        onLeavesStarted: (ids) => startedClasses.push([...ids]),
        onLeafOutcome: (id, res) => liveEvents.push({ id, status: res.status, durationMs: res.durationMs }),
    });

    streamV16.push('\nerpnext.tests.test_inv.TestA\n   \x1b[32m ✔ \x1b[0m test_');
    // Half-line not emitted yet, but TestA leaves already marked started
    assert.deepEqual(startedClasses, [['a_ok', 'a_skip']]);
    assert.equal(liveEvents.length, 0);

    streamV16.push('ok (1.25s)\n   \x1b[37m = \x1b[0m test_skip\n');
    assert.deepEqual(liveEvents, [
        { id: 'a_ok', status: TestOutcomeStatus.Passed, durationMs: 1250 },
        { id: 'a_skip', status: TestOutcomeStatus.Skipped, durationMs: undefined },
    ]);

    streamV16.push('\nerpnext.tests.test_inv.TestB\n   \x1b[31m ✖ \x1b[0m test_ok\n');
    assert.deepEqual(startedClasses[1], ['b_ok']);
    assert.equal(liveEvents[2].id, 'b_ok');
    assert.equal(liveEvents[2].status, TestOutcomeStatus.Failed);
    assert.equal(streamV16.settledIds.has('a_ok'), true);
    assert.equal(streamV16.settledIds.has('a_skip'), true);
    // Live failures remain enrichable by final traceback attribution
    assert.equal(streamV16.liveFailedIds.has('b_ok'), true);

    // v15 verbose streaming
    const v15Events: Array<{ id: string; status: string }> = [];
    const streamV15 = createLiveTestResultStream(leaves, FrappeMajorVersion.V15, {
        onLeafOutcome: (id, res) => v15Events.push({ id, status: res.status }),
    });
    streamV15.push('test_ok (erpnext.tests.test_inv.TestA.test_ok) ... ok\n');
    streamV15.push('test_ok (erpnext.tests.test_inv.TestB.test_ok) ... FAIL\n');
    assert.deepEqual(v15Events, [
        { id: 'a_ok', status: TestOutcomeStatus.Passed },
        { id: 'b_ok', status: TestOutcomeStatus.Failed },
    ]);
});

test('createLiveTestResultStream scales linearly on 6,000 tests without blocking the event loop', () => {
    const leaves = [];
    const lines: string[] = [];
    for (let c = 0; c < 300; c += 1) {
        const mod = `frappe.mod_${c}.test_mod_${c}`;
        const cls = `TestCase_${c}`;
        lines.push(`\n${mod}.${cls}`);
        for (let m = 0; m < 20; m += 1) {
            const name = `test_item_${m}`;
            leaves.push({ id: `${c}::${m}`, moduleDotted: mod, className: cls, runtimeName: name });
            lines.push(`   ✔ ${name}`);
        }
    }
    const payload = `${lines.join('\n')}\n`;

    const start = performance.now();
    let passedCount = 0;
    const stream = createLiveTestResultStream(leaves, FrappeMajorVersion.V16, {
        onLeafOutcome: (_id, res) => {
            if (res.status === TestOutcomeStatus.Passed) {
                passedCount += 1;
            }
        },
    });
    stream.push(payload);
    stream.flush();
    const elapsedMs = performance.now() - start;

    assert.equal(passedCount, 6000);
    assert.equal(stream.settledIds.size, 6000);
    assert.ok(elapsedMs < 250, `Expected 6,000-test live parse < 250ms, took ${elapsedMs.toFixed(1)}ms`);
});
