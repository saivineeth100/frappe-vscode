import type { DashboardActivityEntry, DashboardActivityFollowUp, DashboardActivityStatus } from './state';

/**
 * Bounded in-memory ring of recent Bench operations displayed in the dashboard
 * activity strip. Never persisted to disk; messages are redacted upstream by
 * `EffectGateway`.
 */

export const MAX_ACTIVITY_ENTRIES = 20;

export interface ActivityRingOptions {
    readonly maxEntries?: number;
    readonly now?: () => number;
}

export class ActivityRing {
    private readonly maxEntries: number;
    private readonly now: () => number;
    private readonly entries: DashboardActivityEntry[] = [];
    private seq = 0;

    constructor(options?: ActivityRingOptions) {
        this.maxEntries = Math.max(1, options?.maxEntries ?? MAX_ACTIVITY_ENTRIES);
        this.now = options?.now ?? (() => Date.now());
    }

    public start(label: string, meta?: { site?: string; detail?: string }): string {
        this.seq += 1;
        const id = `act-${this.seq}`;
        const entry: DashboardActivityEntry = {
            id,
            label,
            ...(meta?.site ? { site: meta.site } : {}),
            status: 'running',
            startedAt: this.now(),
            ...(meta?.detail ? { detail: meta.detail } : {}),
        };
        this.entries.unshift(entry);
        if (this.entries.length > this.maxEntries) {
            this.entries.length = this.maxEntries;
        }
        return id;
    }

    public finish(
        id: string,
        status: Exclude<DashboardActivityStatus, 'running'>,
        detail?: string,
        extra?: { followUp?: DashboardActivityFollowUp },
    ): DashboardActivityEntry | undefined {
        const idx = this.entries.findIndex((e) => e.id === id);
        if (idx < 0) {
            return undefined;
        }
        const existing = this.entries[idx];
        const durationMs = Math.max(0, this.now() - existing.startedAt);
        const updated: DashboardActivityEntry = {
            ...existing,
            status,
            durationMs,
            ...(detail !== undefined ? { detail } : {}),
            ...(extra?.followUp ? { followUp: extra.followUp } : {}),
        };
        this.entries[idx] = updated;
        return updated;
    }

    public list(): readonly DashboardActivityEntry[] {
        return this.entries.slice();
    }
}
