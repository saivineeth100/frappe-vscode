import { escapeHtml } from './webview_session';

/**
 * Pure HTML renderer for F010 Bench Control Panel Dashboard.
 *
 * Enforces strict nonce-based CSP, mandatory HTML escaping on all dynamic fields,
 * WAI-ARIA keyboard/tab accessibility, VS Code theme tokens, and lightweight state
 * persistence via `vscode.getState()/setState()` (`retainContextWhenHidden: false`).
 */

export interface DashboardProcessRow {
    readonly id: string;
    readonly operation: string;
    readonly status: string;
    readonly pid?: number;
    readonly owned?: boolean;
}

export interface DashboardAppRow {
    readonly name: string;
    readonly version?: string;
    readonly installedOnSite?: boolean | 'unknown';
    readonly gitBranch?: string;
    readonly gitDirty?: boolean | 'unknown';
}

export interface DashboardHealthRow {
    readonly id: string;
    readonly label: string;
    readonly status: string;
    readonly detail: string;
    readonly repairHint?: string;
}

export interface BenchDashboardState {
    readonly viewState: 'loading' | 'ready' | 'partial' | 'empty' | 'unavailable';
    readonly generation: number;
    readonly benchRoot?: string;
    readonly activeSite?: string;
    readonly cliDefaultSite?: string;
    readonly availableSites: readonly string[];
    readonly developerMode?: boolean;
    readonly maintenanceMode?: boolean;
    readonly externalServerDetected?: boolean;
    readonly webserverPort?: number;
    readonly processes: readonly DashboardProcessRow[];
    readonly apps: readonly DashboardAppRow[];
    readonly healthChecks: readonly DashboardHealthRow[];
    readonly statusMessage?: string;
}

function formatModeBadge(label: string, val: boolean | undefined): string {
    const text = val === true ? 'ON' : val === false ? 'OFF' : 'UNKNOWN';
    const cls = val === true ? 'badge-healthy' : val === false ? 'badge-unknown' : 'badge-unknown';
    return `<span class="mode-pill">${escapeHtml(label)}: <span class="badge ${cls}">${text}</span></span>`;
}

