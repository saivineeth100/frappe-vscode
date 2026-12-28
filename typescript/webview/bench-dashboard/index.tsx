import React, { useCallback, useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
    DashboardActionKind,
    type DashboardAction,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from '../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../src/views/bench_dashboard/state';
import { BenchDashboardApp } from './App';
import {
    createDefaultUiState,
    type HostToWebviewMessage,
    type PersistedDashboardUiState,
    type VsCodeWebviewApi,
} from './types';

declare function acquireVsCodeApi(): VsCodeWebviewApi;

const INITIAL_STATE: BenchDashboardState = {
    viewState: 'loading',
    generation: 0,
    availableSites: [],
    processes: [],
    apps: [],
    healthChecks: [],
    statusMessage: 'Loading Bench state…',
};

function BenchDashboardShell({ vscode }: { vscode: VsCodeWebviewApi }) {
    const [dashboardState, setDashboardState] = useState<BenchDashboardState>(INITIAL_STATE);
    const [uiState, setUiState] = useState<PersistedDashboardUiState>(() => {
        const saved = vscode.getState();
        return saved ? { ...createDefaultUiState(), ...saved } : createDefaultUiState();
    });
    const [latestFormResult, setLatestFormResult] = useState<FormResultPayload | undefined>(undefined);
    const [validations, setValidations] = useState<Partial<Record<ValidateFieldName, ValidateResultPayload>>>({});

    const generationRef = useRef<number>(0);
    const validateTimers = useRef<Partial<Record<ValidateFieldName, number>>>({});
    const reqCounter = useRef<number>(0);

    const persistUi = useCallback(
        (next: PersistedDashboardUiState) => {
            setUiState(next);
            vscode.setState(next);
        },
        [vscode],
    );

    useEffect(() => {
        const handleMessage = (event: MessageEvent<unknown>) => {
            const msg = event.data as HostToWebviewMessage | undefined;
            if (!msg || typeof msg !== 'object' || typeof msg.type !== 'string') {
                return;
            }
            if (msg.type === 'projection') {
                generationRef.current = msg.generation;
                setDashboardState(msg.payload);
                if (msg.payload.defaultDbType) {
                    setUiState((prev) => {
                        if (prev.newSiteDraft.siteName.trim().length > 0) {
                            return prev;
                        }
                        const updated: PersistedDashboardUiState = {
                            ...prev,
                            newSiteDraft: { ...prev.newSiteDraft, dbType: msg.payload.defaultDbType! },
                        };
                        vscode.setState(updated);
                        return updated;
                    });
                }
                return;
            }
            if (msg.type === 'activity') {
                setDashboardState((prev) => ({ ...prev, activity: msg.payload }));
                return;
            }
            if (msg.type === 'formResult') {
                setLatestFormResult(msg.payload);
                if (msg.payload.status === 'succeeded') {
                    switch (msg.payload.actionKind) {
                        case DashboardActionKind.CreateSite:
                            setUiState((prev) => {
                                const next: PersistedDashboardUiState = {
                                    ...prev,
                                    showNewSiteForm: false,
                                    selectedSite: msg.payload.data?.site ?? prev.selectedSite,
                                    newSiteDraft: {
                                        ...prev.newSiteDraft,
                                        siteName: '',
                                        installApps: [],
                                    },
                                };
                                vscode.setState(next);
                                return next;
                            });
                            break;
                        case DashboardActionKind.NewApp:
                            setUiState((prev) => {
                                const next: PersistedDashboardUiState = {
                                    ...prev,
                                    showNewAppForm: false,
                                    newAppDraft: {
                                        ...prev.newAppDraft,
                                        appName: '',
                                        appTitle: '',
                                        appTitleTouched: false,
                                        appDescription: '',
                                    },
                                };
                                vscode.setState(next);
                                return next;
                            });
                            break;
                        case DashboardActionKind.GetApp:
                            setUiState((prev) => {
                                const next: PersistedDashboardUiState = {
                                    ...prev,
                                    showGetAppForm: false,
                                    getAppDraft: { repoUrl: '', branch: '' },
                                };
                                vscode.setState(next);
                                return next;
                            });
                            break;
                        default:
                            break;
                    }
                }
                return;
            }
            if (msg.type === 'validateResult') {
                setValidations((prev) => ({ ...prev, [msg.payload.field]: msg.payload }));
                return;
            }
            if (msg.type === 'navigate') {
                setUiState((prev) => {
                    const next: PersistedDashboardUiState = {
                        ...prev,
                        activeTab: msg.payload.tab,
                        ...(msg.payload.site ? { selectedSite: msg.payload.site } : {}),
                        ...(msg.payload.commandId !== undefined ? { selectedCommandId: msg.payload.commandId } : {}),
                    };
                    vscode.setState(next);
                    return next;
                });
            }
        };

        window.addEventListener('message', handleMessage);
        vscode.postMessage({ type: 'ready' });
        return () => {
            window.removeEventListener('message', handleMessage);
            for (const timer of Object.values(validateTimers.current)) {
                if (timer !== undefined) {
                    window.clearTimeout(timer);
                }
            }
        };
    }, [vscode]);

    const handleAction = useCallback(
        (action: DashboardAction) => {
            vscode.postMessage({
                type: 'action',
                generation: generationRef.current,
                payload: action,
            });
        },
        [vscode],
    );

    const handleValidate = useCallback(
        (field: ValidateFieldName, value: string) => {
            const existing = validateTimers.current[field];
            if (existing !== undefined) {
                window.clearTimeout(existing);
            }
            validateTimers.current[field] = window.setTimeout(() => {
                reqCounter.current += 1;
                vscode.postMessage({
                    type: 'validate',
                    generation: generationRef.current,
                    payload: {
                        requestId: `val-${reqCounter.current}`,
                        field,
                        value,
                    },
                });
            }, 180);
        },
        [vscode],
    );

    return (
        <BenchDashboardApp
            state={dashboardState}
            uiState={uiState}
            onUiStateChange={persistUi}
            onAction={handleAction}
            onValidate={handleValidate}
            latestFormResult={latestFormResult}
            onDismissFormResult={() => setLatestFormResult(undefined)}
            validations={validations}
        />
    );
}

const container = document.getElementById('root');
if (container) {
    const vscodeApi = acquireVsCodeApi();
    createRoot(container).render(<BenchDashboardShell vscode={vscodeApi} />);
}
