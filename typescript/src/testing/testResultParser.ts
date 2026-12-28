import * as path from 'path';
import { FrappeMajorVersion } from './frappeTestCore';

/**
 * Version-aware Frappe test result parser & conservative class-qualified attributor.
 *
 * Supports:
 * - JUnit XML (`--junit-xml-output`, all Frappe versions when `xmlrunner` is installed)
 * - Frappe v14/v15 stdlib `unittest` verbose & non-verbose output (Python 3.10 & 3.11+ formats)
 * - Frappe v16+ `FrappeTestResult` / `NewTestResult` ANSI-styled output
 */

export const TestOutcomeStatus = {
    Passed: 'passed',
    Failed: 'failed',
    Errored: 'errored',
    Skipped: 'skipped',
} as const;
export type TestOutcomeStatus = (typeof TestOutcomeStatus)[keyof typeof TestOutcomeStatus];

export const RunnerNoticeKind = {
    TestingDisabled: 'testing_disabled',
    XmlRunnerMissing: 'xmlrunner_missing',
    MissingDependency: 'missing_dependency',
    ZeroTestsRan: 'zero_tests_ran',
} as const;
export type RunnerNoticeKind = (typeof RunnerNoticeKind)[keyof typeof RunnerNoticeKind];

export interface RunnerNotice {
    readonly kind: RunnerNoticeKind;
    readonly message: string;
    readonly missingModule?: string;
}

export interface ParsedLeafOutcome {
    readonly qualifiedKey: string; // e.g. 'erpnext.tests.test_inv.TestA.test_ok'
    readonly shortKey: string; // e.g. 'TestA.test_ok'
    readonly methodName: string; // e.g. 'test_ok'
    readonly status: TestOutcomeStatus;
    readonly message?: string;
    readonly durationMs?: number;
}

export interface ParsedTestRun {
    readonly outcomes: readonly ParsedLeafOutcome[];
    readonly testsRan?: number;
    readonly sawOkSummary: boolean;
    readonly sawFailedSummary: boolean;
    readonly summarySkippedCount: number;
    readonly source: 'junit' | 'text';
}

export interface ExpectedTestLeaf {
    readonly id: string;
    readonly moduleDotted: string;
    readonly className: string;
    readonly runtimeName: string;
}

export interface AttributedLeafOutcome {
    readonly status: TestOutcomeStatus;
    readonly message?: string;
    readonly durationMs?: number;
}

export interface AttributionSummary {
    readonly byId: Map<string, AttributedLeafOutcome>;
    readonly unmatchedFailures: readonly ParsedLeafOutcome[];
}

const ANSI_ESCAPE_RE = /\x1b\[[0-9;]*[A-Za-z]/g;
const MAX_TRACEBACK_CHARS = 4000;

export function stripAnsi(text: string): string {
    return text.replace(ANSI_ESCAPE_RE, '');
}

export function detectRunnerNotice(output: string): RunnerNotice | undefined {
    const clean = stripAnsi(output);
    if (/Testing is disabled for the site!/i.test(clean)) {
        return {
            kind: RunnerNoticeKind.TestingDisabled,
            message: 'Testing is disabled for the active site (allow_tests is not enabled).',
        };
    }
    if (
        /xmlrunner not found|No module named ['"]xmlrunner['"]|Development dependencies are required to execute this command/i.test(
            clean,
        )
    ) {
        return {
            kind: RunnerNoticeKind.XmlRunnerMissing,
            message:
                'xmlrunner (unittest-xml-reporting) is not installed; falling back to --verbose text parsing. Run `bench setup requirements --dev` for JUnit XML durations.',
        };
    }
    const missingModMatch = clean.match(/ModuleNotFoundError:\s+No module named\s+['"]([^'"]+)['"]/);
    if (missingModMatch) {
        const mod = missingModMatch[1];
        return {
            kind: RunnerNoticeKind.MissingDependency,
            missingModule: mod,
            message: `Missing Python test dependency "${mod}". Run \`bench setup requirements --dev\` to install Frappe dev test dependencies.`,
        };
    }
    if (/\bRan\s+0\s+tests?\b|No test modules matched\./i.test(clean)) {
        return {
            kind: RunnerNoticeKind.ZeroTestsRan,
            message: 'Bench test runner executed 0 tests.',
        };
    }
    return undefined;
}

function decodeXmlEntities(text: string): string {
    return text
        .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&quot;/g, '"')
        .replace(/&apos;/g, "'")
        .replace(/&#(\d+);/g, (_, num) => String.fromCodePoint(Number.parseInt(num, 10)))
        .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) => String.fromCodePoint(Number.parseInt(hex, 16)))
        .replace(/&amp;/g, '&');
}

