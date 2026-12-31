import * as crypto from 'node:crypto';
import * as http from 'node:http';
import * as https from 'node:https';
import { redactSecrets } from '../commands/effects';
import {
    MAX_LIVE_RESPONSE_BYTES,
    MAX_PEEK_ROWS,
    MAX_REQUEST_BODY_BYTES,
    WORKBENCH_ALLOWED_MESSAGES,
    WorkbenchMode,
    type SiteWorkbenchInitialState,
} from './site_workbench/protocol';
import { buildStrictCsp } from './webview_session';
import { renderReactWebviewHtml, WebviewKind, type ReactWebviewAssets } from './webview_shell_html';

/**
 * Pure core for Live-Site Workbench UI & single-use confirmed HTTP client (F067, F069, F080).
 *
 * Security & SLA-6 invariants:
 * - Peeker capped at 100 rows / 1 MiB.
 * - HTTP Workbench accepts only verified `/api/method/<dotted.path>` URLs (no raw arbitrary URLs).
 * - Never follows authenticated 3xx redirects automatically.
 * - Redacts sensitive headers and body tokens before buffering or display.
 * - Caps HTTP response reads at 1 MiB and distinguishes HTTP status vs business-effect status.
 * - Single-use confirmation tickets cannot be replayed or tampered with.
 */

export {
    MAX_LIVE_RESPONSE_BYTES,
    MAX_PEEK_ROWS,
    MAX_REQUEST_BODY_BYTES,
    WORKBENCH_ALLOWED_MESSAGES,
    WorkbenchMode,
    type SiteWorkbenchInitialState,
};

