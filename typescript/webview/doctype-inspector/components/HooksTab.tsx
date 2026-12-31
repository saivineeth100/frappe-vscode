import React from 'react';
import type {
    InspectorWebviewAction,
    TokenizedDocTypeInspectorPayload,
    TokenizedHookEntry,
} from '../../../src/views/doctype_inspector/protocol';
import { PillBadge, PillTone, SectionCard } from '../../shared/UiPrimitives';

function HookSection({
    title,
    entries,
    emptyText,
    onAction,
}: {
    title: string;
    entries: readonly TokenizedHookEntry[];
    emptyText: string;
    onAction: (action: InspectorWebviewAction) => void;
}) {
    return (
        <SectionCard title={title} count={entries.length}>
            {entries.length === 0 ? (
                <div className="fb-muted">{emptyText}</div>
            ) : (
                <ul className="fb-item-list">
                    {entries.map((entry, idx) => (
                        <li key={`${entry.app}-${entry.event}-${entry.target}-${idx}`} className="fb-item-row">
                            <div className="fb-item-main">
                                {entry.app ? <PillBadge tone={PillTone.Accent}>{entry.app}</PillBadge> : null}
                                {entry.event ? <PillBadge tone={PillTone.Warning}>{entry.event}</PillBadge> : null}
                                <code className="fb-code-chip">{entry.target}</code>
                                {entry.line ? <span className="fb-muted">L{entry.line}</span> : null}
                            </div>
                            {entry.openToken ? (
                                <button
                                    type="button"
                                    className="fb-btn fb-btn-ghost fb-btn-sm"
                                    data-open-token={entry.openToken}
                                    onClick={() => onAction({ type: 'openFile', token: entry.openToken! })}
                                >
                                    Open
                                </button>
                            ) : null}
                        </li>
                    ))}
                </ul>
            )}
        </SectionCard>
    );
}

export function HooksTab({
    hooks,
    onAction,
}: {
    hooks: TokenizedDocTypeInspectorPayload['tabs']['hooks'];
    onAction: (action: InspectorWebviewAction) => void;
}) {
    return (
        <div className="fb-stack">
            {hooks.hasAmbiguousChain ? (
                <div className="fb-banner fb-banner-warning" role="alert">
                    <span>
                        Multiple class overrides or opaque dynamic hooks were detected; the runtime execution chain may
                        be ambiguous.
                    </span>
                </div>
            ) : null}

            <div className="fb-two-col">
                <HookSection
                    title="doc_events"
                    entries={hooks.docEvents}
                    emptyText="No doc_events registered."
                    onAction={onAction}
                />
                <HookSection
                    title="override_doctype_class"
                    entries={hooks.overrideDocTypeClass}
                    emptyText="No class overrides registered."
                    onAction={onAction}
                />
                <HookSection
                    title="extend_doctype_class / Inheritance"
                    entries={hooks.extendDocTypeClass}
                    emptyText="No extend_doctype_class extensions registered."
                    onAction={onAction}
                />
                <HookSection
                    title="Workflows"
                    entries={hooks.workflow}
                    emptyText="No static workflows indexed."
                    onAction={onAction}
                />
                <HookSection
                    title="Client Scripts"
                    entries={hooks.clientScripts}
                    emptyText="No client script hooks registered."
                    onAction={onAction}
                />
                <HookSection
                    title="Permission Hooks"
                    entries={hooks.permissionHooks}
                    emptyText="No permission hooks registered."
                    onAction={onAction}
                />
            </div>
        </div>
    );
}
