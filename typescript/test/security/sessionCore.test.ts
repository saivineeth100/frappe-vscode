import assert from 'node:assert/strict';
import test from 'node:test';
import {
    MAX_RESIDENT_ENGINES_PER_HOST,
    SessionManager,
    WatcherBatcher,
    buildSiteKey,
    type SessionDescriptor,
} from '../../src/common/session.ts';
import {
    ProtocolClient,
    isGenerationCurrent,
    validateBenchDetectedPayload,
    validateEditorContextChangedPayload,
    validateMcpReadyPayload,
    validatePagedResponse,
    type ProtocolTransport,
} from '../../src/common/protocol.ts';

test('SessionManager reuses compatible session and enforces 2-engine cap (SLA-3)', () => {
    const manager = new SessionManager();
    const s1 = manager.acquireSession({
        hostId: 'local',
        canonicalRoot: '/benches/bench-a',
        mode: 'bench',
        interpreterPath: '/benches/bench-a/env/bin/python',
    });
    assert.equal(s1.reused, false);
    assert.equal(s1.session.epoch, 1);

    // Identical root + interpreter + host reuses the existing session without incrementing engine count
    const s1Again = manager.acquireSession({
        hostId: 'local',
        canonicalRoot: '/benches/bench-a',
        mode: 'bench',
        interpreterPath: '/benches/bench-a/env/bin/python',
    });
    assert.equal(s1Again.reused, true);
    assert.equal(s1Again.session.id, s1.session.id);
    assert.equal(manager.listActiveSessions().length, 1);

    // Second distinct bench is admitted up to MAX_RESIDENT_ENGINES_PER_HOST (2)
    const s2 = manager.acquireSession({
        hostId: 'local',
        canonicalRoot: '/benches/bench-b',
        mode: 'bench',
        interpreterPath: '/benches/bench-b/env/bin/python',
    });
    assert.equal(s2.reused, false);
    assert.equal(manager.listActiveSessions().length, MAX_RESIDENT_ENGINES_PER_HOST);

    // Third distinct bench is rejected with explicit busy error (no silent eviction)
    assert.throws(
        () =>
            manager.acquireSession({
                hostId: 'local',
                canonicalRoot: '/benches/bench-c',
                mode: 'bench',
                interpreterPath: '/benches/bench-c/env/bin/python',
            }),
        /resident engine limit/i,
    );
});

test('SessionManager site switch bumps epoch strictly editor-scoped without running bench use', () => {
    const manager = new SessionManager();
    const { session } = manager.acquireSession({
        hostId: 'local',
        canonicalRoot: '/benches/bench-a',
        mode: 'bench',
        interpreterPath: '/benches/bench-a/env/bin/python',
    });
    manager.updateDiscoveredSites(session.id, ['site1.local', 'site2.local'], 'site1.local');
    const initialEpoch = manager.getSession(session.id)!.epoch;

    const switched = manager.selectSite(session.id, 'site2.local');
    assert.equal(switched.ok, true);
    assert.equal(switched.session.activeSite, 'site2.local');
    assert.equal(switched.session.cliDefaultSite, 'site1.local');
    assert.equal(switched.session.epoch, initialEpoch + 1);
    assert.equal(switched.session.siteKey, buildSiteKey('local', '/benches/bench-a', 'site2.local'));

    // Unknown site is rejected and preserves current selection
    const rejected = manager.selectSite(session.id, 'nonexistent.local');
    assert.equal(rejected.ok, false);
    assert.equal(manager.getSession(session.id)!.activeSite, 'site2.local');

    // Disappearing active site transitions to unavailable rather than silently switching
    manager.updateDiscoveredSites(session.id, ['site1.local'], 'site1.local');
    const afterDisappear = manager.getSession(session.id)!;
    assert.equal(afterDisappear.activeSite, undefined);
    assert.equal(afterDisappear.siteState, 'unavailable');
});

test('SessionManager drain revokes active epochs, denies new work, and waits for cleanup (SLA-8)', async () => {
    const manager = new SessionManager();
    const { session } = manager.acquireSession({
        hostId: 'local',
        canonicalRoot: '/benches/bench-a',
        mode: 'bench',
        interpreterPath: '/benches/bench-a/env/bin/python',
    });
    let drained = false;
    manager.registerCleanup(session.id, async () => {
        await new Promise((resolve) => setTimeout(resolve, 15));
        drained = true;
    });

    const epochBefore = session.epoch;
    await manager.drainAll();
    assert.equal(drained, true);
    assert.equal(manager.listActiveSessions().length, 0);
    assert.equal(manager.isEpochCurrent(session.id, epochBefore), false);
    assert.throws(
        () =>
            manager.acquireSession({
                hostId: 'local',
                canonicalRoot: '/benches/bench-a',
                mode: 'bench',
                interpreterPath: '/benches/bench-a/env/bin/python',
            }),
        /draining|disposed/i,
    );
});

