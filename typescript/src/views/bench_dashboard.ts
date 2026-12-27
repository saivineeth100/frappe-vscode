import * as vscode from 'vscode';
import { renderBenchDashboardHtml, type BenchDashboardState } from './bench_dashboard_html';
import { WebviewRegistry, WebviewSession, createWebviewPanelOptions } from './webview_session';
import { createWebviewCsp } from './webview_utils';

export interface BenchDashboardDelegate {
    loadState(signal: AbortSignal): Promise<Omit<BenchDashboardState, 'generation'>>;
    handleAction(action: string, arg?: string): Promise<void>;
}

/**
 * F010 Dedicated Bench Control Panel Dashboard (`frappe-vscode.showBenchDashboard`).
 *
 * Built on C20 (`WebviewSession` + `WebviewRegistry`, `retainContextWhenHidden: false`)
 * and strictly delegates every effect to C16 / owning Bench commands.
 */
export class BenchDashboardPanel implements vscode.Disposable {
    private panel: vscode.WebviewPanel | undefined;
    private session: WebviewSession | undefined;
    private readonly registry: WebviewRegistry;
    private readonly delegate: BenchDashboardDelegate;

    constructor(registry: WebviewRegistry, delegate: BenchDashboardDelegate) {
        this.registry = registry;
        this.delegate = delegate;
    }

    public async show(): Promise<void> {
        if (this.panel) {
            this.panel.reveal(vscode.ViewColumn.Active);
            await this.refresh();
            return;
        }

        const panel = vscode.window.createWebviewPanel(
            'frappeBenchDashboard',
            'Frappe Bench Dashboard',
            vscode.ViewColumn.Active,
            createWebviewPanelOptions(),
        );
        const session = new WebviewSession({
            viewId: 'frappeBenchDashboard',
            allowedMessageTypes: ['action', 'refresh'],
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

        session.registerDisposable(
            panel.onDidChangeViewState((event) => {
                session.handleVisibilityChange(event.webviewPanel.visible);
                if (event.webviewPanel.visible) {
                    void this.refresh();
                }
            }),
        );

        session.registerDisposable(
            panel.webview.onDidReceiveMessage(async (raw: unknown) => {
                try {
                    await session.handleBoundedMessage(raw, async (validated) => {
                        if (validated.generation !== undefined && validated.generation !== session.currentGeneration) {
                            return;
                        }
                        if (validated.type === 'refresh') {
                            await this.refresh();
                            return;
                        }
                        if (
                            validated.type === 'action' &&
                            typeof validated.payload === 'object' &&
                            validated.payload !== null
                        ) {
                            const p = validated.payload as { action?: unknown; arg?: unknown };
                            if (typeof p.action === 'string') {
                                if (p.action === 'refresh') {
                                    await this.refresh();
                                    return;
                                }
                                await this.delegate.handleAction(
                                    p.action,
                                    typeof p.arg === 'string' ? p.arg : undefined,
                                );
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
        });

        await this.refresh();
    }

    public async refresh(): Promise<void> {
        if (!this.panel || !this.session || this.session.isDisposed) {
            return;
        }
        const gen = this.session.nextGeneration();
        const signal = this.session.createReadSignal();
        const security = createWebviewCsp(this.panel.webview);

        this.panel.webview.html = renderBenchDashboardHtml(
            {
                viewState: 'loading',
                generation: gen,
                availableSites: [],
                processes: [],
                apps: [],
                healthChecks: [],
                statusMessage: 'Loading Bench state...',
            },
            security,
        );

        try {
            const loaded = await this.delegate.loadState(signal);
            if (signal.aborted || !this.panel || !this.session || this.session.currentGeneration !== gen) {
                return;
            }
            const nextState: BenchDashboardState = { ...loaded, generation: gen };
            const freshSecurity = createWebviewCsp(this.panel.webview);
            this.panel.webview.html = renderBenchDashboardHtml(nextState, freshSecurity);
        } catch (error) {
            if (signal.aborted || !this.panel || !this.session || this.session.currentGeneration !== gen) {
                return;
            }
            const errSecurity = createWebviewCsp(this.panel.webview);
            this.panel.webview.html = renderBenchDashboardHtml(
                {
                    viewState: 'unavailable',
                    generation: gen,
                    availableSites: [],
                    processes: [],
                    apps: [],
                    healthChecks: [],
                    statusMessage: error instanceof Error ? error.message : 'Unable to load Bench Dashboard.',
                },
                errSecurity,
            );
        }
    }

    public dispose(): void {
        this.panel?.dispose();
        this.session?.dispose();
        this.panel = undefined;
        this.session = undefined;
    }
}
