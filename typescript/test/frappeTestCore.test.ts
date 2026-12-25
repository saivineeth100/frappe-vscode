import assert from 'node:assert/strict';
import test from 'node:test';
import { inferAppAndModule, parseBenchTestOutput, parseFrappeTestFile } from '../src/testing/frappeTestCore.ts';

test('F045-F048 parseFrappeTestFile discovers FrappeTestCase/IntegrationTestCase/UnitTestCase statically without executing', () => {
    const src = [
        'from frappe.tests.utils import FrappeTestCase',
        'class TestSalesInvoice(FrappeTestCase):',
        '    def test_totals(self):',
        '        pass',
        '    def helper(self):',
        '        pass',
        '    def test_rounding(self):',
        '        pass',
        'class NotATest:',
        '    def test_ignored(self):',
        '        pass',
    ].join('\n');

    const classes = parseFrappeTestFile(src);
    assert.equal(classes.length, 1);
    assert.equal(classes[0].name, 'TestSalesInvoice');
    assert.deepEqual(
        classes[0].methods.map((m) => m.name),
        ['test_totals', 'test_rounding'],
    );
});

test('F047-F048 inferAppAndModule and parseBenchTestOutput attribute per-test failures accurately', () => {
    const info = inferAppAndModule('/bench/apps/erpnext/erpnext/selling/doctype/sales_invoice/test_sales_invoice.py', [
        { name: 'erpnext', path: '/bench/apps/erpnext' },
    ]);
    assert.deepEqual(info, {
        appName: 'erpnext',
        moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
    });

    const out = [
        'FAIL: test_rounding (erpnext.selling.doctype.sales_invoice.test_sales_invoice.TestSalesInvoice)',
        'AssertionError: 10 != 11',
        'Ran 2 tests in 0.42s',
    ].join('\n');
    const parsed = parseBenchTestOutput(out, 1);
    assert.equal(parsed.passed, false);
    assert.equal(parsed.testsRan, 2);
    assert.equal(parsed.failedTests.has('test_rounding'), true);
    assert.equal(parsed.failedTests.has('test_totals'), false);

    // Exit code 0 with recorded FAIL must still NOT mark passed!
    const inconsistent = parseBenchTestOutput(out, 0);
    assert.equal(inconsistent.passed, false);
});

test('F045-F048 multi-method subset never widens to full module, exit-0 without attribution never auto-passes, and stale leaves are pruned', async () => {
    const { attributeTestOutcomes, planTestInvocations, pruneStaleTestIds } =
        await import('../src/testing/frappeTestCore.ts');

    // Selecting 2 of 3 methods in one module MUST emit 2 targeted --test invocations, NEVER widen to full module
    const invocations = planTestInvocations(
        [
            { id: 'm1', appName: 'erpnext', moduleDotted: 'erpnext.test_a', methodName: 'test_one' },
            { id: 'm2', appName: 'erpnext', moduleDotted: 'erpnext.test_a', methodName: 'test_two' },
        ],
        new Map([['erpnext::erpnext.test_a', 3]]),
    );
    assert.equal(invocations.length, 2);
    assert.deepEqual(
        invocations.map((i) => i.methodName),
        ['test_one', 'test_two'],
    );

    // Exit code 0 with Ran 0 tests MUST NOT mark items passed
    const parsedZero = parseBenchTestOutput('Ran 0 tests in 0.001s\n\nOK\n', 0);
    const outcomesZero = attributeTestOutcomes([{ id: 'm1', methodName: 'test_one' }], parsedZero, 0);
    assert.equal(outcomesZero.get('m1')?.status, 'errored');

    // Multi-test exit 0 without per-test ok attribution or matching testsRan MUST NOT auto-pass
    const parsedNoAttr = parseBenchTestOutput('some noise without unittest summary\n', 0);
    const outcomesNoAttr = attributeTestOutcomes(
        [
            { id: 'm1', methodName: 'test_one' },
            { id: 'm2', methodName: 'test_two' },
        ],
        parsedNoAttr,
        0,
    );
    assert.equal(outcomesNoAttr.get('m1')?.status, 'errored');
    assert.equal(outcomesNoAttr.get('m2')?.status, 'errored');

    // Per-test verbose ok attribution passes cleanly
    const parsedOk = parseBenchTestOutput(
        "test_one (erpnext.test_a.TestA) ... ok\ntest_two (erpnext.test_a.TestA) ... skipped 'slow'\nRan 2 tests in 0.12s\n\nOK (skipped=1)\n",
        0,
    );
    const outcomesOk = attributeTestOutcomes(
        [
            { id: 'm1', methodName: 'test_one' },
            { id: 'm2', methodName: 'test_two' },
        ],
        parsedOk,
        0,
    );
    assert.equal(outcomesOk.get('m1')?.status, 'passed');
    assert.equal(outcomesOk.get('m2')?.status, 'skipped');

    // Stale leaf pruning
    const stale = pruneStaleTestIds(['a', 'b', 'c'], ['b', 'd']);
    assert.deepEqual(stale, ['a', 'c']);
});

test('F045 parseFrappeTestFile detects parameterized test leaves', () => {
    const src = [
        'class TestCalc(FrappeTestCase):',
        '    @parameterized.expand([("zero", 0), ("one", 1)])',
        '    def test_values(self, name, val):',
        '        pass',
    ].join('\n');
    const classes = parseFrappeTestFile(src);
    assert.equal(classes.length, 1);
    assert.equal(classes[0].methods[0].isParameterized, true);
    assert.deepEqual(classes[0].methods[0].parameterCases, ['zero', 'one']);
});
