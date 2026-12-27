import * as fs from 'node:fs';
import { registerHooks } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as path from 'node:path';
import ts from 'typescript';

/**
 * Lightweight Node 22 ESM resolve + TSX load hook so TypeScript and React TSX
 * source files under `typescript/src/**` and `typescript/webview/**` can use
 * standard extensionless relative imports (matching `tsc` and `webpack`) when
 * directly executed by `node --test`.
 */
registerHooks({
    resolve(specifier, context, nextResolve) {
        if (
            (specifier.startsWith('./') || specifier.startsWith('../')) &&
            !path.extname(specifier) &&
            context.parentURL?.startsWith('file:')
        ) {
            const parentDir = path.dirname(fileURLToPath(context.parentURL));
            for (const ext of ['.ts', '.tsx']) {
                const candidate = path.resolve(parentDir, `${specifier}${ext}`);
                if (fs.existsSync(candidate)) {
                    return { url: pathToFileURL(candidate).href, shortCircuit: true };
                }
            }
            for (const ext of ['.ts', '.tsx']) {
                const indexCandidate = path.resolve(parentDir, specifier, `index${ext}`);
                if (fs.existsSync(indexCandidate)) {
                    return { url: pathToFileURL(indexCandidate).href, shortCircuit: true };
                }
            }
        }
        return nextResolve(specifier, context);
    },
    load(url, context, nextLoad) {
        if (url.startsWith('file:') && url.endsWith('.tsx')) {
            const filePath = fileURLToPath(url);
            const raw = fs.readFileSync(filePath, 'utf8');
            const transpiled = ts.transpileModule(raw, {
                fileName: filePath,
                compilerOptions: {
                    module: ts.ModuleKind.ESNext,
                    target: ts.ScriptTarget.ES2022,
                    jsx: ts.JsxEmit.ReactJSX,
                    esModuleInterop: true,
                },
            });
            return {
                format: 'module',
                source: transpiled.outputText,
                shortCircuit: true,
            };
        }
        return nextLoad(url, context);
    },
});
