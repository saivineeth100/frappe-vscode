import * as fs from 'node:fs';
import { registerHooks } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as path from 'node:path';

/**
 * Lightweight Node 22 ESM resolve hook so TypeScript source files under
 * `typescript/src/**` can use standard extensionless relative imports
 * (matching `tsc` and `webpack`) when directly executed by `node --test`.
 */
registerHooks({
    resolve(specifier, context, nextResolve) {
        if (
            (specifier.startsWith('./') || specifier.startsWith('../')) &&
            !path.extname(specifier) &&
            context.parentURL?.startsWith('file:')
        ) {
            const parentDir = path.dirname(fileURLToPath(context.parentURL));
            const tsCandidate = path.resolve(parentDir, `${specifier}.ts`);
            if (fs.existsSync(tsCandidate)) {
                return { url: pathToFileURL(tsCandidate).href, shortCircuit: true };
            }
            const indexCandidate = path.resolve(parentDir, specifier, 'index.ts');
            if (fs.existsSync(indexCandidate)) {
                return { url: pathToFileURL(indexCandidate).href, shortCircuit: true };
            }
        }
        return nextResolve(specifier, context);
    },
});
