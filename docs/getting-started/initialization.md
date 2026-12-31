# Initialize a client

Choose the lifetime of your HTTP session and credential pool before making the
first request. In an async application, keep one client open across related
requests. Use one event loop for its lifetime.

## Let the client manage resources

```python
import os

from skport import SkportClient


async def read_username() -> str:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]], lang="en") as client:
        ef = client.endfield
        social = await ef.skport_profile(os.environ["SKPORT_ID"])
        return social.skport_username
```

Pass a nonempty list of account-token strings. The pool trims tokens and
deduplicates equal values. A bare string is rejected. Construction and context
entry perform no network requests. Accessing `client.endfield` creates the
shared asset manager, which can create the default `.sk_assets` directory.

The first signed request authenticates a viewer lazily. Call
[`await client.warm()`][skport.client.SkportClient.warm] during startup to
prepare the viewer accounts concurrently. It succeeds when at least one
account is ready. It does not fetch game data or download asset tables.

## Share a raw API

A [SkportAPI][skport.api.raw.SkportAPI] can outlive several client contexts.
Configure request settings on that API. A language view shares its pool,
transport, cache and lifecycle.

```python
from skport import SkportAPI, SkportClient


async def localized_cards(tokens: list[str], skport_id: str) -> None:
    async with SkportAPI(tokens=tokens, lang="en") as api:
        for locale in ("en", "ja"):
            async with SkportClient(api=api.with_language(locale)) as client:
                card = await client.endfield.profile(skport_id)
                print(card.locale, card.player.name, card.mission)
```

| Input | Responsible for closing |
| --- | --- |
| `SkportClient(tokens=[...])` | The client closes the API it creates. |
| `SkportClient(api=api)` | The owner of `api` closes it after all borrowers finish. |
| `assets=manager` | The caller closes the supplied manager. Otherwise the client closes its own. |
| `api.with_language("ja")` | Close the parent API. Closing the view alone leaves shared resources open. |

When passing `api=`, omit `tokens`, `config`, `lang` and `region`. You can still
override `icon_source` for that client or share an asset manager. If you cannot
use an async context manager, call `await client.close()` in a `finally` block.
Closing twice is safe.

Continue to [configuration](configuration.md) for timeouts, retries, asset
settings and language aliases, or inspect the
[constructor][skport.client.SkportClient] for the full signature.
