import * as path from 'path';

export interface ParsedTestMethod {
    name: string;
    line: number;
    isParameterized?: boolean;
    parameterCases?: string[];
}

export interface ParsedTestClass {
    name: string;
    line: number;
    methods: ParsedTestMethod[];
}

export interface ParsedBenchTestOutcome {
    passed: boolean;
    passedTests: Set<string>;
    skippedTests: Set<string>;
    failedTests: Map<string, string>;
    testsRan?: number;
    sawOkSummary: boolean;
}

const TEST_CLASS_RE = /^class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:/;
const TEST_METHOD_RE = /^([ \t]+)def\s+(test_[A-Za-z0-9_]*)\s*\(/;
const FRAPPE_BASE_RE = /\b(?:FrappeTestCase|IntegrationTestCase|UnitTestCase|unittest\.TestCase|TestCase)\b/;
const PARAM_DECORATOR_RE = /^([ \t]+)@(?:parameterized\.expand|pytest\.mark\.parametrize)\s*\((.*)/;
const PARAM_CASE_LABEL_RE = /\(\s*['"]([A-Za-z0-9_.-]+)['"]/g;

export function parseFrappeTestFile(content: string): ParsedTestClass[] {
    const lines = content.split(/\r?\n/);
    const classes: ParsedTestClass[] = [];
    let activeClass: ParsedTestClass | undefined;
    let classIndent = -1;
    let pendingParamCases: string[] | undefined;

    for (let idx = 0; idx < lines.length; idx += 1) {
        const lineText = lines[idx];
        const trimmed = lineText.trim();
        if (!trimmed || trimmed.startsWith('#')) {
            continue;
        }
        const indent = lineText.length - lineText.trimStart().length;

        if (activeClass && indent <= classIndent && !lineText.startsWith(' ') && !lineText.startsWith('\t')) {
            activeClass = undefined;
            classIndent = -1;
            pendingParamCases = undefined;
        }

        const classMatch = lineText.match(TEST_CLASS_RE);
        if (classMatch && indent === 0 && FRAPPE_BASE_RE.test(classMatch[2])) {
            activeClass = {
                name: classMatch[1],
                line: idx,
                methods: [],
            };
            classIndent = indent;
            pendingParamCases = undefined;
            classes.push(activeClass);
            continue;
        }

        if (activeClass) {
            const paramMatch = lineText.match(PARAM_DECORATOR_RE);
            if (paramMatch && paramMatch[1].length > classIndent) {
                const cases: string[] = [];
                PARAM_CASE_LABEL_RE.lastIndex = 0;
                let m: RegExpExecArray | null;
                while ((m = PARAM_CASE_LABEL_RE.exec(paramMatch[2])) !== null) {
                    cases.push(m[1]);
                }
                pendingParamCases = cases;
                continue;
            }

            const methodMatch = lineText.match(TEST_METHOD_RE);
            if (methodMatch && methodMatch[1].length > classIndent) {
                const method: ParsedTestMethod = {
                    name: methodMatch[2],
                    line: idx,
                    ...(pendingParamCases !== undefined
                        ? { isParameterized: true, parameterCases: pendingParamCases }
                        : {}),
                };
                activeClass.methods.push(method);
                pendingParamCases = undefined;
            } else if (!trimmed.startsWith('@') && indent <= classIndent + 4) {
                pendingParamCases = undefined;
            }
        }
    }

    return classes;
}

export function inferAppAndModule(
    filePath: string,
    apps: ReadonlyArray<{ name: string; path: string }>,
): { appName: string; moduleDotted: string } | undefined {
    const resolvedFile = path.resolve(filePath);
    for (const app of apps) {
        const pkgDir = path.resolve(app.path, app.name);
        const rel = path.relative(pkgDir, resolvedFile);
        if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) {
            continue;
        }
        const parts = rel.split(path.sep).filter(Boolean);
        if (parts.length === 0) {
            continue;
        }
        const last = parts[parts.length - 1];
        if (!last.endsWith('.py')) {
            continue;
        }
        parts[parts.length - 1] = last.slice(0, -3);
        return {
            appName: app.name,
            moduleDotted: [app.name, ...parts].join('.'),
        };
    }
    return undefined;
}

export function parseBenchTestOutput(output: string, exitCode: number): ParsedBenchTestOutcome {
    const failedTests = new Map<string, string>();
    const passedTests = new Set<string>();
    const skippedTests = new Set<string>();

    const headerRe = /^(?:FAIL|ERROR):\s+(test_[A-Za-z0-9_]+)\s+\(([^)]+)\)/gm;
    const matches: Array<{ name: string; index: number }> = [];
    let match: RegExpExecArray | null;
    while ((match = headerRe.exec(output)) !== null) {
        matches.push({ name: match[1], index: match.index });
    }
    for (let i = 0; i < matches.length; i += 1) {
        const start = matches[i].index;
        const end = i + 1 < matches.length ? matches[i + 1].index : output.length;
        failedTests.set(matches[i].name, output.slice(start, end).trim().slice(0, 4000));
    }

    const verboseLineRe = /^(test_[A-Za-z0-9_]+)\s+\([^)]+\)\s+\.\.\.\s+(ok|skipped|FAIL|ERROR)/gm;
    while ((match = verboseLineRe.exec(output)) !== null) {
        const testName = match[1];
        const status = match[2];
        if (status === 'ok') {
            passedTests.add(testName);
        } else if (status === 'skipped') {
            skippedTests.add(testName);
        }
    }

    const ranMatch = output.match(/Ran\s+(\d+)\s+tests?\s+in\s+[0-9.]+s/);
    const testsRan = ranMatch ? Number.parseInt(ranMatch[1], 10) : undefined;
    const sawOkSummary = /^OK(?:\s*\([^)]*\))?\s*$/m.test(output);

    return {
        passed: exitCode === 0 && failedTests.size === 0 && (testsRan ?? 0) > 0,
        passedTests,
        skippedTests,
        failedTests,
        testsRan,
        sawOkSummary,
    };
}

