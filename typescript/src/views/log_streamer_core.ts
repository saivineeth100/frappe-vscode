import * as fs from 'fs';
import * as path from 'path';

export interface ParsedTracebackSpan {
    startIndex: number;
    length: number;
    rawPath: string;
    lineNumber: number;
}

const TRACEBACK_FILE_RE = /File "([^"]+)", line (\d+)/g;

export function isAllowedBenchLogFile(filePath: string, benchRoot: string): boolean {
    if (!benchRoot || !filePath) {
        return false;
    }
    const logsDir = path.resolve(benchRoot, 'logs');
    const resolvedFile = path.resolve(filePath);
    if (!resolvedFile.toLowerCase().endsWith('.log')) {
        return false;
    }
    let realLogsDir: string;
    let realFile: string;
    try {
        realLogsDir = fs.realpathSync(logsDir);
        realFile = fs.realpathSync(resolvedFile);
    } catch {
        return false;
    }
    const rel = path.relative(realLogsDir, realFile);
    if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) {
        return false;
    }
    // Only allow direct .log files in <benchRoot>/logs/ (never nested or sites/*/logs/*)
    return !rel.includes(path.sep);
}

export function parseTracebackLinks(line: string): ParsedTracebackSpan[] {
    const spans: ParsedTracebackSpan[] = [];
    TRACEBACK_FILE_RE.lastIndex = 0;
    let match: RegExpExecArray | null;
    while ((match = TRACEBACK_FILE_RE.exec(line)) !== null) {
        const lineNum = Number.parseInt(match[2], 10);
        if (!Number.isFinite(lineNum) || lineNum < 1) {
            continue;
        }
        spans.push({
            startIndex: match.index,
            length: match[0].length,
            rawPath: match[1],
            lineNumber: lineNum,
        });
    }
    return spans;
}

export function mapTracebackPathToLocal(
    rawPath: string,
    benchRoot?: string,
    appPaths?: ReadonlyArray<{ name: string; path: string }>,
): string | undefined {
    const normalized = rawPath.replace(/\\/g, '/');

    if (fs.existsSync(rawPath)) {
        return rawPath;
    }

    // Match .../apps/<app>/<rest> from container or WSL paths
    const appsMarker = '/apps/';
    const appsIdx = normalized.lastIndexOf(appsMarker);
    if (appsIdx !== -1) {
        const tail = normalized.slice(appsIdx + appsMarker.length);
        const slashIdx = tail.indexOf('/');
        if (slashIdx !== -1) {
            const appName = tail.slice(0, slashIdx);
            const relInsideApp = tail.slice(slashIdx + 1);
            if (appPaths) {
                const matchedApp = appPaths.find((a) => a.name === appName);
                if (matchedApp) {
                    const candidate = path.join(matchedApp.path, ...relInsideApp.split('/'));
                    if (fs.existsSync(candidate)) {
                        return candidate;
                    }
                }
            }
            if (benchRoot) {
                const candidate = path.join(benchRoot, 'apps', appName, ...relInsideApp.split('/'));
                if (fs.existsSync(candidate)) {
                    return candidate;
                }
            }
        }
    }

    if (benchRoot && !path.isAbsolute(rawPath)) {
        const candidate = path.join(benchRoot, ...normalized.split('/'));
        if (fs.existsSync(candidate)) {
            return candidate;
        }
    }

    return undefined;
}
