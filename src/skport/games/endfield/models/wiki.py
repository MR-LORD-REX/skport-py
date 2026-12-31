"""Wiki information reusable by guide and operator-reference card layouts."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.images import ImageLinks, SemanticLabel
from skport.games.endfield.models.item import ItemSummary
from skport.games.endfield.models.skills import Skill
from skport.games.endfield.models.talents import TalentTree


class WikiAssociation(OutputModel):
    """Game entity linked by a wiki article's brief.

    The article ID and the associated game ID belong to separate namespaces. Use the enclosing summary's
    category to scope lookups.

    Attributes:
        game_id: Game entity ID published in the article's association data.
        kind: Service's association type, such as `char`.
        name: Name attached to the association, if present.
        dot_type: Optional display marker for the associated entity.
    """

    game_id: str
    kind: str = ""
    name: str = ""
    dot_type: str | None = None


class WikiTag(SemanticLabel):
    """One filter group or leaf from a wiki category.

    Inherits the key and label from [SemanticLabel][skport.games.endfield.models.images.SemanticLabel]. The
    category tree preserves the hierarchy, while summaries expose matched tags through `facets`.

    Attributes:
        value: Semantic value such as `rarity_6`, empty when no definition is available.
        type: Numeric tag type from the service when available.
        hidden: Whether the service explicitly hides this tag, or `None` when unspecified.
        group_id: Key of the parent tag, if present.
        children: Nested filter tags in the published order.
    """

    value: str = ""
    type: int | None = None
    hidden: bool | None = None
    group_id: str | None = None
    children: list[WikiTag] = Field(default_factory=list)


class WikiSummary(OutputModel):
    """Article metadata shared by wiki discovery results and detailed pages.

    Use `id` with `wiki_item()`. The optional `related_game_id` links this article to a game entity. Available
    tags, labels and links vary across discovery endpoints.

    Attributes:
        id: Wiki article ID represented as text.
        name: Localized article name, with a fallback to its brief.
        category: Subcategory key, display label and available icon.
        icon: Article cover from the wiki brief.
        description: Plain caption or brief text for discovery results. Article pages use the brief
            description.
        caption: Ordered inline runs from the article caption.
        related_game_id: Game ID from the association, or `None` without a published link.
        locale: Article language reported by the service, if present.
        tags: Simple key and name pairs for the article's tag IDs.
        dot_type: Optional display marker from the article brief.
        main_type_id: Main wiki category ID, if available.
        sub_type_id: Wiki subcategory ID, if available.
        main_category: Key and display label of the parent category.
        association: Full [WikiAssociation][skport.games.endfield.models.wiki.WikiAssociation] when the brief
            supplies a game ID.
        facets: Tags with their filter metadata where available. Unmatched IDs retain their keys.
        redirect_url: Desktop redirect link from the article brief.
        mobile_redirect_url: Mobile redirect link from the article brief.
        hide_detail_cover: Whether the brief explicitly requests hiding the cover on the detail page.
        status: Numeric publication status as supplied by the wiki.
        published_at: UTC publication time when supplied.
        last_audit_passed_at: UTC time of the most recent successful article audit when supplied.
    """

    id: str
    name: str = ""
    category: SemanticLabel = Field(default_factory=SemanticLabel)
    icon: ImageLinks = Field(default_factory=ImageLinks)
    description: str = ""
    caption: list[WikiInline] = Field(default_factory=list)
    related_game_id: str | None = None
    locale: str | None = None
    tags: list[SemanticLabel] = Field(default_factory=list)
    dot_type: str | None = None
    main_type_id: str | None = None
    sub_type_id: str | None = None
    main_category: SemanticLabel = Field(default_factory=SemanticLabel)
    association: WikiAssociation | None = None
    facets: list[WikiTag] = Field(default_factory=list)
    redirect_url: str | None = None
    mobile_redirect_url: str | None = None
    hide_detail_cover: bool = False
    status: int | None = None
    published_at: datetime | None = None
    last_audit_passed_at: datetime | None = None


class WikiItemRef(OutputModel):
    """Inline article reference in wiki text or a recipe.

    The reference preserves the wiki ID even if the caller supplied no article index or the target was missing
    from it.

    Attributes:
        id: Referenced wiki article ID.
        count: Published nonnegative quantity, or `None` when absent or unreadable.
        display_type: Service's `showType` hint for displaying the link.
        item: Resolved [ItemSummary][skport.games.endfield.models.item.ItemSummary] with the article's name,
            description and icon when present in the supplied index.
    """

    id: str
    count: int | None = Field(default=None, ge=0)
    display_type: str | None = None
    item: ItemSummary | None = None


class WikiInline(OutputModel):
    """One formatted run within a wiki caption or text block.

    Known runs expose convenient text and typed link information. Unknown run data can be inspected in
    `source_type` and `metadata`.

    Attributes:
        kind: Normalized kind of content, falling back to `unknown` for unsupported runs.
        source_type: Original inline kind from the article.
        text: Readable text, link label, item reference label or base pronunciation text.
        reference: [WikiItemRef][skport.games.endfield.models.wiki.WikiItemRef] for an entry run with a
            published ID.
        url: Link destination when supplied by a link run.
        reading: Pronunciation separated from the base text when the format is recognized.
        bold: Whether the source explicitly sets bold text.
        italic: Whether the source explicitly sets italic text.
        underline: Whether the source explicitly requests underlining.
        color: Optional wiki color token.
        metadata: Additional or unrecognized inline data retained by the parser.
    """

    kind: Literal["text", "entry", "link", "pronunciation", "unknown"]
    source_type: str = ""
    text: str = ""
    reference: WikiItemRef | None = None
    url: str | None = None
    reading: str | None = None
    bold: bool = False
    italic: bool = False
    underline: bool = False
    color: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class WikiCellSource(OutputModel):
    """Locate an operator value or upgrade cost in a wiki article.

    The identifiers trace a value through its widget, tab and table. A source can refer to an entire block if
    row and column information is unavailable.

    Attributes:
        article_id: Wiki article containing the observation.
        locale: Language of that article when supplied.
        section_id: ID of the widget containing the table.
        entry_id: ID of the tab within that widget.
        block_id: Document-local table block ID.
        row_id: Source row ID, empty for a block-level reference.
        column_id: Source column ID, empty for a block-level reference.
    """

    article_id: str
    locale: str | None = None
    section_id: str
    entry_id: str
    block_id: str
    row_id: str = ""
    column_id: str = ""


class WikiTableCell(OutputModel):
    """A populated cell in a wiki table.

    The cell keeps the original coordinates and spans. In the surrounding table, positions with no cell entry
    remain `None`, including positions covered by a merged cell.

    Attributes:
        row_id: ID from the table's ordered row list.
        column_id: ID from the table's ordered column list.
        row_span: Positive number of rows occupied, defaulting to one.
        column_span: Positive number of columns occupied, defaulting to one.
        background_color: Cell background token when provided.
        vertical_align: Published vertical alignment hint, if present.
        blocks: Ordered [WikiBlock][skport.games.endfield.models.wiki.WikiBlock] objects making up the cell's
            content.
    """

    row_id: str
    column_id: str
    row_span: int = Field(default=1, ge=1)
    column_span: int = Field(default=1, ge=1)
    background_color: str | None = None
    vertical_align: str | None = None
    blocks: list[WikiBlock] = Field(default_factory=list)

    @property
    def text(self) -> str:
        """Return the cell's block texts joined by newlines with outer whitespace stripped."""
        return "\n".join(block.text for block in self.blocks).strip()

    @property
    def item_refs(self) -> list[WikiItemRef]:
        """Collect item references throughout the cell's content.

        Returns:
            A list of [WikiItemRef][skport.games.endfield.models.wiki.WikiItemRef] objects in traversal order,
            including links in nested blocks and repeated references.
        """
        return [ref for root in self.blocks for block in root.walk() for ref in block.item_refs]


