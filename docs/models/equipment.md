# Weapons and equipment

Inspect these records on [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
returned by [`character()`][skport.games.endfield.client.EndfieldClient.character] or
[`owned_character()`][skport.games.endfield.client.EndfieldClient.owned_character]. Empty equipment slots are omitted.
Set effects can be declared before a set becomes active.

```python
for piece in build.equipment:
    for line in piece.stat_lines:
        print(piece.slot, line.name, line.display, line.stat_ids)
```

A single line can affect several properties at the same enhancement level.
Use the [stat guide](../guides/stat-calculation.md) to trace the calculation.

::: skport.games.endfield.models.weapon.Weapon

::: skport.games.endfield.models.weapon.Gem

::: skport.games.endfield.models.weapon.GemTerm

::: skport.games.endfield.models.equipment.Equipment

::: skport.games.endfield.models.equipment.EquipmentSlot

::: skport.games.endfield.models.equipment.StatLine

::: skport.games.endfield.models.equipment_set.EquipmentSet
