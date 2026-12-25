import assert from 'node:assert/strict';
import test from 'node:test';
import {
    inferAppAndModule,
    parseBenchTestOutput,
    parseFrappeTestFile,
} from '../src/testing/frappeTestCore.ts';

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
