import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';
import {
    ParsedSkillDoc,
    SkillAppVersion,
    SkillSyncTarget,
    classifyExistingManagedFile,
    computeManagedChecksum,
    formatBenchBanner,
    formatForTarget,
    getTargetExcludeDir,
    parseFrontmatter,
} from './skillSyncCore';

export {
    ParsedSkillDoc,
    SkillAppVersion,
    SkillSyncTarget,
    classifyExistingManagedFile,
    computeManagedChecksum,
    formatBenchBanner,
    formatForTarget,
    getTargetExcludeDir,
    parseFrontmatter,
};

async function readBundledSkills(extensionRootDir: string): Promise<Array<{ doc: ParsedSkillDoc; isRoot: boolean }>> {
    const skillsDir = path.join(extensionRootDir, 'skills');
    const items: Array<{ doc: ParsedSkillDoc; isRoot: boolean }> = [];
    if (!(await fs.pathExists(skillsDir))) {
        return items;
    }

    const rootInstr = path.join(skillsDir, 'frappe-workspace.instructions.md');
    if (await fs.pathExists(rootInstr)) {
        const raw = await fs.readFile(rootInstr, 'utf8');
        items.push({ doc: parseFrontmatter(raw, 'frappe-workspace'), isRoot: true });
    }

    const entries = await fs.readdir(skillsDir, { withFileTypes: true });
    for (const entry of entries) {
        if (!entry.isDirectory()) {
            continue;
        }
        const skillMd = path.join(skillsDir, entry.name, 'SKILL.md');
        if (await fs.pathExists(skillMd)) {
            const raw = await fs.readFile(skillMd, 'utf8');
            items.push({ doc: parseFrontmatter(raw, entry.name), isRoot: false });
        }
    }
    return items;
}

async function maybeUpdateGitExclude(workspaceRoot: string, syncedDirs: string[]): Promise<void> {
    const excludeFile = path.join(workspaceRoot, '.git', 'info', 'exclude');
    if (!(await fs.pathExists(excludeFile))) {
        return;
    }
    const answer = await vscode.window.showInformationMessage(
        `Synced Frappe AI skills (${syncedDirs.join(', ')}). Keep them git-ignored locally or track them for your team?`,
        'Add to .git/info/exclude',
        'Keep Tracked',
    );
    if (answer !== 'Add to .git/info/exclude') {
        return;
    }
    const existing = await fs.readFile(excludeFile, 'utf8');
    const existingLines = new Set(existing.split(/\r?\n/).map((l) => l.trim()));
    const additions = syncedDirs.map((d) => `${d.replace(/\\/g, '/')}/`).filter((entry) => !existingLines.has(entry));
    if (additions.length > 0) {
        const suffix = existing.endsWith('\n') || existing.length === 0 ? '' : '\n';
        await fs.appendFile(excludeFile, `${suffix}${additions.join('\n')}\n`, 'utf8');
    }
}

export async function syncSkillsToWorkspace(options: {
    extensionRootDir: string;
    apps: readonly SkillAppVersion[];
}): Promise<void> {
    const workspaceRoot = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
    if (!workspaceRoot) {
        vscode.window.showWarningMessage('Open a workspace folder before syncing Frappe AI skills.');
        return;
    }

    const pkgPath = path.join(options.extensionRootDir, 'package.json');
    let extVersion = '0.0.0-dev';
    try {
        const pkg = await fs.readJson(pkgPath);
        if (pkg && typeof pkg.version === 'string') {
            extVersion = pkg.version;
        }
    } catch {
        // Fallback already set
    }

    const pickedTargets = await vscode.window.showQuickPick(
        [
            {
                label: '.agents/skills/',
                description: 'Cross-agent Agent Skills standard',
                target: 'agents' as const,
                picked: true,
            },
            {
                label: '.github/instructions/',
                description: 'GitHub Copilot workspace instructions',
                target: 'github' as const,
            },
            { label: '.cursor/rules/', description: 'Cursor .mdc rules', target: 'cursor' as const },
        ],
        {
            canPickMany: true,
            placeHolder: 'Select AI agent skill target directories to sync into workspace',
        },
    );
    if (!pickedTargets || pickedTargets.length === 0) {
        return;
    }

    const bundled = await readBundledSkills(options.extensionRootDir);
    if (bundled.length === 0) {
        vscode.window.showErrorMessage('No bundled Frappe skills found in extension package.');
        return;
    }

    let policy: 'ask' | 'overwrite_all' | 'skip_all' = 'ask';
    let written = 0;
    let skipped = 0;
    const syncedTargetDirs = new Set<string>();

    for (const targetPick of pickedTargets) {
        for (const item of bundled) {
            const formatted = formatForTarget(targetPick.target, item.doc, item.isRoot, extVersion, options.apps);
            const destPath = path.join(workspaceRoot, formatted.relPath);
            syncedTargetDirs.add(getTargetExcludeDir(targetPick.target));

            if (await fs.pathExists(destPath)) {
                const existing = await fs.readFile(destPath, 'utf8');
                const status = classifyExistingManagedFile(existing);
                if (status === 'user_modified') {
                    if (policy === 'skip_all') {
                        skipped += 1;
                        continue;
                    }
                    if (policy === 'ask') {
                        const choice = await vscode.window.showWarningMessage(
                            `File "${formatted.relPath}" was modified or authored manually. Overwrite with frappe-vscode v${extVersion}?`,
                            'Overwrite',
                            'Skip',
                            'Overwrite All',
                            'Skip All',
                        );
                        if (!choice || choice === 'Skip') {
                            skipped += 1;
                            continue;
                        }
                        if (choice === 'Skip All') {
                            policy = 'skip_all';
                            skipped += 1;
                            continue;
                        }
                        if (choice === 'Overwrite All') {
                            policy = 'overwrite_all';
                        }
                    }
                }
            }

            await fs.ensureDir(path.dirname(destPath));
            await fs.writeFile(destPath, formatted.content, 'utf8');
            written += 1;
        }
    }

    vscode.window.showInformationMessage(
        `Frappe AI skills sync complete: ${written} file(s) written, ${skipped} skipped.`,
    );
    if (written > 0) {
        await maybeUpdateGitExclude(workspaceRoot, Array.from(syncedTargetDirs));
    }
}
