import assert from 'node:assert/strict';
import test from 'node:test';
import {
    EffectGateway,
    MAX_FINITE_EFFECTS_PER_HOST,
    MAX_MANAGED_PROCESS_GROUPS_PER_HOST,
    MAX_OUTPUT_RING_BYTES,
    RedactedOutputRing,
    classifyEffectTier,
    createNodeEffectExecutor,
    redactSecrets,
    validateBenchArgv,
    type EffectExecutor,
    type EffectRequest,
    type ProcessGroupHandle,
} from '../../src/commands/effects.ts';

test('classifyEffectTier separates Tier 1 routine dev commands from Tier 2 mutating/destructive commands', () => {
    assert.equal(classifyEffectTier('clear-cache'), 1);
    assert.equal(classifyEffectTier('clear-website-cache'), 1);
    assert.equal(classifyEffectTier('build'), 1);
    assert.equal(classifyEffectTier('watch'), 1);
    assert.equal(classifyEffectTier('console'), 1);
    assert.equal(classifyEffectTier('start'), 1);

    assert.equal(classifyEffectTier('new-site'), 2);
    assert.equal(classifyEffectTier('drop-site'), 2);
    assert.equal(classifyEffectTier('migrate'), 2);
    assert.equal(classifyEffectTier('reload-doc'), 2);
    assert.equal(classifyEffectTier('export-fixtures'), 2);
    assert.equal(classifyEffectTier('install-app'), 2);
    assert.equal(classifyEffectTier('uninstall-app'), 2);
    assert.equal(classifyEffectTier('backup'), 2);
    assert.equal(classifyEffectTier('restore'), 2);
    assert.equal(classifyEffectTier('clone'), 2);
    assert.equal(classifyEffectTier('execute'), 2);
    assert.equal(classifyEffectTier('custom-command'), 2);
    assert.equal(classifyEffectTier('set-config'), 2);
    assert.equal(classifyEffectTier('use'), 2);
});

test('validateBenchArgv rejects shell metacharacters, NUL bytes, and disallowed subcommands', () => {
    assert.equal(validateBenchArgv('clear-cache', ['--site', 'site1.local', 'clear-cache']).ok, true);
    assert.equal(validateBenchArgv('migrate', ['--site', 'site1.local', 'migrate']).ok, true);
    assert.equal(validateBenchArgv('custom-command', ['--site', 'site1.local', 'set-flags', 'on']).ok, true);

    // Reject shell injection / metacharacters
    const badMeta = validateBenchArgv('clear-cache', ['--site', 'site1.local; rm -rf /', 'clear-cache']);
    assert.equal(badMeta.ok, false);

    // Reject NUL byte
    const badNul = validateBenchArgv('clear-cache', ['--site', 'site1.local\0', 'clear-cache']);
    assert.equal(badNul.ok, false);

    // Reject unknown/unlisted operation
    const badOp = validateBenchArgv('arbitrary-shell' as never, ['arbitrary-shell']);
    assert.equal(badOp.ok, false);
});

test('redactSecrets strips passwords, tokens, and API credentials and RedactedOutputRing bounds to 1 MiB', () => {
    const raw =
        'Connecting with --admin-password supersecret123 --mariadb-root-password=rootpw! Authorization: Bearer tok_abc123 api_secret: "mysecret"';
    const clean = redactSecrets(raw);
    assert.ok(!clean.includes('supersecret123'));
    assert.ok(!clean.includes('rootpw!'));
    assert.ok(!clean.includes('tok_abc123'));
    assert.ok(!clean.includes('mysecret'));
    assert.ok(clean.includes('[REDACTED]'));

    // Ring buffer enforces 1 MiB cap and tracks omitted bytes
    const ring = new RedactedOutputRing(1024);
    ring.append('a'.repeat(600));
    ring.append('b'.repeat(700));
    assert.ok(ring.byteLength <= 1024);
    assert.ok(ring.omittedBytes > 0);
    assert.equal(MAX_OUTPUT_RING_BYTES, 1024 * 1024);
});

