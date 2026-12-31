"""Normalized pull records and portable, owner-scoped history."""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import IO, Any, Literal

from pydantic import AwareDatetime, Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.identity import PlayerIdentity
from skport.games.endfield.models.item import ItemSummary

_CSV_FIELDS = (
    "sequence_id",
    "stream_kind",
    "stream_pool",
    "kind",
    "item_id",
    "item_name",
    "banner_id",
    "banner_name",
    "pool_version",
    "rarity",
    "pulled_at",
    "is_draw",
    "is_free",
    "is_new",
    "count",
    "pity_at_drop",
)
_JSON_VERSION = 1


class PullStream(OutputModel):
    """One independently paginated source of game records.

    The sync process tracks a separate checkpoint for each character pool type and each weapon pool ID.

    Attributes:
        kind: `character` or `weapon` according to the record endpoint.
        pool_id: Nonempty character pool type such as `E_CharacterGachaPoolType_Special`, or a weapon pool ID.
    """

    kind: Literal["character", "weapon"]
    pool_id: str = Field(min_length=1)

    @property
    def key(self) -> str:
        """Return the stream identifier as `kind:pool_id` for checkpoint and featured-item lookups."""
        return f"{self.kind}:{self.pool_id}"


class PullCheckpoint(OutputModel):
    """Resume point for a single pull stream.

    Sync stops when it finds the previous newest sequence. Reaching the end of the service's window cannot
    establish all-time account coverage.

    Attributes:
        stream: Record source tracked by this checkpoint.
        sequence_id: Newest sequence ID observed in this stream, or `None` if no row was captured.
        covered_from: Timezone-aware start of the observed interval. A successful resume retains the previous
            start.
        reached_end: Whether the available pages were exhausted in this sync or an overlapping earlier sync.
    """

    stream: PullStream
    sequence_id: str | None = None
    covered_from: AwareDatetime | None = None
    reached_end: bool = False


class PullPool(OutputModel):
    """Weapon pool discovered for the selected game role.

    The sync process uses the pool ID to fetch its weapon records. Saved history can retain older pools
    alongside the latest list.

    Attributes:
        id: Nonempty weapon pool ID used for record requests.
        name: Pool display name, empty if absent.
        pool_type: Pool classification from the service, converted to text when available.
        online: The service's `online` flag, or `None` if omitted.
    """

    id: str = Field(min_length=1)
    name: str = ""
    pool_type: str | None = None
    online: bool | None = None


class PullRecord(OutputModel):
    """One draw, gift or other observation from the game records.

    Sync identifies a row by its stream key and sequence ID, so draws sharing a timestamp remain distinct. A
    gift can have no item ID or rarity.

    Attributes:
        id: Record ID. The game record parser and CSV importer use `sequence_id`.
        sequence_id: Opaque service sequence used to resume and deduplicate within a stream.
        kind: Service record kind. The parser defaults to `draw` when an item ID is present or `unknown`
            otherwise.
        stream: [PullStream][skport.games.endfield.models.pulls.PullStream] that supplied the row. Sync
            requires this on saved observations.
        item: Game item ID, name and available rarity.
        banner_id: Observed pool ID, with the stream's pool ID as a fallback on weapon rows.
        banner_name: Localized pool name when published.
        pool_version: Nonnegative version of a recurring pool, if available.
        rarity: Observed rarity, with `None` for an unknown rarity.
        pulled_at: Timezone-aware record time. The client converts `gachaTs` from Unix milliseconds to UTC.
        is_draw: Whether the parsed kind is `draw`. Other kinds count toward gifts in observed totals.
        is_free: Free-draw flag. Missing character flags become `None` and missing weapon flags default to
            `False`.
        is_new: Service's new-item flag, if available.
        count: Positive quantity used for totals, defaulting to one per record.
        pity_at_drop: Optional nonnegative pity observation. The sync parser leaves it unset.
    """

    id: str = ""
    sequence_id: str = ""
    kind: str = ""
    stream: PullStream | None = None
    item: ItemSummary = Field(default_factory=ItemSummary)
    banner_id: str = ""
    banner_name: str = ""
    pool_version: int | None = Field(default=None, ge=0)
    rarity: int | None = Field(default=None, ge=0)
    pulled_at: AwareDatetime | None = None
    is_draw: bool = True
    is_free: bool | None = False
    is_new: bool | None = None
    count: int = Field(default=1, ge=1)
    pity_at_drop: int | None = Field(default=None, ge=0)


