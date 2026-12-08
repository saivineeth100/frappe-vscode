import * as vscode from 'vscode';
import { isVirtualWorkspace, traceLog, traceVerbose } from '../common';
import { FrappeLanguageClient } from '../tree_view_helper';
import {
    createDefaultCompositeLegend,
    DecodedSemanticSpan,
    decideProviderRegistration,
    decodeSemanticTokens,
    encodeSemanticTokens,
    extendCompositeLegend,
    FrappeSemanticSpan,
    FrappeSemanticTokenDto,
    isFrappeCompositeLegend,
    mergeSemanticTokenSpans,
    normalizeFrappeTokens,
    SemanticHighlightingMode,
    SemanticTokensLegendLike,
} from './semanticTokensCore';

const PYLANCE_EXTENSION_ID = 'ms-python.vscode-pylance';
const TS_CONTENT_LENGTH_LIMIT = 100_000;
const PYLANCE_ACTIVATE_TIMEOUT_MS = 2_500;
const POST_STARTUP_PROBE_DELAY_MS = 2_500;
const RECLAIM_COOLDOWN_MS = 2_500;
const WARMUP_RETRY_DELAY_MS = 1_500;
const MAX_WARMUP_RETRIES = 3;

type LanguageBucket = 'python' | 'javascript';

interface SemanticTokensLspResponse {
    tokens?: FrappeSemanticTokenDto[];
}

function getBucketForLanguage(languageId: string): LanguageBucket | undefined {
    if (languageId === 'python') {
        return 'python';
    }
    if (languageId === 'javascript' || languageId === 'javascriptreact') {
        return 'javascript';
    }
    return undefined;
}

function getBucketSelector(bucket: LanguageBucket): vscode.DocumentFilter[] {
    if (bucket === 'python') {
        return isVirtualWorkspace()
            ? [{ language: 'python' }]
            : [
                { scheme: 'file', language: 'python' },
                { scheme: 'untitled', language: 'python' },
                { scheme: 'vscode-notebook', language: 'python' },
                { scheme: 'vscode-notebook-cell', language: 'python' },
            ];
    }
    return isVirtualWorkspace()
        ? [{ language: 'javascript' }, { language: 'javascriptreact' }]
        : [
            { scheme: 'file', language: 'javascript' },
            { scheme: 'untitled', language: 'javascript' },
            { scheme: 'file', language: 'javascriptreact' },
            { scheme: 'untitled', language: 'javascriptreact' },
        ];
}

function getFullDocumentRange(document: vscode.TextDocument): vscode.Range {
    const lastLine = Math.max(0, document.lineCount - 1);
    const lastChar = document.lineAt(lastLine).text.length;
    return new vscode.Range(new vscode.Position(0, 0), new vscode.Position(lastLine, lastChar));
}

function readSemanticConfig(): { enabled: boolean; mode: SemanticHighlightingMode } {
    const cfg = vscode.workspace.getConfiguration('frappe-vscode');
    const enabled = cfg.get<boolean>('semanticHighlighting.enabled', true);
    const rawMode = cfg.get<string>('semanticHighlighting.mode', 'auto');
    const mode: SemanticHighlightingMode =
        rawMode === 'frappeOnly' || rawMode === 'off' || rawMode === 'auto' ? rawMode : 'auto';
    return { enabled, mode };
}

function delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Coordinates Frappe semantic tokens on top of Pylance (Python) and TSServer (JS).
 *
 * VS Code only invokes a single full `DocumentSemanticTokensProvider` per document,
 * while maintaining a separate `DocumentRangeSemanticTokensProvider` registry.
 * By registering only as a full provider and querying Pylance / TSServer through the
 * range registry, we combine both token streams cleanly without recursion or loops.
 */
export class FrappeSemanticTokensManager implements vscode.DocumentSemanticTokensProvider, vscode.Disposable {
    private readonly _onDidChangeSemanticTokens = new vscode.EventEmitter<void>();
    readonly onDidChangeSemanticTokens: vscode.Event<void> = this._onDidChangeSemanticTokens.event;

    private _client?: FrappeLanguageClient;
    private _disposed = false;
    private _legendSpec: SemanticTokensLegendLike = createDefaultCompositeLegend();
    private _legend: vscode.SemanticTokensLegend = new vscode.SemanticTokensLegend(
        [...this._legendSpec.tokenTypes],
        [...this._legendSpec.tokenModifiers],
    );

