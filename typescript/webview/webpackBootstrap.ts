/**
 * Must be imported FIRST by `typescript/webview/index.tsx` before any dynamic
 * `import()` calls so webpack resolves lazy view chunks from the VS Code
 * webview asset base and stamps every injected `<script>` tag with the active
 * strict CSP nonce (read from `document.currentScript.nonce`, never duplicated
 * into DOM attributes).
 */

/* eslint-disable @typescript-eslint/naming-convention */
declare let __webpack_public_path__: string;
declare let __webpack_nonce__: string;
/* eslint-enable @typescript-eslint/naming-convention */

const rootEl = document.getElementById('root');
const assetBase = rootEl?.dataset.assetBase;
if (assetBase) {
    __webpack_public_path__ = assetBase.endsWith('/') ? assetBase : `${assetBase}/`;
}

const currentScript = document.currentScript as HTMLScriptElement | null;
if (currentScript?.nonce) {
    __webpack_nonce__ = currentScript.nonce;
}
