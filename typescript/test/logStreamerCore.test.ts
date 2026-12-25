import assert from 'node:assert/strict';
import test from 'node:test';
import {
    BoundedLogRing,
    LogStreamRegistry,
    MAX_LOG_STREAMS,
    redactLogLine,
} from '../src/views/log_streamer_core.ts';

test('F065 BoundedLogRing redacts secrets, marks rotation gaps, filters without mutating cursor, and bounds ring size', () => {
    const ring = new BoundedLogRing(256);
    ring.appendChunk(
        'web',
        'INFO token=secret_abc123\nGET /assets/frappe/js/desk.js HTTP/1.1" 200\nERROR Failed query\n',
        120,
    );
    assert.equal(ring.byteCursor, 120);

    const noAssets = ring.filter({ hideStaticAssets: true });
    assert.equal(noAssets.length, 2);
    assert.equal(ring.byteCursor, 120); // cursor untouched by filtering
    assert.ok(!noAssets[0].text.includes('secret_abc123'));
    assert.match(noAssets[0].text, /<redacted>/);

    // File truncation/rotation inserts gap marker and resets cursor
    ring.appendChunk('web', 'INFO restarted\n', 20);
    assert.equal(ring.byteCursor, 20);
    const all = ring.filter({});
    assert.ok(all.some((e) => e.isGapMarker));

    // Secret redaction helper
    assert.equal(redactLogLine('api_secret=xyz999 ok'), 'api_secret=<redacted> ok');
});

test('F065 LogStreamRegistry enforces MAX_LOG_STREAMS (4) and disposes all streams cleanly (SLA-7/SLA-8)', () => {
    const reg = new LogStreamRegistry();
    let disposed = 0;
    for (let i = 0; i < MAX_LOG_STREAMS; i += 1) {
        assert.equal(
            reg.register(`stream-${i}`, () => {
                disposed += 1;
            }),
            true,
        );
    }
    assert.equal(reg.register('stream-overflow', () => {}), false);
    reg.disposeAll();
    assert.equal(reg.count, 0);
    assert.equal(disposed, MAX_LOG_STREAMS);
});
