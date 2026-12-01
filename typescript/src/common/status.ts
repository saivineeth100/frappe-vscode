// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT License.

import { Disposable, l10n, LanguageStatusItem, LanguageStatusSeverity } from 'vscode';
import { traceError } from './logging';
import { getDocumentSelector } from './utilities';
import { createLanguageStatusItem } from './vscodeapi';

let _status: LanguageStatusItem | undefined;
export function registerLanguageStatusItem(id: string, name: string, command: string): Disposable {
    _status?.dispose();

    const status = createLanguageStatusItem(id, getDocumentSelector());
    _status = status;
    try {
        status.name = name;
        status.text = name;
        status.command = { title: l10n.t('Open logs'), command };
    } catch (error) {
        if (_status === status) {
            _status = undefined;
        }
        try {
            status.dispose();
        } catch (cleanupError) {
            traceError('Language status cleanup failed', cleanupError);
        }
        throw error;
    }

    return {
        dispose: () => {
            status.dispose();
            if (_status === status) {
                _status = undefined;
            }
        },
    };
}

export function updateStatus(
    status: string | undefined,
    severity: LanguageStatusSeverity,
    busy?: boolean,
    detail?: string,
): void {
    if (_status) {
        _status.text = status && status.length > 0 ? `${_status.name}: ${status}` : `${_status.name}`;
        _status.severity = severity;
        _status.busy = busy ?? false;
        _status.detail = detail;
    }
}
