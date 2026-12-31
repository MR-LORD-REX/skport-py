"""Preserve factory and exploration information without card-layout transforms."""

from __future__ import annotations

from typing import Any

from skport.config import ImageSource
from skport.games.endfield.clean.common import image_links, numeric, timestamp
from skport.games.endfield.models import (
    AreaProgress,
    Cabin,
    CrewMember,
    FactoryState,
    ItemSummary,
    PlayerIdentity,
    RegionProgress,
    ResourceMeter,
    Settlement,
)

_EXPLORATION = {
    "puzzleCount": "Puzzles",
    "trchestCount": "Chests",
    "equipTrchestCount": "Equipment chests",
    "pieceCount": "Fragments",
    "blackboxCount": "Blackboxes",
    "trstarCount": "Aurylenes",
}


def _numeric_fields(
    source: dict[str, Any], fields: dict[str, str], *, integer: bool = False
) -> dict[str, Any]:
    """Keep missing wire numbers unset while preserving observed zero values."""
    return {
        target: int(numeric(source[key])) if integer else numeric(source[key])
        for key, target in fields.items()
        if source.get(key) is not None
    }


def build_regions(domains: list[dict[str, Any]], preferred: ImageSource) -> list[RegionProgress]:
    """Convert domain records to regions, settlements and exploration meters.

    Args:
        domains: Ordered entries from the card's `domain` array.
        preferred: Artwork preference for assigned settlement officers.

    Returns:
        A list of [RegionProgress][skport.games.endfield.models.world.RegionProgress]
        in input order. Absent or null numeric fields are omitted at construction,
        so `model_fields_set` distinguishes defaults from observed zeroes.

    Raises:
        DecodeError: A numeric value or timestamp cannot be decoded.
        ValidationError: A counter, level or image fails validation.
    """
    regions = []
    for domain in domains:
        money = domain.get("moneyMgr") or {}
        settlements = []
        for entry in domain.get("settlements") or []:
            settlements.append(
                Settlement(
                    id=str(entry.get("id") or ""),
                    name=str(entry.get("name") or ""),
                    **_numeric_fields(entry, {"level": "level"}, integer=True),
                    experience=ResourceMeter(
                        key="settlement_experience",
                        name="Experience",
                        **_numeric_fields(entry, {"exp": "current", "expToLevelUp": "maximum"}),
                        note="maximum level" if entry.get("isFinalMaxLevel") else "",
                    ),
                    stock=ResourceMeter(
                        key="settlement_stock",
                        name="Stock",
                        **_numeric_fields(entry, {"remainMoney": "current", "moneyMax": "maximum"}),
                    ),
                    officer=ItemSummary(
                        id=str(entry.get("officerCharIds") or ""),
                        icon=image_links(entry.get("officerCharAvatar"), preferred=preferred),
                    )
                    if entry.get("officerCharAvatar") or entry.get("officerCharIds")
                    else None,
                    **(
                        {"maximum_level": bool(entry["isFinalMaxLevel"])}
                        if entry.get("isFinalMaxLevel") is not None
                        else {}
                    ),
                    last_tick_at=timestamp(entry.get("lastTickTime")),
                )
            )
        areas = []
        for entry in domain.get("levels") or []:
            counters = []
            for key, name in _EXPLORATION.items():
                count = entry.get(key)
                if isinstance(count, dict):
                    counters.append(
                        ResourceMeter(
                            key=key,
                            name=name,
                            **_numeric_fields(count, {"count": "current", "total": "maximum"}),
                        )
                    )
            areas.append(
                AreaProgress(
                    id=str(entry.get("levelId") or ""),
                    name=str(entry.get("name") or ""),
                    counters=counters,
                )
            )
        regions.append(
            RegionProgress(
                id=str(domain.get("domainId") or ""),
                name=str(domain.get("name") or ""),
                **_numeric_fields(domain, {"level": "level"}, integer=True),
                funds=ResourceMeter(
                    key="region_funds",
                    name="Funds",
                    **_numeric_fields(money, {"count": "current", "total": "maximum"}),
                ),
                settlements=settlements,
                areas=areas,
                factory=domain.get("factory"),
            )
        )
    return regions


def build_factory_state(data: dict[str, Any], player: PlayerIdentity, preferred: ImageSource) -> FactoryState:
    """Collect regional progress and spaceship rooms for a player.

    Args:
        data: Card data or its `detail` mapping with optional domains and spaceship.
        player: Identity of the role represented in the card.
        preferred: Image preference for officers and crew.

    Returns:
        [FactoryState][skport.games.endfield.models.world.FactoryState] with
        regions, cabins and the available card save time. Missing lists become empty.

    Raises:
        DecodeError: A number or timestamp is malformed.
        ValidationError: A nested model rejects a field such as a negative level or invalid URL.
    """
    detail = data.get("detail", data)
    cabins = [
        Cabin(
            id=str(room.get("id") or ""),
            name=str(room.get("name") or ""),
            **_numeric_fields(room, {"level": "level"}, integer=True),
            crew=[
                CrewMember(
                    id=str(member.get("charId") or ""),
                    name=str(member.get("name") or ""),
                    icon=image_links(member.get("avatarUrl"), preferred=preferred),
                    physical_strength=member.get("physicalStrength"),
                    favorability=member.get("favorability"),
                )
                for member in room.get("chars") or []
            ],
            kind=room.get("type"),
            reports=room.get("reports") or {},
        )
        for room in (detail.get("spaceShip") or {}).get("rooms") or []
    ]
    return FactoryState(
        player=player,
        regions=build_regions(detail.get("domain") or [], preferred),
        cabins=cabins,
        snapshot_at=timestamp((detail.get("base") or {}).get("saveTime")),
    )
