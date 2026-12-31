# Community profiles and verification

[`skport_profile()`][skport.games.endfield.client.EndfieldClient.skport_profile] works without a game binding.
[`verify_skid()`][skport.games.endfield.client.EndfieldClient.verify_skid] and [`verify_token()`][skport.games.endfield.client.EndfieldClient.verify_token]
also select an Endfield role. For the actual game card use
[`profile()`][skport.games.endfield.client.EndfieldClient.profile].

```python
print(user.skport_username, user.in_game_name)
print(user.game_uid, user.server_id, user.source_scope)
```

::: skport.games.endfield.models.user.VerifiedUser

::: skport.games.endfield.models.user.SocialProfile

::: skport.games.endfield.models.user.SocialProfileCounts

::: skport.games.endfield.models.user.SocialProfilePendant
