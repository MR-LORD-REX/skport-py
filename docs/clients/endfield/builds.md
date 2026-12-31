# Character builds

Use a collection method for a roster or a single method with exactly one
selector. Collection reads start with card summaries. Individual reads
default to a full character request. The following example selects the
first visible showcase entry if one exists.

```python
from skport.games.endfield.models import CharacterBuild

ef = client.endfield
roster = await ef.characters(skport_id, showcase_only=True)
if roster:
    first = roster[0]
    assert isinstance(first, CharacterBuild)
    build = await ef.character(skport_id, char_id=first.identity.skport_id)
    assert isinstance(build, CharacterBuild)
    print(build.name, build.calculation_state)
```

See [selection and partial builds](../../guides/character-builds.md),
[the calculation guide](../../guides/stat-calculation.md) and
[asset settings](../../guides/assets-and-images.md). The `raw` option skips
model construction and returns the selected service records.

::: skport.games.endfield.client.EndfieldClient.characters

::: skport.games.endfield.client.EndfieldClient.character

::: skport.games.endfield.client.EndfieldClient.owned_characters

::: skport.games.endfield.client.EndfieldClient.owned_character
