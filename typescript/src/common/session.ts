import * as path from 'node:path';

/**
 * C01 Host Session Manager & Watcher Batching.
 *
 * Owns canonical host/root identity, strictly editor-scoped active site selection
 * (never running `bench use`), monotonic epoch generation, resident engine cap
 * (SLA-3: max 2 engines per host), watcher batching, and graceful drain (SLA-8).
 */

export const MAX_RESIDENT_ENGINES_PER_HOST = 2;

export type SessionMode = 'bench' | 'single_app';
export type SiteSelectionState = 'selected' | 'unselected' | 'unavailable' | 'source_only';

export interface SessionDescriptor {
    hostId: string;
    canonicalRoot: string;
    mode: SessionMode;
    interpreterPath: string;
}

export interface HostSessionSnapshot {
    readonly id: string;
    readonly hostId: string;
    readonly canonicalRoot: string;
    readonly mode: SessionMode;
    readonly interpreterPath: string;
    readonly epoch: number;
    readonly activeSite?: string;
    readonly cliDefaultSite?: string;
    readonly availableSites: readonly string[];
    readonly siteState: SiteSelectionState;
    readonly siteKey?: string;
}

export interface AcquireSessionResult {
    reused: boolean;
    session: HostSessionSnapshot;
}

export interface SiteSwitchResult {
    ok: boolean;
    reason?: string;
    session: HostSessionSnapshot;
}

interface InternalSession {
    id: string;
    hostId: string;
    canonicalRoot: string;
    mode: SessionMode;
    interpreterPath: string;
    epoch: number;
    activeSite?: string;
    cliDefaultSite?: string;
    availableSites: string[];
    siteState: SiteSelectionState;
    cleanups: Array<() => void | Promise<void>>;
}

export function normalizeCanonicalRoot(rootPath: string): string {
    const resolved = path.resolve(rootPath);
    return process.platform === 'win32' ? resolved.toLowerCase() : resolved;
}

export function buildSiteKey(hostId: string, canonicalRoot: string, siteName: string): string {
    return `${hostId}::${normalizeCanonicalRoot(canonicalRoot)}::${siteName}`;
}

export function isIgnoredWatchPath(fsPath: string, watchRoot?: string): boolean {
    const normalized = fsPath.replace(/\\/g, '/').toLowerCase();
    if (watchRoot) {
        const rootNorm = path.resolve(watchRoot).replace(/\\/g, '/').toLowerCase().replace(/\/+$/, '');
        if (normalized.startsWith(`${rootNorm}/env/`)) {
            return true;
        }
    }
    return (
        normalized.includes('/.git/') ||
        normalized.includes('/node_modules/') ||
        normalized.includes('/__pycache__/') ||
        normalized.includes('/.venv/') ||
        normalized.includes('/venv/') ||
        /\/sites\/[^/]+\/(private|public|logs|locks)\//.test(normalized)
    );
}

export interface WatcherBatcherOptions {
    debounceMs?: number;
    maxWaitMs?: number;
}

export class WatcherBatcher {
    private readonly pendingChanged = new Set<string>();
    private readonly pendingDeleted = new Set<string>();
    private debounceTimer: ReturnType<typeof setTimeout> | undefined;
    private maxWaitTimer: ReturnType<typeof setTimeout> | undefined;
    private disposed = false;
    private readonly debounceMs: number;
    private readonly maxWaitMs: number;

    private readonly watchRoot: string;
    private readonly onFlush: (changed: string[], deleted: string[]) => void;

    constructor(
        watchRoot: string,
        onFlush: (changed: string[], deleted: string[]) => void,
        options: WatcherBatcherOptions = {},
    ) {
        this.watchRoot = watchRoot;
        this.onFlush = onFlush;
        this.debounceMs = options.debounceMs ?? 250;
        this.maxWaitMs = options.maxWaitMs ?? 1000;
    }

    public recordChange(fsPath: string): void {
        if (this.disposed || isIgnoredWatchPath(fsPath, this.watchRoot)) {
            return;
        }
        this.pendingDeleted.delete(fsPath);
        this.pendingChanged.add(fsPath);
        this.scheduleFlush();
    }

