import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as path from 'node:path';

/**
 * C20 Shared Webview Shell.
 *
 * Enforces strict nonce-based CSP, mandatory HTML escaping, closed typed message
 * validation (strict envelope keys + 256 KiB ingress cap), stale-generation discard,
 * hide/dispose cancellation, per-view queue depth cap (B08), 4 MiB per-DTO cap and
 * 16 MiB aggregate cap (B09), host-issued opaque navigation tokens with canonical
 * root containment & secret denylist, an 8-view active registry cap, and mandatory
 * `retainContextWhenHidden: false` (SLA-4).
 */

export const MAX_ACTIVE_WEBVIEWS = 8;
export const MAX_WEBVIEW_DTO_BYTES = 4 * 1024 * 1024;
export const MAX_AGGREGATE_WEBVIEW_DTO_BYTES = 16 * 1024 * 1024;
export const MAX_WEBVIEW_INGRESS_BYTES = 256 * 1024;
export const MAX_WEBVIEW_QUEUE_DEPTH = 32;

const ALLOWED_ENVELOPE_KEYS = new Set(['type', 'generation', 'payload']);

const SENSITIVE_BASENAMES = new Set([
    'site_config.json',
    'common_site_config.json',
    '.env',
    '.env.local',
    '.env.production',
    '.npmrc',
    '.pypirc',
    '.netrc',
    'id_rsa',
    'id_ed25519',
]);

const SENSITIVE_EXTENSIONS = new Set(['.pem', '.key', '.p12', '.pfx', '.jks']);

export interface AuthorizedPathCheck {
    readonly ok: boolean;
    readonly canonicalPath?: string;
    readonly reason?: string;
}

/**
 * Canonical realpath containment & sensitive-file denylist verifier shared by all
 * webviews and file-opening commands.
 */
export function isAuthorizedWorkspacePath(
    candidatePath: string,
    authorizedRoots: readonly string[],
): AuthorizedPathCheck {
    const raw = (candidatePath || '').trim();
    if (!raw || raw.includes('\0')) {
        return { ok: false, reason: 'Empty or invalid file path.' };
    }
    let realTarget: string;
    try {
        realTarget = fs.realpathSync(raw);
    } catch {
        return { ok: false, reason: 'Target file does not exist or cannot be resolved.' };
    }

    const base = path.basename(realTarget).toLowerCase();
    const ext = path.extname(realTarget).toLowerCase();
    const posixLower = realTarget.replace(/\\/g, '/').toLowerCase();
    if (
        SENSITIVE_BASENAMES.has(base) ||
        base.startsWith('.env.') ||
        SENSITIVE_EXTENSIONS.has(ext) ||
        posixLower.includes('/private/backups/') ||
        posixLower.endsWith('/private/backups') ||
        posixLower.includes('/.ssh/') ||
        posixLower.includes('/.aws/') ||
        posixLower.includes('/.gnupg/')
    ) {
        return { ok: false, reason: `Refusing to open denylisted sensitive path: "${base}".` };
    }

    const validRoots = authorizedRoots.filter((r) => typeof r === 'string' && r.trim().length > 0);
    if (validRoots.length === 0) {
        return { ok: false, reason: 'No authorized workspace roots are available.' };
    }

    for (const root of validRoots) {
        let realRoot: string;
        try {
            realRoot = fs.realpathSync(root);
        } catch {
            continue;
        }
        const normRoot = process.platform === 'win32' ? realRoot.toLowerCase() : realRoot;
        const normTarget = process.platform === 'win32' ? realTarget.toLowerCase() : realTarget;
        const rel = path.relative(normRoot, normTarget);
        if (rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel))) {
            return { ok: true, canonicalPath: realTarget };
        }
    }

    return { ok: false, reason: 'Target path escapes authorized workspace/bench roots.' };
}

export interface WebviewNavigationTarget {
    readonly filePath: string;
    readonly line?: number;
    readonly extensions?: readonly string[];
}

export interface WebviewCspBundle {
    nonce: string;
    csp: string;
}

export function buildStrictCsp(cspSource: string): WebviewCspBundle {
    const nonce = crypto.randomBytes(16).toString('base64');
    const csp = [
        "default-src 'none'",
        `img-src ${cspSource} data:`,
        `font-src ${cspSource}`,
        `style-src ${cspSource} 'unsafe-inline'`,
        `script-src 'nonce-${nonce}'`,
    ].join('; ');
    return { nonce, csp };
}

