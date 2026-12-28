import * as vscode from 'vscode';
import {
    formatNewAppSummary,
    inspectBenchAppInventory,
    inspectRepoGitStatus,
    validateGitBranch,
    validateNewAppName,
    type NewAppWizardMetadata,
} from '../../commands/app_commands';
import { listSiteBackupArtifacts } from '../../commands/backup_commands';
import { EffectGateway } from '../../commands/effects';
import { buildHostMappingPreview, inspectSiteEffectiveModes, validateSiteName } from '../../commands/site_commands';
import type { BenchWorkflows } from './benchWorkflows';

export interface BenchQuickPickContext {
    readonly gateway: EffectGateway;
    readonly workflows: BenchWorkflows;
    readonly outputChannel: vscode.LogOutputChannel;
    getBenchRoot(): string | undefined;
    getActiveSite(): string | undefined;
    getAvailableSites(): readonly string[];
    getBenchAppNames(): readonly string[];
}

export async function runServerControlQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    const benchRoot = ctx.getBenchRoot();
    if (!benchRoot) {
        void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
        return;
    }
    const running = ctx.gateway.listManagedProcessGroups().filter((g) => g.benchRoot === benchRoot);
    const serverRunning = running.filter((g) => g.operation !== 'watch');
    const picked = await vscode.window.showQuickPick(
        [
            { label: '$(play) Start Bench Dev Server', action: 'start' as const },
            {
                label: '$(debug-stop) Stop Extension-Owned Dev Server',
                description: serverRunning.length > 0 ? `${serverRunning.length} running` : 'None running',
                action: 'stop' as const,
            },
            { label: '$(debug-restart) Restart Extension-Owned Dev Server', action: 'restart' as const },
            ...(running.length > 0
                ? [
                      {
                          label: '$(output) Show Managed Process Output',
                          description: `${running.length} active process group(s)`,
                          action: 'output' as const,
                      },
                  ]
                : []),
        ],
        { placeHolder: 'Manage extension-owned Bench dev server process group' },
    );
    if (!picked) {
        return;
    }
    if (picked.action === 'output') {
        ctx.outputChannel.show(true);
        for (const group of running) {
            ctx.workflows.viewProcessOutput(group.id);
        }
        return;
    }
    if (picked.action === 'start') {
        await ctx.workflows.startServer();
    } else if (picked.action === 'stop') {
        await ctx.workflows.stopServer();
    } else {
        await ctx.workflows.restartServer();
    }
}

