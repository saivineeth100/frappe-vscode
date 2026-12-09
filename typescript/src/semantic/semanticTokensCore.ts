export type SemanticMergeMode = 'overlay' | 'augment' | 'fallback';

export type SemanticHighlightingMode = 'auto' | 'frappeOnly' | 'off';

export interface SemanticTokensLegendLike {
    readonly tokenTypes: readonly string[];
    readonly tokenModifiers: readonly string[];
}

export interface DecodedSemanticSpan {
    readonly line: number;
    readonly startChar: number;
    readonly length: number;
    readonly tokenType: string;
    readonly modifiers: readonly string[];
}

export interface FrappeSemanticTokenDto {
    readonly line: number;
    readonly char: number;
    readonly length: number;
    readonly type: string;
    readonly modifiers?: readonly string[];
    readonly mode?: SemanticMergeMode;
}

export interface FrappeSemanticSpan extends DecodedSemanticSpan {
    readonly mergeMode: SemanticMergeMode;
}

export const FRAPPE_OVERLAY_SENTINEL_MODIFIER = 'frappeOverlay';

/**
 * Maximum modifiers representable without setting bit 31 (kept <= 31 so all
 * modifier bitmasks stay comfortably within 32-bit unsigned integer encoding).
 */
export const MAX_SEMANTIC_TOKEN_MODIFIERS = 31;

/**
 * Superset legend covering standard LSP 3.17, TypeScript/JavaScript, Pylance,
 * BasedPyright, and Frappe domain token types.
 */
export const DEFAULT_COMPOSITE_TOKEN_TYPES: readonly string[] = [
    // Standard LSP 3.17 token types
    'namespace',
    'type',
    'class',
    'enum',
    'interface',
    'struct',
    'typeParameter',
    'parameter',
    'variable',
    'property',
    'enumMember',
    'event',
    'function',
    'method',
    'macro',
    'keyword',
    'modifier',
    'comment',
    'string',
    'number',
    'regexp',
    'operator',
    'decorator',
    // TypeScript / VS Code extras
    'label',
    'member',
    // Pylance / BasedPyright extras
    'module',
    'intrinsic',
    'magicFunction',
    'selfParameter',
    'clsParameter',
    'builtinConstant',
    // Frappe domain semantic token types
    'frappeDocType',
    'frappeField',
    'frappeEndpoint',
    'frappeHook',
];

/**
 * Superset legend covering standard LSP 3.17, TypeScript, Pylance,
 * BasedPyright, and Frappe domain modifiers + sentinel marker.
 */
export const DEFAULT_COMPOSITE_TOKEN_MODIFIERS: readonly string[] = [
    // Standard LSP 3.17 modifiers
    'declaration',
    'definition',
    'readonly',
    'static',
    'deprecated',
    'abstract',
    'async',
    'modification',
    'documentation',
    'defaultLibrary',
    // TypeScript extra
    'local',
    // Pylance / BasedPyright extras
    'typeHint',
    'typeHintComment',
    'decorator',
    'builtin',
    'overridden',
    'callable',
    'library',
    'classMember',
    // Frappe domain modifiers + priority sentinel
    'frappeCustom',
    'frappeWhitelisted',
    'frappeGuest',
    FRAPPE_OVERLAY_SENTINEL_MODIFIER,
];

export function createDefaultCompositeLegend(): SemanticTokensLegendLike {
    return {
        tokenTypes: [...DEFAULT_COMPOSITE_TOKEN_TYPES],
        tokenModifiers: [...DEFAULT_COMPOSITE_TOKEN_MODIFIERS],
    };
}

export function isFrappeCompositeLegend(legend: SemanticTokensLegendLike | undefined): boolean {
    return Boolean(legend && legend.tokenModifiers.includes(FRAPPE_OVERLAY_SENTINEL_MODIFIER));
}

/**
 * Absorb any previously unseen token types / modifiers from an upstream provider
 * (e.g. a future Pylance release) into our composite legend.
 */
export function extendCompositeLegend(
    current: SemanticTokensLegendLike,
    upstream: SemanticTokensLegendLike | undefined,
): { legend: SemanticTokensLegendLike; changed: boolean } {
    if (!upstream) {
        return { legend: current, changed: false };
    }
    const types = [...current.tokenTypes];
    const typeSet = new Set(types);
    const modifiers = [...current.tokenModifiers];
    const modSet = new Set(modifiers);
    let changed = false;

    for (const tokenType of upstream.tokenTypes) {
        if (tokenType && !typeSet.has(tokenType)) {
            typeSet.add(tokenType);
            types.push(tokenType);
            changed = true;
        }
    }
    for (const mod of upstream.tokenModifiers) {
        if (mod && !modSet.has(mod) && modifiers.length < MAX_SEMANTIC_TOKEN_MODIFIERS) {
            modSet.add(mod);
            modifiers.push(mod);
            changed = true;
        }
    }

    if (!changed) {
        return { legend: current, changed: false };
    }
    return { legend: { tokenTypes: types, tokenModifiers: modifiers }, changed: true };
}

