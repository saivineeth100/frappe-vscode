import * as path from 'node:path';
import { fileURLToPath } from 'node:url';

const THIS_DIR = path.dirname(fileURLToPath(import.meta.url));

/** Absolute repository root directory (independent of test file nesting depth). */
export const REPO_ROOT = path.resolve(THIS_DIR, '..', '..', '..');

/** Absolute `typescript/src` directory. */
export const TS_SRC_DIR = path.join(REPO_ROOT, 'typescript', 'src');
