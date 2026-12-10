"""Baseline v16 frappe.realtime.*, frappe.utils.background_jobs.*, frappe.email.*, and frappe.utils.* specifications."""

from __future__ import annotations

from .types import ArgRole, ArgSpec, CompletionGroup, MethodSpec

PY_RUNTIME_UTILS_METHOD_SPECS: tuple[MethodSpec, ...] = (
    MethodSpec(
        name='frappe.realtime.get_doc_room',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'docname'),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def get_doc_room(doctype, docname)',
        source_ref='frappe/realtime/__init__.py:171',
    ),
    MethodSpec(
        name='frappe.realtime.get_doctype_room',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype',),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def get_doctype_room(doctype)',
        source_ref='frappe/realtime/__init__.py:167',
    ),
    MethodSpec(
        name='frappe.realtime.has_permission',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
            ArgSpec(ArgRole.PERMISSION_TYPE, pos=2, kwargs=('ptype',), semantic_kind='PermissionType'),
        ),
        kwargs=('doctype', 'name', 'ptype'),
        completion_group=CompletionGroup.ORM,
        signature="def has_permission(doctype: str, name: str, ptype: str = 'read') -> bool",
        return_type='`bool`',
        source_ref='frappe/realtime/__init__.py:126',
    ),
    MethodSpec(
        name='frappe.realtime.publish_to_doc',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'docname', 'event', 'message', 'after_commit'),
        completion_group=CompletionGroup.DOCTYPE,
        summary="Publish to a document's room (doc:{doctype}/{docname}).",
        signature='def publish_to_doc(doctype: str, docname: str, event: str, message: dict | None = None, *, after_commit: bool = False)',
        source_ref='frappe/realtime/__init__.py:201',
    ),
    MethodSpec(
        name='frappe.realtime.publish_to_doctype',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'event', 'message', 'after_commit'),
        completion_group=CompletionGroup.DOCTYPE,
        summary="Publish to a doctype's room (doctype:{doctype}).",
        signature='def publish_to_doctype(doctype: str, event: str, message: dict | None = None, *, after_commit: bool = False)',
        source_ref='frappe/realtime/__init__.py:208',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.get_jobs',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=1, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('site', 'queue', 'key'),
        summary='Gets jobs per queue or per site or both',
        signature="def get_jobs(site = None, queue = None, key = 'method')",
        source_ref='frappe/utils/background_jobs.py:623',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.get_running_jobs_in_queue',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue',),
        summary='Return a list of Jobs objects that are tied to a queue object and are currently running.',
        signature='def get_running_jobs_in_queue(queue)',
        source_ref='frappe/utils/background_jobs.py:673',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.get_worker_name',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue',),
        summary='When limiting worker to a specific queue, also append queue name to default worker name',
        signature='def get_worker_name(queue)',
        source_ref='frappe/utils/background_jobs.py:612',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.get_workers',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue',),
        summary='Return a list of Worker objects tied to a queue object if queue is passed, else return a list of all workers.',
        signature='def get_workers(queue = None)',
        source_ref='frappe/utils/background_jobs.py:665',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.run_doc_method',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'name', 'doc_method'),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def run_doc_method(doctype, name, doc_method, **kwargs)',
        source_ref='frappe/utils/background_jobs.py:301',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.start_worker',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue', 'quiet', 'rq_username', 'rq_password', 'burst', 'strategy'),
        summary='Wrapper to start rq worker. Connects to redis and monitors these queues.',
        signature='def start_worker(queue: str | None = None, quiet: bool = False, rq_username: str | None = None, rq_password: str | None = None, burst: bool = False, strategy: DequeueStrategy | None = DequeueStrategy.DEFAULT) -> NoReturn',
        return_type='`NoReturn`',
        source_ref='frappe/utils/background_jobs.py:428',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.start_worker_pool',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue', 'num_workers', 'quiet', 'burst'),
        summary='Start worker pool with specified number of workers.',
        signature='def start_worker_pool(queue: str | None = None, num_workers: int = 1, quiet: bool = False, burst: bool = False) -> NoReturn',
        return_type='`NoReturn`',
        source_ref='frappe/utils/background_jobs.py:553',
    ),
    MethodSpec(
        name='frappe.utils.background_jobs.validate_queue',
        args=(
            ArgSpec(ArgRole.QUEUE, pos=0, kwargs=('queue',), semantic_kind='QueueName'),
        ),
        kwargs=('queue', 'default_queue_list'),
        summary='Validates if the queue is in the list of default queues.',
        signature='def validate_queue(queue: str, default_queue_list: list | None = None) -> None',
        return_type='`None`',
        source_ref='frappe/utils/background_jobs.py:704',
    ),
    MethodSpec(
        name='frappe.email.get_communication_doctype',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
            ArgSpec(ArgRole.FILTERS, pos=5, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=doctype)'),
        ),
        kwargs=('doctype', 'txt', 'searchfield', 'start', 'page_len', 'filters'),
        completion_group=CompletionGroup.ORM,
        signature='def get_communication_doctype(doctype: str, txt: str, searchfield: str, start: int, page_len: int, filters: str | list | dict)',
        source_ref='frappe/email/__init__.py:131',
    ),
    MethodSpec(
        name='frappe.email.relink',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=1, kwargs=('reference_doctype',), semantic_kind='DocType'),
        ),
        kwargs=('name', 'reference_doctype', 'reference_name'),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def relink(name: str, reference_doctype: str | None = None, reference_name: str | None = None)',
        source_ref='frappe/email/__init__.py:97',
    ),
    MethodSpec(
        name='frappe.translate.get_messages_from_workflow',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'app_name'),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def get_messages_from_workflow(doctype = None, app_name = None)',
        source_ref='frappe/translate.py:387',
    ),
    MethodSpec(
        name='frappe.utils.attach_expanded_links',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'docs', 'fields_to_expand'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Expands specified link or dynamic link fields in a list of documents by replacing',
        signature='def attach_expanded_links(doctype: str, docs: list, fields_to_expand: list)',
        source_ref='frappe/utils/data.py:3108',
    ),
    MethodSpec(
        name='frappe.utils.get_absolute_url',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'name'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Return the absolute route for the form view of the given document in the desk.',
        signature='def get_absolute_url(doctype: str, name: str) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2157',
    ),
    MethodSpec(
        name='frappe.utils.get_filter',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
            ArgSpec(ArgRole.FILTERS, pos=1, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=doctype)'),
        ),
        kwargs=('doctype', 'filters', 'filters_config'),
        completion_group=CompletionGroup.ORM,
        summary='Return a `_dict` like:',
        signature="def get_filter(doctype: str, filters: FilterSignature, filters_config = None) -> 'frappe._dict'",
        return_type="`'frappe._dict'`",
        source_ref='frappe/utils/data.py:2405',
    ),
    MethodSpec(
        name='frappe.utils.get_filtered_list_link',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'docnames', 'label'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Get an HTML link to a filtered list view for a doctype with specific document names.',
        signature='def get_filtered_list_link(doctype: str, docnames: list[str] | None = None, label: str | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2229',
    ),
    MethodSpec(
        name='frappe.utils.get_filtered_list_url',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'docnames'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Get a filtered list view URL for a doctype with specific document names.',
        signature='def get_filtered_list_url(doctype: str, docnames: list[str] | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2212',
    ),
    MethodSpec(
        name='frappe.utils.get_job_name',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=1, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('key', 'doctype', 'doc_name'),
        completion_group=CompletionGroup.DOCTYPE,
        signature='def get_job_name(key: str, doctype: str | None = None, doc_name: str | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2918',
    ),
    MethodSpec(
        name='frappe.utils.get_link_to_form',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'name', 'label'),
        completion_group=CompletionGroup.DOCTYPE,
        summary="Return the HTML link to the given document's form view.",
        signature='def get_link_to_form(doctype: str, name: str | None = None, label: str | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2086',
    ),
    MethodSpec(
        name='frappe.utils.get_link_to_report',
        args=(
            ArgSpec(ArgRole.REPORT, pos=0, kwargs=('name',), semantic_kind='Report'),
            ArgSpec(ArgRole.DOCTYPE, pos=3, kwargs=('doctype',), semantic_kind='DocType'),
            ArgSpec(ArgRole.FILTERS, pos=4, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=doctype)'),
        ),
        kwargs=('name', 'label', 'report_type', 'doctype', 'filters'),
        completion_group=CompletionGroup.ORM,
        summary='Return the HTML link to the given report.',
        signature='def get_link_to_report(name: str, label: str | None = None, report_type: str | None = None, doctype: str | None = None, filters: dict | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2107',
    ),
    MethodSpec(
        name='frappe.utils.get_url_to_form',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'name'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Return the absolute URL for the form view of the given document in the desk.',
        signature='def get_url_to_form(doctype: str, name: str | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2165',
    ),
    MethodSpec(
        name='frappe.utils.get_url_to_list',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype',),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Return the absolute URL for the list view of the given document in the desk.',
        signature='def get_url_to_list(doctype: str) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2179',
    ),
    MethodSpec(
        name='frappe.utils.get_url_to_report',
        args=(
            ArgSpec(ArgRole.REPORT, pos=0, kwargs=('name',), semantic_kind='Report'),
            ArgSpec(ArgRole.DOCTYPE, pos=2, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('name', 'report_type', 'doctype'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='Return the absolute URL for the report in the desk.',
        signature='def get_url_to_report(name, report_type: str | None = None, doctype: str | None = None) -> str',
        return_type='`str`',
        source_ref='frappe/utils/data.py:2188',
    ),
    MethodSpec(
        name='frappe.utils.get_url_to_report_with_filters',
        args=(
            ArgSpec(ArgRole.REPORT, pos=0, kwargs=('name',), semantic_kind='Report'),
            ArgSpec(ArgRole.FILTERS, pos=1, kwargs=('filters',), atom_only_positional=True, semantic_kind='FilterSpec(ref=doctype)'),
            ArgSpec(ArgRole.DOCTYPE, pos=3, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('name', 'filters', 'report_type', 'doctype'),
        completion_group=CompletionGroup.ORM,
        summary='Return the absolute URL for the report in the desk with filters.',
        signature='def get_url_to_report_with_filters(name, filters, report_type = None, doctype = None)',
        source_ref='frappe/utils/data.py:2204',
    ),
    MethodSpec(
        name='frappe.utils.make_filter_tuple',
        args=(
            ArgSpec(ArgRole.DOCTYPE, pos=0, kwargs=('doctype',), semantic_kind='DocType'),
        ),
        kwargs=('doctype', 'key', 'value'),
        completion_group=CompletionGroup.DOCTYPE,
        summary='return a filter tuple like [doctype, key, operator, value]',
        signature='def make_filter_tuple(doctype, key, value)',
        source_ref='frappe/utils/data.py:2477',
    ),
)