export function renderBenchDashboardHtml(state: BenchDashboardState, security: { csp: string; nonce: string }): string {
    const benchLabel = escapeHtml(state.benchRoot ?? 'No Bench Connected');
    const activeSiteLabel = escapeHtml(state.activeSite ?? 'Unavailable / Unselected');
    const cliDefaultLabel = escapeHtml(state.cliDefaultSite ?? 'Unknown');
    const statusBanner = state.statusMessage
        ? `<div class="banner" role="status">${escapeHtml(state.statusMessage)}</div>`
        : '';

    const modeSummary = `<div class="modes-bar" aria-label="Active site modes">
      ${formatModeBadge('Developer Mode', state.developerMode)}
      ${formatModeBadge('Maintenance Mode', state.maintenanceMode)}
      <button type="button" class="secondary" data-action="reviewModes">Review change…</button>
    </div>`;

    const healthRows =
        state.healthChecks.length > 0
            ? state.healthChecks
                  .map(
                      (c) => `
                  <tr>
                      <td>${escapeHtml(c.label)}</td>
                      <td><span class="badge badge-${escapeHtml(c.status)}">${escapeHtml(c.status)}</span></td>
                      <td>${escapeHtml(c.detail)}${c.repairHint ? `<div class="hint">${escapeHtml(c.repairHint)}</div>` : ''}</td>
                  </tr>`,
                  )
                  .join('')
            : `<tr><td colspan="3" class="muted">No health observations yet. Click Refresh to probe.</td></tr>`;

    const allProcessRows: string[] = state.processes.map(
        (p) => `
                  <tr>
                      <td>${escapeHtml(p.operation)}</td>
                      <td><span class="badge badge-${p.owned === false ? 'unknown' : 'healthy'}">${p.owned === false ? 'External (unowned)' : 'Owned'}</span></td>
                      <td>${escapeHtml(p.status)}</td>
                      <td>${p.pid !== undefined ? escapeHtml(String(p.pid)) : '—'}</td>
                      <td>${
                          p.owned === false
                              ? '<span class="muted">Read-only</span>'
                              : `<button type="button" data-action="viewProcessOutput" data-arg="${escapeHtml(p.id)}">Output</button>
                                 <button type="button" data-action="stopProcess" data-arg="${escapeHtml(p.id)}">Stop</button>`
                      }</td>
                  </tr>`,
    );
    if (state.externalServerDetected && !state.processes.some((p) => p.operation === 'start' && p.owned !== false)) {
        const webPort = state.webserverPort ?? 8000;
        allProcessRows.push(`
                  <tr>
                      <td>web (port ${escapeHtml(String(webPort))})</td>
                      <td><span class="badge badge-unknown">External (unowned)</span></td>
                      <td>listening</td>
                      <td>—</td>
                      <td><span class="muted">Not owned by extension</span></td>
                  </tr>`);
    }
    const processRows =
        allProcessRows.length > 0
            ? allProcessRows.join('')
            : `<tr><td colspan="5" class="muted">No Bench processes detected.</td></tr>`;

    const siteRows =
        state.availableSites.length > 0
            ? state.availableSites
                  .map((site) => {
                      const isActive = site === state.activeSite;
                      const isDefault = site === state.cliDefaultSite;
                      const flags = [isActive ? 'Active Editor Site' : '', isDefault ? 'CLI Default' : '']
                          .filter(Boolean)
                          .join(' · ');
                      return `
                  <tr>
                      <td>${escapeHtml(site)}</td>
                      <td>${escapeHtml(flags || 'Discovered')}</td>
                      <td>
                          <button type="button" data-action="switchSite" data-arg="${escapeHtml(site)}">Select</button>
                      </td>
                  </tr>`;
                  })
                  .join('')
            : `<tr><td colspan="3" class="muted">No Frappe sites discovered under sites/.</td></tr>`;

    const appRows =
        state.apps.length > 0
            ? state.apps
                  .map((app) => {
                      const installLabel =
                          app.installedOnSite === true
                              ? 'Installed'
                              : app.installedOnSite === false
                                ? 'Not Installed'
                                : 'Unknown';
                      const gitLabel = app.gitBranch
                          ? `${app.gitBranch}${app.gitDirty === true ? ' (dirty)' : app.gitDirty === false ? ' (clean)' : ''}`
                          : '—';
                      return `
                  <tr>
                      <td>${escapeHtml(app.name)}</td>
                      <td>${escapeHtml(app.version ?? '—')}</td>
                      <td>${escapeHtml(gitLabel)}</td>
                      <td>${escapeHtml(installLabel)}</td>
                  </tr>`;
                  })
                  .join('')
            : `<tr><td colspan="4" class="muted">No apps discovered in this Bench.</td></tr>`;

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${escapeHtml(security.csp)}" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Frappe Bench Dashboard</title>
<style>
  body {
    font-family: var(--vscode-font-family);
    color: var(--vscode-foreground);
    background: var(--vscode-editor-background);
    padding: 16px;
    line-height: 1.5;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    border-bottom: 1px solid var(--vscode-panel-border);
    padding-bottom: 12px;
    margin-bottom: 16px;
  }
  .meta { font-size: 12px; color: var(--vscode-descriptionForeground); }
  .modes-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 8px; font-size: 12px; }
  .mode-pill { display: inline-flex; align-items: center; gap: 4px; }
  .actions { display: flex; flex-wrap: wrap; gap: 6px; }
  button {
    background: var(--vscode-button-background);
    color: var(--vscode-button-foreground);
    border: 1px solid transparent;
    padding: 5px 10px;
    border-radius: 3px;
    cursor: pointer;
  }
  button.secondary {
    background: var(--vscode-button-secondaryBackground);
    color: var(--vscode-button-secondaryForeground);
  }
  button:hover { background: var(--vscode-button-hoverBackground); }
  button:focus-visible { outline: 2px solid var(--vscode-focusBorder); outline-offset: 1px; }
  .tabs { display: flex; gap: 8px; margin-bottom: 14px; }
  .tab[aria-selected="true"] {
    background: var(--vscode-button-background);
    color: var(--vscode-button-foreground);
  }
  .tab[aria-selected="false"] {
    background: var(--vscode-button-secondaryBackground);
    color: var(--vscode-button-secondaryForeground);
  }
  .panel[hidden] { display: none; }
  table { width: 100%; border-collapse: collapse; margin-top: 8px; }
  th, td {
    text-align: left;
    padding: 8px;
    border-bottom: 1px solid var(--vscode-panel-border);
  }
  .muted, .hint { color: var(--vscode-descriptionForeground); font-size: 12px; }
  .banner {
    padding: 8px 12px;
    margin-bottom: 12px;
    border: 1px solid var(--vscode-panel-border);
    background: var(--vscode-editorWidget-background);
  }
  .badge { padding: 2px 6px; border-radius: 3px; font-size: 11px; text-transform: uppercase; }
  .badge-healthy { background: var(--vscode-testing-iconPassed); color: #000; }
  .badge-unhealthy, .badge-denied { background: var(--vscode-testing-iconFailed); color: #fff; }
  .badge-unknown, .badge-absent, .badge-timeout { background: var(--vscode-badge-background); color: var(--vscode-badge-foreground); }
</style>
</head>
<body>
  <header>
    <div>
      <h1>Frappe Bench Dashboard</h1>
      <div class="meta">Bench: <strong>${benchLabel}</strong> · Active Site: <strong>${activeSiteLabel}</strong> · CLI Default: ${cliDefaultLabel} · State: ${escapeHtml(state.viewState)}</div>
      ${modeSummary}
    </div>
    <div class="actions">
      <button type="button" data-action="refresh">Refresh</button>
      <button type="button" data-action="startServer">Server Control</button>
      <button type="button" data-action="clearCache">Clear Cache</button>
      <button type="button" data-action="buildWatch">Build/Watch…</button>
      <button type="button" data-action="migrate">Migrate Site</button>
      <button type="button" data-action="backup">Backup…</button>
      <button type="button" data-action="restoreClone">Restore/Clone…</button>
      <button type="button" data-action="openDesk">Open Desk…</button>
      <button type="button" data-action="logs">Logs</button>
      <button type="button" data-action="console">Console…</button>
      <button type="button" data-action="manageSite">Manage Site</button>
      <button type="button" data-action="manageApps">New app / Manage Apps…</button>
    </div>
  </header>

  ${statusBanner}

  <div class="tabs" role="tablist" aria-label="Bench Dashboard Sections">
    <button class="tab" role="tab" id="tab-health" tabindex="0" aria-controls="panel-health" aria-selected="true" data-tab="health">Health</button>
    <button class="tab" role="tab" id="tab-processes" tabindex="-1" aria-controls="panel-processes" aria-selected="false" data-tab="processes">Processes</button>
    <button class="tab" role="tab" id="tab-sites" tabindex="-1" aria-controls="panel-sites" aria-selected="false" data-tab="sites">Sites</button>
    <button class="tab" role="tab" id="tab-apps" tabindex="-1" aria-controls="panel-apps" aria-selected="false" data-tab="apps">Apps</button>
  </div>

  <section id="panel-health" class="panel" role="tabpanel" aria-labelledby="tab-health">
    <table>
      <thead><tr><th>Component</th><th>Status</th><th>Observation</th></tr></thead>
      <tbody>${healthRows}</tbody>
    </table>
  </section>

  <section id="panel-processes" class="panel" role="tabpanel" aria-labelledby="tab-processes" hidden>
    <table>
      <thead><tr><th>Operation</th><th>Ownership</th><th>Status</th><th>PID</th><th>Action</th></tr></thead>
      <tbody>${processRows}</tbody>
    </table>
  </section>

  <section id="panel-sites" class="panel" role="tabpanel" aria-labelledby="tab-sites" hidden>
    <table>
      <thead><tr><th>Site</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>${siteRows}</tbody>
    </table>
  </section>

  <section id="panel-apps" class="panel" role="tabpanel" aria-labelledby="tab-apps" hidden>
    <table>
      <thead><tr><th>App</th><th>Version</th><th>Git Branch / Status</th><th>Active Site Status</th></tr></thead>
      <tbody>${appRows}</tbody>
    </table>
  </section>

  <script nonce="${escapeHtml(security.nonce)}">
    (function () {
      const vscode = acquireVsCodeApi();
      const saved = vscode.getState() || { activeTab: 'health' };
      const tabs = Array.from(document.querySelectorAll('.tab'));
      function activateTab(tabName, moveFocus) {
        tabs.forEach((btn) => {
          const selected = btn.getAttribute('data-tab') === tabName;
          btn.setAttribute('aria-selected', selected ? 'true' : 'false');
          btn.setAttribute('tabindex', selected ? '0' : '-1');
          if (selected && moveFocus) {
            btn.focus();
          }
        });
        document.querySelectorAll('.panel').forEach((panel) => {
          panel.hidden = panel.id !== 'panel-' + tabName;
        });
        vscode.setState({ activeTab: tabName });
      }
      activateTab(saved.activeTab || 'health', false);
      tabs.forEach((btn, idx) => {
        btn.addEventListener('click', () => activateTab(btn.getAttribute('data-tab'), false));
        btn.addEventListener('keydown', (e) => {
          let nextIdx = -1;
          if (e.key === 'ArrowRight') nextIdx = (idx + 1) % tabs.length;
          else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + tabs.length) % tabs.length;
          else if (e.key === 'Home') nextIdx = 0;
          else if (e.key === 'End') nextIdx = tabs.length - 1;
          if (nextIdx >= 0) {
            e.preventDefault();
            activateTab(tabs[nextIdx].getAttribute('data-tab'), true);
          }
        });
      });
      document.querySelectorAll('[data-action]').forEach((btn) => {
        btn.addEventListener('click', () => {
          vscode.postMessage({
            type: 'action',
            generation: ${state.generation},
            payload: {
              action: btn.getAttribute('data-action'),
              arg: btn.getAttribute('data-arg') || undefined,
            },
          });
        });
      });
    })();
  </script>
</body>
</html>`;
}
