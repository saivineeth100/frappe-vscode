import { ApprovalInputKind, type ApprovalInputField, type ApprovalInputOption } from '../common/approvalPromptCore';
import { extractExecutionErrorSummary, formatExecutionResponse } from './benchExecuteCore';
import { redactSecrets, validateBenchArgv } from './effects';

export { extractExecutionErrorSummary, formatExecutionResponse };

/**
 * Pure core helpers for Click / custom Frappe bench CLI command parsing,
 * approval-dialog control mapping, argv construction, validation, and secret redaction.
 *
 * Zero VS Code imports so all behavior stays fast-loop unit-testable.
 */

export const ClickCommandKind = {
    Command: 'command',
    Group: 'group',
} as const;
export type ClickCommandKind = (typeof ClickCommandKind)[keyof typeof ClickCommandKind];

export const ClickParamKind = {
    Argument: 'argument',
    Option: 'option',
    PasswordOption: 'password_option',
    ConfirmationOption: 'confirmation_option',
    VersionOption: 'version_option',
    HelpOption: 'help_option',
} as const;
export type ClickParamKind = (typeof ClickParamKind)[keyof typeof ClickParamKind];

export const ClickParamTypeKind = {
    String: 'string',
    Int: 'int',
    Float: 'float',
    Bool: 'bool',
    Uuid: 'uuid',
    Choice: 'choice',
    IntRange: 'int_range',
    FloatRange: 'float_range',
    DateTime: 'date_time',
    Path: 'path',
    File: 'file',
    Tuple: 'tuple',
    Custom: 'custom',
} as const;
export type ClickParamTypeKind = (typeof ClickParamTypeKind)[keyof typeof ClickParamTypeKind];

const VALID_CMD_KINDS: ReadonlySet<string> = new Set(Object.values(ClickCommandKind));
const VALID_PARAM_KINDS: ReadonlySet<string> = new Set(Object.values(ClickParamKind));
const VALID_TYPE_KINDS: ReadonlySet<string> = new Set(Object.values(ClickParamTypeKind));

export const CLICK_USE_SITE_FIELD_NAME = '__use_site__';
export const CLICK_SITE_FIELD_NAME = '__site__';
export const CLICK_PREFIX_FIELD_NAME = '__cmd_prefix__';
export const CLICK_HELP_FIELD_NAME = '__show_help__';
export const CLICK_VERSION_FIELD_NAME = '__show_version__';

const CONFIRM_SUFFIX = '__confirm';
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const CLICK_BOOL_TRUE = new Set(['1', 'true', 't', 'yes', 'y', 'on']);
const CLICK_BOOL_FALSE = new Set(['0', 'false', 'f', 'no', 'n', 'off']);

export interface ClickTypeSpec {
    readonly kind: ClickParamTypeKind;
    readonly rawExpr?: string;
    readonly isDynamic: boolean;
    readonly choices: readonly string[];
    readonly caseSensitive: boolean;
    readonly minValue?: number;
    readonly maxValue?: number;
    readonly minOpen: boolean;
    readonly maxOpen: boolean;
    readonly clamp: boolean;
    readonly formats: readonly string[];
    readonly pathExists: boolean;
    readonly fileOkay: boolean;
    readonly dirOkay: boolean;
    readonly writable: boolean;
    readonly readable: boolean;
    readonly fileMode?: string;
    readonly tupleTypes: readonly ClickTypeSpec[];
}

export interface ClickParamSpec {
    readonly name: string;
    readonly kind: ClickParamKind;
    readonly paramDecls: readonly string[];
    readonly primaryFlag?: string;
    readonly secondaryFlag?: string;
    readonly shortFlags: readonly string[];
    readonly typeSpec: ClickTypeSpec;
    readonly required: boolean;
    readonly default?: string;
    readonly defaultIsDynamic: boolean;
    readonly isFlag: boolean;
    readonly flagValue?: string;
    readonly multiple: boolean;
    readonly count: boolean;
    readonly nargs: number;
    readonly help?: string;
    readonly showDefault?: string;
    readonly metavar?: string;
    readonly envvar: readonly string[];
    readonly hidden: boolean;
    readonly prompt: boolean;
    readonly promptText?: string;
    readonly confirmationPrompt: boolean;
    readonly hideInput: boolean;
    readonly isEager: boolean;
    readonly exposeValue: boolean;
    readonly callbackExpr?: string;
}

