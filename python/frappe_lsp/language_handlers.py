"""Modular LSP registrar for standard textDocument sync and language-intelligence features."""

from __future__ import annotations

from typing import Any, Callable

import lsprotocol.types as lsp


def register_language_handlers(
    lsp_server: Any,
    *,
    queue_document: Callable[..., None],
    document_feature: Callable[..., Any],
    compute_completion: Callable[..., Any],
    compute_signature_help: Callable[..., Any],
    compute_hover: Callable[..., Any],
    compute_definition: Callable[..., Any],
    compute_folding_ranges: Callable[..., Any] | None = None,
    ready_doc: Callable[..., Any],
    uri_to_path: Callable[[str], str],
) -> dict[str, Any]:
    """Register standard textDocument sync, completion, signature help, hover, definition & CodeLens handlers."""

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DID_OPEN)
    def did_open(params: lsp.DidOpenTextDocumentParams) -> None:
        queue_document(params.text_document.uri)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DID_SAVE)
    def did_save(params: lsp.DidSaveTextDocumentParams) -> None:
        queue_document(params.text_document.uri, saving=True)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DID_CLOSE)
    def did_close(params: lsp.DidCloseTextDocumentParams) -> None:
        queue_document(params.text_document.uri, closing=True)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
    def did_change(params: lsp.DidChangeTextDocumentParams) -> None:
        queue_document(params.text_document.uri)

    @lsp_server.feature(
        lsp.TEXT_DOCUMENT_COMPLETION,
        lsp.CompletionOptions(trigger_characters=['"', "'", "."]),
    )
    async def suggest_completion(params: lsp.CompletionParams) -> Any:
        return await document_feature(compute_completion, params)

    @lsp_server.feature(
        lsp.TEXT_DOCUMENT_SIGNATURE_HELP,
        lsp.SignatureHelpOptions(trigger_characters=["(", ","], retrigger_characters=[","]),
    )
    async def provide_signature_help(params: lsp.SignatureHelpParams) -> lsp.SignatureHelp | None:
        return await document_feature(compute_signature_help, params)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_HOVER)
    async def provide_hover(params: lsp.HoverParams) -> lsp.Hover | None:
        return await document_feature(compute_hover, params)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_DEFINITION)
    async def provide_definition(
        params: lsp.DefinitionParams,
    ) -> lsp.Location | list[lsp.Location] | None:
        return await document_feature(compute_definition, params)

    @lsp_server.feature(lsp.TEXT_DOCUMENT_FOLDING_RANGE)
    async def provide_folding_ranges(
        params: lsp.FoldingRangeParams,
    ) -> list[lsp.FoldingRange]:
        if compute_folding_ranges is None:
            return []
        return await document_feature(compute_folding_ranges, params) or []

    @lsp_server.feature(lsp.TEXT_DOCUMENT_CODE_LENS)
    async def provide_code_lens(params: lsp.CodeLensParams) -> list[lsp.CodeLens]:
        uri = params.text_document.uri
        if not uri.startswith("file://"):
            return []
        fs_path = uri_to_path(uri)
        if not fs_path.lower().endswith((".py", ".js", ".jsx", ".json")):
            return []
        doc = await ready_doc(uri, require_source=True)
        return list(doc.code_lenses or ()) if doc else []

    return {
        "did_open": did_open,
        "did_save": did_save,
        "did_close": did_close,
        "did_change": did_change,
        "suggest_completion": suggest_completion,
        "provide_signature_help": provide_signature_help,
        "provide_hover": provide_hover,
        "provide_definition": provide_definition,
        "provide_folding_ranges": provide_folding_ranges,
        "provide_code_lens": provide_code_lens,
    }
