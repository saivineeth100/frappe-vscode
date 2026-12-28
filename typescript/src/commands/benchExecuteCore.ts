import type { ApprovalInputField } from '../common/approvalPromptCore';
import { validateBenchArgv } from './effects';

/**
 * Pure core helpers for CodeLens `bench execute` parameter parsing,
 * Python-literal `--args`/`--kwargs` serialization, argv validation,
 * traceback summary extraction, and response formatting.
 *
 * Zero VS Code imports so all behavior stays fast-loop unit-testable.
 */

export const CallableParamKind = {
    PositionalOnly: 'positional_only',
    PositionalOrKeyword: 'positional_or_keyword',
    KeywordOnly: 'keyword_only',
    VarPositional: 'var_positional',
    VarKeyword: 'var_keyword',
} as const;
export type CallableParamKind = (typeof CallableParamKind)[keyof typeof CallableParamKind];

const VALID_PARAM_KINDS: ReadonlySet<string> = new Set(Object.values(CallableParamKind));

export const MANUAL_ARGS_FIELD_NAME = '__args_or_kwargs__';

export interface CallableParamInfo {
    readonly name: string;
    readonly kind: CallableParamKind;
    readonly required: boolean;
    readonly default?: string;
    readonly annotation?: string;
}

export type ParseResult<T> = { ok: true; value: T } | { ok: false; error: string };

export function parseCallableParams(raw: unknown): CallableParamInfo[] {
    if (!Array.isArray(raw)) {
        return [];
    }
    const result: CallableParamInfo[] = [];
    for (const item of raw) {
        if (!item || typeof item !== 'object') {
            continue;
        }
        const rec = item as Record<string, unknown>;
        const name = typeof rec.name === 'string' ? rec.name.trim() : '';
        const kind = typeof rec.kind === 'string' ? rec.kind : '';
        if (!name || !VALID_PARAM_KINDS.has(kind)) {
            continue;
        }
        const defaultText = typeof rec.default === 'string' ? rec.default : undefined;
        const annotation = typeof rec.annotation === 'string' && rec.annotation.trim() ? rec.annotation : undefined;
        result.push({
            name,
            kind: kind as CallableParamKind,
            required: Boolean(rec.required),
            default: defaultText,
            annotation,
        });
    }
    return result;
}

function formatParamHint(param: CallableParamInfo): string {
    const parts: string[] = [];
    if (param.annotation) {
        parts.push(param.annotation);
    }
    switch (param.kind) {
        case CallableParamKind.VarPositional:
            parts.push('JSON array · optional');
            break;
        case CallableParamKind.VarKeyword:
            parts.push('JSON object · optional');
            break;
        case CallableParamKind.PositionalOnly:
            parts.push(param.required ? 'positional-only · required' : 'positional-only · optional');
            break;
        default:
            parts.push(param.required ? 'required' : 'optional');
            break;
    }
    return parts.join(' · ');
}

function formatParamLabel(param: CallableParamInfo): string {
    switch (param.kind) {
        case CallableParamKind.VarPositional:
            return `*${param.name}`;
        case CallableParamKind.VarKeyword:
            return `**${param.name}`;
        default:
            return param.name;
    }
}

function formatParamPlaceholder(param: CallableParamInfo): string {
    if (param.kind === CallableParamKind.VarPositional) {
        return 'e.g. ["value", 1] (leave blank to omit)';
    }
    if (param.kind === CallableParamKind.VarKeyword) {
        return 'e.g. {"key": "value"} (leave blank to omit)';
    }
    if (!param.required && param.default !== undefined) {
        return `default: ${param.default}`;
    }
    if (param.annotation?.trim().toLowerCase() === 'str') {
        return `Enter ${param.name}`;
    }
    return `Enter value for ${param.name} (text, number, bool, or JSON)`;
}

