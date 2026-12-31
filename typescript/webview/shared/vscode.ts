export interface VsCodeWebviewApi<TState = unknown> {
    postMessage(message: unknown): void;
    getState(): TState | undefined;
    setState(state: TState): void;
}

declare function acquireVsCodeApi(): VsCodeWebviewApi<unknown>;

let cachedApi: VsCodeWebviewApi<unknown> | undefined;

export function getVsCodeApi<TState = unknown>(): VsCodeWebviewApi<TState> {
    if (!cachedApi) {
        cachedApi = acquireVsCodeApi();
    }
    return cachedApi as VsCodeWebviewApi<TState>;
}
