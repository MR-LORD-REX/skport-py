# Images, labels and items

[Image selection](../guides/assets-and-images.md) is local. The client keeps
available SKPORT and Enka URLs so a renderer can make its own choices.
[Equipment](equipment.md), [inventory entries](inventory.md) and
[attendance rewards](attendance.md) reuse the same image representation.

```python
from skport import ImageSource
from skport.games.endfield.models import ImageLinks

image = ImageLinks(skport="https://example.org/avatar.png", preferred=ImageSource.ENKA)
assert image.effective_source == ImageSource.SKPORT
assert image.url == image.skport
```

`ImageSource` is defined in [configuration](../api/config.md) and also
re-exported by the model package.

::: skport.games.endfield.models.images.ImageLinks

::: skport.games.endfield.models.images.CharacterImages

::: skport.games.endfield.models.images.SemanticLabel

::: skport.games.endfield.models.item.ItemSummary

::: skport.games.endfield.models.item.MedalSummary
