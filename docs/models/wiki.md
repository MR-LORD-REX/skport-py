# Wiki articles and materials

[`wiki_item()`][skport.games.endfield.client.EndfieldClient.wiki_item] returns an article with ordered widgets,
inline content and convenient text fields. [`wiki_material()`][skport.games.endfield.client.EndfieldClient.wiki_material]
projects recognized acquisition, usage and recipe data from that article.
Follow the [document blocks](wiki-blocks.md) for tables, lists and item links.

```python
for section in page.sections:
    print(section.title, section.text)
for issue in page.issues:
    print(issue.path, issue.code)
```

::: skport.games.endfield.models.wiki.WikiPage

::: skport.games.endfield.models.wiki.WikiSection

::: skport.games.endfield.models.wiki.WikiEntry

::: skport.games.endfield.models.wiki.WikiField

::: skport.games.endfield.models.wiki.WikiAudio

::: skport.games.endfield.models.wiki.WikiMaterial

::: skport.games.endfield.models.wiki.WikiMaterialRecipe
