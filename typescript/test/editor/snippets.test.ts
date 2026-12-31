import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const PY_SNIPPETS_PATH = path.join(REPO_ROOT, 'snippets', 'frappe-python.json');
const JS_SNIPPETS_PATH = path.join(REPO_ROOT, 'snippets', 'frappe-javascript.json');
const JSON_SNIPPETS_PATH = path.join(REPO_ROOT, 'snippets', 'frappe-json.json');
const PKG_PATH = path.join(REPO_ROOT, 'package.json');

interface SnippetEntry {
    prefix: string | string[];
    body: string[];
    description: string;
}

function loadSnippets(filePath: string): Record<string, SnippetEntry> {
    assert.ok(fs.existsSync(filePath), `Snippet file missing: ${filePath}`);
    const parsed = JSON.parse(fs.readFileSync(filePath, 'utf8')) as Record<string, SnippetEntry>;
    assert.equal(typeof parsed, 'object');
    return parsed;
}

function collectByPrefix(snippets: Record<string, SnippetEntry>): Map<string, SnippetEntry> {
    const byPrefix = new Map<string, SnippetEntry>();
    for (const [name, entry] of Object.entries(snippets)) {
        assert.ok(Array.isArray(entry.body) && entry.body.length > 0, `${name} must have non-empty body`);
        assert.ok(
            typeof entry.description === 'string' && entry.description.length > 0,
            `${name} must have description`,
        );
        assert.doesNotMatch(entry.description, /\(F\d{3}\)/, `${name} description must not expose internal spec IDs`);
        const prefixes = Array.isArray(entry.prefix) ? entry.prefix : [entry.prefix];
        for (const p of prefixes) {
            assert.ok(typeof p === 'string' && p.length > 0, `${name} has invalid prefix`);
            assert.ok(!byPrefix.has(p), `Duplicate snippet prefix found: ${p}`);
            byPrefix.set(p, entry);
        }
    }
    return byPrefix;
}

test('package.json contributes native Python, JavaScript, and JSON snippets', () => {
    const pkg = JSON.parse(fs.readFileSync(PKG_PATH, 'utf8'));
    const contributed = pkg?.contributes?.snippets as Array<{ language: string; path: string }> | undefined;
    assert.ok(Array.isArray(contributed), 'contributes.snippets must be defined in package.json');
    assert.ok(
        contributed.some((s) => s.language === 'python' && s.path === './snippets/frappe-python.json'),
        'Python snippet contribution missing',
    );
    assert.ok(
        contributed.some((s) => s.language === 'javascript' && s.path === './snippets/frappe-javascript.json'),
        'JavaScript snippet contribution missing',
    );
    assert.ok(
        contributed.some((s) => s.language === 'javascriptreact' && s.path === './snippets/frappe-javascript.json'),
        'JavaScript React snippet contribution missing',
    );
    assert.ok(
        contributed.some((s) => s.language === 'json' && s.path === './snippets/frappe-json.json'),
        'JSON snippet contribution missing',
    );
});

