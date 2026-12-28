import assert from 'node:assert/strict';
import test from 'node:test';
import {
    classifyTestFile,
    FrappeMajorVersion,
    inferAppAndModule,
    isDiscoverableTestPath,
    normalizeFrappeMajorVersion,
    parseFrappeTestFile,
    parseModulesTxt,
    pruneStaleTestIds,
} from '../src/testing/frappeTestCore.ts';

test('normalizeFrappeMajorVersion reuses engine-detected major version and fallback registry major', () => {
    assert.equal(normalizeFrappeMajorVersion(14, 15), FrappeMajorVersion.V14);
    assert.equal(normalizeFrappeMajorVersion(15, 15), FrappeMajorVersion.V15);
    assert.equal(normalizeFrappeMajorVersion(16, 16), FrappeMajorVersion.V16);
    assert.equal(normalizeFrappeMajorVersion(17, 16), FrappeMajorVersion.V16);
    // develop branch yields frappeMajorVersion=undefined and resolvedRegistryVersion=16
    assert.equal(normalizeFrappeMajorVersion(undefined, 16), FrappeMajorVersion.V16);
    assert.equal(normalizeFrappeMajorVersion(undefined, undefined), FrappeMajorVersion.Unknown);
});

test('parseFrappeTestFile discovers custom base classes, transitive same-file bases, multi-line headers, and async tests', () => {
    const src = [
        'from erpnext.tests.utils import ERPNextTestSuite',
        'from frappe.tests.test_commands import BaseTestCommands',
        '',
        'class TestDerivedBeforeBase(TestSharedBase):',
        '    async def test_async_flow(self):',
        '        pass',
        '',
        'class TestSharedBase(',
        '    ERPNextTestSuite,',
        '):',
        '    def test_totals(self):',
        '        pass',
        '    def helper(self):',
        '        pass',
        '',
        'class TestBenchCli(BaseTestCommands, unittest.TestCase):',
        '    def test_execute(self):',
        '        pass',
        '',
        'class PlainHelper:',
        '    def test_ignored(self):',
        '        pass',
    ].join('\n');

    const classes = parseFrappeTestFile(src);
    assert.deepEqual(
        classes.map((c) => c.name),
        ['TestDerivedBeforeBase', 'TestSharedBase', 'TestBenchCli'],
    );
    assert.deepEqual(
        classes[0].methods.map((m) => m.name),
        ['test_async_flow'],
    );
    assert.deepEqual(
        classes[1].methods.map((m) => m.name),
        ['test_totals'],
    );
    assert.deepEqual(
        classes[2].methods.map((m) => m.name),
        ['test_execute'],
    );
    assert.equal(classes[1].line, 7);
});

test('parseFrappeTestFile computes exact parameterized.expand runtime names across multi-line decorators and marks non-literal cases unknown', () => {
    const src = [
        'class TestCalc(IntegrationTestCase):',
        '    @parameterized.expand([',
        '        ("zero", 0),',
        '        ("two words-case!", 2),',
        '        (42, 84),',
        '    ])',
        '    def test_values(self, inp, expected):',
        '        pass',
        '',
        '    @parameterized.expand(DYNAMIC_CASES)',
        '    def test_dynamic(self, case):',
        '        pass',
    ].join('\n');

    const classes = parseFrappeTestFile(src);
    assert.equal(classes.length, 1);
    const [m1, m2] = classes[0].methods;

    assert.equal(m1.name, 'test_values');
    assert.equal(m1.casesUnknown, undefined);
    assert.deepEqual(m1.parameterCases, [
        { label: 'zero', runtimeName: 'test_values_0_zero' },
        { label: 'two words-case!', runtimeName: 'test_values_1_two_words_case_' },
        { label: '2', runtimeName: 'test_values_2' },
    ]);

    assert.equal(m2.name, 'test_dynamic');
    assert.equal(m2.casesUnknown, true);
    assert.equal(m2.parameterCases, undefined);
});

test('isDiscoverableTestPath mirrors Frappe test walker exclusions', () => {
    assert.equal(isDiscoverableTestPath('selling/doctype/sales_invoice/test_sales_invoice.py'), true);
    assert.equal(isDiscoverableTestPath('tests/test_api.py'), true);
    assert.equal(isDiscoverableTestPath('test_runner.py'), false);
    assert.equal(isDiscoverableTestPath('core/doctype/doctype/boilerplate/test_doctype.py'), false);
    assert.equal(isDiscoverableTestPath('public/js/test_widget.py'), false);
    assert.equal(isDiscoverableTestPath('node_modules/pkg/test_x.py'), false);
    assert.equal(isDiscoverableTestPath('.hidden/test_x.py'), false);
    assert.equal(isDiscoverableTestPath('selling/sales_invoice.py'), false);
});

test('parseModulesTxt and classifyTestFile map files to Frappe Module Defs and DocType metadata', () => {
    const modules = parseModulesTxt('Selling\nAccounts\nCustom Module\n\n');
    assert.equal(modules.get('selling'), 'Selling');
    assert.equal(modules.get('custom_module'), 'Custom Module');

    const info = inferAppAndModule('/bench/apps/erpnext/erpnext/selling/doctype/sales_invoice/test_sales_invoice.py', [
        { name: 'erpnext', path: '/bench/apps/erpnext' },
    ]);
    assert.deepEqual(info, {
        appName: 'erpnext',
        moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
    });

    const classified = classifyTestFile(
        '/bench/apps/erpnext/erpnext/selling/doctype/sales_invoice/test_sales_invoice.py',
        [{ name: 'erpnext', path: '/bench/apps/erpnext' }],
        new Map([['erpnext', modules]]),
        { doctypeName: 'Sales Invoice', moduleDef: 'Selling', isChildTable: false },
    );
    assert.deepEqual(classified, {
        appName: 'erpnext',
        moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        relativeFileLabel: 'selling/doctype/sales_invoice/test_sales_invoice.py',
        moduleFolder: 'selling',
        moduleDefName: 'Selling',
        doctypeName: 'Sales Invoice',
        isChildTableDocType: false,
    });

    assert.deepEqual(pruneStaleTestIds(['a', 'b', 'c'], ['b', 'd']), ['a', 'c']);
});