    public recordDelete(fsPath: string): void {
        if (this.disposed || isIgnoredWatchPath(fsPath, this.watchRoot)) {
            return;
        }
        this.pendingChanged.delete(fsPath);
        this.pendingDeleted.add(fsPath);
        this.scheduleFlush();
    }

    public flush(): void {
        this.clearTimers();
        if (this.disposed || (this.pendingChanged.size === 0 && this.pendingDeleted.size === 0)) {
            return;
        }
        const changed = Array.from(this.pendingChanged);
        const deleted = Array.from(this.pendingDeleted);
        this.pendingChanged.clear();
        this.pendingDeleted.clear();
        this.onFlush(changed, deleted);
    }

    public dispose(): void {
        this.disposed = true;
        this.clearTimers();
        this.pendingChanged.clear();
        this.pendingDeleted.clear();
    }

    private scheduleFlush(): void {
        if (this.debounceTimer !== undefined) {
            clearTimeout(this.debounceTimer);
        }
        this.debounceTimer = setTimeout(() => this.flush(), this.debounceMs);
        if (this.maxWaitTimer === undefined) {
            this.maxWaitTimer = setTimeout(() => this.flush(), this.maxWaitMs);
        }
    }

    private clearTimers(): void {
        if (this.debounceTimer !== undefined) {
            clearTimeout(this.debounceTimer);
            this.debounceTimer = undefined;
        }
        if (this.maxWaitTimer !== undefined) {
            clearTimeout(this.maxWaitTimer);
            this.maxWaitTimer = undefined;
        }
    }
}

export class SessionManager {
    private readonly sessions = new Map<string, InternalSession>();
    private nextSessionSeq = 1;
    private draining = false;
    private disposed = false;

    private readonly maxResidentEngines: number;

    constructor(maxResidentEngines = MAX_RESIDENT_ENGINES_PER_HOST) {
        this.maxResidentEngines = maxResidentEngines;
    }

    public acquireSession(descriptor: SessionDescriptor): AcquireSessionResult {
        if (this.draining || this.disposed) {
            throw new Error('Host SessionManager is draining or disposed; new sessions are denied.');
        }

        const normalizedRoot = normalizeCanonicalRoot(descriptor.canonicalRoot);
        for (const existing of this.sessions.values()) {
            if (
                existing.hostId === descriptor.hostId &&
                existing.canonicalRoot === normalizedRoot &&
                existing.mode === descriptor.mode &&
                existing.interpreterPath === descriptor.interpreterPath
            ) {
                return { reused: true, session: this.toSnapshot(existing) };
            }
        }

        const hostSessions = Array.from(this.sessions.values()).filter((s) => s.hostId === descriptor.hostId);
        if (hostSessions.length >= this.maxResidentEngines) {
            throw new Error(
                `Resident engine limit (${this.maxResidentEngines}) reached for host "${descriptor.hostId}". Stop an existing session before opening another bench.`,
            );
        }

        const id = `session-${this.nextSessionSeq++}`;
        const session: InternalSession = {
            id,
            hostId: descriptor.hostId,
            canonicalRoot: normalizedRoot,
            mode: descriptor.mode,
            interpreterPath: descriptor.interpreterPath,
            epoch: 1,
            availableSites: [],
            siteState: descriptor.mode === 'bench' ? 'unselected' : 'source_only',
            cleanups: [],
        };
        this.sessions.set(id, session);
        return { reused: false, session: this.toSnapshot(session) };
    }

    public getSession(sessionId: string): HostSessionSnapshot | undefined {
        const session = this.sessions.get(sessionId);
        return session ? this.toSnapshot(session) : undefined;
    }

    public listActiveSessions(): HostSessionSnapshot[] {
        return Array.from(this.sessions.values()).map((s) => this.toSnapshot(s));
    }

    public isEpochCurrent(sessionId: string, epoch: number): boolean {
        if (this.draining || this.disposed) {
            return false;
        }
        const session = this.sessions.get(sessionId);
        return session !== undefined && session.epoch === epoch;
    }

