import assert from 'node:assert/strict';
import test from 'node:test';
import {
    createDefaultCompositeLegend,
    decideProviderRegistration,
    decodeSemanticTokens,
    encodeSemanticTokens,
    extendCompositeLegend,
    FRAPPE_OVERLAY_SENTINEL_MODIFIER,
    isFrappeCompositeLegend,
    MAX_SEMANTIC_TOKEN_MODIFIERS,
    mergeSemanticTokenSpans,
    normalizeFrappeTokens,
    type SemanticTokensLegendLike,
} from '../../src/semantic/semanticTokensCore.ts';

test('decodeSemanticTokens preserves Pylance custom types and modifiers accurately', () => {
    const pylanceLegend: SemanticTokensLegendLike = {
        tokenTypes: ['class', 'selfParameter', 'function', 'magicFunction', 'variable'],
        tokenModifiers: ['declaration', 'async', 'builtin', 'typeHint'],
    };

    // Line 0: char 4 len 8 magicFunction (declaration)
    // Line 0: char 13 len 4 selfParameter (no mods)
    // Line 2: char 8 len 6 function (declaration | async)
    const raw = new Uint32Array([0, 4, 8, 3, 1 << 0, 0, 9, 4, 1, 0, 2, 8, 6, 2, (1 << 0) | (1 << 1)]);

    const decoded = decodeSemanticTokens(raw, pylanceLegend);
    assert.deepEqual(decoded, [
        { line: 0, startChar: 4, length: 8, tokenType: 'magicFunction', modifiers: ['declaration'] },
        { line: 0, startChar: 13, length: 4, tokenType: 'selfParameter', modifiers: [] },
        { line: 2, startChar: 8, length: 6, tokenType: 'function', modifiers: ['declaration', 'async'] },
    ]);
});

test('mergeSemanticTokenSpans keeps all Pylance tokens and layers Frappe string tokens cleanly', () => {
    const compositeLegend = createDefaultCompositeLegend();
    const pylanceSpans = [
        { line: 4, startChar: 4, length: 3, tokenType: 'variable', modifiers: ['declaration'] },
        { line: 4, startChar: 10, length: 6, tokenType: 'module', modifiers: [] },
        { line: 4, startChar: 17, length: 7, tokenType: 'function', modifiers: [] },
        { line: 4, startChar: 42, length: 4, tokenType: 'parameter', modifiers: [] },
    ];
    const frappeSpans = normalizeFrappeTokens([
        { line: 4, char: 26, length: 13, type: 'frappeDocType', modifiers: [], mode: 'overlay' },
    ]);

    const merged = mergeSemanticTokenSpans(pylanceSpans, frappeSpans);
    assert.deepEqual(
        merged.map((m) => [m.startChar, m.length, m.tokenType]),
        [
            [4, 3, 'variable'],
            [10, 6, 'module'],
            [17, 7, 'function'],
            [26, 13, 'frappeDocType'],
            [42, 4, 'parameter'],
        ],
    );

    const encoded = encodeSemanticTokens(merged, compositeLegend);
    const roundtripped = decodeSemanticTokens(encoded, compositeLegend);
    assert.deepEqual(roundtripped, merged);
});

test('augment mode preserves Pylance tokenType and unions Frappe modifiers on top', () => {
    const pylanceSpans = [
        { line: 2, startChar: 10, length: 11, tokenType: 'function', modifiers: ['declaration', 'async'] },
    ];
    const frappeSpans = normalizeFrappeTokens([
        {
            line: 2,
            char: 10,
            length: 11,
            type: 'function',
            modifiers: ['declaration', 'frappeWhitelisted', 'frappeGuest'],
            mode: 'augment',
        },
        // When Pylance has no token on line 5, augment falls back to Frappe tokenType
        {
            line: 5,
            char: 4,
            length: 9,
            type: 'frappeField',
            modifiers: ['frappeCustom'],
            mode: 'augment',
        },
    ]);

    const merged = mergeSemanticTokenSpans(pylanceSpans, frappeSpans);
    assert.deepEqual(merged, [
        {
            line: 2,
            startChar: 10,
            length: 11,
            tokenType: 'function',
            modifiers: ['declaration', 'async', 'frappeWhitelisted', 'frappeGuest'],
        },
        {
            line: 5,
            startChar: 4,
            length: 9,
            tokenType: 'frappeField',
            modifiers: ['frappeCustom'],
        },
    ]);
});

test('overlay mode splits enclosing base span cleanly without overlaps or negative deltas', () => {
    const compositeLegend = createDefaultCompositeLegend();
    // Suppose an upstream provider emitted a single string token covering quotes [15..30)
    const baseSpans = [{ line: 1, startChar: 15, length: 15, tokenType: 'string', modifiers: ['readonly'] }];
    // Frappe highlights inner DocType name [16..29)
    const frappeSpans = normalizeFrappeTokens([
        { line: 1, char: 16, length: 13, type: 'frappeDocType', modifiers: [], mode: 'overlay' },
    ]);

    const merged = mergeSemanticTokenSpans(baseSpans, frappeSpans);
    assert.deepEqual(merged, [
        { line: 1, startChar: 15, length: 1, tokenType: 'string', modifiers: ['readonly'] },
        { line: 1, startChar: 16, length: 13, tokenType: 'frappeDocType', modifiers: [] },
        { line: 1, startChar: 29, length: 1, tokenType: 'string', modifiers: ['readonly'] },
    ]);

    const encoded = encodeSemanticTokens(merged, compositeLegend);
    assert.equal(encoded.length, 15);
    assert.deepEqual(decodeSemanticTokens(encoded, compositeLegend), merged);
});

