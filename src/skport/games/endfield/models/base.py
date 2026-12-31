"""Shared foundations for normalized, serializable Endfield output."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class OutputModel(BaseModel):
    """Base class for normalized Endfield results and nested records.

    Pydantic validates declared fields at initialization and on assignment and rejects non-finite floats in
    typed numeric fields. Extra keys supplied to a model are allowed and retained. Individual response parsers
    choose which wire fields to pass through. When constructing a model, invalid fields and validator
    failures raise `pydantic.ValidationError`.

    Use `model_dump(mode="json")` for JSON-compatible values or `model_dump_json()` for text. Both include
    computed fields by default. To reload a model, pass `round_trip=True` when dumping so derived values
    do not become extra input keys. Ordinary properties such as `StatBlock.hp` are available on the Python
    object only.
    """

    model_config = ConfigDict(extra="allow", validate_assignment=True, allow_inf_nan=False)


class ModelIssue(OutputModel):
    """Explain a gap or ambiguity in an otherwise usable result.

    A partial character build, a wiki article with a missing block and an interrupted record history can all
    carry issues. Inspect each result's `issues` list alongside its data.

    Attributes:
        code: Short category such as `MissingAssets`, `wiki_block_missing` or `pull_history_gap`.
        message: Human-readable explanation of the affected data.
        path: Context such as a response field, article location or pull stream key. Empty when no location is
            supplied.
    """

    code: str
    message: str
    path: str = ""