    public bumpEpoch(sessionId: string): number {
        const session = this.sessions.get(sessionId);
        if (!session) {
            throw new Error(`Unknown session: ${sessionId}`);
        }
        session.epoch += 1;
        return session.epoch;
    }

    public updateDiscoveredSites(
        sessionId: string,
        discoveredSites: readonly string[],
        cliDefaultSite?: string,
    ): HostSessionSnapshot {
        const session = this.sessions.get(sessionId);
        if (!session) {
            throw new Error(`Unknown session: ${sessionId}`);
        }
        const uniqueSites = Array.from(new Set(discoveredSites.filter((s) => s.trim().length > 0))).sort();
        session.availableSites = uniqueSites;
        session.cliDefaultSite = cliDefaultSite?.trim() || undefined;

        if (session.mode !== 'bench') {
            session.activeSite = undefined;
            session.siteState = 'source_only';
            return this.toSnapshot(session);
        }

        if (session.activeSite) {
            if (!uniqueSites.includes(session.activeSite)) {
                // Disappearing site transitions to explicit unavailable state rather than silently switching.
                session.activeSite = undefined;
                session.siteState = 'unavailable';
                session.epoch += 1;
            } else {
                session.siteState = 'selected';
            }
        } else if (session.cliDefaultSite && uniqueSites.includes(session.cliDefaultSite)) {
            session.activeSite = session.cliDefaultSite;
            session.siteState = 'selected';
        } else if (uniqueSites.length === 0) {
            session.siteState = 'unavailable';
        } else {
            session.siteState = 'unselected';
        }

        return this.toSnapshot(session);
    }

    /**
     * Switches the active site strictly in editor session scope (never invokes `bench use`).
     * Bumps the session epoch so in-flight site-scoped reads are discarded.
     */
    public selectSite(sessionId: string, siteName: string): SiteSwitchResult {
        const session = this.sessions.get(sessionId);
        if (!session) {
            throw new Error(`Unknown session: ${sessionId}`);
        }
        if (session.mode !== 'bench') {
            return {
                ok: false,
                reason: 'Site selection is unavailable in single-app / source-only mode.',
                session: this.toSnapshot(session),
            };
        }
        if (!session.availableSites.includes(siteName)) {
            return {
                ok: false,
                reason: `Site "${siteName}" is not present in discovered bench sites.`,
                session: this.toSnapshot(session),
            };
        }
        if (session.activeSite !== siteName) {
            session.activeSite = siteName;
            session.siteState = 'selected';
            session.epoch += 1;
        }
        return { ok: true, session: this.toSnapshot(session) };
    }

    public registerCleanup(sessionId: string, cleanup: () => void | Promise<void>): void {
        const session = this.sessions.get(sessionId);
        if (!session) {
            return;
        }
        session.cleanups.push(cleanup);
    }

    public async releaseSession(sessionId: string): Promise<void> {
        const session = this.sessions.get(sessionId);
        if (!session) {
            return;
        }
        // Revoke active epoch immediately before running async cleanups.
        session.epoch += 1;
        this.sessions.delete(sessionId);
        for (const cleanup of session.cleanups.splice(0).reverse()) {
            try {
                await cleanup();
            } catch {
                // Best-effort drain during teardown; never leak remaining handles.
            }
        }
    }

    public async drainAll(): Promise<void> {
        this.draining = true;
        const ids = Array.from(this.sessions.keys());
        for (const id of ids) {
            await this.releaseSession(id);
        }
        this.disposed = true;
    }

    private toSnapshot(session: InternalSession): HostSessionSnapshot {
        return {
            id: session.id,
            hostId: session.hostId,
            canonicalRoot: session.canonicalRoot,
            mode: session.mode,
            interpreterPath: session.interpreterPath,
            epoch: session.epoch,
            ...(session.activeSite ? { activeSite: session.activeSite } : {}),
            ...(session.cliDefaultSite ? { cliDefaultSite: session.cliDefaultSite } : {}),
            availableSites: [...session.availableSites],
            siteState: session.siteState,
            ...(session.activeSite
                ? { siteKey: buildSiteKey(session.hostId, session.canonicalRoot, session.activeSite) }
                : {}),
        };
    }
}
