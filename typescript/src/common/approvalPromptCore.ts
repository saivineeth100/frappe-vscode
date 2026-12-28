/**
 * Pure core for the reusable VS Code-themed approval QuickPick.
 *
 * Zero VS Code imports so confirmation presentation and selection rules stay
 * deterministic and unit-testable in the fast Node TDD loop.
 */

export const ApprovalItemRole = {
    Separator: 'separator',
    Confirm: 'confirm',
    Cancel: 'cancel',
    Info: 'info',
} as const;
export type ApprovalItemRole = (typeof ApprovalItemRole)[keyof typeof ApprovalItemRole];

export interface ApprovalContextFact {
    readonly label: string;
    readonly value: string;
}

export interface ApprovalPreviewItem {
    readonly label: string;
    readonly description?: string;
    readonly detail?: string;
}

export interface ThemedApprovalOptions {
    readonly title: string;
    readonly confirmLabel: string;
    readonly confirmIcon?: string;
    readonly cancelLabel?: string;
    readonly summary?: string;
    readonly contextFacts?: readonly ApprovalContextFact[];
    readonly commandPreview?: string;
    readonly previewItems?: readonly ApprovalPreviewItem[];
    readonly previewSectionTitle?: string;
    readonly maxPreviewItems?: number;
}

export interface ApprovalQuickPickItemModel {
    readonly role: ApprovalItemRole;
    readonly label: string;
    readonly description?: string;
    readonly detail?: string;
}

export interface ApprovalQuickPickModel {
    readonly title: string;
    readonly placeholder: string;
    readonly items: readonly ApprovalQuickPickItemModel[];
}

export type ApprovalResolution = 'approve' | 'cancel' | 'ignore';

const DEFAULT_MAX_PREVIEW_ITEMS = 10;
const MAX_DETAIL_LENGTH = 260;

function truncateInline(value: string, maxLen = MAX_DETAIL_LENGTH): string {
    const clean = value.replace(/\s+/g, ' ').trim();
    if (clean.length <= maxLen) {
        return clean;
    }
    return `${clean.slice(0, maxLen - 1)}…`;
}

export function buildApprovalQuickPickModel(options: ThemedApprovalOptions): ApprovalQuickPickModel {
    const facts = (options.contextFacts ?? []).filter((f) => f.value.trim().length > 0);
    const contextStrip = facts.map((f) => `${f.label}: ${f.value}`).join(' · ');
    const placeholder = contextStrip
        ? `${contextStrip} — choose an action or press Esc to cancel`
        : 'Review details and choose an action (Esc to cancel)';

    const icon = options.confirmIcon?.trim() || 'check';
    const detailParts: string[] = [];
    if (options.summary?.trim()) {
        detailParts.push(options.summary.trim());
    }
    if (options.commandPreview?.trim()) {
        detailParts.push(`$ ${truncateInline(options.commandPreview)}`);
    }

    const items: ApprovalQuickPickItemModel[] = [
        { role: ApprovalItemRole.Separator, label: 'Action' },
        {
            role: ApprovalItemRole.Confirm,
            label: `$(${icon}) ${options.confirmLabel}`,
            ...(contextStrip ? { description: truncateInline(contextStrip, 120) } : {}),
            ...(detailParts.length > 0 ? { detail: detailParts.join(' — ') } : {}),
        },
        {
            role: ApprovalItemRole.Cancel,
            label: `$(close) ${options.cancelLabel ?? 'Cancel'}`,
            description: 'Abort without executing',
        },
    ];

    const previewItems = options.previewItems ?? [];
    if (previewItems.length > 0) {
        const limit = Math.max(1, options.maxPreviewItems ?? DEFAULT_MAX_PREVIEW_ITEMS);
        const sectionTitle = options.previewSectionTitle ?? `Targets (${previewItems.length})`;
        items.push({ role: ApprovalItemRole.Separator, label: sectionTitle });
        for (const entry of previewItems.slice(0, limit)) {
            items.push({
                role: ApprovalItemRole.Info,
                label: `$(beaker) ${entry.label}`,
                ...(entry.description ? { description: entry.description } : {}),
                ...(entry.detail ? { detail: entry.detail } : {}),
            });
        }
        const remaining = previewItems.length - limit;
        if (remaining > 0) {
            items.push({
                role: ApprovalItemRole.Info,
                label: `$(ellipsis) … and ${remaining} more target(s)`,
            });
        }
    }

    return {
        title: options.title,
        placeholder,
        items,
    };
}

export function resolveApprovalSelection(
    selected: { readonly role: ApprovalItemRole } | undefined,
): ApprovalResolution {
    if (!selected) {
        return 'cancel';
    }
    switch (selected.role) {
        case ApprovalItemRole.Confirm:
            return 'approve';
        case ApprovalItemRole.Cancel:
            return 'cancel';
        case ApprovalItemRole.Info:
        case ApprovalItemRole.Separator:
            return 'ignore';
    }
}
