import React from 'react';
import {
    DashboardActionKind,
    DashboardRecipe,
    DashboardTab,
    getActionTabScope,
    type FormResultPayload,
} from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher, PersistedDashboardUiState } from '../types';
import { InlineResultBanner, TierMarker } from '../../shared/UiPrimitives';

export function MaintenanceTab({
    state,
    ui,
    onUpdateUi,
    onAction,
    latestFormResult,
    onDismissResult,
}: {
    state: BenchDashboardState;
    ui: PersistedDashboardUiState;
    onUpdateUi: (patch: Partial<PersistedDashboardUiState>) => void;
    onAction: ActionDispatcher;
    latestFormResult?: FormResultPayload;
    onDismissResult?: () => void;
}) {
    const activeSite = state.activeSite;
    const appNames = state.apps.map((a) => a.name);
    const reloadApp = ui.reloadDocDraft.app || appNames[0] || '';
    const fixturesApp = ui.exportFixturesApp;
    const fixturesPreview =
        fixturesApp && fixturesApp !== 'All Apps'
            ? state.fixturesPreviews?.[fixturesApp]
            : {
                  hasFixturesDeclaration: true,
                  summary: 'Exports configured fixtures from hooks.py into app fixtures/*.json across installed apps.',
              };

    const maintResult =
        latestFormResult && getActionTabScope(latestFormResult.actionKind) === DashboardTab.Maintenance
            ? latestFormResult
            : undefined;

    return (
        <div>
            <InlineResultBanner result={maintResult} onDismiss={onDismissResult} />

            {/* Routine & Tiered Recipe Cards */}
            <div className="fb-grid">
                <div className="fb-card">
                    <div className="fb-card-header">
                        <h3 className="fb-card-title">Clear Cache</h3>
                        <span className="fb-muted">Tier 1</span>
                    </div>
                    <div className="fb-muted">Clears Redis & DocType cache for {activeSite ?? 'active site'}.</div>
                    <div className="fb-row">
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            disabled={!activeSite}
                            onClick={() =>
                                onAction({
                                    kind: DashboardActionKind.RunRecipe,
                                    recipe: DashboardRecipe.ClearCache,
                                    site: activeSite,
                                })
                            }
                        >
                            Clear Cache
                        </button>
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost"
                            disabled={!activeSite}
                            onClick={() =>
                                onAction({
                                    kind: DashboardActionKind.RunRecipe,
                                    recipe: DashboardRecipe.ClearWebsiteCache,
                                    site: activeSite,
                                })
                            }
                        >
                            Clear Website Cache
                        </button>
                    </div>
                </div>

                <div className="fb-card">
                    <div className="fb-card-header">
                        <h3 className="fb-card-title">Build / Watch Assets</h3>
                        <span className="fb-muted">Tier 1</span>
                    </div>
                    <div className="fb-row">
                        <select
                            className="fb-select"
                            aria-label="App to build assets for"
                            value={ui.buildApp}
                            onChange={(e) => onUpdateUi({ buildApp: e.target.value })}
                        >
                            <option value="All Apps">All Apps</option>
                            {appNames.map((name) => (
                                <option key={name} value={name}>
                                    {name}
                                </option>
                            ))}
                        </select>
                        <button
                            type="button"
                            className="fb-btn fb-btn-secondary"
                            onClick={() =>
                                onAction({
                                    kind: DashboardActionKind.RunRecipe,
                                    recipe: DashboardRecipe.Build,
                                    app: ui.buildApp === 'All Apps' ? undefined : ui.buildApp,
                                })
                            }
                        >
                            Build Assets
                        </button>
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost"
                            onClick={() => onAction({ kind: DashboardActionKind.StartWatch })}
                        >
                            Watch
                        </button>
                    </div>
                </div>

                <div className="fb-card">
                    <div className="fb-card-header">
                        <h3 className="fb-card-title">Migrate Site</h3>
                        <TierMarker tier={2} />
                    </div>
                    <div className="fb-muted">
                        Runs patches, syncs DocTypes, and updates schema on {activeSite ?? 'active site'}.
                    </div>
                    <div className="fb-row">
                        <button
                            type="button"
                            className="fb-btn"
                            disabled={!activeSite}
                            onClick={() =>
                                onAction({
                                    kind: DashboardActionKind.RunRecipe,
                                    recipe: DashboardRecipe.Migrate,
                                    site: activeSite,
                                })
                            }
                        >
                            Migrate {activeSite ?? 'Site'} <TierMarker tier={2} />
                        </button>
                    </div>
                </div>
            </div>

            {/* Reload Doc Form */}
            <form
                className="fb-form"
                onSubmit={(e) => {
                    e.preventDefault();
                    if (!activeSite) {
                        return;
                    }
                    onAction({
                        kind: DashboardActionKind.ReloadDoc,
                        site: activeSite,
                        app: reloadApp,
                        module: ui.reloadDocDraft.module,
                        doctype: ui.reloadDocDraft.doctype,
                    });
                }}
            >
                <div className="fb-space-between">
                    <div>
                        <h3 className="fb-card-title">Reload Doc (reload-doc)</h3>
                        <div className="fb-muted">
                            Reloads a single DocType JSON definition into {activeSite ?? 'active site'}.
                        </div>
                    </div>
                    <TierMarker tier={2} />
                </div>

                <div className="fb-form-grid">
                    <div className="fb-field">
                        <label htmlFor="fb-reload-app">App</label>
                        {appNames.length > 0 ? (
                            <select
                                id="fb-reload-app"
                                className="fb-select"
                                value={reloadApp}
                                onChange={(e) =>
                                    onUpdateUi({ reloadDocDraft: { ...ui.reloadDocDraft, app: e.target.value } })
                                }
                            >
                                {appNames.map((name) => (
                                    <option key={name} value={name}>
                                        {name}
                                    </option>
                                ))}
                            </select>
                        ) : (
                            <input
                                id="fb-reload-app"
                                className="fb-input"
                                placeholder="e.g. erpnext"
                                value={ui.reloadDocDraft.app}
                                onChange={(e) =>
                                    onUpdateUi({ reloadDocDraft: { ...ui.reloadDocDraft, app: e.target.value } })
                                }
                            />
                        )}
                    </div>

                    <div className="fb-field">
                        <label htmlFor="fb-reload-module">Module slug</label>
                        <input
                            id="fb-reload-module"
                            className="fb-input"
                            placeholder="e.g. accounts"
                            value={ui.reloadDocDraft.module}
                            onChange={(e) =>
                                onUpdateUi({ reloadDocDraft: { ...ui.reloadDocDraft, module: e.target.value } })
                            }
                        />
                    </div>

                    <div className="fb-field">
                        <label htmlFor="fb-reload-doctype">DocType slug</label>
                        <input
                            id="fb-reload-doctype"
                            className="fb-input"
                            placeholder="e.g. sales_invoice"
                            value={ui.reloadDocDraft.doctype}
                            onChange={(e) =>
                                onUpdateUi({ reloadDocDraft: { ...ui.reloadDocDraft, doctype: e.target.value } })
                            }
                        />
                    </div>
                </div>

                <div className="fb-row">
                    <button
                        type="submit"
                        className="fb-btn fb-btn-secondary"
                        disabled={
                            !activeSite ||
                            !reloadApp.trim() ||
                            !ui.reloadDocDraft.module.trim() ||
                            !ui.reloadDocDraft.doctype.trim()
                        }
                    >
                        Reload Doc <TierMarker tier={2} />
                    </button>
                </div>
            </form>

            {/* Export Fixtures Form */}
            <form
                className="fb-form"
                onSubmit={(e) => {
                    e.preventDefault();
                    if (!activeSite) {
                        return;
                    }
                    onAction({
                        kind: DashboardActionKind.ExportFixtures,
                        site: activeSite,
                        app: fixturesApp === 'All Apps' ? undefined : fixturesApp,
                    });
                }}
            >
                <div className="fb-space-between">
                    <div>
                        <h3 className="fb-card-title">Export Fixtures</h3>
                        <div className="fb-muted">
                            Writes configured hooks.py fixtures from {activeSite ?? 'active site'} to app
                            fixtures/*.json.
                        </div>
                    </div>
                    <TierMarker tier={2} />
                </div>

                <div className="fb-row">
                    <label htmlFor="fb-fixtures-app" className="fb-muted">
                        App owner
                    </label>
                    <select
                        id="fb-fixtures-app"
                        className="fb-select"
                        value={fixturesApp}
                        onChange={(e) => onUpdateUi({ exportFixturesApp: e.target.value })}
                    >
                        <option value="All Apps">All Apps</option>
                        {appNames.map((name) => (
                            <option key={name} value={name}>
                                {name}
                            </option>
                        ))}
                    </select>
                    <button type="submit" className="fb-btn fb-btn-secondary" disabled={!activeSite}>
                        Export Fixtures <TierMarker tier={2} />
                    </button>
                </div>

                {fixturesPreview ? <div className="fb-preview-cmd">{fixturesPreview.summary}</div> : null}
            </form>
        </div>
    );
}
