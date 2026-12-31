# Wiki documents and tables

A [wiki article](wiki.md) can contain nested blocks in lists and table cells.
Use `walk()` to traverse the document in depth-first order. A cell spanned
by another position can be `None`. Source coordinates connect an
[operator stat](wiki-operator.md) or [upgrade cost](wiki-upgrade.md)
to its original article.

```python
for root in page.description_blocks:
    for block in root.walk():
        print(block.kind, block.text)
```

::: skport.games.endfield.models.wiki.WikiBlock

::: skport.games.endfield.models.wiki.WikiInline

::: skport.games.endfield.models.wiki.WikiItemRef

::: skport.games.endfield.models.wiki.WikiListItem

::: skport.games.endfield.models.wiki.WikiTableCell

::: skport.games.endfield.models.wiki.WikiCellSource
