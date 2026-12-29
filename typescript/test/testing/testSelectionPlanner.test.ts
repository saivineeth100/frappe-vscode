import assert from 'node:assert/strict';
import test from 'node:test';
import { FrappeMajorVersion, TestNodeKind } from '../../src/testing/frappeTestCore.ts';
import {
    buildRunTestsArgv,
    type PlanNode,
    planTestRun,
    RunSelectorKind,
} from '../../src/testing/testSelectionPlanner.ts';

function makeSampleTree(): PlanNode[] {
    return [
        {
            id: 'app:erpnext',
            kind: TestNodeKind.App,
            appName: 'erpnext',
            children: [
                {
                    id: 'app:erpnext/mod:selling',
                    kind: TestNodeKind.Module,
                    appName: 'erpnext',
                    moduleDefName: 'Selling',
                    children: [
                        {
                            id: 'file:sales_invoice',
                            kind: TestNodeKind.File,
                            appName: 'erpnext',
                            moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                            moduleDefName: 'Selling',
                            doctypeName: 'Sales Invoice',
                            isChildTableDocType: false,
                            children: [
                                {
                                    id: 'cls:TestA',
                                    kind: TestNodeKind.Class,
                                    appName: 'erpnext',
                                    moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                    className: 'TestA',
                                    children: [
                                        {
                                            id: 'm:A.test_ok',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                            className: 'TestA',
                                            runtimeNames: ['test_ok'],
                                            children: [],
                                        },
                                        {
                                            id: 'm:A.test_fail',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                            className: 'TestA',
                                            runtimeNames: ['test_fail'],
                                            children: [],
                                        },
                                        {
                                            id: 'm:A.test_param',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                            className: 'TestA',
                                            runtimeNames: ['test_param_0_zero', 'test_param_1_one'],
                                            children: [
                                                {
                                                    id: 'c:A.test_param[zero]',
                                                    kind: TestNodeKind.Case,
                                                    appName: 'erpnext',
                                                    moduleDotted:
                                                        'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                                    className: 'TestA',
                                                    runtimeNames: ['test_param_0_zero'],
                                                    children: [],
                                                },
                                                {
                                                    id: 'c:A.test_param[one]',
                                                    kind: TestNodeKind.Case,
                                                    appName: 'erpnext',
                                                    moduleDotted:
                                                        'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                                    className: 'TestA',
                                                    runtimeNames: ['test_param_1_one'],
                                                    children: [],
                                                },
                                            ],
                                        },
                                    ],
                                },
                                {
                                    id: 'cls:TestB',
                                    kind: TestNodeKind.Class,
                                    appName: 'erpnext',
                                    moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                    className: 'TestB',
                                    children: [
                                        {
                                            id: 'm:B.test_ok',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
                                            className: 'TestB',
                                            runtimeNames: ['test_ok'],
                                            children: [],
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                },
                {
                    id: 'app:erpnext/mod:tests',
                    kind: TestNodeKind.Module,
                    appName: 'erpnext',
                    children: [
                        {
                            id: 'file:tests_a',
                            kind: TestNodeKind.File,
                            appName: 'erpnext',
                            moduleDotted: 'erpnext.tests.test_a',
                            children: [
                                {
                                    id: 'cls:TestX',
                                    kind: TestNodeKind.Class,
                                    appName: 'erpnext',
                                    moduleDotted: 'erpnext.tests.test_a',
                                    className: 'TestX',
                                    children: [
                                        {
                                            id: 'm:X.test_1',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.tests.test_a',
                                            className: 'TestX',
                                            runtimeNames: ['test_1'],
                                            children: [],
                                        },
                                        {
                                            id: 'm:X.test_dyn',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.tests.test_a',
                                            className: 'TestX',
                                            casesUnknown: true,
                                            children: [],
                                        },
                                    ],
                                },
                            ],
                        },
                        {
                            id: 'file:tests_b',
                            kind: TestNodeKind.File,
                            appName: 'erpnext',
                            moduleDotted: 'erpnext.tests.test_b',
                            children: [
                                {
                                    id: 'cls:TestY',
                                    kind: TestNodeKind.Class,
                                    appName: 'erpnext',
                                    moduleDotted: 'erpnext.tests.test_b',
                                    className: 'TestY',
                                    children: [
                                        {
                                            id: 'm:Y.test_2',
                                            kind: TestNodeKind.Method,
                                            appName: 'erpnext',
                                            moduleDotted: 'erpnext.tests.test_b',
                                            className: 'TestY',
                                            runtimeNames: ['test_2'],
                                            children: [],
                                        },
                                    ],
                                },
                            ],
                        },
                    ],
                },
            ],
        },
    ];
}

test('planTestRun maps app, pure Module Def, file, class, and multi-method subset to narrowest single invocations', () => {
    const roots = makeSampleTree();

    // Full app -> single --app invocation
    const appPlan = planTestRun(roots, ['app:erpnext'], new Set(), FrappeMajorVersion.V15);
    assert.equal(appPlan.invocations.length, 1);
    assert.deepEqual(appPlan.invocations[0].selector, { kind: RunSelectorKind.App, app: 'erpnext' });

    // Pure DocType Module Def -> single --module-def invocation
    const modDefPlan = planTestRun(roots, ['app:erpnext/mod:selling'], new Set(), FrappeMajorVersion.V15);
    assert.equal(modDefPlan.invocations.length, 1);
    assert.deepEqual(modDefPlan.invocations[0].selector, {
        kind: RunSelectorKind.ModuleDef,
        app: 'erpnext',
        moduleDef: 'Selling',
    });

    // Standalone tests/ folder: v15 -> one --module per file; v16 -> single --module-list-path
    const v15Folder = planTestRun(roots, ['app:erpnext/mod:tests'], new Set(), FrappeMajorVersion.V15);
    assert.equal(v15Folder.invocations.length, 2);
    assert.deepEqual(
        v15Folder.invocations.map((i) => i.selector),
        [
            { kind: RunSelectorKind.Module, app: 'erpnext', module: 'erpnext.tests.test_a' },
            { kind: RunSelectorKind.Module, app: 'erpnext', module: 'erpnext.tests.test_b' },
        ],
    );

    const v16Folder = planTestRun(roots, ['app:erpnext/mod:tests'], new Set(), FrappeMajorVersion.V16);
    assert.equal(v16Folder.invocations.length, 1);
    assert.deepEqual(v16Folder.invocations[0].selector, {
        kind: RunSelectorKind.ModuleList,
        app: 'erpnext',
        modules: ['erpnext.tests.test_a', 'erpnext.tests.test_b'],
    });

    // Class -> single --case invocation
    const classPlan = planTestRun(roots, ['cls:TestA'], new Set(), FrappeMajorVersion.V15);
    assert.equal(classPlan.invocations.length, 1);
    assert.deepEqual(classPlan.invocations[0].selector, {
        kind: RunSelectorKind.Case,
        app: 'erpnext',
        module: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        caseName: 'TestA',
    });

    // Selecting 2 of 3 methods in TestA -> ONE invocation with --case TestA --test test_ok --test test_fail
    const subsetPlan = planTestRun(roots, ['m:A.test_ok', 'm:A.test_fail'], new Set(), FrappeMajorVersion.V15);
    assert.equal(subsetPlan.invocations.length, 1);
    assert.deepEqual(subsetPlan.invocations[0].selector, {
        kind: RunSelectorKind.Case,
        app: 'erpnext',
        module: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        caseName: 'TestA',
        tests: ['test_ok', 'test_fail'],
    });
});

test('planTestRun handles parameterized runtime names, exclusions, deduplication, and rejects unknown-case single selection', () => {
    const roots = makeSampleTree();

    // Single parameterized case -> exact runtime name, never widens to sibling case or module
    const singleCase = planTestRun(roots, ['c:A.test_param[zero]'], new Set(), FrappeMajorVersion.V15);
    assert.equal(singleCase.invocations.length, 1);
    assert.deepEqual(singleCase.invocations[0].selector, {
        kind: RunSelectorKind.Case,
        app: 'erpnext',
        module: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        caseName: 'TestA',
        tests: ['test_param_0_zero'],
    });

    // Exclude TestA.test_fail from TestA -> runs remaining methods via --case TestA --test ...
    const exclPlan = planTestRun(roots, ['cls:TestA'], new Set(['m:A.test_fail']), FrappeMajorVersion.V15);
    assert.equal(exclPlan.invocations.length, 1);
    assert.deepEqual(exclPlan.invocations[0].selector, {
        kind: RunSelectorKind.Case,
        app: 'erpnext',
        module: 'erpnext.selling.doctype.sales_invoice.test_sales_invoice',
        caseName: 'TestA',
        tests: ['test_ok', 'test_param_0_zero', 'test_param_1_one'],
    });

    // Overlapping selection (File + Method inside it) deduplicates to single File invocation
    const overlap = planTestRun(roots, ['file:sales_invoice', 'm:A.test_ok'], new Set(), FrappeMajorVersion.V15);
    assert.equal(overlap.invocations.length, 1);
    assert.equal(overlap.invocations[0].selector.kind, RunSelectorKind.Module);

    // Non-literal @parameterized.expand selected alone is rejected instead of running 0 tests or widening
    const dynPlan = planTestRun(roots, ['m:X.test_dyn'], new Set(), FrappeMajorVersion.V15);
    assert.equal(dynPlan.invocations.length, 0);
    assert.equal(dynPlan.rejected.length, 1);
    assert.equal(dynPlan.rejected[0].nodeId, 'm:X.test_dyn');
    assert.match(dynPlan.rejected[0].reason, /class/i);
});

test('buildRunTestsArgv formats --site --verbose run-tests and optional flags for all selector kinds', () => {
    assert.deepEqual(
        buildRunTestsArgv({
            site: 'site1.local',
            verbose: true,
            selector: {
                kind: RunSelectorKind.Case,
                app: 'erpnext',
                module: 'erpnext.tests.test_a',
                caseName: 'TestA',
                tests: ['test_one', 'test_two'],
            },
            junitXmlPath: '/tmp/report.xml',
        }),
        [
            '--site',
            'site1.local',
            '--verbose',
            'run-tests',
            '--app',
            'erpnext',
            '--module',
            'erpnext.tests.test_a',
            '--case',
            'TestA',
            '--test',
            'test_one',
            '--test',
            'test_two',
            '--junit-xml-output',
            '/tmp/report.xml',
        ],
    );

    assert.deepEqual(
        buildRunTestsArgv({
            site: 'site1.local',
            verbose: true,
            selector: { kind: RunSelectorKind.ModuleDef, app: 'erpnext', moduleDef: 'Selling' },
        }),
        ['--site', 'site1.local', '--verbose', 'run-tests', '--app', 'erpnext', '--module-def', 'Selling'],
    );

    assert.deepEqual(
        buildRunTestsArgv({
            site: 'site1.local',
            verbose: true,
            selector: { kind: RunSelectorKind.ModuleList, app: 'erpnext', modules: ['erpnext.tests.test_a'] },
            moduleListFilePath: '/tmp/modules.txt',
        }),
        [
            '--site',
            'site1.local',
            '--verbose',
            'run-tests',
            '--app',
            'erpnext',
            '--module-list-path',
            '/tmp/modules.txt',
        ],
    );
});

test('planTestRun does not widen parameterized case subset to full module', () => {
    const tree = [
        {
            id: 'app:my_app',
            kind: TestNodeKind.App,
            appName: 'my_app',
            children: [
                {
                    id: 'file:calc',
                    kind: TestNodeKind.File,
                    appName: 'my_app',
                    moduleDotted: 'my_app.tests.test_calc',
                    children: [
                        {
                            id: 'cls:TestCalc',
                            kind: TestNodeKind.Class,
                            appName: 'my_app',
                            moduleDotted: 'my_app.tests.test_calc',
                            className: 'TestCalc',
                            children: [
                                {
                                    id: 'f::TestCalc::test_add',
                                    kind: TestNodeKind.Method,
                                    appName: 'my_app',
                                    moduleDotted: 'my_app.tests.test_calc',
                                    className: 'TestCalc',
                                    runtimeNames: ['test_add_0_case1', 'test_add_1_case2'],
                                    children: [
                                        {
                                            id: 'f::TestCalc::test_add[case1]',
                                            kind: TestNodeKind.Case,
                                            appName: 'my_app',
                                            moduleDotted: 'my_app.tests.test_calc',
                                            className: 'TestCalc',
                                            runtimeNames: ['test_add_0_case1'],
                                            children: [],
                                        },
                                        {
                                            id: 'f::TestCalc::test_add[case2]',
                                            kind: TestNodeKind.Case,
                                            appName: 'my_app',
                                            moduleDotted: 'my_app.tests.test_calc',
                                            className: 'TestCalc',
                                            runtimeNames: ['test_add_1_case2'],
                                            children: [],
                                        },
                                    ],
                                },
                                {
                                    id: 'f::TestCalc::test_other',
                                    kind: TestNodeKind.Method,
                                    appName: 'my_app',
                                    moduleDotted: 'my_app.tests.test_calc',
                                    className: 'TestCalc',
                                    runtimeNames: ['test_other'],
                                    children: [],
                                },
                            ],
                        },
                    ],
                },
            ],
        },
    ];
    const plan = planTestRun(
        tree,
        ['f::TestCalc::test_add[case1]', 'f::TestCalc::test_add[case2]'],
        new Set(),
        FrappeMajorVersion.V15,
    );
    assert.equal(plan.invocations.length, 1);
    const sel = plan.invocations[0].selector;
    assert.equal(sel.kind, RunSelectorKind.Case);
    if (sel.kind === RunSelectorKind.Case) {
        assert.equal(sel.caseName, 'TestCalc');
        assert.deepEqual(sel.tests, ['test_add_0_case1', 'test_add_1_case2']);
    }
});