export interface ClickCommandSpec {
    readonly funcName: string;
    readonly name: string;
    readonly kind: ClickCommandKind;
    readonly commandPath: readonly string[];
    readonly lineno: number;
    readonly endLineno: number;
    readonly params: readonly ClickParamSpec[];
    readonly help?: string;
    readonly shortHelp?: string;
    readonly hidden: boolean;
    readonly deprecated: boolean;
    readonly isExported: boolean;
    readonly hasCommandsList: boolean;
    readonly isSubcommand: boolean;
    readonly parentGroupName?: string;
    readonly parentGroupExternal: boolean;
    readonly usesSiteContext: boolean;
    readonly hasHelpOption: boolean;
    readonly helpFlags: readonly string[];
    readonly hasVersionOption: boolean;
    readonly versionFlags: readonly string[];
}

type FieldEntry =
    | { readonly kind: 'single'; readonly param: ClickParamSpec }
    | { readonly kind: 'flag_group'; readonly name: string; readonly params: readonly ClickParamSpec[] };

function strArray(raw: unknown): string[] {
    return Array.isArray(raw) ? raw.filter((v): v is string => typeof v === 'string') : [];
}

function optStr(raw: unknown): string | undefined {
    return typeof raw === 'string' && raw.length > 0 ? raw : undefined;
}

function optNum(raw: unknown): number | undefined {
    return typeof raw === 'number' && Number.isFinite(raw) ? raw : undefined;
}

function parseTypeSpec(raw: unknown): ClickTypeSpec {
    const rec = raw && typeof raw === 'object' ? (raw as Record<string, unknown>) : {};
    const kindStr =
        typeof rec.kind === 'string' && VALID_TYPE_KINDS.has(rec.kind) ? rec.kind : ClickParamTypeKind.String;
    const tupleRaw = Array.isArray(rec.tuple_types) ? rec.tuple_types : [];
    return {
        kind: kindStr as ClickParamTypeKind,
        rawExpr: optStr(rec.raw_expr),
        isDynamic: Boolean(rec.is_dynamic),
        choices: strArray(rec.choices),
        caseSensitive: rec.case_sensitive !== false,
        minValue: optNum(rec.min_value),
        maxValue: optNum(rec.max_value),
        minOpen: Boolean(rec.min_open),
        maxOpen: Boolean(rec.max_open),
        clamp: Boolean(rec.clamp),
        formats: strArray(rec.formats),
        pathExists: Boolean(rec.path_exists),
        fileOkay: rec.file_okay !== false,
        dirOkay: rec.dir_okay !== false,
        writable: Boolean(rec.writable),
        readable: rec.readable !== false,
        fileMode: optStr(rec.file_mode),
        tupleTypes: tupleRaw.map((entry) => parseTypeSpec(entry)),
    };
}

function parseParamSpec(raw: unknown): ClickParamSpec | undefined {
    if (!raw || typeof raw !== 'object') {
        return undefined;
    }
    const rec = raw as Record<string, unknown>;
    const name = typeof rec.name === 'string' ? rec.name.trim() : '';
    const kind = typeof rec.kind === 'string' ? rec.kind : '';
    if (!name || !VALID_PARAM_KINDS.has(kind)) {
        return undefined;
    }
    const nargsNum = optNum(rec.nargs);
    return {
        name,
        kind: kind as ClickParamKind,
        paramDecls: strArray(rec.param_decls),
        primaryFlag: optStr(rec.primary_flag),
        secondaryFlag: optStr(rec.secondary_flag),
        shortFlags: strArray(rec.short_flags),
        typeSpec: parseTypeSpec(rec.type_spec),
        required: Boolean(rec.required),
        default: optStr(rec.default),
        defaultIsDynamic: Boolean(rec.default_is_dynamic),
        isFlag: Boolean(rec.is_flag),
        flagValue: optStr(rec.flag_value),
        multiple: Boolean(rec.multiple),
        count: Boolean(rec.count),
        nargs: nargsNum !== undefined ? Math.trunc(nargsNum) : 1,
        help: optStr(rec.help),
        showDefault: optStr(rec.show_default),
        metavar: optStr(rec.metavar),
        envvar: strArray(rec.envvar),
        hidden: Boolean(rec.hidden),
        prompt: Boolean(rec.prompt),
        promptText: optStr(rec.prompt_text),
        confirmationPrompt: Boolean(rec.confirmation_prompt),
        hideInput: Boolean(rec.hide_input),
        isEager: Boolean(rec.is_eager),
        exposeValue: rec.expose_value !== false,
        callbackExpr: optStr(rec.callback_expr),
    };
}

