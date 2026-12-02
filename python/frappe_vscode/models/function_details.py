from __future__ import annotations

from typing import Any


class FunctionArgument:
    arg_value: Any
    string_value: str | None

    def __init__(self, arg_value: Any, string_value: str | None = None) -> None:
        self.arg_value = arg_value
        self.string_value = string_value


class FunctionDetails:
    name: str
    func_call: Any
    current_argument_index: int
    args: dict[int, FunctionArgument]
    kwargs: dict[str, FunctionArgument]
    RecoveredSearchText: str | None

    def __init__(
        self,
        name: str,
        func_call: Any,
        current_argument_index: int,
        args: dict[int, FunctionArgument],
        kwargs: dict[str, FunctionArgument],
        recovered_search_text: str | None,
    ) -> None:
        self.name = name
        self.func_call = func_call
        self.current_argument_index = current_argument_index
        self.args = args
        self.kwargs = kwargs
        self.RecoveredSearchText = recovered_search_text
