import React, { useMemo } from 'react';
import { matchesCommandFilter, type CommandOriginFilter } from '../../../src/views/bench_dashboard/commandsFilter';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState, DashboardCommandRow } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher, PersistedDashboardUiState } from '../types';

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

function originTagClass(origin: DashboardCommandRow['origin']): string {
    if (origin === 'custom') {
        return 'fb-cmd-tag fb-cmd-tag-custom';
    }
    return origin === 'bench_cli' ? 'fb-cmd-tag fb-cmd-tag-accent' : 'fb-cmd-tag';
}

function CommandDetailView({
    cmd,
    onBack,
    onAction,
}: {
    cmd: DashboardCommandRow;
    onBack: () => void;
    onAction: ActionDispatcher;
}) {
    const params = cmd.paramsDetail ?? [];
    const usage =
        cmd.usage ||
        `bench ${cmd.usesSiteContext ? '[--site <site>] ' : ''}${cmd.commandPath}${params.length > 0 ? ' [options]' : ''}`;

    return (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div>
                <button type="button" className="fb-btn fb-btn-secondary" onClick={onBack}>
                    ← Back to Commands
                </button>
            </div>

            <div className="fb-cmd-card" style={{ padding: '16px 18px' }}>
                <div className="fb-space-between" style={{ gap: 12, alignItems: 'flex-start', flexWrap: 'wrap' }}>
                    <div style={{ flex: '1 1 360px', minWidth: 240 }}>
                        <h2 className="fb-cmd-title">bench {cmd.commandPath}</h2>
                        <div className="fb-row" style={{ gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
                            <span className={originTagClass(cmd.origin)}>{originLabel(cmd.origin)}</span>
                            {cmd.app && cmd.origin !== 'bench_cli' ? (
                                <span className="fb-muted">App: {cmd.app}</span>
                            ) : null}
                            {!cmd.isExported ? (
                                <span className="fb-cmd-tag fb-cmd-tag-warn">Unexported</span>
                            ) : (
                                <span className="fb-cmd-tag fb-cmd-tag-custom">Exported</span>
                            )}
                            {cmd.usesSiteContext ? <span className="fb-cmd-tag">Uses --site</span> : null}
                            {cmd.kind === 'group' ? <span className="fb-cmd-tag">Command group</span> : null}
                        </div>
                    </div>

                    <div className="fb-row" style={{ gap: 6, flexWrap: 'wrap' }}>
                        <button
                            type="button"
                            className="fb-btn"
                            onClick={() => onAction({ kind: DashboardActionKind.RunBenchCommand, commandId: cmd.id })}
                        >
                            Run Command
                        </button>
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() =>
                                onAction({
                                    kind: DashboardActionKind.CopyText,
                                    text: `bench ${cmd.commandPath}`,
                                    label: `bench ${cmd.commandPath}`,
                                })
                            }
                        >
                            Copy Name
                        </button>
                        {cmd.hasLocalFile ? (
                            <button
                                type="button"
                                className="fb-btn fb-btn-secondary"
                                onClick={() =>
                                    onAction({ kind: DashboardActionKind.OpenCommandSource, commandId: cmd.id })
                                }
                            >
                                Open Source
                            </button>
                        ) : null}
                    </div>
                </div>

                {cmd.help ? (
                    <p style={{ margin: '12px 0 0 0', lineHeight: 1.5 }}>{cmd.help}</p>
                ) : (
                    <p className="fb-muted" style={{ margin: '12px 0 0 0' }}>
                        No description provided in command docstring.
                    </p>
                )}

                {cmd.filePath ? (
                    <div className="fb-muted" style={{ marginTop: 8, fontSize: '12px' }}>
                        Source:{' '}
                        <span className="fb-cmd-inline-code">
                            {cmd.filePath}
                            {cmd.line ? `:${cmd.line}` : ''}
                        </span>
                    </div>
                ) : null}
            </div>

            <div className="fb-cmd-card" style={{ padding: '14px 18px' }}>
                <div className="fb-space-between" style={{ marginBottom: 8 }}>
                    <strong>Usage</strong>
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        onClick={() =>
                            onAction({ kind: DashboardActionKind.CopyText, text: usage, label: 'command usage' })
                        }
                    >
                        Copy Usage
                    </button>
                </div>
                <pre className="fb-cmd-usage">
                    <code>{usage}</code>
                </pre>
            </div>

            <div className="fb-cmd-card" style={{ padding: '14px 18px' }}>
                <strong style={{ display: 'block', marginBottom: 10 }}>
                    Arguments &amp; Options ({params.length}
                    {cmd.requiredCount > 0 ? ` · ${cmd.requiredCount} required` : ''})
                </strong>
                {params.length === 0 ? (
                    <p className="fb-muted" style={{ margin: 0 }}>
                        This command takes no custom arguments or options.
                    </p>
                ) : (
                    <div style={{ overflowX: 'auto' }}>
                        <table className="fb-cmd-table">
                            <thead>
                                <tr>
                                    <th>Kind</th>
                                    <th>Name / Flag</th>
                                    <th>Type</th>
                                    <th>Required</th>
                                    <th>Default</th>
                                    <th>Explanation</th>
                                </tr>
                            </thead>
                            <tbody>
                                {params.map((p, idx) => (
                                    <tr key={`${cmd.id}-detail-p-${idx}`}>
                                        <td>
                                            <span className="fb-muted">{p.kind}</span>
                                        </td>
                                        <td style={{ whiteSpace: 'nowrap' }}>
                                            <span
                                                className="fb-cmd-table-code"
                                                style={{ fontWeight: p.required ? 600 : 500 }}
                                            >
                                                {p.flags}
                                            </span>
                                        </td>
                                        <td>
                                            <span className="fb-cmd-table-code fb-muted">{p.typeLabel}</span>
                                        </td>
                                        <td>
                                            {p.required ? (
                                                <span className="fb-cmd-tag fb-cmd-tag-warn">Required</span>
                                            ) : (
                                                <span className="fb-muted">No</span>
                                            )}
                                        </td>
                                        <td>
                                            {p.defaultValue !== undefined ? (
                                                <span className="fb-cmd-table-code">{p.defaultValue}</span>
                                            ) : (
                                                <span className="fb-muted">—</span>
                                            )}
                                        </td>
                                        <td style={{ lineHeight: 1.45 }}>
                                            <div>{p.help || <span className="fb-muted">—</span>}</div>
                                            {p.envvar ? (
                                                <div className="fb-muted" style={{ fontSize: '11.5px', marginTop: 2 }}>
                                                    Env: <span className="fb-cmd-table-code">{p.envvar}</span>
                                                </div>
                                            ) : null}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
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

    const selectedCommand = useMemo(
        () => (ui.selectedCommandId ? allCommands.find((c) => c.id === ui.selectedCommandId) : undefined),
        [allCommands, ui.selectedCommandId],
    );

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

    if (selectedCommand) {
        return (
            <CommandDetailView
                cmd={selectedCommand}
                onBack={() => onUpdateUi({ selectedCommandId: undefined })}
                onAction={onAction}
            />
        );
    }

    const hasActiveFilter =
        Boolean(ui.commandFilter.trim()) ||
        ui.commandOriginFilter !== 'all' ||
        ui.commandAppFilter !== 'all' ||
        ui.commandExportedOnly;

    return (
        <div>
            {/* Search & filters */}
            <div className="fb-cmd-card" style={{ marginBottom: 12 }}>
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
                <div className="fb-cmd-list">
                    {filtered.map((cmd) => (
                        <div key={cmd.id} className="fb-cmd-card">
                            <div
                                className="fb-space-between"
                                style={{ gap: 10, alignItems: 'flex-start', flexWrap: 'wrap' }}
                            >
                                <div
                                    role="button"
                                    tabIndex={0}
                                    style={{ flex: '1 1 320px', minWidth: 220, cursor: 'pointer' }}
                                    onClick={() => onUpdateUi({ selectedCommandId: cmd.id })}
                                    onKeyDown={(e) => {
                                        if (e.key === 'Enter' || e.key === ' ') {
                                            e.preventDefault();
                                            onUpdateUi({ selectedCommandId: cmd.id });
                                        }
                                    }}
                                    title="Open command details"
                                >
                                    <div className="fb-row" style={{ gap: 7, flexWrap: 'wrap' }}>
                                        <span className="fb-cmd-name">bench {cmd.commandPath}</span>
                                        <span className={originTagClass(cmd.origin)}>{originLabel(cmd.origin)}</span>
                                        {cmd.app && cmd.origin !== 'bench_cli' ? (
                                            <span className="fb-muted" style={{ fontSize: '12px' }}>
                                                {cmd.app}
                                            </span>
                                        ) : null}
                                        {!cmd.isExported ? (
                                            <span className="fb-cmd-tag fb-cmd-tag-warn">Unexported</span>
                                        ) : null}
                                        {cmd.usesSiteContext ? <span className="fb-cmd-tag">--site</span> : null}
                                        {cmd.kind === 'group' ? <span className="fb-cmd-tag">group</span> : null}
                                    </div>
                                    {cmd.help ? (
                                        <p className="fb-muted" style={{ margin: '5px 0 0 0', fontSize: '12.5px' }}>
                                            {cmd.help}
                                        </p>
                                    ) : null}
                                    {cmd.paramsPreview.length > 0 ? (
                                        <div className="fb-row" style={{ gap: 5, marginTop: 7, flexWrap: 'wrap' }}>
                                            {cmd.paramsPreview.slice(0, 6).map((p, idx) => (
                                                <span
                                                    key={`${cmd.id}-p-${idx}`}
                                                    className={
                                                        p.required ? 'fb-cmd-param fb-cmd-param-req' : 'fb-cmd-param'
                                                    }
                                                    title={`${p.kind}${p.required ? ' (required)' : ''}`}
                                                >
                                                    {p.label}
                                                    {p.required ? ' *' : ''}
                                                </span>
                                            ))}
                                            {cmd.paramCount > 6 ? (
                                                <span className="fb-muted" style={{ fontSize: '11.5px' }}>
                                                    +{cmd.paramCount - 6} more
                                                </span>
                                            ) : null}
                                        </div>
                                    ) : null}
                                </div>

                                <div className="fb-row" style={{ gap: 6 }}>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary"
                                        onClick={() => onUpdateUi({ selectedCommandId: cmd.id })}
                                    >
                                        Details
                                    </button>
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