test('WatcherBatcher coalesces bursts, deduplicates change/delete, ignores denylisted paths, and flushes cleanly', async () => {
    const batches: Array<{ changed: string[]; deleted: string[] }> = [];
    const batcher = new WatcherBatcher('/benches/bench-a', (changed, deleted) => batches.push({ changed, deleted }), {
        debounceMs: 25,
        maxWaitMs: 80,
    });

    batcher.recordChange('/benches/bench-a/apps/my_app/my_app/hooks.py');
    batcher.recordChange('/benches/bench-a/apps/my_app/my_app/hooks.py');
    batcher.recordChange('/benches/bench-a/env/lib/python3.12/site-packages/foo.py');
    batcher.recordChange('/benches/bench-a/apps/my_app/.git/HEAD');
    batcher.recordDelete('/benches/bench-a/apps/my_app/my_app/old.py');
    batcher.recordChange('/benches/bench-a/apps/my_app/my_app/old.py');
    batcher.recordDelete('/benches/bench-a/apps/my_app/my_app/removed.py');

    await new Promise((resolve) => setTimeout(resolve, 50));
    assert.equal(batches.length, 1);
    assert.deepEqual(batches[0].changed.sort(), [
        '/benches/bench-a/apps/my_app/my_app/hooks.py',
        '/benches/bench-a/apps/my_app/my_app/old.py',
    ]);
    assert.deepEqual(batches[0].deleted, ['/benches/bench-a/apps/my_app/my_app/removed.py']);

    // Dispose cancels pending timer with zero trailing flushes
    batcher.recordChange('/benches/bench-a/apps/my_app/my_app/after.py');
    batcher.dispose();
    await new Promise((resolve) => setTimeout(resolve, 50));
    assert.equal(batches.length, 1);
});

test('ProtocolClient validates DTOs and rejects stale generations and cancelled requests', async () => {
    let currentGen = 1;
    const calls: string[] = [];
    const transport: ProtocolTransport = {
        isRunning: () => true,
        async sendRequest<T>(method: string, _params: unknown): Promise<T> {
            calls.push(method);
            await new Promise((resolve) => setTimeout(resolve, 20));
            return { items: [{ id: 1 }], total: 1, nextCursor: null } as unknown as T;
        },
        sendNotification() {
            // no-op
        },
    };

    const client = new ProtocolClient(transport, () => currentGen);
    assert.equal(isGenerationCurrent(1, 1), true);
    assert.equal(isGenerationCurrent(1, 2), false);

    // Valid request at current generation succeeds
    const ok = await client.request(
        'frappe/get_data',
        { page: 1 },
        {
            expectedGeneration: 1,
            validate: validatePagedResponse,
        },
    );
    assert.equal(ok.status, 'ok');
    assert.equal(ok.data.items.length, 1);

    const pagedFromCounts = validatePagedResponse({
        items: [{ name: 'User' }],
        counts: { total: 42, returned: 1, remaining: 41 },
        nextCursor: 'c2',
    });
    assert.equal(pagedFromCounts.total, 42);
    assert.equal(pagedFromCounts.nextCursor, 'c2');

    // Generation bump mid-flight discards stale response
    const pending = client.request(
        'frappe/get_data',
        { page: 2 },
        {
            expectedGeneration: 1,
            validate: validatePagedResponse,
        },
    );
    currentGen = 2;
    const stale = await pending;
    assert.equal(stale.status, 'stale');

    // Explicit AbortSignal cancels request
    const ac = new AbortController();
    const abortedPromise = client.request(
        'frappe/get_data',
        { page: 3 },
        {
            expectedGeneration: 2,
            signal: ac.signal,
            validate: validatePagedResponse,
        },
    );
    ac.abort();
    const aborted = await abortedPromise;
    assert.equal(aborted.status, 'cancelled');

    // Typed payload validators reject malformed data and normalize valid data
    const benchPayload = validateBenchDetectedPayload({
        isBenchWorkspace: true,
        mode: 'bench',
        benchRoot: '/benches/bench-a',
        defaultSite: 'site1.local',
        availableSites: ['site1.local', 123],
        apps: [{ name: 'frappe', version: '15.0.0' }, { invalid: true }],
    });
    assert.equal(benchPayload.isBenchWorkspace, true);
    assert.deepEqual(benchPayload.availableSites, ['site1.local']);
    assert.equal(benchPayload.apps.length, 1);

    const ctxPayload = validateEditorContextChangedPayload({
        apps: ['frappe', 'erpnext'],
        source: 'site',
    });
    assert.deepEqual(ctxPayload.apps, ['frappe', 'erpnext']);
    assert.equal(ctxPayload.source, 'site');

    const mcpPayload = validateMcpReadyPayload({
        url: 'http://127.0.0.1:8765/mcp',
        token: 'secret-token',
        port: 8765,
        benchRoot: '/benches/bench-a',
        apps: [{ name: 'frappe', version: '15.0.0' }, { name: 'erpnext' }],
        version: '0.1.0',
    });
    assert.equal(mcpPayload?.port, 8765);
    assert.equal(mcpPayload?.benchRoot, '/benches/bench-a');
    assert.deepEqual(mcpPayload?.apps, [{ name: 'frappe', version: '15.0.0' }, { name: 'erpnext' }]);
    assert.equal(mcpPayload?.version, '0.1.0');
    assert.equal(validateMcpReadyPayload({ url: 'http://example.com' }), undefined);

    // Type-check SessionDescriptor export
    const desc: SessionDescriptor = {
        hostId: 'local',
        canonicalRoot: '/benches/bench-a',
        mode: 'bench',
        interpreterPath: '/usr/bin/python3',
    };
    assert.equal(desc.mode, 'bench');
    assert.ok(calls.length >= 2);
});
