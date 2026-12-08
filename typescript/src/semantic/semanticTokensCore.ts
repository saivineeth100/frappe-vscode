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
            typeof raw.line !== 'number' ||
            typeof raw.char !== 'number' ||
            typeof raw.length !== 'number' ||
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
            line: Math.floor(raw.line),
            startChar: Math.floor(raw.char),
            length: Math.floor(raw.length),
            tokenType: raw.type,
            modifiers,
            mergeMode: mode,
        });
    }
    return out;
}

interface LineInterval {
    start: number;
    end: number;
    tokenType: string;
    modifiers: string[];
}

function unionModifiers(a: readonly string[], b: readonly string[]): string[] {
    if (a.length === 0) {
        return [...b];
    }
    if (b.length === 0) {
        return [...a];
    }
    const seen = new Set<string>(a);
    const out = [...a];
    for (const item of b) {
        if (!seen.has(item)) {
            seen.add(item);
            out.push(item);
        }
    }
    return out;
}

function normalizeBaseLineIntervals(spans: readonly DecodedSemanticSpan[]): LineInterval[] {
    const sorted = [...spans]
        .filter((s) => s.length > 0 && s.startChar >= 0)
        .sort((a, b) => a.startChar - b.startChar || a.length - b.length);
    const out: LineInterval[] = [];
    for (const span of sorted) {
        const start = span.startChar;
        const end = span.startChar + span.length;
        const prev = out[out.length - 1];
        if (!prev) {
            out.push({ start, end, tokenType: span.tokenType, modifiers: [...span.modifiers] });
            continue;
        }
        if (start < prev.end) {
            // Clip any overlapping upstream token safely to preserve strict non-overlap invariant
            if (end <= prev.end) {
                continue;
            }
            out.push({ start: prev.end, end, tokenType: span.tokenType, modifiers: [...span.modifiers] });
        } else {
            out.push({ start, end, tokenType: span.tokenType, modifiers: [...span.modifiers] });
        }
    }
    return out;
}

function applyOverlayInterval(intervals: LineInterval[], token: FrappeSemanticSpan): LineInterval[] {
    const fStart = token.startChar;
    const fEnd = token.startChar + token.length;
    const next: LineInterval[] = [];
    let mergedModifiers: string[] = [...token.modifiers];

    for (const existing of intervals) {
        if (existing.end <= fStart || existing.start >= fEnd) {
            next.push(existing);
            continue;
        }
        if (existing.start === fStart && existing.end === fEnd) {
            // Exact span match: keep existing modifiers (e.g. Pylance declaration/async) + Frappe modifiers
            mergedModifiers = unionModifiers(existing.modifiers, token.modifiers);
            continue;
        }
        if (existing.start < fStart) {
            next.push({
                start: existing.start,
                end: fStart,
                tokenType: existing.tokenType,
                modifiers: [...existing.modifiers],
            });
        }
        if (existing.end > fEnd) {
            next.push({
                start: fEnd,
                end: existing.end,
                tokenType: existing.tokenType,
                modifiers: [...existing.modifiers],
            });
        }
    }

    next.push({
        start: fStart,
        end: fEnd,
        tokenType: token.tokenType,
        modifiers: mergedModifiers,
    });
    next.sort((a, b) => a.start - b.start);
    return next;
}

function applyAugmentInterval(intervals: LineInterval[], token: FrappeSemanticSpan): LineInterval[] {
    const fStart = token.startChar;
    const fEnd = token.startChar + token.length;
    const next: LineInterval[] = [];
    let cursor = fStart;

    for (const existing of intervals) {
        if (existing.end <= fStart || existing.start >= fEnd) {
            next.push(existing);
            continue;
        }
        if (existing.start < fStart) {
            next.push({
                start: existing.start,
                end: fStart,
                tokenType: existing.tokenType,
                modifiers: [...existing.modifiers],
            });
        }
        const overlapStart = Math.max(existing.start, fStart);
        const overlapEnd = Math.min(existing.end, fEnd);
        if (overlapStart > cursor) {
            // Fill uncovered gap inside [fStart, fEnd) with Frappe's fallback token type
            next.push({
                start: cursor,
                end: overlapStart,
                tokenType: token.tokenType,
                modifiers: [...token.modifiers],
            });
        }
        // Preserve upstream tokenType (e.g. Pylance's `function`) and union Frappe modifiers on top
        next.push({
            start: overlapStart,
            end: overlapEnd,
            tokenType: existing.tokenType,
            modifiers: unionModifiers(existing.modifiers, token.modifiers),
        });
        cursor = Math.max(cursor, overlapEnd);

        if (existing.end > fEnd) {
            next.push({
                start: fEnd,
                end: existing.end,
                tokenType: existing.tokenType,
                modifiers: [...existing.modifiers],
            });
        }
    }

    if (cursor < fEnd) {
        next.push({
            start: cursor,
            end: fEnd,
            tokenType: token.tokenType,
            modifiers: [...token.modifiers],
        });
    }

    next.sort((a, b) => a.start - b.start);
    return next;
}