class PullPage(OutputModel):
    """Normalized page consumed while synchronizing a history.

    The client joins these pages into a [PullHistory][skport.games.endfield.models.pulls.PullHistory]. The
    low-level page methods return the decoded service payload.

    Attributes:
        records: Rows in the order supplied by the record service.
        has_more: Service flag indicating that another page should be requested.
        next_cursor: Last row's sequence ID when more data is indicated, or `None` when unavailable.
        owner: Optional player context. The sync parser tracks the owner on the history itself.
    """

    records: list[PullRecord] = Field(default_factory=list)
    has_more: bool = False
    next_cursor: str | None = None
    owner: PlayerIdentity | None = None


class BannerPity(OutputModel):
    """Pity estimates for one stream, banner and pool version.

    Hard-pity progress may span several banners. The per-banner `total` and `featured_received` use draws
    explicitly marked as paid. Inspect `current` separately from the observed count when coverage is
    incomplete.

    Attributes:
        banner_id: Observed banner ID or, when absent, the stream's pool ID.
        name: Display name from the observed banner.
        stream: Record source associated with this banner.
        pool_version: Pool version distinguishing repeated appearances, if supplied.
        hard_scope: Shared counter key. Special, Joint and Rerun character streams share `character:limited`.
        current: Exact hard-pity count when the recorded reset, coverage and ordering establish it, otherwise
            `None`.
        observed_since_six_star: Observed paid draw count since the latest identified paid six-star in this
            scope, or across available records when no reset is found.
        hard_limit: Hard-pity draw threshold assigned by the stream policy, if known.
        featured_guarantee: Featured draw threshold assigned to this kind of banner, if applicable.
        featured_item_ids: Game item IDs supplied for this banner's featured six-star check.
        featured_received: `True` when a matching paid six-star appears. Sync leaves this `None` when
            unconfirmed.
        selector_limit: Optional selector threshold, set for the standard character pool.
        total: Sum of paid draw counts observed on this particular banner and version.
    """

    banner_id: str = ""
    name: str = ""
    stream: PullStream | None = None
    pool_version: int | None = Field(default=None, ge=0)
    hard_scope: str | None = None
    current: int | None = Field(default=None, ge=0)
    observed_since_six_star: int = Field(default=0, ge=0)
    hard_limit: int | None = Field(default=None, ge=0)
    featured_guarantee: int | None = Field(default=None, ge=0)
    featured_item_ids: list[str] = Field(default_factory=list)
    featured_received: bool | None = None
    selector_limit: int | None = Field(default=None, ge=0)
    total: int = Field(default=0, ge=0)


class PullTotals(OutputModel):
    """Counts across the records supplied to a history.

    Totals use each row's `count`. Free draws can contribute to both stream counts and six-star counts, so the
    columns overlap.

    Attributes:
        character_draws: Draws with a character stream, including free draws.
        weapon_draws: Draws with a weapon stream, including free draws.
        free_draws: Draws explicitly marked free.
        six_star_draws: Draws with rarity 6, independent of stream or cost.
        gifts: Count of rows marked as non-draws, weighted by quantity.
    """

    character_draws: int = Field(default=0, ge=0)
    weapon_draws: int = Field(default=0, ge=0)
    free_draws: int = Field(default=0, ge=0)
    six_star_draws: int = Field(default=0, ge=0)
    gifts: int = Field(default=0, ge=0)


