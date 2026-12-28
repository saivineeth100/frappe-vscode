import * as cp from 'node:child_process';
import * as path from 'node:path';

/**
 * C16 Tiered Host Effect Gateway.
 *
 * Enforces PoLA Tiered Effect Safety (Tier 0 read-only, Tier 1 routine dev,
 * Tier 2 mutating/destructive with explicit modal confirmation), argv allowlists
 * with zero shell interpolation, per-bench mutating conflict locks (SLA-7),
 * bounded redacted output (64 KiB chunks / 1 MiB ring), and owned process-group
 * tracking without ever killing unowned processes.
 */

export const MAX_FINITE_EFFECTS_PER_HOST = 4;
export const MAX_MANAGED_PROCESS_GROUPS_PER_HOST = 4;
export const MAX_READ_CHUNK_BYTES = 64 * 1024;
export const MAX_OUTPUT_RING_BYTES = 1024 * 1024;

export type BenchEffectOperation =
    | 'clear-cache'
    | 'clear-website-cache'
    | 'build'
    | 'watch'
    | 'console'
    | 'mariadb'
    | 'postgres'
    | 'start'
    | 'stop'
    | 'restart'
    | 'new-site'
    | 'drop-site'
    | 'migrate'
    | 'reload-doc'
    | 'reload-doctype'
    | 'export-fixtures'
    | 'install-app'
    | 'uninstall-app'
    | 'get-app'
    | 'new-app'
    | 'backup'
    | 'restore'
    | 'clone'
    | 'set-config'
    | 'use'
    | 'execute'
    | 'custom-command'
    | 'run-tests'
    | 'setup-requirements'
    | 'enable-scheduler'
    | 'disable-scheduler'
    | 'trigger-scheduler-event';

export type EffectTier = 0 | 1 | 2;

const TIER_1_OPERATIONS: ReadonlySet<BenchEffectOperation> = new Set<BenchEffectOperation>([
    'clear-cache',
    'clear-website-cache',
    'build',
    'watch',
    'console',
    'mariadb',
    'postgres',
    'start',
    'stop',
    'restart',
]);

const TIER_2_OPERATIONS: ReadonlySet<BenchEffectOperation> = new Set<BenchEffectOperation>([
    'new-site',
    'drop-site',
    'migrate',
    'reload-doc',
    'reload-doctype',
    'export-fixtures',
    'install-app',
    'uninstall-app',
    'get-app',
    'new-app',
    'backup',
    'restore',
    'clone',
    'set-config',
    'use',
    'execute',
    'custom-command',
    'run-tests',
    'setup-requirements',
    'enable-scheduler',
    'disable-scheduler',
    'trigger-scheduler-event',
]);