export function escapeHtml(raw: string): string {
    return raw
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

export interface SafeWebviewPanelOptions<TUri = unknown> {
    enableScripts: true;
    retainContextWhenHidden: false;
    localResourceRoots?: readonly TUri[];
}

/**
 * Mandatory panel/view options enforcing `retainContextWhenHidden: false` (SLA-4).
 * Lightweight state persistence is handled inside the webview via `vscode.getState()/setState()`.
 */
export function createWebviewPanelOptions<TUri = unknown>(
    localResourceRoots?: readonly TUri[],
): SafeWebviewPanelOptions<TUri> {
    if (localResourceRoots && localResourceRoots.length > 0) {
        return {
            enableScripts: true,
            retainContextWhenHidden: false,
            localResourceRoots,
        };
    }
    return {
        enableScripts: true,
        retainContextWhenHidden: false,
    };
}

export interface ClosedWebviewMessage {
    type: string;
    generation?: number;
    payload?: unknown;
}

export interface MessageValidationResult {
    ok: boolean;
    message?: ClosedWebviewMessage;
    reason?: string;
}

export function validateClosedMessage(
    raw: unknown,
    allowedTypes: ReadonlySet<string>,
    maxIngressBytes = MAX_WEBVIEW_INGRESS_BYTES,
): MessageValidationResult {
    if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) {
        return { ok: false, reason: 'Webview message must be a plain object.' };
    }
    const record = raw as Record<string, unknown>;
    for (const key of Object.keys(record)) {
        if (!ALLOWED_ENVELOPE_KEYS.has(key)) {
            return { ok: false, reason: `Unexpected envelope key in webview message: "${key}".` };
        }
    }
    if (typeof record.type !== 'string' || !allowedTypes.has(record.type)) {
        return { ok: false, reason: `Disallowed webview message type: "${String(record.type)}".` };
    }
    if (
        record.generation !== undefined &&
        (typeof record.generation !== 'number' || !Number.isFinite(record.generation))
    ) {
        return { ok: false, reason: 'Invalid message generation number.' };
    }
    try {
        const serialized = JSON.stringify(record);
        const bytes = Buffer.byteLength(serialized ?? '', 'utf8');
        if (bytes > maxIngressBytes) {
            return {
                ok: false,
                reason: `Webview ingress message exceeds ${maxIngressBytes}-byte limit (${bytes} bytes).`,
            };
        }
    } catch {
        return { ok: false, reason: 'Webview message is not JSON-serializable.' };
    }
    return {
        ok: true,
        message: {
            type: record.type,
            ...(typeof record.generation === 'number' ? { generation: record.generation } : {}),
            ...(record.payload !== undefined ? { payload: record.payload } : {}),
        },
    };
}

export interface WebviewDisposable {
    dispose(): void;
}

export interface WebviewSessionConfig {
    viewId: string;
    allowedMessageTypes: Iterable<string>;
    postMessage: (message: unknown) => unknown;
    maxDtoBytes?: number;
    maxQueueDepth?: number;
}

export type PostProjectionResult =
    | { status: 'posted'; generation: number; bytes: number }
    | { status: 'stale'; generation: number; currentGeneration: number }
    | { status: 'oversized'; bytes: number; limit: number }
    | { status: 'disposed' };

export class WebviewSession {
    public readonly viewId: string;
    private readonly allowedTypes: ReadonlySet<string>;
    private readonly postMessageFn: (message: unknown) => unknown;
    private readonly maxDtoBytes: number;
    private readonly maxQueueDepth: number;
    private generation = 0;
    private disposed = false;
    private activeReadController: AbortController | undefined;
    private readonly disposables: WebviewDisposable[] = [];
    private readonly navTokens = new Map<string, WebviewNavigationTarget>();
    private activeIncomingQueueDepth = 0;
    private lastProjectionBytes = 0;
    private boundRegistry: WebviewRegistry | undefined;

    constructor(config: WebviewSessionConfig) {
        this.viewId = config.viewId;
        this.allowedTypes = new Set(config.allowedMessageTypes);
        this.postMessageFn = config.postMessage;
        this.maxDtoBytes = config.maxDtoBytes ?? MAX_WEBVIEW_DTO_BYTES;
        this.maxQueueDepth = config.maxQueueDepth ?? MAX_WEBVIEW_QUEUE_DEPTH;
    }

    public get currentGeneration(): number {
        return this.generation;
    }

    public get isDisposed(): boolean {
        return this.disposed;
    }

    public get projectionBytes(): number {
        return this.lastProjectionBytes;
    }

    /** @internal */
    public _attachRegistry(registry: WebviewRegistry | undefined): void {
        this.boundRegistry = registry;
    }

    public nextGeneration(): number {
        this.cancelInFlightReads();
        this.navTokens.clear();
        this.generation += 1;
        return this.generation;
    }

    public registerNavigationToken(target: WebviewNavigationTarget): string {
        const token = crypto.randomBytes(12).toString('base64url');
        this.navTokens.set(token, { ...target });
        return token;
    }

    public resolveNavigationToken(token: string): WebviewNavigationTarget | undefined {
        if (this.disposed || typeof token !== 'string') {
            return undefined;
        }
        return this.navTokens.get(token);
    }

    public createReadSignal(): AbortSignal {
        this.cancelInFlightReads();
        this.activeReadController = new AbortController();
        if (this.disposed) {
            this.activeReadController.abort();
        }
        return this.activeReadController.signal;
    }

