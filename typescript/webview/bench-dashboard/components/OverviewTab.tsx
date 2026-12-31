import React from 'react';
import {
    DashboardActionKind,
    DashboardRecipe,
    DashboardTab,
    type DashboardTabId,
} from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState, DashboardSiteRow } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher } from '../types';
import { ModeSwitchRow, StatusBadge, TierMarker } from '../../shared/UiPrimitives';

export function OverviewTab({
    state,
    onAction,
    onNavigate,
}: {
    state: BenchDashboardState;
    onAction: ActionDispatcher;
    onNavigate: (tab: DashboardTabId, site?: string) => void;
}) {
    const port = state.webserverPort ?? 8000;
    const ownedServer = state.processes.find(
        (p) => p.operation === 'start' && p.owned !== false && p.status !== 'stopped',
    );
    const ownedWatch = state.processes.find(
        (p) => p.operation === 'watch' && p.owned !== false && p.status !== 'stopped',
    );
    const activeSiteRow: DashboardSiteRow | undefined =
        state.sites?.find((s) => s.name === state.activeSite) ??
        (state.activeSite
            ? {
                  name: state.activeSite,
                  isActive: true,
                  isCliDefault: state.activeSite === state.cliDefaultSite,
                  developerMode: { value: state.developerMode, provenance: 'observed' },
                  maintenanceMode: { value: state.maintenanceMode, provenance: 'observed' },
                  pauseScheduler: { value: undefined, provenance: 'unknown' },
                  hostMappingLine: `127.0.0.1 ${state.activeSite}`,
                  hostMappingCommand: `bench --site ${state.activeSite} add-to-hosts`,
                  backups: [],
                  backupDiskSpaceOk: true,
              }
            : undefined);

    const healthyCount = state.healthChecks.filter((c) => c.status === 'healthy').length;
    const issueCount = state.healthChecks.filter((c) => c.status === 'unhealthy' || c.status === 'denied').length;

    return (
        <div>
            <div className="fb-grid">
                {/* Dev Server Card */}
                <div className="fb-card">
                    <div className="fb-card-header">
                        <h2 className="fb-card-title">Dev Server</h2>
                        {ownedServer ? (
                            <StatusBadge status="healthy" label={`Running · PID ${ownedServer.pid ?? '-'}`} />
                        ) : state.externalServerDetected ? (
                            <StatusBadge status="neutral" label={`External (unowned) · port ${port}`} />
                        ) : (
                            <StatusBadge status="neutral" label="Stopped" />
                        )}
                    </div>
                    <div className="fb-muted">
                        {ownedServer
                            ? `Extension-owned bench start listening on port ${port}.`
                            : state.externalServerDetected
                              ? `Detected an external server on port ${port} (read-only).`
                              : `Configured webserver port ${port} is not listening.`}
                    </div>
                    <div className="fb-row">
                        {!ownedServer ? (
                            <button
                                type="button"
                                className="fb-btn"
                                onClick={() => onAction({ kind: DashboardActionKind.StartServer })}
                            >
                                Start Server
                            </button>
                        ) : (
                            <>
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-secondary"
                                    onClick={() => onAction({ kind: DashboardActionKind.RestartServer })}
                                >
                                    Restart
                                </button>
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-ghost"
                                    onClick={() => onAction({ kind: DashboardActionKind.StopServer })}
                                >
                                    Stop
                                </button>
                            </>
                        )}
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost"
                            onClick={() => onAction({ kind: DashboardActionKind.OpenDesk, site: state.activeSite })}
                        >
                            Open :{port}
                        </button>
                    </div>
                </div>

                {/* Asset Watcher Card */}
                <div className="fb-card">
                    <div className="fb-card-header">
                        <h2 className="fb-card-title">Asset Watcher</h2>
                        {ownedWatch ? (
                            <StatusBadge status="healthy" label={`Running · PID ${ownedWatch.pid ?? '-'}`} />
                        ) : (
                            <StatusBadge status="neutral" label="Stopped" />
                        )}
                    </div>
                    <div className="fb-muted">
                        Runs <span className="fb-mono">bench watch</span> to rebuild JS/CSS assets on save.
                    </div>
                    <div className="fb-row">
                        {ownedWatch ? (
                            <>
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-secondary"
                                    onClick={() =>
                                        onAction({
                                            kind: DashboardActionKind.ViewProcessOutput,
                                            groupId: ownedWatch.id,
                                        })
                                    }
                                >
                                    Output
                                </button>
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-ghost"
                                    onClick={() =>
                                        onAction({ kind: DashboardActionKind.StopProcess, groupId: ownedWatch.id })
                                    }
                                >
                                    Stop Watcher
                                </button>
                            </>
                        ) : (
                            <button
                                type="button"
                                className="fb-btn fb-btn-secondary"
                                onClick={() => onAction({ kind: DashboardActionKind.StartWatch })}
                            >
                                Start Watcher
                            </button>
                        )}
                    </div>
                </div>

                {/* Health Summary Card */}
                <div className="fb-card">
                    <div className="fb-card-header">
                        <h2 className="fb-card-title">Environment Health</h2>
                        {state.healthChecks.length === 0 ? (
                            <StatusBadge status="unknown" label="Not probed" />
                        ) : issueCount > 0 ? (
                            <StatusBadge
                                status="unhealthy"
                                label={`${issueCount} issue${issueCount === 1 ? '' : 's'}`}
                            />
                        ) : (
                            <StatusBadge status="healthy" label={`${healthyCount} healthy`} />
                        )}
                    </div>
                    <div className="fb-muted">
                        {state.healthChecks.length === 0
                            ? 'Click Refresh to run local environment probes.'
                            : `${healthyCount} of ${state.healthChecks.length} checks healthy${issueCount > 0 ? ` · ${issueCount} need attention` : ''}.`}
                    </div>
                    <div className="fb-row">
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() => onNavigate(DashboardTab.Health)}
                        >
                            View Health Details
                        </button>
                    </div>
                </div>
            </div>

            {/* Active Site Modes */}
            <div className="fb-card" style={{ marginBottom: 16 }}>
                <div className="fb-space-between">
                    <div>
                        <h2 className="fb-card-title">
                            Active Site: {state.activeSite ?? 'Unselected'}
                            {activeSiteRow?.dbType ? (
                                <span className="fb-muted" style={{ marginLeft: 8 }}>
                                    ({activeSiteRow.dbType})
                                </span>
                            ) : null}
                        </h2>
                        <div className="fb-muted">
                            CLI default: {state.cliDefaultSite ?? 'Unknown'} · {state.availableSites.length} site(s) ·{' '}
                            {state.apps.length} app(s)
                        </div>
                    </div>
                    {state.activeSite ? (
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            onClick={() => onNavigate(DashboardTab.Sites, state.activeSite)}
                        >
                            Manage {state.activeSite} →
                        </button>
                    ) : null}
                </div>

                {activeSiteRow ? (
                    <div className="fb-modes-grid">
                        <ModeSwitchRow
                            label="Developer Mode"
                            mode={activeSiteRow.developerMode}
                            onToggle={(enabled) =>
                                onAction({
                                    kind: DashboardActionKind.SetSiteMode,
                                    site: activeSiteRow.name,
                                    key: 'developer_mode',
                                    enabled,
                                })
                            }
                        />
                        <ModeSwitchRow
                            label="Maintenance Mode"
                            mode={activeSiteRow.maintenanceMode}
                            onToggle={(enabled) =>
                                onAction({
                                    kind: DashboardActionKind.SetSiteMode,
                                    site: activeSiteRow.name,
                                    key: 'maintenance_mode',
                                    enabled,
                                })
                            }
                        />
                        <ModeSwitchRow
                            label="Scheduler Paused"
                            mode={activeSiteRow.pauseScheduler}
                            onToggle={(paused) =>
                                onAction({
                                    kind: DashboardActionKind.SetSchedulerPaused,
                                    site: activeSiteRow.name,
                                    paused,
                                })
                            }
                        />
                    </div>
                ) : (
                    <div className="fb-muted">Select an active site in the header to view or toggle site modes.</div>
                )}
            </div>

            {/* Quick Actions */}
            <div className="fb-card">
                <h2 className="fb-section-title">Quick actions {state.activeSite ? `(${state.activeSite})` : ''}</h2>
                <div className="fb-row">
                    <button
                        type="button"
                        className="fb-btn"
                        disabled={!state.activeSite}
                        onClick={() => onAction({ kind: DashboardActionKind.OpenDesk, site: state.activeSite })}
                    >
                        Open Desk
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        disabled={!state.activeSite}
                        onClick={() =>
                            onAction({
                                kind: DashboardActionKind.RunRecipe,
                                recipe: DashboardRecipe.ClearCache,
                                site: state.activeSite,
                            })
                        }
                    >
                        Clear Cache
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        onClick={() => onAction({ kind: DashboardActionKind.RunRecipe, recipe: DashboardRecipe.Build })}
                    >
                        Build Assets
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        disabled={!state.activeSite}
                        onClick={() =>
                            onAction({
                                kind: DashboardActionKind.RunRecipe,
                                recipe: DashboardRecipe.Migrate,
                                site: state.activeSite,
                            })
                        }
                    >
                        Migrate Site <TierMarker tier={2} />
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-ghost"
                        disabled={!state.activeSite}
                        onClick={() =>
                            state.activeSite &&
                            onAction({
                                kind: DashboardActionKind.OpenConsole,
                                site: state.activeSite,
                                consoleKind: 'python',
                            })
                        }
                    >
                        Python Console
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-ghost"
                        disabled={!state.activeSite}
                        onClick={() =>
                            state.activeSite &&
                            onAction({
                                kind: DashboardActionKind.OpenConsole,
                                site: state.activeSite,
                                consoleKind: 'db',
                            })
                        }
                    >
                        DB Console
                    </button>
                    <button
                        type="button"
                        className="fb-btn fb-btn-ghost"
                        onClick={() => onAction({ kind: DashboardActionKind.OpenLogs })}
                    >
                        Logs
                    </button>
                </div>
            </div>
        </div>
    );
}
