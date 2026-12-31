import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import { GRAPH_ALLOWED_MESSAGES, MAX_GRAPH_EDGES, MAX_GRAPH_NODES } from './doctype_graph/protocol';
import { createWebviewPanelOptions, WebviewRegistry, WebviewSession } from './webview_session';
import { renderReactWebviewHtml, WebviewKind } from './webview_shell_html';
import { resolveReactWebviewAssets } from './webview_utils';

export { MAX_GRAPH_EDGES, MAX_GRAPH_NODES };

export class DocTypeGraphPanel implements vscode.Disposable {
    private static readonly viewId = 'frappe.doctypeGraph';
    private panel?: vscode.WebviewPanel;
    private session?: WebviewSession;
    private currentDocType?: string;
    private showSeq = 0;

    constructor(
        private readonly treeViewHelper: TreeViewHelper,
        private readonly onOpenPath: (dirPath: string, extensions: string[]) => Promise<void>,
        private readonly webviewRegistry?: WebviewRegistry,
        private readonly extensionUri?: vscode.Uri,
        private readonly onInspectDocType?: (doctype: string) => Promise<void>,
    ) {}

    private buildTokenizedGraphPayload(
        session: WebviewSession,
        graph: Awaited<ReturnType<TreeViewHelper['getDocTypeGraph']>>,
    ): Record<string, unknown> | undefined {
        if (!graph) {
            return undefined;
        }
        const rawIncoming = graph.incoming ?? [];
        const rawOutgoing = graph.outgoing ?? [];
        const cappedIncoming = rawIncoming.slice(0, Math.floor(MAX_GRAPH_EDGES / 2));
        const cappedOutgoing = rawOutgoing.slice(0, Math.floor(MAX_GRAPH_EDGES / 2));
        const truncated = rawIncoming.length > cappedIncoming.length || rawOutgoing.length > cappedOutgoing.length;
        const openToken = graph.center.dir_path
            ? session.registerNavigationToken({ filePath: graph.center.dir_path })
            : undefined;
        return {
            ...graph,
            center: {
                ...graph.center,
                dir_path: undefined,
                openToken,
            },
            incoming: cappedIncoming,
            outgoing: cappedOutgoing,
            counts: {
                totalIncoming: rawIncoming.length,
                shownIncoming: cappedIncoming.length,
                totalOutgoing: rawOutgoing.length,
                shownOutgoing: cappedOutgoing.length,
                truncated,
                maxNodes: MAX_GRAPH_NODES,
                maxEdges: MAX_GRAPH_EDGES,
            },
        };
    }