export async function runManageSiteQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    const benchRoot = ctx.getBenchRoot();
    if (!benchRoot) {
        void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
        return;
    }
    const activeSite = ctx.getActiveSite();
    const picked = await vscode.window.showQuickPick(
        [
            { label: '$(add) Create New Site', action: 'create' as const },
            { label: '$(trash) Drop Existing Site', action: 'drop' as const },
            { label: '$(settings-gear) Inspect / Toggle Developer & Maintenance Mode', action: 'modes' as const },
            { label: '$(globe) Preview Host Mapping (add-to-hosts / /etc/hosts)', action: 'hosts' as const },
            { label: '$(archive) Backup Site', action: 'backup' as const },
            { label: '$(history) Restore Site from Backup', action: 'restore' as const },
            { label: '$(copy) Clone Site via Verified Backup', action: 'clone' as const },
        ],
        { placeHolder: `Manage Frappe Site (Active: ${activeSite ?? 'None'})` },
    );
    if (!picked) {
        return;
    }

    if (picked.action === 'create') {
        const siteName = await vscode.window.showInputBox({
            prompt: 'Enter new site name (e.g., dev.localhost)',
            validateInput: (val) => {
                const check = validateSiteName(benchRoot, val, { mustNotExist: true });
                return check.ok ? undefined : check.reason;
            },
        });
        if (!siteName) {
            return;
        }
        const dbType = (await vscode.window.showQuickPick(['mariadb', 'postgres', 'sqlite'], {
            placeHolder: 'Select database backend',
        })) as 'mariadb' | 'postgres' | 'sqlite' | undefined;
        if (!dbType) {
            return;
        }
        await ctx.workflows.createSite({ siteName, dbType, installApps: [], makeActive: false });
        return;
    }

    if (picked.action === 'drop') {
        const target = await vscode.window.showQuickPick([...ctx.getAvailableSites()], {
            placeHolder: 'Select site to DROP (destructive)',
        });
        if (!target) {
            return;
        }
        const typed = await vscode.window.showInputBox({
            prompt: `Type exact site name "${target}" to confirm DROP`,
        });
        if (typed !== target) {
            void vscode.window.showInformationMessage('Drop site cancelled (site name did not match).');
            return;
        }
        await ctx.workflows.dropSite({ site: target, typedConfirmation: typed });
        return;
    }

    if (picked.action === 'modes') {
        if (!activeSite) {
            void vscode.window.showWarningMessage('Select an active Frappe site first.');
            return;
        }
        const modes = inspectSiteEffectiveModes(benchRoot, activeSite);
        const modePick = await vscode.window.showQuickPick(
            [
                {
                    label: `Developer Mode: ${modes.developerMode.value === undefined ? 'Unknown' : modes.developerMode.value ? 'ON' : 'OFF'}`,
                    description: `Provenance: ${modes.developerMode.provenance}`,
                    key: 'developer_mode' as const,
                    nextValue: !(modes.developerMode.value ?? false),
                },
                {
                    label: `Maintenance Mode: ${modes.maintenanceMode.value === undefined ? 'Unknown' : modes.maintenanceMode.value ? 'ON' : 'OFF'}`,
                    description: `Provenance: ${modes.maintenanceMode.provenance}`,
                    key: 'maintenance_mode' as const,
                    nextValue: !(modes.maintenanceMode.value ?? false),
                },
            ],
            { placeHolder: `Toggle mode for ${activeSite}` },
        );
        if (!modePick) {
            return;
        }
        const res = await ctx.workflows.setSiteMode({
            site: activeSite,
            key: modePick.key,
            enabled: modePick.nextValue,
        });
        if (res.status === 'succeeded') {
            void vscode.window.showInformationMessage(res.message);
        }
        return;
    }

    if (picked.action === 'hosts') {
        const target = activeSite ?? (await vscode.window.showQuickPick([...ctx.getAvailableSites()]));
        if (!target) {
            return;
        }
        const preview = buildHostMappingPreview(target);
        const cmdHint = `bench --site ${preview.siteName} add-to-hosts`;
        const action = await vscode.window.showInformationMessage(
            `${preview.previewLine} - ${preview.note} Run "${cmdHint}" manually if desired.`,
            'Copy /etc/hosts Line',
            'Copy bench add-to-hosts Command',
        );
        if (action === 'Copy /etc/hosts Line') {
            await vscode.env.clipboard.writeText(preview.previewLine);
            vscode.window.setStatusBarMessage(`Copied "${preview.previewLine}"`, 2500);
        } else if (action === 'Copy bench add-to-hosts Command') {
            await vscode.env.clipboard.writeText(cmdHint);
            vscode.window.setStatusBarMessage(`Copied "${cmdHint}"`, 2500);
        }
        return;
    }

    if (picked.action === 'backup') {
        if (!activeSite) {
            void vscode.window.showWarningMessage('Select an active Frappe site first.');
            return;
        }
        const mode = await vscode.window.showQuickPick(
            [
                { label: 'Database & Config Only', withFiles: false },
                { label: 'Full Backup (Database + Public & Private Files)', withFiles: true },
            ],
            { placeHolder: `Backup components for ${activeSite}` },
        );
        if (!mode) {
            return;
        }
        await ctx.workflows.backupSite({ site: activeSite, withFiles: mode.withFiles });
        return;
    }

    const sourceSite =
        picked.action === 'clone'
            ? await vscode.window.showQuickPick([...ctx.getAvailableSites()], {
                  placeHolder: 'Select source site containing backup',
              })
            : activeSite;
    if (!sourceSite) {
        void vscode.window.showWarningMessage('Select a source Frappe site first.');
        return;
    }
    const artifacts = listSiteBackupArtifacts(benchRoot, sourceSite);
    if (artifacts.length === 0) {
        void vscode.window.showInformationMessage(`No backup artifacts found for ${sourceSite}.`);
        return;
    }
    const pickedArt = await vscode.window.showQuickPick(
        artifacts.map((a) => ({
            label: `${a.timestamp} (${a.hasFiles ? 'Full' : 'DB-only'})`,
            description: `${a.dbSizeBytes} bytes`,
            artifact: a,
        })),
        { placeHolder: `Select verified backup artifact from ${sourceSite}` },
    );
    if (!pickedArt) {
        return;
    }
    const targetSite =
        picked.action === 'clone'
            ? await vscode.window.showQuickPick(
                  ctx.getAvailableSites().filter((s) => s !== sourceSite),
                  { placeHolder: 'Select distinct disposable target site for clone' },
              )
            : activeSite;
    if (!targetSite) {
        return;
    }
    const typedTarget = await vscode.window.showInputBox({
        title: `Confirm ${picked.action === 'clone' ? 'Clone' : 'Restore'} Overwrite`,
        prompt: `Type exact target site name "${targetSite}" to overwrite its database${pickedArt.artifact.hasFiles ? ' and files' : ''}`,
    });
    if (typedTarget !== targetSite) {
        void vscode.window.showInformationMessage(
            `${picked.action === 'clone' ? 'Clone' : 'Restore'} cancelled (target site name did not match).`,
        );
        return;
    }
    const res = await ctx.workflows.restoreBackup({
        sourceSite,
        dbPath: pickedArt.artifact.dbPath,
        targetSite,
        typedConfirmation: typedTarget,
        mode: picked.action,
    });
    if (res.status === 'invalid') {
        void vscode.window.showErrorMessage(res.message);
    }
}

