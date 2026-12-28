/**
 * Pure normalized search & filter helpers for the Bench Dashboard Commands tab.
 * Zero VS Code or React dependencies so it runs directly under `node --test`.
 */

import type { DashboardCommandOrigin, DashboardCommandRow } from './state';

export type CommandOriginFilter = 'all' | DashboardCommandOrigin;

/**
 * Strip hyphens, underscores, spaces, slashes, dots, and case so queries like
 * `"addsys"`, `"add system"`, `"add_system_manager"`, and `"add-system-manager"`
 * all match consistently.
 */
export function normalizeCommandSearchText(value: string): string {
    return value.toLowerCase().replace(/[\s\-_/.:]+/g, '');
}

export function matchesCommandFilter(
    cmd: DashboardCommandRow,
    options: {
        readonly query: string;
        readonly origin: CommandOriginFilter;
        readonly app: string;
        readonly exportedOnly: boolean;
    },
): boolean {
    if (options.origin !== 'all' && cmd.origin !== options.origin) {
        return false;
    }
    if (options.app && options.app !== 'all' && cmd.app !== options.app) {
        return false;
    }
    if (options.exportedOnly && !cmd.isExported) {
        return false;
    }
    const normQuery = normalizeCommandSearchText(options.query);
    if (!normQuery) {
        return true;
    }
    const normName = normalizeCommandSearchText(cmd.name);
    const normPath = normalizeCommandSearchText(cmd.commandPath);
    const normApp = normalizeCommandSearchText(cmd.app);
    const normHelp = normalizeCommandSearchText(cmd.help ?? '');
    return (
        normName.includes(normQuery) ||
        normPath.includes(normQuery) ||
        normApp.includes(normQuery) ||
        normHelp.includes(normQuery)
    );
}
