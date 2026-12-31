import React, { useCallback, useEffect, useState } from 'react';
import {
    applyPeekResultPagination,
    WorkbenchMode,
    type CompareResultData,
    type EndpointPreparedData,
    type EndpointResponseData,
    type PeekPaginationState,
    type PeekResultData,
    type PreparedEndpointTicket,
    type SiteWorkbenchInitialState,
} from '../../src/views/site_workbench/protocol';
import type { VsCodeWebviewApi } from '../shared/vscode';
import type { PrepareEndpointParams } from './components/EndpointWorkbenchTab';
import type { RunPeekParams } from './components/RecordPeekerTab';
import { SiteWorkbenchApp } from './SiteWorkbenchApp';

interface PersistedWorkbenchState {
    readonly activeMode: WorkbenchMode;
}

function parseMode(raw: string | undefined): WorkbenchMode | undefined {
    if (raw === WorkbenchMode.Peek || raw === WorkbenchMode.Compare || raw === WorkbenchMode.Endpoint) {
        return raw;
    }
    return undefined;
}

function readBootInitialState(): SiteWorkbenchInitialState {
    const ds = document.getElementById('root')?.dataset;
    return {
        activeMode: parseMode(ds?.initialMode) ?? WorkbenchMode.Peek,
        site: ds?.site ?? '',
        doctype: ds?.doctype ?? '',
        endpoint: ds?.endpoint ?? '',
        origin: ds?.origin ?? 'http://localhost:8000',
    };
}

export default function SiteWorkbenchShell({ vscode }: { vscode: VsCodeWebviewApi<PersistedWorkbenchState> }) {
    const [initialState, setInitialState] = useState<SiteWorkbenchInitialState>(() => readBootInitialState());
    const [activeMode, setActiveMode] = useState<WorkbenchMode>(() => {
        const boot = readBootInitialState();
        const saved = vscode.getState();
        return boot.activeMode || saved?.activeMode || WorkbenchMode.Peek;
    });
    const [peekPagination, setPeekPagination] = useState<PeekPaginationState>({
        peekStart: 0,
        pendingPeekStart: null,
    });
    const [peekResult, setPeekResult] = useState<PeekResultData | undefined>(undefined);
    const [compareResult, setCompareResult] = useState<CompareResultData | undefined>(undefined);
    const [preparedTicket, setPreparedTicket] = useState<PreparedEndpointTicket | undefined>(undefined);
    const [preparedError, setPreparedError] = useState<EndpointPreparedData | undefined>(undefined);
    const [endpointResponse, setEndpointResponse] = useState<EndpointResponseData | undefined>(undefined);

    const handleModeChange = useCallback(
        (mode: WorkbenchMode) => {
            setActiveMode(mode);
            vscode.setState({ activeMode: mode });
            vscode.postMessage({ type: 'switchMode', payload: { mode } });
        },
        [vscode],
    );

    useEffect(() => {
        const handleMessage = (event: MessageEvent<unknown>) => {
            const msg = event.data as Record<string, unknown> | undefined;
            if (!msg || typeof msg !== 'object' || typeof msg.type !== 'string') {
                return;
            }
            switch (msg.type) {
                case 'init': {
                    const next = msg.data as SiteWorkbenchInitialState | undefined;
                    if (!next) {
                        return;
                    }
                    setInitialState(next);
                    const explicit = parseMode(next.activeMode);
                    if (explicit) {
                        setActiveMode(explicit);
                        vscode.setState({ activeMode: explicit });
                    }
                    return;
                }
                case 'peekResult': {
                    const data = msg.data as PeekResultData | undefined;
                    setPeekPagination((prev) => applyPeekResultPagination(prev, data));
                    setPeekResult(data);
                    return;
                }
                case 'compareResult': {
                    setCompareResult(msg.data as CompareResultData | undefined);
                    return;
                }
                case 'endpointPrepared': {
                    const data = msg.data as EndpointPreparedData | undefined;
                    const body = typeof msg.body === 'string' ? msg.body : '';
                    if (data?.ok && data.confirmation_id && data.url) {
                        setPreparedError(undefined);
                        setPreparedTicket({
                            confirmationId: data.confirmation_id,
                            url: data.url,
                            method: data.method === 'GET' ? 'GET' : 'POST',
                            site: data.site ?? '',
                            dottedEndpoint: data.dotted_endpoint ?? '',
                            resolvedEndpoint: data.resolved_endpoint || undefined,
                            body,
                        });
                    } else {
                        setPreparedTicket(undefined);
                        setPreparedError(data);
                    }
                    return;
                }
                case 'endpointResponse': {
                    setEndpointResponse(msg.data as EndpointResponseData | undefined);
                    return;
                }
            }
        };

        window.addEventListener('message', handleMessage);
        vscode.postMessage({ type: 'ready' });
        return () => window.removeEventListener('message', handleMessage);
    }, [vscode]);

    const handleRunPeek = useCallback(
        (params: RunPeekParams) => {
            setPeekPagination((prev) => ({ ...prev, pendingPeekStart: params.start }));
            vscode.postMessage({ type: 'runPeek', payload: params });
        },
        [vscode],
    );

    const handleRunCompare = useCallback(
        (doctype: string) => {
            vscode.postMessage({ type: 'runCompare', payload: { doctype } });
        },
        [vscode],
    );

    const handlePrepareEndpoint = useCallback(
        (params: PrepareEndpointParams) => {
            vscode.postMessage({ type: 'prepareEndpoint', payload: params });
        },
        [vscode],
    );

    const handleSendEndpoint = useCallback(
        (ticket: PreparedEndpointTicket, authHeader?: string) => {
            setPreparedTicket(undefined);
            vscode.postMessage({
                type: 'sendEndpoint',
                payload: { ...ticket, authHeader },
            });
        },
        [vscode],
    );

    return (
        <SiteWorkbenchApp
            initialState={initialState}
            activeMode={activeMode}
            onModeChange={handleModeChange}
            peekResult={peekResult}
            peekStart={peekPagination.peekStart}
            compareResult={compareResult}
            preparedTicket={preparedTicket}
            preparedError={preparedError}
            endpointResponse={endpointResponse}
            onInvalidateTicket={() => setPreparedTicket(undefined)}
            onRunPeek={handleRunPeek}
            onRunCompare={handleRunCompare}
            onPrepareEndpoint={handlePrepareEndpoint}
            onSendEndpoint={handleSendEndpoint}
        />
    );
}
