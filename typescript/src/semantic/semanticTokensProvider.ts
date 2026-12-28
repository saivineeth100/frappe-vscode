import * as vscode from 'vscode';
import { getDocumentSelector, traceLog, traceVerbose } from '../common';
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

type LanguageBucket = 'python' | 'javascript' | 'patches';

interface SemanticTokensLspResponse {
    tokens?: FrappeSemanticTokenDto[];
}

function isPatchesDocument(document: vscode.TextDocument): boolean {
    const target = (document.uri?.fsPath || document.fileName || '').toLowerCase();
    return target.endsWith('/patches.txt') || target.endsWith('\\patches.txt') || target === 'patches.txt';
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

function getBucketForDocument(document: vscode.TextDocument): LanguageBucket | undefined {
    if (isPatchesDocument(document)) {
        return 'patches';
    }
    return getBucketForLanguage(document.languageId);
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
 * VS Code maintains separate full-document and range provider registries.
 * By registering only as a full provider and querying Pylance / TSServer through the
 * range registry, we combine both token streams cleanly without recursion or loops.
 */
export class FrappeSemanticTokensManager implements vscode.DocumentSemanticTokensProvider, vscode.Disposable {
    private readonly _onDidChangeSemanticTokens = new vscode.EventEmitter<void>();
    readonly onDidChangeSemanticTokens: vscode.Event<void> = this._onDidChangeSemanticTokens.event;

    private _client?: FrappeLanguageClient;
    private _disposed = false;
    private readonly _registrations = new Map<LanguageBucket, vscode.Disposable>();
    private readonly _legends = new Map<LanguageBucket, SemanticTokensLegendLike>();
    private readonly _probes = new Map<LanguageBucket, Promise<void>>();
    private readonly _listeners: vscode.Disposable[] = [];
    private readonly _lastReclaimMs = new Map<LanguageBucket, number>();
    private readonly _warmupRetries = new Map<string, number>();
    private readonly _warmupTimers = new Map<string, NodeJS.Timeout>();
    private _postStartupTimer?: NodeJS.Timeout;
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
        this.handleConfigurationChanged();
    }

    handleConfigurationChanged(): void {
        this._initGeneration++;
        this._clearTimers();
        this._probes.clear();
        this._lastReclaimMs.clear();
        this._disposeRegistrations();
        this._legends.clear();
        if (!this._disposed && this._client) {
            void this._initializeRegistrations(this._initGeneration);
            this.refresh();
        }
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

        const bucket = getBucketForDocument(document);
        const legend = bucket && this._legends.get(bucket);
        if (!bucket || !legend || !this._client) {
            return null;
        }
        const generation = this._initGeneration;
        const version = document.version;
        const size = document.offsetAt(getFullDocumentRange(document).end);
        const limit = bucket === 'javascript' ? TS_CONTENT_LENGTH_LIMIT : 2_000_000;
        const skipUpstream = mode === 'frappeOnly' || bucket === 'patches';
        const [upstream, frappeSpans] = await Promise.all([
            skipUpstream
                ? Promise.resolve<{ baseSpans: DecodedSemanticSpan[]; legend?: vscode.SemanticTokensLegend }>({
                      baseSpans: [],
                  })
                : this._fetchUpstreamRangeTokens(document),
            size > limit ? [] : this._fetchFrappeTokens(document, token),
        ]);

        if (
            !this._current(generation) ||
            token.isCancellationRequested ||
            document.isClosed ||
            document.version !== version ||
            legend !== this._legends.get(bucket)
        ) {
            return null;
        }
        if (upstream.legend) {
            const extended = extendCompositeLegend(legend, upstream.legend);
            if (extended.changed) {
                // VS Code captures the legend at registration. Never return new indices to an old registration.
                this._registerBucket(bucket, extended.legend);
                return null;
            }
        }
        if (size > 0 && size <= limit) {
            this._maybeSchedulePylanceWarmupRetry(document, mode, upstream.baseSpans.length);
        }

        const merged = mergeSemanticTokenSpans(upstream.baseSpans, frappeSpans);
        const encoded = encodeSemanticTokens(merged, legend);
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
        for (const timer of this._warmupTimers.values()) {
            clearTimeout(timer);
        }
        this._warmupTimers.clear();
        this._warmupRetries.clear();
    }

    private _current(generation: number): boolean {
        return !this._disposed && !!this._client && generation === this._initGeneration;
    }

    private _disposeRegistrations(): void {
        for (const registration of this._registrations.values()) {
            registration.dispose();
        }
        this._registrations.clear();
    }

    private _registerBucket(bucket: LanguageBucket, legend: SemanticTokensLegendLike): void {
        const selector =
            bucket === 'patches'
                ? getDocumentSelector().filter(
                      (filter) =>
                          'pattern' in filter &&
                          typeof filter.pattern === 'string' &&
                          filter.pattern.toLowerCase().endsWith('patches.txt'),
                  )
                : getDocumentSelector().filter(
                      (filter) =>
                          typeof filter.language === 'string' && getBucketForLanguage(filter.language) === bucket,
                  );
        this._registrations.get(bucket)?.dispose();
        this._legends.set(bucket, legend);
        this._registrations.set(
            bucket,
            vscode.languages.registerDocumentSemanticTokensProvider(
                selector,
                this,
                new vscode.SemanticTokensLegend([...legend.tokenTypes], [...legend.tokenModifiers]),
            ),
        );
        this._lastReclaimMs.set(bucket, Date.now());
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

        if (mode === 'frappeOnly') {
            for (const bucket of ['python', 'javascript', 'patches'] as const) {
                this._registerBucket(bucket, createDefaultCompositeLegend());
            }
            return;
        }
        // Wait for a document before claiming a language, so a full-only upstream provider remains visible.
        await Promise.all(vscode.workspace.textDocuments.map((doc) => this._verifyPriorityForDocument(doc)));
        if (!this._current(generation)) {
            return;
        }
        this._postStartupTimer = setTimeout(() => {
            this._postStartupTimer = undefined;
            if (this._current(generation)) {
                for (const editor of vscode.window.visibleTextEditors) {
                    void this._verifyPriorityForDocument(editor.document, true);
                }
            }
        }, POST_STARTUP_PROBE_DELAY_MS);
    }

    private async _verifyPriorityForDocument(document: vscode.TextDocument, force = false): Promise<void> {
        const generation = this._initGeneration;
        const bucket = getBucketForDocument(document);
        if (!bucket || !this._current(generation) || document.isClosed) {
            return;
        }
        const { enabled, mode } = readSemanticConfig();
        if (!enabled || mode === 'off') {
            return;
        }
        if (!force && Date.now() - (this._lastReclaimMs.get(bucket) ?? 0) < RECLAIM_COOLDOWN_MS) {
            return;
        }
        const existing = this._probes.get(bucket);
        if (existing) {
            return existing;
        }
        const probe = this._probe(document, bucket, generation, mode);
        this._probes.set(bucket, probe);
        try {
            await probe;
        } finally {
            if (this._probes.get(bucket) === probe) {
                this._probes.delete(bucket);
            }
        }
    }

    private async _probe(
        document: vscode.TextDocument,
        bucket: LanguageBucket,
        generation: number,
        mode: SemanticHighlightingMode,
    ): Promise<void> {
        if (bucket === 'patches') {
            if (!this._registrations.has(bucket)) {
                this._registerBucket(bucket, createDefaultCompositeLegend());
            }
            return;
        }
        if (bucket === 'python' && mode === 'auto') {
            await this._awaitPylanceActivationIfPresent();
        }
        if (!this._current(generation) || document.isClosed) {
            return;
        }
        const probeLegend = async (command: string, ...args: unknown[]) => {
            try {
                return await vscode.commands.executeCommand<vscode.SemanticTokensLegend>(
                    command,
                    document.uri,
                    ...args,
                );
            } catch {
                return undefined;
            }
        };
        const [full, range] = await Promise.all([
            probeLegend('vscode.provideDocumentSemanticTokensLegend'),
            mode === 'auto'
                ? probeLegend('vscode.provideDocumentRangeSemanticTokensLegend', new vscode.Range(0, 0, 0, 0))
                : undefined,
        ]);
        if (!this._current(generation) || document.isClosed) {
            return;
        }
        const ours = isFrappeCompositeLegend(full);
        const decision = decideProviderRegistration({
            enabled: true,
            mode,
            isOurFullLegend: ours,
            hasUpstreamFullLegend: !!full && !ours,
            hasUpstreamRangeLegend: !!range,
        });
        if (decision === 'yield_to_upstream' || decision === 'unregister') {
            this._registrations.get(bucket)?.dispose();
            this._registrations.delete(bucket);
            this._legends.delete(bucket);
            traceLog('Frappe semantic tokens yielded to upstream for ' + bucket);
            return;
        }
        const extended = extendCompositeLegend(this._legends.get(bucket) ?? createDefaultCompositeLegend(), range);
        if (decision === 'ensure_registered' || extended.changed || !this._registrations.has(bucket)) {
            this._registerBucket(bucket, extended.legend);
        }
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
                    version: document.version,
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
