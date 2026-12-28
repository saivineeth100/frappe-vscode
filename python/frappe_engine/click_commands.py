"""Pure-stdlib static AST parser for Click / custom Frappe bench commands (C06 layer).

Never imports ``click``, ``frappe``, or ``frappe_vscode`` and performs zero I/O so it can be
shared safely across CodeLens exclusion, Click CodeLens emission, and ``FR-CMD-001`` rules.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from enum import StrEnum
import re
from typing import Any


class ClickCommandKind(StrEnum):
    """Kind of Click command object."""

    COMMAND = "command"
    GROUP = "group"


class CommandOrigin(StrEnum):
    """Origin of a discovered Click / bench CLI command."""

    BENCH_CLI = "bench_cli"
    INSTALLED = "installed"
    CUSTOM = "custom"


class ClickParamKind(StrEnum):
    """Decorator kind for a Click parameter."""

    ARGUMENT = "argument"
    OPTION = "option"
    PASSWORD_OPTION = "password_option"
    CONFIRMATION_OPTION = "confirmation_option"
    VERSION_OPTION = "version_option"
    HELP_OPTION = "help_option"


class ClickParamTypeKind(StrEnum):
    """Supported Click parameter type kinds."""

    STRING = "string"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    UUID = "uuid"
    CHOICE = "choice"
    INT_RANGE = "int_range"
    FLOAT_RANGE = "float_range"
    DATE_TIME = "date_time"
    PATH = "path"
    FILE = "file"
    TUPLE = "tuple"
    CUSTOM = "custom"


class ClickContextDecorator(StrEnum):
    """Context-injection decorators excluded from user parameter inputs."""

    PASS_CONTEXT = "pass_context"
    PASS_OBJ = "pass_obj"
    MAKE_PASS_DECORATOR = "make_pass_decorator"


class ClickCompoundType(StrEnum):
    """Parameterized Click ParamType class names."""

    CHOICE = "Choice"
    INT_RANGE = "IntRange"
    FLOAT_RANGE = "FloatRange"
    DATE_TIME = "DateTime"
    PATH = "Path"
    FILE = "File"
    TUPLE = "Tuple"


_CLICK_COMMAND_CREATORS = frozenset(ClickCommandKind)
_CLICK_PARAM_DECORATORS = frozenset(ClickParamKind)
_CLICK_CONTEXT_DECORATORS = frozenset(ClickContextDecorator)
_CLICK_ALL_DECORATORS = _CLICK_COMMAND_CREATORS | _CLICK_PARAM_DECORATORS | _CLICK_CONTEXT_DECORATORS
_FRAPPE_COMMAND_DECORATORS = frozenset({ClickContextDecorator.PASS_CONTEXT})

_CLICK_SIMPLE_TYPE_SYMBOLS: dict[str, ClickParamTypeKind] = {
    "STRING": ClickParamTypeKind.STRING,
    "INT": ClickParamTypeKind.INT,
    "FLOAT": ClickParamTypeKind.FLOAT,
    "BOOL": ClickParamTypeKind.BOOL,
    "UUID": ClickParamTypeKind.UUID,
}
_PY_BUILTIN_TYPE_MAP: dict[str, ClickParamTypeKind] = {
    "str": ClickParamTypeKind.STRING,
    "int": ClickParamTypeKind.INT,
    "float": ClickParamTypeKind.FLOAT,
    "bool": ClickParamTypeKind.BOOL,
}
_SIMPLE_TYPE_MAP: dict[str, ClickParamTypeKind] = _CLICK_SIMPLE_TYPE_SYMBOLS | _PY_BUILTIN_TYPE_MAP
_CLICK_TYPE_NAMES = frozenset(_CLICK_SIMPLE_TYPE_SYMBOLS) | frozenset(ClickCompoundType)

_DEFAULT_PARAM_DECLS: dict[ClickParamKind, tuple[str, ...]] = {
    ClickParamKind.CONFIRMATION_OPTION: ("--yes",),
    ClickParamKind.PASSWORD_OPTION: ("--password",),
    ClickParamKind.HELP_OPTION: ("--help",),
    ClickParamKind.VERSION_OPTION: ("--version",),
}
_DEFAULT_HELP_FLAGS = _DEFAULT_PARAM_DECLS[ClickParamKind.HELP_OPTION]
_DEFAULT_VERSION_FLAGS = _DEFAULT_PARAM_DECLS[ClickParamKind.VERSION_OPTION]
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True, slots=True)
class ClickTypeSpec:
    kind: ClickParamTypeKind = ClickParamTypeKind.STRING
    raw_expr: str | None = None
    is_dynamic: bool = False
    choices: tuple[str, ...] = ()
    case_sensitive: bool = True
    min_value: int | float | None = None
    max_value: int | float | None = None
    min_open: bool = False
    max_open: bool = False
    clamp: bool = False
    formats: tuple[str, ...] = ()
    path_exists: bool = False
    file_okay: bool = True
    dir_okay: bool = True
    writable: bool = False
    readable: bool = True
    file_mode: str | None = None
    tuple_types: tuple[ClickTypeSpec, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "raw_expr": self.raw_expr,
            "is_dynamic": self.is_dynamic,
            "choices": list(self.choices),
            "case_sensitive": self.case_sensitive,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "min_open": self.min_open,
            "max_open": self.max_open,
            "clamp": self.clamp,
            "formats": list(self.formats),
            "path_exists": self.path_exists,
            "file_okay": self.file_okay,
            "dir_okay": self.dir_okay,
            "writable": self.writable,
            "readable": self.readable,
            "file_mode": self.file_mode,
            "tuple_types": [t.to_dict() for t in self.tuple_types],
        }


@dataclass(frozen=True, slots=True)
class ClickParamSpec:
    name: str
    kind: ClickParamKind
    param_decls: tuple[str, ...]
    primary_flag: str | None = None
    secondary_flag: str | None = None
    short_flags: tuple[str, ...] = ()
    type_spec: ClickTypeSpec = ClickTypeSpec()
    required: bool = False
    default: str | None = None
    default_is_dynamic: bool = False
    is_flag: bool = False
    flag_value: str | None = None
    multiple: bool = False
    count: bool = False
    nargs: int = 1
    help: str | None = None
    show_default: str | None = None
    metavar: str | None = None
    envvar: tuple[str, ...] = ()
    hidden: bool = False
    prompt: bool = False
    prompt_text: str | None = None
    confirmation_prompt: bool = False
    hide_input: bool = False
    is_eager: bool = False
    expose_value: bool = True
    callback_expr: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind.value,
            "param_decls": list(self.param_decls),
            "primary_flag": self.primary_flag,
            "secondary_flag": self.secondary_flag,
            "short_flags": list(self.short_flags),
            "type_spec": self.type_spec.to_dict(),
            "required": self.required,
            "default": self.default,
            "default_is_dynamic": self.default_is_dynamic,
            "is_flag": self.is_flag,
            "flag_value": self.flag_value,
            "multiple": self.multiple,
            "count": self.count,
            "nargs": self.nargs,
            "help": self.help,
            "show_default": self.show_default,
            "metavar": self.metavar,
            "envvar": list(self.envvar),
            "hidden": self.hidden,
            "prompt": self.prompt,
            "prompt_text": self.prompt_text,
            "confirmation_prompt": self.confirmation_prompt,
            "hide_input": self.hide_input,
            "is_eager": self.is_eager,
            "expose_value": self.expose_value,
            "callback_expr": self.callback_expr,
        }


@dataclass(frozen=True, slots=True)
class ClickCommandSpec:
    func_name: str
    name: str
    kind: ClickCommandKind
    command_path: tuple[str, ...]
    lineno: int
    end_lineno: int
    params: tuple[ClickParamSpec, ...] = ()
    help: str | None = None
    short_help: str | None = None
    hidden: bool = False
    deprecated: bool = False
    is_exported: bool = False
    has_commands_list: bool = False
    is_subcommand: bool = False
    parent_group_name: str | None = None
    parent_group_external: bool = False
    uses_site_context: bool = False
    has_help_option: bool = True
    help_flags: tuple[str, ...] = _DEFAULT_HELP_FLAGS
    has_version_option: bool = False
    version_flags: tuple[str, ...] = _DEFAULT_VERSION_FLAGS

    def to_dict(self) -> dict[str, Any]:
        return {
            "func_name": self.func_name,
            "name": self.name,
            "kind": self.kind.value,
            "command_path": list(self.command_path),
            "lineno": self.lineno,
            "end_lineno": self.end_lineno,
            "params": [p.to_dict() for p in self.params],
            "help": self.help,
            "short_help": self.short_help,
            "hidden": self.hidden,
            "deprecated": self.deprecated,
            "is_exported": self.is_exported,
            "has_commands_list": self.has_commands_list,
            "is_subcommand": self.is_subcommand,
            "parent_group_name": self.parent_group_name,
            "parent_group_external": self.parent_group_external,
            "uses_site_context": self.uses_site_context,
            "has_help_option": self.has_help_option,
            "help_flags": list(self.help_flags),
            "has_version_option": self.has_version_option,
            "version_flags": list(self.version_flags),
        }


@dataclass(frozen=True, slots=True)
class ClickImportIndex:
    module_aliases: frozenset[str]
    decorator_aliases: dict[str, str]
    type_aliases: dict[str, str]
    frappe_context_aliases: frozenset[str]
    get_site_aliases: frozenset[str]
    external_commands_imports: frozenset[str]


def is_commands_module_path(file_path: str) -> bool:
    norm = file_path.replace("\\", "/").lower()
    return norm.endswith("/commands.py") or norm == "commands.py" or "/commands/" in norm


def is_commands_entry_path(file_path: str) -> bool:
    """Return True for ``commands.py`` or ``commands/__init__.py`` entry modules."""
    norm = file_path.replace("\\", "/").lower()
    return (
        norm == "commands.py"
        or norm.endswith("/commands.py")
        or norm == "commands/__init__.py"
        or norm.endswith("/commands/__init__.py")
    )


def _safe_unparse(node: ast.AST | None) -> str | None:
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def _literal_str(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _literal_bool(node: ast.expr | None, default: bool = False) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        return node.value
    return default


def _literal_number(node: ast.expr | None) -> int | float | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, ast.USub)
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        return -node.operand.value
    return None


def _literal_str_sequence(node: ast.expr | None) -> tuple[str, ...] | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return (node.value,)
    if not isinstance(node, (ast.List, ast.Tuple)):
        return None
    items: list[str] = []
    for elt in node.elts:
        val = _literal_str(elt)
        if val is None:
            return None
        items.append(val)
    return tuple(items)


def _kwarg_map(call: ast.Call) -> dict[str, ast.expr]:
    return {kw.arg: kw.value for kw in call.keywords if kw.arg is not None}


def collect_click_imports(tree: ast.Module) -> ClickImportIndex:
    """Collect module, decorator, type, and Frappe command helper import aliases."""
    module_aliases: set[str] = set()
    decorator_aliases: dict[str, str] = {}
    type_aliases: dict[str, str] = {}
    frappe_context_aliases: set[str] = set()
    get_site_aliases: set[str] = set()
    external_commands_imports: set[str] = set()

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "click":
                    module_aliases.add(alias.asname or alias.name)
            continue
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue
        if node.module in ("click", "click.decorators", "click.types"):
            for alias in node.names:
                local = alias.asname or alias.name
                if alias.name in _CLICK_ALL_DECORATORS:
                    decorator_aliases[local] = alias.name
                if alias.name in _CLICK_TYPE_NAMES:
                    type_aliases[local] = alias.name
            continue
        if node.module == "frappe.commands" or node.module.endswith(".commands"):
            for alias in node.names:
                local = alias.asname or alias.name
                if alias.name in _FRAPPE_COMMAND_DECORATORS:
                    frappe_context_aliases.add(local)
                elif alias.name == "get_site":
                    get_site_aliases.add(local)
                else:
                    external_commands_imports.add(local)

    return ClickImportIndex(
        module_aliases=frozenset(module_aliases),
        decorator_aliases=decorator_aliases,
        type_aliases=type_aliases,
        frappe_context_aliases=frozenset(frappe_context_aliases),
        get_site_aliases=frozenset(get_site_aliases),
        external_commands_imports=frozenset(external_commands_imports),
    )


def _unwrap_decorator_target(decorator: ast.expr) -> ast.expr:
    return decorator.func if isinstance(decorator, ast.Call) else decorator


def _resolve_click_decorator_name(
    decorator: ast.expr,
    imports: ClickImportIndex,
) -> tuple[str | None, str | None]:
    """Return ``(canonical_decorator_name, receiver_name)`` if *decorator* is Click/Frappe CLI."""
    target = _unwrap_decorator_target(decorator)
    if isinstance(target, ast.Name):
        if target.id in imports.decorator_aliases:
            return imports.decorator_aliases[target.id], None
        if target.id in imports.frappe_context_aliases:
            return ClickContextDecorator.PASS_CONTEXT, None
        return None, None
    if not isinstance(target, ast.Attribute):
        return None, None
    if isinstance(target.value, ast.Name) and target.value.id in imports.module_aliases:
        if target.attr in _CLICK_ALL_DECORATORS:
            return target.attr, None
    if (
        isinstance(target.value, ast.Attribute)
        and isinstance(target.value.value, ast.Name)
        and target.value.value.id in imports.module_aliases
        and target.value.attr == "decorators"
        and target.attr in _CLICK_ALL_DECORATORS
    ):
        return target.attr, None
    if target.attr in _CLICK_COMMAND_CREATORS and isinstance(target.value, ast.Name):
        return target.attr, target.value.id
    return None, None


def find_commands_list_node(tree: ast.Module) -> ast.Assign | ast.AnnAssign | None:
    """Return the top-level ``commands = [...]`` assignment node if present."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "commands" for t in node.targets
        ):
            return node
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "commands"
        ):
            return node
    return None


