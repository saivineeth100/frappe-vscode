import assert from 'node:assert/strict';
import test from 'node:test';
import {
    deserializeFrappeNotebook,
    serializeFrappeNotebook,
} from '../../src/notebook/frappeNotebookCore.ts';

test('F066 .frappenb serializer persists only id, language, and source — never outputs, credentials, or site binding', () => {
    const rawInput = [
        {
            id: 'c1',
            language: 'python' as const,
            source: 'frappe.get_list("ToDo", limit_page_length=5)',
            // Extra sensitive properties must be stripped on serialization
            outputs: ['secret-output-token'],
            site: 'prod.local',
            credentials: 'api_secret=xyz',
        },
        {
            id: 'c2',
            language: 'markdown' as const,
            source: '# Notes',
        },
    ];

    const serialized = serializeFrappeNotebook(rawInput);
    assert.ok(!serialized.includes('secret-output-token'));
    assert.ok(!serialized.includes('prod.local'));
    assert.ok(!serialized.includes('api_secret'));

    const roundTripped = deserializeFrappeNotebook(serialized);
    assert.equal(roundTripped.version, 1);
    assert.equal(roundTripped.cells.length, 2);
    assert.equal(roundTripped.cells[0].id, 'c1');
    assert.equal(roundTripped.cells[0].language, 'python');
    assert.equal(roundTripped.cells[1].language, 'markdown');
});