function parseXmlAttributes(attrText: string): Record<string, string> {
    const attrs: Record<string, string> = {};
    const re = /([A-Za-z_][A-Za-z0-9_:-]*)\s*=\s*(?:"([^"]*)"|'([^']*)')/g;
    let m: RegExpExecArray | null;
    while ((m = re.exec(attrText)) !== null) {
        attrs[m[1]] = decodeXmlEntities(m[2] ?? m[3] ?? '');
    }
    return attrs;
}

function shortClassFromFull(classname: string): string {
    const clean = classname.trim();
    const lastDot = clean.lastIndexOf('.');
    return lastDot >= 0 ? clean.slice(lastDot + 1) : clean;
}

function parseJUnitTestcaseChild(
    body: string,
): { status: TestOutcomeStatus; message?: string } {
    const failMatch = body.match(/<failure\b([^>]*?)(?:\/>|>([\s\S]*?)<\/failure>)/);
    if (failMatch) {
        const attrs = parseXmlAttributes(failMatch[1]);
        const detail = decodeXmlEntities((failMatch[2] ?? '').trim());
        const msg = detail || attrs.message || 'Test failed.';
        return { status: TestOutcomeStatus.Failed, message: msg.slice(0, MAX_TRACEBACK_CHARS) };
    }

    const errMatch = body.match(/<error\b([^>]*?)(?:\/>|>([\s\S]*?)<\/error>)/);
    if (errMatch) {
        const attrs = parseXmlAttributes(errMatch[1]);
        const detail = decodeXmlEntities((errMatch[2] ?? '').trim());
        const msg = detail || attrs.message || 'Test errored.';
        return { status: TestOutcomeStatus.Errored, message: msg.slice(0, MAX_TRACEBACK_CHARS) };
    }

    const skipMatch = body.match(/<skipped\b([^>]*?)(?:\/>|>([\s\S]*?)<\/skipped>)/);
    if (skipMatch) {
        const attrs = parseXmlAttributes(skipMatch[1]);
        const detail = decodeXmlEntities((skipMatch[2] ?? '').trim());
        return { status: TestOutcomeStatus.Skipped, message: attrs.message || detail || undefined };
    }

    return { status: TestOutcomeStatus.Passed };
}

export function parseJUnitXml(xml: string): ParsedTestRun {
    const outcomes: ParsedLeafOutcome[] = [];
    const tcRe = /<testcase\b([^>]*?)(?:\/>|>([\s\S]*?)<\/testcase>)/g;
    let match: RegExpExecArray | null;
    let failedCount = 0;
    let skippedCount = 0;

    while ((match = tcRe.exec(xml)) !== null) {
        const attrs = parseXmlAttributes(match[1]);
        const classname = attrs.classname ?? '';
        const name = attrs.name ?? '';
        if (!name) {
            continue;
        }
        const rawTime = attrs.time ? Number.parseFloat(attrs.time) : Number.NaN;
        const durationMs = Number.isFinite(rawTime) ? Math.round(rawTime * 1000) : undefined;
        const child = match[2] ? parseJUnitTestcaseChild(match[2]) : { status: TestOutcomeStatus.Passed };
        if (child.status === TestOutcomeStatus.Failed || child.status === TestOutcomeStatus.Errored) {
            failedCount += 1;
        } else if (child.status === TestOutcomeStatus.Skipped) {
            skippedCount += 1;
        }
        const shortClass = shortClassFromFull(classname);
        outcomes.push({
            qualifiedKey: classname ? `${classname}.${name}` : name,
            shortKey: shortClass ? `${shortClass}.${name}` : name,
            methodName: name,
            status: child.status,
            ...(child.message ? { message: child.message } : {}),
            ...(durationMs !== undefined ? { durationMs } : {}),
        });
    }

    return {
        outcomes,
        testsRan: outcomes.length,
        sawOkSummary: outcomes.length > 0 && failedCount === 0,
        sawFailedSummary: failedCount > 0,
        summarySkippedCount: skippedCount,
        source: 'junit',
    };
}

