# Quickstart

Read the Endfield name attached to a visible SKPORT community account.
Start with the [installed package](installation.md), set
[`SKPORT_TOKEN`](account-tokens.md) to a viewer account token and set
[`SKPORT_ID`](../guides/skport-id-and-privacy.md) to the target's community ID.

## Verify a player

Save this script as `quickstart.py` and run `python quickstart.py`.

```python
import asyncio
import os

from skport import SkportClient, TargetNotFound


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]], lang="en") as client:
        try:
            user = await client.endfield.verify_skid(os.environ["SKPORT_ID"])
        except TargetNotFound:
            print("Check the profile ID and the visible Endfield role.")
            return
        print(user.skport_username, user.in_game_name)
        print(user.game_uid, user.server_name)


if __name__ == "__main__":
    asyncio.run(main())
```

[`verify_skid()`][skport.games.endfield.client.EndfieldClient.verify_skid]
reads fresh social and binding data and returns a
[VerifiedUser][skport.games.endfield.models.user.VerifiedUser].
The first name is the community username. The second comes from the selected
game binding and can be empty. Verification does not load character tables
or establish that the game card is public.

If the account has several visible roles and no unique default, pass
[`role_id` and `server_id`](../guides/public-profiles.md#select-the-game-account).
For other failures, see [errors and retries](../guides/errors-and-retries.md).

## Read the selected role's card

Inside the `async with` block, after verification, add the following.

```python
card = await client.endfield.profile(
    user.skport_id,
    role_id=user.game_uid,
    server_id=user.server_id,
)
print(card.player.name, card.authority_level, card.world_level)
for build in card.characters:
    print(build.name, build.level, build.images.splash.url)
    if build.stats is not None:
        print(build.stats.hp, build.stats.attack, build.stats.defense)
    else:
        print(build.calculation_state, [issue.code for issue in build.issues])
```

The [PlayerCard][skport.games.endfield.models.profile.PlayerCard] contains the
characters SKPORT exposes to the viewer. A nonempty roster can trigger an
initial download of [Enka tables](../guides/assets-and-images.md). If enrichment
is incomplete, the default policy retains the build and its diagnostics.

The context manager closes resources created by the client. In a notebook or
application with an existing event loop, use `await main()` in place of
`asyncio.run(main())`.

Continue with [initialization](initialization.md), [character selectors](../guides/character-builds.md)
or [reading and serializing models](../guides/working-with-responses.md).
