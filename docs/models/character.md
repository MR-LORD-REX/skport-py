# Characters and builds

A [single operator lookup][skport.games.endfield.client.EndfieldClient.character] returns a build by default.
[Collections][skport.games.endfield.client.EndfieldClient.characters] and [player cards](profile.md) include the
same model. The summary describes identity and progression. The full build
adds gear, owner information, calculation state and diagnostics.

```python
if build.stats is None:
    print(build.calculation_state, [issue.code for issue in build.issues])
else:
    print(build.stats.hp, build.stats.attack, build.asset_revision)
```

Disabling calculations can still yield a complete build when the operator
and its gear resolve. See [partial builds](../guides/character-builds.md#partial-builds-and-raw-data)
and [stat units](stats.md).

::: skport.games.endfield.models.character.CharacterBuild

::: skport.games.endfield.models.character.CharacterSummary

::: skport.games.endfield.models.character.BuildStatus

::: skport.games.endfield.models.character.CalculationState
