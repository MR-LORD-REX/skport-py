# Endfield client

Access `client.endfield` from a configured [SkportClient][skport.client.SkportClient].
It shares the caller's request language, credentials and transport. For
Endfield-specific output settings, see [configuration](../../getting-started/configuration.md).

```python
import asyncio
import os

from skport import SkportClient


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]]) as client:
        target = await client.endfield.resolve(os.environ["SKPORT_ID"])
        print(target.role_id, target.server_id)


asyncio.run(main())
```

## Method directory

| Task | Methods |
| --- | --- |
| [Profiles and identity](profiles.md) | [`resolve`][skport.games.endfield.client.EndfieldClient.resolve], [`skport_profile`][skport.games.endfield.client.EndfieldClient.skport_profile], [`verify_skid`][skport.games.endfield.client.EndfieldClient.verify_skid], [`verify_token`][skport.games.endfield.client.EndfieldClient.verify_token], [`profile`][skport.games.endfield.client.EndfieldClient.profile], [`card`][skport.games.endfield.client.EndfieldClient.card] |
| [Character builds](builds.md) | [`characters`][skport.games.endfield.client.EndfieldClient.characters], [`character`][skport.games.endfield.client.EndfieldClient.character], [`owned_characters`][skport.games.endfield.client.EndfieldClient.owned_characters], [`owned_character`][skport.games.endfield.client.EndfieldClient.owned_character] |
| [Activity and reports](reports.md) | [`activity`][skport.games.endfield.client.EndfieldClient.activity], [`owned_activity`][skport.games.endfield.client.EndfieldClient.owned_activity], [`factory`][skport.games.endfield.client.EndfieldClient.factory], [`monument`][skport.games.endfield.client.EndfieldClient.monument], [`contract`][skport.games.endfield.client.EndfieldClient.contract] |
| [Owner operations](owner.md) | [`owned_card`][skport.games.endfield.client.EndfieldClient.owned_card], [`attendance`][skport.games.endfield.client.EndfieldClient.attendance], [`check_in`][skport.games.endfield.client.EndfieldClient.check_in], [`inventory`][skport.games.endfield.client.EndfieldClient.inventory], [`pulls`][skport.games.endfield.client.EndfieldClient.pulls] |
| [Wiki and game data](wiki.md) | [`wiki_categories`][skport.games.endfield.client.EndfieldClient.wiki_categories], [`wiki_catalog`][skport.games.endfield.client.EndfieldClient.wiki_catalog], [`wiki_search`][skport.games.endfield.client.EndfieldClient.wiki_search], [`wiki_items`][skport.games.endfield.client.EndfieldClient.wiki_items], [`wiki_index`][skport.games.endfield.client.EndfieldClient.wiki_index], [`wiki_item`][skport.games.endfield.client.EndfieldClient.wiki_item], [`wiki_operator`][skport.games.endfield.client.EndfieldClient.wiki_operator], [`wiki_upgrade_guide`][skport.games.endfield.client.EndfieldClient.wiki_upgrade_guide], [`wiki_material`][skport.games.endfield.client.EndfieldClient.wiki_material], [`char_banners`][skport.games.endfield.client.EndfieldClient.char_banners], [`weapon_banners`][skport.games.endfield.client.EndfieldClient.weapon_banners], [`enums`][skport.games.endfield.client.EndfieldClient.enums], [`news`][skport.games.endfield.client.EndfieldClient.news] |

Follow each return type to its model or, for `resolve()`, the
[Target dataclass][skport.games.endfield.identity.Target].
Shared [request errors](../../guides/errors-and-retries.md)
can affect any network call. For decoded responses, use the
[raw endpoint group](../../api/endfield.md).

::: skport.games.endfield.client.EndfieldClient
    options:
      members: [assets, builds, close]
