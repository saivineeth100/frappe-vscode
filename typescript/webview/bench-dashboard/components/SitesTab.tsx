import React, { useState } from 'react';
import {
    DashboardActionKind,
    DashboardDb,
    DashboardRecipe,
    DashboardTab,
    getActionTabScope,
    ValidateField,
    type DashboardDbType,
    type FormResultPayload,
    type ValidateFieldName,
    type ValidateResultPayload,
} from '../../../src/views/bench_dashboard/protocol';
import type {
    BenchDashboardState,
    DashboardBackupRow,
    DashboardSiteRow,
} from '../../../src/views/bench_dashboard/state';
import type { ActionDispatcher, FieldValidator, PersistedDashboardUiState } from '../types';
import { formatBytes, InlineResultBanner, ModeSwitchRow, StatusBadge, TierMarker } from '../../shared/UiPrimitives';

const DB_OPTIONS: readonly DashboardDbType[] = Object.values(DashboardDb);

function buildCreatePreview(siteName: string, dbType: DashboardDbType, installApps: readonly string[]): string {
    const clean = siteName.trim() || '<site-name>';
    const parts = ['bench', 'new-site', clean, '--db-type', dbType];
    for (const app of installApps) {
        parts.push('--install-app', app);
    }
    return parts.join(' ');
}

