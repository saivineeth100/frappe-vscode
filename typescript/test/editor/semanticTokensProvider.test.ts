import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test, { type TestContext } from 'node:test';
import { setImmediate } from 'node:timers/promises';
import { compileFunction } from 'node:vm';
import ts from 'typescript';
import * as core from '../../src/semantic/semanticTokensCore.ts';

// Load the actual provider with a small stand-in for the extension host.
const source = readFileSync(new URL('../../src/semantic/semanticTokensProvider.ts', import.meta.url), 'utf8');
const load = compileFunction(
    ts.transpileModule(source, {
        compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
    }).outputText,
    ['exports', 'require'],
);

function host(t: TestContext, languageId = 'python', size = 8, filePath = '/sample') {
    const noop = () => {};
    const listen = () => ({ dispose: noop });
    const document = {
        languageId,
        fileName: filePath,
        uri: { toString: () => `file://${filePath}`, fsPath: filePath },
        version: 1,
        lineCount: 1,
        lineAt: () => ({ text: 'x'.repeat(size) }),
        offsetAt: () => size,
    };
    const registered = new Map<string, core.SemanticTokensLegendLike>();
    const state = {
        mode: 'auto',
        changes: 0,
        requests: [] as number[],
        command: (_name: string): unknown => undefined,
    };
    const vscode = {
        Position: class {},
        Range: class {},
        SemanticTokens: class {
            constructor(data: Uint32Array) {
                Object.assign(this, { data });
            }
        },
        SemanticTokensLegend: class {
            constructor(tokenTypes: string[], tokenModifiers: string[]) {
                Object.assign(this, { tokenTypes, tokenModifiers });
            }
        },
        EventEmitter: class {
            fire() {
                state.changes++;
            }
            dispose() {}
        },
        workspace: {
            textDocuments: [document],
            onDidOpenTextDocument: listen,
            onDidCloseTextDocument: listen,
            getConfiguration: () => ({
                get: (key: string, fallback: unknown) => (key.endsWith('.mode') ? state.mode : fallback),
            }),
        },
        window: { visibleTextEditors: [], onDidChangeActiveTextEditor: listen },
        extensions: { getExtension: noop },
        commands: { executeCommand: (cmd: string) => state.command(cmd) },
        languages: {
            registerDocumentSemanticTokensProvider(
                selector: { language?: string; pattern?: string }[],
                _provider: unknown,
                legend: core.SemanticTokensLegendLike,
            ) {
                const key = selector[0].language ?? selector[0].pattern ?? 'unknown';
                registered.set(key, legend);
                return { dispose: () => registered.delete(key) };
            },
        },
    };
    const deps = {
        vscode,
        './semanticTokensCore': core,
        '../common': {
            traceLog: noop,
            traceVerbose: noop,
            getDocumentSelector: () => [
                { language: 'python' },
                { language: 'javascript' },
                { pattern: '**/patches.txt' },
            ],
        },
    };
    const mod = {};
    load(mod, (id: keyof typeof deps) => deps[id]);
    const manager = new (
        mod as typeof import('../../src/semantic/semanticTokensProvider.ts')
    ).FrappeSemanticTokensManager();
    t.after(() => manager.dispose());
    const attach = () =>
        manager.attachClient({
            isRunning: () => true,
            sendRequest: async (_method: string, params: { version: number }) => {
                state.requests.push(params.version);
                return { tokens: [{ line: 0, char: 0, length: 4, type: 'frappeField' }] };
            },
        } as never);
    const provide = () =>
        manager.provideDocumentSemanticTokens(document as never, { isCancellationRequested: false } as never);
    return { state, manager, registered, document, attach, provide };
}

test('a pending probe cannot re-register after disabling highlighting', async (t) => {
    const { state, manager, registered, attach } = host(t);
    const gate = Promise.withResolvers<void>();
    state.command = () => gate.promise;
    attach();
    await setImmediate();
    state.mode = 'off';
    manager.handleConfigurationChanged();
    gate.resolve();
    await setImmediate();
    assert.equal(registered.size, 0);
});

test('full-only providers retain priority and mode changes discard in-flight responses', async (t) => {
    const { state, manager, registered, document, attach, provide } = host(t);
    state.command = (name) => (name.includes('Range') ? undefined : { tokenTypes: ['function'], tokenModifiers: [] });
    attach();
    await setImmediate();
    assert.equal(registered.size, 0);
    state.mode = 'frappeOnly';
    manager.handleConfigurationChanged();
    assert.equal(registered.size, 3);
    assert.equal(state.changes, 2);
    const stale = provide();
    document.version++;
    assert.equal(await stale, null);
    assert.equal((await provide())?.data.length, 5);
    const detached = provide();
    manager.attachClient(undefined);
    assert.equal(await detached, null);
    assert.deepEqual(state.requests, [1, 2, 2]);
});

test('new upstream types require a new legend and large JSX retains upstream colors', async (t) => {
    const { state, registered, attach, provide } = host(t, 'javascriptreact', 100001);
    attach();
    await setImmediate();
    const first = registered.get('javascript');
    assert.ok(first);
    state.command = (name) =>
        name.endsWith('Legend')
            ? { tokenTypes: ['newType'], tokenModifiers: ['newModifier'] }
            : { data: new Uint32Array([0, 0, 5, 0, 1]) };
    assert.equal(await provide(), null);
    const next = registered.get('javascript');
    assert.ok(next && next !== first);
    const tokens = await provide();
    assert.ok(tokens);
    assert.deepEqual(core.decodeSemanticTokens(tokens.data, next), [
        { line: 0, startChar: 0, length: 5, tokenType: 'newType', modifiers: ['newModifier'] },
    ]);
    assert.deepEqual(state.requests, []);
});

test('patches.txt registers pattern bucket and fetches semantic tokens without upstream probe', async (t) => {
    const { state, registered, attach, provide } = host(t, 'plaintext', 40, '/bench/apps/my_app/my_app/patches.txt');
    let upstreamCalls = 0;
    state.command = () => {
        upstreamCalls++;
        return undefined;
    };
    attach();
    await setImmediate();
    const legend = registered.get('**/patches.txt');
    assert.ok(legend);
    const tokens = await provide();
    assert.ok(tokens);
    assert.equal(upstreamCalls, 0);
    assert.deepEqual(state.requests, [1]);
});