export async function runManageAppsQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    const benchRoot = ctx.getBenchRoot();
    if (!benchRoot) {
        void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
        return;
    }
    const site = ctx.getActiveSite();
    const inv = inspectBenchAppInventory(benchRoot, site);
    const gitByRepo = new Map<string, { branch?: string; dirtyLabel: string }>();
    if (vscode.workspace.isTrusted) {
        await Promise.all(
            inv.repoApps.map(async (repo) => {
                if (!repo.hasGitDir) {
                    return;
                }
                const gs = await inspectRepoGitStatus(repo.path);
                gitByRepo.set(repo.name, {
                    branch: gs.branch ?? repo.gitBranch,
                    dirtyLabel: gs.known ? (gs.isDirty ? 'dirty' : 'clean') : 'unknown',
                });
            }),
        );
    }
    const picked = await vscode.window.showQuickPick(
        [
            { label: '$(add) New App Wizard (bench new-app)', action: 'new' as const },
            { label: '$(cloud-download) Fetch App (bench get-app)', action: 'get' as const },
            { label: '$(extensions) Install App on Active Site', action: 'install' as const },
            { label: '$(trash) Uninstall App from Active Site', action: 'uninstall' as const },
            { label: '$(repo) Inspect Local App Repositories (Git Branch & Status)', action: 'inspect' as const },
        ],
        { placeHolder: `Bench Apps (${inv.repoApps.length} local repos · Site: ${site ?? 'None'})` },
    );
    if (!picked) {
        return;
    }
    if (picked.action === 'inspect') {
        const items = inv.repoApps.map((repo) => {
            const g = gitByRepo.get(repo.name);
            const installed = inv.siteInstalledKnown
                ? inv.siteInstalledApps.includes(repo.name)
                    ? 'Installed on active site'
                    : 'Not installed on active site'
                : 'Site install status unknown';
            return {
                label: `$(repo) ${repo.name}`,
                description: g?.branch ? `${g.branch} (${g.dirtyLabel})` : (repo.gitBranch ?? 'no git'),
                detail: `${installed} · ${repo.path}`,
                repoPath: repo.path,
            };
        });
        const chosen = await vscode.window.showQuickPick(items, {
            title: 'Frappe Bench Local App Repositories',
            placeHolder: 'Select an app to reveal its folder',
        });
        if (chosen) {
            await vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(chosen.repoPath));
        }
        return;
    }
    if (picked.action === 'new') {
        let meta: NewAppWizardMetadata = {
            appName: '',
            appTitle: '',
            appDescription: '',
            publisher: '',
            email: '',
            license: 'MIT',
        };
        let targetPath = '';
        while (true) {
            const appName = await vscode.window.showInputBox({
                title: 'New App Wizard (1/6) - App Identifier',
                prompt: 'Enter new app identifier (lowercase snake_case)',
                value: meta.appName,
                validateInput: (val) => {
                    const res = validateNewAppName(benchRoot, val);
                    return res.ok ? undefined : res.reason;
                },
            });
            if (!appName) {
                return;
            }
            const nameCheck = validateNewAppName(benchRoot, appName);
            if (!nameCheck.ok || !nameCheck.canonicalAppPath) {
                void vscode.window.showWarningMessage(nameCheck.reason ?? 'Invalid app name.');
                return;
            }
            targetPath = nameCheck.canonicalAppPath;
            const defaultTitle = appName
                .split('_')
                .map((s) => (s ? s[0].toUpperCase() + s.slice(1) : ''))
                .join(' ');
            const appTitle = await vscode.window.showInputBox({
                title: 'New App Wizard (2/6) - App Title',
                prompt: 'Human-readable app title',
                value: meta.appTitle || defaultTitle,
            });
            if (appTitle === undefined) {
                return;
            }
            const appDescription = await vscode.window.showInputBox({
                title: 'New App Wizard (3/6) - Description',
                prompt: 'Short description of the app',
                value: meta.appDescription || `${appTitle || defaultTitle} Frappe application`,
            });
            if (appDescription === undefined) {
                return;
            }
            const publisher = await vscode.window.showInputBox({
                title: 'New App Wizard (4/6) - Publisher',
                prompt: 'Publisher or organization name',
                value: meta.publisher || 'Frappe Developer',
            });
            if (publisher === undefined) {
                return;
            }
            const email = await vscode.window.showInputBox({
                title: 'New App Wizard (5/6) - Publisher Email',
                prompt: 'Contact email address',
                value: meta.email || 'developer@example.com',
            });
            if (email === undefined) {
                return;
            }
            const license = await vscode.window.showQuickPick(
                ['MIT', 'GPL-3.0', 'AGPL-3.0', 'Apache-2.0', 'Proprietary'],
                { title: 'New App Wizard (6/6) - License', placeHolder: meta.license },
            );
            if (!license) {
                return;
            }
            meta = {
                appName: appName.trim(),
                appTitle: appTitle.trim() || defaultTitle,
                appDescription: appDescription.trim() || `${defaultTitle} Frappe application`,
                publisher: publisher.trim() || 'Frappe Developer',
                email: email.trim() || 'developer@example.com',
                license,
            };
            const summary = formatNewAppSummary(meta, targetPath);
            const previewPick = await vscode.window.showQuickPick(
                [
                    {
                        label: '$(check) Proceed & Create App',
                        description: `bench new-app ${meta.appName}`,
                        detail: summary.replace(/\n/g, ' · '),
                        choice: 'proceed' as const,
                    },
                    {
                        label: '$(edit) Back / Edit Metadata',
                        description: 'Revise app details before creating',
                        choice: 'edit' as const,
                    },
                    {
                        label: '$(close) Cancel',
                        description: 'Abort without creating files',
                        choice: 'cancel' as const,
                    },
                ],
                { title: `New App Wizard - Preview "${meta.appName}"` },
            );
            if (!previewPick || previewPick.choice === 'cancel') {
                return;
            }
            if (previewPick.choice === 'proceed') {
                break;
            }
        }
        const res = await ctx.workflows.newApp(meta);
        if (res.status === 'succeeded' && res.data?.targetPath) {
            const actions = [...(site ? [`Install on ${site}`] : []), 'Reveal App Folder', 'Done'];
            const next = await vscode.window.showInformationMessage(res.message, ...actions);
            if (next === `Install on ${site}` && site) {
                await ctx.workflows.installApp({ site, app: meta.appName });
            } else if (next === 'Reveal App Folder') {
                await vscode.commands.executeCommand('revealFileInOS', vscode.Uri.file(res.data.targetPath));
            }
        }
        return;
    }
    if (picked.action === 'get') {
        const repoUrl = await vscode.window.showInputBox({
            prompt: 'Enter Git repository URL or app slug for bench get-app',
        });
        if (!repoUrl?.trim()) {
            return;
        }
        const branch = await vscode.window.showInputBox({
            prompt: 'Optional branch name (leave empty for default)',
            validateInput: (val) => {
                const res = validateGitBranch(val);
                return res.ok ? undefined : res.reason;
            },
        });
        if (branch === undefined) {
            return;
        }
        const res = await ctx.workflows.getApp({ repoUrl, branch });
        if (res.status === 'invalid') {
            void vscode.window.showErrorMessage(res.message);
        }
        return;
    }
    if (!site) {
        void vscode.window.showWarningMessage('Select an active Frappe site first.');
        return;
    }
    if (picked.action === 'install') {
        const appPick = await vscode.window.showQuickPick(
            inv.repoApps.map((a) => {
                const g = gitByRepo.get(a.name);
                return {
                    label: a.name,
                    description: g?.branch ? `${g.branch} (${g.dirtyLabel})` : a.gitBranch,
                };
            }),
            { placeHolder: `Select app to install on ${site}` },
        );
        if (!appPick) {
            return;
        }
        await ctx.workflows.installApp({ site, app: appPick.label });
        return;
    }
    const uninstallCandidates = inv.siteInstalledKnown
        ? inv.siteInstalledApps.filter((a) => a !== 'frappe')
        : inv.repoApps.map((a) => a.name).filter((a) => a !== 'frappe');
    const app = await vscode.window.showQuickPick(uninstallCandidates, {
        placeHolder: `Select app to UNINSTALL from ${site}`,
    });
    if (!app) {
        return;
    }
    await ctx.workflows.uninstallApp({ site, app });
}

