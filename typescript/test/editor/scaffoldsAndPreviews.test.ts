import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import {
    buildFixturesSnippet,
    formatRenameImpactMarkdown,
    formatStaticSqlPreviewMarkdown,
    insertPatchIntoPatchesTxt,
    sanitizePatchName,
    type RenameImpactDto,
    type SqlPreviewDto,
} from '../../src/commands/scaffold_core.ts';
import { REPO_ROOT } from '../_helpers/paths.ts';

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

test('insertPatchIntoPatchesTxt handles sectioned, empty, and duplicate patches cleanly', () => {
    assert.equal(sanitizePatchName('Fix Customer-Tier!'), 'fix_customer_tier');

    const emptyRes = insertPatchIntoPatchesTxt('', 'my_app.patches.v1_0.fix_tier', 'post_model_sync');
    assert.equal(emptyRes.alreadyPresent, false);
    assert.ok(emptyRes.updated.includes('[post_model_sync]\nmy_app.patches.v1_0.fix_tier'));

    const dupRes = insertPatchIntoPatchesTxt(emptyRes.updated, 'my_app.patches.v1_0.fix_tier', 'post_model_sync');
    assert.equal(dupRes.alreadyPresent, true);

    const preRes = insertPatchIntoPatchesTxt(emptyRes.updated, 'my_app.patches.v1_0.pre_step', 'pre_model_sync');
    assert.ok(preRes.updated.includes('[pre_model_sync]\nmy_app.patches.v1_0.pre_step'));

    const fixSnippet = buildFixturesSnippet(['Sales Invoice', 'Custom Field'], 'Customizations');
    assert.ok(fixSnippet.includes('"dt": "Custom Field"'));
    assert.ok(fixSnippet.includes('"dt": "Sales Invoice"'));
});

test('editor preview and scaffold commands and native WorkspaceEdit confirmation guards are wired', () => {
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
