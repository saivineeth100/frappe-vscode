/**
 * Diagnostics settings snapshot reader (C17).
 *
 * Strictly extracts only the 5 allowed Frappe diagnostic settings
 * (`enabled`, `rules`, `suppressions`, `apps`, `sites`) so the host never
 * leaks unrelated editor configuration to the language server.
 */

export interface DiagnosticSettingsSnapshot {
    enabled: boolean;
    rules: Record<string, unknown>;
    suppressions: unknown[];
    apps: Record<string, unknown>;
    sites: Record<string, unknown>;
}

export interface ConfigurationReader {
    get<T>(section: string, defaultValue: T): T;
}

export function readDiagnosticSettings(config: ConfigurationReader): DiagnosticSettingsSnapshot {
    const enabled = config.get<boolean>('diagnostics.enabled', true);
    const rules = config.get<Record<string, unknown>>('diagnostics.rules', {});
    const suppressions = config.get<unknown[]>('diagnostics.suppressions', []);
    const apps = config.get<Record<string, unknown>>('diagnostics.apps', {});
    const sites = config.get<Record<string, unknown>>('diagnostics.sites', {});

    return {
        enabled: typeof enabled === 'boolean' ? enabled : true,
        rules: isPlainObject(rules) ? rules : {},
        suppressions: Array.isArray(suppressions) ? suppressions : [],
        apps: isPlainObject(apps) ? apps : {},
        sites: isPlainObject(sites) ? sites : {},
    };
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}
