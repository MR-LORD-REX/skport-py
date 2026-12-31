# Base models and identities

All normalized records share `OutputModel` settings. A
[PlayerCard][skport.games.endfield.models.profile.PlayerCard] carries a
player identity while each [build](character.md) carries a separate
character identity. Keep the SKPORT community ID, in-game role UID,
operator record ID and Enka template ID distinct.

```python
from skport.games.endfield.models import PlayerIdentity

player = PlayerIdentity(skport_id="100", game_uid="200", server_id="3")
print(player.model_dump(exclude_unset=True))
```

::: skport.games.endfield.models.base.OutputModel

::: skport.games.endfield.models.base.ModelIssue

::: skport.games.endfield.models.identity.PlayerIdentity

::: skport.games.endfield.models.identity.CharacterIdentity
