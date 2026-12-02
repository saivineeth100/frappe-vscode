import * as crypto from 'crypto';
import * as path from 'path';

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

const LEGACY_TOP_MARKER_RE = /^<!--\s*frappe-vscode-managed:\s*([^>]+?)\s*-->\r?\n?/;
const POST_FRONTMATTER_MARKER_RE = /^(---\r?\n[\s\S]*?\r?\n---)\r?\n<!--\s*frappe-vscode-managed:\s*([^>]+?)\s*-->(\r?\n[\s\S]*)$/;
const SHA_RE = /\bsha256=([a-f0-9]{64})\b/;

function decodeYamlScalar(rawVal: string): string {
    const val = rawVal.trim();
    if (val.startsWith('"') && val.endsWith('"') && val.length >= 2) {
        try {
            const parsed: unknown = JSON.parse(val);
            if (typeof parsed === 'string') {
                return parsed;
            }
        } catch {
            // Fall through to simple outer quote stripping
        }
        return val.slice(1, -1);
    }
    if (val.startsWith("'") && val.endsWith("'") && val.length >= 2) {
        return val.slice(1, -1).replace(/''/g, "'");
    }
    return val;
}

function formatYamlScalar(value: string, alwaysQuote: boolean): string {
    const needsQuote =
        alwaysQuote ||
        value.length === 0 ||
        /[:#"'{}[\],&*!|>%@`\r\n]/.test(value) ||
        /^\s|\s$/.test(value);
    return needsQuote ? JSON.stringify(value) : value;
}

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
        const val = decodeYamlScalar(line.slice(sep + 1));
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

export function getTargetExcludeDir(target: SkillSyncTarget): string {
    if (target === 'agents') {
        return '.agents/skills';
    }
    if (target === 'github') {
        return '.github/instructions';
    }
    return '.cursor/rules';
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

    let frontmatter: string;
    let relPath: string;
    const escapedDesc = formatYamlScalar(doc.description, true);

    if (target === 'agents') {
        if (isWorkspaceInstruction) {
            relPath = path.join('.agents', 'skills', 'frappe-workspace', 'SKILL.md');
            frontmatter = `---\nname: frappe-workspace\ndescription: ${escapedDesc}\n---`;
        } else {
            relPath = path.join('.agents', 'skills', doc.name, 'SKILL.md');
            frontmatter = `---\nname: ${formatYamlScalar(doc.name, false)}\ndescription: ${escapedDesc}\n---`;
        }
    } else if (target === 'github') {
        const slug = isWorkspaceInstruction ? 'frappe-workspace' : doc.name;
        const applyTo = doc.applyTo || '**/*.{py,js,json}';
        relPath = path.join('.github', 'instructions', `${slug}.instructions.md`);
        frontmatter = `---\nname: ${formatYamlScalar(doc.name, false)}\ndescription: ${escapedDesc}\napplyTo: ${formatYamlScalar(applyTo, true)}\n---`;
    } else {
        const slug = isWorkspaceInstruction ? 'frappe-workspace' : doc.name;
        const alwaysApply = isWorkspaceInstruction ? 'true' : 'false';
        const globs = doc.applyTo || '**/*.{py,js,json}';
        relPath = path.join('.cursor', 'rules', `${slug}.mdc`);
        frontmatter = `---\ndescription: ${escapedDesc}\nglobs: ${formatYamlScalar(globs, true)}\nalwaysApply: ${alwaysApply}\n---`;
    }

    const coreContent = `${frontmatter}\n\n${bodyWithNote}`;
    const sha = computeManagedChecksum(coreContent);
    const marker = `<!-- frappe-vscode-managed: ext=${extVersion} bench=${benchSummary} sha256=${sha} -->`;
    return {
        relPath,
        content: `${frontmatter}\n${marker}\n\n${bodyWithNote}`,
    };
}

export function classifyExistingManagedFile(existingContent: string): 'unmodified_managed' | 'user_modified' {
    const postMatch = existingContent.match(POST_FRONTMATTER_MARKER_RE);
    if (postMatch) {
        const shaMatch = postMatch[2].match(SHA_RE);
        if (!shaMatch) {
            return 'user_modified';
        }
        const contentWithoutMarker = `${postMatch[1]}${postMatch[3]}`;
        const actualSha = computeManagedChecksum(contentWithoutMarker);
        return actualSha === shaMatch[1] ? 'unmodified_managed' : 'user_modified';
    }

    const topMatch = existingContent.match(LEGACY_TOP_MARKER_RE);
    if (topMatch) {
        const shaMatch = topMatch[1].match(SHA_RE);
        if (!shaMatch) {
            return 'user_modified';
        }
        const bodyWithoutHeader = existingContent.slice(topMatch[0].length);
        const actualSha = computeManagedChecksum(bodyWithoutHeader);
        return actualSha === shaMatch[1] ? 'unmodified_managed' : 'user_modified';
    }

    return 'user_modified';
}