def _dotted_expr_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _dotted_expr_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else None
    return None


def _collect_expr_command_names(
    node: ast.expr | None,
    local_lists: dict[str, set[str]] | None = None,
) -> set[str]:
    """Extract referenced command or submodule-list names from a list/concat/starred AST expr."""
    if node is None:
        return set()
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        names: set[str] = set()
        for elt in node.elts:
            target = elt.value if isinstance(elt, ast.Starred) else elt
            names.update(_collect_expr_command_names(target, local_lists))
        return names
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _collect_expr_command_names(node.left, local_lists) | _collect_expr_command_names(
            node.right, local_lists
        )
    if isinstance(node, ast.Name):
        if local_lists and node.id in local_lists:
            return set(local_lists[node.id])
        return {node.id}
    dotted = _dotted_expr_name(node)
    return {dotted} if dotted else set()


def _collect_function_returned_commands(func_node: ast.FunctionDef) -> set[str]:
    """Trace simple ``all_commands = a + b; return all_commands`` helpers like ``frappe.commands.get_commands``."""
    local_lists: dict[str, set[str]] = {}
    returned: set[str] = set()
    for stmt in func_node.body:
        if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.expr):
            vals = _collect_expr_command_names(stmt.value, local_lists)
            for tgt in stmt.targets:
                if isinstance(tgt, ast.Name):
                    local_lists[tgt.id] = vals
        elif isinstance(stmt, ast.Return) and stmt.value is not None:
            returned.update(_collect_expr_command_names(stmt.value, local_lists))
    return returned