test('JavaScript snippets have unique clean prefixes, safe callbacks, async notes, and __() buttons', () => {
    const js = loadSnippets(JS_SNIPPETS_PATH);
    const byPrefix = collectByPrefix(js);
    assert.equal(byPrefix.size, 8, 'Expected curated set of 8 JavaScript snippets');

    const allBodies = Object.values(js)
        .map((e) => e.body.join('\n'))
        .join('\n');
    assert.match(allBodies, /frappe\.ui\.form\.on\(/);
    assert.match(allBodies, /frappe\.call\(/);
    assert.match(allBodies, /frappe\.xcall\(/);
    assert.match(allBodies, /frm\.call\(/);
    assert.match(allBodies, /frappe\.db\.get_value\(/);
    assert.match(allBodies, /frappe\.db\.get_list\(/);
    assert.match(allBodies, /limit:/);
    assert.match(allBodies, /frm\.add_custom_button\(__\(/);

    // Callback checks must not drop valid falsy returns (0, false, "")
    for (const prefix of ['fcall', 'ffrmcall']) {
        const entry = byPrefix.get(prefix);
        assert.ok(entry, `${prefix} missing`);
        assert.match(entry.body.join('\n'), /r\.message !== undefined/);
    }

    // Top-level await snippets must warn that an async function scope is required
    for (const prefix of ['fxcall', 'fdbget', 'fdblist']) {
        const entry = byPrefix.get(prefix);
        assert.ok(entry, `${prefix} missing`);
        assert.match(entry.description, /async/i, `${prefix} description should note async scope requirement`);
    }
});

test('Python snippets cover curated DX set with safe defaults and split hooks', () => {
    const py = loadSnippets(PY_SNIPPETS_PATH);
    const byPrefix = collectByPrefix(py);
    assert.equal(byPrefix.size, 25, 'Expected curated set of 25 Python snippets');

    const allBodies = Object.values(py)
        .map((e) => e.body.join('\n'))
        .join('\n');

    // Authenticated default with record-level doc= check; explicit guest variant
    const wlDefault = byPrefix.get('fwhitelist');
    assert.ok(wlDefault, 'fwhitelist snippet required');
    const wlBody = wlDefault.body.join('\n');
    assert.ok(!wlBody.includes('allow_guest=True'), 'Default whitelist snippet must be authenticated');
    assert.match(wlBody, /doc=\$\{2:name\}/, 'Default whitelist snippet should demonstrate record-level doc= check');
    assert.match(allBodies, /@frappe\.whitelist\(allow_guest=True\)/);

    // ORM & Query Builder (PyPika default fqb + get_query helper fqbquery)
    assert.match(allBodies, /frappe\.get_list\(/);
    assert.match(allBodies, /frappe\.get_all\(/);
    const qbDefault = byPrefix.get('fqb');
    assert.ok(qbDefault, 'fqb snippet required');
    assert.match(qbDefault.body.join('\n'), /frappe\.qb\.DocType\(/);
    assert.match(qbDefault.body.join('\n'), /frappe\.qb\.from_\(/);
    const qbQuery = byPrefix.get('fqbquery');
    assert.ok(qbQuery, 'fqbquery snippet required');
    assert.match(qbQuery.body.join('\n'), /frappe\.qb\.get_query\(/);

    // Parameterized SQL only (no f-string interpolation)
    const sqlEntry = byPrefix.get('fdbsql');
    assert.ok(sqlEntry, 'fdbsql snippet required');
    const sqlBody = sqlEntry.body.join('\n');
    assert.match(sqlBody, /%s/);
    assert.doesNotMatch(sqlBody, /f["']/);

    // Database & document snippets
    assert.match(allBodies, /frappe\.db\.get_value\(/);
    assert.match(allBodies, /frappe\.db\.set_value\(/);
    assert.match(allBodies, /frappe\.db\.set_single_value\(/);
    assert.match(allBodies, /frappe\.get_doc\(/);
    assert.match(allBodies, /frappe\.new_doc\(/);

    // Controller, lifecycle, background job, report, mapped doc, test snippets
    assert.match(byPrefix.get('fdocclass')?.body.join('\n') ?? '', /TYPE_CHECKING/);
    assert.match(byPrefix.get('fdocclass')?.body.join('\n') ?? '', /from frappe\.types import DF/);
    const codeOnly = (entry?: SnippetEntry): string =>
        (entry?.body ?? []).filter((line) => !line.trimStart().startsWith('#')).join('\n');
    const submitBody = codeOnly(byPrefix.get('fsubmithooks'));
    assert.match(submitBody, /def on_submit\(self\):/);
    assert.match(submitBody, /def on_cancel\(self\):/);
    assert.doesNotMatch(submitBody, /frappe\.db\.commit\(/);
    assert.doesNotMatch(codeOnly(byPrefix.get('fdocclass')), /frappe\.db\.commit\(/);
    assert.match(byPrefix.get('fenqueue')?.body.join('\n') ?? '', /enqueue_after_commit=True/);
    assert.match(byPrefix.get('freport')?.body.join('\n') ?? '', /def execute\(filters=None\):/);
    assert.match(byPrefix.get('fmappeddoc')?.body.join('\n') ?? '', /get_mapped_doc\(/);
    assert.match(byPrefix.get('ftest')?.body.join('\n') ?? '', /IntegrationTestCase/);

    // Split hooks: scheduler vs cron, and override_method / override_class / extend_class
    assert.ok(byPrefix.has('fdocevents'));
    assert.doesNotMatch(byPrefix.get('fscheduler')?.body.join('\n') ?? '', /"cron":/);
    assert.match(byPrefix.get('fcron')?.body.join('\n') ?? '', /"cron":\s*\{/);
    assert.ok(!byPrefix.has('foverride'), 'Combined foverride must be split into focused prefixes');
    assert.match(byPrefix.get('foverride_method')?.body.join('\n') ?? '', /override_whitelisted_methods\s*=/);
    assert.match(byPrefix.get('foverride_class')?.body.join('\n') ?? '', /override_doctype_class\s*=/);
    const extEntry = byPrefix.get('fextend_class');
    assert.ok(extEntry, 'fextend_class snippet required');
    assert.match(extEntry.body.join('\n'), /extend_doctype_class\s*=/);
    assert.match(extEntry.description, /v16\+/i);
    assert.match(allBodies, /fixtures\s*=/);
});

test('JSON snippets provide curated 5 prefixes for DocField, depends_on, DocPerm, Report, and DocType', () => {
    const jsonSnippets = loadSnippets(JSON_SNIPPETS_PATH);
    const byPrefix = collectByPrefix(jsonSnippets);
    assert.equal(byPrefix.size, 5, 'Expected curated set of 5 JSON snippets');

    const fieldBody = byPrefix.get('ffield')?.body.join('\n') ?? '';
    assert.match(fieldBody, /"fieldname":/);
    assert.match(fieldBody, /"fieldtype": "\$\{\d+\|[^|]+\|\}"/);
    assert.match(fieldBody, /Currency/);
    assert.match(fieldBody, /Link/);

    const dependsBody = byPrefix.get('fdepends')?.body.join('\n') ?? '';
    assert.match(dependsBody, /depends_on/);
    assert.match(dependsBody, /mandatory_depends_on/);
    assert.match(dependsBody, /read_only_depends_on/);
    assert.match(dependsBody, /eval:doc\./);

    const permBody = byPrefix.get('fperm')?.body.join('\n') ?? '';
    for (const flag of ['role', 'read', 'write', 'create', 'delete', 'submit', 'cancel', 'amend']) {
        assert.match(permBody, new RegExp(`"${flag}":`), `fperm missing ${flag}`);
    }

    const reportBody = byPrefix.get('freportjson')?.body.join('\n') ?? '';
    assert.match(reportBody, /"doctype": "Report"/);
    assert.match(reportBody, /"report_type":/);

    const doctypeBody = byPrefix.get('fdoctype')?.body.join('\n') ?? '';
    assert.match(doctypeBody, /"doctype": "DocType"/);
    assert.match(doctypeBody, /"autoname":/);
    assert.match(doctypeBody, /"istable":/);
    assert.match(doctypeBody, /"issingle":/);
    assert.match(doctypeBody, /"is_submittable":/);
});