function applyFallbackInterval(intervals: LineInterval[], token: FrappeSemanticSpan): LineInterval[] {
    const fStart = token.startChar;
    const fEnd = token.startChar + token.length;
    for (const existing of intervals) {
        if (existing.start < fEnd && existing.end > fStart) {
            return intervals;
        }
    }
    const next = [
        ...intervals,
        {
            start: fStart,
            end: fEnd,
            tokenType: token.tokenType,
            modifiers: [...token.modifiers],
        },
    ];
    next.sort((a, b) => a.start - b.start);
    return next;
}

/**
 * Safely merge Frappe semantic tokens on top of upstream base tokens (Pylance / TSServer).
 * Guarantees strictly sorted, single-line, non-overlapping spans.
 */
export function mergeSemanticTokenSpans(
    baseSpans: readonly DecodedSemanticSpan[],
    frappeSpans: readonly FrappeSemanticSpan[],
): DecodedSemanticSpan[] {
    if (baseSpans.length === 0 && frappeSpans.length === 0) {
        return [];
    }

    const baseByLine = new Map<number, DecodedSemanticSpan[]>();
    const frappeByLine = new Map<number, FrappeSemanticSpan[]>();
    const lineSet = new Set<number>();

    for (const sp of baseSpans) {
        if (sp.line < 0 || sp.startChar < 0 || sp.length <= 0) {
            continue;
        }
        lineSet.add(sp.line);
        const list = baseByLine.get(sp.line);
        if (list) {
            list.push(sp);
        } else {
            baseByLine.set(sp.line, [sp]);
        }
    }

    for (const sp of frappeSpans) {
        if (sp.line < 0 || sp.startChar < 0 || sp.length <= 0) {
            continue;
        }
        lineSet.add(sp.line);
        const list = frappeByLine.get(sp.line);
        if (list) {
            list.push(sp);
        } else {
            frappeByLine.set(sp.line, [sp]);
        }
    }

    const sortedLines = Array.from(lineSet).sort((a, b) => a - b);
    const merged: DecodedSemanticSpan[] = [];

    for (const line of sortedLines) {
        let intervals = normalizeBaseLineIntervals(baseByLine.get(line) ?? []);
        const overlays = frappeByLine.get(line);
        if (overlays) {
            const sortedOverlays = [...overlays].sort((a, b) => a.startChar - b.startChar || a.length - b.length);
            for (const token of sortedOverlays) {
                if (token.mergeMode === 'augment') {
                    intervals = applyAugmentInterval(intervals, token);
                } else if (token.mergeMode === 'fallback') {
                    intervals = applyFallbackInterval(intervals, token);
                } else {
                    intervals = applyOverlayInterval(intervals, token);
                }
            }
        }
        for (const iv of intervals) {
            if (iv.end > iv.start) {
                merged.push({
                    line,
                    startChar: iv.start,
                    length: iv.end - iv.start,
                    tokenType: iv.tokenType,
                    modifiers: iv.modifiers,
                });
            }
        }
    }

    return merged;
}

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

    const typeIndex = new Map<string, number>();
    for (let i = 0; i < legend.tokenTypes.length; i++) {
        typeIndex.set(legend.tokenTypes[i], i);
    }
    const modIndex = new Map<string, number>();
    for (let i = 0; i < legend.tokenModifiers.length && i < 32; i++) {
        modIndex.set(legend.tokenModifiers[i], i);
    }

    const encoded: number[] = [];
    let prevLine = 0;
    let prevChar = 0;

    for (const span of spans) {
        if (span.length <= 0 || span.line < prevLine) {
            continue;
        }
        if (span.line === prevLine && span.startChar < prevChar) {
            continue;
        }
        const tIdx = typeIndex.get(span.tokenType);
        if (tIdx === undefined) {
            continue;
        }

        let modMask = 0;
        for (const mod of span.modifiers) {
            const bit = modIndex.get(mod);
            if (bit !== undefined && bit < 32) {
                modMask = (modMask | ((1 << bit) >>> 0)) >>> 0;
            }
        }

        const deltaLine = span.line - prevLine;
        const deltaStart = deltaLine === 0 ? span.startChar - prevChar : span.startChar;
        encoded.push(deltaLine, deltaStart, span.length, tIdx, modMask);
        prevLine = span.line;
        prevChar = span.startChar;
    }

    return new Uint32Array(encoded);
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