def _collect_bench_root_add_commands(tree: ast.Module) -> set[str]:
    """Collect ``bench_command.add_command(<name>)`` registrations used by ``frappe/bench``."""
    exported: set[str] = set()
    for stmt in tree.body:
        if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)):
            continue
        call = stmt.value
        if (
            isinstance(call.func, ast.Attribute)
            and call.func.attr == "add_command"
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id == "bench_command"
            and call.args
        ):
            name = _dotted_expr_name(call.args[0])
            if name:
                exported.add(name)
    return exported


def collect_exported_command_names(tree: ast.Module, file_path: str) -> tuple[bool, set[str]]:
    """Return ``(has_commands_list, exported_names)`` for ``commands.py`` / ``commands/``."""
    if not is_commands_module_path(file_path):
        return False, set()
    assign = find_commands_list_node(tree)
    if assign is None:
        bench_cmds = _collect_bench_root_add_commands(tree)
        return (True, bench_cmds) if bench_cmds else (False, set())
    value = assign.value
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
        fn_map = {
            n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)
        }
        helper = fn_map.get(value.func.id)
        if helper is not None:
            return True, _collect_function_returned_commands(helper)
    return True, _collect_expr_command_names(value)


def _collect_group_map(tree: ast.Module, imports: ClickImportIndex) -> dict[str, tuple[str, str | None]]:
    """Map local group ``func_name -> (cli_name, parent_group_func_or_receiver)``."""
    groups: dict[str, tuple[str, str | None]] = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for dec in node.decorator_list:
            dec_name, receiver = _resolve_click_decorator_name(dec, imports)
            if dec_name != "group":
                continue
            if receiver is not None and receiver not in groups and receiver not in imports.external_commands_imports:
                continue
            cli_name = _extract_command_name(dec, node.name)
            groups[node.name] = (cli_name, receiver)
            break
    return groups


