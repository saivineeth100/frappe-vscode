import * as crypto from 'node:crypto';

/**
 * C20 Shared Webview Shell.
 *
 * Enforces strict nonce-based CSP, mandatory HTML escaping, closed typed message
 * validation, stale-generation discard, hide/dispose cancellation, a 4 MiB DTO cap,
 * an 8-view active registry cap, and mandatory `retainContextWhenHidden: false` (SLA-4).
 */

export const MAX_ACTIVE_WEBVIEWS = 8;
export const MAX_WEBVIEW_DTO_BYTES = 4 * 1024 * 1024;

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

export interface SafeWebviewPanelOptions {
    enableScripts: true;
    retainContextWhenHidden: false;
}

/**
 * Mandatory panel/view options enforcing `retainContextWhenHidden: false` (SLA-4).
 * Lightweight state persistence is handled inside the webview via `vscode.getState()/setState()`.
 */
export function createWebviewPanelOptions(): SafeWebviewPanelOptions {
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
): MessageValidationResult {
    if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) {
        return { ok: false, reason: 'Webview message must be a plain object.' };
    }
    const record = raw as Record<string, unknown>;
    if (typeof record.type !== 'string' || !allowedTypes.has(record.type)) {
        return { ok: false, reason: `Disallowed webview message type: "${String(record.type)}".` };
    }
    if (record.generation !== undefined && (typeof record.generation !== 'number' || !Number.isFinite(record.generation))) {
        return { ok: false, reason: 'Invalid message generation number.' };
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
    private generation = 0;
    private disposed = false;
    private activeReadController: AbortController | undefined;
    private readonly disposables: WebviewDisposable[] = [];

    constructor(config: WebviewSessionConfig) {
        this.viewId = config.viewId;
        this.allowedTypes = new Set(config.allowedMessageTypes);
        this.postMessageFn = config.postMessage;
        this.maxDtoBytes = config.maxDtoBytes ?? MAX_WEBVIEW_DTO_BYTES;
    }

    public get currentGeneration(): number {
        return this.generation;
    }

    public get isDisposed(): boolean {
        return this.disposed;
    }

    public nextGeneration(): number {
        this.cancelInFlightReads();
        this.generation += 1;
        return this.generation;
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
        return validateClosedMessage(raw, this.allowedTypes);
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
    private readonly maxActive: number;

    constructor(maxActive = MAX_ACTIVE_WEBVIEWS) {
        this.maxActive = maxActive;
    }

    public get activeCount(): number {
        return this.sessions.size;
    }

    public register(session: WebviewSession): void {
        if (this.sessions.has(session.viewId)) {
            this.sessions.get(session.viewId)?.dispose();
            this.sessions.delete(session.viewId);
        }
        if (this.sessions.size >= this.maxActive) {
            throw new Error(
                `Active webview limit (${this.maxActive}) reached. Close an open Frappe panel before opening another.`,
            );
        }
        this.sessions.set(session.viewId, session);
    }

    public unregister(viewId: string): void {
        this.sessions.delete(viewId);
    }

    public disposeAll(): void {
        for (const session of this.sessions.values()) {
            session.dispose();
        }
        this.sessions.clear();
    }
}
