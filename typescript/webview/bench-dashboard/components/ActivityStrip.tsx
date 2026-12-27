import React from 'react';
import { DashboardActionKind } from '../../../src/views/bench_dashboard/protocol';
import type { DashboardActivityEntry } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher } from '../types';
import { formatDuration, sanitizeUiText, StatusBadge } from './UiPrimitives';

export function ActivityStrip({
    entries,
    expanded,
    onToggleExpanded,
    onAction,
}: {
    entries: readonly DashboardActivityEntry[];
    expanded: boolean;
    onToggleExpanded: () => void;
    onAction: ActionDispatcher;
}) {
    const preview = entries.slice(0, 2);

    return (
        <footer className="fb-activity" aria-label="Recent activity">
            <div className="fb-activity-bar">
                <div className="fb-activity-items">
                    <strong>Recent activity</strong>
                    {preview.length === 0 ? (
                        <span className="fb-muted">No operations run from this session yet.</span>
                    ) : (
                        preview.map((item) => (
                            <span key={item.id} className="fb-row">
                                <StatusBadge status={item.status} />
                                <span>{sanitizeUiText(item.label)}</span>
                                {item.durationMs !== undefined ? (
                                    <span className="fb-muted">{formatDuration(item.durationMs)}</span>
                                ) : null}
                                {item.followUp ? (
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary fb-btn-sm"
                                        onClick={() => onAction(item.followUp!.action)}
                                    >
                                        {sanitizeUiText(item.followUp.label)}
                                    </button>
                                ) : null}
                            </span>
                        ))
                    )}
                </div>

                <div className="fb-row">
                    <button
                        type="button"
                        className="fb-btn fb-btn-ghost fb-btn-sm"
                        onClick={() => onAction({ kind: DashboardActionKind.ShowOutput })}
                    >
                        Show output
                    </button>
                    {entries.length > 0 ? (
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            aria-expanded={expanded}
                            onClick={onToggleExpanded}
                        >
                            {expanded ? 'Hide history' : `History (${entries.length})`}
                        </button>
                    ) : null}
                </div>
            </div>

            {expanded && entries.length > 0 ? (
                <div className="fb-activity-list">
                    {entries.map((item) => (
                        <div key={item.id} className="fb-activity-row">
                            <div className="fb-row">
                                <StatusBadge status={item.status} />
                                <strong>{sanitizeUiText(item.label)}</strong>
                                {item.detail ? <span className="fb-muted">{sanitizeUiText(item.detail)}</span> : null}
                            </div>
                            <div className="fb-row">
                                {item.durationMs !== undefined ? (
                                    <span className="fb-muted">{formatDuration(item.durationMs)}</span>
                                ) : null}
                                {item.followUp ? (
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary fb-btn-sm"
                                        onClick={() => onAction(item.followUp!.action)}
                                    >
                                        {item.followUp.label}
                                    </button>
                                ) : null}
                            </div>
                        </div>
                    ))}
                </div>
            ) : null}
        </footer>
    );
}
