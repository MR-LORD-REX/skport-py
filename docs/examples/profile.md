# Read a public profile and showcase

Use a [viewer token and target ID](../getting-started/account-tokens.md)
to read the configured showcase in display order. The code verifies the
binding and then reuses its UID and server. It requests the visible
character records once, without an individual detail request per operator.

```python
import asyncio
import os

from skport import PrivacyError, SkportClient, TargetNotFound
from skport.games.endfield.models import CharacterBuild


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]]) as client:
        ef = client.endfield
        try:
            user = await ef.verify_skid(os.environ["SKPORT_ID"])
            builds = await ef.characters(
                user.skport_id,
                role_id=user.game_uid,
                server_id=user.server_id,
                showcase_only=True,
                full=False,
            )
        except PrivacyError:
            print("The requested information is private.")
            return
        except TargetNotFound:
            print("Check the profile ID and role selection.")
            return

        print(user.in_game_name, user.server_name)
        for build in builds:
            assert isinstance(build, CharacterBuild)
            attack = build.stats.attack if build.stats is not None else "unavailable"
            print(build.name, build.level, attack)


if __name__ == "__main__":
    asyncio.run(main())
```

A showcase can be empty. Remove `showcase_only=True` to use all returned
characters. The assertion narrows the return type for type checkers because
`characters()` also supports raw dictionaries. If the first request needs a
new snapshot, the SDK may
[download Enka tables](../guides/assets-and-images.md).

See [`characters()`][skport.games.endfield.client.EndfieldClient.characters],
[CharacterBuild](../models/character.md) and [errors](../guides/errors-and-retries.md).