    private _pythonRegistration?: vscode.Disposable;
    private _jsRegistration?: vscode.Disposable;
    private readonly _listeners: vscode.Disposable[] = [];
    private readonly _lastReclaimMs = new Map<LanguageBucket, number>();
    private readonly _warmupRetries = new Map<string, number>();
    private readonly _warmupTimers = new Map<string, NodeJS.Timeout>();
    private _postStartupTimer?: NodeJS.Timeout;
    private _legendReRegisterTimer?: NodeJS.Timeout;
    private _initGeneration = 0;

    constructor() {
        this._listeners.push(
            vscode.window.onDidChangeActiveTextEditor((editor) => {
                if (editor) {
                    void this._verifyPriorityForDocument(editor.document);
                }
            }),
            vscode.workspace.onDidOpenTextDocument((doc) => {
                void this._verifyPriorityForDocument(doc);
            }),
            vscode.workspace.onDidCloseTextDocument((doc) => {
                const key = doc.uri.toString();
                this._warmupRetries.delete(key);
                const timer = this._warmupTimers.get(key);
                if (timer) {
                    clearTimeout(timer);
                    this._warmupTimers.delete(key);
                }
            }),
        );
    }

    attachClient(client: FrappeLanguageClient | undefined): void {
        this._client = client;
        this._initGeneration += 1;
        this._clearTimers();

        if (!client) {
            this._disposeRegistrations();
            return;
        }

        const gen = this._initGeneration;
        void this._initializeRegistrations(gen);
    }

    handleConfigurationChanged(): void {
        if (this._disposed || !this._client) {
            return;
        }
        const { enabled, mode } = readSemanticConfig();
        if (!enabled || mode === 'off') {
            this._disposeRegistrations();
            return;
        }
        this._initGeneration += 1;
        void this._initializeRegistrations(this._initGeneration);
    }

    refresh(): void {
        if (this._disposed) {
            return;
        }
        this._warmupRetries.clear();
        this._onDidChangeSemanticTokens.fire();
    }

    async provideDocumentSemanticTokens(
        document: vscode.TextDocument,
        token: vscode.CancellationToken,
    ): Promise<vscode.SemanticTokens | null> {
        if (this._disposed || token.isCancellationRequested) {
            return null;
        }

        const { enabled, mode } = readSemanticConfig();
        if (!enabled || mode === 'off') {
            return null;
        }

        const [upstream, frappeSpans] = await Promise.all([
            mode === 'frappeOnly'
                ? Promise.resolve<{ baseSpans: DecodedSemanticSpan[]; legend?: vscode.SemanticTokensLegend }>({
                    baseSpans: [],
                })
                : this._fetchUpstreamRangeTokens(document),
            this._fetchFrappeTokens(document, token),
        ]);

        if (this._disposed || token.isCancellationRequested) {
            return null;
        }

        if (upstream.legend) {
            this._absorbUpstreamLegend(upstream.legend);
        }

        // If Pylance is installed but still warming up on cold start, schedule a bounded retry
        this._maybeSchedulePylanceWarmupRetry(document, mode, upstream.baseSpans.length);

        const merged = mergeSemanticTokenSpans(upstream.baseSpans, frappeSpans);
        const encoded = encodeSemanticTokens(merged, this._legendSpec);
        return new vscode.SemanticTokens(encoded);
    }

    dispose(): void {
        this._disposed = true;
        this._clearTimers();
        this._disposeRegistrations();
        for (const listener of this._listeners.splice(0)) {
            listener.dispose();
        }
        this._onDidChangeSemanticTokens.dispose();
    }

    private _clearTimers(): void {
        if (this._postStartupTimer) {
            clearTimeout(this._postStartupTimer);
            this._postStartupTimer = undefined;
        }
        if (this._legendReRegisterTimer) {
            clearTimeout(this._legendReRegisterTimer);
            this._legendReRegisterTimer = undefined;
        }
        for (const timer of this._warmupTimers.values()) {
            clearTimeout(timer);
        }
        this._warmupTimers.clear();
        this._warmupRetries.clear();
    }

    private _disposeRegistrations(): void {
        this._pythonRegistration?.dispose();
        this._pythonRegistration = undefined;
        this._jsRegistration?.dispose();
        this._jsRegistration = undefined;
    }

    private _registerBucket(bucket: LanguageBucket): void {
        if (this._disposed) {
            return;
        }
        const selector = getBucketSelector(bucket);
        if (bucket === 'python') {
            this._pythonRegistration?.dispose();
            this._pythonRegistration = vscode.languages.registerDocumentSemanticTokensProvider(
                selector,
                this,
                this._legend,
            );
        } else {
            this._jsRegistration?.dispose();
            this._jsRegistration = vscode.languages.registerDocumentSemanticTokensProvider(
                selector,
                this,
                this._legend,
            );
        }
        traceVerbose(`Frappe semantic tokens provider registered for ${bucket}.`);
    }

