import * as crypto from 'node:crypto';
import * as http from 'node:http';
import * as https from 'node:https';
import { redactSecrets } from '../commands/effects';
import { buildStrictCsp, escapeHtml } from './webview_session';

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

export const MAX_PEEK_ROWS = 100;
export const MAX_LIVE_RESPONSE_BYTES = 1024 * 1024;
export const MAX_REQUEST_BODY_BYTES = 256 * 1024;

export const WORKBENCH_ALLOWED_MESSAGES: ReadonlySet<string> = new Set<string>([
    'switchMode',
    'runPeek',
    'runCompare',
    'prepareEndpoint',
    'sendEndpoint',
]);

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

export type WorkbenchMode = 'peek' | 'compare' | 'endpoint';

export interface SiteWorkbenchInitialState {
    readonly activeMode: WorkbenchMode;
    readonly site: string;
    readonly doctype: string;
    readonly endpoint: string;
    readonly origin: string;
}

export function renderSiteWorkbenchHtml(state: SiteWorkbenchInitialState, cspSource: string): string {
    const { nonce, csp } = buildStrictCsp(cspSource);
    const mode = state.activeMode;

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${csp}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Frappe Live-Site Workbench</title>
<style>
  body { font-family: var(--vscode-font-family); color: var(--vscode-foreground); padding: 12px 16px; }
  .tabs { display: flex; gap: 6px; border-bottom: 1px solid var(--vscode-panel-border); padding-bottom: 8px; margin-bottom: 12px; }
  button[role="tab"] { background: transparent; color: var(--vscode-foreground); border: 1px solid var(--vscode-panel-border); padding: 5px 12px; border-radius: 4px; cursor: pointer; }
  button[role="tab"][aria-selected="true"] { background: var(--vscode-button-background); color: var(--vscode-button-foreground); }
  .panel { display: none; }
  .panel.active { display: block; }
  .row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; align-items: center; }
  label { font-size: 12px; opacity: 0.85; min-width: 80px; }
  input, select, textarea { background: var(--vscode-input-background); color: var(--vscode-input-foreground); border: 1px solid var(--vscode-input-border); padding: 4px 8px; border-radius: 3px; font-family: inherit; }
  textarea { width: 100%; min-height: 70px; font-family: var(--vscode-editor-font-family); }
  button.primary { background: var(--vscode-button-background); color: var(--vscode-button-foreground); border: none; padding: 6px 12px; border-radius: 4px; cursor: pointer; }
  button.secondary { background: transparent; color: var(--vscode-foreground); border: 1px solid var(--vscode-panel-border); padding: 4px 10px; border-radius: 4px; cursor: pointer; }
  pre { background: var(--vscode-textBlockQuote-background); padding: 10px; border-radius: 4px; overflow: auto; max-height: 360px; white-space: pre-wrap; word-break: break-word; }
  table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 12px; }
  th, td { text-align: left; border-bottom: 1px solid var(--vscode-panel-border); padding: 5px 8px; vertical-align: top; }
  th { font-weight: 600; opacity: 0.9; }
  .badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 11px; border: 1px solid var(--vscode-panel-border); }
  .banner { font-size: 12px; opacity: 0.85; margin-bottom: 10px; }