/**
 * Normalize unittest parenthetical descriptors across Python versions:
 * - Py <= 3.10: `test_ok (pkg.mod.TestA)` -> class='pkg.mod.TestA'
 * - Py 3.11+:   `test_ok (pkg.mod.TestA.test_ok)` -> class='pkg.mod.TestA'
 */
function normalizeClassFromDescriptor(descriptor: string, methodName: string): string {
    const clean = descriptor.trim();
    const suffix = `.${methodName}`;
    if (clean.endsWith(suffix)) {
        return clean.slice(0, -suffix.length);
    }
    return clean;
}

function upsertOutcome(map: Map<string, ParsedLeafOutcome>, next: ParsedLeafOutcome): void {
    const existing = map.get(next.qualifiedKey);
    if (!existing) {
        map.set(next.qualifiedKey, next);
        return;
    }
    // Prefer richer message / failure traceback over a terse status line.
    map.set(next.qualifiedKey, {
        ...existing,
        status: next.status,
        message: next.message ?? existing.message,
        durationMs: next.durationMs ?? existing.durationMs,
    });
}

function parseFailureBlocks(clean: string, outMap: Map<string, ParsedLeafOutcome>, includeV16Style: boolean): void {
    // Matches both stdlib `FAIL: test_x (mod.Cls[.test_x])` and v16 ` FAIL  test_x (mod.Cls[.test_x])`
    const headerRe = includeV16Style
        ? /^(?:(FAIL|ERROR):|\s*(FAIL|ERROR))\s+([A-Za-z_][A-Za-z0-9_]*)\s+\(([^)]+)\)\s*$/gm
        : /^(FAIL|ERROR):\s+([A-Za-z_][A-Za-z0-9_]*)\s+\(([^)]+)\)\s*$/gm;

    const headers: Array<{ kind: string; method: string; descriptor: string; index: number }> = [];
    let match: RegExpExecArray | null;
    while ((match = headerRe.exec(clean)) !== null) {
        const kind = includeV16Style ? (match[1] ?? match[2] ?? 'FAIL') : match[1];
        const method = includeV16Style ? match[3] : match[2];
        const descriptor = includeV16Style ? match[4] : match[3];
        headers.push({ kind, method, descriptor, index: match.index });
    }

    const summaryBoundaryRe = /\n-{10,}\nRan\s+\d+\s+tests?\s+in\s+/;
    for (let i = 0; i < headers.length; i += 1) {
        const current = headers[i];
        const rawEnd = i + 1 < headers.length ? headers[i + 1].index : clean.length;
        let block = clean.slice(current.index, rawEnd);
        const boundary = summaryBoundaryRe.exec(block);
        if (boundary) {
            block = block.slice(0, boundary.index);
        }
        block = block.replace(/\n={10,}\s*$/, '').trim().slice(0, MAX_TRACEBACK_CHARS);

        const fullClass = normalizeClassFromDescriptor(current.descriptor, current.method);
        const shortClass = shortClassFromFull(fullClass);
        upsertOutcome(outMap, {
            qualifiedKey: fullClass ? `${fullClass}.${current.method}` : current.method,
            shortKey: shortClass ? `${shortClass}.${current.method}` : current.method,
            methodName: current.method,
            status: current.kind === 'ERROR' ? TestOutcomeStatus.Errored : TestOutcomeStatus.Failed,
            message: block,
        });
    }
}

