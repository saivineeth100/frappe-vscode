import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { FrappeLanguageClient } from '../tree_view_helper';
import {
    executeConfirmedEndpointHttp,
    MAX_PEEK_ROWS,
    MAX_REQUEST_BODY_BYTES,
    renderSiteWorkbenchHtml,
    SingleUseTicketStore,
    WORKBENCH_ALLOWED_MESSAGES,
    WorkbenchMode,
} from './site_workbench_core';
import { createWebviewPanelOptions, WebviewRegistry, WebviewSession } from './webview_session';

export interface SiteWorkbenchDeps {
    webviewRegistry: WebviewRegistry;
    getClient: () => FrappeLanguageClient | undefined;
    getActiveBenchRoot: () => string | undefined;
    getActiveSite: () => string | undefined;
}

/**
 * Resolve the configured origin URL for the active Frappe site from `site_config.json`
 * or `common_site_config.json`, falling back to `http://localhost:<webserver_port>`.
 */
export function resolveSiteOrigin(benchRoot?: string, site?: string): string {
    let port = 8000;
    if (benchRoot) {
        const commonCfgPath = path.join(benchRoot, 'sites', 'common_site_config.json');
        if (fs.existsSync(commonCfgPath)) {
            try {
                const parsed = JSON.parse(fs.readFileSync(commonCfgPath, 'utf8')) as Record<string, unknown>;
                if (typeof parsed.webserver_port === 'number' && Number.isFinite(parsed.webserver_port)) {
                    port = parsed.webserver_port;
                }
            } catch {
                // Ignore malformed config; fall back to default port.
            }
        }
        if (site) {
            const siteCfgPath = path.join(benchRoot, 'sites', site, 'site_config.json');
            if (fs.existsSync(siteCfgPath)) {
                try {
                    const parsed = JSON.parse(fs.readFileSync(siteCfgPath, 'utf8')) as Record<string, unknown>;
                    if (typeof parsed.host_name === 'string' && /^https?:\/\/[^/\s]+/i.test(parsed.host_name.trim())) {
                        return parsed.host_name.trim().replace(/\/+$/, '');
                    }
                } catch {
                    // Ignore malformed config.
                }
            }
        }
    }
    return `http://localhost:${port}`;
}

/**
 * Live-Site Workbench Webview (F067 Record Peeker, F069 Metadata Diff, F080 HTTP Endpoint Workbench).
 * Built on C20 WebviewSession + WebviewRegistry (`retainContextWhenHidden: false`, nonce CSP,
 * message validation, hide cancellation, SLA-6 caps, and single-use Tier-2 HTTP confirmation).
 */
export class SiteWorkbenchPanel implements vscode.Disposable {
    private static readonly viewId = 'frappe.siteWorkbench';
    private panel: vscode.WebviewPanel | undefined;
    private session: WebviewSession | undefined;
    private readonly deps: SiteWorkbenchDeps;
    private readonly tickets = new SingleUseTicketStore();

    constructor(deps: SiteWorkbenchDeps) {
        this.deps = deps;
    }

    public async open(mode: WorkbenchMode, prefill?: { doctype?: string; endpoint?: string }): Promise<void> {
        const site = this.deps.getActiveSite() ?? '';
        const origin = resolveSiteOrigin(this.deps.getActiveBenchRoot(), site);
        const doctype = prefill?.doctype ?? '';
        const endpoint = prefill?.endpoint ?? '';

        if (!this.panel || !this.session || this.session.isDisposed) {
            const panel = vscode.window.createWebviewPanel(
                SiteWorkbenchPanel.viewId,
                'Frappe Live-Site Workbench',
                vscode.ViewColumn.Beside,
                createWebviewPanelOptions(),
            );
            const session = new WebviewSession({
                viewId: SiteWorkbenchPanel.viewId,
                allowedMessageTypes: WORKBENCH_ALLOWED_MESSAGES,
                postMessage: (msg) => panel.webview.postMessage(msg),
            });
            try {
                this.deps.webviewRegistry.register(session);
            } catch (err) {
                panel.dispose();
                void vscode.window.showWarningMessage(err instanceof Error ? err.message : String(err));
                return;
            }

            session.registerDisposable(
                panel.onDidChangeViewState((ev) => {
                    session.handleVisibilityChange(ev.webviewPanel.visible);
                }),
            );
            session.registerDisposable(
                panel.webview.onDidReceiveMessage((raw) => {
                    void session.handleBoundedMessage(raw, (msg) => this.handleMessage(session, msg));
                }),
            );
            panel.onDidDispose(() => {
                this.deps.webviewRegistry.unregister(SiteWorkbenchPanel.viewId);
                session.dispose();
                this.panel = undefined;
                this.session = undefined;
            });

            this.panel = panel;
            this.session = session;
        } else {
            this.panel.reveal(vscode.ViewColumn.Beside);
        }

        this.session.nextGeneration();
        this.panel.webview.html = renderSiteWorkbenchHtml(
            { activeMode: mode, site, doctype, endpoint, origin },
            this.panel.webview.cspSource,
        );
    }

