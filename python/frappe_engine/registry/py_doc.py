"""Baseline v16 Document instance (doc.*) method specifications."""

from __future__ import annotations

from .types import ArgRole, ArgSpec, DocMethodSpec

DOC_METHOD_SPECS: tuple[DocMethodSpec, ...] = (
    DocMethodSpec(
        name='add_comment',
        kwargs=('comment_type', 'text', 'comment_email', 'comment_by'),
        summary='Add a comment to this document.',
        signature="def add_comment(comment_type: str = 'Comment', text: str | None = None, comment_email: str | None = None, comment_by: str | None = None)",
        source_ref='frappe/model/document.py:2584',
    ),
    DocMethodSpec(
        name='add_seen',
        kwargs=('user',),
        summary='add the given/current user to list of users who have seen this document (_seen)',
        signature='def add_seen(user = None)',
        source_ref='frappe/model/document.py:2607',
    ),
    DocMethodSpec(
        name='add_tag',
        kwargs=('tag', 'color', 'app'),
        summary='Add a Tag to this document, for `app`, else the app this DocType belongs to',
        signature='def add_tag(tag, color: str | None = None, app: str | None = None)',
        source_ref='frappe/model/document.py:2810',
    ),
    DocMethodSpec(
        name='add_viewed',
        kwargs=('user', 'force', 'unique_views'),
        summary='Add a view log for the current document',
        signature='def add_viewed(user = None, force = False, unique_views = False)',
        source_ref='frappe/model/document.py:2624',
    ),
    DocMethodSpec(
        name='append',
        args=(
            ArgSpec(ArgRole.TABLE_FIELD, pos=0, kwargs=('key',), semantic_kind='TableFieldName(ref=self.doctype)'),
            ArgSpec(ArgRole.CHILD_ROW_DICT, pos=1, kwargs=('value',), semantic_kind='ChildRowDict(ref=self.doctype.key.options)'),
        ),
        kwargs=('key', 'value', 'position'),
        returns_child_doc=True,
        summary='Append an item to a child table.',
        signature='def append(key: str, value: D | dict | None = None, position: int = -1) -> D',
        return_type='`DocumentInstance(ref=self.doctype.key.options)`',
        source_ref='frappe/model/document.py:2982',
    ),
    DocMethodSpec(
        name='as_dict',
        kwargs=('no_nulls', 'no_default_fields', 'convert_dates_to_str', 'no_child_table_fields', 'no_private_properties', 'ignore_computed_child_tables'),
        signature='def as_dict(no_nulls = False, no_default_fields = False, convert_dates_to_str = False, no_child_table_fields = False, no_private_properties = False, *, ignore_computed_child_tables = False) -> dict',
        return_type='`dict`',
        source_ref='frappe/model/document.py:3283',
    ),
    DocMethodSpec(
        name='cancel',
        summary='Cancel the document. Sets `docstatus` = 2, then saves.',
        signature='def cancel()',
        source_ref='frappe/model/document.py:2186',
    ),
    DocMethodSpec(
        name='check_permission',
        args=(
            ArgSpec(ArgRole.PERMISSION_TYPE, pos=0, kwargs=('permtype',), semantic_kind='PermissionType'),
        ),
        kwargs=('permtype', 'permlevel'),
        summary='Raise `frappe.PermissionError` if not permitted',
        signature="def check_permission(permtype = 'read', permlevel = None)",
        source_ref='frappe/model/document.py:978',
    ),
    DocMethodSpec(
        name='db_get',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='get database value for this fieldname',
        signature='def db_get(fieldname)',
        source_ref='frappe/model/document.py:2415',
    ),
    DocMethodSpec(
        name='db_insert',
        kwargs=('ignore_if_duplicate',),
        summary='INSERT the document (with valid columns) in the database.',
        signature='def db_insert(ignore_if_duplicate = False)',
        source_ref='frappe/model/document.py:3364',
    ),
    DocMethodSpec(
        name='db_set',
        args=(
            ArgSpec(ArgRole.FIELD_VALUE_MAP, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype) | FieldValueMap(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'value', 'update_modified', 'notify', 'commit'),
        summary='Set a value in the document object, update the timestamp and update the database.',
        signature='def db_set(fieldname, value = None, update_modified = True, notify = False, commit = False)',
        source_ref='frappe/model/document.py:2354',
    ),
    DocMethodSpec(
        name='db_update',
        signature='def db_update()',
        source_ref='frappe/model/document.py:3463',
    ),
    DocMethodSpec(
        name='delete',
        kwargs=('ignore_permissions', 'force', 'delete_permanently'),
        summary='Delete document.',
        signature='def delete(ignore_permissions = False, force = False, *, delete_permanently = False)',
        source_ref='frappe/model/document.py:2217',
    ),
    DocMethodSpec(
        name='delete_key',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('key',),
        signature='def delete_key(key)',
        source_ref='frappe/model/document.py:2978',
    ),
    DocMethodSpec(
        name='discard',
        summary='Discard the draft document. Sets `docstatus` = 2 with db_set.',
        signature='def discard()',
        source_ref='frappe/model/document.py:2191',
        since='16',
    ),
    DocMethodSpec(
        name='extend',
        args=(
            ArgSpec(ArgRole.TABLE_FIELD, pos=0, kwargs=('key',), semantic_kind='TableFieldName(ref=self.doctype)'),
        ),
        kwargs=('key', 'value'),
        signature='def extend(key, value)',
        source_ref='frappe/model/document.py:3037',
    ),
    DocMethodSpec(
        name='get',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
            ArgSpec(ArgRole.FILTERS, pos=1, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=self.doctype)'),
        ),
        kwargs=('key', 'filters', 'limit', 'default'),
        signature='def get(key, filters = None, limit = None, default = None)',
        source_ref='frappe/model/document.py:2942',
    ),
    DocMethodSpec(
        name='get_db_value',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('key',),
        signature='def get_db_value(key)',
        source_ref='frappe/model/document.py:2939',
    ),
    DocMethodSpec(
        name='get_doc_before_save',
        returns_doc=True,
        signature="def get_doc_before_save() -> 'Self'",
        return_type="`'Self'`",
        source_ref='frappe/model/document.py:1283',
    ),
    DocMethodSpec(
        name='get_formatted',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'doc', 'currency', 'absolute_value', 'translated', 'format'),
        signature='def get_formatted(fieldname, doc = None, currency = None, absolute_value = False, translated = False, format = None)',
        source_ref='frappe/model/document.py:4095',
    ),
    DocMethodSpec(
        name='get_label_from_fieldname',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='Return the associated label for fieldname.',
        signature='def get_label_from_fieldname(fieldname)',
        source_ref='frappe/model/document.py:3565',
    ),
    DocMethodSpec(
        name='get_onload',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('key',),
        signature='def get_onload(key = None)',
        source_ref='frappe/model/document.py:2709',
    ),
    DocMethodSpec(
        name='get_parentfield_of_doctype',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype',),
        signature='def get_parentfield_of_doctype(doctype)',
        source_ref='frappe/model/document.py:3342',
    ),
    DocMethodSpec(
        name='get_password',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'raise_exception'),
        signature="def get_password(fieldname = 'password', raise_exception = True)",
        source_ref='frappe/model/document.py:4055',
    ),
    DocMethodSpec(
        name='get_table_field_doctype',
        args=(
            ArgSpec(ArgRole.TABLE_FIELD, pos=0, kwargs=('fieldname',), semantic_kind='TableFieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        signature='def get_table_field_doctype(fieldname)',
        source_ref='frappe/model/document.py:3339',
    ),
    DocMethodSpec(
        name='get_title',
        summary='Get the document title based on title_field or `title` or `name`',
        signature='def get_title()',
        source_ref='frappe/model/document.py:1343',
    ),
    DocMethodSpec(
        name='get_valid_dict',
        kwargs=('sanitize', 'convert_dates_to_str', 'ignore_nulls', 'ignore_virtual'),
        signature='def get_valid_dict(sanitize = True, convert_dates_to_str = False, ignore_nulls = False, ignore_virtual = False) -> _dict',
        return_type='`_dict`',
        source_ref='frappe/model/document.py:3138',
    ),
    DocMethodSpec(
        name='get_value',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype) | FieldList(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        signature='def get_value(fieldname)',
        source_ref='frappe/model/document.py:4216',
    ),
    DocMethodSpec(
        name='get_value_before_save',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype) | FieldList(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='Returns value of a field before saving',
        signature='def get_value_before_save(fieldname)',
        source_ref='frappe/model/document.py:1307',
    ),
    DocMethodSpec(
        name='getone',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
            ArgSpec(ArgRole.FILTERS, pos=1, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=self.doctype)'),
        ),
        kwargs=('key', 'filters'),
        signature='def getone(key, filters = None)',
        source_ref='frappe/model/document.py:2960',
    ),
    DocMethodSpec(
        name='has_permission',
        args=(
            ArgSpec(ArgRole.PERMISSION_TYPE, pos=0, kwargs=('permtype',), semantic_kind='PermissionType'),
        ),
        kwargs=('permtype', 'debug', 'user'),
        summary="Call `frappe.permissions.has_permission` if `ignore_permissions` flag isn't truthy",
        signature="def has_permission(permtype = 'read', *, debug = False, user = None) -> bool",
        return_type='`bool`',
        source_ref='frappe/model/document.py:983',
    ),
    DocMethodSpec(
        name='has_permlevel_access_to',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'df', 'permission_type'),
        signature="def has_permlevel_access_to(fieldname, df = None, permission_type = 'read')",
        source_ref='frappe/model/document.py:1728',
    ),
    DocMethodSpec(
        name='has_value_changed',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='Return True if value has changed before and after saving.',
        signature='def has_value_changed(fieldname)',
        source_ref='frappe/model/document.py:1286',
    ),
    DocMethodSpec(
        name='in_format_data',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='Compatibility shim for third-party server-side print templates.',
        signature='def in_format_data(fieldname)',
        source_ref='frappe/model/document.py:4162',
    ),
    DocMethodSpec(
        name='insert',
        kwargs=('ignore_permissions', 'ignore_links', 'ignore_if_duplicate', 'ignore_mandatory', 'set_name', 'set_child_names'),
        returns_doc=True,
        summary='Insert the document in the database (as a new document).',
        signature="def insert(ignore_permissions = None, ignore_links = None, ignore_if_duplicate = False, ignore_mandatory = None, set_name = None, set_child_names = True) -> 'Self'",
        return_type="`'Self'`",
        source_ref='frappe/model/document.py:1019',
    ),
    DocMethodSpec(
        name='is_child_table_same',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname',),
        summary='Validate child table is same as original table before saving',
        signature='def is_child_table_same(fieldname)',
        source_ref='frappe/model/document.py:1575',
    ),
    DocMethodSpec(
        name='is_new',
        signature='def is_new() -> bool',
        return_type='`bool`',
        source_ref='frappe/model/document.py:3263',
    ),
    DocMethodSpec(
        name='is_print_hide',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'df', 'for_print'),
        summary='Return True if fieldname is to be hidden for print.',
        signature='def is_print_hide(fieldname, df = None, for_print = True)',
        source_ref='frappe/model/document.py:4133',
    ),
    DocMethodSpec(
        name='precision',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
            ArgSpec(ArgRole.TABLE_FIELD, pos=1, kwargs=('parentfield',), semantic_kind='TableFieldName(ref=parent_doc.doctype)'),
        ),
        kwargs=('fieldname', 'parentfield'),
        summary='Return float precision for a particular field (or get global default).',
        signature='def precision(fieldname, parentfield = None) -> int | None',
        return_type='`int',
        source_ref='frappe/model/document.py:4066',
    ),
    DocMethodSpec(
        name='queue_action',
        kwargs=('action',),
        summary='Run an action in background. If the action has an inner function,',
        signature='def queue_action(action, **kwargs)',
        source_ref='frappe/model/document.py:2712',
    ),
    DocMethodSpec(
        name='raise_no_permission_to',
        args=(
            ArgSpec(ArgRole.PERMISSION_TYPE, pos=0, kwargs=('perm_type',), semantic_kind='PermissionType'),
        ),
        kwargs=('perm_type',),
        summary='Raise `frappe.PermissionError`.',
        signature='def raise_no_permission_to(perm_type)',
        source_ref='frappe/model/document.py:1004',
    ),
    DocMethodSpec(
        name='reload',
        returns_doc=True,
        summary='Reload document from database',
        signature="def reload() -> 'Self'",
        return_type="`'Self'`",
        source_ref='frappe/model/document.py:968',
    ),
    DocMethodSpec(
        name='remove_tag',
        kwargs=('tag',),
        summary='Remove a Tag to this document',
        signature='def remove_tag(tag)',
        source_ref='frappe/model/document.py:2818',
    ),
    DocMethodSpec(
        name='run_method',
        args=(
            ArgSpec(ArgRole.DOC_METHOD, pos=0, kwargs=('method',), semantic_kind='MethodName(ref=self.doctype)'),
        ),
        kwargs=('method',),
        summary='run standard triggers, plus those in hooks',
        signature='def run_method(method: str, *args, **kwargs)',
        source_ref='frappe/model/document.py:2073',
    ),
    DocMethodSpec(
        name='save',
        kwargs=('ignore_permissions', 'ignore_version'),
        returns_doc=True,
        summary='Wrapper for _save',
        signature="def save(ignore_permissions = None, ignore_version = None) -> 'Self'",
        return_type="`'Self'`",
        source_ref='frappe/model/document.py:1136` -> `frappe/model/document.py:1140',
    ),
    DocMethodSpec(
        name='set',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('key', 'value', 'as_value'),
        signature='def set(key, value, as_value = False)',
        source_ref='frappe/model/document.py:2963',
    ),
    DocMethodSpec(
        name='set_fetch_from_value',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'df', 'values'),
        signature='def set_fetch_from_value(doctype, df, values)',
        source_ref='frappe/model/document.py:3768',
    ),
    DocMethodSpec(
        name='set_onload',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('key',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('key', 'value'),
        signature='def set_onload(key, value)',
        source_ref='frappe/model/document.py:2706',
    ),
    DocMethodSpec(
        name='submit',
        summary='Submit the document. Sets `docstatus` = 1, then saves.',
        signature='def submit()',
        source_ref='frappe/model/document.py:2181',
    ),
    DocMethodSpec(
        name='update',
        kwargs=('d',),
        summary='Update multiple fields of a doctype using a dictionary of key-value pairs.',
        signature='def update(d)',
        source_ref='frappe/model/document.py:2895',
    ),
    DocMethodSpec(
        name='update_child_table',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'df'),
        summary='sync child table for given fieldname',
        signature="def update_child_table(fieldname: str, df: 'DocField' | None = None)",
        source_ref='frappe/model/document.py:1248',
    ),
    DocMethodSpec(
        name='validate_table_has_rows',
        args=(
            ArgSpec(ArgRole.TABLE_FIELD, pos=0, kwargs=('parentfield',), semantic_kind='TableFieldName(ref=parent_doc.doctype)'),
        ),
        kwargs=('parentfield', 'raise_exception'),
        summary='Raise exception if Table field is empty.',
        signature='def validate_table_has_rows(parentfield, raise_exception = None)',
        source_ref='frappe/model/document.py:2545',
    ),
    DocMethodSpec(
        name='validate_value',
        args=(
            ArgSpec(ArgRole.FIELD, pos=0, kwargs=('fieldname',), semantic_kind='FieldName(ref=self.doctype)'),
        ),
        kwargs=('fieldname', 'condition', 'val2', 'doc', 'raise_exception'),
        summary="Check that value of fieldname should be 'condition' val2",
        signature='def validate_value(fieldname, condition, val2, doc = None, raise_exception = None)',
        source_ref='frappe/model/document.py:2513',
    ),
)
