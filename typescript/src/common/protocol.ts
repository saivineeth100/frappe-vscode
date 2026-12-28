/**
 * C02 Host Protocol Client (strict leaf - zero imports from VS Code or higher layers).
 *
 * Validates typed JSON-RPC / custom LSP DTOs and enforces monotonic generation
 * and AbortSignal cancellation checks so stale responses never overwrite newer UI state.
 */

export interface ProtocolTransport {
    isRunning(): boolean;
    sendRequest<T>(method: string, params?: unknown): Promise<T>;
    sendNotification(method: string, params?: unknown): void | Promise<void>;
}

export type ProtocolResult<T> =
    | { status: 'ok'; data: T; generation: number }
    | { status: 'stale'; generation: number; currentGeneration: number }
    | { status: 'cancelled'; generation: number }
    | { status: 'unavailable'; reason: string }
    | { status: 'error'; message: string };

export interface ProtocolRequestOptions<T> {
    expectedGeneration: number;
    signal?: AbortSignal;
    validate: (raw: unknown) => T;
}

export interface PagedResponse<T = unknown> {
    items: T[];
    total: number;
    nextCursor: string | null;
}

export interface BenchDetectedDto {
    isBenchWorkspace: boolean;
    mode: 'bench' | 'single_app' | 'none';
    benchRoot?: string;
    defaultSite?: string;
    availableSites: string[];
    pythonVersion?: string;
    frappeVersion?: string;
    frappeMajorVersion?: number;
    resolvedRegistryVersion?: number;
    apps: Array<{ name: string; version?: string; branch?: string }>;
}

export interface EditorContextChangedDto {
    apps: string[];
    source: string;
}

export interface McpReadyDto {
    url: string;
    token: string;
    port?: number;
    mode?: string;
    toolCount?: number;
    resourceCount?: number;
    benchRoot?: string;
    apps?: Array<{ name: string; version?: string | null }>;
    version?: string;
}

