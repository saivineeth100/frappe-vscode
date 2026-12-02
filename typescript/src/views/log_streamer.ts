import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';
import { TreeViewHelper } from '../tree_view_helper';
import { isAllowedBenchLogFile, mapTracebackPathToLocal, parseTracebackLinks } from './log_streamer_core';

const INITIAL_TAIL_BYTES = 64 * 1024;

interface FrappeTerminalLink extends vscode.TerminalLink {
    filePath: string;
    lineNumber: number;
}

export class FrappeLogStreamer implements vscode.Disposable {
    private readonly activeTerminals = new Set<vscode.Terminal>();
    private readonly linkProviderDisposable: vscode.Disposable;
    private benchRoot?: string;

    constructor(private readonly treeViewHelper: TreeViewHelper) {
        this.linkProviderDisposable = vscode.window.registerTerminalLinkProvider({
            provideTerminalLinks: async (context) => {
                if (!this.activeTerminals.has(context.terminal)) {
                    return [];
                }
                const spans = parseTracebackLinks(context.line);
                if (spans.length === 0) {
                    return [];
                }
                const apps = await this.treeViewHelper.getDataFromServer();
                const appList = apps.map((a) => ({ name: a.Name, path: a.Path }));
                const links: FrappeTerminalLink[] = [];
                for (const span of spans) {
                    const localPath = mapTracebackPathToLocal(span.rawPath, this.benchRoot, appList);
                    if (!localPath) {
                        continue;
                    }
                    links.push({
                        startIndex: span.startIndex,
                        length: span.length,
                        tooltip: `Open ${path.basename(localPath)}:${span.lineNumber}`,
                        filePath: localPath,
                        lineNumber: span.lineNumber,
                    });
                }
                return links;
            },
            handleTerminalLink: async (link: vscode.TerminalLink) => {
                const frappeLink = link as FrappeTerminalLink;
                if (frappeLink.filePath) {
                    await vscode.commands.executeCommand(
                        'frappe-vscode.openFileAtLine',
                        frappeLink.filePath,
                        frappeLink.lineNumber,
                    );
                }
            },
        });
    }

    public setBenchRoot(benchRoot: string | undefined): void {
        this.benchRoot = benchRoot;
    }

    public async streamLogCommand(): Promise<void> {
        if (!this.benchRoot) {
            vscode.window.showWarningMessage(
                'Bench log streaming requires a full Frappe bench workspace with a logs/ directory.',
            );
            return;
        }
        const logsDir = path.join(this.benchRoot, 'logs');
        if (!fs.existsSync(logsDir)) {
            vscode.window.showInformationMessage(`No logs directory found at ${logsDir}.`);
            return;
        }

        let entries: string[];
        try {
            entries = fs
                .readdirSync(logsDir)
                .filter((name) => name.toLowerCase().endsWith('.log'))
                .filter((name) => isAllowedBenchLogFile(path.join(logsDir, name), this.benchRoot!))
                .sort();
        } catch {
            entries = [];
        }

        if (entries.length === 0) {
            vscode.window.showInformationMessage(`No .log files found under ${logsDir}.`);
            return;
        }

        const picked = await vscode.window.showQuickPick(
            entries.map((name) => ({
                label: name,
                description: path.join(logsDir, name),
                filePath: path.join(logsDir, name),
            })),
            { placeHolder: 'Select Frappe bench log file to stream (read-only)' },
        );
        if (!picked || !isAllowedBenchLogFile(picked.filePath, this.benchRoot)) {
            return;
        }

        const writeEmitter = new vscode.EventEmitter<string>();
        let offset = 0;
        let watcher: fs.FSWatcher | undefined;
        let pollTimer: NodeJS.Timeout | undefined;
        let closed = false;

        const readChunk = () => {
            if (closed) {
                return;
            }
            try {
                const stat = fs.statSync(picked.filePath);
                if (stat.size < offset) {
                    offset = 0;
                    writeEmitter.fire('\r\n--- [log rotated] ---\r\n');
                }
                if (stat.size === offset) {
                    return;
                }
                const toRead = stat.size - offset;
                const fd = fs.openSync(picked.filePath, 'r');
                try {
                    const buf = Buffer.alloc(toRead);
                    fs.readSync(fd, buf, 0, toRead, offset);
                    offset = stat.size;
                    writeEmitter.fire(buf.toString('utf8').replace(/\r?\n/g, '\r\n'));
                } finally {
                    fs.closeSync(fd);
                }
            } catch {
                // Ignore transient rotation races
            }
        };

        const cleanup = () => {
            closed = true;
            watcher?.close();
            watcher = undefined;
            if (pollTimer) {
                clearInterval(pollTimer);
                pollTimer = undefined;
            }
            writeEmitter.dispose();
        };

        const pty: vscode.Pseudoterminal = {
            onDidWrite: writeEmitter.event,
            open: () => {
                writeEmitter.fire(`Streaming ${picked.filePath} (read-only; click traceback frames to jump)\r\n\r\n`);
                try {
                    const stat = fs.statSync(picked.filePath);
                    offset = Math.max(0, stat.size - INITIAL_TAIL_BYTES);
                    if (offset > 0) {
                        writeEmitter.fire('... (showing last 64KB) ...\r\n');
                    }
                    readChunk();
                    watcher = fs.watch(picked.filePath, () => readChunk());
                    pollTimer = setInterval(readChunk, 1000);
                } catch (err) {
                    writeEmitter.fire(`Unable to read log file: ${String(err)}\r\n`);
                }
            },
            close: () => {
                cleanup();
            },
        };

        const terminal = vscode.window.createTerminal({
            name: `Frappe Log: ${picked.label}`,
            pty,
        });
        this.activeTerminals.add(terminal);
        const closeSub = vscode.window.onDidCloseTerminal((closedTerm) => {
            if (closedTerm === terminal) {
                this.activeTerminals.delete(terminal);
                closeSub.dispose();
                cleanup();
            }
        });
        terminal.show();
    }

    public dispose(): void {
        this.linkProviderDisposable.dispose();
        for (const t of this.activeTerminals) {
            t.dispose();
        }
        this.activeTerminals.clear();
    }
}
