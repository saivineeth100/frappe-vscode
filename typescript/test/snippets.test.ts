import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const PY_SNIPPETS_PATH = path.join(REPO_ROOT, 'snippets', 'frappe-python.json');
const JS_SNIPPETS_PATH = path.join(REPO_ROOT, 'snippets', 'frappe-javascript.json');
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

function collectPrefixes(snippets: Record<string, SnippetEntry>): string[] {
    const out: string[] = [];
    for (const [name, entry] of Object.entries(snippets)) {
        assert.ok(Array.isArray(entry.body) && entry.body.length > 0, `${name} must have non-empty body`);
        assert.ok(
            typeof entry.description === 'string' && entry.description.length > 0,
            `${name} must have description`,
        );
        const prefixes = Array.isArray(entry.prefix) ? entry.prefix : [entry.prefix];
        for (const p of prefixes) {
            assert.ok(typeof p === 'string' && p.length > 0, `${name} has invalid prefix`);
            out.push(p);
        }
    }
    return out;
}

test('package.json contributes native Python and JavaScript snippets (F022-F033)', () => {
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
});

test('JavaScript snippets cover F022-F025 with unique prefixes and safe __() / bounded defaults', () => {
    const js = loadSnippets(JS_SNIPPETS_PATH);
    const prefixes = collectPrefixes(js);
    assert.equal(new Set(prefixes).size, prefixes.length, 'Duplicate JS snippet prefixes found');

    const allBodies = Object.values(js)
        .map((e) => e.body.join('\n'))
        .join('\n');
    // F022: frappe.ui.form.on
    assert.match(allBodies, /frappe\.ui\.form\.on\(/);
    // F023: frappe.call, frappe.xcall, frm.call
    assert.match(allBodies, /frappe\.call\(/);
    assert.match(allBodies, /frappe\.xcall\(/);
    assert.match(allBodies, /frm\.call\(/);
    // F024: frappe.db.get_value & frappe.db.get_list with bounded limit
    assert.match(allBodies, /frappe\.db\.get_value\(/);
    assert.match(allBodies, /frappe\.db\.get_list\(/);
    assert.match(allBodies, /limit:/);
    // F025: frm.add_custom_button wrapped with __()
    assert.match(allBodies, /frm\.add_custom_button\(__\(/);
});

test('Python snippets cover F026-F033 with unique prefixes and safe auth/permission defaults', () => {
    const py = loadSnippets(PY_SNIPPETS_PATH);
    const prefixes = collectPrefixes(py);
    assert.equal(new Set(prefixes).size, prefixes.length, 'Duplicate Python snippet prefixes found');

    const entries = Object.values(py);
    const allBodies = entries.map((e) => e.body.join('\n')).join('\n');

    // F026: authenticated default + explicit allow_guest=True variant
    const wlDefault = entries.find((e) => (Array.isArray(e.prefix) ? e.prefix : [e.prefix]).includes('fwhitelist'));
    assert.ok(wlDefault, 'fwhitelist snippet required');
    assert.ok(
        !wlDefault.body.join('\n').includes('allow_guest=True'),
        'Default whitelist snippet must be authenticated',
    );
    assert.match(allBodies, /@frappe\.whitelist\(allow_guest=True\)/);

    // F027: get_list, get_all, qb.get_query
    assert.match(allBodies, /frappe\.get_list\(/);
    assert.match(allBodies, /frappe\.get_all\(/);
    assert.match(allBodies, /frappe\.qb\.get_query\(/);
    // F028: db.get_value, db.set_value, db.set_single_value
    assert.match(allBodies, /frappe\.db\.get_value\(/);
    assert.match(allBodies, /frappe\.db\.set_value\(/);
    assert.match(allBodies, /frappe\.db\.set_single_value\(/);
    // F029: get_doc, new_doc
    assert.match(allBodies, /frappe\.get_doc\(/);
    assert.match(allBodies, /frappe\.new_doc\(/);
    // F030: doc_events
    assert.match(allBodies, /doc_events\s*=/);
    // F031: scheduler_events with nested cron map
    assert.match(allBodies, /scheduler_events\s*=/);
    assert.match(allBodies, /"cron":\s*\{/);
    // F032: override_whitelisted_methods, override_doctype_class, extend_doctype_class
    assert.match(allBodies, /override_whitelisted_methods\s*=/);
    assert.match(allBodies, /override_doctype_class\s*=/);
    assert.match(allBodies, /extend_doctype_class\s*=/);
    // F033: fixtures
    assert.match(allBodies, /fixtures\s*=/);
});
