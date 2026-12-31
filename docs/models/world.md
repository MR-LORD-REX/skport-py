# Activity and world progress

[`activity()`][skport.games.endfield.client.EndfieldClient.activity] and [`owned_activity()`][skport.games.endfield.client.EndfieldClient.owned_activity]
capture resources at the returned server time. [`factory()`][skport.games.endfield.client.EndfieldClient.factory]
collects regions, settlements and spaceship rooms. Regional progress also
appears on [player cards](profile.md).

```python
if report.sanity is not None:
    print(report.sanity.current, report.sanity.maximum, report.sanity.ratio)
```

A ratio above one is valid. For a regional meter, inspect
[`model_fields_set`](../guides/working-with-responses.md#missing-and-zero)
to see whether a zero count came from the service.

::: skport.games.endfield.models.progress.LiveStatus

::: skport.games.endfield.models.progress.ResourceMeter

::: skport.games.endfield.models.world.FactoryState

::: skport.games.endfield.models.world.RegionProgress

::: skport.games.endfield.models.world.AreaProgress

::: skport.games.endfield.models.world.Settlement

::: skport.games.endfield.models.world.Cabin

::: skport.games.endfield.models.world.CrewMember
