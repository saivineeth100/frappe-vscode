/**
 * Pure serializer for `.frappenb` Site-Connected Notebooks (F066).
 * Security invariant: persists ONLY cell id, language, and source — NEVER outputs,
 * credentials, tokens, or site bindings.
 */

export interface FrappeNotebookCell {
    id: string;
    language: 'python' | 'markdown';
    source: string;
}

export interface FrappeNotebookDocument {
    version: 1;
    cells: FrappeNotebookCell[];
}

export function serializeFrappeNotebook(cells: readonly FrappeNotebookCell[]): string {
    const clean: FrappeNotebookDocument = {
        version: 1,
        cells: cells.map((c, idx) => ({
            id: c.id || `cell-${idx + 1}`,
            language: c.language === 'markdown' ? 'markdown' : 'python',
            source: typeof c.source === 'string' ? c.source : '',
        })),
    };
    return JSON.stringify(clean, null, 2) + '\n';
}

export function deserializeFrappeNotebook(raw: string): FrappeNotebookDocument {
    if (!raw.trim()) {
        return { version: 1, cells: [] };
    }
    const parsed = JSON.parse(raw) as Partial<FrappeNotebookDocument>;
    const rawCells = Array.isArray(parsed.cells) ? parsed.cells : [];
    return {
        version: 1,
        cells: rawCells.map((c, idx) => ({
            id: typeof c?.id === 'string' && c.id ? c.id : `cell-${idx + 1}`,
            language: c?.language === 'markdown' ? 'markdown' : 'python',
            source: typeof c?.source === 'string' ? c.source : '',
        })),
    };
}