test('fallback mode never overrides an existing Pylance span and fills empty spans', () => {
    const baseSpans = [{ line: 0, startChar: 5, length: 10, tokenType: 'property', modifiers: [] }];
    const frappeSpans = normalizeFrappeTokens([
        { line: 0, char: 5, length: 10, type: 'frappeField', modifiers: ['frappeCustom'], mode: 'fallback' },
        { line: 0, char: 20, length: 6, type: 'frappeField', modifiers: [], mode: 'fallback' },
    ]);

    const merged = mergeSemanticTokenSpans(baseSpans, frappeSpans);
    assert.deepEqual(merged, [
        { line: 0, startChar: 5, length: 10, tokenType: 'property', modifiers: [] },
        { line: 0, startChar: 20, length: 6, tokenType: 'frappeField', modifiers: [] },
    ]);
});

test('extendCompositeLegend absorbs new upstream tokens while bounding modifier bitmask size', () => {
    const base = createDefaultCompositeLegend();
    assert.equal(isFrappeCompositeLegend(base), true);
    assert.ok(base.tokenModifiers.includes(FRAPPE_OVERLAY_SENTINEL_MODIFIER));

    const extraMods = Array.from({ length: 20 }, (_, i) => `futureMod${i}`);
    const extended = extendCompositeLegend(base, {
        tokenTypes: ['class', 'futurePylanceType'],
        tokenModifiers: extraMods,
    });
    assert.equal(extended.changed, true);
    assert.ok(extended.legend.tokenTypes.includes('futurePylanceType'));
    assert.ok(extended.legend.tokenModifiers.length <= MAX_SEMANTIC_TOKEN_MODIFIERS);
});

test('decideProviderRegistration handles Pylance, BasedPyright full-only, restart reclaim, and off modes', () => {
    // Pylance active with range support -> register on top
    assert.equal(
        decideProviderRegistration({
            enabled: true,
            mode: 'auto',
            isOurFullLegend: false,
            hasUpstreamFullLegend: true,
            hasUpstreamRangeLegend: true,
        }),
        'ensure_registered',
    );

    // Already on top -> keep active without churn
    assert.equal(
        decideProviderRegistration({
            enabled: true,
            mode: 'auto',
            isOurFullLegend: true,
            hasUpstreamFullLegend: false,
            hasUpstreamRangeLegend: true,
        }),
        'keep_active',
    );

    // Full-only upstream server (no range support, e.g. BasedPyright) -> yield rather than clobbering
    assert.equal(
        decideProviderRegistration({
            enabled: true,
            mode: 'auto',
            isOurFullLegend: false,
            hasUpstreamFullLegend: true,
            hasUpstreamRangeLegend: false,
        }),
        'yield_to_upstream',
    );

    // No upstream semantic token provider (vanilla Pyright / Ruff) -> register cleanly
    assert.equal(
        decideProviderRegistration({
            enabled: true,
            mode: 'auto',
            isOurFullLegend: false,
            hasUpstreamFullLegend: false,
            hasUpstreamRangeLegend: false,
        }),
        'ensure_registered',
    );

    // Explicit frappeOnly overrides full-only upstream
    assert.equal(
        decideProviderRegistration({
            enabled: true,
            mode: 'frappeOnly',
            isOurFullLegend: false,
            hasUpstreamFullLegend: true,
            hasUpstreamRangeLegend: false,
        }),
        'ensure_registered',
    );

    // Disabled -> unregister
    assert.equal(
        decideProviderRegistration({
            enabled: false,
            mode: 'auto',
            isOurFullLegend: true,
            hasUpstreamFullLegend: false,
            hasUpstreamRangeLegend: true,
        }),
        'unregister',
    );
});

test('dense overlays keep upstream modifiers and round-trip without overlap', () => {
    const legend = createDefaultCompositeLegend();
    const base = Array.from({ length: 4000 }, (_, i) => ({
        line: 0,
        startChar: 5 * i,
        length: 3,
        tokenType: 'property',
        modifiers: ['readonly'],
    }));
    const overlay = base.map((span) => ({
        ...span,
        tokenType: 'frappeField',
        modifiers: ['frappeCustom'],
        mergeMode: 'overlay' as const,
    }));
    const merged = mergeSemanticTokenSpans(base, overlay);
    assert.equal(merged.length, 4000);
    assert.ok(merged.every((span, i) => span.tokenType === 'frappeField' && span.startChar === i * 5));
    assert.deepEqual(merged[0].modifiers, ['readonly', 'frappeCustom']);
    assert.deepEqual(decodeSemanticTokens(encodeSemanticTokens(merged, legend), legend), merged);
});

test('invalid positions do not produce wrapped delta tokens', () => {
    const invalid = [NaN, Infinity, -1, 1.5].map((char) => ({ line: 0, char, length: 1, type: 'property' }));
    assert.deepEqual(normalizeFrappeTokens(invalid), []);
});
