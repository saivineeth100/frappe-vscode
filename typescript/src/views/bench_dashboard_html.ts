/**
 * Pure HTML renderer for F010 Bench Control Panel Dashboard.
 *
 * Enforces strict nonce-based CSP, mandatory HTML escaping on all dynamic fields,
 * ARIA keyboard/tab accessibility, VS Code theme tokens, and lightweight state
 * persistence via `vscode.getState()/setState()` (`retainContextWhenHidden: false`).
 */

export interface DashboardProcessRow {
    readonly id: string;
    readonly operation: string;
    readonly status: string;
    readonly pid?: number;
}

export interface DashboardAppRow {
    readonly name: string;
    readonly version?: string;
    readonly installedOnSite?: boolean | 'unknown';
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
    readonly processes: readonly DashboardProcessRow[];
    readonly apps: readonly DashboardAppRow[];
    readonly healthChecks: readonly DashboardHealthRow[];
    readonly statusMessage?: string;
}

function escapeHtmlLocal(raw: string): string {
    return raw
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

export function renderBenchDashboardHtml(
    state: BenchDashboardState,
    security: { csp: string; nonce: string },
): string {
    const benchLabel = escapeHtmlLocal(state.benchRoot ?? 'No Bench Connected');
    const activeSiteLabel = escapeHtmlLocal(state.activeSite ?? 'Unavailable / Unselected');
    const cliDefaultLabel = escapeHtmlLocal(state.cliDefaultSite ?? 'Unknown');
    const statusBanner = state.statusMessage
        ? `<div class="banner" role="status">${escapeHtmlLocal(state.statusMessage)}</div>`
        : '';

    const healthRows =
        state.healthChecks.length > 0
            ? state.healthChecks
                  .map(
                      (c) => `
                  <tr>
                      <td>${escapeHtmlLocal(c.label)}</td>
                      <td><span class="badge badge-${escapeHtmlLocal(c.status)}">${escapeHtmlLocal(c.status)}</span></td>
                      <td>${escapeHtmlLocal(c.detail)}${c.repairHint ? `<div class="hint">${escapeHtmlLocal(c.repairHint)}</div>` : ''}</td>
                  </tr>`,
                  )
                  .join('')
            : `<tr><td colspan="3" class="muted">No health observations yet. Click Refresh Health to probe.</td></tr>`;

    const processRows =
        state.processes.length > 0
            ? state.processes
                  .map(
                      (p) => `
                  <tr>
                      <td>${escapeHtmlLocal(p.operation)}</td>
                      <td>${escapeHtmlLocal(p.status)}</td>
                      <td>${p.pid !== undefined ? escapeHtmlLocal(String(p.pid)) : '—'}</td>
                      <td><button type="button" data-action="stopProcess" data-arg="${escapeHtmlLocal(p.id)}">Stop</button></td>
                  </tr>`,
                  )
                  .join('')
            : `<tr><td colspan="4" class="muted">No extension-owned Bench processes running.</td></tr>`;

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
                      <td>${escapeHtmlLocal(site)}</td>
                      <td>${escapeHtmlLocal(flags || 'Discovered')}</td>
                      <td>
                          <button type="button" data-action="switchSite" data-arg="${escapeHtmlLocal(site)}">Select</button>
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
                      return `
                  <tr>
                      <td>${escapeHtmlLocal(app.name)}</td>
                      <td>${escapeHtmlLocal(app.version ?? '—')}</td>
                      <td>${escapeHtmlLocal(installLabel)}</td>
                  </tr>`;
                  })
                  .join('')
            : `<tr><td colspan="3" class="muted">No apps discovered in this Bench.</td></tr>`;

    return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta http-equiv="Content-Security-Policy" content="${escapeHtmlLocal(security.csp)}" />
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
    align-items: center;
    gap: 12px;
    border-bottom: 1px solid var(--vscode-panel-border);
    padding-bottom: 12px;
    margin-bottom: 16px;
  }
  .meta { font-size: 12px; color: var(--vscode-descriptionForeground); }
  .actions { display: flex; flex-wrap: wrap; gap: 8px; }
  button {
    background: var(--vscode-button-background);
    color: var(--vscode-button-foreground);
    border: 1px solid transparent;
    padding: 5px 10px;
    border-radius: 3px;
    cursor: pointer;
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
      <div class="meta">Bench: <strong>${benchLabel}</strong> · Active Site: <strong>${activeSiteLabel}</strong> · CLI Default: ${cliDefaultLabel} · State: ${escapeHtmlLocal(state.viewState)}</div>
    </div>
    <div class="actions">
      <button type="button" data-action="refresh">Refresh</button>
      <button type="button" data-action="startServer">Start Dev Server</button>
      <button type="button" data-action="clearCache">Clear Cache</button>
      <button type="button" data-action="migrate">Migrate Site</button>
      <button type="button" data-action="manageSite">Manage Site</button>
      <button type="button" data-action="manageApps">Manage Apps</button>
    </div>
  </header>

  ${statusBanner}

  <div class="tabs" role="tablist" aria-label="Bench Dashboard Sections">
    <button class="tab" role="tab" id="tab-health" aria-controls="panel-health" aria-selected="true" data-tab="health">Health</button>
    <button class="tab" role="tab" id="tab-processes" aria-controls="panel-processes" aria-selected="false" data-tab="processes">Processes</button>
    <button class="tab" role="tab" id="tab-sites" aria-controls="panel-sites" aria-selected="false" data-tab="sites">Sites</button>
    <button class="tab" role="tab" id="tab-apps" aria-controls="panel-apps" aria-selected="false" data-tab="apps">Apps</button>
  </div>

  <section id="panel-health" class="panel" role="tabpanel" aria-labelledby="tab-health">
    <table>
      <thead><tr><th>Component</th><th>Status</th><th>Observation</th></tr></thead>
      <tbody>${healthRows}</tbody>
    </table>
  </section>

  <section id="panel-processes" class="panel" role="tabpanel" aria-labelledby="tab-processes" hidden>
    <table>
      <thead><tr><th>Operation</th><th>Status</th><th>PID</th><th>Action</th></tr></thead>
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
      <thead><tr><th>App</th><th>Version</th><th>Active Site Status</th></tr></thead>
      <tbody>${appRows}</tbody>
    </table>
  </section>

  <script nonce="${escapeHtmlLocal(security.nonce)}">
    (function () {
      const vscode = acquireVsCodeApi();
      const saved = vscode.getState() || { activeTab: 'health' };
      function activateTab(tabName) {
        document.querySelectorAll('.tab').forEach((btn) => {
          const selected = btn.getAttribute('data-tab') === tabName;
          btn.setAttribute('aria-selected', selected ? 'true' : 'false');
        });
        document.querySelectorAll('.panel').forEach((panel) => {
          panel.hidden = panel.id !== 'panel-' + tabName;
        });
        vscode.setState({ activeTab: tabName });
      }
      activateTab(saved.activeTab || 'health');
      document.querySelectorAll('.tab').forEach((btn) => {
        btn.addEventListener('click', () => activateTab(btn.getAttribute('data-tab')));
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