class PullHistory(OutputModel):
    """Owner-scoped record history returned by `EndfieldClient.pulls()`.

    A sync merges observations by stream and sequence ID. Use `save()` and `load()` to preserve checkpoints
    for the next `since` request. CSV exports contain selected record columns only. Both formats contain
    account data.

    Attributes:
        player: Social account, role and server that own this history.
        records: Draws and gifts, newest first after client sync. Local imports preserve input order.
        pools: Discovered weapon pool metadata, including retained pools after resume.
        checkpoints: Per-stream continuation and coverage information.
        pity: Observed banner counters computed during sync.
        totals: [PullTotals][skport.games.endfield.models.pulls.PullTotals] for the supplied records,
            including gifts and free draws.
        from_time: Earliest available record time, timezone-aware, or `None` without dated records.
        to_time: Latest available record time, timezone-aware, or `None` without dated records.
        complete_history: All-time coverage flag. The client leaves this `False` because SKPORT exposes a
            limited window.
        issues: Window limitations and detected gaps, with affected stream keys where applicable.
    """

    player: PlayerIdentity
    records: list[PullRecord] = Field(default_factory=list)
    pools: list[PullPool] = Field(default_factory=list)
    checkpoints: list[PullCheckpoint] = Field(default_factory=list)
    pity: list[BannerPity] = Field(default_factory=list)
    totals: PullTotals = Field(default_factory=PullTotals)
    from_time: AwareDatetime | None = None
    to_time: AwareDatetime | None = None
    complete_history: bool = False
    issues: list[ModelIssue] = Field(default_factory=list)

    @classmethod
    def from_records(cls, player: PlayerIdentity, records: Iterable[PullRecord]) -> PullHistory:
        """Summarize an iterable of records without contacting SKPORT.

        Args:
            player: Identity to attach to the result.
            records: Observations in the desired order. Repeated rows are counted independently.

        Returns:
            A [PullHistory][skport.games.endfield.models.pulls.PullHistory] with observed totals and date
            bounds. Checkpoints, pools and pity remain empty and coverage is unknown.

        Examples:
            >>> from skport.games.endfield.models import PlayerIdentity, PullHistory, PullRecord, PullStream
            >>> player = PlayerIdentity(skport_id="example")
            >>> stream = PullStream(kind="weapon", pool_id="demo")
            >>> draw = PullRecord(stream=stream, sequence_id="1", rarity=6, is_free=True)
            >>> history = PullHistory.from_records(player, [draw])
            >>> history.totals.weapon_draws, history.totals.free_draws, history.totals.six_star_draws
            (1, 1, 1)
        """
        rows = list(records)
        totals = PullTotals()
        dates = []
        for row in rows:
            if row.pulled_at is not None:
                dates.append(row.pulled_at)
            if not row.is_draw:
                totals.gifts += row.count
                continue
            if row.stream is not None:
                if row.stream.kind == "character":
                    totals.character_draws += row.count
                else:
                    totals.weapon_draws += row.count
            if row.is_free:
                totals.free_draws += row.count
            if row.rarity == 6:
                totals.six_star_draws += row.count
        return cls(
            player=player,
            records=rows,
            totals=totals,
            from_time=min(dates, default=None),
            to_time=max(dates, default=None),
        )

    def save(self, path: str | Path) -> None:
        """Write a versioned UTF-8 JSON file suitable for resuming sync.

        The export keeps declared model fields, including the player, records and checkpoints. Extra
        metadata and computed properties are omitted. The method writes a temporary file in the target
        directory and replaces the destination on success.

        Args:
            path: Destination file path. Its parent directory must already exist.

        Raises:
            OSError: The temporary file cannot be written or the destination cannot be replaced.
        """
        data = {"version": _JSON_VERSION, "history": _public_data(self)}
        with _write_file(path) as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")

    @classmethod
    def load(cls, path: str | Path) -> PullHistory:
        """Read a versioned JSON history written by `save()`.

        Args:
            path: Path to a UTF-8 history file.

        Returns:
            A validated [PullHistory][skport.games.endfield.models.pulls.PullHistory] with the stored player,
            records and checkpoint state.

        Raises:
            OSError: The file cannot be opened or read.
            ValueError: The document is invalid JSON or lacks the supported integer version.
            pydantic.ValidationError: The stored history fails model validation.
        """
        with Path(path).open(encoding="utf-8") as file:
            data = json.load(file)
        if (
            not isinstance(data, dict)
            or type(data.get("version")) is not int
            or data["version"] != _JSON_VERSION
        ):
            raise ValueError("unsupported pull-history JSON version")
        return cls.model_validate(data.get("history"))

    def to_csv(self, path: str | Path) -> None:
        """Write one UTF-8 CSV row per observation in the current order.

        The CSV preserves stream identifiers, item ID and name, banner data, timestamps, flags and counts. Use
        JSON to retain declared nested fields, player identity, checkpoints and pity summaries.

        Args:
            path: Destination file in an existing directory. The file is replaced on success.

        Raises:
            OSError: The temporary file cannot be written or the destination cannot be replaced.
        """
        with _write_file(path) as file:
            writer = csv.DictWriter(file, fieldnames=_CSV_FIELDS)
            writer.writeheader()
            for row in self.records:
                columns = {name: getattr(row, name) for name in _CSV_FIELDS if name in type(row).model_fields}
                writer.writerow(
                    {
                        **columns,
                        "stream_kind": row.stream.kind if row.stream else None,
                        "stream_pool": row.stream.pool_id if row.stream else None,
                        "item_id": row.item.id,
                        "item_name": row.item.name,
                        "pulled_at": row.pulled_at.isoformat() if row.pulled_at else None,
                    }
                )

    @classmethod
    def from_csv(cls, path: str | Path, *, player: PlayerIdentity) -> PullHistory:
        """Import observations exported with `to_csv()` and recompute totals.

        Args:
            path: UTF-8 CSV file with the exported columns in their original order. A byte order mark is
                accepted.
            player: Required keyword-only owner identity, supplied separately from the CSV.

        Returns:
            A [PullHistory][skport.games.endfield.models.pulls.PullHistory] in input order with observed
            totals and time bounds. Each record's ID is set to its sequence ID. No checkpoints or pity
            summaries are inferred.

        Raises:
            OSError: The file cannot be opened or read.
            ValueError: The header or row width is invalid, or a stream has a repeated nonempty sequence ID.
            pydantic.ValidationError: A stream, item or record fails model validation.
        """
        rows = []
        identities: set[tuple[str, str]] = set()
        with Path(path).open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if tuple(reader.fieldnames or ()) != _CSV_FIELDS:
                raise ValueError("unexpected pull-history CSV columns")
            for fields in reader:
                if None in fields or None in fields.values():
                    raise ValueError(f"invalid pull-history CSV row {reader.line_num}")
                row = _csv_record(fields)
                if row.stream is not None and row.sequence_id:
                    identity = row.stream.key, row.sequence_id
                    if identity in identities:
                        raise ValueError(f"duplicate pull-history CSV sequence on row {reader.line_num}")
                    identities.add(identity)
                rows.append(row)
        return cls.from_records(player, rows)