export function isGenerationCurrent(expectedGeneration: number, currentGeneration: number): boolean {
    return expectedGeneration === currentGeneration;
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function validatePagedResponse<T = unknown>(raw: unknown): PagedResponse<T> {
    if (!isPlainRecord(raw) || !Array.isArray(raw.items)) {
        throw new Error('Malformed paged response: expected object with items array');
    }
    const items = raw.items as T[];
    const countsTotal =
        isPlainRecord(raw.counts) && typeof raw.counts.total === 'number' && Number.isFinite(raw.counts.total)
            ? raw.counts.total
            : undefined;
    const total =
        countsTotal !== undefined
            ? countsTotal
            : typeof raw.total === 'number' && Number.isFinite(raw.total)
              ? raw.total
              : items.length;
    const nextCursor = typeof raw.nextCursor === 'string' && raw.nextCursor.length > 0 ? raw.nextCursor : null;
    return { items, total, nextCursor };
}

export function validateBenchDetectedPayload(raw: unknown): BenchDetectedDto {
    if (!isPlainRecord(raw)) {
        return {
            isBenchWorkspace: false,
            mode: 'none',
            availableSites: [],
            apps: [],
        };
    }
    const mode = raw.mode === 'bench' || raw.mode === 'single_app' ? raw.mode : 'none';
    const availableSites = Array.isArray(raw.availableSites)
        ? raw.availableSites.filter((entry): entry is string => typeof entry === 'string' && entry.trim().length > 0)
        : [];
    const apps: Array<{ name: string; version?: string; branch?: string }> = [];
    if (Array.isArray(raw.apps)) {
        for (const entry of raw.apps) {
            if (isPlainRecord(entry) && typeof entry.name === 'string' && entry.name.trim().length > 0) {
                apps.push({
                    name: entry.name,
                    ...(typeof entry.version === 'string' ? { version: entry.version } : {}),
                    ...(typeof entry.branch === 'string' ? { branch: entry.branch } : {}),
                });
            }
        }
    }
    return {
        isBenchWorkspace: Boolean(raw.isBenchWorkspace),
        mode,
        ...(typeof raw.benchRoot === 'string' && raw.benchRoot.trim().length > 0
            ? { benchRoot: raw.benchRoot.trim() }
            : {}),
        ...(typeof raw.defaultSite === 'string' && raw.defaultSite.trim().length > 0
            ? { defaultSite: raw.defaultSite.trim() }
            : {}),
        availableSites,
        ...(typeof raw.pythonVersion === 'string' ? { pythonVersion: raw.pythonVersion } : {}),
        ...(typeof raw.frappeVersion === 'string' && raw.frappeVersion.trim().length > 0
            ? { frappeVersion: raw.frappeVersion.trim() }
            : {}),
        ...(typeof raw.frappeMajorVersion === 'number' && Number.isInteger(raw.frappeMajorVersion)
            ? { frappeMajorVersion: raw.frappeMajorVersion }
            : {}),
        ...(typeof raw.resolvedRegistryVersion === 'number' && Number.isInteger(raw.resolvedRegistryVersion)
            ? { resolvedRegistryVersion: raw.resolvedRegistryVersion }
            : {}),
        apps,
    };
}

export function validateEditorContextChangedPayload(raw: unknown): EditorContextChangedDto {
    if (!isPlainRecord(raw)) {
        return { apps: [], source: 'bench' };
    }
    const apps = Array.isArray(raw.apps)
        ? raw.apps.filter((entry): entry is string => typeof entry === 'string' && entry.length > 0)
        : [];
    const source = typeof raw.source === 'string' && raw.source.length > 0 ? raw.source : 'bench';
    return { apps, source };
}

export function validateMcpReadyPayload(raw: unknown): McpReadyDto | undefined {
    if (!isPlainRecord(raw)) {
        return undefined;
    }
    if (typeof raw.url !== 'string' || typeof raw.token !== 'string' || !raw.token.trim()) {
        return undefined;
    }
    // Enforce loopback-only MCP URLs at the protocol boundary.
    try {
        const parsed = new URL(raw.url);
        const host = parsed.hostname.toLowerCase();
        if (host !== '127.0.0.1' && host !== 'localhost' && host !== '::1' && host !== '[::1]') {
            return undefined;
        }
    } catch {
        return undefined;
    }
    let apps: Array<{ name: string; version?: string | null }> | undefined;
    if (Array.isArray(raw.apps)) {
        apps = [];
        for (const entry of raw.apps) {
            if (typeof entry === 'string' && entry.trim().length > 0) {
                apps.push({ name: entry.trim() });
            } else if (isPlainRecord(entry) && typeof entry.name === 'string' && entry.name.trim().length > 0) {
                apps.push({
                    name: entry.name.trim(),
                    ...(typeof entry.version === 'string' || entry.version === null ? { version: entry.version } : {}),
                });
            }
        }
    }
    return {
        url: raw.url,
        token: raw.token,
        ...(typeof raw.port === 'number' ? { port: raw.port } : {}),
        ...(typeof raw.mode === 'string' ? { mode: raw.mode } : {}),
        ...(typeof raw.toolCount === 'number' ? { toolCount: raw.toolCount } : {}),
        ...(typeof raw.resourceCount === 'number' ? { resourceCount: raw.resourceCount } : {}),
        ...(typeof raw.benchRoot === 'string' && raw.benchRoot.trim().length > 0
            ? { benchRoot: raw.benchRoot.trim() }
            : {}),
        ...(apps ? { apps } : {}),
        ...(typeof raw.version === 'string' && raw.version.trim().length > 0 ? { version: raw.version.trim() } : {}),
    };
}

export class ProtocolClient {
    private readonly transport: ProtocolTransport;
    private readonly getCurrentGeneration: () => number;

    constructor(transport: ProtocolTransport, getCurrentGeneration: () => number) {
        this.transport = transport;
        this.getCurrentGeneration = getCurrentGeneration;
    }

    public notify(method: string, params?: unknown): boolean {
        if (!this.transport.isRunning()) {
            return false;
        }
        void this.transport.sendNotification(method, params);
        return true;
    }

    public async request<T>(
        method: string,
        params: unknown,
        options: ProtocolRequestOptions<T>,
    ): Promise<ProtocolResult<T>> {
        const { expectedGeneration, signal, validate } = options;
        if (signal?.aborted) {
            return { status: 'cancelled', generation: expectedGeneration };
        }
        if (!this.transport.isRunning()) {
            return { status: 'unavailable', reason: 'Language server transport is not running.' };
        }
        const initialCurrent = this.getCurrentGeneration();
        if (!isGenerationCurrent(expectedGeneration, initialCurrent)) {
            return { status: 'stale', generation: expectedGeneration, currentGeneration: initialCurrent };
        }

        let abortCleanup: (() => void) | undefined;
        try {
            const abortPromise = signal
                ? new Promise<'__aborted'>((resolve) => {
                      const onAbort = () => resolve('__aborted');
                      signal.addEventListener('abort', onAbort, { once: true });
                      abortCleanup = () => signal.removeEventListener('abort', onAbort);
                  })
                : undefined;

            const rpcPromise = this.transport.sendRequest<unknown>(method, params);
            const raw = abortPromise ? await Promise.race([rpcPromise, abortPromise]) : await rpcPromise;
            if (raw === '__aborted' || signal?.aborted) {
                return { status: 'cancelled', generation: expectedGeneration };
            }
            const afterCurrent = this.getCurrentGeneration();
            if (!isGenerationCurrent(expectedGeneration, afterCurrent)) {
                return { status: 'stale', generation: expectedGeneration, currentGeneration: afterCurrent };
            }
            return {
                status: 'ok',
                data: validate(raw),
                generation: expectedGeneration,
            };
        } catch (error) {
            if (signal?.aborted) {
                return { status: 'cancelled', generation: expectedGeneration };
            }
            return {
                status: 'error',
                message: error instanceof Error ? error.message : String(error),
            };
        } finally {
            abortCleanup?.();
        }
    }
}
