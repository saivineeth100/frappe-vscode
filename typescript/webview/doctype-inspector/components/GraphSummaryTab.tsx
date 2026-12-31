import React from 'react';
import type {
    InspectorWebviewAction,
    TokenizedDocTypeInspectorPayload,
} from '../../../src/views/doctype_inspector/protocol';
import { PillBadge, PillTone, SectionCard } from '../../shared/UiPrimitives';

export function GraphSummaryTab({
    doctype,
    graph,
    onAction,
}: {
    doctype: string;
    graph: TokenizedDocTypeInspectorPayload['tabs']['graph'];
    onAction: (action: InspectorWebviewAction) => void;
}) {
    return (
        <div className="fb-stack">
            <div className="fb-banner">
                <span>
                    Showing <strong>{graph.edges.length}</strong> outgoing and <strong>{graph.incoming.length}</strong>{' '}
                    incoming indexed relationships{graph.truncated ? ' (bounded preview)' : ''}.
                </span>
                <button
                    type="button"
                    className="fb-btn fb-btn-sm"
                    onClick={() => onAction({ type: 'showDocTypeGraph', doctype })}
                >
                    Open Interactive Graph
                </button>
            </div>

            <div className="fb-two-col">
                <SectionCard title="Outgoing Links & Child Tables" count={graph.edges.length}>
                    {graph.edges.length === 0 ? (
                        <div className="fb-muted">No outgoing Link or Child Table edges indexed.</div>
                    ) : (
                        <ul className="fb-item-list">
                            {graph.edges.map((edge, idx) => {
                                const isDynamic = edge.fieldtype === 'Dynamic Link';
                                const isTable = edge.fieldtype === 'Table' || edge.fieldtype === 'Table MultiSelect';
                                return (
                                    <li key={`${edge.fieldname}-${edge.to}-${idx}`} className="fb-item-row">
                                        <div className="fb-item-main">
                                            <code className="fb-code-chip">{edge.fieldname}</code>
                                            <PillBadge tone={isTable ? PillTone.Warning : PillTone.Accent}>
                                                {edge.fieldtype}
                                            </PillBadge>
                                            <span className="fb-muted">→</span>
                                            {isDynamic ? (
                                                <>
                                                    <strong>{edge.to}</strong>
                                                    <PillBadge tone={PillTone.Warning}>Dynamic</PillBadge>
                                                </>
                                            ) : (
                                                <button
                                                    type="button"
                                                    className="fb-link-btn"
                                                    onClick={() =>
                                                        onAction({ type: 'openDocTypeInspector', doctype: edge.to })
                                                    }
                                                >
                                                    <strong>{edge.to}</strong>
                                                </button>
                                            )}
                                        </div>
                                        {!isDynamic ? (
                                            <button
                                                type="button"
                                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                                onClick={() => onAction({ type: 'showDocTypeGraph', doctype: edge.to })}
                                            >
                                                Graph
                                            </button>
                                        ) : null}
                                    </li>
                                );
                            })}
                        </ul>
                    )}
                </SectionCard>

                <SectionCard title="Incoming Links" count={graph.incoming.length}>
                    {graph.incoming.length === 0 ? (
                        <div className="fb-muted">No incoming links indexed.</div>
                    ) : (
                        <ul className="fb-item-list">
                            {graph.incoming.map((edge, idx) => (
                                <li key={`${edge.from}-${edge.fieldname}-${idx}`} className="fb-item-row">
                                    <div className="fb-item-main">
                                        <button
                                            type="button"
                                            className="fb-link-btn"
                                            onClick={() =>
                                                onAction({ type: 'openDocTypeInspector', doctype: edge.from })
                                            }
                                        >
                                            <strong>{edge.from}</strong>
                                        </button>
                                        <span className="fb-muted">→</span>
                                        <code className="fb-code-chip">{edge.fieldname}</code>
                                        <PillBadge tone={PillTone.Success}>{edge.fieldtype}</PillBadge>
                                    </div>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-ghost fb-btn-sm"
                                        onClick={() => onAction({ type: 'showDocTypeGraph', doctype: edge.from })}
                                    >
                                        Graph
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}
                </SectionCard>
            </div>
        </div>
    );
}
