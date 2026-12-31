# Project structure

The distribution is `skport-py`. Setuptools finds the import package
`skport` under `src/` and reads the single version literal from
`src/skport/_version.py`. `py.typed` marks the package's inline annotations.

## Follow a public card read

1. [SkportClient][skport.client.SkportClient] builds or borrows a
   [SkportAPI][skport.api.raw.SkportAPI] and registers a factory for
   `Game.ENDFIELD`. The registry caches the game instance on first access.
2. [`profile()`][skport.games.endfield.client.EndfieldClient.profile] delegates
   to [`card()`][skport.games.endfield.client.EndfieldClient.card].
   A binding lookup selects a visible role and validates any explicit filters.
3. [EndfieldRawAPI][skport.games.endfield.api.EndfieldRawAPI] requests the card
   for the resulting [Target][skport.games.endfield.identity.Target].
   [RequestAPI][skport.api.base.RequestAPI] validates scope and language,
   then checks the response cache on eligible GETs.
4. On a miss, the pipeline leases an account, prepares the signed request and
   calls [Transport][skport.transport.session.Transport]. A reusable
   `aiohttp` session sends it. [`check_envelope()`][skport.errors.check_envelope]
   returns the decoded data or raises an SDK exception.
5. With `raw=True` the call ends here. Otherwise
   [BuildService][skport.games.endfield.builds.BuildService] uses the returned
   roster, optional labels and local snapshot to resolve each build.
   [Static calculation](../guides/stat-calculation.md) is configurable.
6. The normalizers construct [PlayerCard](../models/profile.md) with nested
   [CharacterBuild](../models/character.md) instances. Pydantic validates
   the declared fields.

An [owner read](../guides/owner-accounts.md) verifies the role against the
explicit token's bindings and keeps that identity throughout the operation.

## Source map

| Location under `src/skport/` | Responsibility |
| --- | --- |
| `client.py`, `config.py`, `games/base.py`, `games/registry.py` | Lifecycle, settings and game factories |
| `api/`, `auth/`, `transport/` | Raw community methods, authentication, HTTP and safe retries |
| `cache.py`, `errors.py`, `logging.py`, `metrics.py` | Request support and diagnostics |
| `assets/` | Snapshot download, validation, installation and artwork paths |
| `games/endfield/client.py`, `api.py`, `endpoints.py` | Typed methods, raw endpoints and paths |
| `games/endfield/identity.py`, `selection.py`, `pulls.py` | Binding resolution, character selection and history sync |
| `games/endfield/builds.py`, `resolve/`, `calc/` | Loadout assembly and calculations |
| `games/endfield/clean/`, `models/` | Conversion from service records and Pydantic output contracts |

## Add a game integration

Implement [GameClient][skport.games.base.GameClient] and register a factory
on the client registry. Keep the shared transport and pool with the parent
API. Add a directory under `docs/clients/` and a link on the
[clients page](../clients/index.md). Put game-specific models and processing
references in their own groups and extend the docs hook's model discovery
for the new export package. Use a new entry in `mkdocs.yml` and verify
all return links as part of the [documentation checks](documentation.md).
