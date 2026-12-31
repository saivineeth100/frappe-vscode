import React, { useMemo, useRef, useState } from 'react';
import {
    computeGraphLayout,
    type GraphIncomingEdge,
    type GraphOutgoingEdge,
    type TokenizedDocTypeGraphPayload,
} from '../../../src/views/doctype_graph/protocol';
import { EmptyState } from '../../shared/UiPrimitives';

function truncateCardTitle(text: string, maxChars: number): string {
    if (text.length <= maxChars) {
        return text;
    }
    return `${text.slice(0, Math.max(1, maxChars - 1))}…`;
}

export interface GraphViewportTransform {
    readonly tx: number;
    readonly ty: number;
    readonly scale: number;
}

export function GraphCanvas({
    center,
    customizations,
    incoming,
    outgoing,
    transform,
    onTransformChange,
    onCenter,
    onOpenCenter,
    onResetFilters,
    hasActiveFilters,
}: {
    center: TokenizedDocTypeGraphPayload['center'];
    customizations: TokenizedDocTypeGraphPayload['customizations'];
    incoming: readonly GraphIncomingEdge[];
    outgoing: readonly GraphOutgoingEdge[];
    transform: GraphViewportTransform;
    onTransformChange: (next: GraphViewportTransform) => void;
    onCenter: (doctype: string) => void;
    onOpenCenter: () => void;
    onResetFilters: () => void;
    hasActiveFilters: boolean;
}) {
    const [dragging, setDragging] = useState(false);
    const dragOrigin = useRef<{ x: number; y: number }>({ x: 0, y: 0 });

    const layout = useMemo(() => computeGraphLayout(incoming, outgoing), [incoming, outgoing]);
    const customTotal = useMemo(
        () => Object.values(customizations.custom_fields_by_app ?? {}).reduce((a, b) => a + b, 0),
        [customizations],
    );

    const handleMouseDown = (ev: React.MouseEvent<HTMLDivElement>) => {
        if ((ev.target as HTMLElement).closest('.fb-graph-node')) {
            return;
        }
        setDragging(true);
        dragOrigin.current = { x: ev.clientX - transform.tx, y: ev.clientY - transform.ty };
    };

    const handleMouseMove = (ev: React.MouseEvent<HTMLDivElement>) => {
        if (!dragging) {
            return;
        }
        onTransformChange({
            ...transform,
            tx: ev.clientX - dragOrigin.current.x,
            ty: ev.clientY - dragOrigin.current.y,
        });
    };

    const handleWheel = (ev: React.WheelEvent<HTMLDivElement>) => {
        const factor = ev.deltaY < 0 ? 1.1 : 0.9;
        const nextScale = Math.min(2.5, Math.max(0.35, Number((transform.scale * factor).toFixed(3))));
        onTransformChange({ ...transform, scale: nextScale });
    };

    const handleNodeKey = (ev: React.KeyboardEvent, callback: () => void) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
            ev.preventDefault();
            callback();
        }
    };

    const isEmpty = incoming.length === 0 && outgoing.length === 0;

    return (
        <div
            className={`fb-graph-canvas-wrap ${dragging ? 'dragging' : ''}`}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={() => setDragging(false)}
            onMouseLeave={() => setDragging(false)}
            onWheel={handleWheel}
        >
            <svg
                className="fb-graph-svg"
                viewBox={`0 0 ${layout.canvasWidth} ${layout.canvasHeight}`}
                preserveAspectRatio="xMidYMid meet"
                role="img"
                aria-label={`DocType relationship graph for ${center.doctype}`}
            >
                <defs>
                    <marker
                        id="arrow-in"
                        viewBox="0 0 10 10"
                        refX="8"
                        refY="5"
                        markerWidth="6"
                        markerHeight="6"
                        orient="auto"
                    >
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--vscode-charts-green, #3fb950)" />
                    </marker>
                    <marker
                        id="arrow-out"
                        viewBox="0 0 10 10"
                        refX="8"
                        refY="5"
                        markerWidth="6"
                        markerHeight="6"
                        orient="auto"
                    >
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--vscode-charts-blue, #3794ff)" />
                    </marker>
                    <marker
                        id="arrow-table"
                        viewBox="0 0 10 10"
                        refX="8"
                        refY="5"
                        markerWidth="6"
                        markerHeight="6"
                        orient="auto"
                    >
                        <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--vscode-charts-orange, #d18616)" />
                    </marker>
                </defs>

                <g transform={`translate(${transform.tx},${transform.ty}) scale(${transform.scale})`}>
                    {layout.incomingNodes.map((node, idx) => (
                        <g key={`in-${node.item.source_doctype}-${node.item.fieldname}-${idx}`}>
                            <path
                                className={`fb-graph-edge fb-graph-edge-in ${node.item.is_custom ? 'fb-graph-edge-custom' : ''}`}
                                d={node.pathD}
                                markerEnd="url(#arrow-in)"
                            />
                            <g transform={`translate(${node.labelX},${node.labelY})`}>
                                <rect className="fb-graph-label-bg" width={node.labelWidth} height={18} />
                                <text className="fb-graph-label-text" x={7} y={12.5}>
                                    {node.labelText}
                                </text>
                            </g>
                            <g
                                className="fb-graph-node"
                                role="button"
                                tabIndex={0}
                                aria-label={`Re-center graph on ${node.item.source_doctype}`}
                                transform={`translate(${node.x},${node.y})`}
                                onClick={() => onCenter(node.item.source_doctype)}
                                onKeyDown={(e) => handleNodeKey(e, () => onCenter(node.item.source_doctype))}
                            >
                                <title>{`${node.item.source_doctype} (${node.item.app} · ${node.item.fieldname} · ${node.item.fieldtype})`}</title>
                                <rect className="fb-graph-node-rect" width={node.width} height={node.height} />
                                <rect
                                    x={0}
                                    y={6}
                                    width={4}
                                    height={node.height - 12}
                                    rx={2}
                                    fill="var(--vscode-charts-green, #3fb950)"
                                />
                                <text className="fb-graph-node-title" x={12} y={19}>
                                    {truncateCardTitle(node.item.source_doctype, 27)}
                                </text>
                                <text className="fb-graph-node-meta" x={12} y={35}>
                                    {truncateCardTitle(
                                        `${node.item.app} · ${node.item.fieldtype}${node.item.is_custom ? ' · Custom' : ''}`,
                                        34,
                                    )}
                                </text>
                            </g>
                        </g>
                    ))}

                    {layout.outgoingNodes.map((node, idx) => {
                        const isTable = node.item.fieldtype === 'Table' || node.item.fieldtype === 'Table MultiSelect';
                        const isDynamic = node.item.target_doctype.startsWith('Dynamic (');
                        const accentColor = isTable
                            ? 'var(--vscode-charts-orange, #d18616)'
                            : 'var(--vscode-charts-blue, #3794ff)';
                        return (
                            <g key={`out-${node.item.target_doctype}-${node.item.fieldname}-${idx}`}>
                                <path
                                    className={`fb-graph-edge ${isTable ? 'fb-graph-edge-table' : 'fb-graph-edge-out'} ${node.item.is_custom ? 'fb-graph-edge-custom' : ''}`}
                                    d={node.pathD}
                                    markerEnd={isTable ? 'url(#arrow-table)' : 'url(#arrow-out)'}
                                />
                                <g transform={`translate(${node.labelX},${node.labelY})`}>
                                    <rect className="fb-graph-label-bg" width={node.labelWidth} height={18} />
                                    <text className="fb-graph-label-text" x={7} y={12.5}>
                                        {node.labelText}
                                    </text>
                                </g>
                                <g
                                    className="fb-graph-node"
                                    role={isDynamic ? undefined : 'button'}
                                    tabIndex={isDynamic ? undefined : 0}
                                    aria-label={
                                        isDynamic ? undefined : `Re-center graph on ${node.item.target_doctype}`
                                    }
                                    transform={`translate(${node.x},${node.y})`}
                                    onClick={() => {
                                        if (!isDynamic) {
                                            onCenter(node.item.target_doctype);
                                        }
                                    }}
                                    onKeyDown={(e) => {
                                        if (!isDynamic) {
                                            handleNodeKey(e, () => onCenter(node.item.target_doctype));
                                        }
                                    }}
                                >
                                    <title>{`${node.item.target_doctype} (${node.item.fieldname} · ${node.item.fieldtype})`}</title>
                                    <rect className="fb-graph-node-rect" width={node.width} height={node.height} />
                                    <rect x={0} y={6} width={4} height={node.height - 12} rx={2} fill={accentColor} />
                                    <text className="fb-graph-node-title" x={12} y={19}>
                                        {truncateCardTitle(node.item.target_doctype, 27)}
                                    </text>
                                    <text className="fb-graph-node-meta" x={12} y={35}>
                                        {truncateCardTitle(
                                            `${node.item.fieldtype}${node.item.is_custom ? ' · Custom' : ''}`,
                                            34,
                                        )}
                                    </text>
                                </g>
                            </g>
                        );
                    })}

                    <g
                        className="fb-graph-node"
                        role="button"
                        tabIndex={0}
                        aria-label={`Open source file for ${center.doctype}`}
                        transform={`translate(${layout.centerX},${layout.centerY})`}
                        onClick={onOpenCenter}
                        onKeyDown={(e) => handleNodeKey(e, onOpenCenter)}
                    >
                        <title>{`Click to open source file for ${center.doctype}`}</title>
                        <rect
                            className="fb-graph-center-rect"
                            width={layout.centerWidth}
                            height={layout.centerHeight}
                        />
                        <text className="fb-graph-node-title" x={16} y={26}>
                            {truncateCardTitle(center.doctype, 28)}
                        </text>
                        <text className="fb-graph-node-meta" x={16} y={45}>
                            {truncateCardTitle(`${center.app} · ${center.module}`, 34)}
                        </text>
                        <text className="fb-graph-node-meta" x={16} y={66}>
                            Fields: {center.field_count} · Custom: {customTotal} · PS:{' '}
                            {customizations.property_setter_count ?? 0}
                        </text>
                        <text className="fb-graph-node-meta" x={16} y={85}>
                            Hooks: {customizations.doc_events_count ?? 0} ev · {customizations.override_count ?? 0} ov ·{' '}
                            {customizations.client_script_count ?? 0} js
                        </text>
                    </g>
                </g>
            </svg>

            {isEmpty ? (
                <div className="fb-graph-empty-overlay">
                    <EmptyState
                        title="No matching relationships"
                        detail={
                            hasActiveFilters
                                ? 'No edges match the current direction, kind, or search filters.'
                                : 'No Link, Table, or Dynamic Link edges are indexed for this DocType.'
                        }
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
            ) : null}

            <div className="fb-graph-legend">
                <span>
                    <span className="fb-graph-dot fb-graph-dot-in" />
                    Incoming Link
                </span>
                <span>
                    <span className="fb-graph-dot fb-graph-dot-out" />
                    Outgoing Link
                </span>
                <span>
                    <span className="fb-graph-dot fb-graph-dot-table" />
                    Child Table
                </span>
                <span>Drag to pan · Scroll to zoom · Click a node to re-center</span>
            </div>
        </div>
    );
}