function parseUnittestVerboseLines(clean: string, outMap: Map<string, ParsedLeafOutcome>): void {
    const verboseRe =
        /^([A-Za-z_][A-Za-z0-9_]*)\s+\(([^)]+)\)\s+\.\.\.\s+(ok|skipped(?:\s+['"]([^'"]*)['"])?|FAIL|ERROR|expected failure|unexpected success)\s*$/gm;
    let match: RegExpExecArray | null;
    while ((match = verboseRe.exec(clean)) !== null) {
        const method = match[1];
        const fullClass = normalizeClassFromDescriptor(match[2], method);
        const shortClass = shortClassFromFull(fullClass);
        const rawStatus = match[3];
        const skipReason = match[4];

        let status: TestOutcomeStatus;
        if (rawStatus === 'ok' || rawStatus === 'expected failure') {
            status = TestOutcomeStatus.Passed;
        } else if (rawStatus.startsWith('skipped')) {
            status = TestOutcomeStatus.Skipped;
        } else if (rawStatus === 'ERROR') {
            status = TestOutcomeStatus.Errored;
        } else {
            status = TestOutcomeStatus.Failed;
        }

        upsertOutcome(outMap, {
            qualifiedKey: fullClass ? `${fullClass}.${method}` : method,
            shortKey: shortClass ? `${shortClass}.${method}` : method,
            methodName: method,
            status,
            ...(skipReason ? { message: skipReason } : {}),
        });
    }
}

function parseV16ResultLines(clean: string, outMap: Map<string, ParsedLeafOutcome>): void {
    const classHeaderRe = /^([a-zA-Z_][a-zA-Z0-9_.]*\.[A-Za-z_][A-Za-z0-9_]*)\s*$/;
    const symbolLineRe = /^\s*(?:[xu]\s*)?(✔|✖|=)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+\(([0-9.]+)s\))?\s*$/;

    let activeClass = '';
    for (const line of clean.split(/\r?\n/)) {
        const classMatch = line.match(classHeaderRe);
        if (classMatch && !line.startsWith(' ') && !line.startsWith('\t')) {
            activeClass = classMatch[1];
            continue;
        }
        const symMatch = line.match(symbolLineRe);
        if (!symMatch) {
            continue;
        }
        const symbol = symMatch[1];
        const method = symMatch[2];
        const elapsedSec = symMatch[3] ? Number.parseFloat(symMatch[3]) : Number.NaN;
        const durationMs = Number.isFinite(elapsedSec) ? Math.round(elapsedSec * 1000) : undefined;
        const shortClass = shortClassFromFull(activeClass);

        let status: TestOutcomeStatus;
        switch (symbol) {
            case '✔':
                status = TestOutcomeStatus.Passed;
                break;
            case '=':
                status = TestOutcomeStatus.Skipped;
                break;
            default:
                status = TestOutcomeStatus.Failed;
                break;
        }

        upsertOutcome(outMap, {
            qualifiedKey: activeClass ? `${activeClass}.${method}` : method,
            shortKey: shortClass ? `${shortClass}.${method}` : method,
            methodName: method,
            status,
            ...(durationMs !== undefined ? { durationMs } : {}),
        });
    }
}

export function parseBenchTestOutput(
    output: string,
    frappeMajorVersion: FrappeMajorVersion = FrappeMajorVersion.Unknown,
): ParsedTestRun {
    const clean = stripAnsi(output).replace(/\r\n/g, '\n');
    const outMap = new Map<string, ParsedLeafOutcome>();

    switch (frappeMajorVersion) {
        case FrappeMajorVersion.V14:
        case FrappeMajorVersion.V15:
            parseUnittestVerboseLines(clean, outMap);
            parseFailureBlocks(clean, outMap, false);
            break;
        case FrappeMajorVersion.V16:
            parseV16ResultLines(clean, outMap);
            parseUnittestVerboseLines(clean, outMap);
            parseFailureBlocks(clean, outMap, true);
            break;
        case FrappeMajorVersion.Unknown:
            parseV16ResultLines(clean, outMap);
            parseUnittestVerboseLines(clean, outMap);
            parseFailureBlocks(clean, outMap, true);
            break;
    }

    const ranMatches = Array.from(clean.matchAll(/Ran\s+(\d+)\s+tests?\s+in\s+[0-9.]+s/g));
    const testsRan =
        ranMatches.length > 0
            ? ranMatches.reduce((sum, m) => sum + Number.parseInt(m[1], 10), 0)
            : undefined;
    const sawFailedSummary = /^FAILED\b/m.test(clean);
    const sawOkSummary = !sawFailedSummary && /^OK(?:\s*\([^)]*\))?\s*$/m.test(clean);

    let summarySkippedCount = 0;
    for (const m of clean.matchAll(/\bskipped=(\d+)\b/g)) {
        summarySkippedCount += Number.parseInt(m[1], 10);
    }

    return {
        outcomes: Array.from(outMap.values()),
        testsRan,
        sawOkSummary,
        sawFailedSummary,
        summarySkippedCount,
        source: 'text',
    };
}

