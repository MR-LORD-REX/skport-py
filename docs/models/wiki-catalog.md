# Wiki discovery

Start with [`wiki_categories()`][skport.games.endfield.client.EndfieldClient.wiki_categories] to discover the
taxonomy. [Catalog][skport.games.endfield.client.EndfieldClient.wiki_catalog] and [search][skport.games.endfield.client.EndfieldClient.wiki_search]
results are lists of summaries. A [batch][skport.games.endfield.client.EndfieldClient.wiki_items] and an
[index][skport.games.endfield.client.EndfieldClient.wiki_index] provide ID-keyed access.

```python
batch = await client.endfield.wiki_items([100, 109, 128])
for key, item in batch.items.items():
    print(key, item.name, item.related_game_id)
print(batch.missing_ids)
```

An associated game ID can map to multiple wiki articles. Use
`by_game_id()` when you need all matching candidates.

::: skport.games.endfield.models.wiki_catalog.WikiCatalogTree

::: skport.games.endfield.models.wiki_catalog.WikiCategory

::: skport.games.endfield.models.wiki_catalog.WikiIndex

::: skport.games.endfield.models.wiki_catalog.WikiBatchResult

::: skport.games.endfield.models.wiki.WikiSummary

::: skport.games.endfield.models.wiki.WikiAssociation

::: skport.games.endfield.models.wiki.WikiTag
