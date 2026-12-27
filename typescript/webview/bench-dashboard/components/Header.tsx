import React from 'react';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher } from '../types';

export function Header({ state, onAction }: { state: BenchDashboardState; onAction: ActionDispatcher }) {
    const benchLabel = state.benchRoot ?? 'No Bench Connected';
    const updatedLabel = state.lastUpdatedAt
        ? `Updated ${new Date(state.lastUpdatedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}`
        : '';

    return (
        <div className="fb-header-top">
            <div className="fb-brand">
                <h1>Frappe Bench</h1>
                {state.benchRoot ? (
                    <button
                        type="button"
                        className="fb-path-btn"
                        title="Click to copy bench path"
                        onClick={() =>
                            onAction({
                                kind: DashboardActionKind.CopyText,
                                text: state.benchRoot ?? '',
                                label: 'Bench path',
                            })
                        }
                    >
                        {benchLabel}
                    </button>
                ) : (
                    <span className="fb-muted">{benchLabel}</span>
                )}
            </div>

            <div className="fb-header-controls">
                {state.availableSites.length > 0 ? (
                    <label className="fb-site-select-wrap">
                        <span>Active site</span>
                        <select
                            className="fb-select"
                            aria-label="Active editor site"
                            value={state.activeSite ?? ''}
                            onChange={(e) => {
                                if (e.target.value) {
                                    onAction({ kind: DashboardActionKind.SwitchSite, site: e.target.value });
                                }
                            }}
                        >
                            {!state.activeSite ? <option value="">Select site…</option> : null}
                            {state.availableSites.map((site) => (
                                <option key={site} value={site}>
                                    {site}
                                    {site === state.cliDefaultSite ? ' (CLI default)' : ''}
                                </option>
                            ))}
                        </select>
                    </label>
                ) : null}

                <button
                    type="button"
                    className="fb-btn fb-btn-secondary"
                    disabled={state.refreshing}
                    onClick={() => onAction({ kind: DashboardActionKind.Refresh })}
                >
                    {state.refreshing ? <span className="fb-spinner" aria-hidden="true" /> : null}
                    {state.refreshing ? 'Refreshing…' : 'Refresh'}
                </button>

                {updatedLabel ? <span className="fb-updated">{updatedLabel}</span> : null}
            </div>
        </div>
    );
}