test('EffectGateway enforces Tier 1 direct vs Tier 2 confirmation, untrusted workspace rejection, and per-bench conflict locks', async () => {
    let confirmCalls = 0;
    let confirmResult = true;
    const executed: string[][] = [];

    const executor: EffectExecutor = {
        async runFinite(req, _signal, onChunk) {
            executed.push([...req.argv]);
            onChunk('running ' + req.operation);
            await new Promise((resolve) => setTimeout(resolve, 30));
            return { exitCode: 0 };
        },
        spawnProcessGroup(): ProcessGroupHandle {
            return {
                id: 'pg-1',
                pid: 12345,
                isOwned: true,
                async stop() {
                    return { exited: true };
                },
            };
        },
    };

    const gateway = new EffectGateway(executor, {
        confirmTier2: async () => {
            confirmCalls += 1;
            return confirmResult;
        },
        isWorkspaceTrusted: () => true,
    });

    const tier1Req: EffectRequest = {
        hostId: 'local',
        benchRoot: '/benches/bench-a',
        site: 'site1.local',
        operation: 'clear-cache',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'clear-cache'],
    };
    const r1 = await gateway.executeFinite(tier1Req);
    assert.equal(r1.status, 'succeeded');
    assert.equal(confirmCalls, 0);

    // Tier 2 requires confirmation; declining rejects before dispatch
    confirmResult = false;
    const tier2Req: EffectRequest = {
        hostId: 'local',
        benchRoot: '/benches/bench-a',
        site: 'site1.local',
        operation: 'migrate',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'migrate'],
    };
    const declined = await gateway.executeFinite(tier2Req);
    assert.equal(declined.status, 'rejected');
    assert.equal(confirmCalls, 1);

    // Tier 2 approved runs and acquires per-bench mutating conflict lock (rejecting concurrent mutation on same bench)
    confirmResult = true;
    const firstMut = gateway.executeFinite(tier2Req);
    await new Promise((resolve) => setTimeout(resolve, 5));
    const concurrentMut = await gateway.executeFinite({
        ...tier2Req,
        operation: 'drop-site',
        argv: ['drop-site', 'site1.local'],
    });
    assert.equal(concurrentMut.status, 'busy');
    const firstDone = await firstMut;
    assert.equal(firstDone.status, 'succeeded');

    // Untrusted workspace rejects all effects before dispatch
    const untrustedGateway = new EffectGateway(executor, {
        confirmTier2: async () => true,
        isWorkspaceTrusted: () => false,
    });
    const untrusted = await untrustedGateway.executeFinite(tier1Req);
    assert.equal(untrusted.status, 'rejected');
    assert.match(untrusted.reason ?? '', /untrusted/i);
    assert.equal(MAX_FINITE_EFFECTS_PER_HOST, 4);
    assert.equal(MAX_MANAGED_PROCESS_GROUPS_PER_HOST, 4);
});

test('EffectGateway tracks owned process groups and refuses to kill unowned processes', async () => {
    let stopCalled = 0;
    let nextPid = 5000;
    const executor: EffectExecutor = {
        async runFinite() {
            return { exitCode: 0 };
        },
        spawnProcessGroup(req): ProcessGroupHandle {
            return {
                id: `pg-${nextPid}`,
                pid: nextPid++,
                isOwned: req.operation !== 'watch', // simulate external/unowned check
                async stop() {
                    stopCalled += 1;
                    return { exited: true };
                },
            };
        },
    };

    const gateway = new EffectGateway(executor, {
        confirmTier2: async () => true,
        isWorkspaceTrusted: () => true,
    });

    const started = await gateway.startProcessGroup({
        hostId: 'local',
        benchRoot: '/benches/bench-a',
        operation: 'start',
        executable: 'bench',
        argv: ['start'],
    });
    assert.equal(started.status, 'running');
    assert.ok(started.groupId);

    // Duplicate start on same bench is rejected (1 start/watch group per bench)
    const dup = await gateway.startProcessGroup({
        hostId: 'local',
        benchRoot: '/benches/bench-a',
        operation: 'start',
        executable: 'bench',
        argv: ['start'],
    });
    assert.equal(dup.status, 'busy');

    // Stopping owned group succeeds
    const stopped = await gateway.stopProcessGroup(started.groupId!);
    assert.equal(stopped.status, 'stopped');
    assert.equal(stopCalled, 1);

    // Stopping unknown/unowned group ID is rejected safely
    const unknownStop = await gateway.stopProcessGroup('external-pid-9999');
    assert.equal(unknownStop.status, 'rejected');
    assert.equal(stopCalled, 1);
});

