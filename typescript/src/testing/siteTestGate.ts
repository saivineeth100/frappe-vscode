import * as fs from 'fs/promises';
import * as path from 'path';

/**
 * Pure helper for checking Frappe's `allow_tests` site config flag.
 *
 * Reads only the `allow_tests` boolean/numeric flag and discards the parsed
 * object immediately so no secrets from `site_config.json` are ever retained.
 */

export const SiteAllowTestsState = {
    Enabled: 'enabled',
    Disabled: 'disabled',
    Unknown: 'unknown',
} as const;
export type SiteAllowTestsState = (typeof SiteAllowTestsState)[keyof typeof SiteAllowTestsState];

const SITE_NAME_SAFE_RE = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

export function isValidSiteName(site: string): boolean {
    if (!site || site.includes('..') || site.includes('/') || site.includes('\\')) {
        return false;
    }
    return SITE_NAME_SAFE_RE.test(site);
}

function parseAllowTestsValue(rawJson: string | undefined): boolean | undefined {
    if (!rawJson) {
        return undefined;
    }
    try {
        const parsed: unknown = JSON.parse(rawJson);
        if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
            return undefined;
        }
        const record = parsed as Record<string, unknown>;
        if (!('allow_tests' in record)) {
            return undefined;
        }
        const val = record.allow_tests;
        if (typeof val === 'boolean') {
            return val;
        }
        if (typeof val === 'number') {
            return val !== 0;
        }
        return false;
    } catch {
        return undefined;
    }
}

export function readAllowTestsConfig(
    siteConfigJson?: string,
    commonSiteConfigJson?: string,
): SiteAllowTestsState {
    const siteVal = parseAllowTestsValue(siteConfigJson);
    if (siteVal !== undefined) {
        return siteVal ? SiteAllowTestsState.Enabled : SiteAllowTestsState.Disabled;
    }
    const commonVal = parseAllowTestsValue(commonSiteConfigJson);
    if (commonVal !== undefined) {
        return commonVal ? SiteAllowTestsState.Enabled : SiteAllowTestsState.Disabled;
    }

    const hadValidJson = isValidJsonObject(siteConfigJson) || isValidJsonObject(commonSiteConfigJson);
    return hadValidJson ? SiteAllowTestsState.Disabled : SiteAllowTestsState.Unknown;
}

function isValidJsonObject(rawJson: string | undefined): boolean {
    if (!rawJson) {
        return false;
    }
    try {
        const parsed: unknown = JSON.parse(rawJson);
        return Boolean(parsed && typeof parsed === 'object' && !Array.isArray(parsed));
    } catch {
        return false;
    }
}

async function safeReadText(filePath: string): Promise<string | undefined> {
    try {
        return await fs.readFile(filePath, 'utf8');
    } catch {
        return undefined;
    }
}

export async function checkSiteAllowTests(benchRoot: string, site: string): Promise<SiteAllowTestsState> {
    if (!benchRoot || !isValidSiteName(site)) {
        return SiteAllowTestsState.Unknown;
    }
    const sitesDir = path.resolve(benchRoot, 'sites');
    const siteConfigPath = path.resolve(sitesDir, site, 'site_config.json');
    if (!siteConfigPath.startsWith(`${sitesDir}${path.sep}`)) {
        return SiteAllowTestsState.Unknown;
    }
    const commonConfigPath = path.resolve(sitesDir, 'common_site_config.json');

    const [siteRaw, commonRaw] = await Promise.all([safeReadText(siteConfigPath), safeReadText(commonConfigPath)]);
    return readAllowTestsConfig(siteRaw, commonRaw);
}