function buildLookupIndexes(outcomes: readonly ParsedLeafOutcome[]): {
    byQualified: Map<string, ParsedLeafOutcome>;
    byShort: Map<string, ParsedLeafOutcome | null>;
    byMethod: Map<string, ParsedLeafOutcome | null>;
} {
    const byQualified = new Map<string, ParsedLeafOutcome>();
    const byShort = new Map<string, ParsedLeafOutcome | null>();
    const byMethod = new Map<string, ParsedLeafOutcome | null>();

    for (const item of outcomes) {
        byQualified.set(item.qualifiedKey, item);
        byShort.set(item.shortKey, byShort.has(item.shortKey) ? null : item);
        byMethod.set(item.methodName, byMethod.has(item.methodName) ? null : item);
    }
    return { byQualified, byShort, byMethod };
}

export function attributeTestOutcomes(
    expectedLeaves: readonly ExpectedTestLeaf[],
    parsed: ParsedTestRun,
    exitCode: number | null,
): AttributionSummary {
    const byId = new Map<string, AttributedLeafOutcome>();
    const { byQualified, byShort, byMethod } = buildLookupIndexes(parsed.outcomes);
    const matchedQualifiedKeys = new Set<string>();

    const methodCountsInExpected = new Map<string, number>();
    for (const leaf of expectedLeaves) {
        methodCountsInExpected.set(leaf.runtimeName, (methodCountsInExpected.get(leaf.runtimeName) ?? 0) + 1);
    }

    const explicitSkipCount = parsed.outcomes.filter((o) => o.status === TestOutcomeStatus.Skipped).length;
    const hasUnnamedSkips = parsed.summarySkippedCount > explicitSkipCount;
    const anyFailure =
        parsed.sawFailedSummary ||
        parsed.outcomes.some((o) => o.status === TestOutcomeStatus.Failed || o.status === TestOutcomeStatus.Errored);

    for (const leaf of expectedLeaves) {
        const fullKey = `${leaf.moduleDotted}.${leaf.className}.${leaf.runtimeName}`;
        const shortKey = `${leaf.className}.${leaf.runtimeName}`;
        const uniqueExpectedMethod = methodCountsInExpected.get(leaf.runtimeName) === 1;

        const direct =
            byQualified.get(fullKey) ??
            byShort.get(shortKey) ??
            (uniqueExpectedMethod ? byMethod.get(leaf.runtimeName) : undefined);

        if (direct) {
            matchedQualifiedKeys.add(direct.qualifiedKey);
            byId.set(leaf.id, {
                status: direct.status,
                ...(direct.message ? { message: direct.message } : {}),
                ...(direct.durationMs !== undefined ? { durationMs: direct.durationMs } : {}),
            });
            continue;
        }

        const canInferPassedFromSummary =
            exitCode === 0 &&
            !anyFailure &&
            !hasUnnamedSkips &&
            parsed.sawOkSummary &&
            expectedLeaves.length > 0 &&
            (parsed.testsRan ?? 0) >= expectedLeaves.length;

        if (canInferPassedFromSummary) {
            byId.set(leaf.id, { status: TestOutcomeStatus.Passed });
            continue;
        }

        if (exitCode === 0 && !anyFailure) {
            const reason =
                parsed.testsRan === 0
                    ? 'Runner exited 0 but executed 0 tests.'
                    : hasUnnamedSkips
                      ? 'Runner reported skipped test(s) without per-test attribution; install dev dependencies (`bench setup requirements --dev`) or run with `--verbose`.'
                      : 'Runner exited 0 without verifiable per-test attribution.';
            byId.set(leaf.id, { status: TestOutcomeStatus.Errored, message: reason });
            continue;
        }

        byId.set(leaf.id, {
            status: TestOutcomeStatus.Failed,
            message: `Bench test runner failed (exit code ${exitCode ?? 'unknown'}).`,
        });
    }

    const unmatchedFailures = parsed.outcomes.filter(
        (o) =>
            !matchedQualifiedKeys.has(o.qualifiedKey) &&
            (o.status === TestOutcomeStatus.Failed || o.status === TestOutcomeStatus.Errored),
    );

    return { byId, unmatchedFailures };
}

