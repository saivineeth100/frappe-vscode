import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
    createDefaultGraphUiState,
    GraphEdgeKind,
    GraphViewMode,
    type GraphUiState,
    type TokenizedDocTypeGraphPayload,
} from '../../src/views/doctype_graph/protocol';
import { ViewLoadingSkeleton } from '../shared/UiPrimitives';
import type { VsCodeWebviewApi } from '../shared/vscode';
import { DocTypeGraphApp } from './DocTypeGraphApp';

interface GraphMessage {
    readonly type: 'graph';
    readonly generation?: number;
    readonly payload: TokenizedDocTypeGraphPayload;
}

export default function DocTypeGraphShell({ vscode }: { vscode: VsCodeWebviewApi<GraphUiState> }) {
    const [graphData, setGraphData] = useState<TokenizedDocTypeGraphPayload | undefined>(undefined);
    const [uiState, setUiState] = useState<GraphUiState>(() => {
        const saved = vscode.getState();
        const defaults = createDefaultGraphUiState();
        if (!saved) {
            return defaults;
        }
        return {
            viewMode: saved.viewMode === GraphViewMode.List ? GraphViewMode.List : GraphViewMode.Graph,
            showIncoming: saved.showIncoming !== false,
            showOutgoing: saved.showOutgoing !== false,
            customOnly: Boolean(saved.customOnly),
            kindFilter:
                saved.kindFilter === GraphEdgeKind.Link ||
                saved.kindFilter === GraphEdgeKind.Table ||
                saved.kindFilter === GraphEdgeKind.DynamicLink
                    ? saved.kindFilter
                    : GraphEdgeKind.All,
            searchQuery: typeof saved.searchQuery === 'string' ? saved.searchQuery : '',
        };
    });
    const generationRef = useRef<number>(0);

    const updateUi = useCallback(
        (next: GraphUiState) => {
            setUiState(next);
            vscode.setState(next);
        },
        [vscode],
    );

    useEffect(() => {
        const handleMessage = (event: MessageEvent<unknown>) => {
            const msg = event.data as GraphMessage | undefined;
            if (!msg || typeof msg !== 'object' || msg.type !== 'graph' || !msg.payload) {
                return;
            }
            if (typeof msg.generation === 'number') {
                if (msg.generation < generationRef.current) {
                    return;
                }
                generationRef.current = msg.generation;
            }
            setGraphData(msg.payload);
        };

        window.addEventListener('message', handleMessage);
        vscode.postMessage({ type: 'ready' });
        return () => window.removeEventListener('message', handleMessage);
    }, [vscode]);

    const handleCenter = useCallback(
        (doctype: string) => {
            vscode.postMessage({
                type: 'center',
                generation: generationRef.current,
                payload: { doctype },
            });
        },
        [vscode],
    );

    const handleOpenPath = useCallback(
        (token: string, extensions: string[]) => {
            vscode.postMessage({
                type: 'openPath',
                generation: generationRef.current,
                payload: { token, extensions },
            });
        },
        [vscode],
    );

    const handleInspectDocType = useCallback(
        (doctype: string) => {
            vscode.postMessage({
                type: 'openInspector',
                generation: generationRef.current,
                payload: { doctype },
            });
        },
        [vscode],
    );

    if (!graphData) {
        return <ViewLoadingSkeleton label="Loading DocType Relationship Graph…" />;
    }

    return (
        <DocTypeGraphApp
            graphData={graphData}
            uiState={uiState}
            onUiStateChange={updateUi}
            onCenter={handleCenter}
            onOpenPath={handleOpenPath}
            onInspectDocType={handleInspectDocType}
        />
    );
}
