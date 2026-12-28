import * as path from 'path';

/**
 * Pure static Frappe test discovery and app/module classification core.
 *
 * Strictly static: never executes Python or imports `frappe`.
 * Zero VS Code imports so it runs in the <2s Node TDD loop.
 */

export const FrappeMajorVersion = {
    Unknown: 0,
    V14: 14,
    V15: 15,
    V16: 16,
} as const;
export type FrappeMajorVersion = (typeof FrappeMajorVersion)[keyof typeof FrappeMajorVersion];

export const TestNodeKind = {
    App: 'app',
    Module: 'module',
    File: 'file',
    Class: 'class',
    Method: 'method',
    Case: 'case',
} as const;
export type TestNodeKind = (typeof TestNodeKind)[keyof typeof TestNodeKind];

export const TestTreeLayout = {
    ByModule: 'byModule',
    FlatFiles: 'flatFiles',
} as const;
export type TestTreeLayout = (typeof TestTreeLayout)[keyof typeof TestTreeLayout];

export interface ParsedParamCase {
    readonly label: string;
    readonly runtimeName: string;
}

export interface ParsedTestMethod {
    readonly name: string;
    readonly line: number;
    readonly parameterCases?: readonly ParsedParamCase[];
    readonly casesUnknown?: boolean;
}

export interface ParsedTestClass {
    readonly name: string;
    readonly line: number;
    readonly methods: readonly ParsedTestMethod[];
}

export interface DocTypeMetaHint {
    readonly doctypeName?: string;
    readonly moduleDef?: string;
    readonly isChildTable?: boolean;
}

export interface DiscoveredFileClassification {
    readonly appName: string;
    readonly moduleDotted: string;
    readonly relativeFileLabel: string;
    readonly moduleFolder: string;
    readonly moduleDefName?: string;
    readonly doctypeName?: string;
    readonly isChildTableDocType?: boolean;
}

interface RawParsedClass {
    readonly name: string;
    readonly line: number;
    readonly bodyStartLine: number;
    readonly bodyEndLine: number;
    readonly bases: readonly string[];
}

