import * as fs from 'node:fs';
import * as path from 'node:path';
import * as vscode from 'vscode';
import { FrappeLanguageClient } from '../tree_view_helper';
import {
    executeConfirmedEndpointHttp,
    MAX_PEEK_ROWS,
    MAX_REQUEST_BODY_BYTES,
    parseSafeHttpOrigin,
    renderSiteWorkbenchHtml,
    SingleUseTicketStore,
    type SiteWorkbenchInitialState,
    WORKBENCH_ALLOWED_MESSAGES,
    WorkbenchMode,
} from './site_workbench_core';
import { createWebviewPanelOptions, WebviewRegistry, WebviewSession } from './webview_session';
import { WebviewKind } from './webview_shell_html';
import { resolveReactWebviewAssets } from './webview_utils';

export interface SiteWorkbenchDeps {
    extensionUri: vscode.Uri;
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
                    port = Math.trunc(parsed.webserver_port);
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
                    if (typeof parsed.host_name === 'string') {
                        const safeOrigin = parseSafeHttpOrigin(parsed.host_name);
                        if (safeOrigin) {
                            return safeOrigin;
                        }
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
    private activeHttpController: AbortController | undefined;
    private latestInitState: SiteWorkbenchInitialState | undefined;
    private webviewReady = false;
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
        const nextInit: SiteWorkbenchInitialState = { activeMode: mode, site, doctype, endpoint, origin };
        this.latestInitState = nextInit;

        if (!this.panel || !this.session || this.session.isDisposed) {
            const webviewDistDir = vscode.Uri.joinPath(this.deps.extensionUri, 'dist', 'webview');
            const panel = vscode.window.createWebviewPanel(
                SiteWorkbenchPanel.viewId,
                'Frappe Live-Site Workbench',
                vscode.ViewColumn.Beside,
                createWebviewPanelOptions<vscode.Uri>([webviewDistDir]),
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
                    if (ev.webviewPanel.visible && this.webviewReady && this.latestInitState) {
                        session.postProjection(session.currentGeneration, {
                            type: 'init',
                            data: this.latestInitState,
                        });
                    }
                }),
            );
            session.registerDisposable(
                panel.webview.onDidReceiveMessage((raw) => {
                    void session
                        .handleBoundedMessage(raw, (msg) => this.handleMessage(session, msg))
                        .catch((err) => {
                            void vscode.window.showErrorMessage(
                                `Site Workbench action failed: ${err instanceof Error ? err.message : String(err)}`,
                            );
                        });
                }),
            );
            panel.onDidDispose(() => {
                this.activeHttpController?.abort();
                this.activeHttpController = undefined;
                this.deps.webviewRegistry.unregister(SiteWorkbenchPanel.viewId);
                session.dispose();
                this.panel = undefined;
                this.session = undefined;
                this.webviewReady = false;
            });

