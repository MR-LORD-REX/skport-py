# API reference

Import the main client and configuration from `skport`. Network calls are
asynchronous. The [Endfield method directory](../clients/endfield/index.md#method-directory)
groups everyday operations by task. Each typed response links to its definition.

```python
from skport import ClientConfig, Language, SkportAPI, SkportClient, SkportError
from skport.games.endfield.models import CharacterBuild, PlayerCard
```

## Public entry points

| You need | Start with |
| --- | --- |
| Manage lifetime, share a session or register a game | [Client and registry](client.md) |
| Choose language, artwork or asset policy | [Configuration](config.md) |
| Interpret HTTP responses and business codes | [Exceptions](exceptions.md) |
| Inspect normalized fields or model helpers | [Model reference](../models/index.md) |
| Read community or account data directly | [Raw SKPORT API](raw.md) |
| Access individual game endpoints or page through records | [Endfield endpoints](endfield.md) and [pull records](pulls.md) |

## Request infrastructure

Follow a request from the [token pool](auth.md) through
[the request pipeline](requests.md) to the reusable [HTTP transport](transport.md).
Use the [endpoint constants](endpoints.md) for path names and
[cache and diagnostics](utilities.md) to understand what is retained.

## Endfield processing

For applications working with saved responses, the lower-level helpers expose
individual processing stages. These functions expect the decoded service
shape. For a complete example, see [offline processing](../examples/offline.md).

- [Roles and selectors](selection.md) match the player and character.
- [Asset management](assets.md), [resolution](resolution.md) and
  [calculation](calculation.md) connect a loadout to static game tables.
- Normalizers assemble [profiles and reports](normalize-profiles.md),
  [builds and loadouts](normalize-builds.md), and [wiki and catalog data](normalize-wiki.md).
- [Shared conversions](conversions.md) handle service timestamps, images, labels and text.

## Installed version

The package re-exports `__version__` as `skport.__version__`.

::: skport._version.__version__
    options:
      show_attribute_values: true
