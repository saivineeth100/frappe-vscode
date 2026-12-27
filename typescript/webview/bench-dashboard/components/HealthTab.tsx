import React from 'react';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher } from '../types';
import { sanitizeUiText, StatusBadge } from './UiPrimitives';

export function HealthTab({ state, onAction }: { state: BenchDashboardState; onAction: ActionDispatcher }) {
    return (
        <div className="fb-card">
            <div className="fb-space-between">
                <div>
                    <h2 className="fb-card-title">Environment Health Probes</h2>
                    <div className="fb-muted">
                        Read-only checks for Python, Bench CLI, Node/Yarn, Database, Redis, Workers, and Scheduler
                        (supports local and containerized services).
                    </div>
                </div>
                <div className="fb-row">
                    {state.extraPathsAvailable ? (
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() => onAction({ kind: DashboardActionKind.CopyExtraPaths })}
                        >
                            Copy extraPaths
                        </button>
                    ) : null}
                    <button
                        type="button"
                        className="fb-btn"
                        disabled={state.refreshing}
                        onClick={() => onAction({ kind: DashboardActionKind.Refresh })}
                    >
                        Re-run probes
                    </button>
                </div>
            </div>

            <div className="fb-table-wrap">
                <table className="fb-table">
                    <thead>
                        <tr>
                            <th>Component</th>
                            <th>Status</th>
                            <th>Observation</th>
                        </tr>
                    </thead>
                    <tbody>
                        {state.healthChecks.length === 0 ? (
                            <tr>
                                <td colSpan={3} className="fb-muted">
                                    No health observations yet. Click Re-run probes to inspect your environment.
                                </td>
                            </tr>
                        ) : (
                            state.healthChecks.map((check) => (
                                <tr key={check.id}>
                                    <td>
                                        <strong>{sanitizeUiText(check.label)}</strong>
                                    </td>
                                    <td>
                                        <StatusBadge status={check.status} />
                                    </td>
                                    <td>
                                        <div>{sanitizeUiText(check.detail)}</div>
                                        {check.repairHint ? (
                                            <details className="fb-details" open={check.status !== 'healthy'}>
                                                <summary>Repair hint</summary>
                                                <div className="fb-muted" style={{ marginTop: 4 }}>
                                                    {sanitizeUiText(check.repairHint)}
                                                </div>
                                            </details>
                                        ) : null}
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