/**
 * Decode LSP / VS Code delta-encoded semantic token data using its matching legend.
 */
export function decodeSemanticTokens(
    data: ArrayLike<number> | undefined,
    legend: SemanticTokensLegendLike | undefined,
): DecodedSemanticSpan[] {
    if (!data || !legend || data.length < 5) {
        return [];
    }
    const decoded: DecodedSemanticSpan[] = [];
    let line = 0;
    let startChar = 0;

    for (let i = 0; i + 4 < data.length; i += 5) {
        const deltaLine = data[i];
        const deltaStart = data[i + 1];
        const length = data[i + 2];
        const typeIdx = data[i + 3];
        const modMask = data[i + 4];

        if (deltaLine > 0) {
            line += deltaLine;
            startChar = deltaStart;
        } else {
            startChar += deltaStart;
        }

        if (length <= 0) {
            continue;
        }
        const tokenType = legend.tokenTypes[typeIdx];
        if (!tokenType) {
            continue;
        }

        const modifiers: string[] = [];
        if (modMask !== 0) {
            const bitLimit = Math.min(legend.tokenModifiers.length, 32);
            for (let bit = 0; bit < bitLimit; bit++) {
                if ((modMask & ((1 << bit) >>> 0)) !== 0) {
                    modifiers.push(legend.tokenModifiers[bit]);
                }
            }
        }
        decoded.push({ line, startChar, length, tokenType, modifiers });
    }

    return decoded;
}

export function normalizeFrappeTokens(rawTokens: readonly FrappeSemanticTokenDto[] | undefined): FrappeSemanticSpan[] {
    if (!Array.isArray(rawTokens) || rawTokens.length === 0) {
        return [];
    }
    const out: FrappeSemanticSpan[] = [];
    for (const raw of rawTokens) {
        if (
            !raw ||
            !Number.isSafeInteger(raw.line) ||
            !Number.isSafeInteger(raw.char) ||
            !Number.isSafeInteger(raw.length) ||
            typeof raw.type !== 'string' ||
            raw.line < 0 ||
            raw.char < 0 ||
            raw.length <= 0 ||
            raw.type.length === 0
        ) {
            continue;
        }
        const mode: SemanticMergeMode =
            raw.mode === 'augment' || raw.mode === 'fallback' || raw.mode === 'overlay' ? raw.mode : 'overlay';
        const modifiers = Array.isArray(raw.modifiers)
            ? raw.modifiers.filter((m: unknown): m is string => typeof m === 'string' && m.length > 0)
            : [];
        out.push({
            line: raw.line,
            startChar: raw.char,
            length: raw.length,
            tokenType: raw.type,
            modifiers,
            mergeMode: mode,
        });
    }
    return out;
}

function unionModifiers(a: readonly string[], b: readonly string[]): readonly string[] {
    return a.length && b.length ? [...new Set([...a, ...b])] : a.length ? a : b;
}

function compareSpans(a: DecodedSemanticSpan, b: DecodedSemanticSpan): number {
    return a.line - b.line || a.startChar - b.startChar || a.length - b.length;
}

function ordered<T extends DecodedSemanticSpan>(spans: readonly T[]): readonly T[] {
    return spans.some((span, i) => i > 0 && compareSpans(spans[i - 1], span) > 0)
        ? [...spans].sort(compareSpans)
        : spans;
}

