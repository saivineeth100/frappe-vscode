import React, { useMemo, useState } from 'react';
import {
    DashboardActionKind,
    DashboardDb,
    DashboardTab,
    type DashboardTabId,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from '../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../src/views/bench_dashboard/state';
import { ActivityStrip } from './components/ActivityStrip';
import { AppsTab } from './components/AppsTab';
import { CommandsTab } from './components/CommandsTab';
import { Header } from './components/Header';
import { HealthTab } from './components/HealthTab';
import { MaintenanceTab } from './components/MaintenanceTab';
import { OverviewTab } from './components/OverviewTab';
import { ProcessesTab } from './components/ProcessesTab';
import { SitesTab } from './components/SitesTab';
import { TabBar, type TabDescriptor } from '../shared/TabBar';
import {
    createDefaultUiState,
    type ActionDispatcher,
    type FieldValidator,
    type PersistedDashboardUiState,
} from './types';

export interface BenchDashboardAppProps {
    readonly state: BenchDashboardState;
    readonly initialTab?: DashboardTabId;
    readonly initialSelectedSite?: string;
    readonly uiState?: PersistedDashboardUiState;
    readonly onUiStateChange?: (next: PersistedDashboardUiState) => void;
    readonly onAction: ActionDispatcher;
    readonly onValidate?: FieldValidator;
    readonly latestFormResult?: FormResultPayload;
    readonly onDismissFormResult?: () => void;
    readonly validations?: Readonly<Partial<Record<ValidateFieldName, ValidateResultPayload>>>;
}

export function BenchDashboardApp({
    state,
    initialTab,
    initialSelectedSite,
    uiState: controlledUi,
    onUiStateChange,
    onAction,
    onValidate,
    latestFormResult,
    onDismissFormResult,
    validations = {},
}: BenchDashboardAppProps) {
    const [uncontrolledUi, setUncontrolledUi] = useState<PersistedDashboardUiState>(() =>
        createDefaultUiState(
            initialTab ?? state.initialTab ?? DashboardTab.Overview,
            initialSelectedSite ?? state.initialSite ?? state.activeSite,
            state.defaultDbType ?? DashboardDb.Mariadb,
        ),
    );

    const ui = controlledUi ?? uncontrolledUi;
    const updateUi = (patch: Partial<PersistedDashboardUiState>) => {
        const next: PersistedDashboardUiState = { ...ui, ...patch };
        if (onUiStateChange) {
            onUiStateChange(next);
        } else {
            setUncontrolledUi(next);
        }
    };

    const unhealthyCount = useMemo(
        () => state.healthChecks.filter((c) => c.status === 'unhealthy' || c.status === 'denied').length,
        [state.healthChecks],
    );
    const activeProcessCount = useMemo(
        () =>
            state.processes.filter((p) => p.status !== 'stopped').length +
            (state.externalServerDetected && !state.processes.some((p) => p.operation === 'start' && p.owned !== false)
                ? 1
                : 0),
        [state.processes, state.externalServerDetected],
    );

    const tabs: readonly TabDescriptor<DashboardTabId>[] = useMemo(
        () => [
            { id: DashboardTab.Overview, label: 'Overview' },
            { id: DashboardTab.Sites, label: 'Sites', badge: state.availableSites.length },
            { id: DashboardTab.Apps, label: 'Apps', badge: state.apps.length },
            { id: DashboardTab.Processes, label: 'Processes', badge: activeProcessCount },
            { id: DashboardTab.Maintenance, label: 'Maintenance' },
            { id: DashboardTab.Commands, label: 'Commands', badge: state.commands?.length ?? 0 },
            { id: DashboardTab.Health, label: 'Health', badge: unhealthyCount, badgeWarn: unhealthyCount > 0 },
        ],
        [state.availableSites.length, state.apps.length, activeProcessCount, state.commands?.length, unhealthyCount],
    );

    const handleNavigate = (tab: DashboardTabId, site?: string) => {
        updateUi({ activeTab: tab, ...(site ? { selectedSite: site } : {}) });
    };

    const renderBody = () => {
        if (state.viewState === 'loading' && !state.benchRoot) {
            return (
                <div className="fb-empty-state" role="status">
                    <span className="fb-spinner" aria-hidden="true" style={{ marginRight: 8 }} />
                    {state.statusMessage ?? 'Loading Bench state…'}
                </div>
            );
        }
        if (state.viewState === 'unavailable') {
            return (
                <div className="fb-empty-state" role="status">
                    <p style={{ marginTop: 0 }}>
                        <strong>Bench Dashboard unavailable</strong>
                    </p>
                    <p>{state.statusMessage ?? 'No Frappe Bench detected in this workspace.'}</p>
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        onClick={() => onAction({ kind: DashboardActionKind.Refresh })}
                    >
                        Retry
                    </button>
                </div>
            );
        }
        if (state.viewState === 'empty') {
            return (
                <div className="fb-empty-state" role="status">
                    {state.statusMessage ?? 'This Bench workspace currently has no sites or apps.'}
                </div>
            );
        }

        return (
            <>
                {state.statusMessage ? (
                    <div className="fb-banner" role="status">
                        <span>{state.statusMessage}</span>
                    </div>
                ) : null}

                <section id={`panel-${ui.activeTab}`} role="tabpanel" aria-labelledby={`tab-${ui.activeTab}`}>
                    {ui.activeTab === DashboardTab.Overview ? (
                        <OverviewTab state={state} onAction={onAction} onNavigate={handleNavigate} />
                    ) : null}
                    {ui.activeTab === DashboardTab.Sites ? (
                        <SitesTab
                            state={state}
                            ui={ui}
                            onUpdateUi={updateUi}
                            onAction={onAction}
                            onValidate={onValidate}
                            latestFormResult={latestFormResult}
                            validations={validations}
                            onDismissResult={onDismissFormResult}
                        />
                    ) : null}
                    {ui.activeTab === DashboardTab.Apps ? (
                        <AppsTab
                            state={state}
                            ui={ui}
                            onUpdateUi={updateUi}
                            onAction={onAction}
                            onValidate={onValidate}
                            latestFormResult={latestFormResult}
                            validations={validations}
                            onDismissResult={onDismissFormResult}
                        />
                    ) : null}
                    {ui.activeTab === DashboardTab.Processes ? (
                        <ProcessesTab state={state} onAction={onAction} />
                    ) : null}
                    {ui.activeTab === DashboardTab.Maintenance ? (
                        <MaintenanceTab
                            state={state}
                            ui={ui}
                            onUpdateUi={updateUi}
                            onAction={onAction}
                            latestFormResult={latestFormResult}
                            onDismissResult={onDismissFormResult}
                        />
                    ) : null}
                    {ui.activeTab === DashboardTab.Commands ? (
                        <CommandsTab state={state} ui={ui} onUpdateUi={updateUi} onAction={onAction} />
                    ) : null}
                    {ui.activeTab === DashboardTab.Health ? <HealthTab state={state} onAction={onAction} /> : null}
                </section>
            </>
        );
    };

    return (
        <div className="fb-shell">
            <header className="fb-header">
                <Header state={state} onAction={onAction} />
                <TabBar
                    tabs={tabs}
                    activeTab={ui.activeTab}
                    onSelect={(tab) => updateUi({ activeTab: tab })}
                    ariaLabel="Bench Dashboard Sections"
                />
            </header>

            <main className="fb-main">{renderBody()}</main>

            <ActivityStrip
                entries={state.activity ?? []}
                expanded={ui.activityExpanded}
                onToggleExpanded={() => updateUi({ activityExpanded: !ui.activityExpanded })}
                onAction={onAction}
            />
        </div>
    );
}