def _csv_record(fields: dict[str, str]) -> PullRecord:
    stream_kind, stream_pool = fields.pop("stream_kind"), fields.pop("stream_pool")
    stream = (
        PullStream.model_validate({"kind": stream_kind, "pool_id": stream_pool})
        if (stream_kind or stream_pool)
        else None
    )
    item = ItemSummary.model_validate(
        {
            "id": fields.pop("item_id"),
            "name": fields.pop("item_name"),
            "rarity": fields["rarity"] or None,
        }
    )
    values: dict[str, Any] = dict(fields)
    for optional in ("pool_version", "rarity", "pulled_at", "is_free", "is_new", "pity_at_drop"):
        values[optional] = fields[optional] or None
    return PullRecord.model_validate({**values, "id": fields["sequence_id"], "stream": stream, "item": item})


def _public_data(value: Any) -> Any:
    """Serialize declared history fields only."""
    if isinstance(value, OutputModel):
        return {field: _public_data(getattr(value, field)) for field in type(value).model_fields}
    if isinstance(value, list):
        return [_public_data(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat()
    return value


@contextmanager
def _write_file(path: str | Path) -> Iterator[IO[str]]:
    target = Path(path)
    file = NamedTemporaryFile(dir=target.parent, mode="w", encoding="utf-8", newline="", delete=False)
    temporary = Path(file.name)
    try:
        with file:
            yield file.file
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
