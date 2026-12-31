# Profiles and identity

Use the social ID to select a public account. A SKPORT username and an
in-game name can differ. [Verification](../../guides/public-profiles.md)
combines both identities without loading a full game card.

```python
ef = client.endfield
user = await ef.verify_skid(skport_id)
card = await ef.profile(user.skport_id, role_id=user.game_uid, server_id=user.server_id)
print(user.skport_username, card.player.name, len(card.characters))
```

Use [`owned_card()`][skport.games.endfield.client.EndfieldClient.owned_card]
for your own account when public visibility is disabled.

::: skport.games.endfield.client.EndfieldClient.resolve

::: skport.games.endfield.client.EndfieldClient.skport_profile

::: skport.games.endfield.client.EndfieldClient.verify_skid

::: skport.games.endfield.client.EndfieldClient.verify_token

::: skport.games.endfield.client.EndfieldClient.profile

::: skport.games.endfield.client.EndfieldClient.card
