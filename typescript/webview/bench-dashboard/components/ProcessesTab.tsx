import React from 'react';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher } from '../types';
import { StatusBadge } from '../../shared/UiPrimitives';

export function ProcessesTab({ state, onAction }: { state: BenchDashboardState; onAction: ActionDispatcher }) {
    const port = state.webserverPort ?? 8000;
    const hasOwnedServer = state.processes.some(
        (p) => p.operation === 'start' && p.owned !== false && p.status !== 'stopped',
    );
    const hasOwnedWatch = state.processes.some(
        (p) => p.operation === 'watch' && p.owned !== false && p.status !== 'stopped',
    );
    const showExternal = state.externalServerDetected && !hasOwnedServer;

    return (
        <div className="fb-card">
            <div className="fb-space-between">
                <div>
                    <h2 className="fb-card-title">Managed Bench Processes</h2>
                    <div className="fb-muted">
                        Stop and Restart only act on extension-owned process groups. External listeners are read-only.
                    </div>
                </div>
                <div className="fb-row">
                    {!hasOwnedServer ? (
                        <button
                            type="button"
                            className="fb-btn"
                            onClick={() => onAction({ kind: DashboardActionKind.StartServer })}
                        >
                            Start Dev Server
                        </button>
                    ) : (
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() => onAction({ kind: DashboardActionKind.RestartServer })}
                        >
                            Restart Dev Server
                        </button>
                    )}
                    {!hasOwnedWatch ? (
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() => onAction({ kind: DashboardActionKind.StartWatch })}
                        >
                            Start Asset Watcher
                        </button>
                    ) : null}
                </div>
            </div>

            <div className="fb-table-wrap">
                <table className="fb-table">
                    <thead>
                        <tr>
                            <th>Operation</th>
                            <th>Ownership</th>
                            <th>Status</th>
                            <th>PID</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {state.processes.map((p) => (
                            <tr key={p.id}>
                                <td className="fb-mono">{p.operation}</td>
                                <td>
                                    <StatusBadge
                                        status={p.owned === false ? 'unknown' : 'healthy'}
                                        label={p.owned === false ? 'External (unowned)' : 'Owned'}
                                    />
                                </td>
                                <td>
                                    <StatusBadge status={p.status} />
                                </td>
                                <td className="fb-mono">{p.pid !== undefined ? String(p.pid) : '-'}</td>
                                <td>
                                    {p.owned === false ? (
                                        <span className="fb-muted">Read-only</span>
                                    ) : (
                                        <div className="fb-row">
                                            <button
                                                type="button"
                                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                                onClick={() =>
                                                    onAction({
                                                        kind: DashboardActionKind.ViewProcessOutput,
                                                        groupId: p.id,
                                                    })
                                                }
                                            >
                                                Output
                                            </button>
                                            {p.operation === 'start' ? (
                                                <button
                                                    type="button"
                                                    className="fb-btn fb-btn-secondary fb-btn-sm"
                                                    onClick={() =>
                                                        onAction({ kind: DashboardActionKind.RestartServer })
                                                    }
                                                >
                                                    Restart
                                                </button>
                                            ) : null}
                                            <button
                                                type="button"
                                                className="fb-btn fb-btn-secondary fb-btn-sm"
                                                onClick={() =>
                                                    onAction({ kind: DashboardActionKind.StopProcess, groupId: p.id })
                                                }
                                            >
                                                Stop
                                            </button>
                                        </div>
                                    )}
                                </td>
                            </tr>
                        ))}

                        {showExternal ? (
                            <tr>
                                <td className="fb-mono">web (port {port})</td>
                                <td>
                                    <StatusBadge status="unknown" label="External (unowned)" />
                                </td>
                                <td>
                                    <StatusBadge status="healthy" label="listening" />
                                </td>
                                <td className="fb-mono">-</td>
                                <td>
                                    <span className="fb-muted">Not owned by extension</span>
                                </td>
                            </tr>
                        ) : null}

                        {state.processes.length === 0 && !showExternal ? (
                            <tr>
                                <td colSpan={5} className="fb-muted">
                                    No Bench processes detected. Use Start Dev Server or Start Asset Watcher above.
                                </td>
                            </tr>
                        ) : null}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