def _collect_add_command_bindings(tree: ast.Module, local_groups: set[str]) -> dict[str, tuple[str, str | None]]:
    """Map ``cmd_func_name -> (group_func_name, rename_override)`` from ``group.add_command(...)``."""
    bindings: dict[str, tuple[str, str | None]] = {}
    for node in tree.body:
        if not isinstance(node, ast.Expr) or not isinstance(node.value, ast.Call):
            continue
        call = node.value
        if not isinstance(call.func, ast.Attribute) or call.func.attr != "add_command":
            continue
        if not isinstance(call.func.value, ast.Name) or call.func.value.id not in local_groups:
            continue
        if not call.args or not isinstance(call.args[0], ast.Name):
            continue
        kwargs = _kwarg_map(call)
        name_node = call.args[1] if len(call.args) > 1 else kwargs.get("name")
        bindings[call.args[0].id] = (call.func.value.id, _literal_str(name_node))
    return bindings


def _extract_command_name(decorator: ast.expr, func_name: str) -> str:
    if isinstance(decorator, ast.Call):
        kwargs = _kwarg_map(decorator)
        name_node = decorator.args[0] if decorator.args else kwargs.get("name")
        lit = _literal_str(name_node)
        if lit:
            return lit
    return func_name.replace("_", "-")


def _resolve_type_symbol(node: ast.expr, imports: ClickImportIndex) -> str | None:
    if isinstance(node, ast.Name):
        if node.id in _SIMPLE_TYPE_MAP:
            return node.id
        return imports.type_aliases.get(node.id)
    if not isinstance(node, ast.Attribute):
        return None
    base = node.value
    if isinstance(base, ast.Name) and base.id in imports.module_aliases:
        return node.attr
    if (
        isinstance(base, ast.Attribute)
        and isinstance(base.value, ast.Name)
        and base.value.id in imports.module_aliases
        and base.attr == "types"
    ):
        return node.attr
    return None


