# Inventory

[`inventory(raw=False)`][skport.games.endfield.client.EndfieldClient.inventory] returns the selected role's inventory.
The optional `enrich=True` setting can add display metadata from the
owner card and wiki. It leaves quantities and progression intact.

```python
for entry in inventory.weapons.values():
    count = entry.count if entry.count is not None else "unknown"
    print(entry.name or entry.id, entry.owned, count)
```

See [inventory enrichment](../guides/wiki.md#enrich-an-owners-inventory)
for field provenance and unresolved joins.

::: skport.games.endfield.models.inventory.Inventory

::: skport.games.endfield.models.inventory.InventoryOperator

::: skport.games.endfield.models.inventory.InventorySkill

::: skport.games.endfield.models.inventory.InventoryEntry

::: skport.games.endfield.models.inventory.InventoryMetadataSource