    private _unregisterBucket(bucket: LanguageBucket): void {
        if (bucket === 'python') {
            this._pythonRegistration?.dispose();
            this._pythonRegistration = undefined;
        } else {
            this._jsRegistration?.dispose();
            this._jsRegistration = undefined;
        }
    }

    private async _awaitPylanceActivationIfPresent(): Promise<void> {
        const pylance = vscode.extensions.getExtension(PYLANCE_EXTENSION_ID);
        if (!pylance || pylance.isActive) {
            return;
        }
        try {
            await Promise.race([Promise.resolve(pylance.activate()), delay(PYLANCE_ACTIVATE_TIMEOUT_MS)]);
        } catch (ex) {
            traceVerbose(`Pylance activation wait skipped: ${ex}`);
        }
    }

    private async _initializeRegistrations(generation: number): Promise<void> {
        const { enabled, mode } = readSemanticConfig();
        if (!enabled || mode === 'off') {
            this._disposeRegistrations();
            return;
        }

        await this._awaitPylanceActivationIfPresent();
        if (this._disposed || generation !== this._initGeneration || !this._client) {
            return;
        }

        // Probe open documents before registering so we respect full-only upstream providers (e.g. BasedPyright)
        const openPyDoc = vscode.workspace.textDocuments.find((d) => getBucketForLanguage(d.languageId) === 'python');
        if (openPyDoc) {
            await this._verifyPriorityForDocument(openPyDoc, true);
        } else {
            this._registerBucket('python');
        }

        const openJsDoc = vscode.workspace.textDocuments.find(
            (d) => getBucketForLanguage(d.languageId) === 'javascript',
        );
        if (openJsDoc) {
            await this._verifyPriorityForDocument(openJsDoc, true);
        } else {
            this._registerBucket('javascript');
        }

        // One-shot post-startup check in case Pylance finishes async LSP initialize right after activate()
        if (this._postStartupTimer) {
            clearTimeout(this._postStartupTimer);
        }
        this._postStartupTimer = setTimeout(() => {
            this._postStartupTimer = undefined;
            if (this._disposed || generation !== this._initGeneration) {
                return;
            }
            const activeDoc = vscode.window.activeTextEditor?.document;
            if (activeDoc) {
                void this._verifyPriorityForDocument(activeDoc, true);
            }
        }, POST_STARTUP_PROBE_DELAY_MS);
    }

    private async _verifyPriorityForDocument(document: vscode.TextDocument, force = false): Promise<void> {
        if (this._disposed || !this._client) {
            return;
        }
        const bucket = getBucketForLanguage(document.languageId);
        if (!bucket) {
            return;
        }

        const { enabled, mode } = readSemanticConfig();
        if (!enabled || mode === 'off') {
            this._unregisterBucket(bucket);
            return;
        }

        const now = Date.now();
        const lastReclaim = this._lastReclaimMs.get(bucket) ?? 0;
        if (!force && now - lastReclaim < RECLAIM_COOLDOWN_MS) {
            return;
        }

        let fullLegend: vscode.SemanticTokensLegend | undefined;
        let rangeLegend: vscode.SemanticTokensLegend | undefined;
        try {
            fullLegend = await vscode.commands.executeCommand<vscode.SemanticTokensLegend>(
                'vscode.provideDocumentSemanticTokensLegend',
                document.uri,
            );
        } catch {
            fullLegend = undefined;
        }

        const isOurs = isFrappeCompositeLegend(fullLegend);
        if (isOurs && !force) {
            return;
        }

        try {
            const probeRange = new vscode.Range(new vscode.Position(0, 0), new vscode.Position(0, 0));
            rangeLegend = await vscode.commands.executeCommand<vscode.SemanticTokensLegend>(
                'vscode.provideDocumentRangeSemanticTokensLegend',
                document.uri,
                probeRange,
            );
        } catch {
            rangeLegend = undefined;
        }

        if (this._disposed || !this._client) {
            return;
        }

        if (rangeLegend) {
            const extended = extendCompositeLegend(this._legendSpec, rangeLegend);
            if (extended.changed) {
                this._legendSpec = extended.legend;
                this._legend = new vscode.SemanticTokensLegend(
                    [...this._legendSpec.tokenTypes],
                    [...this._legendSpec.tokenModifiers],
                );
            }
        }

        const decision = decideProviderRegistration({
            enabled,
            mode,
            isOurFullLegend: isOurs,
            hasUpstreamFullLegend: Boolean(fullLegend && !isOurs),
            hasUpstreamRangeLegend: Boolean(rangeLegend),
        });

        if (decision === 'unregister') {
            this._unregisterBucket(bucket);
        } else if (decision === 'yield_to_upstream') {
            this._unregisterBucket(bucket);
            traceLog(
                `Frappe semantic tokens yielded for ${bucket}: upstream provides full tokens without range support (preserving upstream highlighting).`,
            );
        } else if (decision === 'ensure_registered') {
            this._lastReclaimMs.set(bucket, Date.now());
            this._registerBucket(bucket);
        }
    }

