# Published operator reference

[`wiki_operator()`][skport.games.endfield.client.EndfieldClient.wiki_operator] extracts values from the published
article. For the stats of an equipped player character, see
[calculated builds](character.md). A published snapshot can retain
alternative observations when a level tab and the overview disagree.

```python
for snapshot in operator.stats:
    print(snapshot.level, snapshot.values)
for skill in operator.skills:
    print(skill.name, len(skill.ranks))
```

::: skport.games.endfield.models.wiki_operator.WikiOperatorReference

::: skport.games.endfield.models.wiki_operator.WikiStatSnapshot

::: skport.games.endfield.models.wiki_operator.WikiPublishedValue

::: skport.games.endfield.models.wiki_operator.WikiSkillReference

::: skport.games.endfield.models.wiki_operator.WikiSkillRank