const CLASS_START_RE = /^class\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:\(|:)/;
const DIRECT_TEST_BASE_RE = /(?:TestCase|TestSuite)$|^(?:Test|BaseTest)/;
const TEST_METHOD_RE = /^([ \t]+)(?:async\s+)?def\s+(test_[A-Za-z0-9_]*)\s*\(/;
const PARAM_EXPAND_START_RE = /^([ \t]+)@parameterized\.expand\s*\(/;
const SKIP_DIR_NAMES = new Set(['node_modules', 'locals', 'public', '__pycache__', '.git', 'env', 'venv']);

/**
 * Normalize the Frappe major version already detected by the Python engine
 * (`BenchDetectedDto.frappeMajorVersion` / `resolvedRegistryVersion`).
 */
export function normalizeFrappeMajorVersion(
    frappeMajorVersion?: number,
    resolvedRegistryVersion?: number,
): FrappeMajorVersion {
    const candidate =
        typeof frappeMajorVersion === 'number' && frappeMajorVersion > 0
            ? frappeMajorVersion
            : typeof resolvedRegistryVersion === 'number' && resolvedRegistryVersion > 0
              ? resolvedRegistryVersion
              : 0;
    if (candidate <= 0) {
        return FrappeMajorVersion.Unknown;
    }
    if (candidate <= 14) {
        return FrappeMajorVersion.V14;
    }
    if (candidate === 15) {
        return FrappeMajorVersion.V15;
    }
    return FrappeMajorVersion.V16;
}

function stripInlineComment(line: string): string {
    let quote: string | undefined;
    for (let i = 0; i < line.length; i += 1) {
        const ch = line[i];
        if (quote) {
            if (ch === '\\') {
                i += 1;
                continue;
            }
            if (ch === quote) {
                quote = undefined;
            }
            continue;
        }
        if (ch === "'" || ch === '"') {
            quote = ch;
            continue;
        }
        if (ch === '#') {
            return line.slice(0, i);
        }
    }
    return line;
}

function splitTopLevelCommas(text: string): string[] {
    const parts: string[] = [];
    let depth = 0;
    let quote: string | undefined;
    let start = 0;

    for (let i = 0; i < text.length; i += 1) {
        const ch = text[i];
        if (quote) {
            if (ch === '\\') {
                i += 1;
                continue;
            }
            if (ch === quote) {
                quote = undefined;
            }
            continue;
        }
        if (ch === "'" || ch === '"') {
            quote = ch;
            continue;
        }
        if (ch === '(' || ch === '[' || ch === '{') {
            depth += 1;
            continue;
        }
        if (ch === ')' || ch === ']' || ch === '}') {
            depth = Math.max(0, depth - 1);
            continue;
        }
        if (ch === ',' && depth === 0) {
            const item = text.slice(start, i).trim();
            if (item) {
                parts.push(item);
            }
            start = i + 1;
        }
    }
    const tail = text.slice(start).trim();
    if (tail) {
        parts.push(tail);
    }
    return parts;
}

function collectBalancedParens(
    lines: readonly string[],
    startLine: number,
    openParenCol: number,
): { inner: string; endLine: number } | undefined {
    let depth = 0;
    let quote: string | undefined;
    let buffer = '';

    for (let lineIdx = startLine; lineIdx < lines.length; lineIdx += 1) {
        const cleaned = stripInlineComment(lines[lineIdx]);
        const colStart = lineIdx === startLine ? openParenCol : 0;
        for (let i = colStart; i < cleaned.length; i += 1) {
            const ch = cleaned[i];
            if (quote) {
                buffer += ch;
                if (ch === '\\' && i + 1 < cleaned.length) {
                    i += 1;
                    buffer += cleaned[i];
                    continue;
                }
                if (ch === quote) {
                    quote = undefined;
                }
                continue;
            }
            if (ch === "'" || ch === '"') {
                quote = ch;
                buffer += ch;
                continue;
            }
            if (ch === '(') {
                depth += 1;
                if (depth > 1) {
                    buffer += ch;
                }
                continue;
            }
            if (ch === ')') {
                depth -= 1;
                if (depth === 0) {
                    return { inner: buffer, endLine: lineIdx };
                }
                buffer += ch;
                continue;
            }
            if (depth >= 1) {
                buffer += ch;
            }
        }
        if (depth >= 1) {
            buffer += ' ';
        }
    }
    return undefined;
}

function extractBaseLeafName(expr: string): string {
    const withoutGeneric = expr.split('[')[0].trim();
    const segments = withoutGeneric.split('.');
    return (segments[segments.length - 1] ?? '').trim();
}

function collectTopLevelClasses(lines: readonly string[]): RawParsedClass[] {
    const rawClasses: Array<{ name: string; line: number; bodyStartLine: number; bases: string[] }> = [];

    for (let idx = 0; idx < lines.length; idx += 1) {
        const lineText = lines[idx];
        const match = lineText.match(CLASS_START_RE);
        if (!match) {
            continue;
        }
        const name = match[1];
        const openIdx = lineText.indexOf('(');
        const colonIdx = lineText.indexOf(':');
        if (openIdx === -1 || (colonIdx !== -1 && colonIdx < openIdx)) {
            rawClasses.push({ name, line: idx, bodyStartLine: idx + 1, bases: [] });
            continue;
        }
        const balanced = collectBalancedParens(lines, idx, openIdx);
        if (!balanced) {
            continue;
        }
        const bases = splitTopLevelCommas(balanced.inner)
            .map((entry) => extractBaseLeafName(entry))
            .filter(Boolean);
        rawClasses.push({ name, line: idx, bodyStartLine: balanced.endLine + 1, bases });
        idx = balanced.endLine;
    }

    return rawClasses.map((cls, i) => {
        let bodyEndLine = lines.length;
        const nextClassLine = i + 1 < rawClasses.length ? rawClasses[i + 1].line : lines.length;
        for (let lineIdx = cls.bodyStartLine; lineIdx < nextClassLine; lineIdx += 1) {
            const rawLine = lines[lineIdx];
            const trimmed = rawLine.trim();
            if (!trimmed || trimmed.startsWith('#')) {
                continue;
            }
            if (!rawLine.startsWith(' ') && !rawLine.startsWith('\t')) {
                bodyEndLine = lineIdx;
                break;
            }
        }
        if (bodyEndLine > nextClassLine) {
            bodyEndLine = nextClassLine;
        }
        return { ...cls, bodyEndLine };
    });
}

function classifyTestClasses(rawClasses: readonly RawParsedClass[]): Set<string> {
    const testClassNames = new Set<string>();
    for (const cls of rawClasses) {
        if (cls.bases.some((base) => DIRECT_TEST_BASE_RE.test(base))) {
            testClassNames.add(cls.name);
        }
    }
    let changed = true;
    while (changed) {
        changed = false;
        for (const cls of rawClasses) {
            if (testClassNames.has(cls.name)) {
                continue;
            }
            if (cls.bases.some((base) => testClassNames.has(base))) {
                testClassNames.add(cls.name);
                changed = true;
            }
        }
    }
    return testClassNames;
}

function unquoteStringLiteral(expr: string): string | undefined {
    const trimmed = expr.trim();
    if (trimmed.length < 2) {
        return undefined;
    }
    const first = trimmed[0];
    const last = trimmed[trimmed.length - 1];
    if ((first !== "'" && first !== '"') || last !== first) {
        return undefined;
    }
    return trimmed.slice(1, -1).replace(/\\(['"\\])/g, '$1');
}

/**
 * Mirrors Python `parameterized.to_safe_name`: replaces non-identifier runs with `_`.
 */
export function toSafeParamName(value: string): string {
    return value.replace(/[^a-zA-Z0-9_]+/g, '_');
}

function parseFirstArgLiteral(entryExpr: string): string | undefined {
    const trimmed = entryExpr.trim();
    const directStr = unquoteStringLiteral(trimmed);
    if (directStr !== undefined) {
        return directStr;
    }
    if ((trimmed.startsWith('(') && trimmed.endsWith(')')) || (trimmed.startsWith('[') && trimmed.endsWith(']'))) {
        const innerArgs = splitTopLevelCommas(trimmed.slice(1, -1));
        return innerArgs.length > 0 ? unquoteStringLiteral(innerArgs[0]) : undefined;
    }
    const paramCallMatch = trimmed.match(/^param\s*\(([\s\S]*)\)$/);
    if (paramCallMatch) {
        const innerArgs = splitTopLevelCommas(paramCallMatch[1]);
        return innerArgs.length > 0 ? unquoteStringLiteral(innerArgs[0]) : undefined;
    }
    return undefined;
}

function parseParameterizedCases(
    expandInner: string,
): { cases: Array<{ label: string; safeSuffix?: string }> } | { unknown: true } {
    const topArgs = splitTopLevelCommas(expandInner);
    if (topArgs.length === 0) {
        return { unknown: true };
    }
    const seqExpr = topArgs[0].trim();
    const isList = seqExpr.startsWith('[') && seqExpr.endsWith(']');
    const isTuple = seqExpr.startsWith('(') && seqExpr.endsWith(')');
    if (!isList && !isTuple) {
        return { unknown: true };
    }
    const elements = splitTopLevelCommas(seqExpr.slice(1, -1));
    if (elements.length === 0) {
        return { unknown: true };
    }
    const cases: Array<{ label: string; safeSuffix?: string }> = [];
    for (let idx = 0; idx < elements.length; idx += 1) {
        const strArg = parseFirstArgLiteral(elements[idx]);
        if (strArg !== undefined) {
            cases.push({ label: strArg, safeSuffix: toSafeParamName(strArg) });
        } else {
            cases.push({ label: String(idx) });
        }
    }
    return { cases };
}

function parseMethodsInClass(lines: readonly string[], cls: RawParsedClass): ParsedTestMethod[] {
    const methods: ParsedTestMethod[] = [];
    let pendingExpand: { cases: Array<{ label: string; safeSuffix?: string }> } | { unknown: true } | undefined;

    for (let idx = cls.bodyStartLine; idx < cls.bodyEndLine; idx += 1) {
        const lineText = lines[idx];
        const trimmed = lineText.trim();
        if (!trimmed || trimmed.startsWith('#')) {
            continue;
        }
        const expandMatch = lineText.match(PARAM_EXPAND_START_RE);
        if (expandMatch) {
            const openIdx = lineText.indexOf('(', expandMatch[1].length);
            const balanced = openIdx >= 0 ? collectBalancedParens(lines, idx, openIdx) : undefined;
            if (balanced) {
                pendingExpand = parseParameterizedCases(balanced.inner);
                idx = balanced.endLine;
            } else {
                pendingExpand = { unknown: true };
            }
            continue;
        }

        const methodMatch = lineText.match(TEST_METHOD_RE);
        if (methodMatch) {
            const methodName = methodMatch[2];
            if (pendingExpand && 'unknown' in pendingExpand) {
                methods.push({ name: methodName, line: idx, casesUnknown: true });
            } else if (pendingExpand && 'cases' in pendingExpand) {
                const parameterCases: ParsedParamCase[] = pendingExpand.cases.map((entry, caseIdx) => ({
                    label: entry.label,
                    runtimeName:
                        entry.safeSuffix !== undefined
                            ? `${methodName}_${caseIdx}_${entry.safeSuffix}`
                            : `${methodName}_${caseIdx}`,
                }));
                methods.push({ name: methodName, line: idx, parameterCases });
            } else {
                methods.push({ name: methodName, line: idx });
            }
            pendingExpand = undefined;
            continue;
        }

        if (!trimmed.startsWith('@')) {
            const indent = lineText.length - lineText.trimStart().length;
            if (indent <= 4) {
                pendingExpand = undefined;
            }
        }
    }

    return methods;
}

export function parseFrappeTestFile(content: string): ParsedTestClass[] {
    const lines = content.split(/\r?\n/);
    const rawClasses = collectTopLevelClasses(lines);
    const validNames = classifyTestClasses(rawClasses);

    const parsed: ParsedTestClass[] = [];
    for (const cls of rawClasses) {
        if (!validNames.has(cls.name)) {
            continue;
        }
        parsed.push({
            name: cls.name,
            line: cls.line,
            methods: parseMethodsInClass(lines, cls),
        });
    }
    return parsed;
}

export function scrubModuleName(name: string): string {
    return name
        .trim()
        .toLowerCase()
        .replace(/[\s-]+/g, '_');
}

export function parseModulesTxt(content: string): Map<string, string> {
    const map = new Map<string, string>();
    for (const rawLine of content.split(/\r?\n/)) {
        const clean = rawLine.trim();
        if (!clean || clean.startsWith('#')) {
            continue;
        }
        map.set(scrubModuleName(clean), clean);
    }
    return map;
}

/**
 * Mirrors Frappe's `iter_app_test_modules` / `run_all_tests` path rules.
 */
export function isDiscoverableTestPath(appPkgRelPath: string): boolean {
    const normalized = appPkgRelPath.replace(/\\/g, '/').replace(/^\/+/, '');
    if (!normalized || normalized.includes('doctype/doctype/boilerplate/')) {
        return false;
    }
    const parts = normalized.split('/').filter(Boolean);
    if (parts.length === 0) {
        return false;
    }
    const fileName = parts[parts.length - 1];
    if (!fileName.startsWith('test_') || !fileName.endsWith('.py') || fileName === 'test_runner.py') {
        return false;
    }
    for (let i = 0; i < parts.length - 1; i += 1) {
        const dir = parts[i];
        if (dir.startsWith('.') || SKIP_DIR_NAMES.has(dir)) {
            return false;
        }
    }
    return true;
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

export function classifyTestFile(
    filePath: string,
    apps: ReadonlyArray<{ name: string; path: string }>,
    modulesByApp?: ReadonlyMap<string, ReadonlyMap<string, string>>,
    doctypeHint?: DocTypeMetaHint,
): DiscoveredFileClassification | undefined {
    const resolvedFile = path.resolve(filePath);
    for (const app of apps) {
        const pkgDir = path.resolve(app.path, app.name);
        const rel = path.relative(pkgDir, resolvedFile);
        if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) {
            continue;
        }
        const parts = rel.split(path.sep).filter(Boolean);
        if (parts.length === 0 || !parts[parts.length - 1].endsWith('.py')) {
            continue;
        }
        const relativeFileLabel = parts.join('/');
        const moduleParts = [...parts];
        moduleParts[moduleParts.length - 1] = moduleParts[moduleParts.length - 1].slice(0, -3);
        const moduleDotted = [app.name, ...moduleParts].join('.');
        const moduleFolder = parts.length > 1 ? parts[0] : '(root)';
        const appModules = modulesByApp?.get(app.name);
        const moduleDefFromTxt = appModules?.get(scrubModuleName(moduleFolder));
        const moduleDefName = doctypeHint?.moduleDef || moduleDefFromTxt;

        return {
            appName: app.name,
            moduleDotted,
            relativeFileLabel,
            moduleFolder,
            ...(moduleDefName ? { moduleDefName } : {}),
            ...(doctypeHint?.doctypeName ? { doctypeName: doctypeHint.doctypeName } : {}),
            ...(doctypeHint?.isChildTable !== undefined ? { isChildTableDocType: doctypeHint.isChildTable } : {}),
        };
    }
    return undefined;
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
