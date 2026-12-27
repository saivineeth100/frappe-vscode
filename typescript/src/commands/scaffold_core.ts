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
            updated:
                `[pre_model_sync]\n\n[post_model_sync]\n${phase === 'post_model_sync' ? dottedPatch + '\n' : ''}`.replace(
                    '[pre_model_sync]\n\n',
                    phase === 'pre_model_sync' ? `[pre_model_sync]\n${dottedPatch}\n\n` : '[pre_model_sync]\n\n',
                ),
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

export function buildFixturesSnippet(doctypes: readonly string[], moduleFilter?: string): string {
    const entries: string[] = [];
    if (moduleFilter) {
        entries.push(`\t{"dt": "Custom Field", "filters": [["module", "in", [${JSON.stringify(moduleFilter)}]]]}`);
        entries.push(`\t{"dt": "Property Setter", "filters": [["module", "in", [${JSON.stringify(moduleFilter)}]]]}`);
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

export interface ScaffoldFileOpDto {
    op_kind: 'create' | 'edit';
    file_path: string;
    uri: string;
    new_text: string;
    description: string;
}

export interface ScaffoldPlanDto {
    kind: string;
    ok: boolean;
    needs_confirmation: boolean;
    summary: string;
    operations: ScaffoldFileOpDto[];
    preview_text?: string | null;
    clipboard_text?: string | null;
    error?: string | null;
    change_annotation?: {
        label: string;
        needsConfirmation: boolean;
    };
}

export interface SqlPreviewDto {
    status: 'ok' | 'unsupported';
    dialect: string;
    sql?: string | null;
    params: Array<{ index: number; field_name?: string | null; value: unknown; redacted: boolean }>;
    reason?: string | null;
    source_kind?: string | null;
}

export interface RenameImpactDto {
    target_kind: 'doctype' | 'field';
    owner_doctype: string;
    fieldname?: string | null;
    proposed_name: string;
    read_only: boolean;
    valid_proposed_name: boolean;
    validation_error?: string | null;
    proven_usages: Array<{ file_path: string; line: number; col: number; provenance: string }>;
    uncertain_candidates: Array<{ file_path: string; line: number; col: number; provenance: string }>;
    generated_artifacts: string[];
    migration_notes: string[];
    coverage_complete: boolean;
}

export function formatFileMarkdownLink(filePath: string, line?: number): string {
    const posix = filePath.replace(/\\/g, '/');
    const basename = posix.split('/').pop() || posix;
    const prefix = posix.startsWith('/') ? 'file://' : 'file:///';
    const encodedPath = encodeURI(posix).replace(/#/g, '%23');
    const suffix = typeof line === 'number' && line > 0 ? `#L${line}` : '';
    const label = typeof line === 'number' && line > 0 ? `${basename}:${line}` : basename;
    return `[${label}](${prefix}${encodedPath}${suffix})`;
}

export function formatStaticSqlPreviewMarkdown(dto: SqlPreviewDto): string {
    if (dto.status !== 'ok' || !dto.sql) {
        return [
            `# Static SQL Preview (${dto.dialect})`,
            '',
            `- **Dialect:** \`${dto.dialect}\``,
            `- **Coverage:** Unsupported (static AST only — no live database query executed)`,
            '',
            `> **Unsupported:** ${dto.reason ?? 'Dynamic or non-literal query expression.'}`,
            '',
        ].join('\n');
    }
    const paramLines =
        dto.params.length > 0
            ? dto.params
                  .map(
                      (p) =>
                          `- \`$${p.index}\`${p.field_name ? ` (\`${p.field_name}\`)` : ''}: \`${
                              p.redacted ? '<redacted>' : JSON.stringify(p.value)
                          }\``,
                  )
                  .join('\n')
            : '- *(none)*';
    return [
        `# Static SQL Preview (${dto.dialect}${dto.source_kind ? ` · ${dto.source_kind}` : ''})`,
        '',
        `- **Dialect:** \`${dto.dialect}\``,
        `- **Coverage:** Read-only static AST compilation — no live site or database query executed.`,
        '',
        '```sql',
        dto.sql,
        '```',
        '',
        '## Bound Parameters',
        paramLines,
        '',
    ].join('\n');
}

export function formatRenameImpactMarkdown(dto: RenameImpactDto): string {
    const targetLabel =
        dto.target_kind === 'field' && dto.fieldname ? `${dto.owner_doctype}.${dto.fieldname}` : dto.owner_doctype;
    if (!dto.valid_proposed_name) {
        return `# Rename Impact Preview (Read-Only)\n\n> **Invalid proposed name:** ${dto.validation_error ?? 'Invalid identifier.'}\n`;
    }
    const proven =
        dto.proven_usages.length > 0
            ? dto.proven_usages
                  .map((u) => `- ${formatFileMarkdownLink(u.file_path, u.line)} (\`${u.provenance}\`)`)
                  .join('\n')
            : '- *(none found)*';
    const uncertain =
        dto.uncertain_candidates.length > 0
            ? dto.uncertain_candidates
                  .map((u) => `- ${formatFileMarkdownLink(u.file_path, u.line)} (\`${u.provenance}\`)`)
                  .join('\n')
            : '- *(none)*';
    const generated =
        dto.generated_artifacts.length > 0
            ? dto.generated_artifacts.map((g) => `- ${formatFileMarkdownLink(g)}`).join('\n')
            : '- *(none)*';
    const notes = dto.migration_notes.map((n) => `- ${n}`).join('\n');
    return [
        `# Frappe: Preview Rename Impact (Read-Only)`,
        '',
        `- **Target:** \`${targetLabel}\` → \`${dto.proposed_name}\``,
        `- **Coverage:** ${dto.coverage_complete ? 'Complete' : 'Partial'}`,
        `- **Mutates workspace:** No (read-only preview)`,
        '',
        `## Proven Usages (${dto.proven_usages.length})`,
        proven,
        '',
        `## Uncertain / Dynamic Candidates (${dto.uncertain_candidates.length})`,
        uncertain,
        '',
        `## Generated Artifacts (.d.ts) (${dto.generated_artifacts.length})`,
        generated,
        '',
        '## Migration Notes',
        notes,
        '',
    ].join('\n');
}