export function buildApprovalInputFields(
    params: readonly CallableParamInfo[] | undefined,
    existingValues: Readonly<Record<string, string>> = {},
): ApprovalInputField[] {
    if (params === undefined) {
        return [
            {
                name: MANUAL_ARGS_FIELD_NAME,
                label: 'Arguments (optional)',
                hint: 'JSON array for --args or JSON object for --kwargs',
                placeholder: 'e.g. {"app_name": "erpnext"} or ["erpnext"]',
                required: false,
                value: existingValues[MANUAL_ARGS_FIELD_NAME] ?? '',
            },
        ];
    }
    const ordered = [...params].sort((a, b) => Number(b.required) - Number(a.required));
    return ordered.map((param) => ({
        name: param.name,
        label: formatParamLabel(param),
        hint: formatParamHint(param),
        placeholder: formatParamPlaceholder(param),
        required: param.required,
        value: existingValues[param.name] ?? '',
    }));
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function tryUnquoteJsonString(trimmed: string): string | undefined {
    if (!trimmed.startsWith('"') || !trimmed.endsWith('"') || trimmed.length < 2) {
        return undefined;
    }
    try {
        const parsed = JSON.parse(trimmed);
        return typeof parsed === 'string' ? parsed : undefined;
    } catch {
        return undefined;
    }
}

function parseJsonValue(raw: string): ParseResult<unknown> {
    try {
        return { ok: true, value: JSON.parse(raw) };
    } catch (error) {
        return {
            ok: false,
            error: error instanceof Error ? error.message : 'Invalid JSON value.',
        };
    }
}

export function parseParamValueInput(raw: string, param: CallableParamInfo): ParseResult<unknown> {
    const trimmed = raw.trim();
    if (param.kind === CallableParamKind.VarPositional) {
        const parsed = parseJsonValue(trimmed);
        if (!parsed.ok) {
            return { ok: false, error: `Invalid JSON array for *${param.name}: ${parsed.error}` };
        }
        if (!Array.isArray(parsed.value)) {
            return { ok: false, error: `Parameter *${param.name} must be a JSON array (e.g. ["a", 1]).` };
        }
        return parsed;
    }
    if (param.kind === CallableParamKind.VarKeyword) {
        const parsed = parseJsonValue(trimmed);
        if (!parsed.ok) {
            return { ok: false, error: `Invalid JSON object for **${param.name}: ${parsed.error}` };
        }
        if (!isPlainObject(parsed.value)) {
            return { ok: false, error: `Parameter **${param.name} must be a JSON object (e.g. {"key": "value"}).` };
        }
        return parsed;
    }

    const unquoted = tryUnquoteJsonString(trimmed);
    if (param.annotation?.trim().toLowerCase() === 'str') {
        return { ok: true, value: unquoted !== undefined ? unquoted : raw };
    }
    if (unquoted !== undefined) {
        return { ok: true, value: unquoted };
    }
    if (trimmed === 'true' || trimmed === 'True') {
        return { ok: true, value: true };
    }
    if (trimmed === 'false' || trimmed === 'False') {
        return { ok: true, value: false };
    }
    if (trimmed === 'null' || trimmed === 'None') {
        return { ok: true, value: null };
    }
    if (/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/.test(trimmed)) {
        const num = Number(trimmed);
        if (Number.isFinite(num)) {
            return { ok: true, value: num };
        }
    }
    if ((trimmed.startsWith('[') && trimmed.endsWith(']')) || (trimmed.startsWith('{') && trimmed.endsWith('}'))) {
        const parsed = parseJsonValue(trimmed);
        if (parsed.ok) {
            return parsed;
        }
        return { ok: false, error: `Invalid JSON for parameter "${param.name}": ${parsed.error}` };
    }
    return { ok: true, value: trimmed };
}

/**
 * Serialize a parsed literal value to Python-literal-compatible syntax for Frappe's
 * `bench execute` (`eval()`-based `--args`/`--kwargs` parsing).
 */
export function toPythonLiteral(value: unknown): string {
    if (value === null || value === undefined) {
        return 'None';
    }
    if (typeof value === 'boolean') {
        return value ? 'True' : 'False';
    }
    if (typeof value === 'number') {
        if (!Number.isFinite(value)) {
            throw new Error('Non-finite numbers cannot be serialized for bench execute.');
        }
        return String(value);
    }
    if (typeof value === 'string') {
        return JSON.stringify(value);
    }
    if (Array.isArray(value)) {
        return `[${value.map((entry) => toPythonLiteral(entry)).join(', ')}]`;
    }
    if (isPlainObject(value)) {
        const entries = Object.entries(value).map(([k, v]) => `${JSON.stringify(k)}: ${toPythonLiteral(v)}`);
        return `{${entries.join(', ')}}`;
    }
    return JSON.stringify(String(value));
}

export interface BuildArgvInput {
    readonly site: string;
    readonly callable: string;
    readonly params: readonly CallableParamInfo[];
    readonly values: Readonly<Record<string, string>>;
}

export type BuildArgvResult = { ok: true; argv: string[] } | { ok: false; error: string };

function finalizeValidatedArgv(argv: string[]): BuildArgvResult {
    const check = validateBenchArgv('execute', argv);
    if (!check.ok) {
        return { ok: false, error: check.reason ?? 'Arguments contain disallowed characters.' };
    }
    return { ok: true, argv };
}

export function buildBenchExecuteArgv(input: BuildArgvInput): BuildArgvResult {
    const posArgs: unknown[] = [];
    const kwargs: Record<string, unknown> = {};
    let skippedOptionalPosOnly: string | undefined;

    for (const param of input.params) {
        const raw = input.values[param.name] ?? '';
        const trimmed = raw.trim();

        if (!trimmed) {
            if (param.required) {
                return { ok: false, error: `Missing required parameter "${param.name}".` };
            }
            if (param.kind === CallableParamKind.PositionalOnly && skippedOptionalPosOnly === undefined) {
                skippedOptionalPosOnly = param.name;
            }
            continue;
        }

        const parsed = parseParamValueInput(raw, param);
        if (!parsed.ok) {
            return { ok: false, error: parsed.error };
        }

        switch (param.kind) {
            case CallableParamKind.PositionalOnly:
                if (skippedOptionalPosOnly !== undefined) {
                    return {
                        ok: false,
                        error: `Positional-only parameter "${skippedOptionalPosOnly}" must be provided before "${param.name}".`,
                    };
                }
                posArgs.push(parsed.value);
                break;
            case CallableParamKind.VarPositional:
                if (skippedOptionalPosOnly !== undefined) {
                    return {
                        ok: false,
                        error: `Positional-only parameter "${skippedOptionalPosOnly}" must be provided before *${param.name}.`,
                    };
                }
                posArgs.push(...(parsed.value as unknown[]));
                break;
            case CallableParamKind.VarKeyword:
                Object.assign(kwargs, parsed.value as Record<string, unknown>);
                break;
            case CallableParamKind.PositionalOrKeyword:
            case CallableParamKind.KeywordOnly:
                kwargs[param.name] = parsed.value;
                break;
        }
    }

    const argv = ['--site', input.site, 'execute', input.callable];
    try {
        if (posArgs.length > 0) {
            argv.push('--args', toPythonLiteral(posArgs));
        }
        if (Object.keys(kwargs).length > 0) {
            argv.push('--kwargs', toPythonLiteral(kwargs));
        }
    } catch (error) {
        return {
            ok: false,
            error: error instanceof Error ? error.message : 'Unable to serialize arguments.',
        };
    }

    return finalizeValidatedArgv(argv);
}

export type ManualArgsResult = { ok: true; extraArgv: string[] } | { ok: false; error: string };

export function parseManualArgsInput(raw: string): ManualArgsResult {
    const trimmed = raw.trim();
    if (!trimmed) {
        return { ok: true, extraArgv: [] };
    }
    const parsed = parseJsonValue(trimmed);
    if (!parsed.ok) {
        return { ok: false, error: `Invalid JSON arguments: ${parsed.error}` };
    }
    if (Array.isArray(parsed.value)) {
        return parsed.value.length > 0
            ? { ok: true, extraArgv: ['--args', toPythonLiteral(parsed.value)] }
            : { ok: true, extraArgv: [] };
    }
    if (isPlainObject(parsed.value)) {
        return Object.keys(parsed.value).length > 0
            ? { ok: true, extraArgv: ['--kwargs', toPythonLiteral(parsed.value)] }
            : { ok: true, extraArgv: [] };
    }
    return { ok: false, error: 'Arguments must be a JSON array (for --args) or JSON object (for --kwargs).' };
}

export function extractExecutionErrorSummary(output: string, fallbackReason?: string): string {
    const lines = output
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter((line) => line.length > 0);
    if (lines.length > 0) {
        return lines[lines.length - 1];
    }
    return fallbackReason || 'Execution failed with no output.';
}

export interface FormattedExecutionResponse {
    readonly text: string;
    readonly isEmpty: boolean;
    readonly wasPrettyPrinted: boolean;
}

export function formatExecutionResponse(output: string): FormattedExecutionResponse {
    const trimmed = output.trim();
    if (!trimmed) {
        return { text: '', isEmpty: true, wasPrettyPrinted: false };
    }
    if ((trimmed.startsWith('{') && trimmed.endsWith('}')) || (trimmed.startsWith('[') && trimmed.endsWith(']'))) {
        try {
            const parsed = JSON.parse(trimmed);
            return {
                text: JSON.stringify(parsed, null, 2),
                isEmpty: false,
                wasPrettyPrinted: true,
            };
        } catch {
            // Fall through to raw output when stdout is Python repr instead of strict JSON.
        }
    }
    return { text: trimmed, isEmpty: false, wasPrettyPrinted: false };
}
