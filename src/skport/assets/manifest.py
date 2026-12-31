"""Validated metadata for immutable canonical asset snapshots."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from skport.errors import AssetError

STORE_TABLES = (
    "avatars",
    "weapons",
    "weapon_meta",
    "skills",
    "equips",
    "gems",
    "locs",
    "pfps",
    "namecards",
    "medals",
)
"""Names of the ten JSON tables required for a complete Endfield snapshot."""

COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}$")
"""Full lowercase, 40-digit hexadecimal Git commit identifier pattern."""

MAX_ASSET_BYTES = 8 * 1024 * 1024
"""Maximum accepted byte count for an individual source or cached table (8 MiB)."""


def utc_timestamp() -> str:
    """Record the current time for a newly acquired snapshot.

    Returns:
        An ISO 8601 timestamp string with the UTC offset.
    """
    return datetime.now(UTC).isoformat()


def parse_json(payload: bytes | str, label: str) -> dict[str, Any]:
    """Decode a JSON object and check nested data for invalid asset values.

    Args:
        payload: JSON text or UTF-8 bytes, optionally with a byte-order mark.
        label: Table or manifest name to identify the source in error messages.

    Returns:
        A dictionary retaining the original keys and nested JSON values.

    Raises:
        AssetError: Decoding failed, the root is not an object, or the
            input has duplicate keys or non-finite numbers.
    """

    def pairs(entries: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in entries:
            if key in result:
                raise AssetError(f"duplicate JSON key in {label}")
            result[key] = value
        return result

    def constant(_: str) -> None:
        raise AssetError(f"non-finite JSON number in {label}")

    try:
        decoded = payload.decode("utf-8-sig") if isinstance(payload, bytes) else payload
        data = json.loads(decoded, object_pairs_hook=pairs, parse_constant=constant)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AssetError(f"invalid asset JSON in {label}") from exc
    if not isinstance(data, dict):
        raise AssetError(f"asset root must be an object: {label}")
    pending: list[Any] = [data]
    while pending:
        value = pending.pop()
        if isinstance(value, float) and not math.isfinite(value):
            raise AssetError(f"non-finite JSON number in {label}")
        if isinstance(value, dict):
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    return data


def validate_tables(tables: dict[str, dict[str, Any]]) -> None:
    """Check that a snapshot has the expected tables and cross-references.

    Checks include the English localization fallback, equipment sets, weapon
    level curves and referenced skills. Validation reads the tables in place.

    Args:
        tables: Decoded Enka store objects keyed by the names in `STORE_TABLES`.

    Raises:
        AssetError: A required table, section, object or checked reference
            is invalid or missing, or the set contains extra tables.
        TypeError: A weapon's supplied `SkillList` cannot be iterated.
    """
    if set(tables) != set(STORE_TABLES):
        raise AssetError("asset snapshot does not contain all Endfield store tables")
    required = {
        "equips": ("Items", "Suits"),
        "gems": ("TermNums", "TemplateItems"),
        "weapon_meta": ("LevelCurves", "BreakSkillLevelBounds", "TalentSkillLevelBounds"),
    }
    for name, data in tables.items():
        if not isinstance(data, dict) or not data:
            raise AssetError(f"empty or invalid canonical asset table: {name}")
        if any(not isinstance(value, dict) for value in data.values()):
            raise AssetError(f"canonical asset entries must be objects: {name}")
        for key in required.get(name, ()):
            if not isinstance(data.get(key), dict):
                raise AssetError(f"canonical asset table is missing {name}.{key}")
            if name in ("equips", "gems") and any(
                not isinstance(entry, dict) for entry in data[key].values()
            ):
                raise AssetError(f"canonical asset entries must be objects: {name}.{key}")
    if not isinstance(tables["locs"].get("en"), dict):
        raise AssetError("canonical localization table is missing English fallback")
    skills = tables["skills"]
    curves = tables["weapon_meta"]["LevelCurves"]
    for weapon in tables["weapons"].values():
        curve = weapon.get("LevelTemplateId")
        if curve is not None and str(curve) not in curves:
            raise AssetError("canonical weapon references a missing level curve")
        if any(str(skill) not in skills for skill in weapon.get("SkillList", ())):
            raise AssetError("canonical weapon references a missing skill")
    suits = tables["equips"]["Suits"]
    for item in tables["equips"]["Items"].values():
        suit = item.get("SuitId")
        if suit and str(suit) not in suits:
            raise AssetError("canonical equipment references a missing suit")
    for suit in suits.values():
        skill = suit.get("SkillId")
        if skill is not None and str(skill) not in skills:
            raise AssetError("canonical suit references a missing skill")


def git_blob_sha(payload: bytes) -> str:
    """Calculate a Git blob ID for comparison with a source tree entry.

    Args:
        payload: Original file bytes, including any trailing newline.

    Returns:
        The lowercase hexadecimal Git blob identifier for the file.
    """
    return hashlib.sha1(f"blob {len(payload)}\0".encode("ascii") + payload).hexdigest()


@dataclass(frozen=True, slots=True)
class AssetSnapshot:
    """Group the decoded Endfield tables from one Enka source revision.

    The asset manager shares this frozen dataclass between builds. Its
    nested dictionaries are mutable, so treat returned tables as read-only.

    Attributes:
        revision: Full source commit ID used for every table in the snapshot.
        tables: Decoded JSON dictionaries keyed by store table name.
        fetched_at: ISO 8601 UTC timestamp recorded on acquisition and
            preserved when the snapshot is loaded from disk.
    """

    revision: str
    tables: dict[str, dict[str, Any]]
    fetched_at: str

    def table(self, name: str) -> dict[str, Any]:
        """Look up a store table by name, also available via indexing.

        Args:
            name: Case-sensitive table name such as `"avatars"` or `"locs"`.

        Returns:
            The shared table dictionary, without copying its contents.

        Raises:
            AssetError: The snapshot has no table under that name.
        """
        try:
            return self.tables[name]
        except KeyError as exc:
            raise AssetError(f"unknown canonical asset table: {name}") from exc

    def __getitem__(self, name: str) -> dict[str, Any]:
        """Access a store table using `snapshot[name]`.

        Args:
            name: Case-sensitive store table name.

        Returns:
            The same shared dictionary as [table][skport.assets.manifest.AssetSnapshot.table].

        Raises:
            AssetError: The snapshot lacks the requested table.
        """
        return self.table(name)


@dataclass(frozen=True, slots=True)
class AssetUpdate:
    """Describe the outcome of a successful asset update.

    Returned by [AssetManager.update][skport.assets.store.AssetManager.update]
    and [SkportClient.update_assets][skport.client.SkportClient.update_assets].

    Attributes:
        snapshot: Installed [AssetSnapshot][skport.assets.manifest.AssetSnapshot].
        changed: `True` for the first installation or a different source
            commit. An unchanged revision reuses the current snapshot.
        previous_revision: Previously installed commit ID, or `None` when
            no valid previous snapshot was available.
    """

    snapshot: AssetSnapshot
    changed: bool
    previous_revision: str | None = None

    @property
    def revision(self) -> str:
        """Read the installed snapshot's revision.

        Returns:
            The commit ID string stored in `snapshot.revision`.
        """
        return self.snapshot.revision
