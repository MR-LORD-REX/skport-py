# Upgrade costs

[`wiki_upgrade_guide()`][skport.games.endfield.client.EndfieldClient.wiki_upgrade_guide] extracts steps and
resolves available material summaries. Select the desired step IDs before
summing quantities. The result describes the published costs. To estimate
shortfalls you also need your own material balances.

```python
steps = [s.id for s in guide.steps if s.kind == "promotion"]
total = guide.total(steps)
print(guide.missing_groups, total.unpriced_step_ids)
for material in total.materials:
    print(material.wiki_id, material.quantity)
```

See [choosing a cost](../guides/wiki.md#prepare-an-upgrade-guide) when
the article contains multiple observations for the same step.

::: skport.games.endfield.models.wiki_upgrade.WikiUpgradeGuide

::: skport.games.endfield.models.wiki_upgrade.WikiUpgradeStep

::: skport.games.endfield.models.wiki_upgrade.WikiUpgradeCost

::: skport.games.endfield.models.wiki_upgrade.WikiMaterialAmount

::: skport.games.endfield.models.wiki_upgrade.WikiUpgradeTotal

::: skport.games.endfield.models.wiki_upgrade.WikiUpgradeKind
    options:
      show_attribute_values: true

::: skport.games.endfield.models.wiki_upgrade.WikiCostStatus
    options:
      show_attribute_values: true
