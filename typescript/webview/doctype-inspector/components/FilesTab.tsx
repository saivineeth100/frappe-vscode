import React from 'react';
import type {
    InspectorWebviewAction,
    TokenizedFileEntry,
    TokenizedTestEntry,
} from '../../../src/views/doctype_inspector/protocol';
import { EmptyState, PillBadge, PillTone, SectionCard, StatusBadge } from '../../shared/UiPrimitives';

function extTone(ext: string): PillTone {
    switch (ext) {
        case 'PY':
            return PillTone.Accent;
        case 'JS':
            return PillTone.Warning;
        case 'JSON':
            return PillTone.Success;
        default:
            return PillTone.Neutral;
    }
}

export function FilesTab({
    files,
    onAction,
}: {
    files: readonly TokenizedFileEntry[];
    onAction: (action: InspectorWebviewAction) => void;
}) {
    if (files.length === 0) {
        return (
            <EmptyState title="No DocType source files found" detail="Reindex the bench if files were just added." />
        );
    }
    return (
        <SectionCard title="Source Artifacts" count={files.length}>
            <ul className="fb-item-list">
                {files.map((file, idx) => (
                    <li key={`${file.label}-${idx}`} className="fb-item-row">
                        <div className="fb-item-main">
                            <PillBadge tone={extTone(file.extension)}>{file.extension}</PillBadge>
                            <strong>{file.label}</strong>
                            <code className="fb-code-chip">{file.displayPath}</code>
                        </div>
                        {file.openToken ? (
                            <button
                                type="button"
                                className="fb-btn fb-btn-secondary fb-btn-sm"
                                data-open-token={file.openToken}
                                onClick={() => onAction({ type: 'openFile', token: file.openToken! })}
                            >
                                Open File
                            </button>
                        ) : null}
                    </li>
                ))}
            </ul>
        </SectionCard>
    );
}

export function TestsTab({
    doctype,
    tests,
    onAction,
}: {
    doctype: string;
    tests: readonly TokenizedTestEntry[];
    onAction: (action: InspectorWebviewAction) => void;
}) {
    const revealButton = (
        <button
            id="reveal-tests-btn"
            type="button"
            className="fb-btn fb-btn-secondary fb-btn-sm"
            onClick={() => onAction({ type: 'revealTests', doctype })}
        >
            Reveal in Test Explorer
        </button>
    );

    if (tests.length === 0) {
        return (
            <EmptyState
                title="No test modules discovered for this DocType"
                detail="Tests are discovered automatically from test_<doctype>.py modules."
                action={revealButton}
            />
        );
    }

    return (
        <SectionCard title="Discovered Tests" count={tests.length} actions={revealButton}>
            <ul className="fb-item-list">
                {tests.map((testItem, idx) => (
                    <li key={`${testItem.label}-${idx}`} className="fb-item-row">
                        <div className="fb-item-main">
                            <StatusBadge status={testItem.status} />
                            <strong>{testItem.label}</strong>
                            <code className="fb-code-chip">{testItem.displayPath}</code>
                        </div>
                        {testItem.openToken ? (
                            <button
                                type="button"
                                className="fb-btn fb-btn-ghost fb-btn-sm"
                                data-open-token={testItem.openToken}
                                onClick={() => onAction({ type: 'openFile', token: testItem.openToken! })}
                            >
                                Open Test
                            </button>
                        ) : null}
                    </li>
                ))}
            </ul>
        </SectionCard>
    );
}
