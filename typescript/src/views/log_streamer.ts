import * as fs from 'fs';
import * as path from 'path';
import * as vscode from 'vscode';
import { loadAllPaginatedItems } from '../explorer/frappeExplorerCore';
import { TreeViewHelper } from '../tree_view_helper';
import {
    BoundedLogRing,
    isAllowedBenchLogFile,
    LOG_CHUNK_BYTES,
    LogSeverity,
    LogStreamRegistry,
    mapTracebackPathToLocal,
    MAX_LOG_STREAMS,
    parseTracebackLinks,
    readBoundedLogChunk,
} from './log_streamer_core';

const INITIAL_TAIL_BYTES = LOG_CHUNK_BYTES;

interface FrappeTerminalLink extends vscode.TerminalLink {
    filePath: string;
    lineNumber: number;
}

export class FrappeLogStreamer implements vscode.Disposable {
    private readonly activeTerminals = new Set<vscode.Terminal>();
    private readonly streamRegistry = new LogStreamRegistry();
    private readonly linkProviderDisposable: vscode.Disposable;
    private streamSeq = 0;
    private benchRoot?: string;
    private activeSite?: string;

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
                const appSummaries = await loadAllPaginatedItems<{ name?: string; path?: string }>(
                    (req) => this.treeViewHelper.getPaginatedData(req),
                    { dataType: 'app-summary' },
                );
                const appList = appSummaries
                    .filter(
                        (a): a is { name: string; path: string } =>
                            typeof a.name === 'string' && typeof a.path === 'string',
                    )
                    .map((a) => ({ name: a.name, path: a.path }));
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

    public setBenchRoot(benchRoot: string | undefined, activeSite?: string): void {
        this.benchRoot = benchRoot;
        if (activeSite !== undefined) {
            this.activeSite = activeSite;
        }
    }