export interface PlannedTestItem {
    readonly id: string;
    readonly appName: string;
    readonly moduleDotted: string;
    readonly methodName?: string;
    readonly caseName?: string;
}

export interface PlannedTestInvocation {
    readonly appName: string;
    readonly moduleDotted: string;
    readonly methodName?: string;
    readonly items: PlannedTestItem[];
}

/**
 * Plan exact bench run-tests invocations without EVER silently widening a subset
 * of methods or parameterized cases in a module to the full module.
 */
export function planTestInvocations(
    targets: readonly PlannedTestItem[],
    totalMethodsByModule: ReadonlyMap<string, number>,
): PlannedTestInvocation[] {
    const grouped = new Map<string, PlannedTestItem[]>();
    for (const item of targets) {
        const key = `${item.appName}::${item.moduleDotted}`;
        const list = grouped.get(key) ?? [];
        list.push(item);
        grouped.set(key, list);
    }

    const invocations: PlannedTestInvocation[] = [];
    for (const [key, items] of grouped.entries()) {
        const totalInModule = totalMethodsByModule.get(key);
        const allAreNamedMethods = items.every((i) => typeof i.methodName === 'string' && i.methodName.length > 0);
        const hasParameterizedCaseSelection = items.some(
            (i) => typeof i.caseName === 'string' && i.caseName.length > 0,
        );
        const uniqueMethods = new Set(
            items.map((i) => i.methodName).filter((m): m is string => typeof m === 'string' && m.length > 0),
        );
        const coversEntireModule =
            !hasParameterizedCaseSelection &&
            totalInModule !== undefined &&
            totalInModule > 0 &&
            uniqueMethods.size >= totalInModule;

        if (allAreNamedMethods && !coversEntireModule) {
            // Emit exact per-method invocations (grouping selected cases under their owning method)
            // so subset or parameterized case selection NEVER widens to the full module.
            const byMethod = new Map<string, PlannedTestItem[]>();
            for (const item of items) {
                const methodKey = item.methodName!;
                const list = byMethod.get(methodKey) ?? [];
                list.push(item);
                byMethod.set(methodKey, list);
            }
            for (const [methodName, methodItems] of byMethod.entries()) {
                invocations.push({
                    appName: methodItems[0].appName,
                    moduleDotted: methodItems[0].moduleDotted,
                    methodName,
                    items: methodItems,
                });
            }
        } else {
            invocations.push({
                appName: items[0].appName,
                moduleDotted: items[0].moduleDotted,
                items,
            });
        }
    }
    return invocations;
}

export type AttributedTestOutcome =
    | { status: 'passed' }
    | { status: 'skipped'; message?: string }
    | { status: 'failed'; message: string }
    | { status: 'errored'; message: string };

/**
 * Attribute per-test results conservatively: NEVER auto-pass from exit code 0 alone
 * when zero tests ran or per-test execution cannot be attributed.
 */
export function attributeTestOutcomes(
    items: ReadonlyArray<{ id: string; methodName?: string }>,
    parsed: ParsedBenchTestOutcome,
    exitCode: number | null,
): Map<string, AttributedTestOutcome> {
    const results = new Map<string, AttributedTestOutcome>();

    for (const item of items) {
        const name = item.methodName ?? item.id;
        const failText = parsed.failedTests.get(name);
        if (failText) {
            results.set(item.id, { status: 'failed', message: failText });
            continue;
        }
        if (parsed.skippedTests.has(name)) {
            results.set(item.id, { status: 'skipped', message: 'Test skipped by unittest runner.' });
            continue;
        }
        if (parsed.passedTests.has(name) && exitCode === 0) {
            results.set(item.id, { status: 'passed' });
            continue;
        }
        // Single-target run where unittest reported Ran >= 1 test + OK with zero failures
        if (
            exitCode === 0 &&
            items.length === 1 &&
            parsed.failedTests.size === 0 &&
            (parsed.testsRan ?? 0) >= 1 &&
            parsed.sawOkSummary
        ) {
            results.set(item.id, { status: 'passed' });
            continue;
        }
        // Multi-target run where unittest reported OK AND testsRan >= items.length AND zero failures
        if (
            exitCode === 0 &&
            items.length > 1 &&
            parsed.failedTests.size === 0 &&
            parsed.sawOkSummary &&
            (parsed.testsRan ?? 0) >= items.length
        ) {
            results.set(item.id, { status: 'passed' });
            continue;
        }

        if (exitCode === 0) {
            results.set(item.id, {
                status: 'errored',
                message:
                    parsed.testsRan === 0
                        ? 'Runner exited 0 but executed 0 tests (no attribution).'
                        : 'Runner exited 0 without verifiable per-test pass attribution.',
            });
        } else {
            results.set(item.id, {
                status: 'failed',
                message: `Bench test runner exited with code ${exitCode ?? 'unknown'}.`,
            });
        }
    }

    return results;
}

/**
 * Return IDs present in `existingIds` that are no longer in `discoveredIds`.
 */
export function pruneStaleTestIds(existingIds: Iterable<string>, discoveredIds: Iterable<string>): string[] {
    const live = new Set(discoveredIds);
    const stale: string[] = [];
    for (const id of existingIds) {
        if (!live.has(id)) {
            stale.push(id);
        }
    }
    return stale;
}
