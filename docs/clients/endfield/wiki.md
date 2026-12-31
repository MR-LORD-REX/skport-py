# Wiki and game data

Use the catalog to discover stable article IDs, then load details for the
entries you need. Article IDs, associated game IDs and banner listing IDs
belong to separate namespaces.

```python
ef = client.endfield
operators = await ef.wiki_catalog(type_sub_id=1, lang="en")
if operators:
    page = await ef.wiki_item(operators[0].id, lang="en")
    print(page.summary.name, len(page.sections))
```

The [wiki guide](../../guides/wiki.md) covers search filters, article
fallbacks, upgrade totals, inventory enrichment and regional schedules.
See [wiki discovery](../../models/wiki-catalog.md) for the result types.

::: skport.games.endfield.client.EndfieldClient.wiki_categories

::: skport.games.endfield.client.EndfieldClient.wiki_catalog

::: skport.games.endfield.client.EndfieldClient.wiki_search

::: skport.games.endfield.client.EndfieldClient.wiki_items

::: skport.games.endfield.client.EndfieldClient.wiki_index

::: skport.games.endfield.client.EndfieldClient.wiki_item

::: skport.games.endfield.client.EndfieldClient.wiki_operator

::: skport.games.endfield.client.EndfieldClient.wiki_upgrade_guide

::: skport.games.endfield.client.EndfieldClient.wiki_material

::: skport.games.endfield.client.EndfieldClient.char_banners

::: skport.games.endfield.client.EndfieldClient.weapon_banners

::: skport.games.endfield.client.EndfieldClient.enums

::: skport.games.endfield.client.EndfieldClient.news
