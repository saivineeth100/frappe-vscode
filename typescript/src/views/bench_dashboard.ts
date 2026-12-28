import * as vscode from 'vscode';
import {
    DashboardActionKind,
    NO_REFRESH_ACTION_KINDS,
    parseDashboardAction,
    parseValidateRequest,
    type DashboardAction,
    type DashboardTabId,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from './bench_dashboard/protocol';
import type { BenchDashboardState, DashboardActivityEntry } from './bench_dashboard/state';
import { renderBenchDashboardHtml } from './bench_dashboard_html';
import { WebviewRegistry, WebviewSession, createWebviewPanelOptions } from './webview_session';
import { createWebviewCsp } from './webview_utils';

export interface BenchDashboardDelegate {
    loadState(signal: AbortSignal): Promise<Omit<BenchDashboardState, 'generation'>>;
    handleAction(action: DashboardAction): Promise<FormResultPayload | void>;
    validateField?(field: ValidateFieldName, value: string): { ok: boolean; message?: string };
}

export interface ShowDashboardOptions {
    readonly tab?: DashboardTabId;
    readonly site?: string;
    readonly commandId?: string;
}

/**
 * F010 Dedicated Bench Control Panel Dashboard (`frappe-vscode.showBenchDashboard`).
 *
 * Built on C20 (`WebviewSession` + `WebviewRegistry`, `retainContextWhenHidden: false`),
 * mounts the React bundle once into the panel shell, streams generation-bound projections
 * without full-HTML reload flashes, validates every incoming message against the closed
 * protocol, and strictly delegates effects to `BenchWorkflows` / C16 `EffectGateway`.
 */
export class BenchDashboardPanel implements vscode.Disposable {
    private panel: vscode.WebviewPanel | undefined;
    private session: WebviewSession | undefined;
    private lastState: BenchDashboardState | undefined;
    private pendingNavigate: ShowDashboardOptions | undefined;
    private webviewReady = false;
    private readonly registry: WebviewRegistry;
    private readonly delegate: BenchDashboardDelegate;
    private readonly extensionUri: vscode.Uri;

    constructor(registry: WebviewRegistry, delegate: BenchDashboardDelegate, extensionUri: vscode.Uri) {
        this.registry = registry;
        this.delegate = delegate;
        this.extensionUri = extensionUri;
    }

    public async show(options?: ShowDashboardOptions): Promise<void> {
        if (options?.tab || options?.site || options?.commandId) {
            this.pendingNavigate = options;
        }
        if (this.panel) {
            this.panel.reveal(vscode.ViewColumn.Active);
            this.flushPendingNavigation();
            await this.refresh();
            return;
        }

        const webviewDistDir = vscode.Uri.joinPath(this.extensionUri, 'dist', 'webview');
        const panel = vscode.window.createWebviewPanel(
            'frappeBenchDashboard',
            'Frappe Bench Dashboard',
            vscode.ViewColumn.Active,
            createWebviewPanelOptions<vscode.Uri>([webviewDistDir]),
        );
        const session = new WebviewSession({
            viewId: 'frappeBenchDashboard',
            allowedMessageTypes: ['ready', 'refresh', 'action', 'validate'],
            postMessage: (msg) => panel.webview.postMessage(msg),
        });
        try {
            this.registry.register(session);
        } catch (err) {
            panel.dispose();
            session.dispose();
            this.panel = undefined;
            this.session = undefined;
            void vscode.window.showWarningMessage(err instanceof Error ? err.message : String(err));
            return;
        }
        this.panel = panel;
        this.session = session;
        this.webviewReady = false;

        const security = createWebviewCsp(panel.webview);
        const scriptUri = panel.webview
            .asWebviewUri(vscode.Uri.joinPath(webviewDistDir, 'bench-dashboard.js'))
            .toString();
        const styleUri = panel.webview
            .asWebviewUri(vscode.Uri.joinPath(webviewDistDir, 'bench-dashboard.css'))
            .toString();

        const bootGen = session.nextGeneration();
        panel.webview.html = renderBenchDashboardHtml(
            {
                viewState: 'loading',
                generation: bootGen,
                availableSites: [],
                processes: [],
                apps: [],
                healthChecks: [],
                statusMessage: 'Loading Bench state…',
            },
            security,
            { scriptUri, styleUri },
        );

        session.registerDisposable(
            panel.onDidChangeViewState((event) => {
                session.handleVisibilityChange(event.webviewPanel.visible);
                if (event.webviewPanel.visible && this.webviewReady) {
                    void this.refresh();
                }
            }),
        );

        session.registerDisposable(
            panel.webview.onDidReceiveMessage(async (raw: unknown) => {
                try {
                    await session.handleBoundedMessage(raw, async (validated) => {
                        if (validated.type === 'ready') {
                            this.webviewReady = true;
                            if (this.lastState) {
                                session.postProjection(session.currentGeneration, {
                                    type: 'projection',
                                    generation: session.currentGeneration,
                                    payload: { ...this.lastState, generation: session.currentGeneration },
                                });
                            }
                            this.flushPendingNavigation();
                            await this.refresh();
                            return;
                        }

                        if (validated.type === 'refresh') {
                            await this.refresh();
                            return;
                        }

                        if (validated.type === 'validate') {
                            const parsedVal = parseValidateRequest(validated.payload);
                            if (!parsedVal.ok || !parsedVal.value || !this.delegate.validateField) {
                                return;
                            }
                            const res = this.delegate.validateField(parsedVal.value.field, parsedVal.value.value);
                            const payload: ValidateResultPayload = {
                                requestId: parsedVal.value.requestId,
                                field: parsedVal.value.field,
                                ok: res.ok,
                                ...(res.message ? { message: res.message } : {}),
                            };
                            session.postProjection(session.currentGeneration, {
                                type: 'validateResult',
                                generation: session.currentGeneration,
                                payload,
                            });
                            return;
                        }

                        if (validated.type === 'action') {
                            if (
                                validated.generation !== undefined &&
                                validated.generation !== session.currentGeneration
                            ) {
                                return;
                            }
                            const parsed = parseDashboardAction(validated.payload);
                            if (!parsed.ok || !parsed.value) {
                                return;
                            }
                            if (parsed.value.kind === DashboardActionKind.Refresh) {
                                await this.refresh();
                                return;
                            }
                            const result = await this.delegate.handleAction(parsed.value);
                            if (result && !session.isDisposed) {
                                session.postProjection(session.currentGeneration, {
                                    type: 'formResult',
                                    generation: session.currentGeneration,
                                    payload: result,
                                });
                            }
                            if (!NO_REFRESH_ACTION_KINDS.has(parsed.value.kind)) {
                                await this.refresh();
                            }
                        }
                    });
                } catch (err) {
                    void vscode.window.showErrorMessage(
                        `Bench Dashboard action failed: ${err instanceof Error ? err.message : String(err)}`,
                    );
                }
            }),
        );

        panel.onDidDispose(() => {
            session.dispose();
            this.registry.unregister(session.viewId);
            this.session = undefined;
            this.panel = undefined;
            this.webviewReady = false;
        });
    }

    private flushPendingNavigation(): void {
        if (!this.pendingNavigate || !this.session || this.session.isDisposed || !this.webviewReady) {
            return;
        }
        const nav = this.pendingNavigate;
        this.pendingNavigate = undefined;
        if (nav.tab) {
            this.session.postProjection(this.session.currentGeneration, {
                type: 'navigate',
                generation: this.session.currentGeneration,
                payload: {
                    tab: nav.tab,
                    ...(nav.site ? { site: nav.site } : {}),
                    ...(nav.commandId ? { commandId: nav.commandId } : {}),
                },
            });
        }
    }

    public postActivity(entries: readonly DashboardActivityEntry[]): void {
        if (!this.session || this.session.isDisposed || !this.webviewReady) {
            return;
        }
        if (this.lastState) {
            this.lastState = { ...this.lastState, activity: entries };
        }
        this.session.postProjection(this.session.currentGeneration, {
            type: 'activity',
            generation: this.session.currentGeneration,
            payload: entries,
        });
    }

    public async refresh(): Promise<void> {
        if (!this.panel || !this.session || this.session.isDisposed) {
            return;
        }
        const gen = this.session.nextGeneration();
        const signal = this.session.createReadSignal();

        if (this.webviewReady) {
            const loadingProjection: BenchDashboardState = this.lastState
                ? { ...this.lastState, generation: gen, refreshing: true }
                : {
                      viewState: 'loading',
                      generation: gen,
                      refreshing: true,
                      availableSites: [],
                      processes: [],
                      apps: [],
                      healthChecks: [],
                      statusMessage: 'Loading Bench state…',
                  };
            this.session.postProjection(gen, {
                type: 'projection',
                generation: gen,
                payload: loadingProjection,
            });
        }

        try {
            const loaded = await this.delegate.loadState(signal);
            if (signal.aborted || !this.panel || !this.session || this.session.currentGeneration !== gen) {
                return;
            }
            const nextState: BenchDashboardState = {
                ...loaded,
                generation: gen,
                refreshing: false,
                lastUpdatedAt: new Date().toISOString(),
            };
            this.lastState = nextState;
            if (this.webviewReady) {
                this.session.postProjection(gen, {
                    type: 'projection',
                    generation: gen,
                    payload: nextState,
                });
            }
        } catch (error) {
            if (signal.aborted || !this.panel || !this.session || this.session.currentGeneration !== gen) {
                return;
            }
            const errState: BenchDashboardState = {
                viewState: 'unavailable',
                generation: gen,
                refreshing: false,
                availableSites: [],
                processes: [],
                apps: [],
                healthChecks: [],
                statusMessage: error instanceof Error ? error.message : 'Unable to load Bench Dashboard.',
            };
            this.lastState = errState;
            if (this.webviewReady) {
                this.session.postProjection(gen, {
                    type: 'projection',
                    generation: gen,
                    payload: errState,
                });
            }
        }
    }

    public dispose(): void {
        this.panel?.dispose();
        this.session?.dispose();
        this.panel = undefined;
        this.session = undefined;
        this.webviewReady = false;
    }
}