export async function runBenchMaintenanceQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    const benchRoot = ctx.getBenchRoot();
    if (!benchRoot) {
        void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
        return;
    }
    const site = ctx.getActiveSite();
    const picked = await vscode.window.showQuickPick(
        [
            { label: '$(clear-all) Clear Cache (Tier 1)', recipeKind: 'clear-cache' as const },
            { label: '$(globe) Clear Website Cache (Tier 1)', recipeKind: 'clear-website-cache' as const },
            { label: '$(tools) Build Assets (Tier 1)', recipeKind: 'build' as const },
            { label: '$(eye) Watch Assets (Tier 1)', recipeKind: 'watch' as const },
            { label: '$(database) Migrate Active Site (Tier 2)', recipeKind: 'migrate' as const },
            { label: '$(sync) Reload Doc (reload-doc · Tier 2)', recipeKind: 'reload-doc' as const },
            { label: '$(export) Export Fixtures (Tier 2)', recipeKind: 'export-fixtures' as const },
        ],
        { placeHolder: `Bench Maintenance Recipes (Active Site: ${site ?? 'None'})` },
    );
    if (!picked) {
        return;
    }
    if (picked.recipeKind === 'build') {
        await runBenchBuildQuickPick(ctx);
        return;
    }
    if (picked.recipeKind === 'watch') {
        await ctx.workflows.startWatch();
        return;
    }
    if (!site) {
        void vscode.window.showWarningMessage('Select an active Frappe site first.');
        return;
    }
    if (picked.recipeKind === 'reload-doc') {
        const appNames = ctx.getBenchAppNames();
        const app =
            appNames.length > 0
                ? await vscode.window.showQuickPick([...appNames], { placeHolder: 'Select app for reload-doc' })
                : await vscode.window.showInputBox({ prompt: 'App name (e.g. erpnext)' });
        if (!app) {
            return;
        }
        const moduleName = await vscode.window.showInputBox({
            prompt: 'Module slug (e.g. accounts)',
            value: 'core',
        });
        if (!moduleName?.trim()) {
            return;
        }
        const doctypeName = await vscode.window.showInputBox({
            prompt: 'DocType slug (e.g. sales_invoice)',
        });
        if (!doctypeName?.trim()) {
            return;
        }
        await ctx.workflows.reloadDoc({ site, app, module: moduleName, doctype: doctypeName });
        return;
    }
    if (picked.recipeKind === 'export-fixtures') {
        const appNames = ctx.getBenchAppNames();
        const app =
            appNames.length > 0
                ? await vscode.window.showQuickPick(['All Apps', ...appNames], {
                      placeHolder: 'Select app owner for export-fixtures',
                  })
                : 'All Apps';
        if (!app) {
            return;
        }
        await ctx.workflows.exportFixtures({ site, app: app === 'All Apps' ? undefined : app });
        return;
    }
    await ctx.workflows.runRecipe({ recipe: picked.recipeKind, site });
}