const VERIFIED_METHOD_PATH_RE = /^\/api\/method\/[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+$/;
const SENSITIVE_HEADER_KEYS = new Set(['authorization', 'cookie', 'set-cookie', 'x-api-key', 'x-frappe-csrf-token']);

export function parseSafeHttpOrigin(rawOrigin: string): string | undefined {
    const trimmed = rawOrigin.trim().replace(/\/+$/, '');
    if (!trimmed || /[\s\\?#]/.test(trimmed)) {
        return undefined;
    }
    try {
        const parsed = new URL(trimmed);
        if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
            return undefined;
        }
        if (parsed.username || parsed.password || parsed.search || parsed.hash) {
            return undefined;
        }
        if (parsed.pathname !== '/' && parsed.pathname !== '') {
            return undefined;
        }
        return parsed.origin;
    } catch {
        return undefined;
    }
}

export interface TicketPayloadFingerprint {
    readonly url: string;
    readonly method: string;
    readonly site: string;
    readonly dottedEndpoint: string;
    readonly body?: string;
}

function fingerprintPayload(payload: TicketPayloadFingerprint): string {
    const canonical = JSON.stringify({
        url: payload.url,
        method: payload.method.toUpperCase(),
        site: payload.site,
        dottedEndpoint: payload.dottedEndpoint,
        body: payload.body ?? '',
    });
    return crypto.createHash('sha256').update(canonical, 'utf8').digest('hex');
}

export class SingleUseTicketStore {
    private readonly tickets = new Map<string, string>();

    public issue(confirmationId: string, payload: TicketPayloadFingerprint): void {
        if (!confirmationId) {
            return;
        }
        // Bound in-memory store size to prevent unbounded growth.
        if (this.tickets.size >= 64) {
            const oldest = this.tickets.keys().next().value;
            if (oldest !== undefined) {
                this.tickets.delete(oldest);
            }
        }
        this.tickets.set(confirmationId, fingerprintPayload(payload));
    }

    public consume(confirmationId: string, payload: TicketPayloadFingerprint): { ok: boolean; reason?: string } {
        const expected = this.tickets.get(confirmationId);
        if (!expected) {
            return { ok: false, reason: 'Confirmation ticket is missing, expired, or already used.' };
        }
        const actual = fingerprintPayload(payload);
        if (actual !== expected) {
            return { ok: false, reason: 'Request payload no longer matches the prepared confirmation ticket.' };
        }
        this.tickets.delete(confirmationId);
        return { ok: true };
    }
}

export interface ConfirmedEndpointHttpRequest {
    readonly url: string;
    readonly method: 'GET' | 'POST';
    readonly headers?: Readonly<Record<string, string>>;
    readonly body?: string;
    readonly timeoutMs?: number;
    readonly signal?: AbortSignal;
}

export interface ConfirmedEndpointHttpResponse {
    readonly ok: boolean;
    readonly httpStatus?: number;
    readonly businessOk: boolean;
    readonly redirectBlocked: boolean;
    readonly truncated: boolean;
    readonly byteLength: number;
    readonly redactedResponseHeaders: Record<string, string>;
    readonly bodyPreview: string;
    readonly error?: string;
}

export function isVerifiedMethodUrl(rawUrl: string): boolean {
    const trimmed = rawUrl.trim();
    if (!trimmed || /[\s\\?#]/.test(trimmed)) {
        return false;
    }
    try {
        const parsed = new URL(trimmed);
        if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
            return false;
        }
        if (parsed.username || parsed.password || parsed.search || parsed.hash) {
            return false;
        }
        return VERIFIED_METHOD_PATH_RE.test(parsed.pathname);
    } catch {
        return false;
    }
}

export async function executeConfirmedEndpointHttp(
    request: ConfirmedEndpointHttpRequest,
): Promise<ConfirmedEndpointHttpResponse> {
    const cleanUrl = request.url.trim();
    if (!isVerifiedMethodUrl(cleanUrl)) {
        return {
            ok: false,
            businessOk: false,
            redirectBlocked: false,
            truncated: false,
            byteLength: 0,
            redactedResponseHeaders: {},
            bodyPreview: '',
            error: 'Refused: URL must target a verified /api/method/<dotted.endpoint> path.',
        };
    }

    const method = request.method === 'GET' ? 'GET' : 'POST';
    const bodyText = method === 'POST' ? (request.body ?? '') : '';
    const bodyBytes = Buffer.byteLength(bodyText, 'utf8');
    if (bodyBytes > MAX_REQUEST_BODY_BYTES) {
        return {
            ok: false,
            businessOk: false,
            redirectBlocked: false,
            truncated: false,
            byteLength: 0,
            redactedResponseHeaders: {},
            bodyPreview: '',
            error: `Refused: request body (${bodyBytes} bytes) exceeds ${MAX_REQUEST_BODY_BYTES}-byte cap.`,
        };
    }

    if (request.signal?.aborted) {
        return {
            ok: false,
            businessOk: false,
            redirectBlocked: false,
            truncated: false,
            byteLength: 0,
            redactedResponseHeaders: {},
            bodyPreview: '',
            error: 'HTTP workbench request cancelled.',
        };
    }

    const parsed = new URL(cleanUrl);
    const transport = parsed.protocol === 'https:' ? https : http;
    const outgoingHeaders: Record<string, string> = {
        Accept: 'application/json',
        ...(request.headers ?? {}),
    };
    if (
        method === 'POST' &&
        bodyText.length > 0 &&
        !Object.keys(outgoingHeaders).some((k) => k.toLowerCase() === 'content-type')
    ) {
        outgoingHeaders['Content-Type'] = 'application/json';
    }

    return new Promise<ConfirmedEndpointHttpResponse>((resolve) => {
        let settled = false;
        const finish = (resp: ConfirmedEndpointHttpResponse) => {
            if (settled) {
                return;
            }
            settled = true;
            request.signal?.removeEventListener('abort', onAbort);
            resolve(resp);
        };

        let req: http.ClientRequest;
        try {
            req = transport.request(
                parsed,
                {
                    method,
                    headers: outgoingHeaders,
                    timeout: request.timeoutMs ?? 15_000,
                },
                (res) => {
                    const status = res.statusCode ?? 0;
                    const redactedHeaders: Record<string, string> = {};
                    for (const [key, val] of Object.entries(res.headers)) {
                        const lower = key.toLowerCase();
                        if (SENSITIVE_HEADER_KEYS.has(lower)) {
                            redactedHeaders[lower] = '<redacted>';
                        } else if (Array.isArray(val)) {
                            redactedHeaders[lower] = redactSecrets(val.join(', '));
                        } else if (val !== undefined) {
                            redactedHeaders[lower] = redactSecrets(String(val));
                        }
                    }

                    // Never follow 3xx redirects automatically (prevents credential leakage).
                    if (status >= 300 && status < 400) {
                        res.resume();
                        finish({
                            ok: true,
                            httpStatus: status,
                            businessOk: false,
                            redirectBlocked: true,
                            truncated: false,
                            byteLength: 0,
                            redactedResponseHeaders: redactedHeaders,
                            bodyPreview: `Redirect blocked (HTTP ${status}); authenticated redirects are never followed automatically.`,
                        });
                        return;
                    }

                    const chunks: Buffer[] = [];
                    let totalBytes = 0;
                    let truncated = false;

                    res.on('data', (chunk: Buffer | string) => {
                        const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk, 'utf8');
                        if (totalBytes + buf.length > MAX_LIVE_RESPONSE_BYTES) {
                            const remaining = MAX_LIVE_RESPONSE_BYTES - totalBytes;
                            if (remaining > 0) {
                                chunks.push(buf.subarray(0, remaining));
                                totalBytes += remaining;
                            }
                            truncated = true;
                            res.destroy();
                            return;
                        }
                        chunks.push(buf);
                        totalBytes += buf.length;
                    });

                    const finalize = () => {
                        const rawText = Buffer.concat(chunks).toString('utf8');
                        const redactedBody = redactSecrets(rawText);
                        let hasFrappeExc = false;
                        try {
                            const parsedBody: unknown = JSON.parse(rawText);
                            if (parsedBody && typeof parsedBody === 'object' && !Array.isArray(parsedBody)) {
                                const rec = parsedBody as Record<string, unknown>;
                                hasFrappeExc = Boolean(rec.exc || rec.exc_type);
                            }
                        } catch {
                            hasFrappeExc = false;
                        }
                        const businessOk = status >= 200 && status < 300 && !hasFrappeExc;
                        finish({
                            ok: true,
                            httpStatus: status,
                            businessOk,
                            redirectBlocked: false,
                            truncated,
                            byteLength: totalBytes,
                            redactedResponseHeaders: redactedHeaders,
                            bodyPreview: redactedBody,
                        });
                    };

                    res.on('end', finalize);
                    res.on('close', () => {
                        if (truncated) {
                            finalize();
                        }
                    });
                    res.on('error', (err) => {
                        if (truncated) {
                            finalize();
                            return;
                        }
                        finish({
                            ok: false,
                            httpStatus: status,
                            businessOk: false,
                            redirectBlocked: false,
                            truncated,
                            byteLength: totalBytes,
                            redactedResponseHeaders: redactedHeaders,
                            bodyPreview: '',
                            error: redactSecrets(err.message),
                        });
                    });
                },
            );
        } catch (err) {
            finish({
                ok: false,
                businessOk: false,
                redirectBlocked: false,
                truncated: false,
                byteLength: 0,
                redactedResponseHeaders: {},
                bodyPreview: '',
                error: redactSecrets(err instanceof Error ? err.message : String(err)),
            });
            return;
        }

        const onAbort = () => {
            req.destroy(new Error('HTTP workbench request cancelled.'));
            finish({
                ok: false,
                businessOk: false,
                redirectBlocked: false,
                truncated: false,
                byteLength: 0,
                redactedResponseHeaders: {},
                bodyPreview: '',
                error: 'HTTP workbench request cancelled.',
            });
        };
        request.signal?.addEventListener('abort', onAbort, { once: true });

        req.on('timeout', () => {
            req.destroy(new Error('HTTP workbench request timed out.'));
        });
        req.on('error', (err) => {
            finish({
                ok: false,
                businessOk: false,
                redirectBlocked: false,
                truncated: false,
                byteLength: 0,
                redactedResponseHeaders: {},
                bodyPreview: '',
                error: redactSecrets(err.message),
            });
        });

        if (method === 'POST' && bodyText.length > 0) {
            req.write(bodyText);
        }
        req.end();
    });
}

export function renderSiteWorkbenchHtml(
    state: SiteWorkbenchInitialState,
    cspSource: string,
    options?: {
        readonly security?: { readonly csp: string; readonly nonce: string };
        readonly assets?: ReactWebviewAssets;
    },
): string {
    const security = options?.security ?? buildStrictCsp(cspSource);
    return renderReactWebviewHtml({
        viewKind: WebviewKind.SiteWorkbench,
        title: 'Frappe Live-Site Workbench',
        loadingMessage: 'Loading Frappe Live-Site Workbench…',
        security,
        assets: options?.assets,
        rootDataAttrs: {
            'initial-mode': state.activeMode,
            site: state.site,
            doctype: state.doctype,
            endpoint: state.endpoint,
            origin: state.origin,
        },
    });
}