def _parse_type_spec(node: ast.expr | None, imports: ClickImportIndex) -> ClickTypeSpec:
    if node is None:
        return ClickTypeSpec(kind=ClickParamTypeKind.STRING)
    raw = _safe_unparse(node)
    if isinstance(node, (ast.Tuple, ast.List)):
        items = tuple(_parse_type_spec(elt, imports) for elt in node.elts)
        return ClickTypeSpec(kind=ClickParamTypeKind.TUPLE, raw_expr=raw, tuple_types=items)
    target = node.func if isinstance(node, ast.Call) else node
    symbol = _resolve_type_symbol(target, imports)
    if symbol in _SIMPLE_TYPE_MAP:
        return ClickTypeSpec(kind=_SIMPLE_TYPE_MAP[symbol], raw_expr=raw)
    if not isinstance(node, ast.Call) or symbol is None:
        return ClickTypeSpec(kind=ClickParamTypeKind.CUSTOM, raw_expr=raw, is_dynamic=True)

    kwargs = _kwarg_map(node)
    match symbol:
        case ClickCompoundType.CHOICE:
            choices_node = node.args[0] if node.args else kwargs.get("choices")
            choices = _literal_str_sequence(choices_node)
            case_sensitive = _literal_bool(kwargs.get("case_sensitive"), True)
            if choices is None:
                return ClickTypeSpec(
                    kind=ClickParamTypeKind.CHOICE,
                    raw_expr=raw,
                    is_dynamic=True,
                    case_sensitive=case_sensitive,
                )
            return ClickTypeSpec(
                kind=ClickParamTypeKind.CHOICE,
                raw_expr=raw,
                choices=choices,
                case_sensitive=case_sensitive,
            )
        case ClickCompoundType.INT_RANGE | ClickCompoundType.FLOAT_RANGE:
            kind = (
                ClickParamTypeKind.INT_RANGE
                if symbol == ClickCompoundType.INT_RANGE
                else ClickParamTypeKind.FLOAT_RANGE
            )
            min_node = node.args[0] if len(node.args) > 0 else kwargs.get("min")
            max_node = node.args[1] if len(node.args) > 1 else kwargs.get("max")
            return ClickTypeSpec(
                kind=kind,
                raw_expr=raw,
                min_value=_literal_number(min_node),
                max_value=_literal_number(max_node),
                min_open=_literal_bool(kwargs.get("min_open"), False),
                max_open=_literal_bool(kwargs.get("max_open"), False),
                clamp=_literal_bool(kwargs.get("clamp"), False),
            )
        case ClickCompoundType.DATE_TIME:
            fmts_node = node.args[0] if node.args else kwargs.get("formats")
            fmts = _literal_str_sequence(fmts_node) or ()
            return ClickTypeSpec(kind=ClickParamTypeKind.DATE_TIME, raw_expr=raw, formats=fmts)
        case ClickCompoundType.PATH:
            return ClickTypeSpec(
                kind=ClickParamTypeKind.PATH,
                raw_expr=raw,
                path_exists=_literal_bool(kwargs.get("exists"), False),
                file_okay=_literal_bool(kwargs.get("file_okay"), True),
                dir_okay=_literal_bool(kwargs.get("dir_okay"), True),
                writable=_literal_bool(kwargs.get("writable"), False),
                readable=_literal_bool(kwargs.get("readable"), True),
            )
        case ClickCompoundType.FILE:
            mode_node = node.args[0] if node.args else kwargs.get("mode")
            return ClickTypeSpec(
                kind=ClickParamTypeKind.FILE,
                raw_expr=raw,
                file_mode=_literal_str(mode_node) or "r",
            )
        case ClickCompoundType.TUPLE:
            types_node = node.args[0] if node.args else kwargs.get("types")
            if isinstance(types_node, (ast.List, ast.Tuple)):
                return ClickTypeSpec(
                    kind=ClickParamTypeKind.TUPLE,
                    raw_expr=raw,
                    tuple_types=tuple(_parse_type_spec(elt, imports) for elt in types_node.elts),
                )
            return ClickTypeSpec(kind=ClickParamTypeKind.TUPLE, raw_expr=raw, is_dynamic=True)
        case _:
            return ClickTypeSpec(kind=ClickParamTypeKind.CUSTOM, raw_expr=raw, is_dynamic=True)


def _derive_param_decls(
    decls: tuple[str, ...],
) -> tuple[str | None, str | None, str | None, tuple[str, ...]]:
    """Return ``(param_name, primary_flag, secondary_flag, short_flags)`` following Click rules."""
    explicit_name: str | None = None
    primary_flag: str | None = None
    secondary_flag: str | None = None
    short_flags: list[str] = []

    for decl in decls:
        if "/" in decl and decl.startswith("-"):
            parts = [p.strip() for p in decl.split("/", 1)]
            if primary_flag is None:
                primary_flag = parts[0]
            if secondary_flag is None and len(parts) > 1 and parts[1]:
                secondary_flag = parts[1]
            continue
        if decl.startswith("--"):
            if primary_flag is None:
                primary_flag = decl
            continue
        if decl.startswith("-") and len(decl) >= 2:
            short_flags.append(decl)
            continue
        if _IDENTIFIER_RE.match(decl):
            explicit_name = decl

    if explicit_name:
        return explicit_name, primary_flag, secondary_flag, tuple(short_flags)
    if primary_flag:
        return primary_flag.lstrip("-").replace("-", "_"), primary_flag, secondary_flag, tuple(short_flags)
    if short_flags:
        return short_flags[0].lstrip("-").replace("-", "_"), short_flags[0], secondary_flag, tuple(short_flags)
    return None, primary_flag, secondary_flag, tuple(short_flags)


