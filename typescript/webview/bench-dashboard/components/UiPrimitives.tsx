import React from 'react';
import type { FormResultPayload } from '../../../src/views/bench_dashboard/protocol';
import type { DashboardObservedMode } from '../../../src/views/bench_dashboard/state';

export function formatBytes(bytes: number): string {
    if (!Number.isFinite(bytes) || bytes < 0) {
        return '—';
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
    const variant =
        normalized === 'healthy' || normalized === 'succeeded' || normalized === 'active' || normalized === 'on'
            ? 'healthy'
            : normalized === 'unhealthy' || normalized === 'denied' || normalized === 'failed'
              ? 'unhealthy'
              : normalized === 'running'
                ? 'running'
                : normalized === 'busy' || normalized === 'dirty' || normalized === 'warning'
                  ? 'warning'
                  : 'neutral';
    return <span className={`fb-badge fb-badge-${variant}`}>{label ?? status}</span>;
}

export function TierMarker({ tier }: { tier: 1 | 2 }) {
    if (tier === 1) {
        return null;
    }
    return (
        <span className="fb-tier-tag" title="Tier 2 operation — prompts for confirmation before running">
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

const UI_ANSI_OSC_RE = /\u001b\][^\u0007\u001b]*(?:\u0007|\u001b\\)/g;
const UI_ANSI_CSI_RE = /\u001b\[[0-9;?]*[ -/]*[@-~]/g;
const UI_CONTROL_CHARS_RE = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f]/g;

/**
 * Defense-in-depth sanitizer ensuring terminal control bytes (such as ASCII BEL
 * `\x07`) and ANSI color sequences never render as missing-glyph boxes in the UI.
 */
export function sanitizeUiText(raw: string): string {
    return raw.replace(UI_ANSI_OSC_RE, '').replace(UI_ANSI_CSI_RE, '').replace(UI_CONTROL_CHARS_RE, '');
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
            <span>{sanitizeUiText(result.message)}</span>
            {onDismiss ? (
                <button type="button" className="fb-btn fb-btn-ghost fb-btn-sm" onClick={onDismiss}>
                    Dismiss
                </button>
            ) : null}
        </div>
    );
}
