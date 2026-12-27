import * as fs from 'fs';
import * as path from 'path';

export interface ParsedTracebackSpan {
    startIndex: number;
    length: number;
    rawPath: string;
    lineNumber: number;
}

const TRACEBACK_FILE_RE = /File "([^"]+)", line (\d+)/g;

export function isAllowedBenchLogFile(filePath: string, benchRoot: string, site?: string): boolean {
    if (!benchRoot || !filePath) {
        return false;
    }
    const resolvedFile = path.resolve(filePath);
    if (!resolvedFile.toLowerCase().endsWith('.log')) {
        return false;
    }

    const allowedDirs = [path.resolve(benchRoot, 'logs')];
    if (site && /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$/.test(site) && !site.includes('..')) {
        allowedDirs.push(path.resolve(benchRoot, 'sites', site, 'logs'));
    }

    let realFile: string;
    try {
        realFile = fs.realpathSync(resolvedFile);
    } catch {
        return false;
    }

    for (const dir of allowedDirs) {
        let realDir: string;
        try {
            realDir = fs.realpathSync(dir);
        } catch {
            continue;
        }
        const rel = path.relative(realDir, realFile);
        if (rel && !rel.startsWith('..') && !path.isAbsolute(rel) && !rel.includes(path.sep)) {
            return true;
        }
    }
    return false;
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

function isContainedInAnyRoot(candidatePath: string, roots: readonly string[]): string | undefined {
    let realCandidate: string;
    try {
        realCandidate = fs.realpathSync(candidatePath);
    } catch {
        return undefined;
    }
    for (const root of roots) {
        if (!root) {
            continue;
        }
        let realRoot: string;
        try {
            realRoot = fs.realpathSync(root);
        } catch {
            continue;
        }
        const rel = path.relative(realRoot, realCandidate);
        if (rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel))) {
            return realCandidate;
        }
    }
    return undefined;
}

