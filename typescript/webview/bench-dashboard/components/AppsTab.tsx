import React from 'react';
import {
    DashboardActionKind,
    DashboardRecipe,
    DashboardTab,
    getActionTabScope,
    ValidateField,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from '../../../src/views/bench_dashboard/protocol';
import type { BenchDashboardState } from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher, FieldValidator, PersistedDashboardUiState } from '../types';
import { InlineResultBanner, StatusBadge, TierMarker } from '../../shared/UiPrimitives';

const LICENSES = ['MIT', 'GPL-3.0', 'AGPL-3.0', 'Apache-2.0', 'Proprietary'] as const;

function autoTitleFromAppName(appName: string): string {
    return appName
        .trim()
        .split('_')
        .map((s) => (s ? s[0].toUpperCase() + s.slice(1) : ''))
        .join(' ');
}

export function AppsTab({
    state,
    ui,
    onUpdateUi,
    onAction,
    onValidate,
    latestFormResult,
    validations,
    onDismissResult,
}: {
    state: BenchDashboardState;
    ui: PersistedDashboardUiState;
    onUpdateUi: (patch: Partial<PersistedDashboardUiState>) => void;
    onAction: ActionDispatcher;
    onValidate?: FieldValidator;
    latestFormResult?: FormResultPayload;
    validations: Readonly<Partial<Record<ValidateFieldName, ValidateResultPayload>>>;
    onDismissResult?: () => void;
}) {
    const activeSite = state.activeSite;
    const filterTerm = ui.appFilter.trim().toLowerCase();
    const filteredApps = filterTerm
        ? state.apps.filter(
              (a) =>
                  a.name.toLowerCase().includes(filterTerm) || (a.gitBranch ?? '').toLowerCase().includes(filterTerm),
          )
        : state.apps;

    const appResult =
        latestFormResult && getActionTabScope(latestFormResult.actionKind) === DashboardTab.Apps
            ? latestFormResult
            : undefined;

    const newApp = ui.newAppDraft;
    const getApp = ui.getAppDraft;
    const appNameVal = validations[ValidateField.NewAppName];
    const getAppUrlVal = validations[ValidateField.GetAppUrl];
    const getAppBranchVal = validations[ValidateField.GetAppBranch];

    return (
        <div>
            <InlineResultBanner result={appResult} onDismiss={onDismissResult} />

            {/* Toolbar */}
            <div className="fb-space-between" style={{ marginBottom: 12 }}>
                <div className="fb-row">
                    <input
                        className="fb-input"
                        aria-label="Filter apps"
                        placeholder="Filter apps by name or branch…"
                        value={ui.appFilter}
                        onChange={(e) => onUpdateUi({ appFilter: e.target.value })}
                    />
                    <span className="fb-muted">
                        {filteredApps.length} of {state.apps.length} app(s)
                        {activeSite ? ` · Active site: ${activeSite}` : ''}
                    </span>
                </div>
                <div className="fb-row">
                    <button
                        type="button"
                        className="fb-btn fb-btn-secondary"
                        onClick={() => onUpdateUi({ showGetAppForm: !ui.showGetAppForm })}
                    >
                        {ui.showGetAppForm ? 'Hide Get App' : 'Get App'}
                    </button>
                    <button
                        type="button"
                        className="fb-btn"
                        onClick={() => onUpdateUi({ showNewAppForm: !ui.showNewAppForm })}
                    >
                        {ui.showNewAppForm ? 'Hide New App' : '+ New App'}
                    </button>
                </div>
            </div>

            {/* Inline Get App Form */}
            {ui.showGetAppForm ? (
                <form
                    className="fb-form"
                    onSubmit={(e) => {
                        e.preventDefault();
                        onAction({
                            kind: DashboardActionKind.GetApp,
                            repoUrl: getApp.repoUrl,
                            branch: getApp.branch.trim() || undefined,
                        });
                    }}
                >
                    <div className="fb-space-between">
                        <div>
                            <h3 className="fb-card-title">Fetch Remote App (bench get-app)</h3>
                            <div className="fb-muted">
                                Fetching an app clones it into <span className="fb-mono">apps/</span> without installing
                                it on any site.
                            </div>
                        </div>
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            onClick={() => onUpdateUi({ showGetAppForm: false })}
                        >
                            Close
                        </button>
                    </div>
                    <div className="fb-form-grid">
                        <div className="fb-field">
                            <label htmlFor="fb-get-app-url">Repository URL or app slug</label>
                            <input
                                id="fb-get-app-url"
                                className={`fb-input ${getAppUrlVal && !getAppUrlVal.ok ? 'fb-input-error' : ''}`}
                                placeholder="e.g. https://github.com/frappe/erpnext or erpnext"
                                value={getApp.repoUrl}
                                onChange={(e) => {
                                    const val = e.target.value;
                                    onUpdateUi({ getAppDraft: { ...getApp, repoUrl: val } });
                                    onValidate?.(ValidateField.GetAppUrl, val);
                                }}
                            />
                            {getAppUrlVal && !getAppUrlVal.ok && getApp.repoUrl.trim().length > 0 ? (
                                <span className="fb-field-error">{getAppUrlVal.message}</span>
                            ) : null}
                        </div>
                        <div className="fb-field">
                            <label htmlFor="fb-get-app-branch">Branch (optional)</label>
                            <input
                                id="fb-get-app-branch"
                                className={`fb-input ${getAppBranchVal && !getAppBranchVal.ok ? 'fb-input-error' : ''}`}
                                placeholder="Leave empty for default branch"
                                value={getApp.branch}
                                onChange={(e) => {
                                    const val = e.target.value;
                                    onUpdateUi({ getAppDraft: { ...getApp, branch: val } });
                                    onValidate?.(ValidateField.GetAppBranch, val);
                                }}
                            />
                            {getAppBranchVal && !getAppBranchVal.ok ? (
                                <span className="fb-field-error">{getAppBranchVal.message}</span>
                            ) : null}
                        </div>
                    </div>
                    <div className="fb-row">
                        <button
                            type="submit"
                            className="fb-btn"
                            disabled={
                                !getApp.repoUrl.trim() ||
                                (getAppUrlVal !== undefined && !getAppUrlVal.ok) ||
                                (getAppBranchVal !== undefined && !getAppBranchVal.ok)
                            }
                        >
                            Fetch App <TierMarker tier={2} />
                        </button>
                    </div>
                </form>
            ) : null}

            {/* Inline 6-Field New App Form */}
            {ui.showNewAppForm ? (
                <form
                    className="fb-form"
                    onSubmit={(e) => {
                        e.preventDefault();
                        onAction({
                            kind: DashboardActionKind.NewApp,
                            appName: newApp.appName,
                            appTitle: newApp.appTitle || autoTitleFromAppName(newApp.appName),
                            appDescription: newApp.appDescription,
                            publisher: newApp.publisher,
                            email: newApp.email,
                            license: newApp.license,
                        });
                    }}
                >
                    <div className="fb-space-between">
                        <div>
                            <h3 className="fb-card-title">Create New App (bench new-app)</h3>
                            <div className="fb-muted">
                                All 6 metadata fields in one screen. Installation onto a site is a separate action after
                                creation.
                            </div>
                        </div>
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            onClick={() => onUpdateUi({ showNewAppForm: false })}
                        >
                            Close
                        </button>
                    </div>

                    <div className="fb-form-grid">
                        <div className="fb-field">
                            <label htmlFor="fb-new-app-name">App identifier (snake_case)</label>
                            <input
                                id="fb-new-app-name"
                                className={`fb-input ${appNameVal && !appNameVal.ok ? 'fb-input-error' : ''}`}
                                placeholder="e.g. my_custom_app"
                                value={newApp.appName}
                                onChange={(e) => {
                                    const val = e.target.value;
                                    const nextTitle = newApp.appTitleTouched
                                        ? newApp.appTitle
                                        : autoTitleFromAppName(val);
                                    onUpdateUi({
                                        newAppDraft: { ...newApp, appName: val, appTitle: nextTitle },
                                    });
                                    onValidate?.(ValidateField.NewAppName, val);
                                }}
                            />
                            {appNameVal && !appNameVal.ok && newApp.appName.trim().length > 0 ? (
                                <span className="fb-field-error">{appNameVal.message}</span>
                            ) : null}
                        </div>

                        <div className="fb-field">
                            <label htmlFor="fb-new-app-title">App title</label>
                            <input
                                id="fb-new-app-title"
                                className="fb-input"
                                placeholder="Human-readable title"
                                value={newApp.appTitle}
                                onChange={(e) =>
                                    onUpdateUi({
                                        newAppDraft: { ...newApp, appTitle: e.target.value, appTitleTouched: true },
                                    })
                                }
                            />
                        </div>

                        <div className="fb-field">
                            <label htmlFor="fb-new-app-desc">Description</label>
                            <input
                                id="fb-new-app-desc"
                                className="fb-input"
                                placeholder="Short app description"
                                value={newApp.appDescription}
                                onChange={(e) =>
                                    onUpdateUi({ newAppDraft: { ...newApp, appDescription: e.target.value } })
                                }
                            />
                        </div>

                        <div className="fb-field">
                            <label htmlFor="fb-new-app-pub">Publisher</label>
                            <input
                                id="fb-new-app-pub"
                                className="fb-input"
                                value={newApp.publisher}
                                onChange={(e) => onUpdateUi({ newAppDraft: { ...newApp, publisher: e.target.value } })}
                            />
                        </div>

                        <div className="fb-field">
                            <label htmlFor="fb-new-app-email">Publisher email</label>
                            <input
                                id="fb-new-app-email"
                                className="fb-input"
                                value={newApp.email}
                                onChange={(e) => onUpdateUi({ newAppDraft: { ...newApp, email: e.target.value } })}
                            />
                        </div>

                        <div className="fb-field">
                            <label htmlFor="fb-new-app-license">License</label>
                            <select
                                id="fb-new-app-license"
                                className="fb-select"
                                value={newApp.license}
                                onChange={(e) => onUpdateUi({ newAppDraft: { ...newApp, license: e.target.value } })}
                            >
                                {LICENSES.map((lic) => (
                                    <option key={lic} value={lic}>
                                        {lic}
                                    </option>
                                ))}
                            </select>
                        </div>
                    </div>

                    <div className="fb-preview-cmd">
                        bench new-app {newApp.appName.trim() || '<app_name>'} ·{' '}
                        {newApp.appTitle || autoTitleFromAppName(newApp.appName) || '<Title>'} · {newApp.license}
                    </div>

                    <div className="fb-row">
                        <button
                            type="submit"
                            className="fb-btn"
                            disabled={!newApp.appName.trim() || (appNameVal !== undefined && !appNameVal.ok)}
                        >
                            Create App <TierMarker tier={2} />
                        </button>
                    </div>
                </form>
            ) : null}

            {/* Apps Table */}
            <div className="fb-card">
                <div className="fb-table-wrap">
                    <table className="fb-table">
                        <thead>
                            <tr>
                                <th>App</th>
                                <th>Version</th>
                                <th>Git Branch / Status</th>
                                <th>Active Site Status</th>
                                <th>Editor features</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredApps.length === 0 ? (
                                <tr>
                                    <td colSpan={6} className="fb-muted">
                                        {state.apps.length === 0
                                            ? 'No apps discovered in this Bench.'
                                            : 'No apps match your filter.'}
                                    </td>
                                </tr>
                            ) : (
                                filteredApps.map((app) => {
                                    const gitLabel = app.gitBranch
                                        ? `${app.gitBranch}${app.gitDirty === true ? ' (dirty)' : app.gitDirty === false ? ' (clean)' : ''}`
                                        : '-';
                                    const installLabel =
                                        app.installedOnSite === true
                                            ? 'Installed'
                                            : app.installedOnSite === false
                                              ? 'Not Installed'
                                              : 'Unknown';
                                    const lspDisabled = Boolean(app.editorDisabledWorkspace || app.editorDisabledSite);
                                    const lspScope: 'workspace' | 'site' = activeSite ? 'site' : 'workspace';

                                    return (
                                        <tr key={app.name}>
                                            <td className="fb-mono">
                                                <strong>{app.name}</strong>
                                            </td>
                                            <td className="fb-mono">{app.version ?? '-'}</td>
                                            <td>
                                                <span className="fb-mono">{gitLabel}</span>
                                            </td>
                                            <td>
                                                <StatusBadge
                                                    status={
                                                        app.installedOnSite === true
                                                            ? 'healthy'
                                                            : app.installedOnSite === false
                                                              ? 'neutral'
                                                              : 'unknown'
                                                    }
                                                    label={installLabel}
                                                />
                                            </td>
                                            <td>
                                                <button
                                                    type="button"
                                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                                    disabled={Boolean(app.editorDisabledWorkspace && activeSite)}
                                                    title={
                                                        app.editorDisabledWorkspace && activeSite
                                                            ? 'Muted at workspace level; toggle workspace LSP setting to re-enable'
                                                            : `Toggle Frappe editor features for ${app.name} (${lspScope})`
                                                    }
                                                    onClick={() =>
                                                        onAction({
                                                            kind: DashboardActionKind.ToggleAppLsp,
                                                            app: app.name,
                                                            scope: app.editorDisabledWorkspace ? 'workspace' : lspScope,
                                                            site: activeSite,
                                                            enabled: lspDisabled,
                                                        })
                                                    }
                                                >
                                                    {app.editorDisabledWorkspace
                                                        ? 'Muted (workspace)'
                                                        : app.editorDisabledSite
                                                          ? 'Muted (site)'
                                                          : 'Enabled'}
                                                </button>
                                            </td>
                                            <td>
                                                <div className="fb-row">
                                                    {activeSite && app.installedOnSite !== true ? (
                                                        <button
                                                            type="button"
                                                            className="fb-btn fb-btn-secondary fb-btn-sm"
                                                            onClick={() =>
                                                                onAction({
                                                                    kind: DashboardActionKind.InstallApp,
                                                                    site: activeSite,
                                                                    app: app.name,
                                                                })
                                                            }
                                                        >
                                                            Install <TierMarker tier={2} />
                                                        </button>
                                                    ) : null}
                                                    {activeSite &&
                                                    app.installedOnSite === true &&
                                                    app.name !== 'frappe' ? (
                                                        <button
                                                            type="button"
                                                            className="fb-btn fb-btn-ghost fb-btn-sm"
                                                            onClick={() =>
                                                                onAction({
                                                                    kind: DashboardActionKind.UninstallApp,
                                                                    site: activeSite,
                                                                    app: app.name,
                                                                })
                                                            }
                                                        >
                                                            Uninstall <TierMarker tier={2} />
                                                        </button>
                                                    ) : null}
                                                    <button
                                                        type="button"
                                                        className="fb-btn fb-btn-ghost fb-btn-sm"
                                                        onClick={() =>
                                                            onAction({
                                                                kind: DashboardActionKind.RunRecipe,
                                                                recipe: DashboardRecipe.Build,
                                                                app: app.name,
                                                            })
                                                        }
                                                    >
                                                        Build
                                                    </button>
                                                    <button
                                                        type="button"
                                                        className="fb-btn fb-btn-ghost fb-btn-sm"
                                                        onClick={() =>
                                                            onAction({
                                                                kind: DashboardActionKind.RevealApp,
                                                                app: app.name,
                                                            })
                                                        }
                                                    >
                                                        Reveal
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    );
                                })
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
