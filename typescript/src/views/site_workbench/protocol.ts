/**
 * Browser-safe protocol, constants, enums, and pure state reducers for the
 * Live-Site Workbench React webview (F067 Record Peeker, F069 Metadata Diff, F080 HTTP Endpoint).
 * Zero `vscode` or Node built-in imports.
 */

export const MAX_PEEK_ROWS = 100;
export const MAX_LIVE_RESPONSE_BYTES = 1024 * 1024;
export const MAX_REQUEST_BODY_BYTES = 256 * 1024;

export const WorkbenchMode = {
    Peek: 'peek',
    Compare: 'compare',
    Endpoint: 'endpoint',
} as const;
export type WorkbenchMode = (typeof WorkbenchMode)[keyof typeof WorkbenchMode];

export const WORKBENCH_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>([
    'ready',
    'switchMode',
    'runPeek',
    'runCompare',
    'prepareEndpoint',
    'sendEndpoint',
]);

export interface SiteWorkbenchInitialState {
    readonly activeMode: WorkbenchMode;
    readonly site: string;
    readonly doctype: string;
    readonly endpoint: string;
    readonly origin: string;
}

export interface PeekResultData {
    readonly ok?: boolean;
    readonly cancelled?: boolean;
    readonly error?: string;
    readonly rows?: readonly Record<string, unknown>[];
    readonly start?: number;
    readonly truncated?: boolean;
    readonly byte_length?: number;
}

export interface MetadataDiffEntry {
    readonly kind?: string;
    readonly fieldname?: string;
    readonly property_name?: string;
    readonly workspace_present?: boolean;
    readonly workspace_value?: unknown;
    readonly live_present?: boolean;
    readonly live_value?: unknown;
}

export interface CompareResultData {
    readonly ok?: boolean;
    readonly cancelled?: boolean;
    readonly error?: string;
    readonly diffs?: readonly MetadataDiffEntry[];
}

export interface PreparedEndpointTicket {
    readonly confirmationId: string;
    readonly url: string;
    readonly method: 'GET' | 'POST';
    readonly site: string;
    readonly dottedEndpoint: string;
    readonly resolvedEndpoint?: string;
    readonly body: string;
}

export interface EndpointPreparedData {
    readonly ok?: boolean;
    readonly error?: string;
    readonly confirmation_id?: string;
    readonly url?: string;
    readonly method?: string;
    readonly site?: string;
    readonly dotted_endpoint?: string;
    readonly resolved_endpoint?: string;
}

export interface EndpointResponseData {
    readonly ok?: boolean;
    readonly cancelled?: boolean;
    readonly httpStatus?: number;
    readonly businessOk?: boolean;
    readonly redirectBlocked?: boolean;
    readonly truncated?: boolean;
    readonly byteLength?: number;
    readonly redactedResponseHeaders?: Readonly<Record<string, string>>;
    readonly bodyPreview?: string;
    readonly error?: string;
}

export interface PeekPaginationState {
    readonly peekStart: number;
    readonly pendingPeekStart: number | null;
}

/**
 * Pure pagination update applied only after host returns a `peekResult`.
 * Guarantees `peekStart` is never mutated optimistically before confirmation succeeds.
 */
export function applyPeekResultPagination(
    prev: PeekPaginationState,
    result: PeekResultData | undefined,
): PeekPaginationState {
    if (result?.ok !== false && !result?.cancelled) {
        if (typeof result?.start === 'number' && Number.isFinite(result.start)) {
            return { peekStart: Math.max(0, Math.trunc(result.start)), pendingPeekStart: null };
        }
        if (prev.pendingPeekStart !== null) {
            return { peekStart: Math.max(0, prev.pendingPeekStart), pendingPeekStart: null };
        }
    }
    return { peekStart: prev.peekStart, pendingPeekStart: null };
}