    public async streamLogCommand(): Promise<void> {
        if (!this.benchRoot) {
            void vscode.window.showWarningMessage(
                'Bench log streaming requires a full Frappe bench workspace with a logs/ directory.',
            );
            return;
        }

        if (this.streamRegistry.count >= MAX_LOG_STREAMS) {
            void vscode.window.showWarningMessage(
                `Maximum ${MAX_LOG_STREAMS} concurrent Frappe log streams reached. Close an active log terminal before opening another.`,
            );
            return;
        }

        const benchRoot = this.benchRoot;
        const site = this.activeSite;
        const candidates: Array<{ label: string; description: string; filePath: string; processName: string }> = [];

        const collectFromDir = (dir: string, scopeLabel: string) => {
            if (!fs.existsSync(dir)) {
                return;
            }
            try {
                for (const name of fs.readdirSync(dir).sort()) {
                    const full = path.join(dir, name);
                    if (name.toLowerCase().endsWith('.log') && isAllowedBenchLogFile(full, benchRoot, site)) {
                        candidates.push({
                            label: `${scopeLabel}: ${name}`,
                            description: full,
                            filePath: full,
                            processName: path.basename(name, '.log'),
                        });
                    }
                }
            } catch {
                // Ignore unreadable log directory
            }
        };

        collectFromDir(path.join(benchRoot, 'logs'), 'bench');
        if (site) {
            collectFromDir(path.join(benchRoot, 'sites', site, 'logs'), `site:${site}`);
        }

        if (candidates.length === 0) {
            void vscode.window.showInformationMessage(`No .log files found under ${path.join(benchRoot, 'logs')}.`);
            return;
        }

        const picked = await vscode.window.showQuickPick(candidates, {
            placeHolder: 'Select Frappe bench or site log file to stream (read-only, secret-redacted)',
        });
        if (!picked || !isAllowedBenchLogFile(picked.filePath, benchRoot, site)) {
            return;
        }

        const filterChoice = await vscode.window.showQuickPick(
            [
                {
                    label: 'All lines (hide static /assets/ 200/304)',
                    severities: undefined as ReadonlyArray<LogSeverity> | undefined,
                    hideStatic: true,
                    askCorrelation: false,
                },
                {
                    label: 'Errors & Critical only',
                    severities: ['ERROR', 'CRITICAL'] as ReadonlyArray<LogSeverity>,
                    hideStatic: true,
                    askCorrelation: false,
                },
                {
                    label: 'Warnings only',
                    severities: ['WARNING'] as ReadonlyArray<LogSeverity>,
                    hideStatic: true,
                    askCorrelation: false,
                },
                {
                    label: 'Filter by Request / Worker / Job ID…',
                    severities: undefined as ReadonlyArray<LogSeverity> | undefined,
                    hideStatic: true,
                    askCorrelation: true,
                },
                {
                    label: 'All lines (including static assets)',
                    severities: undefined as ReadonlyArray<LogSeverity> | undefined,
                    hideStatic: false,
                    askCorrelation: false,
                },
            ],
            { placeHolder: 'Select stream filter (secrets are always redacted)' },
        );
        if (!filterChoice) {
            return;
        }
        let correlationFilter: string | undefined;
        if (filterChoice.askCorrelation) {
            const input = await vscode.window.showInputBox({
                title: 'Frappe Log Correlation Filter',
                prompt: 'Enter request ID, worker name, or job ID substring to correlate',
            });
            if (input === undefined) {
                return;
            }
            correlationFilter = input.trim() || undefined;
        }

        const streamId = `${picked.filePath}:${Date.now()}:${++this.streamSeq}`;
        const ring = new BoundedLogRing();
        const writeEmitter = new vscode.EventEmitter<string>();
        let offset = 0;
        let lastEmittedSeq = 0;
        let watcher: fs.FSWatcher | undefined;
        let pollTimer: NodeJS.Timeout | undefined;
        let closed = false;

        const emitFilteredEntries = () => {
            const entries = ring.filter({
                process: picked.processName,
                severities: filterChoice.severities,
                hideStaticAssets: filterChoice.hideStatic,
                correlation: correlationFilter,
                afterSeq: lastEmittedSeq,
            });
            for (const entry of entries) {
                const prefix = entry.isGapMarker ? '' : `[${entry.severity}] `;
                writeEmitter.fire(`${prefix}${entry.text}\r\n`);
                lastEmittedSeq = entry.seq;
            }
        };

        const cleanup = () => {
            if (closed) {
                return;
            }
            closed = true;
            watcher?.close();
            watcher = undefined;
            if (pollTimer) {
                clearInterval(pollTimer);
                pollTimer = undefined;
            }
            writeEmitter.dispose();
        };

        const readChunk = () => {
            if (closed) {
                return;
            }
            if (!isAllowedBenchLogFile(picked.filePath, benchRoot, site)) {
                writeEmitter.fire(
                    'Stream stopped: log file is no longer inside an authorized bench log directory.\r\n',
                );
                this.streamRegistry.close(streamId);
                return;
            }
            try {
                // Bounded 64 KiB read loop (max 4 chunks per tick so UI stays responsive).
                for (let iter = 0; iter < 4; iter += 1) {
                    const chunk = readBoundedLogChunk(picked.filePath, offset, LOG_CHUNK_BYTES);
                    if (chunk.rotated) {
                        ring.pushGapMarker(
                            picked.processName,
                            `--- [log rotated or truncated: offset reset ${offset} -> 0] ---`,
                            { resetCursor: true },
                        );
                        offset = 0;
                        emitFilteredEntries();
                    }
                    if (chunk.bytesRead === 0) {
                        break;
                    }
                    ring.appendChunk(picked.processName, chunk.text, chunk.nextOffset);
                    offset = chunk.nextOffset;
                    emitFilteredEntries();
                    if (!chunk.hasMore) {
                        break;
                    }
                }
            } catch {
                // Ignore transient rotation races
            }
        };

        if (!this.streamRegistry.register(streamId, cleanup)) {
            cleanup();
            void vscode.window.showWarningMessage(`Maximum ${MAX_LOG_STREAMS} concurrent log streams reached.`);
            return;
        }

        const pty: vscode.Pseudoterminal = {
            onDidWrite: writeEmitter.event,
            open: () => {
                writeEmitter.fire(
                    `Streaming ${picked.filePath} (read-only · secret-redacted · 64 KiB chunks · 1 MiB ring)\r\n\r\n`,
                );
                try {
                    if (!isAllowedBenchLogFile(picked.filePath, benchRoot, site)) {
                        writeEmitter.fire(
                            'Unable to stream log file: path is outside authorized bench logs/ directory.\r\n',
                        );
                        this.streamRegistry.close(streamId);
                        return;
                    }
                    const stat = fs.statSync(picked.filePath);
                    offset = Math.max(0, stat.size - INITIAL_TAIL_BYTES);
                    if (offset > 0) {
                        ring.pushGapMarker(
                            picked.processName,
                            `... [skipped initial ${offset} byte(s); tailing last 64 KiB] ...`,
                        );
                        emitFilteredEntries();
                    }
                    readChunk();
                    watcher = fs.watch(picked.filePath, () => readChunk());
                    watcher.on('error', () => {
                        // Fall back cleanly to pollTimer if fs.watch encounters rotation/unlink errors.
                        watcher?.close();
                        watcher = undefined;
                    });
                    pollTimer = setInterval(readChunk, 1000);
                } catch (err) {
                    writeEmitter.fire(`Unable to read log file: ${String(err)}\r\n`);
                    this.streamRegistry.close(streamId);
                }
            },
            close: () => {
                this.streamRegistry.close(streamId);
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
                this.streamRegistry.close(streamId);
            }
        });
        terminal.show();
    }

    public dispose(): void {
        this.linkProviderDisposable.dispose();
        this.streamRegistry.disposeAll();
        for (const t of this.activeTerminals) {
            t.dispose();
        }
        this.activeTerminals.clear();
    }
}
