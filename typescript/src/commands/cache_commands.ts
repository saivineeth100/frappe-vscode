import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { traceError } from '../common';

export interface IndexStatisticsResponse {
    fileCount: number;
    docTypeCount: number;
    symbolCount: number;
    diagnosticSlots: number;
    diagnosticBytes: number;
    dbSizeBytes: number;
    coverage: string;
    parsers: {
        python: string;
        treeSitterJsAvailable: boolean;
    };
}

export interface CacheCommandsDeps {
    serverId: string;
    getClient: () => LanguageClient | undefined;
    ensureClientRunning: () => Promise<LanguageClient | undefined>;
}

export function formatBytes(bytes: number): string {
    if (bytes < 1024) {
        return `${bytes} B`;
    }
    if (bytes < 1024 * 1024) {
        return `${(bytes / 1024).toFixed(1)} KiB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

/**
 * Register F086 Cache & Index Management commands:
 * - frappe-vscode.reindexBench
 * - frappe-vscode.clearDiagnosticCache
 * - frappe-vscode.showIndexStatistics
 */
export function registerCacheCommands(deps: CacheCommandsDeps): vscode.Disposable[] {
    const { serverId, getClient, ensureClientRunning } = deps;

    const getRunningClient = async (): Promise<LanguageClient | undefined> => {
        const cur = getClient();
        if (cur?.isRunning()) {
            return cur;
        }
        return ensureClientRunning();
    };

    const reindexBench = vscode.commands.registerCommand(`${serverId}.reindexBench`, async () => {
        const client = await getRunningClient();
        if (!client?.isRunning()) {
            vscode.window.showErrorMessage('Frappe language server is unavailable.');
            return;
        }
        await vscode.window.withProgress(
            { location: vscode.ProgressLocation.Notification, title: 'Rebuilding Frappe bench cache' },
            async () => {
                try {
                    const result = await client.sendRequest<{ ok: boolean }>('frappe/reindex', {});
                    if (!result.ok) {
                        vscode.window.showErrorMessage(
                            'Frappe could not rebuild the cache. Check the Frappe output log.',
                        );
                        return;
                    }
                    vscode.window.setStatusBarMessage('Frappe bench cache rebuilt', 5000);
                } catch (error) {
                    vscode.window.showErrorMessage('Frappe cache rebuild failed. Check the Frappe output log.');
                    traceError(String(error));
                }
            },
        );
    });

    const clearDiagnosticCache = vscode.commands.registerCommand(`${serverId}.clearDiagnosticCache`, async () => {
        const client = await getRunningClient();
        if (!client?.isRunning()) {
            vscode.window.showErrorMessage('Frappe language server is unavailable.');
            return;
        }
        try {
            const result = await client.sendRequest<{ ok: boolean; clearedSlots?: number }>(
                'frappe/clearDiagnosticCache',
                {},
            );
            if (!result.ok) {
                vscode.window.showErrorMessage('Failed to clear Frappe diagnostic cache.');
                return;
            }
            const count = result.clearedSlots ?? 0;
            vscode.window.setStatusBarMessage(`Cleared ${count} cached Frappe diagnostic slot(s).`, 5000);
        } catch (error) {
            vscode.window.showErrorMessage('Clearing Frappe diagnostic cache failed.');
            traceError(String(error));
        }
    });

    const showIndexStatistics = vscode.commands.registerCommand(`${serverId}.showIndexStatistics`, async () => {
        const client = await getRunningClient();
        if (!client?.isRunning()) {
            vscode.window.showErrorMessage('Frappe language server is unavailable.');
            return;
        }
        try {
            const stats = await client.sendRequest<IndexStatisticsResponse>('frappe/indexStatistics', {});
            const jsStatus = stats.parsers?.treeSitterJsAvailable ? 'available' : 'unavailable';
            const summary = [
                `Files: ${stats.fileCount}`,
                `DocTypes: ${stats.docTypeCount}`,
                `Symbols: ${stats.symbolCount}`,
                `Cached diagnostics: ${stats.diagnosticSlots} (${formatBytes(stats.diagnosticBytes)})`,
                `Index DB+WAL: ${formatBytes(stats.dbSizeBytes)}`,
                `Coverage: ${stats.coverage}`,
                `Tree-sitter JS: ${jsStatus}`,
            ].join(' · ');
            await vscode.window.showInformationMessage(`Frappe Index Statistics — ${summary}`);
        } catch (error) {
            vscode.window.showErrorMessage('Failed to read Frappe index statistics.');
            traceError(String(error));
        }
    });

    return [reindexBench, clearDiagnosticCache, showIndexStatistics];
}