def _parse_default(node: ast.expr | None) -> tuple[str | None, bool]:
    if node is None:
        return None, False
    if isinstance(node, ast.Constant):
        return repr(node.value) if isinstance(node.value, str) else str(node.value), False
    if isinstance(node, (ast.List, ast.Tuple, ast.Dict, ast.Set, ast.UnaryOp)):
        try:
            ast.literal_eval(node)
            return _safe_unparse(node), False
        except Exception:
            return _safe_unparse(node), True
    return _safe_unparse(node), True


def _parse_envvar(node: ast.expr | None) -> tuple[str, ...]:
    if node is None:
        return ()
    seq = _literal_str_sequence(node)
    if seq is not None:
        return seq
    raw = _safe_unparse(node)
    return (raw,) if raw else ()


def _parse_param_decorator(
    dec_name: str,
    decorator: ast.expr,
    imports: ClickImportIndex,
) -> ClickParamSpec | None:
    if not isinstance(decorator, ast.Call):
        return None
    kind = ClickParamKind(dec_name)
    kwargs = _kwarg_map(decorator)

    start_idx = 1 if kind is ClickParamKind.VERSION_OPTION and decorator.args else 0
    decls = tuple(s for a in decorator.args[start_idx:] if (s := _literal_str(a)) is not None)
    if not decls and kind in _DEFAULT_PARAM_DECLS:
        decls = _DEFAULT_PARAM_DECLS[kind]

    name, primary_flag, secondary_flag, short_flags = _derive_param_decls(decls)
    if not name:
        name = dec_name

    type_spec = _parse_type_spec(kwargs.get("type"), imports)
    default_text, default_is_dynamic = _parse_default(kwargs.get("default"))
    nargs_num = _literal_number(kwargs.get("nargs"))
    nargs = int(nargs_num) if isinstance(nargs_num, (int, float)) else 1
    if nargs == 1 and type_spec.kind is ClickParamTypeKind.TUPLE and type_spec.tuple_types:
        nargs = len(type_spec.tuple_types)

    has_flag_value = "flag_value" in kwargs
    is_flag = (
        _literal_bool(kwargs.get("is_flag"), False)
        or secondary_flag is not None
        or has_flag_value
        or kind is ClickParamKind.CONFIRMATION_OPTION
    )
    flag_value = _literal_str(kwargs.get("flag_value"))
    if flag_value is None and has_flag_value:
        flag_value = _safe_unparse(kwargs.get("flag_value"))

    multiple = _literal_bool(kwargs.get("multiple"), False)
    count = _literal_bool(kwargs.get("count"), False)
    prompt_node = kwargs.get("prompt")
    prompt_text = _literal_str(prompt_node)
    prompt = bool(prompt_text) or _literal_bool(prompt_node, False) or kind is ClickParamKind.PASSWORD_OPTION
    hide_input = _literal_bool(kwargs.get("hide_input"), False) or kind is ClickParamKind.PASSWORD_OPTION
    confirmation_prompt = (
        _literal_bool(kwargs.get("confirmation_prompt"), False)
        or kind is ClickParamKind.PASSWORD_OPTION
        and _literal_bool(kwargs.get("confirmation_prompt"), True)
    )
    if kind is ClickParamKind.ARGUMENT:
        default_required = default_text is None and nargs != -1
        required = _literal_bool(kwargs.get("required"), default_required)
    else:
        required = _literal_bool(kwargs.get("required"), False)

    show_default_node = kwargs.get("show_default")
    show_default = _safe_unparse(show_default_node) if show_default_node is not None else None

    return ClickParamSpec(
        name=name,
        kind=kind,
        param_decls=decls,
        primary_flag=primary_flag,
        secondary_flag=secondary_flag,
        short_flags=short_flags,
        type_spec=type_spec,
        required=required,
        default=default_text,
        default_is_dynamic=default_is_dynamic,
        is_flag=is_flag,
        flag_value=flag_value,
        multiple=multiple,
        count=count,
        nargs=nargs,
        help=_literal_str(kwargs.get("help")),
        show_default=show_default,
        metavar=_literal_str(kwargs.get("metavar")),
        envvar=_parse_envvar(kwargs.get("envvar")),
        hidden=_literal_bool(kwargs.get("hidden"), False),
        prompt=prompt,
        prompt_text=prompt_text,
        confirmation_prompt=confirmation_prompt,
        hide_input=hide_input,
        is_eager=_literal_bool(kwargs.get("is_eager"), False),
        expose_value=_literal_bool(kwargs.get("expose_value"), True),
        callback_expr=_safe_unparse(kwargs.get("callback")),
    )


def _uses_frappe_site_context(node: ast.FunctionDef, imports: ClickImportIndex) -> bool:
    has_frappe_pass_ctx = any(
        isinstance(_unwrap_decorator_target(dec), ast.Name)
        and _unwrap_decorator_target(dec).id in imports.frappe_context_aliases  # type: ignore[union-attr]
        for dec in node.decorator_list
    )
    if has_frappe_pass_ctx:
        return True
    if not imports.get_site_aliases:
        return False
    for inner in ast.walk(node):
        if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
            if inner.func.id in imports.get_site_aliases:
                return True
    return False


