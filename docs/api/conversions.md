# Shared conversions

`skport.games.endfield.clean.common` handles common wire values before
model construction. Use these helpers when processing previously fetched
data with the same conventions as the client.

```python
from skport.games.endfield.clean.common import description, timestamp

assert timestamp(0) is None
assert description("Bonus {rate:0.0%}", {"rate": 0.125}) == "Bonus 12.5%"
```

For gameplay calculations, use the separate [calculator](calculation.md).
A formatted description is intended for display.

::: skport.games.endfield.clean.common.wire_object

::: skport.games.endfield.clean.common.wire_list

::: skport.games.endfield.clean.common.numeric

::: skport.games.endfield.clean.common.timestamp

::: skport.games.endfield.clean.common.rarity

::: skport.games.endfield.clean.common.semantic

::: skport.games.endfield.clean.common.image_links

::: skport.games.endfield.clean.common.description
