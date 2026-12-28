import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import {
    formatRenameImpactMarkdown,
    formatStaticSqlPreviewMarkdown,
    type RenameImpactDto,
    type SqlPreviewDto,
} from '../../src/commands/scaffold_core.ts';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');

test('formatStaticSqlPreviewMarkdown renders static SQL, redacted params, and unsupported states (F068)', () => {
    const okDto: SqlPreviewDto = {
        status: 'ok',
        dialect: 'mariadb',
        source_kind: 'get_all',
        sql: 'SELECT `name`\nFROM `tabSales Invoice`\nWHERE `api_secret` = %s',
        params: [{ index: 1, field_name: 'api_secret', value: '<redacted>', redacted: true }],
    };
    const md = formatStaticSqlPreviewMarkdown(okDto);
    assert.match(md, /Read-only static AST compilation/);
    assert.match(md, /`tabSales Invoice`/);
    assert.match(md, /<redacted>/);

    const unsupportedDto: SqlPreviewDto = {
        status: 'unsupported',
        dialect: 'mariadb',
        params: [],
        reason: 'Dynamic filters expression.',
    };
    const unsupportedMd = formatStaticSqlPreviewMarkdown(unsupportedDto);
    assert.match(unsupportedMd, /\*\*Unsupported:\*\* Dynamic filters expression\./);
});

test('formatRenameImpactMarkdown partitions proven, uncertain, generated .d.ts, and migration notes (F076)', () => {
    const dto: RenameImpactDto = {
        target_kind: 'field',
        owner_doctype: 'Sales Order',
        fieldname: 'status',
        proposed_name: 'order_status',
        read_only: true,
        valid_proposed_name: true,
        proven_usages: [{ file_path: '/bench/apps/demo/sales_order.json', line: 12, col: 4, provenance: 'proven' }],
        uncertain_candidates: [],
        generated_artifacts: ['/bench/apps/demo/types/sales_order.d.ts'],
        migration_notes: ['Requires frappe.model.rename_field patch.'],
        coverage_complete: true,
    };
    const md = formatRenameImpactMarkdown(dto);
    assert.match(md, /Frappe: Preview Rename Impact \(Read-Only\)/);
    assert.match(md, /Mutates workspace:\*\* No/);
    assert.match(md, /Sales Order\.status` → `order_status`/);
    assert.match(md, /Proven Usages \(1\)/);
    assert.match(md, /Generated Artifacts \(\.d\.ts\) \(1\)/);
    assert.match(md, /sales_order\.d\.ts/);

    const invalid = formatRenameImpactMarkdown({
        ...dto,
        valid_proposed_name: false,
        validation_error: 'Must be snake_case.',
    });
    assert.match(invalid, /Invalid proposed name:\*\* Must be snake_case\./);
});

test('Plan 08 commands and native WorkspaceEdit confirmation guards are wired in package.json and registerEditorFeature', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'package.json'), 'utf8'));
    const commands = pkg.contributes.commands as Array<{ command: string; title: string; category?: string }>;
    const byId = new Map(commands.map((c) => [c.command, c]));

    assert.equal(byId.get('frappe-vscode.previewRenameImpact')?.title, 'Extension: Preview Rename Impact (Read-Only)');
    assert.equal(byId.get('frappe-vscode.previewStaticSql')?.title, 'Extension: Preview Static SQL (Read-Only)');
    assert.equal(byId.get('frappe-vscode.newScheduledJob')?.title, 'Scaffold: New Scheduled Job');
    assert.equal(
        byId.get('frappe-vscode.generateTypeScriptInterface')?.title,
        'Scaffold: Generate TypeScript Interface (.d.ts)',
    );

    const editorFeatureSrc = fs.readFileSync(
        path.join(REPO_ROOT, 'typescript/src/features/registerEditorFeature.ts'),
        'utf8',
    );
    assert.match(editorFeatureSrc, /needsConfirmation:/);
    assert.match(editorFeatureSrc, /frappe\/sqlPreview/);
    assert.match(editorFeatureSrc, /frappe\/renameImpact/);
    assert.match(editorFeatureSrc, /frappe\/scaffolds\/prepare/);
});