</style>
</head>
<body>
  <h2>Frappe Live-Site Workbench</h2>
  <div class="banner">Active site: <strong id="site-label">${escapeHtml(state.site || '(none selected)')}</strong> · Explicit intent &amp; permission checks enforced · Never writes to static SQLite index</div>

  <div class="tabs" role="tablist" aria-label="Workbench Views">
    <button id="tab-btn-peek" role="tab" data-mode="peek" aria-controls="panel-peek" aria-selected="${mode === 'peek' ? 'true' : 'false'}" tabindex="${mode === 'peek' ? '0' : '-1'}">Record Peeker (F067)</button>
    <button id="tab-btn-compare" role="tab" data-mode="compare" aria-controls="panel-compare" aria-selected="${mode === 'compare' ? 'true' : 'false'}" tabindex="${mode === 'compare' ? '0' : '-1'}">Metadata Diff (F069)</button>
    <button id="tab-btn-endpoint" role="tab" data-mode="endpoint" aria-controls="panel-endpoint" aria-selected="${mode === 'endpoint' ? 'true' : 'false'}" tabindex="${mode === 'endpoint' ? '0' : '-1'}">HTTP Endpoint (F080)</button>
  </div>

  <section id="panel-peek" class="panel ${mode === 'peek' ? 'active' : ''}" role="tabpanel" aria-labelledby="tab-btn-peek">
    <div class="row">
      <label for="peek-doctype">DocType</label>
      <input id="peek-doctype" type="text" value="${escapeHtml(state.doctype)}" placeholder="Sales Invoice" />
      <label for="peek-fields">Fields</label>
      <input id="peek-fields" type="text" value="name, modified" placeholder="name, status, modified" />
      <label for="peek-limit">Limit (≤${MAX_PEEK_ROWS})</label>
      <input id="peek-limit" type="number" min="1" max="${MAX_PEEK_ROWS}" value="20" />
      <button id="btn-peek" class="primary" type="button">Fetch Live Rows (Read-Only)</button>
      <button id="btn-peek-prev" class="secondary" type="button" disabled>Prev Page</button>
      <button id="btn-peek-next" class="secondary" type="button" disabled>Next Page</button>
    </div>
    <div id="table-peek"></div>
    <pre id="out-peek">Ready. Uses permission-enforced frappe.client.get_list (max ${MAX_PEEK_ROWS} rows / 1 MiB).</pre>
  </section>

  <section id="panel-compare" class="panel ${mode === 'compare' ? 'active' : ''}" role="tabpanel" aria-labelledby="tab-btn-compare">
    <div class="row">
      <label for="cmp-doctype">DocType</label>
      <input id="cmp-doctype" type="text" value="${escapeHtml(state.doctype)}" placeholder="Sales Invoice" />
      <button id="btn-compare" class="primary" type="button">Compare Workspace vs Live Site</button>
    </div>
    <div id="table-compare"></div>
    <pre id="out-compare">Ready. Compares effective workspace schema vs live Custom Fields, Property Setters, Scripts &amp; Reports.</pre>
  </section>

  <section id="panel-endpoint" class="panel ${mode === 'endpoint' ? 'active' : ''}" role="tabpanel" aria-labelledby="tab-btn-endpoint">
    <div class="row">
      <label for="ep-origin">Origin</label>
      <input id="ep-origin" type="text" value="${escapeHtml(state.origin)}" placeholder="http://localhost:8000" />
      <label for="ep-verb">Verb</label>
      <select id="ep-verb"><option value="POST">POST</option><option value="GET">GET</option></select>
    </div>
    <div class="row">
      <label for="ep-path">Endpoint</label>
      <input id="ep-path" type="text" value="${escapeHtml(state.endpoint)}" placeholder="my_app.api.get_summary" style="flex:1" />
    </div>
    <div class="row">
      <label for="ep-auth">Auth Header</label>
      <input id="ep-auth" type="password" value="" placeholder="Optional: token api_key:api_secret (never persisted)" style="flex:1" autocomplete="off" />
    </div>
    <div class="row">
      <label for="ep-body">JSON Body</label>
      <textarea id="ep-body">{}</textarea>
    </div>
    <div class="row">
      <button id="btn-prepare" class="primary" type="button">Prepare &amp; Confirm Request</button>
      <button id="btn-send" class="primary" type="button" disabled>Send Confirmed Request (Single-Use)</button>
    </div>
    <pre id="out-endpoint">Ready. Raw arbitrary URLs and automatic redirects are prohibited; body capped at 256 KiB; secrets are redacted.</pre>
  </section>

  <script nonce="${nonce}">
    const vscode = acquireVsCodeApi();
    let preparedTicket = null;
    let peekStart = 0;
    let pendingPeekStart = null;
    const saved = vscode.getState() || {};
    // Explicit command mode always takes precedence over stale persisted tab state.
    const initialMode = ${JSON.stringify(mode)} || saved.activeMode || 'peek';
    const tabBtns = Array.from(document.querySelectorAll('button[role="tab"]'));

    function setActiveMode(nextMode, focusTab) {
      tabBtns.forEach((btn) => {
        const selected = btn.dataset.mode === nextMode;
        btn.setAttribute('aria-selected', selected ? 'true' : 'false');
        btn.setAttribute('tabindex', selected ? '0' : '-1');
        if (selected && focusTab) btn.focus();
      });
      document.querySelectorAll('.panel').forEach((p) => p.classList.remove('active'));
      const target = document.getElementById('panel-' + nextMode);
      if (target) target.classList.add('active');
      vscode.setState({ ...(vscode.getState() || {}), activeMode: nextMode });
    }

    setActiveMode(initialMode, false);

    tabBtns.forEach((btn, idx) => {
      btn.addEventListener('click', () => {
        const m = btn.dataset.mode || 'peek';
        setActiveMode(m, false);
        vscode.postMessage({ type: 'switchMode', payload: { mode: m } });
      });
      btn.addEventListener('keydown', (ev) => {
        let nextIdx = -1;
        if (ev.key === 'ArrowRight') nextIdx = (idx + 1) % tabBtns.length;
        else if (ev.key === 'ArrowLeft') nextIdx = (idx - 1 + tabBtns.length) % tabBtns.length;
        else if (ev.key === 'Home') nextIdx = 0;
        else if (ev.key === 'End') nextIdx = tabBtns.length - 1;
        if (nextIdx >= 0) {
          ev.preventDefault();
          const m = tabBtns[nextIdx]?.dataset.mode || 'peek';
          setActiveMode(m, true);
          vscode.postMessage({ type: 'switchMode', payload: { mode: m } });
        }
      });
    });

    function triggerPeek(startOffset) {
      const doctype = (document.getElementById('peek-doctype')?.value || '').trim();
      const fieldsRaw = (document.getElementById('peek-fields')?.value || '').trim();
      const fields = fieldsRaw ? fieldsRaw.split(',').map((s) => s.trim()).filter(Boolean) : ['name', 'modified'];
      const limit = Math.trunc(Number(document.getElementById('peek-limit')?.value || '20')) || 20;
      const requestedStart = Math.max(0, Math.trunc(Number(startOffset) || 0));
      pendingPeekStart = requestedStart;
      vscode.postMessage({ type: 'runPeek', payload: { doctype, fields, limit, start: requestedStart } });
    }

    document.getElementById('btn-peek')?.addEventListener('click', () => triggerPeek(0));
    document.getElementById('btn-peek-prev')?.addEventListener('click', () => {
      const limit = Math.trunc(Number(document.getElementById('peek-limit')?.value || '20')) || 20;
      triggerPeek(Math.max(0, peekStart - limit));
    });
    document.getElementById('btn-peek-next')?.addEventListener('click', () => {
      const limit = Math.trunc(Number(document.getElementById('peek-limit')?.value || '20')) || 20;
      triggerPeek(peekStart + limit);
    });

    document.getElementById('btn-compare')?.addEventListener('click', () => {
      const doctype = (document.getElementById('cmp-doctype')?.value || '').trim();
      vscode.postMessage({ type: 'runCompare', payload: { doctype } });
    });

    document.getElementById('btn-prepare')?.addEventListener('click', () => {
      const origin = (document.getElementById('ep-origin')?.value || '').trim();
      const dottedEndpoint = (document.getElementById('ep-path')?.value || '').trim();
      const verb = (document.getElementById('ep-verb')?.value || 'POST').trim();
      const body = document.getElementById('ep-body')?.value || '';
      vscode.postMessage({ type: 'prepareEndpoint', payload: { origin, dottedEndpoint, verb, body } });
    });

    document.getElementById('btn-send')?.addEventListener('click', () => {
      if (!preparedTicket) return;
      const sendBtn = document.getElementById('btn-send');
      if (sendBtn) sendBtn.setAttribute('disabled', 'true');
      const authHeader = (document.getElementById('ep-auth')?.value || '').trim();
      vscode.postMessage({ type: 'sendEndpoint', payload: { ...preparedTicket, authHeader: authHeader || undefined } });
      preparedTicket = null;
    });

    function renderPeekTable(data) {
      const host = document.getElementById('table-peek');
      if (!host) return;
      host.replaceChildren();
      const rows = Array.isArray(data?.rows) ? data.rows : [];
      const limit = Math.trunc(Number(document.getElementById('peek-limit')?.value || '20')) || 20;
      const prevBtn = document.getElementById('btn-peek-prev');
      const nextBtn = document.getElementById('btn-peek-next');
      if (prevBtn) prevBtn.disabled = peekStart <= 0;
      if (nextBtn) nextBtn.disabled = rows.length < limit;
      if (rows.length === 0) return;
      const cols = Array.from(new Set(rows.flatMap((r) => (r && typeof r === 'object' ? Object.keys(r) : []))));
      const table = document.createElement('table');
      const thead = document.createElement('thead');
      const htr = document.createElement('tr');
      for (const col of cols) {
        const th = document.createElement('th');
        th.textContent = col;
        htr.appendChild(th);
      }
      thead.appendChild(htr);
      table.appendChild(thead);
      const tbody = document.createElement('tbody');
      for (const row of rows) {
        const tr = document.createElement('tr');
        for (const col of cols) {
          const td = document.createElement('td');
          const val = row?.[col];
          td.textContent = val === null || val === undefined ? '' : typeof val === 'object' ? JSON.stringify(val) : String(val);
          tr.appendChild(td);
        }
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      host.appendChild(table);
    }

    function renderCompareTable(data) {
      const host = document.getElementById('table-compare');
      if (!host) return;
      host.replaceChildren();
      const diffs = Array.isArray(data?.diffs) ? data.diffs : [];
      if (diffs.length === 0) return;
      const table = document.createElement('table');
      const thead = document.createElement('thead');
      const htr = document.createElement('tr');
      for (const h of ['Kind', 'Field', 'Property', 'Workspace', 'Live Site']) {
        const th = document.createElement('th');
        th.textContent = h;
        htr.appendChild(th);
      }
      thead.appendChild(htr);
      table.appendChild(thead);
      const tbody = document.createElement('tbody');
      for (const d of diffs) {
        const tr = document.createElement('tr');
        const cells = [
          String(d.kind || ''),
          String(d.fieldname || ''),
          String(d.property_name || '-'),
          d.workspace_present ? JSON.stringify(d.workspace_value) : '(absent)',
          d.live_present ? JSON.stringify(d.live_value) : '(absent)',
        ];
        cells.forEach((text, i) => {
          const td = document.createElement('td');
          if (i === 0) {
            const span = document.createElement('span');
            span.className = 'badge';
            span.textContent = text;
            td.appendChild(span);
          } else {
            td.textContent = text;
          }
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      }
      table.appendChild(tbody);
      host.appendChild(table);
    }

    window.addEventListener('message', (event) => {
      const msg = event.data || {};
      if (msg.type === 'peekResult') {
        if (msg.data?.ok !== false && !msg.data?.cancelled) {
          if (typeof msg.data?.start === 'number' && Number.isFinite(msg.data.start)) {
            peekStart = Math.max(0, Math.trunc(msg.data.start));
          } else if (pendingPeekStart !== null) {
            peekStart = pendingPeekStart;
          }
        }
        pendingPeekStart = null;
        renderPeekTable(msg.data);
        const out = document.getElementById('out-peek');
        if (out) out.textContent = JSON.stringify(msg.data, null, 2);
      } else if (msg.type === 'compareResult') {
        renderCompareTable(msg.data);
        const out = document.getElementById('out-compare');
        if (out) out.textContent = JSON.stringify(msg.data, null, 2);
      } else if (msg.type === 'endpointPrepared') {
        const out = document.getElementById('out-endpoint');
        if (out) out.textContent = JSON.stringify(msg.data, null, 2);
        const sendBtn = document.getElementById('btn-send');
        if (msg.data?.ok && msg.data?.confirmation_id) {
          preparedTicket = {
            confirmationId: msg.data.confirmation_id,
            url: msg.data.url,
            method: msg.data.method,
            site: msg.data.site,
            dottedEndpoint: msg.data.dotted_endpoint,
            resolvedEndpoint: msg.data.resolved_endpoint || undefined,
            body: msg.body || '',
          };
          if (sendBtn) sendBtn.removeAttribute('disabled');
        } else {
          preparedTicket = null;
          if (sendBtn) sendBtn.setAttribute('disabled', 'true');
        }
      } else if (msg.type === 'endpointResponse') {
        const out = document.getElementById('out-endpoint');
        if (out) out.textContent = JSON.stringify(msg.data, null, 2);
      }
    });
  </script>
</body>
</html>`;
}
