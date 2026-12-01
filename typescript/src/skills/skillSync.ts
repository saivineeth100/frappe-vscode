import * as crypto from 'crypto';
import * as fs from 'fs-extra';
import * as path from 'path';
import * as vscode from 'vscode';

export type SkillSyncTarget = 'agents' | 'github' | 'cursor';

export interface SkillAppVersion {
    name: string;
    version?: string | null;
}

export interface ParsedSkillDoc {
    name: string;
    description: string;
    applyTo?: string;
    body: string;
}

const MANAGED_HEADER_RE = /^<!--\s*frappe-vscode-managed:\s*([^>]+?)\s*-->\r?\n?/;
const SHA_RE = /\bsha256=([a-f0-9]{64})\b/;

export function parseFrontmatter(raw: string, fallbackName: string): ParsedSkillDoc {
    const match = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
    if (!match) {
        return { name: fallbackName, description: '', body: raw.trim() };
    }
    const yamlBlock = match[1];
    const body = match[2].trim();
    const fields: Record<string, string> = {};
    for (const line of yamlBlock.split(/\r?\n/)) {
        const sep = line.indexOf(':');
        if (sep <= 0) {
            continue;
        }
        const key = line.slice(0, sep).trim();
        let val = line.slice(sep + 1).trim();
        if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
            val = val.slice(1, -1);
        }
        fields[key] = val;
    }
    return {
        name: fields.name || fallbackName,
        description: fields.description || '',
        applyTo: fields.applyTo,
        body,
    };
}

export function computeManagedChecksum(contentWithoutMarker: string): string {
    return crypto.createHash('sha256').update(contentWithoutMarker.replace(/\r\n/g, '\n'), 'utf8').digest('hex');
}

export function formatBenchBanner(apps: readonly SkillAppVersion[]): string {
    if (!apps.length) {
        return 'unknown';
    }
    return apps
        .slice(0, 5)
        .map((a) => `${a.name}:${a.version || 'dev'}`)
        .join(',');
}

export function formatForTarget(
    target: SkillSyncTarget,
    doc: ParsedSkillDoc,
    isWorkspaceInstruction: boolean,
    extVersion: string,
    apps: readonly SkillAppVersion[],
): { relPath: string; content: string } {
    const benchSummary = formatBenchBanner(apps);
    const versionNote = `> Target Bench: \`${benchSummary}\` (synced by \`frappe-vscode\` v${extVersion})`;
    const bodyWithNote = `${versionNote}\n\n${doc.body}\n`;

    let coreContent: string;
    let relPath: string;

    if (target === 'agents') {
        if (isWorkspaceInstruction) {
            relPath = path.join('.agents', 'skills', 'frappe-workspace', 'SKILL.md');
            coreContent =
                `---\nname: frappe-workspace\ndescription: ${doc.description}\n---\n\n` + bodyWithNote;
        } else {
            relPath = path.join('.agents', 'skills', doc.name, 'SKILL.md');
            coreContent =
                `---\nname: ${doc.name}\ndescription: ${doc.description}\n---\n\n` + bodyWithNote;
        }
    } else if (target === 'github') {
        const slug = isWorkspaceInstruction ? 'frappe-workspace' : doc.name;
        const applyTo = doc.applyTo || '**/*.{py,js,json}';
        relPath = path.join('.github', 'instructions', `${slug}.instructions.md`);
        coreContent =
            `---\nname: ${doc.name}\ndescription: ${doc.description}\napplyTo: "${applyTo}"\n---\n\n` + bodyWithNote;
    } else {
        const slug = isWorkspaceInstruction ? 'frappe-workspace' : doc.name;
        const alwaysApply = isWorkspaceInstruction ? 'true' : 'false';
        const globs = doc.applyTo || '**/*.{py,js,json}';
        relPath = path.join('.cursor', 'rules', `${slug}.mdc`);
        coreContent =
            `---\ndescription: ${doc.description}\nglobs: "${globs}"\nalwaysApply: ${alwaysApply}\n---\n\n` +
            bodyWithNote;
    }

    const sha = computeManagedChecksum(coreContent);
    const marker = `<!-- frappe-vscode-managed: ext=${extVersion} bench=${benchSummary} sha256=${sha} -->`;
    return {
        relPath,
        content: `${marker}\n${coreContent}`,
    };
}

export function classifyExistingManagedFile(existingContent: string): 'unmodified_managed' | 'user_modified' {
    const match = existingContent.match(MANAGED_HEADER_RE);
    if (!match) {
        return 'user_modified';
    }
    const shaMatch = match[1].match(SHA_RE);
    if (!shaMatch) {
        return 'user_modified';
    }
    const bodyWithoutHeader = existingContent.slice(match[0].length);
    const actualSha = computeManagedChecksum(bodyWithoutHeader);
    return actualSha === shaMatch[1] ? 'unmodified_managed' : 'user_modified';
}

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
            { label: '.agents/skills/', description: 'Cross-agent Agent Skills standard', target: 'agents' as const, picked: true },
            { label: '.github/instructions/', description: 'GitHub Copilot workspace instructions', target: 'github' as const },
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
    const syncedTopDirs = new Set<string>();

    for (const targetPick of pickedTargets) {
        for (const item of bundled) {
            const formatted = formatForTarget(targetPick.target, item.doc, item.isRoot, extVersion, options.apps);
            const destPath = path.join(workspaceRoot, formatted.relPath);
            syncedTopDirs.add(formatted.relPath.split(path.sep)[0]);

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
        await maybeUpdateGitExclude(workspaceRoot, Array.from(syncedTopDirs));
    }
}
