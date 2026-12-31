"""Discovery responses and exact wiki identity lookups."""

from __future__ import annotations

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.images import SemanticLabel
from skport.games.endfield.models.wiki import WikiSummary, WikiTag


class WikiCategory(SemanticLabel):
    """Main category or subcategory in the localized wiki catalog.

    Inherits the category key, name and artwork from
    [SemanticLabel][skport.games.endfield.models.images.SemanticLabel]. Use the key as a category ID when
    selecting articles.

    Attributes:
        parent_id: Parent category ID from `fatherTypeId`, if supplied.
        position: Numeric position supplied by the service.
        style: Optional presentation style code.
        status: Optional category status code.
        subcategories: Child categories in service order.
        filters: Top-level [WikiTag][skport.games.endfield.models.wiki.WikiTag] groups in this category's
            filter tree.
    """

    parent_id: str | None = None
    position: int | None = None
    style: int | None = None
    status: int | None = None
    subcategories: list[WikiCategory] = Field(default_factory=list)
    filters: list[WikiTag] = Field(default_factory=list)


class WikiCatalogTree(OutputModel):
    """Category and filter hierarchy returned by `wiki_categories()`.

    Use this result to discover category IDs before requesting a localized catalog.

    Attributes:
        locale: Language code requested for the category tree.
        categories: Ordered main categories, each with its subcategories and filters.
    """

    locale: str
    categories: list[WikiCategory] = Field(default_factory=list)


class WikiIndex(OutputModel):
    """Local index of article summaries returned by `wiki_index()`.

    Look up a known article ID in `items` or use `by_game_id()` to find all published associations for an
    entity in a specific category.

    Attributes:
        locale: Language code used to request the catalogs.
        items: Map from wiki article IDs to [WikiSummary][skport.games.endfield.models.wiki.WikiSummary]
            records.
        issues: Diagnostics for failed category lookups in a partial `wiki_index()` result.
            `wiki_items()` leaves this list empty and reports omitted articles in `missing_ids`.
    """

    locale: str
    items: dict[str, WikiSummary] = Field(default_factory=dict)
    issues: list[ModelIssue] = Field(default_factory=list)

    def by_game_id(
        self, game_id: str | int, *, type_sub_id: str | int, type_main_id: str | int = 1
    ) -> list[WikiSummary]:
        """Find indexed articles associated with a game entity in one category.

        Args:
            game_id: Game entity ID, as text or an integer.
            type_sub_id: Required subcategory ID, such as `1` for operators.
            type_main_id: Parent category ID. Defaults to `1` for the Endfield Database.

        Returns:
            All matching [WikiSummary][skport.games.endfield.models.wiki.WikiSummary] objects in index order,
            or an empty list. IDs are compared as exact strings. This is a local lookup with no network
            request.

        Examples:
            >>> from skport.games.endfield.models import WikiIndex, WikiSummary
            >>> article = WikiSummary(id="7", main_type_id="1", sub_type_id="2", related_game_id="42")
            >>> catalog = WikiIndex(locale="en", items={article.id: article})
            >>> [item.id for item in catalog.by_game_id(42, type_sub_id=2)]
            ['7']
            >>> catalog.by_game_id(42, type_sub_id=1)
            []
        """
        return [
            summary
            for summary in self.items.values()
            if summary.main_type_id == str(type_main_id)
            and summary.sub_type_id == str(type_sub_id)
            and summary.related_game_id == str(game_id)
        ]


class WikiBatchResult(WikiIndex):
    """Article summaries and omissions returned by `wiki_items()`.

    The inherited [WikiIndex][skport.games.endfield.models.wiki_catalog.WikiIndex] maps article IDs to
    summaries. The client combines results from all batches and keeps the requested IDs in first-seen order.
    A failed request raises an exception. Only articles absent from successful responses count as missing.

    Attributes:
        requested_ids: Trimmed article IDs requested by the client, with duplicates removed.
        missing_ids: Requested IDs absent from the returned item maps.
        main_categories: Main category metadata indexed by category ID.
        subcategories: Subcategory metadata indexed by category ID.
    """

    requested_ids: list[str] = Field(default_factory=list)
    missing_ids: list[str] = Field(default_factory=list)
    main_categories: dict[str, WikiCategory] = Field(default_factory=dict)
    subcategories: dict[str, WikiCategory] = Field(default_factory=dict)