export function mapTracebackPathToLocal(
    rawPath: string,
    benchRoot?: string,
    appPaths?: ReadonlyArray<{ name: string; path: string }>,
): string | undefined {
    const normalized = rawPath.replace(/\\/g, '/');
    const authorizedRoots: string[] = [];
    if (benchRoot) {
        authorizedRoots.push(benchRoot);
    }
    if (appPaths) {
        for (const app of appPaths) {
            if (app.path) {
                authorizedRoots.push(app.path);
            }
        }
    }
    if (authorizedRoots.length === 0) {
        return undefined;
    }

    if (fs.existsSync(rawPath)) {
        const contained = isContainedInAnyRoot(rawPath, authorizedRoots);
        if (contained) {
            return contained;
        }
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
                    const contained = isContainedInAnyRoot(candidate, authorizedRoots);
                    if (contained) {
                        return contained;
                    }
                }
            }
            if (benchRoot) {
                const candidate = path.join(benchRoot, 'apps', appName, ...relInsideApp.split('/'));
                const contained = isContainedInAnyRoot(candidate, authorizedRoots);
                if (contained) {
                    return contained;
                }
            }
        }
    }

    if (benchRoot && !path.isAbsolute(rawPath)) {
        const candidate = path.join(benchRoot, ...normalized.split('/'));
        const contained = isContainedInAnyRoot(candidate, authorizedRoots);
        if (contained) {
            return contained;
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

// Ordered patterns replacing ONLY the value span (preserving key names even when key === value).
const AUTH_SCHEME_RE = /\b(authorization\s*[:=]\s*(?:bearer|token|basic)\s+)([^\r\n]+)/gi;
const JSON_COOKIE_RE = /(["'](?:set-cookie|cookie)["']\s*:\s*)(?:"[^"]*"|'[^']*'|[^\s,}\]]+)/gi;
const COOKIE_HEADER_RE = /\b((?:set-cookie|cookie)\s*:\s*)([^\r\n]+)/gi;
const KV_SECRET_RE =
    /\b([a-z0-9_]*(?:password|passwd|api_secret|api_key|secret_key|private_key|secret|token|authorization)(?:["'])?\s*[:=]\s*)(?!(?:bearer|token|basic)\s+<redacted>)(?:"[^"]*"|'[^']*'|[^\s,'"&]+)/gi;
const STATIC_ASSET_RE = /GET\s+\/assets\/[^\s]+\s+HTTP\/[0-9.]+"\s+(?:200|304)\b/;

export type LogSeverity = 'DEBUG' | 'INFO' | 'WARNING' | 'ERROR' | 'CRITICAL' | 'UNKNOWN';

export interface StructuredLogEntry {
    seq: number;
    process: string;
    severity: LogSeverity;
    text: string;
    isStaticAsset: boolean;
    isGapMarker?: boolean;
}

export function redactLogLine(line: string): string {
    return line
        .replace(AUTH_SCHEME_RE, '$1<redacted>')
        .replace(JSON_COOKIE_RE, '$1"<redacted>"')
        .replace(COOKIE_HEADER_RE, '$1<redacted>')
        .replace(KV_SECRET_RE, '$1<redacted>');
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

/**
 * Determine expected UTF-8 sequence length from a lead byte (1..4), or 0 for continuation/invalid bytes.
 */
function utf8SequenceLength(leadByte: number): number {
    if ((leadByte & 0x80) === 0x00) {
        return 1;
    }
    if ((leadByte & 0xe0) === 0xc0) {
        return 2;
    }
    if ((leadByte & 0xf0) === 0xe0) {
        return 3;
    }
    if ((leadByte & 0xf8) === 0xf0) {
        return 4;
    }
    return 0;
}

/**
 * Slice a UTF-8 buffer to at most `maxBytes` without splitting a multi-byte UTF-8 sequence.
 * When `mayHaveTrailingContinuation` is true (e.g. bounded file read where more bytes follow),
 * also steps back past an incomplete trailing multi-byte sequence at the end of `buf`.
 */
function sliceUtf8Safe(
    buf: Buffer,
    maxBytes: number,
    mayHaveTrailingContinuation = false,
): { text: string; bytesConsumed: number; truncated: boolean } {
    const truncated = buf.length > maxBytes;
    let end = Math.min(buf.length, maxBytes);

    if (truncated || mayHaveTrailingContinuation) {
        // Walk back at most 3 bytes to find the lead byte of the trailing character.
        let leadIdx = end - 1;
        while (leadIdx >= 0 && end - leadIdx <= 4 && (buf[leadIdx] & 0xc0) === 0x80) {
            leadIdx -= 1;
        }
        if (leadIdx >= 0 && end - leadIdx <= 4) {
            const expectedLen = utf8SequenceLength(buf[leadIdx]);
            const actualLen = end - leadIdx;
            if (expectedLen > actualLen) {
                end = leadIdx;
            }
        }
        if (end === 0 && buf.length > 0) {
            end = Math.min(buf.length, maxBytes);
        }
    }

    return {
        text: buf.subarray(0, end).toString('utf8'),
        bytesConsumed: end,
        truncated: truncated || end < buf.length,
    };
}

export interface BoundedFileReadResult {
    readonly rotated: boolean;
    readonly text: string;
    readonly bytesRead: number;
    readonly fileSizeBytes: number;
    readonly nextOffset: number;
    readonly hasMore: boolean;
}

/**
 * Byte-accurate bounded incremental file read (max 64 KiB per read, SLA-7).
 */
export function readBoundedLogChunk(
    filePath: string,
    currentOffset: number,
    maxBytes = LOG_CHUNK_BYTES,
): BoundedFileReadResult {
    const stat = fs.statSync(filePath);
    let offset = currentOffset;
    let rotated = false;
    if (stat.size < offset) {
        offset = 0;
        rotated = true;
    }
    const available = stat.size - offset;
    if (available <= 0) {
        return {
            rotated,
            text: '',
            bytesRead: 0,
            fileSizeBytes: stat.size,
            nextOffset: offset,
            hasMore: false,
        };
    }

    const toRead = Math.min(available, Math.max(1, maxBytes));
    const buf = Buffer.alloc(toRead);
    const fd = fs.openSync(filePath, 'r');
    let actualRead = 0;
    try {
        actualRead = fs.readSync(fd, buf, 0, toRead, offset);
    } finally {
        fs.closeSync(fd);
    }

    const hasMoreAfterRaw = offset + actualRead < stat.size;
    const sliced = sliceUtf8Safe(buf.subarray(0, actualRead), actualRead, hasMoreAfterRaw);
    const nextOffset = offset + sliced.bytesConsumed;
    return {
        rotated,
        text: sliced.text,
        bytesRead: sliced.bytesConsumed,
        fileSizeBytes: stat.size,
        nextOffset,
        hasMore: nextOffset < stat.size,
    };
}

export class BoundedLogRing {
    private entries: StructuredLogEntry[] = [];
    private totalBytes = 0;
    private cursorOffset = 0;
    private nextSeq = 1;
    private pendingLine = '';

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

    private emitRedactedLine(processName: string, rawLine: string): void {
        if (!rawLine) {
            return;
        }
        const redacted = redactLogLine(rawLine);
        this.pushEntry({
            process: processName,
            severity: classifyLogSeverity(redacted),
            text: redacted,
            isStaticAsset: STATIC_ASSET_RE.test(redacted),
        });
    }

    public flushPending(processName: string): void {
        if (!this.pendingLine) {
            return;
        }
        const tail = this.pendingLine;
        this.pendingLine = '';
        this.emitRedactedLine(processName, tail);
    }

    /**
     * Append a bounded UTF-8 chunk (<= 64 KiB) to the ring, redacting secrets before buffering.
     * Buffers incomplete trailing lines across chunk boundaries so secrets split across 64 KiB
     * reads are redacted intact before entering the ring.
     * Advances `byteCursor` strictly by bytes consumed (never silently dropping trailing bytes).
     * Returns the exact number of UTF-8 bytes consumed from *chunk*.
     */
    public appendChunk(processName: string, chunk: string, fileSizeBytes: number): number {
        if (fileSizeBytes < this.cursorOffset) {
            this.flushPending(processName);
            this.pushEntry({
                process: processName,
                severity: 'WARNING',
                text: `[log rotated or truncated: offset reset ${this.cursorOffset} -> 0]`,
                isStaticAsset: false,
                isGapMarker: true,
            });
            this.cursorOffset = 0;
        }
        const rawBuf = Buffer.from(chunk, 'utf8');
        const sliced = sliceUtf8Safe(rawBuf, LOG_CHUNK_BYTES);
        const combined = this.pendingLine + sliced.text;
        const lines = combined.split(/\r?\n/);
        const endsWithNewline = combined.endsWith('\n') || combined.endsWith('\r');
        const trailing = endsWithNewline ? '' : (lines.pop() ?? '');
        for (const rawLine of lines) {
            this.emitRedactedLine(processName, rawLine);
        }
        if (trailing) {
            if (Buffer.byteLength(trailing, 'utf8') >= LOG_CHUNK_BYTES) {
                // Bound memory for pathological single lines without newlines.
                this.pendingLine = '';
                this.emitRedactedLine(processName, trailing);
            } else {
                this.pendingLine = trailing;
            }
        } else {
            this.pendingLine = '';
        }
        if (sliced.truncated) {
            this.cursorOffset = Math.min(fileSizeBytes, this.cursorOffset + sliced.bytesConsumed);
        } else {
            this.cursorOffset = fileSizeBytes;
        }
        return sliced.bytesConsumed;
    }

    public pushGapMarker(processName: string, message: string, opts?: { resetCursor?: boolean }): void {
        if (opts?.resetCursor) {
            this.flushPending(processName);
            this.cursorOffset = 0;
        }
        this.pushEntry({
            process: processName,
            severity: 'WARNING',
            text: message,
            isStaticAsset: false,
            isGapMarker: true,
        });
    }

    private pushEntry(entry: Omit<StructuredLogEntry, 'seq'>): void {
        const stamped: StructuredLogEntry = { ...entry, seq: this.nextSeq++ };
        const byteLen = Buffer.byteLength(stamped.text, 'utf8');
        this.entries.push(stamped);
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
        severities?: ReadonlyArray<LogSeverity>;
        hideStaticAssets?: boolean;
        correlation?: string;
        afterSeq?: number;
    }): StructuredLogEntry[] {
        const allowedSev =
            opts.severities && opts.severities.length > 0
                ? new Set(opts.severities)
                : opts.severity
                  ? new Set([opts.severity])
                  : undefined;
        const corrNeedle = opts.correlation?.trim().toLowerCase() || '';
        const afterSeq = opts.afterSeq ?? 0;

        return this.entries.filter((e) => {
            if (e.seq <= afterSeq) {
                return false;
            }
            if (opts.process && e.process !== opts.process) {
                return false;
            }
            // Always preserve rotation/skip gap markers regardless of severity/correlation filter.
            if (e.isGapMarker) {
                return true;
            }
            if (allowedSev && !allowedSev.has(e.severity)) {
                return false;
            }
            if (opts.hideStaticAssets && e.isStaticAsset) {
                return false;
            }
            if (corrNeedle && !e.text.toLowerCase().includes(corrNeedle)) {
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
