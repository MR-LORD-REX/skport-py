# Activity and reports

Read resource counters directly from card snapshots. Monument and Contingency
Contract reports also resolve the roster and join team members to the
available character data.

```python
activity = await client.endfield.activity(skport_id)
if activity.sanity is not None:
    print(activity.sanity.current, activity.sanity.recovery_at)
factory = await client.endfield.factory(skport_id)
for room in factory.cabins:
    print(room.name, len(room.crew))
```

Use [raw endpoints](../../api/endfield.md) to inspect the source data.
These report methods always return [typed models](../../models/world.md).

::: skport.games.endfield.client.EndfieldClient.activity

::: skport.games.endfield.client.EndfieldClient.owned_activity

::: skport.games.endfield.client.EndfieldClient.factory

::: skport.games.endfield.client.EndfieldClient.monument

::: skport.games.endfield.client.EndfieldClient.contract
