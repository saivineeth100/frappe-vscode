import assert from 'node:assert/strict';
import test from 'node:test';
import { BoundedLogRing, LogStreamRegistry, MAX_LOG_STREAMS, redactLogLine } from '../src/views/log_streamer_core.ts';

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
    assert.equal(
        reg.register('stream-overflow', () => {}),
        false,
    );
    reg.disposeAll();
    assert.equal(reg.count, 0);
    assert.equal(disposed, MAX_LOG_STREAMS);
});

test('F065 redactLogLine preserves key when value equals key, handles Bearer tokens, quoted values, cookies, and secret', () => {
    assert.equal(redactLogLine('password=password'), 'password=<redacted>');
    assert.equal(redactLogLine('Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.tok'), 'Authorization: Bearer <redacted>');
    assert.equal(redactLogLine('Authorization: token key123:sec456'), 'Authorization: token <redacted>');
    assert.equal(redactLogLine('password="my secret with spaces" ok'), 'password=<redacted> ok');
    assert.equal(redactLogLine("secret='top secret val' next"), 'secret=<redacted> next');
    assert.equal(redactLogLine('Cookie: sid=abc123; user_id=Admin'), 'Cookie: <redacted>');
    assert.equal(redactLogLine('Set-Cookie: sid=xyz789; HttpOnly'), 'Set-Cookie: <redacted>');
});

test('F065 BoundedLogRing advances byteCursor only by bytes actually consumed on >64KiB or multi-byte UTF-8 chunks', () => {
    const ring = new BoundedLogRing();
    // Create a multi-byte UTF-8 chunk > 64 KiB
    const multiByteLine = 'INFO café 🚀 ' + 'é'.repeat(40) + '\n';
    const bigChunk = multiByteLine.repeat(1000); // > 90 KiB UTF-8
    const totalFileSize = Buffer.byteLength(bigChunk, 'utf8');
    assert.ok(totalFileSize > 65536);

    const consumed = ring.appendChunk('web', bigChunk, totalFileSize);
    assert.ok(consumed > 0 && consumed <= 65536, `Expected <= 65536 bytes consumed, got ${consumed}`);
    // Cursor MUST advance only by bytes consumed, NOT jump to totalFileSize silently dropping data
    assert.equal(ring.byteCursor, consumed);
    assert.ok(ring.byteCursor < totalFileSize);
});
