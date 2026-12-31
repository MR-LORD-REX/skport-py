# Roles and character selection

`Role` and `Target` are frozen dataclasses exported from `skport`.
A role identifies a game binding. A public target includes the community
account as well. The client checks supplied identifiers before requesting
a game card.

```python
from skport.games.endfield.identity import parse_roles, select_role

data = await client.api.binding(skport_id=skport_id)
role = select_role(parse_roles(data))
print(role.server_name, role.nickname)
```

Use the [character selectors](../guides/character-builds.md) for IDs,
localized names and zero-based indices. The build service processes the
selected records with the current [asset snapshot](assets.md).

::: skport.games.endfield.identity.Role

::: skport.games.endfield.identity.Target

::: skport.games.endfield.identity.parse_roles

::: skport.games.endfield.identity.select_role

::: skport.games.endfield.selection.character_records

::: skport.games.endfield.selection.select_character

::: skport.games.endfield.builds.BuildService
