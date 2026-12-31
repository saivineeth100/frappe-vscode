import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
    FieldFilterMode,
    InspectorTab,
    type InspectorFieldFilters,
    type InspectorTabId,
    type InspectorWebviewAction,
    type TokenizedDocTypeInspectorPayload,
} from '../../src/views/doctype_inspector/protocol';
import { ViewLoadingSkeleton } from '../shared/UiPrimitives';
import type { VsCodeWebviewApi } from '../shared/vscode';
import { DocTypeInspectorApp } from './DocTypeInspectorApp';

interface PersistedInspectorUiState {
    readonly activeTab: InspectorTabId;
    readonly fieldFilters: InspectorFieldFilters;
}

function readInitialTab(): InspectorTabId {
    const raw = document.getElementById('root')?.dataset.initialTab;
    switch (raw) {
        case InspectorTab.Fields:
        case InspectorTab.Hooks:
        case InspectorTab.Files:
        case InspectorTab.Tests:
        case InspectorTab.Graph:
            return raw;
        default:
            return InspectorTab.Fields;
    }
}

function createDefaultState(): PersistedInspectorUiState {
    return {
        activeTab: readInitialTab(),
        fieldFilters: {
            mode: FieldFilterMode.Effective,
            query: '',
            requiredOnly: false,
            fieldtype: '',
        },
    };
}

interface InspectorProjectionMessage {
    readonly type: 'projection';
    readonly generation?: number;
    readonly payload: TokenizedDocTypeInspectorPayload;
}

export default function DocTypeInspectorShell({ vscode }: { vscode: VsCodeWebviewApi<PersistedInspectorUiState> }) {
    const [payload, setPayload] = useState<TokenizedDocTypeInspectorPayload | undefined>(undefined);
    const [uiState, setUiState] = useState<PersistedInspectorUiState>(() => {
        const saved = vscode.getState();
        const defaults = createDefaultState();
        if (!saved) {
            return defaults;
        }
        return {
            activeTab: saved.activeTab ?? defaults.activeTab,
            fieldFilters: { ...defaults.fieldFilters, ...(saved.fieldFilters ?? {}) },
        };
    });
    const generationRef = useRef<number>(0);

    const updateUi = useCallback(
        (next: PersistedInspectorUiState) => {
            setUiState(next);
            vscode.setState(next);
        },
        [vscode],
    );

    useEffect(() => {
        const handleMessage = (event: MessageEvent<unknown>) => {
            const msg = event.data as InspectorProjectionMessage | undefined;
            if (!msg || typeof msg !== 'object' || msg.type !== 'projection' || !msg.payload) {
                return;
            }
            if (typeof msg.generation === 'number') {
                if (msg.generation < generationRef.current) {
                    return;
                }
                generationRef.current = msg.generation;
            }
            setPayload(msg.payload);
        };

        window.addEventListener('message', handleMessage);
        vscode.postMessage({ type: 'ready' });
        return () => window.removeEventListener('message', handleMessage);
    }, [vscode]);

    const handleAction = useCallback(
        (action: InspectorWebviewAction) => {
            const generation = generationRef.current;
            switch (action.type) {
                case 'openFile':
                    vscode.postMessage({ type: 'openFile', generation, payload: { token: action.token } });
                    break;
                case 'compareSiteMetadata':
                case 'showDocTypeGraph':
                case 'openInDesk':
                case 'revealTests':
                case 'openDocTypeInspector':
                    vscode.postMessage({ type: action.type, generation, payload: { doctype: action.doctype } });
                    break;
            }
        },
        [vscode],
    );

    if (!payload) {
        return <ViewLoadingSkeleton label="Loading DocType Inspector…" />;
    }

    return (
        <DocTypeInspectorApp
            payload={payload}
            activeTab={uiState.activeTab}
            fieldFilters={uiState.fieldFilters}
            onSelectTab={(activeTab) => updateUi({ ...uiState, activeTab })}
            onFieldFiltersChange={(fieldFilters) => updateUi({ ...uiState, fieldFilters })}
            onAction={handleAction}
        />
    );
}
