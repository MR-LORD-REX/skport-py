# Player cards

[`profile()`][skport.games.endfield.client.EndfieldClient.profile], [`card()`][skport.games.endfield.client.EndfieldClient.card] and
[`owned_card()`][skport.games.endfield.client.EndfieldClient.owned_card] return a card by default. Compare
`counts.characters` with `len(card.characters)` before treating the
returned list as the player's whole roster.

```python
for build in card.characters:
    if build.identity.skport_id in card.showcase_ids:
        print(build.name, build.level)
```

For configured order use [`characters(showcase_only=True)`][skport.games.endfield.client.EndfieldClient.characters].
See [profile visibility](../guides/skport-id-and-privacy.md) for the sharing controls.

::: skport.games.endfield.models.profile.PlayerCard

::: skport.games.endfield.models.profile.OwnershipCounts

::: skport.games.endfield.models.profile.ProfilePrivacy
