"""Locale-aware candidate indexes and explicit mapping failures."""

from __future__ import annotations

import json
import unicodedata
from collections import defaultdict
from typing import Any

from skport.errors import MappingError


def name_key(value: str) -> str:
    """Normalize a localized display name for exact matching.

    Args:
        value: Text supplied by the service or a localization table.

    Returns:
        The NFKC-normalized, trimmed and case-folded string.
    """
    return unicodedata.normalize("NFKC", value).strip().casefold()


def name_index(records: dict[str, Any], localizations: dict[str, Any]) -> dict[str, set[str]]:
    """Index canonical records by every available localized name.

    Args:
        records: Mapping of IDs to records containing a `NameHash`.
        localizations: Per-locale mappings from stringified hashes to names.

    Returns:
        Normalized names mapped to sets of string IDs. Collisions are retained
        for disambiguation and missing translations are skipped.
    """
    result: dict[str, set[str]] = defaultdict(set)
    for locale in localizations.values():
        for record_id, record in records.items():
            name = locale.get(str(record.get("NameHash")))
            if name:
                result[name_key(str(name))].add(str(record_id))
    return dict(result)


def choose(
    records: dict[str, Any],
    candidates: set[str],
    *,
    kind: str,
    revision: str,
    equivalent_fields: tuple[str, ...] = (),
) -> tuple[str, dict[str, Any], tuple[str, ...]]:
    """Select a unique canonical record or a deterministic equivalent alias.

    Args:
        records: Canonical entries keyed by string ID.
        candidates: Matching IDs present in the records.
        kind: Entity name used in warnings and errors.
        revision: Asset revision included in mapping errors.
        equivalent_fields: Keys whose equal JSON values allow several records
            to represent the same input. The empty default requires a unique ID.

    Returns:
        The selected ID, its record and a tuple of notices. Equivalent aliases
        produce a warning and select the first ID in numeric-then-text order.

    Raises:
        MappingError: The set is empty or several candidates remain distinct.
        KeyError: A candidate is absent from the records.
    """
    selected = sorted(candidates, key=lambda key: (not key.isdigit(), int(key) if key.isdigit() else key))
    if len(selected) == 1:
        key = selected[0]
        return key, records[key], ()
    if selected and equivalent_fields:
        signatures = {
            json.dumps({field: records[key].get(field) for field in equivalent_fields}, sort_keys=True)
            for key in selected
        }
        if len(signatures) == 1:
            key = selected[0]
            warning = f"{kind} aliases {','.join(selected)} have equivalent calculation data; canonical {key} selected"
            return key, records[key], (warning,)
    raise MappingError(
        f"{kind} could not be resolved uniquely",
        context={"kind": kind, "candidates": selected, "asset_revision": revision},
    )
