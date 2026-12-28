import React, { useMemo } from 'react';
import {
    matchesCommandFilter,
    type CommandOriginFilter,
} from '../../../src/views/bench_dashboard/commandsFilter';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState, DashboardCommandRow } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher, PersistedDashboardUiState } from '../types';
import { StatusBadge } from './UiPrimitives';

const ORIGIN_TABS: ReadonlyArray<{ id: CommandOriginFilter; label: string }> = [
    { id: 'all', label: 'All' },
    { id: 'bench_cli', label: 'Bench CLI' },
    { id: 'installed', label: 'Installed' },
    { id: 'custom', label: 'Custom' },
];

function originLabel(origin: DashboardCommandRow['origin']): string {
    if (origin === 'bench_cli') {
        return 'Bench CLI';
    }
    return origin === 'installed' ? 'Installed' : 'Custom';
}

function originStatus(origin: DashboardCommandRow['origin']): 'healthy' | 'info' | 'muted' {
    if (origin === 'custom') {
        return 'healthy';
    }
    return origin === 'bench_cli' ? 'info' : 'muted';
}

export function CommandsTab({
    state,
    ui,
    onUpdateUi,
    onAction,
}: {
    state: BenchDashboardState;
    ui: PersistedDashboardUiState;
    onUpdateUi: (patch: Partial<PersistedDashboardUiState>) => void;
    onAction: ActionDispatcher;
}) {
    const allCommands = state.commands ?? [];

    const appOptions = useMemo(() => {
        const names = new Set<string>();
        for (const cmd of allCommands) {
            if (cmd.app) {
                names.add(cmd.app);
            }
        }
        return Array.from(names).sort((a, b) => a.localeCompare(b));
    }, [allCommands]);

    const originCounts = useMemo(() => {
        const counts: Record<CommandOriginFilter, number> = {
            all: allCommands.length,
            bench_cli: 0,
            installed: 0,
            custom: 0,
        };
        for (const cmd of allCommands) {
            counts[cmd.origin] += 1;
        }
        return counts;
    }, [allCommands]);

    const filtered = useMemo(
        () =>
            allCommands.filter((cmd) =>
                matchesCommandFilter(cmd, {
                    query: ui.commandFilter,
                    origin: ui.commandOriginFilter,
                    app: ui.commandAppFilter,
                    exportedOnly: ui.commandExportedOnly,
                }),
            ),
        [allCommands, ui.commandFilter, ui.commandOriginFilter, ui.commandAppFilter, ui.commandExportedOnly],
    );

    const hasActiveFilter =
        Boolean(ui.commandFilter.trim()) ||
        ui.commandOriginFilter !== 'all' ||
        ui.commandAppFilter !== 'all' ||
        ui.commandExportedOnly;

    return (
        <div>
            {/* Search & filters */}
            <div className="fb-card" style={{ marginBottom: 12 }}>
                <div className="fb-space-between" style={{ gap: 8, flexWrap: 'wrap' }}>
                    <div className="fb-row" style={{ flex: '1 1 280px', gap: 8, flexWrap: 'wrap' }}>
                        <input
                            className="fb-input"
                            style={{ flex: '1 1 240px', minWidth: 200 }}
                            aria-label="Search bench commands"
                            placeholder="Search commands (ignores case, spaces, -, _)…"
                            value={ui.commandFilter}
                            onChange={(e) => onUpdateUi({ commandFilter: e.target.value })}
                        />
                        <select
                            className="fb-select"
                            aria-label="Filter commands by app"
                            value={ui.commandAppFilter}
                            onChange={(e) => onUpdateUi({ commandAppFilter: e.target.value })}
                        >
                            <option value="all">All Apps</option>
                            {appOptions.map((app) => (
                                <option key={app} value={app}>
                                    {app}
                                </option>
                            ))}
                        </select>
                        <label className="fb-row fb-muted" style={{ gap: 4, cursor: 'pointer' }}>
                            <input
                                type="checkbox"
                                checked={ui.commandExportedOnly}
                                onChange={(e) => onUpdateUi({ commandExportedOnly: e.target.checked })}
                            />
                            <span>Exported only</span>
                        </label>
                    </div>
                    <div className="fb-row" style={{ gap: 8 }}>
                        <span className="fb-muted">
                            {filtered.length} of {allCommands.length}
                        </span>
                        {hasActiveFilter ? (
                            <button
                                type="button"
                                className="fb-btn fb-btn-secondary"
                                onClick={() =>
                                    onUpdateUi({
                                        commandFilter: '',
                                        commandOriginFilter: 'all',
                                        commandAppFilter: 'all',
                                        commandExportedOnly: false,
                                    })
                                }
                            >
                                Clear
                            </button>
                        ) : null}
                    </div>
                </div>

                <div className="fb-row" style={{ gap: 6, marginTop: 10, flexWrap: 'wrap' }}>
                    {ORIGIN_TABS.map((tab) => {
                        const active = ui.commandOriginFilter === tab.id;
                        return (
                            <button
                                key={tab.id}
                                type="button"
                                className={active ? 'fb-btn' : 'fb-btn fb-btn-secondary'}
                                aria-pressed={active}
                                onClick={() => onUpdateUi({ commandOriginFilter: tab.id })}
                            >
                                {tab.label} ({originCounts[tab.id]})
                            </button>
                        );
                    })}
                </div>
            </div>

            {/* Command list */}
            {filtered.length === 0 ? (
                <div className="fb-empty-state" role="status">
                    {allCommands.length === 0
                        ? 'No bench commands indexed yet. Refresh after source indexing finishes.'
                        : 'No commands match the current search or filters.'}
                </div>
            ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {filtered.map((cmd) => (
                        <div key={cmd.id} className="fb-card" style={{ padding: '10px 12px' }}>
                            <div className="fb-space-between" style={{ gap: 8, alignItems: 'flex-start', flexWrap: 'wrap' }}>
                                <div style={{ flex: '1 1 320px', minWidth: 220 }}>
                                    <div className="fb-row" style={{ gap: 6, flexWrap: 'wrap' }}>
                                        <code style={{ fontWeight: 600 }}>bench {cmd.commandPath}</code>
                                        <StatusBadge status={originStatus(cmd.origin)} label={originLabel(cmd.origin)} />
                                        {cmd.app && cmd.origin !== 'bench_cli' ? (
                                            <span className="fb-muted">{cmd.app}</span>
                                        ) : null}
                                        {!cmd.isExported ? <StatusBadge status="unhealthy" label="Unexported" /> : null}
                                        {cmd.usesSiteContext ? <StatusBadge status="info" label="--site" /> : null}
                                        {cmd.kind === 'group' ? <StatusBadge status="muted" label="group" /> : null}
                                    </div>
                                    {cmd.help ? (
                                        <p className="fb-muted" style={{ margin: '4px 0 0 0' }}>
                                            {cmd.help}
                                        </p>
                                    ) : null}
                                    {cmd.paramsPreview.length > 0 ? (
                                        <div className="fb-row" style={{ gap: 4, marginTop: 6, flexWrap: 'wrap' }}>
                                            {cmd.paramsPreview.slice(0, 6).map((p, idx) => (
                                                <code
                                                    key={`${cmd.id}-p-${idx}`}
                                                    className="fb-muted"
                                                    style={{
                                                        fontSize: '0.85em',
                                                        padding: '1px 5px',
                                                        borderRadius: 3,
                                                        border: p.required
                                                            ? '1px solid var(--vscode-inputValidation-warningBorder, var(--vscode-focusBorder))'
                                                            : '1px solid var(--vscode-widget-border, rgba(128,128,128,0.3))',
                                                    }}
                                                    title={`${p.kind}${p.required ? ' (required)' : ''}`}
                                                >
                                                    {p.label}
                                                    {p.required ? ' *' : ''}
                                                </code>
                                            ))}
                                            {cmd.paramCount > 6 ? (
                                                <span className="fb-muted" style={{ fontSize: '0.85em' }}>
                                                    +{cmd.paramCount - 6} more
                                                </span>
                                            ) : null}
                                        </div>
                                    ) : null}
                                </div>

                                <div className="fb-row" style={{ gap: 6 }}>
                                    <button
                                        type="button"
                                        className="fb-btn"
                                        title={`Run bench ${cmd.commandPath}`}
                                        onClick={() =>
                                            onAction({ kind: DashboardActionKind.RunBenchCommand, commandId: cmd.id })
                                        }
                                    >
                                        Run
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary"
                                        title="Copy bench command"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.CopyText,
                                                text: `bench ${cmd.commandPath}`,
                                                label: `bench ${cmd.commandPath}`,
                                            })
                                        }
                                    >
                                        Copy
                                    </button>
                                    {cmd.hasLocalFile ? (
                                        <button
                                            type="button"
                                            className="fb-btn fb-btn-secondary"
                                            title={cmd.filePath ? `${cmd.filePath}:${cmd.line ?? 1}` : 'Open source'}
                                            onClick={() =>
                                                onAction({
                                                    kind: DashboardActionKind.OpenCommandSource,
                                                    commandId: cmd.id,
                                                })
                                            }
                                        >
                                            Source
                                        </button>
                                    ) : null}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
