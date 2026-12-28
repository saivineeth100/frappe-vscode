import * as vscode from 'vscode';
import {
    ApprovalItemRole,
    buildApprovalQuickPickModel,
    resolveApprovalSelection,
    ThemedApprovalOptions,
} from './approvalPromptCore';

export type { ApprovalContextFact, ApprovalPreviewItem, ThemedApprovalOptions } from './approvalPromptCore';

interface ThemedApprovalQuickPickItem extends vscode.QuickPickItem {
    readonly role: ApprovalItemRole;
}

/**
 * Show a reusable VS Code-themed approval popup using QuickPick instead of
 * native OS modal dialogs. Respects the user's active VS Code color theme,
 * supports keyboard confirmation/escape, and closes cleanly on cancellation.
 */
export function requestThemedApproval(
    options: ThemedApprovalOptions,
    cancellation?: vscode.CancellationToken,
): Promise<boolean> {
    if (cancellation?.isCancellationRequested) {
        return Promise.resolve(false);
    }

    const model = buildApprovalQuickPickModel(options);
    const qp = vscode.window.createQuickPick<ThemedApprovalQuickPickItem>();
    qp.title = model.title;
    qp.placeholder = model.placeholder;
    qp.canSelectMany = false;
    qp.matchOnDescription = false;
    qp.matchOnDetail = false;
    qp.ignoreFocusOut = false;

    const mappedItems: ThemedApprovalQuickPickItem[] = model.items.map((item) => ({
        role: item.role,
        label: item.label,
        description: item.description,
        detail: item.detail,
        kind: item.role === ApprovalItemRole.Separator ? vscode.QuickPickItemKind.Separator : undefined,
        alwaysShow: true,
    }));
    qp.items = mappedItems;

    const confirmItem = mappedItems.find((item) => item.role === ApprovalItemRole.Confirm);
    if (confirmItem) {
        qp.activeItems = [confirmItem];
    }

    return new Promise<boolean>((resolve) => {
        let settled = false;
        const disposables: vscode.Disposable[] = [];

        const finish = (approved: boolean) => {
            if (settled) {
                return;
            }
            settled = true;
            for (const d of disposables) {
                d.dispose();
            }
            qp.hide();
            qp.dispose();
            resolve(approved);
        };

        disposables.push(
            qp.onDidAccept(() => {
                const chosen = qp.selectedItems[0];
                const resolution = resolveApprovalSelection(chosen);
                switch (resolution) {
                    case 'approve':
                        finish(true);
                        return;
                    case 'cancel':
                        finish(false);
                        return;
                    case 'ignore':
                        // Keep popup open if user clicked a read-only preview row.
                        if (confirmItem) {
                            qp.activeItems = [confirmItem];
                        }
                        return;
                }
            }),
            qp.onDidHide(() => finish(false)),
        );

        if (cancellation) {
            disposables.push(cancellation.onCancellationRequested(() => finish(false)));
        }

        qp.show();
    });
}