/** Keep a stack of the unconsumed intervals. Once a prefix is final it is never scanned again. */
export function mergeSemanticTokenSpans(
    baseSpans: readonly DecodedSemanticSpan[],
    frappeSpans: readonly FrappeSemanticSpan[],
): DecodedSemanticSpan[] {
    const pending: DecodedSemanticSpan[] = [];
    for (const span of ordered(baseSpans)) {
        if (span.line < 0 || span.startChar < 0 || span.length <= 0) {
            continue;
        }
        const prev = pending[pending.length - 1];
        const start =
            prev?.line === span.line ? Math.max(span.startChar, prev.startChar + prev.length) : span.startChar;
        const length = span.startChar + span.length - start;
        if (length > 0) {
            pending.push(start === span.startChar ? span : { ...span, startChar: start, length });
        }
    }
    if (!frappeSpans.length) {
        return pending;
    }
    pending.reverse();
    const result: DecodedSemanticSpan[] = [];
    for (const token of ordered(frappeSpans)) {
        const { line, startChar, length, tokenType, mergeMode } = token;
        if (line < 0 || startChar < 0 || length <= 0) {
            continue;
        }
        const end = startChar + length;
        let next = pending[pending.length - 1];
        while (next && (next.line < line || (next.line === line && next.startChar + next.length <= startChar))) {
            result.push(next);
            pending.pop();
            next = pending[pending.length - 1];
        }
        let modifiers = token.modifiers;
        if (!next || next.line !== line || next.startChar >= end) {
            pending.push({ line, startChar, length, tokenType, modifiers });
            continue;
        }
        if (mergeMode === 'fallback') {
            continue;
        }
        const pieces: DecodedSemanticSpan[] = [];
        let cursor = startChar;
        while (next && next.line === line && next.startChar < end) {
            pending.pop();
            const right = next.startChar + next.length;
            if (next.startChar < startChar) {
                result.push({ ...next, length: startChar - next.startChar });
            }
            if (mergeMode === 'augment') {
                if (cursor < next.startChar) {
                    pieces.push({ line, startChar: cursor, length: next.startChar - cursor, tokenType, modifiers });
                }
                const left = Math.max(startChar, next.startChar);
                cursor = Math.min(end, right);
                pieces.push({
                    ...next,
                    startChar: left,
                    length: cursor - left,
                    modifiers: unionModifiers(next.modifiers, modifiers),
                });
            } else if (next.startChar === startChar && right === end) {
                modifiers = unionModifiers(next.modifiers, modifiers);
            }
            if (right > end) {
                pending.push({ ...next, startChar: end, length: right - end });
                break;
            }
            next = pending[pending.length - 1];
        }
        if (cursor < end) {
            pending.push({ line, startChar: cursor, length: end - cursor, tokenType, modifiers });
        }
        for (let i = pieces.length - 1; i >= 0; i--) {
            pending.push(pieces[i]);
        }
    }
    while (pending.length) {
        result.push(pending.pop()!);
    }
    return result;
}

const legendIndexes = new WeakMap<
    SemanticTokensLegendLike,
    { types: Map<string, number>; modifiers: Map<string, number> }
>();

/**
 * Encode sorted, non-overlapping spans into LSP / VS Code delta-encoded Uint32Array.
 */
export function encodeSemanticTokens(
    spans: readonly DecodedSemanticSpan[],
    legend: SemanticTokensLegendLike,
): Uint32Array {
    if (spans.length === 0) {
        return new Uint32Array(0);
    }

    let index = legendIndexes.get(legend);
    if (!index) {
        index = {
            types: new Map(legend.tokenTypes.map((name, i) => [name, i])),
            modifiers: new Map(legend.tokenModifiers.slice(0, 32).map((name, i) => [name, i])),
        };
        legendIndexes.set(legend, index);
    }
    const encoded = new Uint32Array(spans.length * 5);
    let offset = 0;
    let prevLine = 0;
    let prevChar = 0;

    for (const span of spans) {
        if (span.length <= 0 || span.line < prevLine) {
            continue;
        }
        if (span.line === prevLine && span.startChar < prevChar) {
            continue;
        }
        const tIdx = index.types.get(span.tokenType);
        if (tIdx === undefined) {
            continue;
        }

        let modMask = 0;
        for (const mod of span.modifiers) {
            const bit = index.modifiers.get(mod);
            if (bit !== undefined && bit < 32) {
                modMask = (modMask | ((1 << bit) >>> 0)) >>> 0;
            }
        }

        const deltaLine = span.line - prevLine;
        const deltaStart = deltaLine === 0 ? span.startChar - prevChar : span.startChar;
        encoded[offset++] = deltaLine;
        encoded[offset++] = deltaStart;
        encoded[offset++] = span.length;
        encoded[offset++] = tIdx;
        encoded[offset++] = modMask;
        prevLine = span.line;
        prevChar = span.startChar;
    }

    return offset === encoded.length ? encoded : encoded.subarray(0, offset);
}

export type ProviderRegistrationDecision = 'keep_active' | 'ensure_registered' | 'yield_to_upstream' | 'unregister';

export interface ProviderProbeState {
    readonly enabled: boolean;
    readonly mode: SemanticHighlightingMode;
    readonly isOurFullLegend: boolean;
    readonly hasUpstreamFullLegend: boolean;
    readonly hasUpstreamRangeLegend: boolean;
}

/**
 * Decide whether Frappe's full DocumentSemanticTokensProvider should stay active,
 * (re-)register on top of Pylance/TSServer, yield to a full-only upstream provider
 * (such as BasedPyright without range support), or unregister.
 */
export function decideProviderRegistration(state: ProviderProbeState): ProviderRegistrationDecision {
    if (!state.enabled || state.mode === 'off') {
        return 'unregister';
    }
    if (state.mode === 'frappeOnly') {
        return state.isOurFullLegend ? 'keep_active' : 'ensure_registered';
    }
    // mode === 'auto':
    if (state.isOurFullLegend) {
        return 'keep_active';
    }
    if (state.hasUpstreamFullLegend && !state.hasUpstreamRangeLegend) {
        // Upstream provides full semantic tokens only (no range provider to read from).
        // Yield rather than wiping out upstream Python/JS semantic highlighting.
        return 'yield_to_upstream';
    }
    return 'ensure_registered';
}
