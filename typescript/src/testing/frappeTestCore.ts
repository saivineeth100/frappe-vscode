import * as path from 'path';

export interface ParsedTestMethod {
    name: string;
    line: number;
}

export interface ParsedTestClass {
    name: string;
    line: number;
    methods: ParsedTestMethod[];
}

export interface ParsedBenchTestOutcome {
    passed: boolean;
    failedTests: Map<string, string>;
    testsRan?: number;
}

const TEST_CLASS_RE = /^class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*:/;
const TEST_METHOD_RE = /^([ \t]+)def\s+(test_[A-Za-z0-9_]*)\s*\(/;
const FRAPPE_BASE_RE = /\b(?:FrappeTestCase|IntegrationTestCase|UnitTestCase|unittest\.TestCase|TestCase)\b/;

export function parseFrappeTestFile(content: string): ParsedTestClass[] {
    const lines = content.split(/\r?\n/);
    const classes: ParsedTestClass[] = [];
    let activeClass: ParsedTestClass | undefined;
    let classIndent = -1;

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
        }

        const classMatch = lineText.match(TEST_CLASS_RE);
        if (classMatch && indent === 0 && FRAPPE_BASE_RE.test(classMatch[2])) {
            activeClass = {
                name: classMatch[1],
                line: idx,
                methods: [],
            };
            classIndent = indent;
            classes.push(activeClass);
            continue;
        }

        if (activeClass) {
            const methodMatch = lineText.match(TEST_METHOD_RE);
            if (methodMatch && methodMatch[1].length > classIndent) {
                activeClass.methods.push({
                    name: methodMatch[2],
                    line: idx,
                });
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
    const ranMatch = output.match(/Ran\s+(\d+)\s+tests?\s+in\s+[0-9.]+s/);
    return {
        passed: exitCode === 0 && failedTests.size === 0,
        failedTests,
        testsRan: ranMatch ? Number.parseInt(ranMatch[1], 10) : undefined,
    };
}
