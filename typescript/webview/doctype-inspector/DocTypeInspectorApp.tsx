import React, { useMemo, useState } from 'react';
import {
    FieldFilterMode,
    InspectorTab,
    type InspectorFieldFilters,
    type InspectorTabId,
    type InspectorWebviewAction,
    type TokenizedDocTypeInspectorPayload,
} from '../../src/views/doctype_inspector/protocol';
import { TabBar, type TabDescriptor } from '../shared/TabBar';
import { PillBadge, PillTone } from '../shared/UiPrimitives';
import { FieldsTab } from './components/FieldsTab';
import { FilesTab, TestsTab } from './components/FilesTab';
import { GraphSummaryTab } from './components/GraphSummaryTab';
import { HooksTab } from './components/HooksTab';

export interface DocTypeInspectorAppProps {
    readonly payload: TokenizedDocTypeInspectorPayload;
    readonly activeTab: InspectorTabId;
    readonly fieldFilters?: InspectorFieldFilters;
    readonly onSelectTab: (tab: InspectorTabId) => void;
    readonly onFieldFiltersChange?: (next: InspectorFieldFilters) => void;
    readonly onAction: (action: InspectorWebviewAction) => void;
}

const DEFAULT_FILTERS: InspectorFieldFilters = {
    mode: FieldFilterMode.Effective,
    query: '',
    requiredOnly: false,
    fieldtype: '',
};

export function DocTypeInspectorApp({
    payload,
    activeTab,
    fieldFilters,
    onSelectTab,
    onFieldFiltersChange,
    onAction,
}: DocTypeInspectorAppProps) {
    const [localFilters, setLocalFilters] = useState<InspectorFieldFilters>(fieldFilters ?? DEFAULT_FILTERS);
    const activeFilters = fieldFilters ?? localFilters;
    const setFilters = onFieldFiltersChange ?? setLocalFilters;

    const totalHooks = useMemo(
        () =>
            payload.tabs.hooks.docEvents.length +
            payload.tabs.hooks.overrideDocTypeClass.length +
            payload.tabs.hooks.extendDocTypeClass.length +
            payload.tabs.hooks.workflow.length +
            payload.tabs.hooks.clientScripts.length +
            payload.tabs.hooks.permissionHooks.length,
        [payload.tabs.hooks],
    );

    const totalGraphEdges = payload.tabs.graph.edges.length + payload.tabs.graph.incoming.length;

    const tabs: TabDescriptor<InspectorTabId>[] = [
        { id: InspectorTab.Fields, label: 'Fields', badge: payload.tabs.fields.length },
        {
            id: InspectorTab.Hooks,
            label: 'Hooks',
            badge: totalHooks,
            badgeWarn: payload.tabs.hooks.hasAmbiguousChain,
        },
        { id: InspectorTab.Files, label: 'Files', badge: payload.tabs.files.length },
        { id: InspectorTab.Tests, label: 'Tests', badge: payload.tabs.tests.length },
        { id: InspectorTab.Graph, label: 'Graph', badge: totalGraphEdges },
    ];

    const quickFiles = payload.tabs.files
        .filter((f) => f.openToken && (f.extension === 'PY' || f.extension === 'JS' || f.extension === 'JSON'))
        .slice(0, 3);

    const renderPanel = () => {
        switch (activeTab) {
            case InspectorTab.Fields:
                return (
                    <section id="tab-fields" role="tabpanel" aria-labelledby="btn-tab-fields">
                        <FieldsTab
                            fields={payload.tabs.fields}
                            propertyOverrides={payload.tabs.propertyOverrides}
                            filters={activeFilters}
                            onFiltersChange={setFilters}
                            onAction={onAction}
                        />
                    </section>
                );
            case InspectorTab.Hooks:
                return (
                    <section id="tab-hooks" role="tabpanel" aria-labelledby="btn-tab-hooks">
                        <HooksTab hooks={payload.tabs.hooks} onAction={onAction} />
                    </section>
                );
            case InspectorTab.Files:
                return (
                    <section id="tab-files" role="tabpanel" aria-labelledby="btn-tab-files">
                        <FilesTab files={payload.tabs.files} onAction={onAction} />
                    </section>
                );
            case InspectorTab.Tests:
                return (
                    <section id="tab-tests" role="tabpanel" aria-labelledby="btn-tab-tests">
                        <TestsTab doctype={payload.doctype} tests={payload.tabs.tests} onAction={onAction} />
                    </section>
                );
            case InspectorTab.Graph:
                return (
                    <section
                        id="tab-graph"
                        role="tabpanel"
                        aria-labelledby="btn-tab-graph"
                        aria-label="Relationship Graph List"
                    >
                        <GraphSummaryTab doctype={payload.doctype} graph={payload.tabs.graph} onAction={onAction} />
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
                            <h1>{payload.doctype}</h1>
                            {payload.isSubmittable ? <PillBadge tone={PillTone.Accent}>Submittable</PillBadge> : null}
                            {payload.isTable ? <PillBadge tone={PillTone.Warning}>Child Table</PillBadge> : null}
                            {payload.isSingle ? <PillBadge tone={PillTone.Success}>Single</PillBadge> : null}
                            <PillBadge tone={PillTone.Neutral}>Static Schema</PillBadge>
                        </div>
                        <div className="fb-muted">
                            {payload.appName} · {payload.module}
                            {payload.tabs.propertyOverrides > 0
                                ? ` · ${payload.tabs.propertyOverrides} property override${payload.tabs.propertyOverrides === 1 ? '' : 's'}`
                                : ''}
                        </div>
                    </div>

                    <div className="fb-header-controls">
                        <button
                            id="open-graph-btn"
                            type="button"
                            className="fb-btn fb-btn-sm"
                            onClick={() => onAction({ type: 'showDocTypeGraph', doctype: payload.doctype })}
                        >
                            Interactive Graph
                        </button>
                        <button
                            id="compare-live-btn"
                            type="button"
                            className="fb-btn fb-btn-secondary fb-btn-sm"
                            onClick={() => onAction({ type: 'compareSiteMetadata', doctype: payload.doctype })}
                        >
                            Compare with Live Site
                        </button>
                        <button
                            id="open-desk-btn"
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            onClick={() => onAction({ type: 'openInDesk', doctype: payload.doctype })}
                        >
                            Open in Desk
                        </button>
                        {quickFiles.map((file) => (
                            <button
                                key={file.openToken}
                                type="button"
                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                data-open-token={file.openToken}
                                onClick={() => onAction({ type: 'openFile', token: file.openToken! })}
                            >
                                .{file.extension.toLowerCase()}
                            </button>
                        ))}
                    </div>
                </div>

                <TabBar
                    tabs={tabs}
                    activeTab={activeTab}
                    onSelect={onSelectTab}
                    ariaLabel="DocType Inspector Tabs"
                    tabIdPrefix="btn-tab-"
                    panelIdPrefix="tab-"
                />
            </header>

            <main className="fb-main">{renderPanel()}</main>
        </div>
    );
}