    private _absorbUpstreamLegend(upstreamLegend: vscode.SemanticTokensLegend): void {
        const extended = extendCompositeLegend(this._legendSpec, upstreamLegend);
        if (!extended.changed) {
            return;
        }
        this._legendSpec = extended.legend;
        this._legend = new vscode.SemanticTokensLegend(
            [...this._legendSpec.tokenTypes],
            [...this._legendSpec.tokenModifiers],
        );
        if (this._legendReRegisterTimer) {
            return;
        }
        // Re-register outside provideDocumentSemanticTokens to avoid cancelling the active token request
        this._legendReRegisterTimer = setTimeout(() => {
            this._legendReRegisterTimer = undefined;
            if (this._disposed || !this._client) {
                return;
            }
            if (this._pythonRegistration) {
                this._registerBucket('python');
            }
            if (this._jsRegistration) {
                this._registerBucket('javascript');
            }
        }, 250);
    }

    private _maybeSchedulePylanceWarmupRetry(
        document: vscode.TextDocument,
        mode: SemanticHighlightingMode,
        baseSpanCount: number,
    ): void {
        if (mode !== 'auto' || document.languageId !== 'python') {
            return;
        }
        const key = document.uri.toString();
        if (baseSpanCount > 0) {
            this._warmupRetries.delete(key);
            const existing = this._warmupTimers.get(key);
            if (existing) {
                clearTimeout(existing);
                this._warmupTimers.delete(key);
            }
            return;
        }
        if (!vscode.extensions.getExtension(PYLANCE_EXTENSION_ID)) {
            return;
        }
        if (document.getText().trim().length === 0) {
            return;
        }
        const attempts = this._warmupRetries.get(key) ?? 0;
        if (attempts >= MAX_WARMUP_RETRIES || this._warmupTimers.has(key)) {
            return;
        }
        this._warmupRetries.set(key, attempts + 1);
        const timer = setTimeout(() => {
            this._warmupTimers.delete(key);
            if (!this._disposed) {
                this._onDidChangeSemanticTokens.fire();
            }
        }, WARMUP_RETRY_DELAY_MS);
        this._warmupTimers.set(key, timer);
    }

    private async _fetchUpstreamRangeTokens(
        document: vscode.TextDocument,
    ): Promise<{ baseSpans: DecodedSemanticSpan[]; legend?: vscode.SemanticTokensLegend }> {
        // Mirror vscode.typescript-language-features CONTENT_LENGTH_LIMIT for huge JS bundles
        if (
            (document.languageId === 'javascript' || document.languageId === 'javascriptreact') &&
            document.getText().length > TS_CONTENT_LENGTH_LIMIT
        ) {
            return { baseSpans: [] };
        }
        const fullRange = getFullDocumentRange(document);
        try {
            const [legend, tokens] = await Promise.all([
                vscode.commands.executeCommand<vscode.SemanticTokensLegend>(
                    'vscode.provideDocumentRangeSemanticTokensLegend',
                    document.uri,
                    fullRange,
                ),
                vscode.commands.executeCommand<vscode.SemanticTokens>(
                    'vscode.provideDocumentRangeSemanticTokens',
                    document.uri,
                    fullRange,
                ),
            ]);
            if (!legend || !tokens || !tokens.data || tokens.data.length === 0) {
                return { baseSpans: [], legend };
            }
            return {
                baseSpans: decodeSemanticTokens(tokens.data, legend),
                legend,
            };
        } catch (ex) {
            traceVerbose(`Upstream range semantic tokens unavailable for ${document.uri.fsPath}: ${ex}`);
            return { baseSpans: [] };
        }
    }

    private async _fetchFrappeTokens(
        document: vscode.TextDocument,
        token: vscode.CancellationToken,
    ): Promise<FrappeSemanticSpan[]> {
        const client = this._client;
        if (!client || !client.isRunning()) {
            return [];
        }
        try {
            const response = await client.sendRequest<SemanticTokensLspResponse>(
                'frappe/semanticTokens',
                {
                    uri: document.uri.toString(),
                    languageId: document.languageId,
                },
                token,
            );
            return normalizeFrappeTokens(response?.tokens);
        } catch (ex) {
            traceVerbose(`Frappe semantic tokens request skipped for ${document.uri.fsPath}: ${ex}`);
            return [];
        }
    }
}