const DISALLOWED_SHELL_META_RE = /[;&|`$<>()\r\n\0]/;

export function classifyEffectTier(operation: BenchEffectOperation): EffectTier {
    if (TIER_1_OPERATIONS.has(operation)) {
        return 1;
    }
    if (TIER_2_OPERATIONS.has(operation)) {
        return 2;
    }
    return 2;
}

export interface ArgvValidationResult {
    ok: boolean;
    reason?: string;
}

export function validateBenchArgv(operation: BenchEffectOperation, argv: readonly string[]): ArgvValidationResult {
    if (!TIER_1_OPERATIONS.has(operation) && !TIER_2_OPERATIONS.has(operation)) {
        return { ok: false, reason: `Disallowed bench operation: "${String(operation)}".` };
    }
    if (!Array.isArray(argv) || argv.length === 0) {
        return { ok: false, reason: 'Argument vector must be non-empty.' };
    }
    for (const token of argv) {
        if (typeof token !== 'string' || token.length === 0) {
            return { ok: false, reason: 'Argument vector contains an empty or non-string token.' };
        }
        if (DISALLOWED_SHELL_META_RE.test(token)) {
            return { ok: false, reason: 'Argument vector contains disallowed shell metacharacters or control bytes.' };
        }
    }
    return { ok: true };
}

const SECRET_PATTERNS: ReadonlyArray<RegExp> = [
    /(https?:\/\/)([^\s/@?#]+)@/gi,
    /((?:ssh|git):\/\/)([^\s/@:?#]+):([^\s/@?#]+)@/gi,
    /(--(?:admin-password|mariadb-root-password|db-root-password|db-password|password|passwd|token|secret|api-key|api-secret|access-token|private-key)\s*(?:=|\s+))("[^"]*"|'[^']*'|\S+)/gi,
    /(Authorization\s*:\s*(?:Bearer|token)\s+)(\S+)/gi,
    /(\b(?:api_secret|api_key|db_password|admin_password|encryption_key|secret_key|access_token|private_key|password|passwd|secret|token|cookie|set-cookie)(?:["'])?\s*[:=]\s*)(?:"[^"]*"|'[^']*'|\S+)/gi,
];

export function redactSecrets(input: string): string {
    let output = input;
    output = output.replace(SECRET_PATTERNS[0], '$1[REDACTED]@');
    output = output.replace(SECRET_PATTERNS[1], '$1[REDACTED]@');
    for (let i = 2; i < SECRET_PATTERNS.length; i += 1) {
        output = output.replace(SECRET_PATTERNS[i], '$1[REDACTED]');
    }
    return output;
}

export class RedactedOutputRing {
    private chunks: string[] = [];
    private chunkBytes: number[] = [];
    private headIndex = 0;
    private currentBytes = 0;
    private droppedBytes = 0;
    private pendingLine = '';
    private readonly maxBytes: number;

    constructor(maxBytes = MAX_OUTPUT_RING_BYTES) {
        this.maxBytes = Math.max(64, maxBytes);
    }

    public get byteLength(): number {
        const pendingBytes = this.pendingLine ? Buffer.byteLength(redactSecrets(this.pendingLine), 'utf8') : 0;
        return Math.min(this.maxBytes, this.currentBytes + pendingBytes);
    }

    public get omittedBytes(): number {
        return this.droppedBytes;
    }

    private evictToFit(extraBytes: number): void {
        while (this.currentBytes + extraBytes > this.maxBytes && this.headIndex < this.chunks.length) {
            const headBytes = this.chunkBytes[this.headIndex];
            this.headIndex += 1;
            this.currentBytes -= headBytes;
            this.droppedBytes += headBytes;
        }
        if (this.headIndex > 1024 && this.headIndex * 2 >= this.chunks.length) {
            this.chunks = this.chunks.slice(this.headIndex);
            this.chunkBytes = this.chunkBytes.slice(this.headIndex);
            this.headIndex = 0;
        }
    }

    private commitRedacted(rawSegment: string): void {
        if (!rawSegment) {
            return;
        }
        const safe = redactSecrets(rawSegment);
        const buf = Buffer.from(safe, 'utf8');
        if (buf.length > this.maxBytes) {
            const slice = buf.subarray(buf.length - this.maxBytes).toString('utf8');
            this.droppedBytes += this.currentBytes + (buf.length - this.maxBytes);
            const sliceBytes = Buffer.byteLength(slice, 'utf8');
            this.chunks = [slice];
            this.chunkBytes = [sliceBytes];
            this.headIndex = 0;
            this.currentBytes = sliceBytes;
            return;
        }
        this.chunks.push(safe);
        this.chunkBytes.push(buf.length);
        this.currentBytes += buf.length;
        this.evictToFit(0);
    }

    public append(rawText: string): void {
        if (!rawText) {
            return;
        }
        const combined = this.pendingLine + rawText;
        const lastNl = combined.lastIndexOf('\n');
        if (lastNl >= 0) {
            this.pendingLine = combined.slice(lastNl + 1);
            this.commitRedacted(combined.slice(0, lastNl + 1));
        } else {
            this.pendingLine = combined;
        }
        // Bound pending line memory if no newline arrives within maxBytes.
        if (this.pendingLine && Buffer.byteLength(this.pendingLine, 'utf8') >= this.maxBytes) {
            const toFlush = this.pendingLine;
            this.pendingLine = '';
            this.commitRedacted(toFlush);
        } else if (this.pendingLine) {
            const pendingBytes = Buffer.byteLength(this.pendingLine, 'utf8');
            this.evictToFit(pendingBytes);
        }
    }

    public toString(): string {
        const tail = this.pendingLine ? redactSecrets(this.pendingLine) : '';
        const active = this.headIndex === 0 ? this.chunks : this.chunks.slice(this.headIndex);
        return active.join('') + tail;
    }
}

export interface EffectRequest {
    hostId: string;
    benchRoot: string;
    site?: string;
    operation: BenchEffectOperation;
    executable: string;
    argv: readonly string[];
    env?: Readonly<Record<string, string | undefined>>;
    summary?: string;
    timeoutMs?: number;
    /** Set true only when the caller already obtained an explicit consolidated Tier-2 confirmation modal for this batch. */
    alreadyConfirmed?: boolean;
}

export interface EffectConfirmationContext {
    readonly tier: EffectTier;
    readonly hostId: string;
    readonly benchRoot: string;
    readonly site?: string;
    readonly operation: BenchEffectOperation;
    readonly redactedCommandPreview: string;
    readonly summary?: string;
}

export interface ProcessGroupHandle {
    readonly id: string;
    readonly pid?: number;
    readonly isOwned: boolean;
    stop(): Promise<{ exited: boolean }>;
    onExit?(listener: () => void): void;
    isAlive?(): boolean;
}

export interface EffectExecutor {
    runFinite(
        request: EffectRequest,
        signal: AbortSignal,
        onChunk: (chunk: string) => void,
    ): Promise<{ exitCode: number | null; signal?: string }>;
    spawnProcessGroup(request: EffectRequest, onChunk: (chunk: string) => void): ProcessGroupHandle;
}

export interface EffectGatewayHooks {
    confirmTier2(context: EffectConfirmationContext): Promise<boolean>;
    isWorkspaceTrusted(): boolean;
}

export interface EffectOutcome {
    status: 'succeeded' | 'failed' | 'rejected' | 'busy' | 'indeterminate';
    tier: EffectTier;
    exitCode?: number | null;
    output: string;
    omittedBytes: number;
    reason?: string;
}

export interface ProcessGroupState {
    readonly id: string;
    readonly hostId: string;
    readonly benchRoot: string;
    readonly operation: BenchEffectOperation;
    readonly pid?: number;
    readonly startedAt: number;
    readonly status: 'running' | 'stopping' | 'stopped';
}

export interface ProcessGroupStartResult {
    status: 'running' | 'rejected' | 'busy';
    groupId?: string;
    pid?: number;
    reason?: string;
}

export interface ProcessGroupStopResult {
    status: 'stopped' | 'rejected' | 'indeterminate';
    reason?: string;
}

interface TrackedProcessGroup {
    state: ProcessGroupState;
    handle: ProcessGroupHandle;
    output: RedactedOutputRing;
}

function canonicalBenchKey(hostId: string, benchRoot: string): string {
    const resolved = path.resolve(benchRoot);
    const norm = process.platform === 'win32' ? resolved.toLowerCase() : resolved;
    return `${hostId}::${norm}`;
}

export class EffectGateway {
    private readonly executor: EffectExecutor;
    private readonly hooks: EffectGatewayHooks;
    private readonly activeFiniteCountByHost = new Map<string, number>();
    private readonly mutatingBenchLocks = new Set<string>();
    private readonly managedGroups = new Map<string, TrackedProcessGroup>();
    private readonly activeGroupByBench = new Map<string, string>();

    constructor(executor: EffectExecutor, hooks: EffectGatewayHooks) {
        this.executor = executor;
        this.hooks = hooks;
    }

    public listManagedProcessGroups(): ProcessGroupState[] {
        return Array.from(this.managedGroups.values()).map((entry) => ({ ...entry.state }));
    }

    public getProcessGroupOutput(groupId: string): { output: string; omittedBytes: number } | undefined {
        const entry = this.managedGroups.get(groupId);
        if (!entry) {
            return undefined;
        }
        return { output: entry.output.toString(), omittedBytes: entry.output.omittedBytes };
    }

    /**
     * Acquire an exclusive mutating bench lock (used by isolated Notebook execution so it cannot
     * overlap with bench migrate, restore, drop-site, or other mutating effects).
     */
    public tryAcquireBenchLock(hostId: string, benchRoot: string): (() => void) | undefined {
        if (!benchRoot) {
            return undefined;
        }
        const benchKey = canonicalBenchKey(hostId, benchRoot);
        if (this.mutatingBenchLocks.has(benchKey)) {
            return undefined;
        }
        this.mutatingBenchLocks.add(benchKey);
        let released = false;
        return () => {
            if (!released) {
                released = true;
                this.mutatingBenchLocks.delete(benchKey);
            }
        };
    }

    public async executeFinite(
        request: EffectRequest,
        signal?: AbortSignal,
        onOutput?: (redactedChunk: string) => void,
    ): Promise<EffectOutcome> {
        const tier = classifyEffectTier(request.operation);
        if (signal?.aborted) {
            return {
                status: 'rejected',
                tier,
                output: '',
                omittedBytes: 0,
                reason: 'Operation cancelled before dispatch.',
            };
        }
        if (!this.hooks.isWorkspaceTrusted()) {
            return {
                status: 'rejected',
                tier,
                output: '',
                omittedBytes: 0,
                reason: 'Workspace is untrusted; bench effects are disabled.',
            };
        }

        const argvCheck = validateBenchArgv(request.operation, request.argv);
        if (!argvCheck.ok) {
            return {
                status: 'rejected',
                tier,
                output: '',
                omittedBytes: 0,
                reason: argvCheck.reason,
            };
        }

        const benchKey = canonicalBenchKey(request.hostId, request.benchRoot);
        if (tier === 2 && this.mutatingBenchLocks.has(benchKey)) {
            return {
                status: 'busy',
                tier,
                output: '',
                omittedBytes: 0,
                reason: `Another mutating bench operation is already running for ${request.benchRoot}.`,
            };
        }

        const hostCount = this.activeFiniteCountByHost.get(request.hostId) ?? 0;
        if (hostCount >= MAX_FINITE_EFFECTS_PER_HOST) {
            return {
                status: 'busy',
                tier,
                output: '',
                omittedBytes: 0,
                reason: `Finite effect limit (${MAX_FINITE_EFFECTS_PER_HOST}) reached for host "${request.hostId}".`,
            };
        }

        if (tier === 2 && !request.alreadyConfirmed) {
            const preview = redactSecrets([request.executable, ...request.argv].join(' '));
            const confirmed = await this.hooks.confirmTier2({
                tier,
                hostId: request.hostId,
                benchRoot: request.benchRoot,
                site: request.site,
                operation: request.operation,
                redactedCommandPreview: preview,
                summary: request.summary,
            });
            if (!confirmed) {
                return {
                    status: 'rejected',
                    tier,
                    output: '',
                    omittedBytes: 0,
                    reason: 'Operation cancelled by user before dispatch.',
                };
            }
            if (signal?.aborted) {
                return {
                    status: 'rejected',
                    tier,
                    output: '',
                    omittedBytes: 0,
                    reason: 'Operation cancelled before dispatch.',
                };
            }
            if (!this.hooks.isWorkspaceTrusted()) {
                return {
                    status: 'rejected',
                    tier,
                    output: '',
                    omittedBytes: 0,
                    reason: 'Workspace is untrusted; bench effects are disabled.',
                };
            }
            // Re-check lock after confirmation prompt to prevent race.
            if (this.mutatingBenchLocks.has(benchKey)) {
                return {
                    status: 'busy',
                    tier,
                    output: '',
                    omittedBytes: 0,
                    reason: `Another mutating bench operation started for ${request.benchRoot}.`,
                };
            }
        }

        const ring = new RedactedOutputRing(MAX_OUTPUT_RING_BYTES);
        this.activeFiniteCountByHost.set(request.hostId, (this.activeFiniteCountByHost.get(request.hostId) ?? 0) + 1);
        if (tier === 2) {
            this.mutatingBenchLocks.add(benchKey);
        }

        const controller = new AbortController();
        const onExternalAbort = () => controller.abort();
        if (signal?.aborted) {
            controller.abort();
        } else {
            signal?.addEventListener('abort', onExternalAbort, { once: true });
        }

        let pendingOut = '';
        const flushStreamChunk = (chunk: string) => {
            if (!onOutput) {
                return;
            }
            const combined = pendingOut + chunk;
            const lastNl = combined.lastIndexOf('\n');
            if (lastNl >= 0) {
                pendingOut = combined.slice(lastNl + 1);
                onOutput(redactSecrets(combined.slice(0, lastNl + 1)));
            } else if (combined.length >= MAX_READ_CHUNK_BYTES) {
                pendingOut = '';
                onOutput(redactSecrets(combined));
            } else {
                pendingOut = combined;
            }
        };

        try {
            const result = await this.executor.runFinite(request, controller.signal, (chunk) => {
                // Enforce 64 KiB read chunking semantics.
                if (chunk.length <= MAX_READ_CHUNK_BYTES) {
                    ring.append(chunk);
                    flushStreamChunk(chunk);
                } else {
                    for (let i = 0; i < chunk.length; i += MAX_READ_CHUNK_BYTES) {
                        const slice = chunk.slice(i, i + MAX_READ_CHUNK_BYTES);
                        ring.append(slice);
                        flushStreamChunk(slice);
                    }
                }
            });
            if (pendingOut && onOutput) {
                const tail = pendingOut;
                pendingOut = '';
                onOutput(redactSecrets(tail));
            }

            if (signal?.aborted) {
                return {
                    status: 'indeterminate',
                    tier,
                    exitCode: result.exitCode,
                    output: ring.toString(),
                    omittedBytes: ring.omittedBytes,
                    reason: 'Operation was cancelled after dispatch; reconcile actual bench state independently.',
                };
            }

            if (result.exitCode === 0) {
                return {
                    status: 'succeeded',
                    tier,
                    exitCode: 0,
                    output: ring.toString(),
                    omittedBytes: ring.omittedBytes,
                };
            }

            return {
                status: 'failed',
                tier,
                exitCode: result.exitCode,
                output: ring.toString(),
                omittedBytes: ring.omittedBytes,
                reason: `Bench exited with code ${result.exitCode ?? 'unknown'}.`,
            };
        } catch (error) {
            return {
                status: signal?.aborted ? 'indeterminate' : 'failed',
                tier,
                output: ring.toString(),
                omittedBytes: ring.omittedBytes,
                reason: redactSecrets(error instanceof Error ? error.message : String(error)),
            };
        } finally {
            signal?.removeEventListener('abort', onExternalAbort);
            const nextCount = Math.max(0, (this.activeFiniteCountByHost.get(request.hostId) ?? 1) - 1);
            if (nextCount === 0) {
                this.activeFiniteCountByHost.delete(request.hostId);
            } else {
                this.activeFiniteCountByHost.set(request.hostId, nextCount);
            }
            if (tier === 2) {
                this.mutatingBenchLocks.delete(benchKey);
            }
        }
    }

    public async startProcessGroup(
        request: EffectRequest,
        options?: { onOutput?: (chunk: string) => void; onExit?: () => void },
    ): Promise<ProcessGroupStartResult> {
        if (!this.hooks.isWorkspaceTrusted()) {
            return { status: 'rejected', reason: 'Workspace is untrusted; process launch denied.' };
        }
        const argvCheck = validateBenchArgv(request.operation, request.argv);
        if (!argvCheck.ok) {
            return { status: 'rejected', reason: argvCheck.reason };
        }
        const slotKind = request.operation === 'watch' ? 'watch' : 'server';
        const benchSlotKey = `${canonicalBenchKey(request.hostId, request.benchRoot)}::${slotKind}`;
        if (this.activeGroupByBench.has(benchSlotKey)) {
            return {
                status: 'busy',
                reason: `An extension-owned ${slotKind} process group is already running for ${request.benchRoot}.`,
            };
        }
        const hostGroups = Array.from(this.managedGroups.values()).filter(
            (g) => g.state.hostId === request.hostId && g.state.status !== 'stopped',
        );
        if (hostGroups.length >= MAX_MANAGED_PROCESS_GROUPS_PER_HOST) {
            return {
                status: 'busy',
                reason: `Managed process group limit (${MAX_MANAGED_PROCESS_GROUPS_PER_HOST}) reached for host "${request.hostId}".`,
            };
        }

        const ring = new RedactedOutputRing(MAX_OUTPUT_RING_BYTES);
        let pendingOut = '';
        const handle = this.executor.spawnProcessGroup(request, (chunk) => {
            ring.append(chunk);
            if (options?.onOutput) {
                const combined = pendingOut + chunk;
                const lastNl = combined.lastIndexOf('\n');
                if (lastNl >= 0) {
                    pendingOut = combined.slice(lastNl + 1);
                    options.onOutput(redactSecrets(combined.slice(0, lastNl + 1)));
                } else if (combined.length >= MAX_READ_CHUNK_BYTES) {
                    pendingOut = '';
                    options.onOutput(redactSecrets(combined));
                } else {
                    pendingOut = combined;
                }
            }
        });
        if (!handle.isOwned) {
            return { status: 'rejected', reason: 'Refusing to track an unowned process group.' };
        }

        const state: ProcessGroupState = {
            id: handle.id,
            hostId: request.hostId,
            benchRoot: path.resolve(request.benchRoot),
            operation: request.operation,
            pid: handle.pid,
            startedAt: Date.now(),
            status: 'running',
        };
        this.managedGroups.set(handle.id, { state, handle, output: ring });
        this.activeGroupByBench.set(benchSlotKey, handle.id);

        handle.onExit?.(() => {
            if (pendingOut && options?.onOutput) {
                const tail = pendingOut;
                pendingOut = '';
                options.onOutput(redactSecrets(tail));
            }
            const current = this.managedGroups.get(handle.id);
            if (current) {
                current.state = { ...current.state, status: 'stopped' };
                this.managedGroups.delete(handle.id);
            }
            if (this.activeGroupByBench.get(benchSlotKey) === handle.id) {
                this.activeGroupByBench.delete(benchSlotKey);
            }
            options?.onExit?.();
        });
        return { status: 'running', groupId: handle.id, pid: handle.pid };
    }

    public isProcessGroupAlive(groupId: string): boolean {
        const tracked = this.managedGroups.get(groupId);
        if (!tracked || tracked.state.status === 'stopped') {
            return false;
        }
        return tracked.handle.isAlive ? tracked.handle.isAlive() : true;
    }

    public async stopProcessGroup(groupId: string): Promise<ProcessGroupStopResult> {
        const tracked = this.managedGroups.get(groupId);
        if (!tracked || !tracked.handle.isOwned) {
            return {
                status: 'rejected',
                reason: `Process group "${groupId}" is not owned by this extension and will not be terminated.`,
            };
        }
        tracked.state = { ...tracked.state, status: 'stopping' };
        const result = await tracked.handle.stop();
        const slotKind = tracked.state.operation === 'watch' ? 'watch' : 'server';
        const benchSlotKey = `${canonicalBenchKey(tracked.state.hostId, tracked.state.benchRoot)}::${slotKind}`;
        if (!result.exited) {
            return {
                status: 'indeterminate',
                reason: `Process group "${groupId}" did not confirm exit.`,
            };
        }
        tracked.state = { ...tracked.state, status: 'stopped' };
        this.managedGroups.delete(groupId);
        if (this.activeGroupByBench.get(benchSlotKey) === groupId) {
            this.activeGroupByBench.delete(benchSlotKey);
        }
        return { status: 'stopped' };
    }

    public async drainAllProcessGroups(): Promise<void> {
        const ids = Array.from(this.managedGroups.keys());
        for (const id of ids) {
            await this.stopProcessGroup(id);
        }
    }
}

/**
 * Default Node.js child_process EffectExecutor using argv-only `spawn(..., { shell: false })`.
 */
export function createNodeEffectExecutor(): EffectExecutor {
    let groupSeq = 1;
    return {
        runFinite(request, signal, onChunk) {
            return new Promise((resolve, reject) => {
                const detached = process.platform !== 'win32';
                const child = cp.spawn(request.executable, [...request.argv], {
                    cwd: request.benchRoot,
                    env: { ...process.env, ...request.env },
                    shell: false,
                    detached,
                    stdio: ['ignore', 'pipe', 'pipe'],
                });
                let closed = false;
                let killTimer: NodeJS.Timeout | undefined;
                const clearKillTimer = () => {
                    if (killTimer) {
                        clearTimeout(killTimer);
                        killTimer = undefined;
                    }
                };
                const signalTree = (sig: NodeJS.Signals) => {
                    if (detached && child.pid) {
                        try {
                            process.kill(-child.pid, sig);
                            return;
                        } catch {
                            // Fall through to direct child signal if group already exited.
                        }
                    }
                    if (process.platform === 'win32' && child.pid && sig === 'SIGKILL') {
                        try {
                            cp.spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], {
                                shell: false,
                                stdio: 'ignore',
                            });
                            return;
                        } catch {
                            // Fall through to direct child kill.
                        }
                    }
                    try {
                        child.kill(sig);
                    } catch {
                        // Process may already have exited.
                    }
                };
                const onAbort = () => {
                    if (closed) {
                        return;
                    }
                    signalTree('SIGTERM');
                    killTimer = setTimeout(() => {
                        if (!closed) {
                            signalTree('SIGKILL');
                        }
                    }, 2000);
                };
                if (signal.aborted) {
                    onAbort();
                } else {
                    signal.addEventListener('abort', onAbort, { once: true });
                }
                child.stdout?.on('data', (buf: Buffer) => onChunk(buf.toString('utf8')));
                child.stderr?.on('data', (buf: Buffer) => onChunk(buf.toString('utf8')));
                child.on('error', (err) => {
                    closed = true;
                    clearKillTimer();
                    signal.removeEventListener('abort', onAbort);
                    reject(err);
                });
                child.on('close', (exitCode, termSignal) => {
                    closed = true;
                    clearKillTimer();
                    signal.removeEventListener('abort', onAbort);
                    resolve({ exitCode, ...(termSignal ? { signal: termSignal } : {}) });
                });
            });
        },
        spawnProcessGroup(request, onChunk): ProcessGroupHandle {
            const id = `frappe-pg-${groupSeq++}`;
            const detached = process.platform !== 'win32';
            const child = cp.spawn(request.executable, [...request.argv], {
                cwd: request.benchRoot,
                env: { ...process.env, ...request.env },
                shell: false,
                detached,
                stdio: ['ignore', 'pipe', 'pipe'],
            });
            let exited = false;
            const exitListeners: Array<() => void> = [];
            const markExited = () => {
                if (exited) {
                    return;
                }
                exited = true;
                for (const fn of exitListeners.splice(0)) {
                    try {
                        fn();
                    } catch {
                        // Ignore listener error during teardown.
                    }
                }
            };
            child.stdout?.on('data', (buf: Buffer) => onChunk(buf.toString('utf8')));
            child.stderr?.on('data', (buf: Buffer) => onChunk(buf.toString('utf8')));
            child.on('error', markExited);
            child.on('close', markExited);
            return {
                id,
                pid: child.pid,
                isOwned: true,
                isAlive() {
                    return !exited && child.exitCode === null && child.signalCode === null;
                },
                onExit(listener: () => void) {
                    if (exited) {
                        listener();
                    } else {
                        exitListeners.push(listener);
                    }
                },
                async stop() {
                    if (exited || !child.pid) {
                        return { exited: true };
                    }
                    return await new Promise<{ exited: boolean }>((resolve) => {
                        let sigkillTimer: NodeJS.Timeout | undefined;
                        const sendSignal = (sig: NodeJS.Signals) => {
                            if (detached && child.pid) {
                                process.kill(-child.pid, sig);
                            } else {
                                child.kill(sig);
                            }
                        };
                        const cleanupTimers = () => {
                            clearTimeout(termTimer);
                            if (sigkillTimer) {
                                clearTimeout(sigkillTimer);
                                sigkillTimer = undefined;
                            }
                        };
                        const termTimer = setTimeout(() => {
                            if (exited) {
                                resolve({ exited: true });
                                return;
                            }
                            try {
                                sendSignal('SIGKILL');
                            } catch {
                                resolve({ exited: true });
                                return;
                            }
                            sigkillTimer = setTimeout(() => resolve({ exited }), 1500);
                        }, 3000);
                        child.once('close', () => {
                            cleanupTimers();
                            resolve({ exited: true });
                        });
                        try {
                            sendSignal('SIGTERM');
                        } catch {
                            cleanupTimers();
                            resolve({ exited: true });
                        }
                    });
                },
            };
        },
    };
}

export interface Tier0ProbeResult {
    readonly ok: boolean;
    readonly stdout: string;
    readonly stderr: string;
    readonly notFound?: boolean;
    readonly timedOut?: boolean;
    readonly error?: string;
}

/**
 * Tier-0 read-only subprocess probe routed through C16 EffectGateway security invariants:
 * zero shell interpolation (`shell: false`), strict shell-metacharacter rejection,
 * bounded redacted output, and bounded timeout.
 */
export function runTier0Probe(
    command: string,
    args: readonly string[],
    options?: { cwd?: string; timeoutMs?: number },
): Promise<Tier0ProbeResult> {
    if (!command.trim() || DISALLOWED_SHELL_META_RE.test(command)) {
        return Promise.resolve({ ok: false, stdout: '', stderr: '', error: 'Invalid probe command.' });
    }
    for (const token of args) {
        if (typeof token !== 'string' || DISALLOWED_SHELL_META_RE.test(token)) {
            return Promise.resolve({
                ok: false,
                stdout: '',
                stderr: '',
                error: 'Probe arguments contain disallowed shell metacharacters.',
            });
        }
    }
    const timeoutMs = options?.timeoutMs ?? 3000;
    return new Promise((resolve) => {
        cp.execFile(
            command,
            [...args],
            {
                cwd: options?.cwd,
                timeout: timeoutMs,
                maxBuffer: MAX_READ_CHUNK_BYTES * 4,
                encoding: 'utf8',
            },
            (err, stdout, stderr) => {
                const safeOut = redactSecrets(stdout || '').trim();
                const safeErr = redactSecrets(stderr || '').trim();
                if (!err) {
                    resolve({ ok: true, stdout: safeOut, stderr: safeErr });
                    return;
                }
                const code = (err as NodeJS.ErrnoException).code;
                if (code === 'ENOENT') {
                    resolve({
                        ok: false,
                        stdout: safeOut,
                        stderr: safeErr,
                        notFound: true,
                        error: `${command} not found`,
                    });
                    return;
                }
                if ((err as { killed?: boolean }).killed) {
                    resolve({
                        ok: false,
                        stdout: safeOut,
                        stderr: safeErr,
                        timedOut: true,
                        error: `${command} timed out`,
                    });
                    return;
                }
                resolve({
                    ok: false,
                    stdout: safeOut,
                    stderr: safeErr,
                    error: safeErr || redactSecrets(err.message) || 'Probe failed',
                });
            },
        );
    });
}