export async function runBenchBuildQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    if (!ctx.getBenchRoot()) {
        void vscode.window.showWarningMessage('Open a Frappe bench workspace first.');
        return;
    }
    const appNames = ctx.getBenchAppNames();
    const pickedApp =
        appNames.length > 0
            ? await vscode.window.showQuickPick(['All Apps', ...appNames], {
                  placeHolder: 'Select app to build assets for',
              })
            : 'All Apps';
    if (!pickedApp) {
        return;
    }
    await ctx.workflows.runRecipe({
        recipe: 'build',
        app: pickedApp === 'All Apps' ? undefined : pickedApp,
    });
}

export async function runBenchConsoleQuickPick(ctx: BenchQuickPickContext): Promise<void> {
    const benchRoot = ctx.getBenchRoot();
    const site = ctx.getActiveSite();
    if (!benchRoot || !site) {
        void vscode.window.showWarningMessage('Select an active Frappe site first.');
        return;
    }
    if (!vscode.workspace.isTrusted) {
        void vscode.window.showWarningMessage('Interactive console is disabled in untrusted workspaces.');
        return;
    }
    const modes = inspectSiteEffectiveModes(benchRoot, site);
    const consoleChoice = await vscode.window.showQuickPick(
        [
            { label: '$(terminal) Python Console (bench console)', consoleKind: 'python' as const },
            { label: `$(database) Database Console (${modes.dbType ?? 'mariadb'})`, consoleKind: 'db' as const },
        ],
        { placeHolder: `Open site-bound interactive console for ${site}` },
    );
    if (!consoleChoice) {
        return;
    }
    await ctx.workflows.openConsole({ site, consoleKind: consoleChoice.consoleKind });
}
