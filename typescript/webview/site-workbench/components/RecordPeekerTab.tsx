import React, { useMemo, useState } from 'react';
import { MAX_PEEK_ROWS, type PeekResultData } from '../../../src/views/site_workbench/protocol';
import { EmptyState, formatBytes, PillBadge, PillTone, TierMarker } from '../../shared/UiPrimitives';

export interface RunPeekParams {
    readonly doctype: string;
    readonly fields: string[];
    readonly limit: number;
    readonly start: number;
}

export function RecordPeekerTab({
    initialDocType,
    peekResult,
    peekStart,
    onRunPeek,
}: {
    initialDocType: string;
    peekResult?: PeekResultData;
    peekStart: number;
    onRunPeek: (params: RunPeekParams) => void;
}) {
    const [doctype, setDoctype] = useState(initialDocType);
    const [fieldsText, setFieldsText] = useState('name, modified');
    const [limit, setLimit] = useState<number>(20);

    const rows = useMemo(() => (Array.isArray(peekResult?.rows) ? peekResult.rows : []), [peekResult]);
    const columns = useMemo(
        () => Array.from(new Set(rows.flatMap((r) => (r && typeof r === 'object' ? Object.keys(r) : [])))),
        [rows],
    );

    const trigger = (start: number) => {
        const parsedFields = fieldsText
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean);
        const boundedLimit = Math.max(1, Math.min(MAX_PEEK_ROWS, Math.trunc(limit) || 20));
        onRunPeek({
            doctype: doctype.trim(),
            fields: parsedFields.length > 0 ? parsedFields : ['name', 'modified'],
            limit: boundedLimit,
            start: Math.max(0, Math.trunc(start)),
        });
    };

    const boundedLimit = Math.max(1, Math.min(MAX_PEEK_ROWS, Math.trunc(limit) || 20));
    const currentPage = Math.floor(peekStart / boundedLimit) + 1;
    const canPrev = peekStart > 0;
    const canNext = rows.length >= boundedLimit;

    return (
        <div className="fb-stack">
            <form
                className="fb-form"
                onSubmit={(e) => {
                    e.preventDefault();
                    trigger(0);
                }}
            >
                <div className="fb-form-grid">
                    <div className="fb-field">
                        <label htmlFor="peek-doctype">DocType</label>
                        <input
                            id="peek-doctype"
                            className="fb-input"
                            type="text"
                            value={doctype}
                            onChange={(e) => setDoctype(e.target.value)}
                            placeholder="Sales Invoice"
                        />
                    </div>
                    <div className="fb-field">
                        <label htmlFor="peek-fields">Fields (comma-separated)</label>
                        <input
                            id="peek-fields"
                            className="fb-input"
                            type="text"
                            value={fieldsText}
                            onChange={(e) => setFieldsText(e.target.value)}
                            placeholder="name, status, modified"
                        />
                    </div>
                    <div className="fb-field">
                        <label htmlFor="peek-limit">Row Limit (max {MAX_PEEK_ROWS})</label>
                        <input
                            id="peek-limit"
                            className="fb-input"
                            type="number"
                            min={1}
                            max={MAX_PEEK_ROWS}
                            value={limit}
                            onChange={(e) => setLimit(Number(e.target.value) || 20)}
                        />
                    </div>
                </div>

                <div className="fb-space-between">
                    <div className="fb-row">
                        <button id="btn-peek" type="submit" className="fb-btn" disabled={!doctype.trim()}>
                            <span>Fetch Live Rows</span>
                            <TierMarker tier={2} />
                        </button>
                        <span className="fb-muted">
                            Read-only · permission-enforced <code>frappe.client.get_list</code>
                        </span>
                    </div>

                    <div className="fb-row">
                        <button
                            id="btn-peek-prev"
                            type="button"
                            className="fb-btn fb-btn-secondary fb-btn-sm"
                            disabled={!canPrev}
                            onClick={() => trigger(Math.max(0, peekStart - boundedLimit))}
                        >
                            Prev Page
                        </button>
                        <span className="fb-muted">
                            Page {currentPage} · Offset {peekStart}
                        </span>
                        <button
                            id="btn-peek-next"
                            type="button"
                            className="fb-btn fb-btn-secondary fb-btn-sm"
                            disabled={!canNext}
                            onClick={() => trigger(peekStart + boundedLimit)}
                        >
                            Next Page
                        </button>
                    </div>
                </div>
            </form>

            {peekResult?.error ? (
                <div
                    className={`fb-banner ${peekResult.cancelled ? 'fb-banner-warning' : 'fb-banner-error'}`}
                    role="status"
                >
                    <span>{peekResult.error}</span>
                </div>
            ) : null}

            {peekResult && peekResult.ok !== false && !peekResult.cancelled ? (
                <div className="fb-banner fb-banner-success" role="status">
                    <div className="fb-row">
                        <span>
                            Returned <strong>{rows.length}</strong> record{rows.length === 1 ? '' : 's'}
                            {peekResult.byte_length ? ` · ${formatBytes(peekResult.byte_length)}` : ''}
                        </span>
                        {peekResult.truncated ? (
                            <PillBadge tone={PillTone.Warning}>Truncated at 1 MiB</PillBadge>
                        ) : null}
                    </div>
                </div>
            ) : null}

            <div id="table-peek">
                {rows.length > 0 ? (
                    <div className="fb-table-card">
                        <div className="fb-table-scroll">
                            <table className="fb-table fb-table-sticky">
                                <thead>
                                    <tr>
                                        {columns.map((col) => (
                                            <th key={col}>{col}</th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows.map((row, idx) => (
                                        <tr key={idx}>
                                            {columns.map((col) => {
                                                const val = row?.[col];
                                                const display =
                                                    val === null || val === undefined
                                                        ? ''
                                                        : typeof val === 'object'
                                                          ? JSON.stringify(val)
                                                          : String(val);
                                                return (
                                                    <td key={col}>
                                                        {col === 'name' ? (
                                                            <code className="fb-code-chip">{display}</code>
                                                        ) : (
                                                            display || <span className="fb-muted">—</span>
                                                        )}
                                                    </td>
                                                );
                                            })}
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                ) : !peekResult ? (
                    <EmptyState
                        title="Ready to peek live records"
                        detail={`Enter a DocType and click Fetch Live Rows (capped at ${MAX_PEEK_ROWS} rows / 1 MiB per page).`}
                    />
                ) : peekResult.ok !== false && !peekResult.cancelled ? (
                    <EmptyState
                        title="Zero authorized rows returned"
                        detail="No matching rows were returned for this site and user permissions."
                    />
                ) : null}
            </div>

            {peekResult ? (
                <details className="fb-details">
                    <summary>Raw JSON Payload</summary>
                    <div style={{ marginTop: '8px' }}>
                        <pre id="out-peek" className="fb-pre">
                            {JSON.stringify(peekResult, null, 2)}
                        </pre>
                    </div>
                </details>
            ) : null}
        </div>
    );
}