export function parseClickCommandSpec(raw: unknown): ClickCommandSpec | undefined {
    if (!raw || typeof raw !== 'object') {
        return undefined;
    }
    const rec = raw as Record<string, unknown>;
    const name = typeof rec.name === 'string' ? rec.name.trim() : '';
    const funcName = typeof rec.func_name === 'string' ? rec.func_name.trim() : name;
    const kindStr = typeof rec.kind === 'string' && VALID_CMD_KINDS.has(rec.kind) ? rec.kind : ClickCommandKind.Command;
    if (!name) {
        return undefined;
    }
    const commandPath = strArray(rec.command_path);
    const rawParams = Array.isArray(rec.params) ? rec.params : [];
    const params = rawParams.map((p) => parseParamSpec(p)).filter((p): p is ClickParamSpec => p !== undefined);
    const helpFlags = strArray(rec.help_flags);
    const versionFlags = strArray(rec.version_flags);
    return {
        funcName,
        name,
        kind: kindStr as ClickCommandKind,
        commandPath: commandPath.length > 0 ? commandPath : [name],
        lineno: optNum(rec.lineno) ?? 1,
        endLineno: optNum(rec.end_lineno) ?? 1,
        params,
        help: optStr(rec.help),
        shortHelp: optStr(rec.short_help),
        hidden: Boolean(rec.hidden),
        deprecated: Boolean(rec.deprecated),
        isExported: Boolean(rec.is_exported),
        hasCommandsList: Boolean(rec.has_commands_list),
        isSubcommand: Boolean(rec.is_subcommand),
        parentGroupName: optStr(rec.parent_group_name),
        parentGroupExternal: Boolean(rec.parent_group_external),
        usesSiteContext: Boolean(rec.uses_site_context),
        hasHelpOption: rec.has_help_option !== false,
        helpFlags: helpFlags.length > 0 ? helpFlags : ['--help'],
        hasVersionOption: Boolean(rec.has_version_option),
        versionFlags: versionFlags.length > 0 ? versionFlags : ['--version'],
    };
}

function groupParams(params: readonly ClickParamSpec[]): FieldEntry[] {
    const flagGroupIndices = new Map<string, number[]>();
    params.forEach((p, idx) => {
        if (p.kind === ClickParamKind.Option && p.flagValue !== undefined) {
            const list = flagGroupIndices.get(p.name) ?? [];
            list.push(idx);
            flagGroupIndices.set(p.name, list);
        }
    });

    const emittedGroups = new Set<string>();
    const entries: FieldEntry[] = [];
    for (const p of params) {
        if (p.kind === ClickParamKind.Option && p.flagValue !== undefined) {
            const idxs = flagGroupIndices.get(p.name) ?? [];
            if (idxs.length > 1) {
                if (emittedGroups.has(p.name)) {
                    continue;
                }
                emittedGroups.add(p.name);
                entries.push({
                    kind: 'flag_group',
                    name: p.name,
                    params: idxs.map((i) => params[i]),
                });
                continue;
            }
        }
        entries.push({ kind: 'single', param: p });
    }
    return entries;
}