test('createNodeEffectExecutor.runFinite aborts entire child process group cleanly (no orphaned child test runner)', async () => {
    const executor = createNodeEffectExecutor();
    const ac = new AbortController();
    const script = [
        "const { spawn } = require('node:child_process');",
        "const child = spawn(process.execPath, ['-e', 'setTimeout(() => {}, 4000)'], { stdio: 'inherit' });",
        "process.stdout.write('CHILD_PID=' + child.pid + '\\n');",
        'setTimeout(() => {}, 4000);',
    ].join(' ');

    let childPid: number | undefined;
    let abortAt = 0;
    let buf = '';

    try {
        await executor.runFinite(
            {
                hostId: 'local',
                benchRoot: process.cwd(),
                operation: 'run-tests',
                executable: process.execPath,
                argv: ['-e', script],
            },
            ac.signal,
            (chunk) => {
                buf += chunk;
                const match = /CHILD_PID=(\d+)/.exec(buf);
                if (match && childPid === undefined) {
                    childPid = Number.parseInt(match[1], 10);
                    abortAt = Date.now();
                    ac.abort();
                }
            },
        );

        assert.ok(childPid && childPid > 0, 'child PID should have been captured');
        const elapsedMs = Date.now() - abortAt;
        assert.ok(elapsedMs < 1500, `Expected runFinite abort to terminate process tree quickly, took ${elapsedMs}ms`);

        // Give OS a brief tick to reap child if needed, then verify child process is dead.
        await new Promise((r) => setTimeout(r, 50));
        let childStillAlive = false;
        try {
            process.kill(childPid, 0);
            childStillAlive = true;
        } catch {
            childStillAlive = false;
        }
        assert.equal(childStillAlive, false, `Orphaned child process ${childPid} was still alive after abort`);
    } finally {
        if (childPid) {
            try {
                process.kill(childPid, 'SIGKILL');
            } catch {
                // Already dead.
            }
        }
    }
});

test('EffectGateway.executeFinite honours pre-aborted and mid-modal aborted AbortSignal', async () => {
    let runCalls = 0;
    const gateway = new EffectGateway(
        {
            runFinite: async () => {
                runCalls += 1;
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('not used');
            },
        },
        { isWorkspaceTrusted: () => true, confirmTier2: async () => true },
    );

    const preAborted = new AbortController();
    preAborted.abort();
    const res1 = await gateway.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench',
            site: 'demo.local',
            operation: 'clear-cache',
            executable: 'bench',
            argv: ['--site', 'demo.local', 'clear-cache'],
            summary: 'Clear cache',
        },
        preAborted.signal,
    );
    assert.equal(res1.status, 'rejected');
    assert.equal(runCalls, 0);

    const midAbort = new AbortController();
    const gateway2 = new EffectGateway(
        {
            runFinite: async () => {
                runCalls += 1;
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('not used');
            },
        },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => {
                midAbort.abort();
                return true;
            },
        },
    );
    const res2 = await gateway2.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench',
            site: 'demo.local',
            operation: 'migrate',
            executable: 'bench',
            argv: ['--site', 'demo.local', 'migrate'],
            summary: 'Migrate',
        },
        midAbort.signal,
    );
    assert.equal(res2.status, 'rejected');
    assert.equal(runCalls, 0);
});

