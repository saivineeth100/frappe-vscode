export type PatchSyncPhase = 'post_model_sync' | 'pre_model_sync';

export function sanitizePatchName(raw: string): string {
    return raw
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9_]+/g, '_')
        .replace(/^_+|_+$/g, '');
}

export function insertPatchIntoPatchesTxt(
    existingText: string,
    dottedPatch: string,
    phase: PatchSyncPhase = 'post_model_sync',
): { updated: string; alreadyPresent: boolean } {
    const lines = existingText.split(/\r?\n/);
    for (const raw of lines) {
        const clean = raw.split('#', 1)[0].trim();
        if (clean === dottedPatch || clean === `execute:${dottedPatch}`) {
            return { updated: existingText, alreadyPresent: true };
        }
    }

    const sectionHeader = `[${phase}]`;
    const trimmed = existingText.trim();
    if (!trimmed) {
        return {
            updated: `[pre_model_sync]\n\n[post_model_sync]\n${phase === 'post_model_sync' ? dottedPatch + '\n' : ''}`
                .replace('[pre_model_sync]\n\n', phase === 'pre_model_sync' ? `[pre_model_sync]\n${dottedPatch}\n\n` : '[pre_model_sync]\n\n'),
            alreadyPresent: false,
        };
    }

    const headerIdx = lines.findIndex((ln) => ln.trim() === sectionHeader);
    if (headerIdx !== -1) {
        let insertIdx = headerIdx + 1;
        while (insertIdx < lines.length) {
            const cur = lines[insertIdx].trim();
            if (cur.startsWith('[') && cur.endsWith(']')) {
                break;
            }
            insertIdx += 1;
        }
        while (insertIdx > headerIdx + 1 && lines[insertIdx - 1].trim() === '') {
            insertIdx -= 1;
        }
        lines.splice(insertIdx, 0, dottedPatch);
        const joined = lines.join('\n').replace(/\n*$/, '\n');
        return { updated: joined, alreadyPresent: false };
    }

    const suffix = existingText.endsWith('\n') ? '' : '\n';
    return {
        updated: `${existingText}${suffix}\n${sectionHeader}\n${dottedPatch}\n`,
        alreadyPresent: false,
    };
}

export function buildPatchStub(dottedPatch: string, description: string): string {
    return [
        `"""Patch: ${dottedPatch}${description ? ` — ${description}` : ''}."""`,
        '',
        'import frappe',
        '',
        '',
        'def execute():',
        '\t# Ensure idempotency so re-running `bench migrate` is safe',
        '\tpass',
        '',
    ].join('\n');
}

export function buildWhitelistedApiStub(fnName: string, allowGuest: boolean): string {
    const guestArg = allowGuest ? 'allow_guest=True' : '';
    const permLine = allowGuest
        ? '\t# Guest-accessible endpoint: validate all inputs strictly'
        : '\tfrappe.has_permission("ToDo", ptype="read", throw=True)';
    return [
        `@frappe.whitelist(${guestArg})`,
        `def ${fnName}(name: str) -> dict:`,
        '\t"""Whitelisted API endpoint."""',
        permLine,
        '\treturn {"ok": True, "name": name}',
        '',
    ].join('\n');
}

export function buildEnqueueStub(methodPath: string): string {
    return [
        'frappe.enqueue(',
        `\t"${methodPath}",`,
        '\tqueue="short",',
        '\ttimeout=300,',
        '\tenqueue_after_commit=True,',
        ')',
        '',
    ].join('\n');
}

export function buildFixturesSnippet(
    doctypes: readonly string[],
    moduleFilter?: string,
): string {
    const entries: string[] = [];
    if (moduleFilter) {
        entries.push(
            `\t{"dt": "Custom Field", "filters": [["module", "in", [${JSON.stringify(moduleFilter)}]]]}`,
        );
        entries.push(
            `\t{"dt": "Property Setter", "filters": [["module", "in", [${JSON.stringify(moduleFilter)}]]]}`,
        );
    }
    for (const dt of doctypes) {
        if (dt === 'Custom Field' || dt === 'Property Setter') {
            if (!moduleFilter) {
                entries.push(`\t{"dt": ${JSON.stringify(dt)}, "filters": [["module", "in", ["Custom"]]]}`);
            }
            continue;
        }
        entries.push(`\t{"dt": ${JSON.stringify(dt)}, "filters": [["name", "in", []]]}`);
    }
    if (entries.length === 0) {
        entries.push('\t{"dt": "Custom Field", "filters": [["module", "in", ["Custom"]]]}');
    }
    return `fixtures = [\n${entries.join(',\n')},\n]\n`;
}