/**
 * Return the 1-indexed line number of the deepest Python traceback frame inside `testFilePath`.
 */
export function extractFailureLine(traceback: string, testFilePath: string): number | undefined {
    const targetNorm = path.resolve(testFilePath).replace(/\\/g, '/').toLowerCase();
    const targetBase = path.basename(targetNorm);
    const frameRe = /File\s+"([^"]+)",\s+line\s+(\d+)/g;

    let deepestExact: number | undefined;
    let deepestBase: number | undefined;
    let match: RegExpExecArray | null;
    while ((match = frameRe.exec(traceback)) !== null) {
        const framePath = match[1].replace(/\\/g, '/').toLowerCase();
        const lineNo = Number.parseInt(match[2], 10);
        if (!Number.isFinite(lineNo) || lineNo <= 0) {
            continue;
        }
        if (framePath === targetNorm || framePath.endsWith(`/${targetNorm}`)) {
            deepestExact = lineNo;
        } else if (path.basename(framePath) === targetBase) {
            deepestBase = lineNo;
        }
    }
    return deepestExact ?? deepestBase;
}

/**
 * Use `--junit-xml-output` only on Frappe v14/v15 (where `XMLTestRunner` keeps
 * `verbosity=2` live lines). On Frappe v16+, `--junit-xml-output` replaces
 * Frappe's native `FrappeTestResult` with `XMLTestRunner(verbosity=1)` (dots
 * only, written at process exit), which blocks live per-test status updates.
 */
export function shouldUseJUnitXml(frappeMajorVersion: FrappeMajorVersion): boolean {
    return frappeMajorVersion === FrappeMajorVersion.V14 || frappeMajorVersion === FrappeMajorVersion.V15;
}

export interface LiveTestResultHooks {
    readonly onLeavesStarted?: (leafIds: readonly string[]) => void;
    readonly onLeafOutcome: (leafId: string, outcome: AttributedLeafOutcome) => void;
}

export interface LiveTestResultStream {
    readonly settledIds: ReadonlySet<string>;
    readonly liveFailedIds: ReadonlySet<string>;
    push(chunk: string): void;
    flush(): void;
}

const LIVE_CLASS_HEADER_RE = /^([a-zA-Z_][a-zA-Z0-9_.]*\.[A-Za-z_][A-Za-z0-9_]*)\s*$/;
const LIVE_V16_SYMBOL_RE = /^\s*(?:[xu]\s*)?(✔|✖|=)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+\(([0-9.]+)s\))?\s*$/;
const LIVE_VERBOSE_RE =
    /^([A-Za-z_][A-Za-z0-9_]*)\s+\(([^)]+)\)\s+\.\.\.\s+(ok|skipped(?:\s+['"]([^'"]*)['"])?|FAIL|ERROR|expected failure|unexpected success)\s*$/;

