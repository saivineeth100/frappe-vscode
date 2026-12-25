import * as path from 'node:path';

/**
 * Maintenance & Build (F006), Interactive Console (F007), and
 * Smart Cache & Build Nudges (F013) core logic.
 *
 * Security & PoLA invariants:
 * - Recipes produce strictly typed argv arrays; zero raw shell command input.
 * - DB console uses observed `dbType` (`postgres` vs `mariadb`) rather than hardcoding MariaDB.
 * - Save nudges are strictly advisory and dismissible; saving NEVER auto-executes builds or migrations.
 */

export type MaintenanceRecipeRequest =
    | { kind: 'clear-cache'; site: string }
    | { kind: 'clear-website-cache'; site: string }
    | { kind: 'build'; app?: string }
    | { kind: 'watch'; app?: string }
    | { kind: 'migrate'; site: string }
    | { kind: 'reload-doc'; site: string; app: string; module: string; doctype: string }
    | { kind: 'export-fixtures'; site: string; app?: string };

export function buildMaintenanceRecipeArgv(req: MaintenanceRecipeRequest): string[] {
    switch (req.kind) {
        case 'clear-cache':
            return ['--site', req.site.trim(), 'clear-cache'];
        case 'clear-website-cache':
            return ['--site', req.site.trim(), 'clear-website-cache'];
        case 'build':
            return req.app?.trim() ? ['build', '--app', req.app.trim()] : ['build'];
        case 'watch':
            return req.app?.trim() ? ['watch', '--apps', req.app.trim()] : ['watch'];
        case 'migrate':
            return ['--site', req.site.trim(), 'migrate'];
        case 'reload-doc':
            return [
                '--site',
                req.site.trim(),
                'reload-doc',
                req.app.trim(),
                req.module.trim(),
                req.doctype.trim(),
            ];
        case 'export-fixtures':
            return req.app?.trim()
                ? ['--site', req.site.trim(), 'export-fixtures', '--app', req.app.trim()]
                : ['--site', req.site.trim(), 'export-fixtures'];
    }
}

export type ConsoleLaunchRequest =
    | { kind: 'python'; site: string }
    | { kind: 'db'; site: string; dbType?: 'mariadb' | 'postgres' | string };

export function buildConsoleArgv(req: ConsoleLaunchRequest): string[] {
    if (req.kind === 'python') {
        return ['--site', req.site.trim(), 'console'];
    }
    const normalizedDb = (req.dbType ?? 'mariadb').trim().toLowerCase();
    const subcommand = normalizedDb === 'postgres' || normalizedDb === 'postgresql' ? 'postgres' : 'mariadb';
    return ['--site', req.site.trim(), subcommand];
}

export type NudgeRecipe = 'clear-cache' | 'clear-website-cache' | 'migrate' | 'build';

export interface SaveNudgeAdvisory {
    readonly advisoryOnly: true;
    readonly recipe: NudgeRecipe;
    readonly app?: string;
    readonly filePath: string;
    readonly message: string;
}

export function classifySavedFileNudge(
    fsPath: string,
    benchRoot: string,
    options: { ownedWatchActive: boolean },
): SaveNudgeAdvisory | undefined {
    const resolvedBench = path.resolve(benchRoot);
    const resolvedFile = path.resolve(fsPath);
    const rel = path.relative(resolvedBench, resolvedFile).replace(/\\/g, '/');
    if (rel.startsWith('..') || path.isAbsolute(rel)) {
        return undefined;
    }

    const parts = rel.split('/');
    if (parts[0] !== 'apps' || parts.length < 3) {
        return undefined;
    }
    const app = parts[1];
    const lowerRel = rel.toLowerCase();
    const baseName = path.basename(lowerRel);

    if (baseName === 'hooks.py') {
        return {
            advisoryOnly: true,
            recipe: 'clear-cache',
            app,
            filePath: resolvedFile,
            message: `Saved ${app}/hooks.py — consider running Clear Cache to refresh hook definitions.`,
        };
    }

    if (baseName === 'patches.txt') {
        return {
            advisoryOnly: true,
            recipe: 'migrate',
            app,
            filePath: resolvedFile,
            message: `Saved ${app}/patches.txt — consider running Migrate when ready.`,
        };
    }

    if (/\/doctype\/[^/]+\/[^/]+\.json$/.test(lowerRel)) {
        return {
            advisoryOnly: true,
            recipe: 'migrate',
            app,
            filePath: resolvedFile,
            message: `Saved DocType schema in ${app} — consider running Migrate or Reload Doc.`,
        };
    }

    if (/\/public\/.*\.(js|ts|jsx|tsx|vue|css|scss|less)$/.test(lowerRel)) {
        if (options.ownedWatchActive) {
            // Suppress redundant build suggestion only when an extension-owned watch process is active.
            return undefined;
        }
        return {
            advisoryOnly: true,
            recipe: 'build',
            app,
            filePath: resolvedFile,
            message: `Saved frontend asset in ${app} — consider running Bench Build.`,
        };
    }

    if (/\/(www|templates)\/.*\.(html|jinja|md)$/.test(lowerRel)) {
        return {
            advisoryOnly: true,
            recipe: 'clear-website-cache',
            app,
            filePath: resolvedFile,
            message: `Saved website template in ${app} — consider clearing Website Cache.`,
        };
    }

    return undefined;
}

export class SaveNudgeCoalescer {
    private readonly onEmit: (advisory: SaveNudgeAdvisory) => void;
    private readonly debounceMs: number;
    private readonly dismissedKeys = new Set<string>();
    private readonly pending = new Map<string, SaveNudgeAdvisory>();
    private timer: ReturnType<typeof setTimeout> | undefined;
    private disposed = false;

    constructor(onEmit: (advisory: SaveNudgeAdvisory) => void, options: { debounceMs?: number } = {}) {
        this.onEmit = onEmit;
        this.debounceMs = options.debounceMs ?? 1500;
    }

    private keyFor(recipe: NudgeRecipe, app?: string): string {
        return `${recipe}::${app ?? ''}`;
    }

    public dismiss(recipe: NudgeRecipe, app?: string): void {
        this.dismissedKeys.add(this.keyFor(recipe, app));
    }

    public enqueue(advisory: SaveNudgeAdvisory): void {
        if (this.disposed) {
            return;
        }
        const key = this.keyFor(advisory.recipe, advisory.app);
        if (this.dismissedKeys.has(key)) {
            return;
        }
        this.pending.set(key, advisory);
        if (this.timer !== undefined) {
            clearTimeout(this.timer);
        }
        this.timer = setTimeout(() => this.flush(), this.debounceMs);
    }

    public flush(): void {
        if (this.timer !== undefined) {
            clearTimeout(this.timer);
            this.timer = undefined;
        }
        if (this.disposed) {
            return;
        }
        const items = Array.from(this.pending.values());
        this.pending.clear();
        for (const item of items) {
            this.onEmit(item);
        }
    }

    public dispose(): void {
        this.disposed = true;
        if (this.timer !== undefined) {
            clearTimeout(this.timer);
            this.timer = undefined;
        }
        this.pending.clear();
    }
}
