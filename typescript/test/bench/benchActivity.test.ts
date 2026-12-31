import assert from 'node:assert/strict';
import test from 'node:test';
import { ActivityRing, MAX_ACTIVITY_ENTRIES } from '../../src/views/bench_dashboard/activity.ts';

test('ActivityRing bounds retained entries at 20 and orders newest first', () => {
    const ring = new ActivityRing();
    assert.equal(MAX_ACTIVITY_ENTRIES, 20);

    for (let i = 1; i <= 25; i += 1) {
        const id = ring.start(`Op ${i}`, { site: 'dev.local' });
        ring.finish(id, 'succeeded', `Done ${i}`);
    }

    const items = ring.list();
    assert.equal(items.length, 20);
    assert.equal(items[0].label, 'Op 25');
    assert.equal(items[19].label, 'Op 6');
});

test('ActivityRing tracks running -> finished transitions, duration, and follow-up actions', () => {
    let clock = 1000;
    const ring = new ActivityRing({ now: () => clock });

    const id = ring.start('Create App (my_app)', { site: 'dev.local' });
    const running = ring.list()[0];
    assert.equal(running.status, 'running');
    assert.equal(running.durationMs, undefined);

    clock = 4250;
    ring.finish(id, 'succeeded', 'Created app my_app', {
        followUp: { label: 'Install on dev.local', action: { kind: 'installApp', site: 'dev.local', app: 'my_app' } },
    });

    const finished = ring.list()[0];
    assert.equal(finished.status, 'succeeded');
    assert.equal(finished.durationMs, 3250);
    assert.equal(finished.detail, 'Created app my_app');
    assert.equal(finished.followUp?.label, 'Install on dev.local');
});

test('ActivityRing ignores unknown finish ids cleanly', () => {
    const ring = new ActivityRing();
    ring.finish('non-existent', 'failed', 'oops');
    assert.equal(ring.list().length, 0);
});