            this.panel = panel;
            this.session = session;
            this.webviewReady = false;
            this.session.nextGeneration();
            const { security, assets } = resolveReactWebviewAssets(
                panel.webview,
                this.deps.extensionUri,
                WebviewKind.SiteWorkbench,
            );
            panel.webview.html = renderSiteWorkbenchHtml(nextInit, panel.webview.cspSource, { security, assets });
        } else {
            this.panel.reveal(vscode.ViewColumn.Beside);
            if (this.webviewReady) {
                this.session.postProjection(this.session.currentGeneration, {
                    type: 'init',
                    data: nextInit,
                });
            }
        }
    }

    private async handleMessage(
        session: WebviewSession,
        validated: { type: string; payload?: unknown },
    ): Promise<void> {
        const { type, payload } = validated;
        // Switching tabs or handshake is purely visual and must not bump generation or abort an in-flight confirmed HTTP request.
        if (type === 'switchMode') {
            return;
        }
        if (type === 'ready') {
            this.webviewReady = true;
            if (this.latestInitState) {
                session.postProjection(session.currentGeneration, {
                    type: 'init',
                    data: this.latestInitState,
                });
            }
            return;
        }

        const data = (typeof payload === 'object' && payload !== null ? payload : {}) as Record<string, unknown>;
        const gen = session.nextGeneration();
        const client = this.deps.getClient();
        const site = this.deps.getActiveSite() ?? '';
        const benchRoot = this.deps.getActiveBenchRoot() ?? '';

        if (!client || !client.isRunning()) {
            session.postProjection(gen, {
                type: type === 'runPeek' ? 'peekResult' : type === 'runCompare' ? 'compareResult' : 'endpointResponse',
                data: { ok: false, error: 'Frappe language server is not running.' },
            });
            return;
        }

        if (type === 'runPeek') {
            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, error: 'Workspace is untrusted; live record peeking is blocked.' },
                });
                return;
            }
            const doctype = String(data.doctype ?? '').trim();
            const fields = Array.isArray(data.fields) ? data.fields.map((f) => String(f)) : ['name', 'modified'];
            const limit = Math.max(1, Math.min(MAX_PEEK_ROWS, Math.trunc(Number(data.limit ?? 20)) || 20));
            const start = Math.max(0, Math.trunc(Number(data.start ?? 0)) || 0);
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
            if (session.isDisposed || session.currentGeneration !== gen) {
                return;
            }
            if (choice !== 'Fetch Rows') {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, cancelled: true, error: 'Record peek cancelled by user.' },
                });
                return;
            }
            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, error: 'Workspace is untrusted; live record peeking is blocked.' },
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
            if (!client.isRunning()) {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, error: 'Frappe language server stopped before peek execution.' },
                });
                return;
            }
            try {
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
            } catch (err) {
                session.postProjection(gen, {
                    type: 'peekResult',
                    data: { ok: false, error: err instanceof Error ? err.message : String(err) },
                });
            }
            return;
        }

        if (type === 'runCompare') {
            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, error: 'Workspace is untrusted; live metadata comparison is blocked.' },
                });
                return;
            }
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
            if (session.isDisposed || session.currentGeneration !== gen) {
                return;
            }
            if (choice !== 'Compare Metadata') {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, cancelled: true, error: 'Metadata comparison cancelled by user.' },
                });
                return;
            }
            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, error: 'Workspace is untrusted; live metadata comparison is blocked.' },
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
            if (!client.isRunning()) {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, error: 'Frappe language server stopped before metadata comparison.' },
                });
                return;
            }
            try {
                const res = await client.sendRequest('frappe/live/compareMetadata', {
                    site,
                    doctype,
                    execute: true,
                    userConfirmed: true,
                });
                session.postProjection(gen, { type: 'compareResult', data: res });
            } catch (err) {
                session.postProjection(gen, {
                    type: 'compareResult',
                    data: { ok: false, error: err instanceof Error ? err.message : String(err) },
                });
            }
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

            try {
                const prepared = (await client.sendRequest('frappe/live/prepareEndpoint', {
                    origin,
                    site,
                    principal: 'active-session',
                    dottedEndpoint,
                    verb,
                })) as Record<string, unknown>;

                if (session.isDisposed || session.currentGeneration !== gen) {
                    return;
                }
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
            } catch (err) {
                session.postProjection(gen, {
                    type: 'endpointPrepared',
                    data: { ok: false, error: err instanceof Error ? err.message : String(err) },
                    body: '',
                });
            }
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
            if (session.isDisposed || session.currentGeneration !== gen) {
                return;
            }
            if (choice !== 'Send Request') {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, cancelled: true, error: 'HTTP request cancelled by user.' },
                });
                return;
            }

            // Re-verify trust and active site AFTER modal confirmation to prevent drift.
            if (!vscode.workspace.isTrusted) {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: { ok: false, error: 'Workspace is untrusted; live HTTP requests are blocked.' },
                });
                return;
            }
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

            // Use a dedicated controller for confirmed HTTP requests so tab switches do not abort an in-flight POST.
            this.activeHttpController?.abort();
            const httpController = new AbortController();
            this.activeHttpController = httpController;
            try {
                const response = await executeConfirmedEndpointHttp({
                    url,
                    method,
                    headers,
                    body: method === 'POST' ? body : undefined,
                    signal: httpController.signal,
                });
                session.postProjection(gen, { type: 'endpointResponse', data: response });
            } catch (err) {
                session.postProjection(gen, {
                    type: 'endpointResponse',
                    data: {
                        ok: false,
                        businessOk: false,
                        redirectBlocked: false,
                        truncated: false,
                        byteLength: 0,
                        redactedResponseHeaders: {},
                        bodyPreview: '',
                        error: err instanceof Error ? err.message : String(err),
                    },
                });
            } finally {
                if (this.activeHttpController === httpController) {
                    this.activeHttpController = undefined;
                }
            }
        }
    }

    public dispose(): void {
        this.activeHttpController?.abort();
        this.activeHttpController = undefined;
        this.panel?.dispose();
        this.session?.dispose();
    }
}