export function SitesTab({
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
    const sites: readonly DashboardSiteRow[] =
        state.sites && state.sites.length > 0
            ? state.sites
            : state.availableSites.map((name) => ({
                  name,
                  isActive: name === state.activeSite,
                  isCliDefault: name === state.cliDefaultSite,
                  developerMode: {
                      value: name === state.activeSite ? state.developerMode : undefined,
                      provenance: 'observed',
                  },
                  maintenanceMode: {
                      value: name === state.activeSite ? state.maintenanceMode : undefined,
                      provenance: 'observed',
                  },
                  pauseScheduler: { value: undefined, provenance: 'unknown' },
                  hostMappingLine: `127.0.0.1 ${name}`,
                  hostMappingCommand: `bench --site ${name} add-to-hosts`,
                  backups: [],
                  backupDiskSpaceOk: true,
              }));

    const selectedSiteRow =
        sites.find((s) => s.name === ui.selectedSite) ?? sites.find((s) => s.name === state.activeSite) ?? sites[0];

    const [dropConfirm, setDropConfirm] = useState('');
    const [pendingRestore, setPendingRestore] = useState<{
        mode: 'restore' | 'clone';
        backup: DashboardBackupRow;
        targetSite: string;
        typedConfirmation: string;
    } | null>(null);

    const siteNameValidation = validations[ValidateField.NewSiteName];
    const siteFormResult =
        latestFormResult && getActionTabScope(latestFormResult.actionKind) === DashboardTab.Sites
            ? latestFormResult
            : undefined;

    const verifyInlineSha =
        latestFormResult?.actionKind === DashboardActionKind.VerifyBackup && latestFormResult.data?.dbPath
            ? {
                  dbPath: latestFormResult.data.dbPath,
                  sha256: latestFormResult.data.sha256,
                  ok: latestFormResult.status === 'succeeded',
                  message: latestFormResult.message,
              }
            : undefined;

    const installableApps = state.apps.map((a) => a.name).filter((name) => name !== 'frappe');
    const draft = ui.newSiteDraft;
    const cloneTargets = selectedSiteRow ? sites.map((s) => s.name).filter((n) => n !== selectedSiteRow.name) : [];
    const displayedBackups = selectedSiteRow ? selectedSiteRow.backups.slice(0, 10) : [];

    const toggleInstallApp = (appName: string) => {
        const exists = draft.installApps.includes(appName);
        const next = exists ? draft.installApps.filter((a) => a !== appName) : [...draft.installApps, appName];
        onUpdateUi({ newSiteDraft: { ...draft, installApps: next } });
    };

    const selectSite = (name: string) => {
        setDropConfirm('');
        setPendingRestore(null);
        onUpdateUi({ selectedSite: name });
    };

    return (
        <div>
            <InlineResultBanner result={siteFormResult} onDismiss={onDismissResult} />

            {/* New Site Collapsible Inline Form */}
            {ui.showNewSiteForm ? (
                <form
                    className="fb-form"
                    onSubmit={(e) => {
                        e.preventDefault();
                        onAction({
                            kind: DashboardActionKind.CreateSite,
                            siteName: draft.siteName,
                            dbType: draft.dbType,
                            installApps: draft.installApps,
                            makeActive: draft.makeActive,
                        });
                    }}
                >
                    <div className="fb-space-between">
                        <div>
                            <h3 className="fb-card-title">Create New Site</h3>
                            <div className="fb-muted">
                                Runs <span className="fb-mono">bench new-site</span> against this bench after
                                confirmation.
                            </div>
                        </div>
                        <button
                            type="button"
                            className="fb-btn fb-btn-ghost fb-btn-sm"
                            onClick={() => onUpdateUi({ showNewSiteForm: false })}
                        >
                            Close
                        </button>
                    </div>

                    <div className="fb-form-grid">
                        <div className="fb-field">
                            <label htmlFor="fb-new-site-name">Site name</label>
                            <input
                                id="fb-new-site-name"
                                className={`fb-input ${siteNameValidation && !siteNameValidation.ok ? 'fb-input-error' : ''}`}
                                placeholder="e.g. dev2.localhost"
                                value={draft.siteName}
                                onChange={(e) => {
                                    const val = e.target.value;
                                    onUpdateUi({ newSiteDraft: { ...draft, siteName: val } });
                                    onValidate?.(ValidateField.NewSiteName, val);
                                }}
                            />
                            {siteNameValidation && !siteNameValidation.ok && draft.siteName.trim().length > 0 ? (
                                <span className="fb-field-error">{siteNameValidation.message}</span>
                            ) : null}
                            {siteFormResult?.actionKind === DashboardActionKind.CreateSite &&
                            siteFormResult.fieldErrors?.siteName ? (
                                <span className="fb-field-error">{siteFormResult.fieldErrors.siteName}</span>
                            ) : null}
                        </div>

                        <div className="fb-field">
                            <label>Database backend</label>
                            <div className="fb-row" role="radiogroup" aria-label="Database backend">
                                {DB_OPTIONS.map((db) => (
                                    <label key={db} className="fb-row" style={{ gap: 4, cursor: 'pointer' }}>
                                        <input
                                            type="radio"
                                            name="new-site-db"
                                            value={db}
                                            checked={draft.dbType === db}
                                            onChange={() => onUpdateUi({ newSiteDraft: { ...draft, dbType: db } })}
                                        />
                                        <span>{db}</span>
                                    </label>
                                ))}
                            </div>
                        </div>
                    </div>

                    {installableApps.length > 0 ? (
                        <div className="fb-field">
                            <label>Optional apps to install (--install-app)</label>
                            <div className="fb-row">
                                {installableApps.map((app) => (
                                    <label key={app} className="fb-row" style={{ gap: 4, cursor: 'pointer' }}>
                                        <input
                                            type="checkbox"
                                            checked={draft.installApps.includes(app)}
                                            onChange={() => toggleInstallApp(app)}
                                        />
                                        <span className="fb-mono">{app}</span>
                                    </label>
                                ))}
                            </div>
                        </div>
                    ) : null}

                    <label className="fb-row" style={{ gap: 6, cursor: 'pointer' }}>
                        <input
                            type="checkbox"
                            checked={draft.makeActive}
                            onChange={(e) => onUpdateUi({ newSiteDraft: { ...draft, makeActive: e.target.checked } })}
                        />
                        <span>Set as active editor site after creation</span>
                    </label>

                    <div className="fb-preview-cmd" aria-label="Command preview">
                        {buildCreatePreview(draft.siteName, draft.dbType, draft.installApps)}
                    </div>

                    <div className="fb-row">
                        <button
                            type="submit"
                            className="fb-btn"
                            disabled={
                                !draft.siteName.trim() || (siteNameValidation !== undefined && !siteNameValidation.ok)
                            }
                        >
                            Create Site <TierMarker tier={2} />
                        </button>
                    </div>
                </form>
            ) : null}

            <div className="fb-master-detail">
                {/* Left Master List */}
                <div className="fb-site-list">
                    <button
                        type="button"
                        className="fb-btn"
                        style={{ justifyContent: 'center' }}
                        onClick={() => onUpdateUi({ showNewSiteForm: !ui.showNewSiteForm })}
                    >
                        {ui.showNewSiteForm ? 'Hide New Site Form' : '+ New Site'}
                    </button>

                    {sites.length === 0 ? (
                        <div className="fb-empty-state">No Frappe sites discovered under sites/.</div>
                    ) : (
                        sites.map((site) => {
                            const selected = selectedSiteRow?.name === site.name;
                            return (
                                <button
                                    key={site.name}
                                    type="button"
                                    className={`fb-site-card ${selected ? 'fb-site-card-selected' : ''}`}
                                    aria-current={selected ? 'true' : undefined}
                                    onClick={() => selectSite(site.name)}
                                >
                                    <div className="fb-site-card-name">{site.name}</div>
                                    <div className="fb-row">
                                        {site.isActive ? <StatusBadge status="active" label="Active" /> : null}
                                        {site.isCliDefault ? (
                                            <StatusBadge status="neutral" label="CLI Default" />
                                        ) : null}
                                        {site.dbType ? <StatusBadge status="neutral" label={site.dbType} /> : null}
                                        {site.developerMode.value === true ? (
                                            <StatusBadge status="healthy" label="Dev ON" />
                                        ) : null}
                                        {site.maintenanceMode.value === true ? (
                                            <StatusBadge status="warning" label="Maint ON" />
                                        ) : null}
                                    </div>
                                </button>
                            );
                        })
                    )}
                </div>

                {/* Right Detail Pane */}
                {selectedSiteRow ? (
                    <div className="fb-detail-pane">
                        {/* Site Header */}
                        <div className="fb-card">
                            <div className="fb-space-between">
                                <div>
                                    <div className="fb-row">
                                        <h2 style={{ margin: 0, fontSize: 16 }}>{selectedSiteRow.name}</h2>
                                        {selectedSiteRow.isActive ? (
                                            <StatusBadge status="active" label="Active" />
                                        ) : null}
                                        {selectedSiteRow.isCliDefault ? (
                                            <StatusBadge status="neutral" label="CLI Default" />
                                        ) : null}
                                        {selectedSiteRow.dbType ? (
                                            <StatusBadge status="neutral" label={selectedSiteRow.dbType} />
                                        ) : null}
                                    </div>
                                    <div className="fb-muted" style={{ marginTop: 4 }}>
                                        {selectedSiteRow.hostName
                                            ? `Host: ${selectedSiteRow.hostName}`
                                            : `Site directory: sites/${selectedSiteRow.name}`}
                                    </div>
                                </div>
                                <div className="fb-row">
                                    {!selectedSiteRow.isActive ? (
                                        <button
                                            type="button"
                                            className="fb-btn"
                                            onClick={() =>
                                                onAction({
                                                    kind: DashboardActionKind.SwitchSite,
                                                    site: selectedSiteRow.name,
                                                })
                                            }
                                        >
                                            Set active
                                        </button>
                                    ) : null}
                                    {!selectedSiteRow.isCliDefault ? (
                                        <button
                                            type="button"
                                            className="fb-btn fb-btn-secondary"
                                            onClick={() =>
                                                onAction({
                                                    kind: DashboardActionKind.SetCliDefault,
                                                    site: selectedSiteRow.name,
                                                })
                                            }
                                        >
                                            Set as CLI default <TierMarker tier={2} />
                                        </button>
                                    ) : null}
                                </div>
                            </div>

                            {/* Modes */}
                            <div>
                                <div className="fb-section-title">Modes</div>
                                <div className="fb-modes-grid">
                                    <ModeSwitchRow
                                        label="Developer Mode"
                                        mode={selectedSiteRow.developerMode}
                                        onToggle={(enabled) =>
                                            onAction({
                                                kind: DashboardActionKind.SetSiteMode,
                                                site: selectedSiteRow.name,
                                                key: 'developer_mode',
                                                enabled,
                                            })
                                        }
                                    />
                                    <ModeSwitchRow
                                        label="Maintenance Mode"
                                        mode={selectedSiteRow.maintenanceMode}
                                        onToggle={(enabled) =>
                                            onAction({
                                                kind: DashboardActionKind.SetSiteMode,
                                                site: selectedSiteRow.name,
                                                key: 'maintenance_mode',
                                                enabled,
                                            })
                                        }
                                    />
                                    <ModeSwitchRow
                                        label="Scheduler Paused"
                                        mode={selectedSiteRow.pauseScheduler}
                                        onToggle={(paused) =>
                                            onAction({
                                                kind: DashboardActionKind.SetSchedulerPaused,
                                                site: selectedSiteRow.name,
                                                paused,
                                            })
                                        }
                                    />
                                </div>
                            </div>

                            {/* Site Quick Actions - explicitly targeting selectedSiteRow.name */}
                            <div>
                                <div className="fb-section-title">Quick actions ({selectedSiteRow.name})</div>
                                <div className="fb-row">
                                    <button
                                        type="button"
                                        className="fb-btn"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.OpenDesk,
                                                site: selectedSiteRow.name,
                                            })
                                        }
                                    >
                                        Open Desk
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.RunRecipe,
                                                recipe: DashboardRecipe.Migrate,
                                                site: selectedSiteRow.name,
                                            })
                                        }
                                    >
                                        Migrate {selectedSiteRow.name} <TierMarker tier={2} />
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.RunRecipe,
                                                recipe: DashboardRecipe.ClearCache,
                                                site: selectedSiteRow.name,
                                            })
                                        }
                                    >
                                        Clear Cache
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-ghost"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.RunRecipe,
                                                recipe: DashboardRecipe.ClearWebsiteCache,
                                                site: selectedSiteRow.name,
                                            })
                                        }
                                    >
                                        Clear Website Cache
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-ghost"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.OpenConsole,
                                                site: selectedSiteRow.name,
                                                consoleKind: 'python',
                                            })
                                        }
                                    >
                                        Python Console
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-ghost"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.OpenConsole,
                                                site: selectedSiteRow.name,
                                                consoleKind: 'db',
                                            })
                                        }
                                    >
                                        DB Console
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Backups */}
                        <div className="fb-card">
                            <div className="fb-space-between">
                                <div>
                                    <h3 className="fb-card-title">Backups ({selectedSiteRow.name})</h3>
                                    <div className="fb-muted">
                                        Showing up to 10 most recent artifacts under sites/{selectedSiteRow.name}
                                        /private/backups.
                                    </div>
                                </div>
                                <div className="fb-row">
                                    <label className="fb-row" style={{ gap: 5, cursor: 'pointer', fontSize: 12 }}>
                                        <input
                                            type="checkbox"
                                            checked={ui.backupWithFiles}
                                            onChange={(e) => onUpdateUi({ backupWithFiles: e.target.checked })}
                                        />
                                        <span>Include files</span>
                                    </label>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary"
                                        disabled={!selectedSiteRow.backupDiskSpaceOk}
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.BackupSite,
                                                site: selectedSiteRow.name,
                                                withFiles: ui.backupWithFiles,
                                            })
                                        }
                                    >
                                        Backup {selectedSiteRow.name} <TierMarker tier={2} />
                                    </button>
                                </div>
                            </div>

                            {!selectedSiteRow.backupDiskSpaceOk && selectedSiteRow.backupDiskSpaceWarning ? (
                                <div className="fb-banner fb-banner-error">
                                    {selectedSiteRow.backupDiskSpaceWarning}
                                </div>
                            ) : null}

                            <div className="fb-table-wrap">
                                <table className="fb-table">
                                    <thead>
                                        <tr>
                                            <th>Timestamp</th>
                                            <th>Type</th>
                                            <th>Size</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {displayedBackups.length === 0 ? (
                                            <tr>
                                                <td colSpan={4} className="fb-muted">
                                                    No backup artifacts found for {selectedSiteRow.name}.
                                                </td>
                                            </tr>
                                        ) : (
                                            displayedBackups.map((bk) => (
                                                <tr key={bk.dbPath}>
                                                    <td className="fb-mono">
                                                        <div>{bk.timestamp}</div>
                                                        {verifyInlineSha && verifyInlineSha.dbPath === bk.dbPath ? (
                                                            <div className="fb-muted">
                                                                {verifyInlineSha.ok
                                                                    ? `sha256: ${verifyInlineSha.sha256}`
                                                                    : verifyInlineSha.message}
                                                            </div>
                                                        ) : null}
                                                    </td>
                                                    <td>
                                                        <StatusBadge
                                                            status={bk.hasFiles ? 'healthy' : 'neutral'}
                                                            label={bk.hasFiles ? 'Full' : 'DB-only'}
                                                        />
                                                    </td>
                                                    <td>{formatBytes(bk.dbSizeBytes)}</td>
                                                    <td>
                                                        <div className="fb-row">
                                                            <button
                                                                type="button"
                                                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                                                onClick={() =>
                                                                    onAction({
                                                                        kind: DashboardActionKind.VerifyBackup,
                                                                        site: selectedSiteRow.name,
                                                                        dbPath: bk.dbPath,
                                                                    })
                                                                }
                                                            >
                                                                Verify
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="fb-btn fb-btn-secondary fb-btn-sm"
                                                                onClick={() =>
                                                                    setPendingRestore({
                                                                        mode: 'restore',
                                                                        backup: bk,
                                                                        targetSite: selectedSiteRow.name,
                                                                        typedConfirmation: '',
                                                                    })
                                                                }
                                                            >
                                                                Restore
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="fb-btn fb-btn-secondary fb-btn-sm"
                                                                disabled={cloneTargets.length === 0}
                                                                title={
                                                                    cloneTargets.length === 0
                                                                        ? 'Create another site first to clone into it'
                                                                        : 'Clone backup into another site'
                                                                }
                                                                onClick={() =>
                                                                    setPendingRestore({
                                                                        mode: 'clone',
                                                                        backup: bk,
                                                                        targetSite: cloneTargets[0] ?? '',
                                                                        typedConfirmation: '',
                                                                    })
                                                                }
                                                            >
                                                                Clone to…
                                                            </button>
                                                            <button
                                                                type="button"
                                                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                                                onClick={() =>
                                                                    onAction({
                                                                        kind: DashboardActionKind.RevealBackup,
                                                                        site: selectedSiteRow.name,
                                                                        dbPath: bk.dbPath,
                                                                    })
                                                                }
                                                            >
                                                                Reveal
                                                            </button>
                                                        </div>
                                                    </td>
                                                </tr>
                                            ))
                                        )}
                                    </tbody>
                                </table>
                            </div>

                            {pendingRestore ? (
                                <div className="fb-inline-box">
                                    <div className="fb-space-between" style={{ marginBottom: 8 }}>
                                        <strong>
                                            {pendingRestore.mode === 'clone'
                                                ? `Clone backup ${pendingRestore.backup.timestamp} from ${selectedSiteRow.name}`
                                                : `Restore backup ${pendingRestore.backup.timestamp} into ${selectedSiteRow.name}`}
                                        </strong>
                                        <button
                                            type="button"
                                            className="fb-btn fb-btn-ghost fb-btn-sm"
                                            onClick={() => setPendingRestore(null)}
                                        >
                                            Cancel
                                        </button>
                                    </div>
                                    <div className="fb-row">
                                        {pendingRestore.mode === 'clone' ? (
                                            <select
                                                className="fb-select"
                                                aria-label="Clone target site"
                                                value={pendingRestore.targetSite}
                                                onChange={(e) =>
                                                    setPendingRestore({
                                                        ...pendingRestore,
                                                        targetSite: e.target.value,
                                                        typedConfirmation: '',
                                                    })
                                                }
                                            >
                                                {cloneTargets.map((t) => (
                                                    <option key={t} value={t}>
                                                        {t}
                                                    </option>
                                                ))}
                                            </select>
                                        ) : null}
                                        <input
                                            className="fb-input"
                                            placeholder={`Type ${pendingRestore.targetSite} to confirm`}
                                            value={pendingRestore.typedConfirmation}
                                            onChange={(e) =>
                                                setPendingRestore({
                                                    ...pendingRestore,
                                                    typedConfirmation: e.target.value,
                                                })
                                            }
                                        />
                                        <button
                                            type="button"
                                            className="fb-btn fb-btn-danger"
                                            disabled={
                                                !pendingRestore.targetSite ||
                                                pendingRestore.typedConfirmation !== pendingRestore.targetSite
                                            }
                                            onClick={() => {
                                                onAction({
                                                    kind: DashboardActionKind.RestoreBackup,
                                                    sourceSite: selectedSiteRow.name,
                                                    dbPath: pendingRestore.backup.dbPath,
                                                    targetSite: pendingRestore.targetSite,
                                                    typedConfirmation: pendingRestore.typedConfirmation,
                                                    mode: pendingRestore.mode,
                                                });
                                                setPendingRestore(null);
                                            }}
                                        >
                                            {pendingRestore.mode === 'clone'
                                                ? `Clone to ${pendingRestore.targetSite}`
                                                : `Restore ${pendingRestore.targetSite}`}{' '}
                                            <TierMarker tier={2} />
                                        </button>
                                    </div>
                                </div>
                            ) : null}
                        </div>

                        {/* Host Mapping Preview */}
                        <div className="fb-card">
                            <h3 className="fb-card-title">Host Mapping Preview (Read-Only)</h3>
                            <div className="fb-muted">
                                Preview only - the extension never modifies <span className="fb-mono">/etc/hosts</span>{' '}
                                automatically.
                            </div>
                            <div className="fb-space-between">
                                <code className="fb-preview-cmd" style={{ flex: 1 }}>
                                    {selectedSiteRow.hostMappingLine}
                                </code>
                                <div className="fb-row">
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-secondary fb-btn-sm"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.CopyText,
                                                text: selectedSiteRow.hostMappingLine,
                                                label: '/etc/hosts line',
                                            })
                                        }
                                    >
                                        Copy line
                                    </button>
                                    <button
                                        type="button"
                                        className="fb-btn fb-btn-ghost fb-btn-sm"
                                        onClick={() =>
                                            onAction({
                                                kind: DashboardActionKind.CopyText,
                                                text: selectedSiteRow.hostMappingCommand,
                                                label: 'bench add-to-hosts command',
                                            })
                                        }
                                    >
                                        Copy command
                                    </button>
                                </div>
                            </div>
                        </div>

                        {/* Danger Zone */}
                        <div className="fb-danger-zone">
                            <h3 className="fb-danger-title">Danger zone</h3>
                            <div className="fb-muted">
                                Permanently drops the database and files for <strong>{selectedSiteRow.name}</strong>.
                                Also requires Tier-2 confirmation.
                            </div>
                            <div className="fb-row">
                                <input
                                    className="fb-input"
                                    aria-label={`Type ${selectedSiteRow.name} to confirm drop`}
                                    placeholder={`Type ${selectedSiteRow.name} to confirm`}
                                    value={dropConfirm}
                                    onChange={(e) => setDropConfirm(e.target.value)}
                                />
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-danger"
                                    disabled={dropConfirm !== selectedSiteRow.name}
                                    onClick={() => {
                                        onAction({
                                            kind: DashboardActionKind.DropSite,
                                            site: selectedSiteRow.name,
                                            typedConfirmation: dropConfirm,
                                        });
                                        setDropConfirm('');
                                    }}
                                >
                                    Drop {selectedSiteRow.name}
                                </button>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="fb-empty-state">Select a site or create a new site to manage it here.</div>
                )}
            </div>
        </div>
    );
}
