import React from 'react';
import type { FormResultPayload } from '../../src/views/bench_dashboard/protocol';
import type { DashboardObservedMode } from '../../src/views/bench_dashboard/state';

export const PillTone = {
    Neutral: 'neutral',
    Accent: 'accent',
    Success: 'success',
    Warning: 'warning',
    Danger: 'danger',
} as const;
export type PillTone = (typeof PillTone)[keyof typeof PillTone];

export function formatBytes(bytes: number): string {
    if (!Number.isFinite(bytes) || bytes < 0) {
        return '-';
    }
    if (bytes < 1024) {
        return `${bytes} B`;
    }
    const kb = bytes / 1024;
    if (kb < 1024) {
        return `${kb.toFixed(1)} KB`;
    }
    const mb = kb / 1024;
    if (mb < 1024) {
        return `${mb.toFixed(1)} MB`;
    }
    return `${(mb / 1024).toFixed(2)} GB`;
}

export function formatDuration(ms?: number): string {
    if (ms === undefined) {
        return '';
    }
    if (ms < 1000) {
        return `${ms}ms`;
    }
    return `${(ms / 1000).toFixed(1)}s`;
}

export function StatusBadge({ status, label }: { status: string; label?: string }) {
    const normalized = status.toLowerCase();
    let variant: 'healthy' | 'unhealthy' | 'running' | 'warning' | 'neutral' = 'neutral';
    switch (normalized) {
        case 'healthy':
        case 'succeeded':
        case 'active':
        case 'on':
        case 'passed':
        case 'incoming':
            variant = 'healthy';
            break;
        case 'unhealthy':
        case 'denied':
        case 'failed':
        case 'error':
        case 'removed':
            variant = 'unhealthy';
            break;
        case 'running':
        case 'outgoing':
        case 'added':
        case 'live_only':
            variant = 'running';
            break;
        case 'busy':
        case 'dirty':
        case 'warning':
        case 'changed':
        case 'modified':
        case 'workspace_only':
        case 'source_only':
            variant = 'warning';
            break;
        default:
            variant = 'neutral';
            break;
    }
    return <span className={`fb-badge fb-badge-${variant}`}>{label ?? status}</span>;
}

export function PillBadge({
    tone = PillTone.Neutral,
    children,
    title,
}: {
    tone?: PillTone;
    children: React.ReactNode;
    title?: string;
}) {
    const cls =
        tone === PillTone.Accent
            ? 'fb-pill fb-pill-accent'
            : tone === PillTone.Success
              ? 'fb-pill fb-pill-success'
              : tone === PillTone.Warning
                ? 'fb-pill fb-pill-warning'
                : tone === PillTone.Danger
                  ? 'fb-pill fb-pill-danger'
                  : 'fb-pill';
    return (
        <span className={cls} title={title}>
            {children}
        </span>
    );
}

export function TierMarker({ tier }: { tier: 1 | 2 }) {
    if (tier === 1) {
        return null;
    }
    return (
        <span className="fb-tier-tag" title="Tier 2 operation - prompts for confirmation before running">
            confirms
        </span>
    );
}

export function ModeSwitchRow({
    label,
    mode,
    onToggle,
    disabled,
}: {
    label: string;
    mode: DashboardObservedMode;
    onToggle: (nextValue: boolean) => void;
    disabled?: boolean;
}) {
    const isUnknown = mode.value === undefined;
    const isOn = mode.value === true;
    const stateLabel = isUnknown ? 'Unknown' : isOn ? 'ON' : 'OFF';
    const nextValue = !isOn;

    return (
        <div className="fb-mode-tile">
            <div>
                <div className="fb-row">
                    <strong>{label}</strong>
                    <StatusBadge status={isUnknown ? 'unknown' : isOn ? 'on' : 'neutral'} label={stateLabel} />
                </div>
                <div className="fb-muted">Source: {mode.provenance}</div>
            </div>
            <button
                type="button"
                role="switch"
                aria-checked={isOn}
                aria-label={`Toggle ${label} (${stateLabel})`}
                className={`fb-switch ${isOn ? 'fb-switch-on' : ''}`}
                disabled={disabled}
                onClick={() => onToggle(nextValue)}
                title={`Set ${label} ${nextValue ? 'ON' : 'OFF'} (confirms)`}
            >
                <span className="fb-switch-knob" />
            </button>
        </div>
    );
}

export function InlineResultBanner({ result, onDismiss }: { result?: FormResultPayload; onDismiss?: () => void }) {
    if (!result) {
        return null;
    }
    const cls =
        result.status === 'failed' || result.status === 'invalid'
            ? 'fb-banner fb-banner-error'
            : result.status === 'succeeded'
              ? 'fb-banner fb-banner-success'
              : 'fb-banner';
    return (
        <div className={cls} role="status">
            <span>{result.message}</span>
            {onDismiss ? (
                <button type="button" className="fb-btn fb-btn-ghost fb-btn-sm" onClick={onDismiss}>
                    Dismiss
                </button>
            ) : null}
        </div>
    );
}

export interface StatItem {
    readonly label: string;
    readonly value: string | number;
    readonly tone?: PillTone;
}

export function StatStrip({ items }: { items: readonly StatItem[] }) {
    return (
        <div className="fb-stat-strip">
            {items.map((item) => (
                <div key={item.label} className={`fb-stat-item ${item.tone ? `fb-stat-${item.tone}` : ''}`}>
                    <span className="fb-stat-value">{item.value}</span>
                    <span className="fb-stat-label">{item.label}</span>
                </div>
            ))}
        </div>
    );
}

export function SectionCard({
    title,
    count,
    actions,
    children,
}: {
    title: string;
    count?: number;
    actions?: React.ReactNode;
    children: React.ReactNode;
}) {
    return (
        <section className="fb-card">
            <div className="fb-card-header">
                <div className="fb-row">
                    <h3 className="fb-card-title">{title}</h3>
                    {count !== undefined ? <span className="fb-tab-count">{count}</span> : null}
                </div>
                {actions ? <div className="fb-row">{actions}</div> : null}
            </div>
            {children}
        </section>
    );
}

export function EmptyState({ title, detail, action }: { title: string; detail?: string; action?: React.ReactNode }) {
    return (
        <div className="fb-empty-state">
            <div className="fb-empty-title">{title}</div>
            {detail ? <div className="fb-muted">{detail}</div> : null}
            {action ? <div className="fb-empty-action">{action}</div> : null}
        </div>
    );
}

export function ViewLoadingSkeleton({ label = 'Loading view…' }: { label?: string }) {
    return (
        <div className="fb-shell-loading" role="status">
            <span className="fb-spinner" aria-hidden="true" />
            <span>{label}</span>
        </div>
    );
}

interface ErrorBoundaryState {
    readonly errorMessage?: string;
}

export class ViewErrorBoundary extends React.Component<{ children: React.ReactNode }, ErrorBoundaryState> {
    public state: ErrorBoundaryState = {};

    public static getDerivedStateFromError(error: unknown): ErrorBoundaryState {
        return { errorMessage: error instanceof Error ? error.message : String(error) };
    }

    public render(): React.ReactNode {
        if (this.state.errorMessage) {
            return (
                <div className="fb-main">
                    <div className="fb-banner fb-banner-error" role="alert">
                        <span>Failed to render view: {this.state.errorMessage}</span>
                    </div>
                </div>
            );
        }
        return this.props.children;
    }
}