    public async show(doctype: string): Promise<void> {
        const reqSeq = ++this.showSeq;
        let graph: Awaited<ReturnType<TreeViewHelper['getDocTypeGraph']>>;
        try {
            graph = await this.treeViewHelper.getDocTypeGraph(doctype);
        } catch (err) {
            if (reqSeq !== this.showSeq) {
                return;
            }
            void vscode.window.showWarningMessage(
                `Could not load relationship graph for DocType "${doctype}": ${err instanceof Error ? err.message : String(err)}`,
            );
            return;
        }
        if (reqSeq !== this.showSeq) {
            return;
        }
        if (!graph) {
            void vscode.window.showWarningMessage(`Could not load relationship graph for DocType "${doctype}".`);
            return;
        }
        this.currentDocType = graph.center.doctype;

        if (!this.panel || !this.session || this.session.isDisposed) {
            const webviewDistDir = this.extensionUri
                ? vscode.Uri.joinPath(this.extensionUri, 'dist', 'webview')
                : undefined;
            const panel = vscode.window.createWebviewPanel(
                DocTypeGraphPanel.viewId,
                `DocType Graph: ${graph.center.doctype}`,
                vscode.ViewColumn.Active,
                createWebviewPanelOptions<vscode.Uri>(webviewDistDir ? [webviewDistDir] : undefined),
            );
            const session = new WebviewSession({
                viewId: DocTypeGraphPanel.viewId,
                allowedMessageTypes: GRAPH_ALLOWED_MESSAGES,
                postMessage: (msg) => panel.webview.postMessage(msg),
            });
            try {
                this.webviewRegistry?.register(session);
            } catch (err) {
                panel.dispose();
                session.dispose();
                void vscode.window.showWarningMessage(err instanceof Error ? err.message : String(err));
                return;
            }

            if (this.extensionUri) {
                const { security, assets } = resolveReactWebviewAssets(
                    panel.webview,
                    this.extensionUri,
                    WebviewKind.DocTypeGraph,
                );
                panel.webview.html = renderReactWebviewHtml({
                    viewKind: WebviewKind.DocTypeGraph,
                    title: `DocType Graph: ${graph.center.doctype}`,
                    loadingMessage: `Loading relationship graph for ${graph.center.doctype}…`,
                    security,
                    assets,
                });
            }

            session.registerDisposable(
                panel.onDidChangeViewState((ev) => {
                    session.handleVisibilityChange(ev.webviewPanel.visible);
                    if (ev.webviewPanel.visible && this.currentDocType) {
                        void this.postCurrentGraph(session, this.currentDocType);
                    }
                }),
            );
            session.registerDisposable(
                panel.webview.onDidReceiveMessage(async (raw: unknown) => {
                    try {
                        await session.handleBoundedMessage(raw, async (validated) => {
                            if (
                                validated.generation !== undefined &&
                                validated.generation !== session.currentGeneration &&
                                validated.type !== 'ready'
                            ) {
                                return;
                            }
                            const payload =
                                typeof validated.payload === 'object' && validated.payload !== null
                                    ? (validated.payload as Record<string, unknown>)
                                    : {};
                            switch (validated.type) {
                                case 'ready':
                                    if (this.currentDocType) {
                                        await this.postCurrentGraph(session, this.currentDocType);
                                    }
                                    return;
                                case 'center':
                                    if (typeof payload.doctype === 'string' && payload.doctype) {
                                        await this.show(payload.doctype);
                                    }
                                    return;
                                case 'openInspector':
                                    if (
                                        typeof payload.doctype === 'string' &&
                                        payload.doctype &&
                                        this.onInspectDocType
                                    ) {
                                        await this.onInspectDocType(payload.doctype);
                                    }
                                    return;
                                case 'openPath':
                                    if (typeof payload.token === 'string') {
                                        const target = session.resolveNavigationToken(payload.token);
                                        if (target) {
                                            const exts = Array.isArray(payload.extensions)
                                                ? payload.extensions.filter((e): e is string => typeof e === 'string')
                                                : ['.py', '.js', '.json'];
                                            await this.onOpenPath(target.filePath, exts);
                                        }
                                    }
                                    return;
                            }
                        });
                    } catch (err) {
                        void vscode.window.showWarningMessage(
                            `DocType Graph action failed: ${err instanceof Error ? err.message : String(err)}`,
                        );
                    }
                }),
            );

            panel.onDidDispose(() => {
                this.webviewRegistry?.unregister(DocTypeGraphPanel.viewId);
                session.dispose();
                this.panel = undefined;
                this.session = undefined;
            });

            this.panel = panel;
            this.session = session;
        } else {
            this.panel.title = `DocType Graph: ${graph.center.doctype}`;
            this.panel.reveal(vscode.ViewColumn.Active);
        }

        const gen = this.session.nextGeneration();
        const payload = this.buildTokenizedGraphPayload(this.session, graph);
        if (payload) {
            this.session.postProjection(gen, { type: 'graph', generation: gen, payload });
        }
    }

    private async postCurrentGraph(session: WebviewSession, doctype: string): Promise<void> {
        const gen = session.nextGeneration();
        const signal = session.createReadSignal();
        const fresh = await this.treeViewHelper.getDocTypeGraph(doctype);
        if (signal.aborted || session.isDisposed || session.currentGeneration !== gen || !fresh) {
            return;
        }
        const payload = this.buildTokenizedGraphPayload(session, fresh);
        if (payload) {
            session.postProjection(gen, { type: 'graph', generation: gen, payload });
        }
    }

    public dispose(): void {
        this.panel?.dispose();
        this.session?.dispose();
        this.panel = undefined;
        this.session = undefined;
    }
}
