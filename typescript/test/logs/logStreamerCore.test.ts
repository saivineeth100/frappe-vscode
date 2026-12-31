import assert from 'node:assert/strict';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import test from 'node:test';
import {
    BoundedLogRing,
    isAllowedBenchLogFile,
    LogStreamRegistry,
    mapTracebackPathToLocal,
    MAX_LOG_STREAMS,
    parseTracebackLinks,
    readBoundedLogChunk,
    redactLogLine,
} from '../../src/views/log_streamer_core.ts';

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

test('log_streamer_core enforces bench logs boundary and maps container traceback paths', () => {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-log-core-'));
    try {
        const bench = path.join(tmp, 'bench');
        const logsDir = path.join(bench, 'logs');
        const siteLogsDir = path.join(bench, 'sites', 'site1.local', 'logs');
        const appFile = path.join(bench, 'apps', 'my_app', 'my_app', 'api.py');
        const outsideFile = path.join(tmp, 'outside.py');
        fs.mkdirSync(logsDir, { recursive: true });
        fs.mkdirSync(siteLogsDir, { recursive: true });
        fs.mkdirSync(path.dirname(appFile), { recursive: true });

        const webLog = path.join(logsDir, 'web.error.log');
        const siteLog = path.join(siteLogsDir, 'web.error.log');
        const cfgFile = path.join(bench, 'sites', 'site_config.json');
        fs.writeFileSync(webLog, 'err\n');
        fs.writeFileSync(siteLog, 'err\n');
        fs.writeFileSync(cfgFile, '{}');
        fs.writeFileSync(appFile, 'def ok(): pass\n');
        fs.writeFileSync(outsideFile, 'secret\n');

        assert.equal(isAllowedBenchLogFile(webLog, bench), true);
        assert.equal(isAllowedBenchLogFile(siteLog, bench), false);
        assert.equal(isAllowedBenchLogFile(cfgFile, bench), false);

        const spans = parseTracebackLinks('  File "/home/frappe/bench-data/apps/my_app/my_app/api.py", line 42, in ok');
        assert.equal(spans.length, 1);
        assert.equal(spans[0].lineNumber, 42);

        const mapped = mapTracebackPathToLocal(spans[0].rawPath, bench, [
            { name: 'my_app', path: path.join(bench, 'apps', 'my_app') },
        ]);
        assert.equal(mapped, appFile);
        assert.equal(mapTracebackPathToLocal(outsideFile, bench, []), undefined);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});

test('log_streamer_core redacts JSON cookies, buffers partial lines, survives ring wraparound, and steps back UTF-8 boundaries', () => {
    const jsonLine = '{"cookie": "sid=super_secret_sid", "Set-Cookie": "sid=other_secret"}';
    const redactedJson = redactLogLine(jsonLine);
    assert.ok(!redactedJson.includes('super_secret_sid'));
    assert.ok(!redactedJson.includes('other_secret'));

    const redacted = redactLogLine('db_password=supersecret client_secret="abc" access_token=tok123');
    assert.doesNotMatch(redacted, /supersecret|abc|tok123/);
    assert.match(redacted, /db_password=<redacted>/);
    assert.match(redacted, /client_secret=<redacted>/);
    assert.match(redacted, /access_token=<redacted>/);

    const partialRing = new BoundedLogRing();
    const p1 = 'INFO auth header password=';
    const p2 = 'top_secret_pw_999\n';
    partialRing.appendChunk('web', p1, Buffer.byteLength(p1, 'utf8'));
    partialRing.appendChunk('web', p2, Buffer.byteLength(p1 + p2, 'utf8'));
    const joined = partialRing
        .filter({ process: 'web' })
        .map((e) => e.text)
        .join('\n');
    assert.ok(!joined.includes('top_secret_pw_999'));
    assert.ok(joined.includes('<redacted>'));

    const ring = new BoundedLogRing(120);
    let lastSeq = 0;
    for (let i = 0; i < 15; i += 1) {
        ring.appendChunk('web', `ERROR req-${i} ${'x'.repeat(30)}\n`, (i + 1) * 45);
        const fresh = ring.filter({ process: 'web', severities: ['ERROR', 'CRITICAL'], afterSeq: lastSeq });
        assert.equal(fresh.length, 1);
        lastSeq = fresh[fresh.length - 1].seq;
    }

    ring.pushGapMarker('web', '--- rotated ---', { resetCursor: true });
    ring.appendChunk('web', 'CRITICAL req-99 fatal crash\nINFO req-99 ignored\n', 48);
    const filtered = ring.filter({
        process: 'web',
        severities: ['ERROR', 'CRITICAL'],
        correlation: 'req-99',
        afterSeq: lastSeq,
    });
    assert.equal(filtered.filter((e) => e.isGapMarker).length, 1);
    assert.equal(filtered.filter((e) => !e.isGapMarker).length, 1);
    assert.match(filtered[1].text, /CRITICAL req-99/);

    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frappe-utf8-'));
    try {
        const logFile = path.join(tmp, 'web.log');
        const content = 'A'.repeat(5) + '€€€' + 'B'.repeat(4);
        fs.writeFileSync(logFile, content, 'utf8');
        const c1 = readBoundedLogChunk(logFile, 0, 6);
        assert.equal(c1.text, 'AAAAA');
        assert.equal(c1.nextOffset, 5);
        assert.equal(c1.hasMore, true);
        assert.ok(!c1.text.includes('\uFFFD'));
        const c2 = readBoundedLogChunk(logFile, c1.nextOffset, 64);
        assert.equal(c2.text, '€€€BBBB');
        assert.equal(c2.hasMore, false);
    } finally {
        fs.rmSync(tmp, { recursive: true, force: true });
    }
});
