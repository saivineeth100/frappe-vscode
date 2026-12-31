import React from 'react';
import {
    WorkbenchMode,
    type CompareResultData,
    type EndpointPreparedData,
    type EndpointResponseData,
    type PeekResultData,
    type PreparedEndpointTicket,
    type SiteWorkbenchInitialState,
} from '../../src/views/site_workbench/protocol';
import { TabBar, type TabDescriptor } from '../shared/TabBar';
import { StatusBadge } from '../shared/UiPrimitives';
import { EndpointWorkbenchTab, type PrepareEndpointParams } from './components/EndpointWorkbenchTab';
import { MetadataDiffTab } from './components/MetadataDiffTab';
import { RecordPeekerTab, type RunPeekParams } from './components/RecordPeekerTab';

export interface SiteWorkbenchAppProps {
    readonly initialState: SiteWorkbenchInitialState;
    readonly activeMode: WorkbenchMode;
    readonly onModeChange: (mode: WorkbenchMode) => void;
    readonly peekResult?: PeekResultData;
    readonly peekStart: number;
    readonly compareResult?: CompareResultData;
    readonly preparedTicket?: PreparedEndpointTicket;
    readonly preparedError?: EndpointPreparedData;
    readonly endpointResponse?: EndpointResponseData;
    readonly onInvalidateTicket?: () => void;
    readonly onRunPeek: (params: RunPeekParams) => void;
    readonly onRunCompare: (doctype: string) => void;
    readonly onPrepareEndpoint: (params: PrepareEndpointParams) => void;
    readonly onSendEndpoint: (ticket: PreparedEndpointTicket, authHeader?: string) => void;
}

const WORKBENCH_TABS: readonly TabDescriptor<WorkbenchMode>[] = [
    { id: WorkbenchMode.Peek, label: 'Record Peeker' },
    { id: WorkbenchMode.Compare, label: 'Metadata Diff' },
    { id: WorkbenchMode.Endpoint, label: 'HTTP Endpoint' },
];

export function SiteWorkbenchApp({
    initialState,
    activeMode,
    onModeChange,
    peekResult,
    peekStart,
    compareResult,
    preparedTicket,
    preparedError,
    endpointResponse,
    onInvalidateTicket,
    onRunPeek,
    onRunCompare,
    onPrepareEndpoint,
    onSendEndpoint,
}: SiteWorkbenchAppProps) {
    const renderPanel = () => {
        switch (activeMode) {
            case WorkbenchMode.Peek:
                return (
                    <section id="panel-peek" role="tabpanel" aria-labelledby="tab-btn-peek">
                        <RecordPeekerTab
                            key={`peek-${initialState.doctype}`}
                            initialDocType={initialState.doctype}
                            peekResult={peekResult}
                            peekStart={peekStart}
                            onRunPeek={onRunPeek}
                        />
                    </section>
                );
            case WorkbenchMode.Compare:
                return (
                    <section id="panel-compare" role="tabpanel" aria-labelledby="tab-btn-compare">
                        <MetadataDiffTab
                            key={`cmp-${initialState.doctype}`}
                            initialDocType={initialState.doctype}
                            compareResult={compareResult}
                            onRunCompare={onRunCompare}
                        />
                    </section>
                );
            case WorkbenchMode.Endpoint:
                return (
                    <section id="panel-endpoint" role="tabpanel" aria-labelledby="tab-btn-endpoint">
                        <EndpointWorkbenchTab
                            key={`ep-${initialState.origin}-${initialState.endpoint}`}
                            initialOrigin={initialState.origin}
                            initialEndpoint={initialState.endpoint}
                            preparedTicket={preparedTicket}
                            preparedError={preparedError}
                            endpointResponse={endpointResponse}
                            onInvalidateTicket={onInvalidateTicket}
                            onPrepareEndpoint={onPrepareEndpoint}
                            onSendEndpoint={onSendEndpoint}
                        />
                    </section>
                );
        }
    };

    return (
        <div className="fb-shell">
            <header className="fb-header">
                <div className="fb-header-top">
                    <div className="fb-stack" style={{ gap: '4px' }}>
                        <div className="fb-brand">
                            <h1>Frappe Live-Site Workbench</h1>
                            {initialState.site ? (
                                <StatusBadge status="active" label={`Site: ${initialState.site}`} />
                            ) : (
                                <StatusBadge status="warning" label="No Site Selected" />
                            )}
                        </div>
                        <div className="fb-muted">
                            Explicit user confirmation &amp; server permissions enforced · Never writes to the static
                            SQLite index
                        </div>
                    </div>
                </div>

                <TabBar
                    tabs={WORKBENCH_TABS}
                    activeTab={activeMode}
                    onSelect={onModeChange}
                    ariaLabel="Workbench Views"
                    tabIdPrefix="tab-btn-"
                    panelIdPrefix="panel-"
                />
            </header>

            <main className="fb-main">{renderPanel()}</main>
        </div>
    );
}