def _resolve_group_chain(
    group_name: str,
    groups: dict[str, tuple[str, str | None]],
) -> tuple[str, ...]:
    """Walk local parent group chain safely with cycle protection."""
    parts: list[str] = []
    seen: set[str] = set()
    curr: str | None = group_name
    while curr is not None and curr not in seen and curr in groups:
        seen.add(curr)
        cli_name, parent = groups[curr]
        parts.append(cli_name)
        curr = parent
    parts.reverse()
    return tuple(parts)


def is_click_or_bench_command_node(
    node: ast.FunctionDef,
    *,
    file_path: str,
    tree: ast.Module,
    imports: ClickImportIndex | None = None,
    exported_commands: set[str] | None = None,
    local_groups: set[str] | None = None,
) -> bool:
    """Return True if *node* is a Click / custom bench CLI command definition."""
    eff_imports = imports if imports is not None else collect_click_imports(tree)
    if exported_commands is None:
        _, exported_commands = collect_exported_command_names(tree, file_path)
    if node.name in exported_commands:
        return True

    is_cmd_mod = is_commands_module_path(file_path)
    eff_groups = local_groups if local_groups is not None else set(_collect_group_map(tree, eff_imports))
    for dec in node.decorator_list:
        dec_name, receiver = _resolve_click_decorator_name(dec, eff_imports)
        if dec_name is None:
            continue
        if receiver is None or receiver in eff_groups or is_cmd_mod:
            return True
    return False


def collect_click_command_specs(file_path: str, source: str) -> tuple[ClickCommandSpec, ...]:
    """Parse all Click commands/groups from *source* purely via AST (zero I/O/imports)."""
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError:
        return ()

    imports = collect_click_imports(tree)
    is_cmd_mod = is_commands_module_path(file_path)
    has_commands_list, exported = collect_exported_command_names(tree, file_path)
    groups = _collect_group_map(tree, imports)
    add_cmd_bindings = _collect_add_command_bindings(tree, set(groups))

    specs: list[ClickCommandSpec] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        spec = _build_command_spec(
            node,
            imports=imports,
            is_cmd_mod=is_cmd_mod,
            has_commands_list=has_commands_list,
            exported=exported,
            groups=groups,
            add_cmd_bindings=add_cmd_bindings,
        )
        if spec is not None:
            specs.append(spec)
    return tuple(specs)


def _build_command_spec(
    node: ast.FunctionDef,
    *,
    imports: ClickImportIndex,
    is_cmd_mod: bool,
    has_commands_list: bool,
    exported: set[str],
    groups: dict[str, tuple[str, str | None]],
    add_cmd_bindings: dict[str, tuple[str, str | None]],
) -> ClickCommandSpec | None:
    cmd_kind: ClickCommandKind | None = None
    cmd_dec: ast.expr | None = None
    parent_receiver: str | None = None
    params: list[ClickParamSpec] = []
    help_flags: tuple[str, ...] = _DEFAULT_HELP_FLAGS
    has_version_option = False
    version_flags: tuple[str, ...] = _DEFAULT_VERSION_FLAGS

    # Parse bottom-to-top so parameters match Click's registration order.
    for dec in reversed(node.decorator_list):
        dec_name, receiver = _resolve_click_decorator_name(dec, imports)
        if dec_name is None:
            continue
        if dec_name in _CLICK_COMMAND_CREATORS:
            if receiver is not None and receiver not in groups and not is_cmd_mod:
                continue
            cmd_kind = ClickCommandKind(dec_name)
            cmd_dec = dec
            parent_receiver = receiver
            continue
        if dec_name not in _CLICK_PARAM_DECORATORS:
            continue
        parsed = _parse_param_decorator(dec_name, dec, imports)
        if parsed is None:
            continue
        if parsed.kind is ClickParamKind.HELP_OPTION:
            help_flags = parsed.param_decls or _DEFAULT_HELP_FLAGS
            continue
        if parsed.kind is ClickParamKind.VERSION_OPTION:
            has_version_option = True
            version_flags = parsed.param_decls or _DEFAULT_VERSION_FLAGS
            continue
        params.append(parsed)

    if cmd_kind is None or cmd_dec is None:
        return None

    kwargs = _kwarg_map(cmd_dec) if isinstance(cmd_dec, ast.Call) else {}
    cli_name = _extract_command_name(cmd_dec, node.name)
    is_subcommand = False
    parent_group_external = False
    parent_group_name = parent_receiver
    path_prefix: tuple[str, ...] = ()

    if parent_receiver is not None:
        is_subcommand = True
        if parent_receiver in groups:
            path_prefix = _resolve_group_chain(parent_receiver, groups)
        else:
            parent_group_external = True
    elif node.name in add_cmd_bindings:
        grp_name, rename = add_cmd_bindings[node.name]
        is_subcommand = True
        parent_group_name = grp_name
        path_prefix = _resolve_group_chain(grp_name, groups)
        if rename:
            cli_name = rename

    command_path = (*path_prefix, cli_name)
    docstring = ast.get_docstring(node)
    cmd_help = _literal_str(kwargs.get("help")) or (docstring.splitlines()[0].strip() if docstring else None)
    return ClickCommandSpec(
        func_name=node.name,
        name=cli_name,
        kind=cmd_kind,
        command_path=command_path,
        lineno=node.lineno,
        end_lineno=getattr(node, "end_lineno", None) or node.lineno,
        params=tuple(params),
        help=cmd_help,
        short_help=_literal_str(kwargs.get("short_help")),
        hidden=_literal_bool(kwargs.get("hidden"), False),
        deprecated=_literal_bool(kwargs.get("deprecated"), False),
        is_exported=node.name in exported,
        has_commands_list=has_commands_list,
        is_subcommand=is_subcommand,
        parent_group_name=parent_group_name,
        parent_group_external=parent_group_external,
        uses_site_context=_uses_frappe_site_context(node, imports),
        has_help_option=True,
        help_flags=help_flags,
        has_version_option=has_version_option,
        version_flags=version_flags,
    )