test('EffectGateway separates start vs watch slots, cleans up self-exited children, and streams redacted output', async () => {
    const exitHooks = new Map<string, () => void>();
    const aliveMap = new Map<string, boolean>();
    let seq = 1;
    const executor: EffectExecutor = {
        async runFinite() {
            return { exitCode: 0 };
        },
        spawnProcessGroup(_req, onChunk): ProcessGroupHandle {
            const id = `pg-${seq++}`;
            aliveMap.set(id, true);
            onChunk('booting with api_secret=topsecret123\n');
            return {
                id,
                pid: 4000 + seq,
                isOwned: true,
                isAlive: () => aliveMap.get(id) === true,
                onExit: (fn) => {
                    exitHooks.set(id, fn);
                },
                async stop() {
                    aliveMap.set(id, false);
                    return { exited: true };
                },
            };
        },
    };
    const gw = new EffectGateway(executor, { confirmTier2: async () => true, isWorkspaceTrusted: () => true });

    const outputs: string[] = [];
    let exitedCount = 0;
    const srv = await gw.startProcessGroup(
        { hostId: 'local', benchRoot: '/bench', operation: 'start', executable: 'bench', argv: ['start'] },
        { onOutput: (c) => outputs.push(c), onExit: () => (exitedCount += 1) },
    );
    assert.equal(srv.status, 'running');
    assert.ok(outputs.some((o) => o.includes('[REDACTED]') && !o.includes('topsecret123')));
    assert.equal(gw.isProcessGroupAlive(srv.groupId!), true);

    const watch = await gw.startProcessGroup({
        hostId: 'local',
        benchRoot: '/bench',
        operation: 'watch',
        executable: 'bench',
        argv: ['watch'],
    });
    assert.equal(watch.status, 'running');
    assert.equal(gw.listManagedProcessGroups().length, 2);

    aliveMap.set(srv.groupId!, false);
    exitHooks.get(srv.groupId!)?.();
    assert.equal(exitedCount, 1);
    assert.equal(gw.isProcessGroupAlive(srv.groupId!), false);
    assert.equal(gw.listManagedProcessGroups().length, 1);

    const srv2 = await gw.startProcessGroup({
        hostId: 'local',
        benchRoot: '/bench',
        operation: 'start',
        executable: 'bench',
        argv: ['start'],
    });
    assert.equal(srv2.status, 'running');
});

test('EffectGateway alreadyConfirmed skips repeat modal, streams redacted live output, and tryAcquireBenchLock prevents overlapping mutating effects', async () => {
    let confirmCalls = 0;
    const streamed: string[] = [];
    const gateway = new EffectGateway(
        {
            runFinite: async (_req, _sig, onChunk) => {
                onChunk('line 1 api_secret=topsecret123\nline 2 ok\n');
                return { exitCode: 0 };
            },
            spawnProcessGroup: () => {
                throw new Error('unused');
            },
        },
        {
            isWorkspaceTrusted: () => true,
            confirmTier2: async () => {
                confirmCalls += 1;
                return true;
            },
        },
    );

    const res = await gateway.executeFinite(
        {
            hostId: 'local',
            benchRoot: '/tmp/bench-lock',
            site: 'site1.local',
            operation: 'run-tests',
            executable: 'bench',
            argv: ['--site', 'site1.local', 'run-tests', '--app', 'demo'],
            alreadyConfirmed: true,
        },
        undefined,
        (chunk) => streamed.push(chunk),
    );
    assert.equal(res.status, 'succeeded');
    assert.equal(confirmCalls, 0);
    assert.ok(streamed.join('').includes('line 2 ok'));
    assert.ok(!streamed.join('').includes('topsecret123'), 'Streamed live output must redact secrets');

    const release = gateway.tryAcquireBenchLock('local', '/tmp/bench-lock');
    assert.ok(release);
    assert.equal(gateway.tryAcquireBenchLock('local', '/tmp/bench-lock'), undefined);

    const blocked = await gateway.executeFinite({
        hostId: 'local',
        benchRoot: '/tmp/bench-lock',
        site: 'site1.local',
        operation: 'migrate',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'migrate'],
        alreadyConfirmed: true,
    });
    assert.equal(blocked.status, 'busy');

    release!();
    const afterRelease = await gateway.executeFinite({
        hostId: 'local',
        benchRoot: '/tmp/bench-lock',
        site: 'site1.local',
        operation: 'migrate',
        executable: 'bench',
        argv: ['--site', 'site1.local', 'migrate'],
        alreadyConfirmed: true,
    });
    assert.equal(afterRelease.status, 'succeeded');
});

test('RedactedOutputRing buffers partial lines across chunk boundaries before redacting', () => {
    const outRing = new RedactedOutputRing();
    outRing.append('Authorization: Bearer ');
    outRing.append('split_bearer_token_abc\n');
    const outText = outRing.toString();
    assert.ok(!outText.includes('split_bearer_token_abc'), `split secret leaked in RedactedOutputRing: ${outText}`);
});
