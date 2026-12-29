import assert from 'node:assert/strict';
import test from 'node:test';
import { createTimedBatcher, mapWithConcurrency } from '../../src/testing/testPerfUtils.ts';

test('createTimedBatcher coalesces burst pushes and flushes immediately on flushNow without leaking timers', async () => {
    const batches: string[][] = [];
    const batcher = createTimedBatcher<string>(30, (items) => {
        batches.push(items);
    });

    batcher.push('a');
    batcher.push('b');
    batcher.push('c');
    assert.equal(batches.length, 0);

    await new Promise((r) => setTimeout(r, 50));
    assert.deepEqual(batches, [['a', 'b', 'c']]);

    batcher.push('d');
    batcher.push('e');
    batcher.flushNow();
    assert.deepEqual(batches, [
        ['a', 'b', 'c'],
        ['d', 'e'],
    ]);

    batcher.push('ignored-after-dispose');
    batcher.dispose();
    await new Promise((r) => setTimeout(r, 50));
    assert.equal(batches.length, 2);
});

test('mapWithConcurrency bounds active workers and preserves item order', async () => {
    let active = 0;
    let peak = 0;
    const inputs = Array.from({ length: 40 }, (_, i) => i);

    const results = await mapWithConcurrency(inputs, 6, async (n) => {
        active += 1;
        peak = Math.max(peak, active);
        await new Promise((r) => setTimeout(r, 2));
        active -= 1;
        return n * 2;
    });

    assert.ok(peak <= 6, `Expected peak concurrency <= 6, got ${peak}`);
    assert.ok(peak >= 2, `Expected concurrent execution, got peak ${peak}`);
    assert.deepEqual(
        results,
        inputs.map((n) => n * 2),
    );
});
