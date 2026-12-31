import React, { useMemo, useState } from 'react';
import {
    createDefaultGraphUiState,
    filterGraphEdges,
    GraphEdgeKind,
    GraphViewMode,
    LIST_DIRECTION_CAP,
    MAX_GRAPH_EDGES,
    MAX_GRAPH_NODES,
    SVG_DIRECTION_CAP,
    type GraphUiState,
    type TokenizedDocTypeGraphPayload,
} from '../../src/views/doctype_graph/protocol';
import { PillBadge, PillTone } from '../shared/UiPrimitives';
import { GraphCanvas, type GraphViewportTransform } from './components/GraphCanvas';
import { GraphListView } from './components/GraphListView';

export interface DocTypeGraphAppProps {
    readonly graphData: TokenizedDocTypeGraphPayload;
    readonly uiState: GraphUiState;
    readonly onUiStateChange: (next: GraphUiState) => void;
    readonly onCenter: (doctype: string) => void;
    readonly onOpenPath: (token: string, extensions: string[]) => void;
    readonly onInspectDocType: (doctype: string) => void;
}

const DEFAULT_TRANSFORM: GraphViewportTransform = { tx: 0, ty: 0, scale: 1 };

export function DocTypeGraphApp({
    graphData,
    uiState,
    onUiStateChange,
    onCenter,
    onOpenPath,
    onInspectDocType,
}: DocTypeGraphAppProps) {
    const [transform, setTransform] = useState<GraphViewportTransform>(DEFAULT_TRANSFORM);

    const { center, customizations, counts } = graphData;
    const customTotal = useMemo(
        () => Object.values(customizations.custom_fields_by_app ?? {}).reduce((a, b) => a + b, 0),
        [customizations],
    );

    const filteredIn = useMemo(
        () => (uiState.showIncoming ? filterGraphEdges(graphData.incoming, (x) => x.source_doctype, uiState) : []),
        [graphData.incoming, uiState],
    );
    const filteredOut = useMemo(
        () => (uiState.showOutgoing ? filterGraphEdges(graphData.outgoing, (x) => x.target_doctype, uiState) : []),
        [graphData.outgoing, uiState],
    );

    const svgTruncated = filteredIn.length > SVG_DIRECTION_CAP || filteredOut.length > SVG_DIRECTION_CAP;
    const listTruncated = filteredIn.length > LIST_DIRECTION_CAP || filteredOut.length > LIST_DIRECTION_CAP;
    const showPartialBanner = Boolean(counts.truncated || svgTruncated || listTruncated);

    const hasActiveFilters =
        !uiState.showIncoming ||
        !uiState.showOutgoing ||
        uiState.customOnly ||
        uiState.kindFilter !== GraphEdgeKind.All ||
        uiState.searchQuery.trim().length > 0;

    const resetFilters = () =>
        onUiStateChange({
            ...createDefaultGraphUiState(),
            viewMode: uiState.viewMode,
        });

    const zoomBy = (factor: number) => {
        setTransform((prev) => ({
            ...prev,
            scale: Math.min(2.5, Math.max(0.35, Number((prev.scale * factor).toFixed(2)))),
        }));
    };

    const resetView = () => setTransform(DEFAULT_TRANSFORM);

    return (
        <div className="fb-graph-shell">
            <header className="fb-graph-header">
                <div className="fb-space-between">
                    <div className="fb-stack" style={{ gap: '3px', minWidth: 0 }}>
                        <div className="fb-brand">
                            <h1>{center.doctype}</h1>
                            {center.is_submittable ? <PillBadge tone={PillTone.Accent}>Submittable</PillBadge> : null}
                            {center.istable ? <PillBadge tone={PillTone.Warning}>Child Table</PillBadge> : null}
                            {center.issingle ? <PillBadge tone={PillTone.Success}>Single</PillBadge> : null}
                            {center.is_tree ? <PillBadge tone={PillTone.Neutral}>Tree</PillBadge> : null}
                        </div>
                        <div className="fb-muted">
                            {center.app} · {center.module} · {center.field_count} fields · {customTotal} custom ·{' '}
                            {customizations.doc_events_count ?? 0} doc_events · {customizations.override_count ?? 0}{' '}
                            overrides
                        </div>
                    </div>

                    <div className="fb-header-controls">
                        <div className="fb-segmented" role="group" aria-label="Graph display mode">
                            <button
                                id="btn-mode-graph"
                                type="button"
                                className="fb-seg-btn"
                                aria-pressed={uiState.viewMode === GraphViewMode.Graph}
                                onClick={() => onUiStateChange({ ...uiState, viewMode: GraphViewMode.Graph })}
                            >
                                Graph
                            </button>
                            <button
                                id="btn-mode-list"
                                type="button"
                                className="fb-seg-btn"
                                aria-pressed={uiState.viewMode === GraphViewMode.List}
                                onClick={() => onUiStateChange({ ...uiState, viewMode: GraphViewMode.List })}
                            >
                                List ({filteredIn.length + filteredOut.length})
                            </button>
                        </div>

                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary fb-btn-sm"
                            onClick={() => onInspectDocType(center.doctype)}
                        >
                            Inspect DocType
                        </button>

                        {center.openToken ? (
                            <div className="fb-toolbar-group">
                                <button
                                    id="btn-open-py"
                                    type="button"
                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                    onClick={() => onOpenPath(center.openToken!, ['.py'])}
                                >
                                    .py
                                </button>
                                <button
                                    id="btn-open-js"
                                    type="button"
                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                    onClick={() => onOpenPath(center.openToken!, ['.js'])}
                                >
                                    .js
                                </button>
                                <button
                                    id="btn-open-json"
                                    type="button"
                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                    onClick={() => onOpenPath(center.openToken!, ['.json'])}
                                >
                                    .json
                                </button>
                            </div>
                        ) : null}
                    </div>
                </div>

                <div className="fb-graph-subbar">
                    <div className="fb-toolbar-group" style={{ flex: '1 1 320px' }}>
                        <div className="fb-search-wrap" style={{ maxWidth: '280px' }}>
                            <input
                                id="inp-search"
                                type="search"
                                className="fb-input"
                                value={uiState.searchQuery}
                                onChange={(e) => onUiStateChange({ ...uiState, searchQuery: e.target.value })}
                                placeholder="Filter nodes or fields…"
                                aria-label="Search graph"
                            />
                            {uiState.searchQuery ? (
                                <button
                                    type="button"
                                    className="fb-search-clear"
                                    aria-label="Clear graph search"
                                    onClick={() => onUiStateChange({ ...uiState, searchQuery: '' })}
                                >
                                    ×
                                </button>
                            ) : null}
                        </div>

                        <select
                            id="sel-kind"
                            className="fb-select"
                            aria-label="Filter edge kind"
                            value={uiState.kindFilter}
                            onChange={(e) =>
                                onUiStateChange({ ...uiState, kindFilter: e.target.value as GraphEdgeKind })
                            }
                        >
                            <option value={GraphEdgeKind.All}>All Kinds</option>
                            <option value={GraphEdgeKind.Link}>Link</option>
                            <option value={GraphEdgeKind.Table}>Table</option>
                            <option value={GraphEdgeKind.DynamicLink}>Dynamic Link</option>
                        </select>

                        <button
                            id="btn-in"
                            type="button"
                            className={`fb-btn fb-btn-sm ${uiState.showIncoming ? '' : 'fb-btn-ghost'}`}
                            aria-pressed={uiState.showIncoming}
                            onClick={() => onUiStateChange({ ...uiState, showIncoming: !uiState.showIncoming })}
                        >
                            Incoming ({graphData.incoming.length})
                        </button>
                        <button
                            id="btn-out"
                            type="button"
                            className={`fb-btn fb-btn-sm ${uiState.showOutgoing ? '' : 'fb-btn-ghost'}`}
                            aria-pressed={uiState.showOutgoing}
                            onClick={() => onUiStateChange({ ...uiState, showOutgoing: !uiState.showOutgoing })}
                        >
                            Outgoing ({graphData.outgoing.length})
                        </button>
                        <button
                            id="btn-custom"
                            type="button"
                            className={`fb-btn fb-btn-sm ${uiState.customOnly ? '' : 'fb-btn-ghost'}`}
                            aria-pressed={uiState.customOnly}
                            onClick={() => onUiStateChange({ ...uiState, customOnly: !uiState.customOnly })}
                        >
                            Custom Only
                        </button>
                    </div>

                    {uiState.viewMode === GraphViewMode.Graph ? (
                        <div className="fb-toolbar-group" aria-label="Zoom controls">
                            <button
                                type="button"
                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                aria-label="Zoom out"
                                onClick={() => zoomBy(0.85)}
                            >
                                −
                            </button>
                            <span className="fb-zoom-readout">{Math.round(transform.scale * 100)}%</span>
                            <button
                                type="button"
                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                aria-label="Zoom in"
                                onClick={() => zoomBy(1.15)}
                            >
                                +
                            </button>
                            <button type="button" className="fb-btn fb-btn-ghost fb-btn-sm" onClick={resetView}>
                                Fit
                            </button>
                            <button
                                id="btn-reset"
                                type="button"
                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                onClick={resetView}
                            >
                                Reset
                            </button>
                        </div>
                    ) : null}
                </div>
            </header>

            {showPartialBanner ? (
                <div
                    id="partial-banner"
                    className="fb-banner fb-banner-warning"
                    role="status"
                    style={{ margin: '8px 16px 0' }}
                >
                    <span>
                        Partial graph view (bounded to {counts.maxNodes || MAX_GRAPH_NODES} nodes /{' '}
                        {counts.maxEdges || MAX_GRAPH_EDGES} edges): SVG shows{' '}
                        {Math.min(filteredIn.length, SVG_DIRECTION_CAP)}/{counts.totalIncoming ?? filteredIn.length}{' '}
                        incoming, {Math.min(filteredOut.length, SVG_DIRECTION_CAP)}/
                        {counts.totalOutgoing ?? filteredOut.length} outgoing.
                    </span>
                    {uiState.viewMode === GraphViewMode.Graph ? (
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary fb-btn-sm"
                            onClick={() => onUiStateChange({ ...uiState, viewMode: GraphViewMode.List })}
                        >
                            Switch to List View
                        </button>
                    ) : null}
                </div>
            ) : null}

            {uiState.viewMode === GraphViewMode.Graph ? (
                <GraphCanvas
                    center={center}
                    customizations={customizations}
                    incoming={filteredIn.slice(0, SVG_DIRECTION_CAP)}
                    outgoing={filteredOut.slice(0, SVG_DIRECTION_CAP)}
                    transform={transform}
                    onTransformChange={setTransform}
                    onCenter={(dt) => {
                        setTransform(DEFAULT_TRANSFORM);
                        onCenter(dt);
                    }}
                    onOpenCenter={() => {
                        if (center.openToken) {
                            onOpenPath(center.openToken, ['.py', '.js', '.json']);
                        }
                    }}
                    onResetFilters={resetFilters}
                    hasActiveFilters={hasActiveFilters}
                />
            ) : (
                <GraphListView
                    incoming={filteredIn}
                    outgoing={filteredOut}
                    onCenter={onCenter}
                    onResetFilters={resetFilters}
                    hasActiveFilters={hasActiveFilters}
                />
            )}
        </div>
    );
}
