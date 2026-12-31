"""Shared headings and cell traversal for published wiki progression tables."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator

from skport.errors import ConfigError
from skport.games.endfield.models.wiki import WikiBlock, WikiPage, WikiTableCell

LEVEL_SECTIONS = frozenset({"level up", "레벨 증가", "レベルアップ"})
"""Normalized level section titles recognized in English, Korean and Japanese articles."""
SKILL_SECTIONS = frozenset({"combat skills", "전투 스킬", "戦闘スキル"})
"""Normalized combat skill headings used for published ranks and upgrade costs."""
COST_LABELS = frozenset({"cost", "재료 소모", "アイテム消費"})
"""Localized headings identifying the material cost column."""

_LEVEL = re.compile(r"lv\.?\s*([1-9][0-9]*)")
_SKILL_RANK = re.compile(r"rank\s*([1-9][0-9]*)")
_MASTERY = re.compile(r"(?:mastery|마스터리|スキル特化)\s*([1-3]|i{1,3})")


def label(text: str) -> str:
    """Normalize a heading for case-insensitive comparison.

    Args:
        text: Published heading, possibly containing full-width characters.

    Returns:
        NFKC-normalized and case-folded text with whitespace runs collapsed.
    """
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def level_number(text: str) -> int | None:
    """Read a positive level from an article heading.

    Args:
        text: Heading such as `Lv. 20` or `Lv20`.

    Returns:
        The level as an integer, or `None` if the entire label does not match.
    """
    match = _LEVEL.fullmatch(label(text))
    return int(match[1]) if match else None


def skill_rank(text: str) -> tuple[int, bool] | None:
    """Identify a published combat skill rank or mastery tier.

    Args:
        text: Rank heading or English, Korean or Japanese mastery heading.

    Returns:
        A pair of the positive rank and a mastery flag, or `None` for an
        unrecognized label. Mastery accepts numerals 1 to 3 or I to III.
    """
    heading = label(text)
    if rank := _SKILL_RANK.fullmatch(heading):
        return int(rank[1]), False
    if mastery := _MASTERY.fullmatch(heading):
        number = mastery[1]
        return (len(number) if number.startswith("i") else int(number)), True
    return None


def walk(blocks: list[WikiBlock]) -> Iterator[WikiBlock]:
    """Visit each block tree in document order.

    Args:
        blocks: Ordered roots of a document fragment.

    Yields:
        Each [WikiBlock][skport.games.endfield.models.wiki.WikiBlock] and its
        descendants in the order defined by the block's `walk()` method.
    """
    for block in blocks:
        yield from block.walk()


def cell_text(cell: WikiTableCell | None) -> str:
    """Read the text of a possibly empty table position.

    Args:
        cell: Table cell, or `None` for an unoccupied position.

    Returns:
        The cell's text or an empty string for `None`.
    """
    return cell.text if cell else ""


def require_operator(page: WikiPage) -> None:
    """Check that an article can be processed as an operator reference.

    Args:
        page: Article whose subcategory key must be `1`. If present, the
            main category ID must also be `1`.

    Raises:
        ConfigError: The article falls outside the Operators category.
    """
    if page.summary.category.key != "1" or page.summary.main_type_id not in {None, "1"}:
        raise ConfigError("wiki article is outside the Operators category")