    private async handleMessage(
        session: WebviewSession,
        validated: { type: string; payload?: unknown },
    ): Promise<void> {
        const { type, payload } = validated;
        const data = (typeof payload === 'object' && payload !== null ? payload : {}) as Record<string, unknown>;
        const gen = session.nextGeneration();
        const client = this.deps.getClient();
        const site = this.deps.getActiveSite() ?? '';
        const benchRoot = this.deps.getActiveBenchRoot() ?? '';

        if (type === 'switchMode') {
            return;
        }

        if (!client || !client.isRunning()) {
            session.postProjection(gen, {
                type: type === 'runPeek' ? 'peekResult' : type === 'runCompare' ? 'compareResult' : 'endpointResponse',
                data: { ok: false, error: 'Frappe language server is not running.' },
            });
            return;
        }

        if (type === 'runPeek') {
            const doctype = String(data.doctype ?? '').trim();
            const fields = Array.isArray(data.fields) ? data.fields.map((f) => String(f)) : ['name', 'modified'];
            const limit = Math.max(1, Math.min(MAX_PEEK_ROWS, Number(data.limit ?? 20) || 20));
            const start = Math.max(0, Number(data.start ?? 0) || 0);
            const choice = await vscode.window.showWarningMessage(
                `Read up to ${limit} live "${doctype}" record(s) from site "${site || '(unset)'}"?`,
                {
                    modal: true,
                    detail: [
                        `Host: ${vscode.env.remoteName || 'local'}`,
                        `Bench: ${benchRoot || '(none)'}`,
                        `Site: ${site || '(none)'}`,
                        `Offset: ${start} · Limit: ${limit}`,
                        `API: frappe.client.get_list (permission-enforced, read-only, max ${MAX_PEEK_ROWS} rows / 1 MiB)`,
                    ].join('\n'),
                },
                'Fetch Rows',
            );
            if (choice !== 'Fetch Rows') {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, cancelled: true, error: 'Record peek cancelled by user.' },
                });
                return;
            }
            if ((this.deps.getActiveSite() ?? '') !== site) {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, error: 'Active site changed during confirmation; aborted for safety.' },
                });
                return;
            }
            const res = await client.sendRequest('frappe/live/peekRecords', {
                site,
                doctype,
                fields,
                limit,
                start,
                execute: true,
                userConfirmed: true,
            });
            session.postProjection(gen, { type: 'peekResult', data: res });
            return;
        }

        if (type === 'runCompare') {
            const doctype = String(data.doctype ?? '').trim();
            const choice = await vscode.window.showWarningMessage(
                `Query live metadata for "${doctype}" on site "${site || '(unset)'}"?`,
                {
                    modal: true,
                    detail: [
                        `Host: ${vscode.env.remoteName || 'local'}`,
                        `Bench: ${benchRoot || '(none)'}`,
                        `Site: ${site || '(none)'}`,
                        'Read-only permission-enforced comparison against effective workspace schema; never writes to static SQLite index.',
                    ].join('\n'),
                },
                'Compare Metadata',
            );
            if (choice !== 'Compare Metadata') {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, cancelled: true, error: 'Metadata comparison cancelled by user.' },
                });
                return;
            }
            if ((this.deps.getActiveSite() ?? '') !== site) {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, error: 'Active site changed during confirmation; aborted for safety.' },
                });
                return;
            }
            const res = await client.sendRequest('frappe/live/compareMetadata', {
                site,
                doctype,
                execute: true,
                userConfirmed: true,
            });
            session.postProjection(gen, { type: 'compareResult', data: res });
            return;
        }

        if (type === 'prepareEndpoint') {
            const origin = String(data.origin ?? '').trim();
            const dottedEndpoint = String(data.dottedEndpoint ?? '').trim();
            const verb = String(data.verb ?? 'POST')
                .trim()
                .toUpperCase();
            const body = typeof data.body === 'string' ? data.body : '';
            const bodyBytes = Buffer.byteLength(body, 'utf8');
            if (bodyBytes > MAX_REQUEST_BODY_BYTES) {
                session.postProjection(gen, {
                    type: 'endpointPrepared',
                    data: {
                        ok: false,
                        error: `Request body (${bodyBytes} bytes) exceeds ${MAX_REQUEST_BODY_BYTES}-byte cap.`,
                    },
                    body: '',
                });
                return;
            }

            const prepared = (await client.sendRequest('frappe/live/prepareEndpoint', {
                origin,
                site,
                principal: 'active-session',
                dottedEndpoint,
                verb,
            })) as Record<string, unknown>;

            if (prepared?.ok && typeof prepared.confirmation_id === 'string' && typeof prepared.url === 'string') {
                this.tickets.issue(prepared.confirmation_id, {
                    url: prepared.url,
                    method: String(prepared.method ?? verb),
                    site: String(prepared.site ?? site),
                    dottedEndpoint: String(prepared.dotted_endpoint ?? dottedEndpoint),
                    body,
                });
            }
            session.postProjection(gen, { type: 'endpointPrepared', data: prepared, body });
            return;
        }

        if (type === 'sendEndpoint') {
            const confirmationId = String(data.confirmationId ?? '');
            const url = String(data.url ?? '');
            const method = String(data.method ?? 'POST').toUpperCase() === 'GET' ? 'GET' : 'POST';
            const reqSite = String(data.site ?? site);
            const dottedEndpoint = String(data.dottedEndpoint ?? '');
            const resolvedEndpoint =
                typeof data.resolvedEndpoint === 'string' && data.resolvedEndpoint.trim()
                    ? data.resolvedEndpoint.trim()
                    : undefined;
            const body = typeof data.body === 'string' ? data.body : '';
            const authHeader =
                typeof data.authHeader === 'string' && data.authHeader.trim() ? data.authHeader.trim() : undefined;

            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, error: 'Workspace is untrusted; live HTTP requests are blocked.' },
                });
                return;
            }

            const choice = await vscode.window.showWarningMessage(
                `Send single-use ${method} request to ${dottedEndpoint}?`,
                {
                    modal: true,
                    detail: [
                        `Host: ${vscode.env.remoteName || 'local'}`,
                        `Site: ${reqSite}`,
                        `URL: ${url}`,
                        ...(resolvedEndpoint ? [`Hook Override Target: ${resolvedEndpoint}`] : []),
                        `Auth: ${authHeader ? 'Authorization header attached (<redacted>)' : 'Unauthenticated / session'}`,
                        `Ticket: ${confirmationId}`,
                        'Single-use request · Redirects blocked · Secrets redacted · 256 KiB body / 1 MiB response cap',
                    ].join('\n'),
                },
                'Send Request',
            );
            if (choice !== 'Send Request') {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, cancelled: true, error: 'HTTP request cancelled by user.' },
                });
                return;
            }

            // Re-verify active site AFTER modal confirmation to prevent cross-site drift.
            if ((this.deps.getActiveSite() ?? '') !== reqSite) {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, error: 'Active site changed during confirmation; HTTP request aborted.' },
                });
                return;
            }

            const ticketCheck = this.tickets.consume(confirmationId, {
                url,
                method,
                site: reqSite,
                dottedEndpoint,
                body,
            });
            if (!ticketCheck.ok) {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, error: ticketCheck.reason },
                });
                return;
            }

            const headers: Record<string, string> = {};
            if (reqSite) {
                headers['X-Frappe-Site-Name'] = reqSite;
            }
            if (authHeader) {
                headers.Authorization = authHeader;
            }

            const signal = session.createReadSignal();
            const response = await executeConfirmedEndpointHttp({
                url,
                method,
                headers,
                body: method === 'POST' ? body : undefined,
                signal,
            });
            session.postProjection(gen, { type: 'endpointResponse', data: response });
        }
    }

    public dispose(): void {
        this.panel?.dispose();
        this.session?.dispose();
    }
}
