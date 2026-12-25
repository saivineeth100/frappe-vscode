import * as vscode from 'vscode';
import {
    deserializeFrappeNotebook,
    FrappeNotebookCell,
    serializeFrappeNotebook,
} from './frappeNotebookCore';

export const FRAPPE_NOTEBOOK_TYPE = 'frappe-vscode.notebook';

/**
 * Native VS Code NotebookSerializer for `.frappenb` files (F066).
 * Persists only cell id, language, and source — never outputs or credentials.
 */
export class FrappeNotebookSerializer implements vscode.NotebookSerializer {
    public deserializeNotebook(content: Uint8Array): vscode.NotebookData {
        const text = new TextDecoder().decode(content);
        const doc = deserializeFrappeNotebook(text);
        const cells = doc.cells.map((c) => {
            const kind =
                c.language === 'markdown' ? vscode.NotebookCellKind.Markup : vscode.NotebookCellKind.Code;
            const cell = new vscode.NotebookCellData(kind, c.source, c.language);
            cell.metadata = { id: c.id };
            return cell;
        });
        return new vscode.NotebookData(cells);
    }

    public serializeNotebook(data: vscode.NotebookData): Uint8Array {
        const cells: FrappeNotebookCell[] = data.cells.map((c, idx) => ({
            id: typeof c.metadata?.id === 'string' ? c.metadata.id : `cell-${idx + 1}`,
            language: c.kind === vscode.NotebookCellKind.Markup ? 'markdown' : 'python',
            source: c.value,
        }));
        return new TextEncoder().encode(serializeFrappeNotebook(cells));
    }
}
