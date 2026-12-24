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

export interface DiagnosticSettingsIssue {
    key: string;
    expected: string;
    received: string;
    message: string;
}

export interface DiagnosticSettingsResult {
    snapshot: DiagnosticSettingsSnapshot;
    issues: DiagnosticSettingsIssue[];
}

export interface ConfigurationReader {
    get<T>(section: string, defaultValue: T): T;
}

function describeType(value: unknown): string {
    if (value === null) {
        return 'null';
    }
    if (Array.isArray(value)) {
        return 'array';
    }
    return typeof value;
}

export function readDiagnosticSettings(config: ConfigurationReader): DiagnosticSettingsResult {
    const rawEnabled: unknown = config.get<unknown>('diagnostics.enabled', true);
    const rawRules: unknown = config.get<unknown>('diagnostics.rules', {});
    const rawSuppressions: unknown = config.get<unknown>('diagnostics.suppressions', []);
    const rawApps: unknown = config.get<unknown>('diagnostics.apps', {});
    const rawSites: unknown = config.get<unknown>('diagnostics.sites', {});

    const issues: DiagnosticSettingsIssue[] = [];

    let enabled = true;
    if (typeof rawEnabled === 'boolean') {
        enabled = rawEnabled;
    } else {
        const received = describeType(rawEnabled);
        issues.push({
            key: 'diagnostics.enabled',
            expected: 'boolean',
            received,
            message: `frappe-vscode.diagnostics.enabled must be a boolean (got ${received}); defaulting to true.`,
        });
    }

    let rules: Record<string, unknown> = {};
    if (isPlainObject(rawRules)) {
        rules = rawRules;
    } else {
        const received = describeType(rawRules);
        issues.push({
            key: 'diagnostics.rules',
            expected: 'object',
            received,
            message: `frappe-vscode.diagnostics.rules must be a JSON object (got ${received}); defaulting to {}.`,
        });
    }

    let suppressions: unknown[] = [];
    if (Array.isArray(rawSuppressions)) {
        suppressions = rawSuppressions;
    } else {
        const received = describeType(rawSuppressions);
        issues.push({
            key: 'diagnostics.suppressions',
            expected: 'array',
            received,
            message: `frappe-vscode.diagnostics.suppressions must be an array (got ${received}); defaulting to [].`,
        });
    }

    let apps: Record<string, unknown> = {};
    if (isPlainObject(rawApps)) {
        apps = rawApps;
    } else {
        const received = describeType(rawApps);
        issues.push({
            key: 'diagnostics.apps',
            expected: 'object',
            received,
            message: `frappe-vscode.diagnostics.apps must be a JSON object (got ${received}); defaulting to {}.`,
        });
    }

    let sites: Record<string, unknown> = {};
    if (isPlainObject(rawSites)) {
        sites = rawSites;
    } else {
        const received = describeType(rawSites);
        issues.push({
            key: 'diagnostics.sites',
            expected: 'object',
            received,
            message: `frappe-vscode.diagnostics.sites must be a JSON object (got ${received}); defaulting to {}.`,
        });
    }

    return {
        snapshot: { enabled, rules, suppressions, apps, sites },
        issues,
    };
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}
