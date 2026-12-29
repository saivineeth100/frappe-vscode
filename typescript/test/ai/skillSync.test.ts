import assert from 'node:assert/strict';
import test from 'node:test';
import {
    classifyExistingManagedFile,
    computeManagedChecksum,
    formatForTarget,
    getTargetExcludeDir,
    parseFrontmatter,
} from '../../src/skills/skillSyncCore.ts';

test('formatForTarget puts YAML --- on line 1 and marker immediately after closing ---', () => {
    const doc = {
        name: 'frappe-controllers',
        description: 'Handles hooks: validation, # comments, and "quoted" strings',
        applyTo: '**/*.py',
        body: '# Heading\n\nBody text.',
    };

    for (const target of ['agents', 'github', 'cursor'] as const) {
        const { content } = formatForTarget(target, doc, false, '0.0.2', [{ name: 'frappe', version: '15.0.0' }]);
        const lines = content.split('\n');
        assert.equal(lines[0], '---', `expected line 1 to be --- for target ${target}`);

        const closingIdx = lines.indexOf('---', 1);
        assert.ok(closingIdx > 1, `expected closing --- for target ${target}`);
        assert.match(
            lines[closingIdx + 1],
            /^<!-- frappe-vscode-managed: ext=0\.0\.2 bench=frappe:15\.0\.0 sha256=[a-f0-9]{64} -->$/,
        );

        const parsed = parseFrontmatter(content, 'fallback');
        assert.equal(parsed.description, doc.description);
        assert.equal(classifyExistingManagedFile(content), 'unmodified_managed');

        const tampered = content.replace('Body text.', 'User custom note.');
        assert.equal(classifyExistingManagedFile(tampered), 'user_modified');
    }
});

test('classifyExistingManagedFile supports legacy top-of-file managed marker migration', () => {
    const core = '---\nname: test\ndescription: "hello"\n---\n\nBody\n';
    const sha = computeManagedChecksum(core);
    const legacy = `<!-- frappe-vscode-managed: ext=0.0.1 bench=frappe:15.0.0 sha256=${sha} -->\n${core}`;
    assert.equal(classifyExistingManagedFile(legacy), 'unmodified_managed');
    assert.equal(classifyExistingManagedFile(`${legacy}extra`), 'user_modified');
});

test('getTargetExcludeDir records exact subdirectories and never excludes .github/', () => {
    assert.equal(getTargetExcludeDir('agents'), '.agents/skills');
    assert.equal(getTargetExcludeDir('github'), '.github/instructions');
    assert.equal(getTargetExcludeDir('cursor'), '.cursor/rules');
});