class WikiListItem(OutputModel):
    """An entry in a wiki list block.

    The parser retains the item's ID and position even if its content is unavailable. See the enclosing page's
    `issues` for missing list items.

    Attributes:
        id: Document-local identifier in the list's item map.
        blocks: Content blocks for this entry, including any nested list.
    """

    id: str
    blocks: list[WikiBlock] = Field(default_factory=list)

    @property
    def text(self) -> str:
        """Return the item's block texts joined by newlines with outer whitespace stripped."""
        return "\n".join(block.text for block in self.blocks).strip()


class WikiBlock(OutputModel):
    """A document block in a wiki description, entry, list or table.

    Use `text` for a plain rendering or `walk()` to traverse nested content. Unsupported kinds retain
    available payload data in `metadata`. The article parser reports missing and cyclic references in the
    page's issues.

    Attributes:
        id: Block identifier within the source document.
        kind: Normalized block type, such as `text`, `table`, `list` or `unknown`.
        source_type: Original kind, including service names such as `externalVideo`.
        text: Plain rendering, including image descriptions, child text or flattened table rows.
        image: Artwork for an image block or a video's cover.
        url: External video destination when present.
        runs: Ordered [WikiInline][skport.games.endfield.models.wiki.WikiInline] elements for a text block.
        item_refs: Item links directly in this block's inline runs. Use `walk()` for descendants.
        children: Direct child blocks such as quote contents or list fallback content.
        list_kind: List style from the service, if supplied.
        list_items: List entries in published order, each with its own nested blocks.
        row_ids: Table row identifiers in display order.
        column_ids: Table column identifiers in display order.
        row_header: Published `rowHeader` flag, or `None` if unspecified.
        column_header: Published `colHeader` flag, or `None` if unspecified.
        rows: Table grid in row and column order. Missing cell positions remain `None`.
        metadata: Additional table or list fields and payloads for unknown block kinds.
    """

    id: str = ""
    kind: Literal["text", "image", "table", "list", "quote", "video", "separator", "unknown"] = "unknown"
    source_type: str = ""
    text: str = ""
    image: ImageLinks = Field(default_factory=ImageLinks)
    url: str | None = None
    runs: list[WikiInline] = Field(default_factory=list)
    item_refs: list[WikiItemRef] = Field(default_factory=list)
    children: list[WikiBlock] = Field(default_factory=list)
    list_kind: str | None = None
    list_items: list[WikiListItem] = Field(default_factory=list)
    row_ids: list[str] = Field(default_factory=list)
    column_ids: list[str] = Field(default_factory=list)
    row_header: bool | None = None
    column_header: bool | None = None
    rows: list[list[WikiTableCell | None]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def walk(self) -> Iterator[WikiBlock]:
        """Traverse the block tree depth first.

        Yields:
            This [WikiBlock][skport.games.endfield.models.wiki.WikiBlock], then its child blocks, list item
            blocks and populated table cell blocks in document order, visiting each subtree before the next
            sibling.
        """
        yield self
        for block in self.children:
            yield from block.walk()
        for item in self.list_items:
            for block in item.blocks:
                yield from block.walk()
        for row in self.rows:
            for cell in row:
                if cell is not None:
                    for block in cell.blocks:
                        yield from block.walk()


class WikiAudio(OutputModel):
    """Audio metadata attached to an article entry.

    The parser exposes the published resource link and text without downloading the clip.

    Attributes:
        id: Clip identifier within the article.
        title: Display title of the clip.
        transcript: Localized text from the clip's `profile` field.
        url: Published audio resource URL, or `None` when unavailable.
    """

    id: str = ""
    title: str = ""
    transcript: str = ""
    url: str | None = None


class WikiEntry(OutputModel):
    """A tab inside a wiki section.

    The tab can link to two documents, one for its introduction and one for its main content. Both are
    available as plain text and as structured blocks.

    Attributes:
        id: Tab ID local to the surrounding widget.
        title: Published tab title, with the section title used for unlisted tabs.
        name: Introduction name, falling back to the tab title.
        kind: Type label from the tab's introduction.
        icon: Artwork associated with the tab.
        illustration: Image provided by the introduction.
        description: Plain text assembled from the introduction blocks.
        text: Plain text assembled from the main content blocks.
        intro_blocks: Structured introduction content in document order.
        intro_id: Identifier of the introductory document, if supplied.
        blocks: Structured main content in document order.
        content_id: Identifier of the main document, if supplied.
        audio: Published clip metadata and transcripts in source order.
    """

    id: str = ""
    title: str = ""
    name: str = ""
    kind: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    illustration: ImageLinks = Field(default_factory=ImageLinks)
    description: str = ""
    text: str = ""
    intro_blocks: list[WikiBlock] = Field(default_factory=list)
    intro_id: str = ""
    blocks: list[WikiBlock] = Field(default_factory=list)
    content_id: str = ""
    audio: list[WikiAudio] = Field(default_factory=list)


class WikiField(OutputModel):
    """One labeled value in a wiki overview table.

    Entries appear in the surrounding section and in the page's flattened `info_fields` list.

    Attributes:
        id: Field identifier within the table.
        label: Localized heading with surrounding whitespace stripped.
        value: Published value as trimmed text.
    """

    id: str = ""
    label: str = ""
    value: str = ""


class WikiSection(OutputModel):
    """One widget in an ordered article chapter.

    Sections retain their original tab and field collections in addition to readable text and a list of item
    references.

    Attributes:
        title: Widget title after leading slash and whitespace cleanup.
        text: Entry descriptions, body text and labeled overview values combined into paragraphs.
        items: Distinct linked items in first-seen order. Unresolved links retain the wiki ID.
        id: Widget identifier used to resolve this section's content.
        chapter_id: ID of the containing chapter.
        chapter: Title of the containing chapter.
        kind: Widget type as supplied by the service.
        entries: Ordered [WikiEntry][skport.games.endfield.models.wiki.WikiEntry] tabs, followed by any
            unlisted entries from the tab map.
        fields: Overview table fields, preserving their published order.
    """

    title: str = ""
    text: str = ""
    items: list[ItemSummary] = Field(default_factory=list)
    id: str = ""
    chapter_id: str = ""
    chapter: str = ""
    kind: str = ""
    entries: list[WikiEntry] = Field(default_factory=list)
    fields: list[WikiField] = Field(default_factory=list)


class WikiPage(OutputModel):
    """A normalized article returned by `EndfieldClient.wiki_item()`.

    The article parser preserves structured content and extracts convenient views of the same sections. Use
    `skill_entries` for published skill tabs or `wiki_operator()` for parsed skill ranks.

    Attributes:
        summary: Article identity, language and classification in a
            [WikiSummary][skport.games.endfield.models.wiki.WikiSummary].
        illustration: Article illustration with the summary cover as a fallback.
        skills: Optional build-style skills. The article parser leaves this list empty.
        talents: Optional build-style talent tree, empty by default in article responses.
        sections: Widgets ordered by chapter and position within the chapter.
        quote: Opening quoted line with recognized quote marks removed, or an empty string.
        bio: Description after removing a recognized opening quote, otherwise the full description.
        description_blocks: Structured content of the brief description when supplied as a document.
        info_fields: Overview fields flattened across all sections in order.
        skill_entries: Operator tabs with a type and introductory content.
        lore: Tabs from recognized profile or operator-intel sections.
        issues: Diagnostics for missing references, cycles or excessive document nesting.
    """

    summary: WikiSummary
    illustration: ImageLinks = Field(default_factory=ImageLinks)
    skills: list[Skill] = Field(default_factory=list)
    talents: TalentTree = Field(default_factory=TalentTree)
    sections: list[WikiSection] = Field(default_factory=list)
    quote: str = ""
    bio: str = ""
    description_blocks: list[WikiBlock] = Field(default_factory=list)
    info_fields: list[WikiField] = Field(default_factory=list)
    skill_entries: list[WikiEntry] = Field(default_factory=list)
    lore: list[WikiEntry] = Field(default_factory=list)
    issues: list[ModelIssue] = Field(default_factory=list)


class WikiMaterialRecipe(OutputModel):
    """One recipe row extracted from a recognized material table.

    The four source IDs locate the row in the article. Input and output references keep any published item
    quantities.

    Attributes:
        section_id: Widget containing the recipe table.
        entry_id: Tab containing the recipe.
        table_id: Document-local identifier of the table block.
        row_id: Row ID of the input cell.
        name: Title of the recipe's section.
        requirement: Condition text for this row, including a condition spanning multiple rows.
        requirement_label: Heading of the condition column.
        inputs: Ordered item references from the materials column.
        outputs: Ordered item references from the production column.
    """

    section_id: str
    entry_id: str
    table_id: str
    row_id: str
    name: str = ""
    requirement: str = ""
    requirement_label: str = ""
    inputs: list[WikiItemRef] = Field(default_factory=list)
    outputs: list[WikiItemRef] = Field(default_factory=list)


class WikiMaterial(OutputModel):
    """Acquisition, usage and crafting details returned by `wiki_material()`.

    The parser recognizes localized section labels and recipe table headings. The original recipe sections
    remain available even when individual rows cannot be extracted.

    Attributes:
        summary: Source article's identity and metadata.
        acquisition: Recognized sections describing where to obtain the item.
        usage: Recognized sections explaining uses for the item.
        recipe_sections: Sections from the article's recognized recipe chapter.
        recipes: Parsed [WikiMaterialRecipe][skport.games.endfield.models.wiki.WikiMaterialRecipe] rows with
            both input and output links.
        issues: Article diagnostics and warnings about recipe layouts or missing references.
    """

    summary: WikiSummary
    acquisition: list[WikiSection] = Field(default_factory=list)
    usage: list[WikiSection] = Field(default_factory=list)
    recipe_sections: list[WikiSection] = Field(default_factory=list)
    recipes: list[WikiMaterialRecipe] = Field(default_factory=list)
    issues: list[ModelIssue] = Field(default_factory=list)