function isBoolTrueDefault(def?: string): boolean {
    return def !== undefined && CLICK_BOOL_TRUE.has(def.replace(/^['"]|['"]$/g, '').toLowerCase());
}

function isParamSecret(param: ClickParamSpec): boolean {
    return param.kind === ClickParamKind.PasswordOption || param.hideInput;
}

function describeTypeHint(t: ClickTypeSpec): string {
    switch (t.kind) {
        case ClickParamTypeKind.Choice:
            return t.isDynamic ? `Choice (dynamic: ${t.rawExpr ?? 'expr'})` : 'choice';
        case ClickParamTypeKind.IntRange:
        case ClickParamTypeKind.FloatRange: {
            const lo = t.minValue !== undefined ? `${t.minOpen ? '(' : '['}${t.minValue}` : '(-∞';
            const hi = t.maxValue !== undefined ? `${t.maxValue}${t.maxOpen ? ')' : ']'}` : '∞)';
            return `${t.kind === ClickParamTypeKind.IntRange ? 'int' : 'float'} ${lo}, ${hi}${t.clamp ? ' · clamp' : ''}`;
        }
        case ClickParamTypeKind.DateTime:
            return t.formats.length > 0 ? `datetime (${t.formats.join(', ')})` : 'datetime (ISO)';
        case ClickParamTypeKind.Path: {
            const flags: string[] = [];
            if (t.pathExists) {
                flags.push('exists');
            }
            if (!t.dirOkay) {
                flags.push('file only');
            } else if (!t.fileOkay) {
                flags.push('dir only');
            }
            if (t.writable) {
                flags.push('writable');
            }
            return flags.length > 0 ? `path (${flags.join(', ')})` : 'path';
        }
        case ClickParamTypeKind.File:
            return `file (mode=${t.fileMode ?? 'r'})`;
        case ClickParamTypeKind.Tuple:
            return t.tupleTypes.length > 0 ? `tuple(${t.tupleTypes.map(describeTypeHint).join(', ')})` : 'tuple';
        case ClickParamTypeKind.Custom:
            return t.rawExpr ? `custom: ${t.rawExpr}` : 'custom';
        default:
            return t.kind;
    }
}

function buildParamHint(param: ClickParamSpec): string {
    const parts: string[] = [];
    if (param.kind === ClickParamKind.ConfirmationOption) {
        parts.push('confirmation flag (--yes)');
    } else if (param.count) {
        parts.push('count');
    } else if (param.multiple) {
        parts.push('multiple (one per line)');
    } else if (param.nargs === -1) {
        parts.push('variadic (one per line)');
    } else if (param.nargs > 1) {
        parts.push(`nargs=${param.nargs}`);
    } else if (!param.isFlag) {
        parts.push(describeTypeHint(param.typeSpec));
    }

    if (param.default !== undefined) {
        parts.push(param.defaultIsDynamic ? `default: ${param.default} (dynamic)` : `default: ${param.default}`);
    }
    if (param.envvar.length > 0) {
        parts.push(`env: ${param.envvar.join(', ')}`);
    }
    if (param.metavar) {
        parts.push(`metavar: ${param.metavar}`);
    }
    if (param.hidden) {
        parts.push('hidden');
    }
    if (param.callbackExpr) {
        parts.push(`callback: ${param.callbackExpr}`);
    }
    if (param.help) {
        parts.push(param.help);
    }
    return parts.join(' · ');
}

function buildSingleParamFields(
    param: ClickParamSpec,
    existingValues: Readonly<Record<string, string>>,
): ApprovalInputField[] {
    const label = param.primaryFlag ? `${param.primaryFlag} (${param.name})` : param.name;
    const hint = buildParamHint(param);
    const val = existingValues[param.name];
    const effectiveRequired = param.required || (param.prompt && !param.default);

    if (param.isFlag && param.flagValue === undefined) {
        const checked = val !== undefined ? val === 'true' : isBoolTrueDefault(param.default);
        return [
            {
                name: param.name,
                label: param.secondaryFlag ? `${param.primaryFlag} / ${param.secondaryFlag}` : label,
                hint,
                kind: ApprovalInputKind.Checkbox,
                checked,
            },
        ];
    }

    if (isParamSecret(param)) {
        const fields: ApprovalInputField[] = [
            {
                name: param.name,
                label,
                hint: hint || 'hidden input (masked in preview & logs; omitted in terminal)',
                placeholder: param.promptText ?? `Enter ${param.name}`,
                kind: ApprovalInputKind.Password,
                required: effectiveRequired,
                value: val ?? '',
            },
        ];
        if (param.confirmationPrompt) {
            fields.push({
                name: `${param.name}${CONFIRM_SUFFIX}`,
                label: `Confirm ${param.name}`,
                hint: 'Must match above',
                placeholder: `Re-enter ${param.name}`,
                kind: ApprovalInputKind.Password,
                required: effectiveRequired,
                value: existingValues[`${param.name}${CONFIRM_SUFFIX}`] ?? '',
            });
        }
        return fields;
    }

    if (param.count) {
        return [
            {
                name: param.name,
                label: param.shortFlags[0] ? `${param.shortFlags[0]} / ${label}` : label,
                hint: hint || 'repeat count (0 = omit)',
                kind: ApprovalInputKind.Number,
                min: 0,
                step: '1',
                value: val ?? '',
            },
        ];
    }

    if (param.multiple || param.nargs === -1) {
        return [
            {
                name: param.name,
                label,
                hint,
                placeholder: 'One value per line',
                kind: ApprovalInputKind.Textarea,
                required: param.required,
                value: val ?? '',
            },
        ];
    }

    if (
        param.typeSpec.kind === ClickParamTypeKind.Choice &&
        !param.typeSpec.isDynamic &&
        param.typeSpec.choices.length > 0 &&
        param.nargs === 1
    ) {
        const options: ApprovalInputOption[] = param.typeSpec.choices.map((c) => ({ label: c, value: c }));
        return [
            {
                name: param.name,
                label,
                hint,
                kind: ApprovalInputKind.Select,
                options,
                required: effectiveRequired,
                value: val ?? '',
            },
        ];
    }

    if (
        (param.typeSpec.kind === ClickParamTypeKind.Int ||
            param.typeSpec.kind === ClickParamTypeKind.Float ||
            param.typeSpec.kind === ClickParamTypeKind.IntRange ||
            param.typeSpec.kind === ClickParamTypeKind.FloatRange) &&
        param.nargs === 1
    ) {
        const isFloat =
            param.typeSpec.kind === ClickParamTypeKind.Float || param.typeSpec.kind === ClickParamTypeKind.FloatRange;
        return [
            {
                name: param.name,
                label,
                hint,
                placeholder: param.default !== undefined ? `default: ${param.default}` : `Enter number`,
                kind: ApprovalInputKind.Number,
                min: param.typeSpec.minValue,
                max: param.typeSpec.maxValue,
                step: isFloat ? 'any' : '1',
                required: effectiveRequired,
                value: val ?? '',
            },
        ];
    }

    return [
        {
            name: param.name,
            label,
            hint,
            placeholder:
                param.nargs > 1
                    ? `Enter ${param.nargs} space- or newline-separated values`
                    : (param.promptText ??
                      (param.default !== undefined ? `default: ${param.default}` : `Enter ${param.name}`)),
            kind: ApprovalInputKind.Text,
            required: effectiveRequired,
            value: val ?? '',
        },
    ];
}

export function buildClickApprovalInputFields(
    spec: ClickCommandSpec,
    activeSite: string | undefined,
    existingValues: Readonly<Record<string, string>> = {},
): ApprovalInputField[] {
    const fields: ApprovalInputField[] = [];
    const useSiteVal = existingValues[CLICK_USE_SITE_FIELD_NAME];
    const useSiteChecked = useSiteVal !== undefined ? useSiteVal === 'true' : spec.usesSiteContext;

    fields.push({
        name: CLICK_USE_SITE_FIELD_NAME,
        label: 'Pass --site',
        hint: spec.usesSiteContext ? 'Detected @pass_context / get_site() usage' : 'Optional for global bench commands',
        kind: ApprovalInputKind.Checkbox,
        checked: useSiteChecked,
    });
    fields.push({
        name: CLICK_SITE_FIELD_NAME,
        label: 'Site',
        hint: 'Active site (or "all")',
        placeholder: activeSite || 'site1.local',
        kind: ApprovalInputKind.Text,
        value: existingValues[CLICK_SITE_FIELD_NAME] ?? activeSite ?? '',
    });

    if (spec.parentGroupExternal) {
        fields.push({
            name: CLICK_PREFIX_FIELD_NAME,
            label: 'Command prefix / group',
            hint: `External group "${spec.parentGroupName ?? 'group'}" - adjust if its CLI name differs`,
            kind: ApprovalInputKind.Text,
            value: existingValues[CLICK_PREFIX_FIELD_NAME] ?? spec.parentGroupName ?? '',
        });
    }

    fields.push({
        name: CLICK_HELP_FIELD_NAME,
        label: `Show help (${spec.helpFlags[spec.helpFlags.length - 1] ?? '--help'})`,
        hint: 'Prints Click help and ignores parameter inputs',
        kind: ApprovalInputKind.Checkbox,
        checked: existingValues[CLICK_HELP_FIELD_NAME] === 'true',
    });

    if (spec.hasVersionOption) {
        fields.push({
            name: CLICK_VERSION_FIELD_NAME,
            label: `Show version (${spec.versionFlags[spec.versionFlags.length - 1] ?? '--version'})`,
            kind: ApprovalInputKind.Checkbox,
            checked: existingValues[CLICK_VERSION_FIELD_NAME] === 'true',
        });
    }

    const mandatoryFields: ApprovalInputField[] = [];
    const optionalFields: ApprovalInputField[] = [];
    for (const entry of groupParams(spec.params)) {
        if (entry.kind === 'flag_group') {
            const options: ApprovalInputOption[] = entry.params
                .filter((p) => p.primaryFlag)
                .map((p) => ({
                    label: `${p.primaryFlag} (${p.flagValue})`,
                    value: p.primaryFlag!,
                }));
            optionalFields.push({
                name: entry.name,
                label: entry.name,
                hint: 'mutually exclusive flag_value group',
                kind: ApprovalInputKind.Select,
                options,
                value: existingValues[entry.name] ?? '',
            });
            continue;
        }
        const built = buildSingleParamFields(entry.param, existingValues);
        if (entry.param.required) {
            mandatoryFields.push(...built);
        } else {
            optionalFields.push(...built);
        }
    }

    return [...mandatoryFields, ...fields, ...optionalFields];
}

function splitTokens(raw: string, preferNewline: boolean): string[] {
    if (preferNewline && raw.includes('\n')) {
        return raw
            .split(/\r?\n/)
            .map((s) => s.trim())
            .filter((s) => s.length > 0);
    }
    const tokens: string[] = [];
    const re = /"([^"]*)"|'([^']*)'|(\S+)/g;
    let match: RegExpExecArray | null;
    while ((match = re.exec(raw)) !== null) {
        tokens.push(match[1] ?? match[2] ?? match[3]);
    }
    return tokens;
}

function validateTypedValue(raw: string, typeSpec: ClickTypeSpec, label: string): string | undefined {
    switch (typeSpec.kind) {
        case ClickParamTypeKind.Int:
        case ClickParamTypeKind.IntRange: {
            if (!/^-?\d+$/.test(raw)) {
                return `Parameter "${label}" must be an integer.`;
            }
            const num = Number.parseInt(raw, 10);
            if (!typeSpec.clamp) {
                if (typeSpec.minValue !== undefined) {
                    const fail = typeSpec.minOpen ? num <= typeSpec.minValue : num < typeSpec.minValue;
                    if (fail) {
                        return `Parameter "${label}" must be ${typeSpec.minOpen ? '>' : '>='} ${typeSpec.minValue}.`;
                    }
                }
                if (typeSpec.maxValue !== undefined) {
                    const fail = typeSpec.maxOpen ? num >= typeSpec.maxValue : num > typeSpec.maxValue;
                    if (fail) {
                        return `Parameter "${label}" must be ${typeSpec.maxOpen ? '<' : '<='} ${typeSpec.maxValue}.`;
                    }
                }
            }
            return undefined;
        }
        case ClickParamTypeKind.Float:
        case ClickParamTypeKind.FloatRange: {
            const num = Number(raw);
            if (!Number.isFinite(num)) {
                return `Parameter "${label}" must be a number.`;
            }
            if (!typeSpec.clamp) {
                if (typeSpec.minValue !== undefined) {
                    const fail = typeSpec.minOpen ? num <= typeSpec.minValue : num < typeSpec.minValue;
                    if (fail) {
                        return `Parameter "${label}" must be ${typeSpec.minOpen ? '>' : '>='} ${typeSpec.minValue}.`;
                    }
                }
                if (typeSpec.maxValue !== undefined) {
                    const fail = typeSpec.maxOpen ? num >= typeSpec.maxValue : num > typeSpec.maxValue;
                    if (fail) {
                        return `Parameter "${label}" must be ${typeSpec.maxOpen ? '<' : '<='} ${typeSpec.maxValue}.`;
                    }
                }
            }
            return undefined;
        }
        case ClickParamTypeKind.Bool: {
            const low = raw.toLowerCase();
            if (!CLICK_BOOL_TRUE.has(low) && !CLICK_BOOL_FALSE.has(low)) {
                return `Parameter "${label}" must be a boolean (true/false/yes/no/1/0).`;
            }
            return undefined;
        }
        case ClickParamTypeKind.Uuid:
            return UUID_RE.test(raw) ? undefined : `Parameter "${label}" must be a valid UUID.`;
        case ClickParamTypeKind.Choice: {
            if (typeSpec.isDynamic || typeSpec.choices.length === 0) {
                return undefined;
            }
            const ok = typeSpec.caseSensitive
                ? typeSpec.choices.includes(raw)
                : typeSpec.choices.some((c) => c.toLowerCase() === raw.toLowerCase());
            return ok ? undefined : `Parameter "${label}" must be one of: ${typeSpec.choices.join(', ')}.`;
        }
        default:
            return undefined;
    }
}

export interface BuildCustomCommandInput {
    readonly spec: ClickCommandSpec;
    readonly activeSite?: string;
    readonly values: Readonly<Record<string, string>>;
    readonly mode: 'dialog' | 'terminal';
}

export type BuildCustomCommandResult =
    | {
          readonly ok: true;
          readonly argv: string[];
          readonly redactedPreview: string;
          readonly secretValues: string[];
          readonly omittedSecretFlags: string[];
      }
    | { readonly ok: false; readonly error: string };

function finalizeCustomArgv(
    argv: string[],
    secretIndices: ReadonlySet<number>,
    secretValues: string[],
    omittedSecretFlags: string[],
): BuildCustomCommandResult {
    const check = validateBenchArgv('custom-command', argv);
    if (!check.ok) {
        return { ok: false, error: check.reason ?? 'Arguments contain disallowed characters.' };
    }
    const previewTokens = argv.map((tok, idx) => (secretIndices.has(idx) ? '[REDACTED]' : tok));
    return {
        ok: true,
        argv,
        redactedPreview: redactSecrets(previewTokens.join(' ')),
        secretValues,
        omittedSecretFlags,
    };
}

export function buildBenchCustomCommandArgv(input: BuildCustomCommandInput): BuildCustomCommandResult {
    const { spec, values, mode } = input;
    const argv: string[] = [];
    const secretIndices = new Set<number>();
    const secretValues: string[] = [];
    const omittedSecretFlags: string[] = [];

    const useSite = values[CLICK_USE_SITE_FIELD_NAME] === 'true';
    const siteValue = (values[CLICK_SITE_FIELD_NAME] ?? input.activeSite ?? '').trim();
    if (useSite) {
        if (!siteValue) {
            return { ok: false, error: 'Site is required when "Pass --site" is checked.' };
        }
        argv.push('--site', siteValue);
    }

    if (spec.parentGroupExternal) {
        const prefix = (values[CLICK_PREFIX_FIELD_NAME] ?? '').trim();
        if (prefix) {
            argv.push(...splitTokens(prefix, false));
        }
    }
    argv.push(...spec.commandPath);

    if (values[CLICK_HELP_FIELD_NAME] === 'true') {
        argv.push(spec.helpFlags[spec.helpFlags.length - 1] ?? '--help');
        return finalizeCustomArgv(argv, secretIndices, secretValues, omittedSecretFlags);
    }
    if (spec.hasVersionOption && values[CLICK_VERSION_FIELD_NAME] === 'true') {
        argv.push(spec.versionFlags[spec.versionFlags.length - 1] ?? '--version');
        return finalizeCustomArgv(argv, secretIndices, secretValues, omittedSecretFlags);
    }

    const optionTokens: string[] = [];
    const optionSecretLocalIndices = new Set<number>();
    const positionalTokens: string[] = [];

    for (const entry of groupParams(spec.params)) {
        if (entry.kind === 'flag_group') {
            const picked = (values[entry.name] ?? '').trim();
            if (picked) {
                optionTokens.push(picked);
            }
            continue;
        }
        const param = entry.param;
        const raw = values[param.name] ?? '';
        const trimmed = raw.trim();

        if (isParamSecret(param) && mode === 'terminal') {
            if (param.primaryFlag) {
                omittedSecretFlags.push(param.primaryFlag);
            }
            continue;
        }

        if (param.isFlag && param.flagValue === undefined) {
            const checked = raw === 'true';
            const defaultChecked = isBoolTrueDefault(param.default);
            if (param.secondaryFlag && param.primaryFlag) {
                if (checked !== defaultChecked || param.default === undefined) {
                    optionTokens.push(checked ? param.primaryFlag : param.secondaryFlag);
                }
            } else if (checked && param.primaryFlag) {
                optionTokens.push(param.primaryFlag);
            }
            continue;
        }

        if (param.count) {
            if (!trimmed) {
                continue;
            }
            if (!/^\d+$/.test(trimmed)) {
                return { ok: false, error: `Count option "${param.name}" must be a non-negative integer.` };
            }
            const countNum = Math.min(20, Number.parseInt(trimmed, 10));
            const flag = param.shortFlags[0] ?? param.primaryFlag ?? `--${param.name}`;
            for (let i = 0; i < countNum; i += 1) {
                optionTokens.push(flag);
            }
            continue;
        }

        const effectiveRequired = param.required || (param.prompt && !param.default);
        if (!trimmed) {
            if (effectiveRequired) {
                return { ok: false, error: `Missing required parameter "${param.name}".` };
            }
            continue;
        }

        if (isParamSecret(param)) {
            if (param.confirmationPrompt) {
                const confirmVal = values[`${param.name}${CONFIRM_SUFFIX}`] ?? '';
                if (confirmVal !== raw) {
                    return { ok: false, error: `Confirmation values for "${param.name}" do not match.` };
                }
            }
            if (param.primaryFlag) {
                optionTokens.push(param.primaryFlag);
                optionSecretLocalIndices.add(optionTokens.length);
                optionTokens.push(raw);
                secretValues.push(raw);
            }
            continue;
        }

        if (param.multiple || param.nargs === -1) {
            const items = splitTokens(raw, true);
            for (const item of items) {
                const err = validateTypedValue(item, param.typeSpec, param.name);
                if (err) {
                    return { ok: false, error: err };
                }
                if (param.kind === ClickParamKind.Argument) {
                    positionalTokens.push(item);
                } else if (param.primaryFlag) {
                    optionTokens.push(param.primaryFlag, item);
                }
            }
            continue;
        }

        if (param.nargs > 1) {
            const parts = splitTokens(raw, true);
            if (parts.length !== param.nargs) {
                return { ok: false, error: `Parameter "${param.name}" expects exactly ${param.nargs} value(s).` };
            }
            for (let i = 0; i < parts.length; i += 1) {
                const itemType =
                    param.typeSpec.kind === ClickParamTypeKind.Tuple && param.typeSpec.tupleTypes[i]
                        ? param.typeSpec.tupleTypes[i]
                        : param.typeSpec;
                const err = validateTypedValue(parts[i], itemType, param.name);
                if (err) {
                    return { ok: false, error: err };
                }
            }
            if (param.kind === ClickParamKind.Argument) {
                positionalTokens.push(...parts);
            } else if (param.primaryFlag) {
                optionTokens.push(param.primaryFlag, ...parts);
            }
            continue;
        }

        const err = validateTypedValue(trimmed, param.typeSpec, param.name);
        if (err) {
            return { ok: false, error: err };
        }
        if (param.kind === ClickParamKind.Argument) {
            positionalTokens.push(trimmed);
        } else if (param.primaryFlag) {
            optionTokens.push(param.primaryFlag, trimmed);
        }
    }

    const baseLen = argv.length;
    for (const idx of optionSecretLocalIndices) {
        secretIndices.add(baseLen + idx);
    }
    argv.push(...optionTokens);
    if (positionalTokens.length > 0) {
        if (positionalTokens.some((tok) => tok.startsWith('-'))) {
            argv.push('--');
        }
        argv.push(...positionalTokens);
    }
    return finalizeCustomArgv(argv, secretIndices, secretValues, omittedSecretFlags);
}

export function redactCustomCommandOutput(text: string, secretValues: readonly string[]): string {
    let output = redactSecrets(text);
    for (const secret of secretValues) {
        if (secret.length < 4) {
            continue;
        }
        output = output.split(secret).join('[REDACTED]');
    }
    return output;
}
