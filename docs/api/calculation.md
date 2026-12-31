# Static calculation

Use `skport.games.endfield.calc` with a [resolved character](resolution.md)
to calculate numeric properties from a snapshot. The
[stat guide](../guides/stat-calculation.md) walks through the formulas.
For a small example, add two modifiers to one property and inspect the
result without loading any tables.

```python
from skport.games.endfield.calc import StatSheet

sheet = StatSheet(main=39, secondary=42)
sheet.add(1, 100, source="example:base")
sheet.add(1, 0.1, "BaseMultiplier", source="example:bonus")
assert sheet.output() == {1: 110}
```

::: skport.games.endfield.calc.engine.calculate_character

::: skport.games.endfield.calc.types.CalculationResult

::: skport.games.endfield.calc.types.Contribution

::: skport.games.endfield.calc.types.ResolvedCharacter

::: skport.games.endfield.calc.types.ResolvedEquipment

::: skport.games.endfield.calc.levels.weapon_skill_levels

::: skport.games.endfield.calc.sheet.StatSheet

::: skport.games.endfield.calc.sheet.stat_unit

::: skport.games.endfield.calc.sheet.FLAT_STATS

::: skport.games.endfield.calc.sheet.FRACTION_STATS

::: skport.games.endfield.calc.sheet.FACTOR_STATS

::: skport.games.endfield.calc.sheet.FORMULAS
