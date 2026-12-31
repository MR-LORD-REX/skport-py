# Statistics and units

A calculated [build](character.md) carries a `StatBlock`. Its `values` map
holds final properties while `contributions` records formula inputs.
To reproduce a result, use [the formula stages](../guides/stat-calculation.md)
and the recorded asset revision.

```python
from skport.games.endfield.models import format_percent

assert format_percent(0.491675) == "49.2%"
```

Read the map directly to check presence. `value()` gives zero for a missing
property. `percent()` requires a present, fractional property.

::: skport.games.endfield.models.stats.StatBlock

::: skport.games.endfield.models.stats.StatValue

::: skport.games.endfield.models.stats.StatUnit

::: skport.games.endfield.models.stats.StatContribution

::: skport.games.endfield.models.stats.StatModifier

::: skport.games.endfield.models.stats.format_percent
