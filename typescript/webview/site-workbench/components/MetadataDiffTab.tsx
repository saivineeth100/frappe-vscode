import React, { useMemo, useState } from 'react';
import type { CompareResultData } from '../../../src/views/site_workbench/protocol';
import { EmptyState, PillTone, StatStrip, StatusBadge, TierMarker } from '../../shared/UiPrimitives';

export function MetadataDiffTab({
    initialDocType,
    compareResult,
    onRunCompare,
}: {
    initialDocType: string;
    compareResult?: CompareResultData;
    onRunCompare: (doctype: string) => void;
}) {
    const [doctype, setDoctype] = useState(initialDocType);
    const [kindFilter, setKindFilter] = useState<string>('all');

    const diffs = useMemo(() => (Array.isArray(compareResult?.diffs) ? compareResult.diffs : []), [compareResult]);
    const kinds = useMemo(
        () => Array.from(new Set(diffs.map((d) => String(d.kind || 'unknown')))).sort((a, b) => a.localeCompare(b)),
        [diffs],
    );
    const visibleDiffs = useMemo(
        () => (kindFilter === 'all' ? diffs : diffs.filter((d) => String(d.kind || 'unknown') === kindFilter)),
        [diffs, kindFilter],
    );

    const stats = useMemo(() => {
        const counts = new Map<string, number>();
        for (const d of diffs) {
            const k = String(d.kind || 'other');
            counts.set(k, (counts.get(k) ?? 0) + 1);
        }
        return [
            { label: 'Total Diffs', value: diffs.length, tone: diffs.length > 0 ? PillTone.Warning : PillTone.Success },
            ...Array.from(counts.entries()).map(([k, count]) => ({
                label: k.replace(/_/g, ' '),
                value: count,
            })),
        ];
    }, [diffs]);

    return (
        <div className="fb-stack">
            <form
                className="fb-form"
                onSubmit={(e) => {
                    e.preventDefault();
                    if (doctype.trim()) {
                        onRunCompare(doctype.trim());
                    }
                }}
            >
                <div className="fb-row" style={{ alignItems: 'flex-end' }}>
                    <div className="fb-field" style={{ flex: '1 1 260px' }}>
                        <label htmlFor="cmp-doctype">DocType</label>
                        <input
                            id="cmp-doctype"
                            className="fb-input"
                            type="text"
                            value={doctype}
                            onChange={(e) => setDoctype(e.target.value)}
                            placeholder="Sales Invoice"
                        />
                    </div>
                    <button id="btn-compare" type="submit" className="fb-btn" disabled={!doctype.trim()}>
                        <span>Compare Workspace vs Live Site</span>
                        <TierMarker tier={2} />
                    </button>
                </div>
                <div className="fb-muted">
                    Read-only comparison of effective workspace schema against live Custom Fields, Property Setters,
                    Scripts, and Reports. Never modifies the static SQLite index.
                </div>
            </form>

            {compareResult?.error ? (
                <div
                    className={`fb-banner ${compareResult.cancelled ? 'fb-banner-warning' : 'fb-banner-error'}`}
                    role="status"
                >
                    <span>{compareResult.error}</span>
                </div>
            ) : null}

            {compareResult && compareResult.ok !== false && !compareResult.cancelled ? (
                <>
                    <StatStrip items={stats} />
                    {diffs.length === 0 ? (
                        <div className="fb-banner fb-banner-success" role="status">
                            <span>Workspace effective metadata matches the active live site with 0 differences.</span>
                        </div>
                    ) : null}
                </>
            ) : null}

            {kinds.length > 1 ? (
                <div className="fb-toolbar">
                    <div className="fb-toolbar-group">
                        <button
                            type="button"
                            className={`fb-btn fb-btn-sm ${kindFilter === 'all' ? '' : 'fb-btn-ghost'}`}
                            onClick={() => setKindFilter('all')}
                        >
                            All ({diffs.length})
                        </button>
                        {kinds.map((k) => (
                            <button
                                key={k}
                                type="button"
                                className={`fb-btn fb-btn-sm ${kindFilter === k ? '' : 'fb-btn-ghost'}`}
                                onClick={() => setKindFilter(k)}
                            >
                                {k.replace(/_/g, ' ')}
                            </button>
                        ))}
                    </div>
                </div>
            ) : null}

            <div id="table-compare">
                {visibleDiffs.length > 0 ? (
                    <div className="fb-table-card">
                        <div className="fb-table-scroll">
                            <table className="fb-table fb-table-sticky">
                                <thead>
                                    <tr>
                                        <th>Kind</th>
                                        <th>Field</th>
                                        <th>Property</th>
                                        <th>Workspace</th>
                                        <th>Live Site</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {visibleDiffs.map((d, idx) => (
                                        <tr key={`${d.fieldname ?? ''}-${d.property_name ?? ''}-${idx}`}>
                                            <td>
                                                <StatusBadge status={String(d.kind || 'neutral')} />
                                            </td>
                                            <td>
                                                <code className="fb-code-chip">{String(d.fieldname || '')}</code>
                                            </td>
                                            <td>
                                                <span className="fb-mono">{String(d.property_name || '—')}</span>
                                            </td>
                                            <td>
                                                {d.workspace_present ? (
                                                    <code className="fb-code-chip">
                                                        {JSON.stringify(d.workspace_value)}
                                                    </code>
                                                ) : (
                                                    <span className="fb-muted">(absent)</span>
                                                )}
                                            </td>
                                            <td>
                                                {d.live_present ? (
                                                    <code className="fb-code-chip">{JSON.stringify(d.live_value)}</code>
                                                ) : (
                                                    <span className="fb-muted">(absent)</span>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                ) : !compareResult ? (
                    <EmptyState
                        title="Ready to compare metadata"
                        detail="Run an explicit read-only comparison to inspect schema drift between workspace source and the active site."
                    />
                ) : null}
            </div>

            {compareResult ? (
                <details className="fb-details">
                    <summary>Raw JSON Payload</summary>
                    <div style={{ marginTop: '8px' }}>
                        <pre id="out-compare" className="fb-pre">
                            {JSON.stringify(compareResult, null, 2)}
                        </pre>
                    </div>
                </details>
            ) : null}
        </div>
    );
}
