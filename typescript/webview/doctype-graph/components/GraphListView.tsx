import React from 'react';
import {
    LIST_DIRECTION_CAP,
    type GraphIncomingEdge,
    type GraphOutgoingEdge,
} from '../../../src/views/doctype_graph/protocol';
import { EmptyState, PillBadge, PillTone, StatusBadge } from '../../shared/UiPrimitives';

interface GraphListRow {
    readonly direction: 'Incoming' | 'Outgoing';
    readonly doctype: string;
    readonly fieldname: string;
    readonly fieldtype: string;
    readonly isCustom: boolean;
    readonly app?: string;
}

export function GraphListView({
    incoming,
    outgoing,
    onCenter,
    onResetFilters,
    hasActiveFilters,
}: {
    incoming: readonly GraphIncomingEdge[];
    outgoing: readonly GraphOutgoingEdge[];
    onCenter: (doctype: string) => void;
    onResetFilters: () => void;
    hasActiveFilters: boolean;
}) {
    const rows: GraphListRow[] = [
        ...incoming.slice(0, LIST_DIRECTION_CAP).map((x) => ({
            direction: 'Incoming' as const,
            doctype: x.source_doctype,
            fieldname: x.fieldname,
            fieldtype: x.fieldtype,
            isCustom: x.is_custom,
            app: x.app,
        })),
        ...outgoing.slice(0, LIST_DIRECTION_CAP).map((x) => ({
            direction: 'Outgoing' as const,
            doctype: x.target_doctype,
            fieldname: x.fieldname,
            fieldtype: x.fieldtype,
            isCustom: x.is_custom,
        })),
    ];

    if (rows.length === 0) {
        return (
            <div className="fb-graph-list-wrap" role="region" aria-label="Accessible Relationship List">
                <EmptyState
                    title="No matching relationships"
                    detail="Adjust direction, kind, or search filters to view relationships."
                    action={
                        hasActiveFilters ? (
                            <button
                                type="button"
                                className="fb-btn fb-btn-secondary fb-btn-sm"
                                onClick={onResetFilters}
                            >
                                Reset Filters
                            </button>
                        ) : undefined
                    }
                />
            </div>
        );
    }

    return (
        <div className="fb-graph-list-wrap" role="region" aria-label="Accessible Relationship List">
            <div className="fb-table-card">
                <div className="fb-table-scroll">
                    <table className="fb-table fb-table-sticky">
                        <thead>
                            <tr>
                                <th>Direction</th>
                                <th>DocType</th>
                                <th>Field</th>
                                <th>Kind</th>
                                <th>Source</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows.map((r, idx) => {
                                const isDynamic = r.doctype.startsWith('Dynamic (');
                                const isTable = r.fieldtype === 'Table' || r.fieldtype === 'Table MultiSelect';
                                return (
                                    <tr key={`${r.direction}-${r.doctype}-${r.fieldname}-${idx}`}>
                                        <td>
                                            <StatusBadge status={r.direction.toLowerCase()} label={r.direction} />
                                        </td>
                                        <td>
                                            {isDynamic ? (
                                                <span>{r.doctype}</span>
                                            ) : (
                                                <button
                                                    type="button"
                                                    className="fb-link-btn"
                                                    onClick={() => onCenter(r.doctype)}
                                                >
                                                    <strong>{r.doctype}</strong>
                                                </button>
                                            )}
                                        </td>
                                        <td>
                                            <code className="fb-code-chip">{r.fieldname}</code>
                                        </td>
                                        <td>
                                            <PillBadge tone={isTable ? PillTone.Warning : PillTone.Accent}>
                                                {r.fieldtype}
                                            </PillBadge>
                                        </td>
                                        <td>
                                            <PillBadge tone={r.isCustom ? PillTone.Success : PillTone.Neutral}>
                                                {r.isCustom ? (r.app ? `Custom (${r.app})` : 'Custom') : 'Base'}
                                            </PillBadge>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
