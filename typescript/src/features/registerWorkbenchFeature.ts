import * as vscode from 'vscode';

/**
 * Domain registrar hook for Live-Site Workbench features (Plan 09-C).
 * Registered from the thin composition root so Plan 09 can attach
 * notebook, record peeker, live diff, and HTTP workbench without touching extension.ts.
 */
export function registerWorkbenchFeature(): vscode.Disposable[] {
    return [];
}