    public cancelInFlightReads(): void {
        if (this.activeReadController) {
            this.activeReadController.abort();
            this.activeReadController = undefined;
        }
    }

    public handleVisibilityChange(visible: boolean): void {
        if (!visible) {
            // Release in-flight read work when hidden (SLA-4).
            this.cancelInFlightReads();
        }
    }

    public validateIncoming(raw: unknown): MessageValidationResult {
        if (this.disposed) {
            return { ok: false, reason: 'Webview session is disposed.' };
        }
        if (this.activeIncomingQueueDepth >= this.maxQueueDepth) {
            return { ok: false, reason: `Webview message queue cap (${this.maxQueueDepth}) exceeded.` };
        }
        return validateClosedMessage(raw, this.allowedTypes);
    }

    public async handleBoundedMessage(
        raw: unknown,
        handler: (msg: ClosedWebviewMessage) => Promise<void> | void,
    ): Promise<MessageValidationResult> {
        const validated = this.validateIncoming(raw);
        if (!validated.ok || !validated.message) {
            return validated;
        }
        this.activeIncomingQueueDepth += 1;
        try {
            await handler(validated.message);
        } finally {
            this.activeIncomingQueueDepth = Math.max(0, this.activeIncomingQueueDepth - 1);
        }
        return validated;
    }

    public postProjection(generation: number, payload: unknown): PostProjectionResult {
        if (this.disposed) {
            return { status: 'disposed' };
        }
        if (generation !== this.generation) {
            return { status: 'stale', generation, currentGeneration: this.generation };
        }
        const serialized = JSON.stringify(payload);
        const bytes = Buffer.byteLength(serialized ?? '', 'utf8');
        if (bytes > this.maxDtoBytes) {
            return { status: 'oversized', bytes, limit: this.maxDtoBytes };
        }
        if (this.boundRegistry && !this.boundRegistry.tryReserveBytes(this.viewId, bytes)) {
            return {
                status: 'oversized',
                bytes,
                limit: this.boundRegistry.maxAggregateBytes,
            };
        }
        this.lastProjectionBytes = bytes;
        this.postMessageFn(payload);
        return { status: 'posted', generation, bytes };
    }

    public registerDisposable(disposable: WebviewDisposable): void {
        if (this.disposed) {
            disposable.dispose();
            return;
        }
        this.disposables.push(disposable);
    }

    public dispose(): void {
        if (this.disposed) {
            return;
        }
        this.disposed = true;
        this.cancelInFlightReads();
        this.navTokens.clear();
        this.lastProjectionBytes = 0;
        this.boundRegistry?.releaseBytes(this.viewId);
        this.boundRegistry = undefined;
        for (const d of this.disposables.splice(0).reverse()) {
            try {
                d.dispose();
            } catch {
                // Ignore cleanup errors during teardown.
            }
        }
    }
}

export class WebviewRegistry {
    private readonly sessions = new Map<string, WebviewSession>();
    private readonly bytesByView = new Map<string, number>();
    private readonly maxActive: number;
    public readonly maxAggregateBytes: number;

    constructor(maxActive = MAX_ACTIVE_WEBVIEWS, maxAggregateBytes = MAX_AGGREGATE_WEBVIEW_DTO_BYTES) {
        this.maxActive = maxActive;
        this.maxAggregateBytes = maxAggregateBytes;
    }

    public get activeCount(): number {
        return this.sessions.size;
    }

    public get aggregateProjectionBytes(): number {
        let total = 0;
        for (const v of this.bytesByView.values()) {
            total += v;
        }
        return total;
    }

    public tryReserveBytes(viewId: string, nextBytes: number): boolean {
        const prev = this.bytesByView.get(viewId) ?? 0;
        const projected = this.aggregateProjectionBytes - prev + nextBytes;
        if (projected > this.maxAggregateBytes) {
            return false;
        }
        this.bytesByView.set(viewId, nextBytes);
        return true;
    }

    public releaseBytes(viewId: string): void {
        this.bytesByView.delete(viewId);
    }

    public register(session: WebviewSession): void {
        if (this.sessions.has(session.viewId)) {
            this.sessions.get(session.viewId)?.dispose();
            this.sessions.delete(session.viewId);
            this.bytesByView.delete(session.viewId);
        }
        if (this.sessions.size >= this.maxActive) {
            throw new Error(
                `Active webview limit (${this.maxActive}) reached. Close an open Frappe panel before opening another.`,
            );
        }
        this.sessions.set(session.viewId, session);
        session._attachRegistry(this);
    }

    public unregister(viewId: string): void {
        const existing = this.sessions.get(viewId);
        existing?._attachRegistry(undefined);
        this.sessions.delete(viewId);
        this.bytesByView.delete(viewId);
    }

    public disposeAll(): void {
        for (const session of this.sessions.values()) {
            session.dispose();
        }
        this.sessions.clear();
        this.bytesByView.clear();
    }
}
