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

// ---------------------------------------------------------------------------
// F065 Structured Multi-Process Log Stream Bounds & Redaction (SLA-7 / SLA-8)
// ---------------------------------------------------------------------------

export const MAX_LOG_STREAMS = 4;
export const LOG_CHUNK_BYTES = 64 * 1024;
export const LOG_RING_BYTES = 1024 * 1024;

const SECRET_RE = /(?:password|passwd|api_secret|api_key|token|authorization)\s*[:=]\s*([^\s,'"&]+)/gi;
const STATIC_ASSET_RE = /GET\s+\/assets\/[^\s]+\s+HTTP\/[0-9.]+"\s+(?:200|304)\b/;

export type LogSeverity = 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR' | 'CRITICAL' | 'UNKNOWN';

export interface StructuredLogEntry {
    process: string;
    severity: LogSeverity;
    text: string;
    isStaticAsset: boolean;
    isGapMarker?: boolean;
}

export function redactLogLine(line: string): string {
    return line.replace(SECRET_RE, (full, secretVal: string) => full.replace(secretVal, '<redacted>'));
}

export function classifyLogSeverity(line: string): LogSeverity {
    if (/\bCRITICAL\b/i.test(line)) {
        return 'CRITICAL';
    }
    if (/\b(?:ERROR|Traceback|Exception)\b/i.test(line)) {
        return 'ERROR';
    }
    if (/\bWARN(?:ING)?\b/i.test(line)) {
        return 'WARNING';
    }
    if (/\bINFO\b/i.test(line)) {
        return 'INFO';
    }
    if (/\bDEBUG\b/i.test(line)) {
        return 'DEBUG';
    }
    return 'UNKNOWN';
}

export class BoundedLogRing {
    private entries: StructuredLogEntry[] = [];
    private totalBytes = 0;
    private cursorOffset = 0;

    private readonly maxBytes: number;

    constructor(maxBytes = LOG_RING_BYTES) {
        this.maxBytes = maxBytes;
    }

    public get byteCursor(): number {
        return this.cursorOffset;
    }

    public get sizeBytes(): number {
        return this.totalBytes;
    }

    public appendChunk(processName: string, chunk: string, fileSizeBytes: number): void {
        if (fileSizeBytes < this.cursorOffset) {
            this.pushEntry({
                process: processName,
                severity: 'WARNING',
                text: `[log rotated or truncated: offset reset ${this.cursorOffset} -> 0]`,
                isStaticAsset: false,
                isGapMarker: true,
            });
            this.cursorOffset = 0;
        }
        const safeChunk = chunk.slice(0, LOG_CHUNK_BYTES);
        for (const rawLine of safeChunk.split(/\r?\n/)) {
            if (!rawLine) {
                continue;
            }
            const redacted = redactLogLine(rawLine);
            this.pushEntry({
                process: processName,
                severity: classifyLogSeverity(redacted),
                text: redacted,
                isStaticAsset: STATIC_ASSET_RE.test(redacted),
            });
        }
        this.cursorOffset = fileSizeBytes;
    }

    private pushEntry(entry: StructuredLogEntry): void {
        const byteLen = Buffer.byteLength(entry.text, 'utf8');
        this.entries.push(entry);
        this.totalBytes += byteLen;
        while (this.totalBytes > this.maxBytes && this.entries.length > 1) {
            const removed = this.entries.shift()!;
            this.totalBytes -= Buffer.byteLength(removed.text, 'utf8');
        }
    }

    /** Filter entries without mutating the underlying byte cursor or ring contents. */
    public filter(opts: {
        process?: string;
        severity?: LogSeverity;
        hideStaticAssets?: boolean;
    }): StructuredLogEntry[] {
        return this.entries.filter((e) => {
            if (opts.process && e.process !== opts.process) {
                return false;
            }
            if (opts.severity && e.severity !== opts.severity) {
                return false;
            }
            if (opts.hideStaticAssets && e.isStaticAsset) {
                return false;
            }
            return true;
        });
    }
}

export class LogStreamRegistry {
    private readonly active = new Map<string, () => void>();

    public get count(): number {
        return this.active.size;
    }

    public register(id: string, dispose: () => void): boolean {
        if (this.active.has(id)) {
            return true;
        }
        if (this.active.size >= MAX_LOG_STREAMS) {
            return false;
        }
        this.active.set(id, dispose);
        return true;
    }

    public close(id: string): void {
        const fn = this.active.get(id);
        if (fn) {
            this.active.delete(id);
            fn();
        }
    }

    public disposeAll(): void {
        for (const fn of this.active.values()) {
            fn();
        }
        this.active.clear();
    }
}