export function createLiveTestResultStream(
    expectedLeaves: readonly ExpectedTestLeaf[],
    frappeMajorVersion: FrappeMajorVersion,
    hooks: LiveTestResultHooks,
): LiveTestResultStream {
    const idByQualified = new Map<string, string>();
    const idByShort = new Map<string, string | null>();
    const idsByFullClass = new Map<string, string[]>();
    const idsByShortClass = new Map<string, string[] | null>();

    for (const leaf of expectedLeaves) {
        const fullClass = `${leaf.moduleDotted}.${leaf.className}`;
        idByQualified.set(`${fullClass}.${leaf.runtimeName}`, leaf.id);
        const shortKey = `${leaf.className}.${leaf.runtimeName}`;
        idByShort.set(shortKey, idByShort.has(shortKey) ? null : leaf.id);

        const classList = idsByFullClass.get(fullClass) ?? [];
        classList.push(leaf.id);
        idsByFullClass.set(fullClass, classList);

        const prevShort = idsByShortClass.get(leaf.className);
        if (prevShort === undefined) {
            idsByShortClass.set(leaf.className, [leaf.id]);
        } else if (prevShort !== null) {
            const firstLeafFullClass = `${expectedLeaves.find((l) => l.id === prevShort[0])?.moduleDotted}.${leaf.className}`;
            if (firstLeafFullClass === fullClass) {
                prevShort.push(leaf.id);
            } else {
                idsByShortClass.set(leaf.className, null);
            }
        }
    }

    const settledIds = new Set<string>();
    const liveFailedIds = new Set<string>();
    const startedClasses = new Set<string>();
    const checkV16 = frappeMajorVersion === FrappeMajorVersion.V16 || frappeMajorVersion === FrappeMajorVersion.Unknown;
    const checkUnittest = true;

    let activeClass = '';
    let pendingLine = '';

    const resolveLeafId = (fullClass: string, method: string): string | undefined => {
        if (fullClass) {
            const exact = idByQualified.get(`${fullClass}.${method}`);
            if (exact) {
                return exact;
            }
            const shortClass = shortClassFromFull(fullClass);
            const byShort = idByShort.get(`${shortClass}.${method}`);
            if (byShort) {
                return byShort;
            }
        }
        return undefined;
    };

    const emitOutcome = (leafId: string, outcome: AttributedLeafOutcome) => {
        if (outcome.status === TestOutcomeStatus.Failed || outcome.status === TestOutcomeStatus.Errored) {
            liveFailedIds.add(leafId);
        } else {
            settledIds.add(leafId);
        }
        hooks.onLeafOutcome(leafId, outcome);
    };

    const handleLine = (rawLine: string) => {
        const line = stripAnsi(rawLine).replace(/\r$/, '');
        if (!line) {
            return;
        }
        if (checkV16) {
            const classMatch = !line.startsWith(' ') && !line.startsWith('\t') ? line.match(LIVE_CLASS_HEADER_RE) : null;
            if (classMatch) {
                activeClass = classMatch[1];
                if (!startedClasses.has(activeClass)) {
                    startedClasses.add(activeClass);
                    const ids =
                        idsByFullClass.get(activeClass) ??
                        idsByShortClass.get(shortClassFromFull(activeClass)) ??
                        undefined;
                    if (ids && ids.length > 0) {
                        hooks.onLeavesStarted?.(ids);
                    }
                }
                return;
            }
            const symMatch = line.match(LIVE_V16_SYMBOL_RE);
            if (symMatch && activeClass) {
                const leafId = resolveLeafId(activeClass, symMatch[2]);
                if (!leafId) {
                    return;
                }
                const elapsedSec = symMatch[3] ? Number.parseFloat(symMatch[3]) : Number.NaN;
                const durationMs = Number.isFinite(elapsedSec) ? Math.round(elapsedSec * 1000) : undefined;
                const status =
                    symMatch[1] === '✔'
                        ? TestOutcomeStatus.Passed
                        : symMatch[1] === '='
                          ? TestOutcomeStatus.Skipped
                          : TestOutcomeStatus.Failed;
                emitOutcome(leafId, { status, ...(durationMs !== undefined ? { durationMs } : {}) });
                return;
            }
        }
        if (checkUnittest) {
            const verboseMatch = line.match(LIVE_VERBOSE_RE);
            if (!verboseMatch) {
                return;
            }
            const method = verboseMatch[1];
            const fullClass = normalizeClassFromDescriptor(verboseMatch[2], method);
            const leafId = resolveLeafId(fullClass, method);
            if (!leafId) {
                return;
            }
            const rawStatus = verboseMatch[3];
            const skipReason = verboseMatch[4];
            let status: TestOutcomeStatus;
            if (rawStatus === 'ok' || rawStatus === 'expected failure') {
                status = TestOutcomeStatus.Passed;
            } else if (rawStatus.startsWith('skipped')) {
                status = TestOutcomeStatus.Skipped;
            } else if (rawStatus === 'ERROR') {
                status = TestOutcomeStatus.Errored;
            } else {
                status = TestOutcomeStatus.Failed;
            }
            emitOutcome(leafId, { status, ...(skipReason ? { message: skipReason } : {}) });
        }
    };

    return {
        settledIds,
        liveFailedIds,
        push(chunk: string): void {
            if (!chunk) {
                return;
            }
            const combined = pendingLine + chunk;
            const lines = combined.split('\n');
            pendingLine = lines.pop() ?? '';
            for (const line of lines) {
                handleLine(line);
            }
        },
        flush(): void {
            if (pendingLine) {
                const tail = pendingLine;
                pendingLine = '';
                handleLine(tail);
            }
        },
    };
}