def _format_param_type_label(spec: ClickTypeSpec) -> str:
    if spec.kind is ClickParamTypeKind.CHOICE and spec.choices:
        return "Choice(" + " | ".join(spec.choices[:6]) + (" | …" if len(spec.choices) > 6 else "") + ")"
    if spec.kind in (ClickParamTypeKind.INT_RANGE, ClickParamTypeKind.FLOAT_RANGE):
        lo = "" if spec.min_value is None else str(spec.min_value)
        hi = "" if spec.max_value is None else str(spec.max_value)
        return f"{spec.kind.value}[{lo}..{hi}]"
    if spec.kind is ClickParamTypeKind.TUPLE and spec.tuple_types:
        return "(" + ", ".join(t.kind.value for t in spec.tuple_types) + ")"
    return spec.kind.value


def format_click_command_hover_markdown(
    spec: ClickCommandSpec,
    *,
    origin: str | None = None,
) -> str:
    """Format rich Markdown hover documentation for a Click / bench CLI command or group."""
    cmd_label = " ".join(spec.command_path) or spec.name
    kind_title = "Bench Command Group" if spec.kind is ClickCommandKind.GROUP else "Bench Command"
    badges: list[str] = []
    if origin == CommandOrigin.BENCH_CLI.value:
        badges.append("Bench CLI")
    elif origin == CommandOrigin.INSTALLED.value:
        badges.append("Installed")
    elif origin == CommandOrigin.CUSTOM.value:
        badges.append("Custom")
    if spec.is_subcommand:
        badges.append(f"Subcommand of `{spec.parent_group_name or 'group'}`")
    elif spec.has_commands_list:
        badges.append("Exported" if spec.is_exported else "Unexported (add to `commands = [...]`)")
    if spec.uses_site_context:
        badges.append("Uses `--site` context")
    if spec.deprecated:
        badges.append("Deprecated")
    if spec.hidden:
        badges.append("Hidden")

    lines = [f"### {kind_title}: `bench {cmd_label}`"]
    if badges:
        lines.append(" · ".join(f"**{b}**" if b.startswith(("Unexported", "Deprecated")) else b for b in badges))
    if spec.help:
        lines.extend(["", spec.help])

    ordered_params = sorted(spec.params, key=lambda p: (not p.required, p.kind is not ClickParamKind.ARGUMENT))
    if ordered_params:
        lines.extend(
            [
                "",
                "| Kind | Name / Flag | Type | Required | Default | Help |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for p in ordered_params:
            display_flag = (
                f"`<{p.name}>`"
                if p.kind is ClickParamKind.ARGUMENT
                else " / ".join(f"`{d}`" for d in p.param_decls) or f"`{p.name}`"
            )
            type_label = _format_param_type_label(p.type_spec)
            if p.is_flag:
                type_label = "flag"
            elif p.count:
                type_label = "count"
            if p.multiple:
                type_label += " (multi)"
            req_text = "Yes" if p.required else "No"
            def_text = f"`{p.default}`" if p.default is not None else "-"
            help_text = (p.help or "-").replace("|", "\\|").replace("\n", " ")
            lines.append(f"| {p.kind.value} | {display_flag} | `{type_label}` | {req_text} | {def_text} | {help_text} |")

    site_part = "[--site <site>] " if spec.uses_site_context else ""
    arg_parts = [f"<{p.name}>" for p in ordered_params if p.kind is ClickParamKind.ARGUMENT]
    if any(p.kind is not ClickParamKind.ARGUMENT for p in ordered_params):
        arg_parts.append("[options]")
    usage = " ".join(part for part in (f"bench {site_part}{cmd_label}", *arg_parts) if part)
    lines.extend(["", "```bash", usage, "```"])
    return "\n".join(lines)
