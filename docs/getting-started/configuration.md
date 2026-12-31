# Configuration and languages

Use [ClientConfig][skport.config.ClientConfig] for shared settings. Passing
`lang`, `region` or `icon_source` to `SkportClient(tokens=...)` overrides that
choice for the client. A method's `lang` applies to that call.

```python
from pathlib import Path

from skport import ClientConfig, ImageSource, Language, SkportClient


async def read_card(tokens: list[str], skport_id: str) -> None:
    config = ClientConfig(
        lang=Language.EN,
        timeout=15.0,
        max_attempts=2,
        assets_dir=Path(".sk_assets"),
        icon_source=ImageSource.SKPORT,
    )
    async with SkportClient(tokens=tokens, config=config) as client:
        card = await client.endfield.profile(skport_id, lang="ja-JP")
        print(card.locale, card.mission)
```

## Supported languages

The global region is the default and only supported deployment.
`Region.CN` is reserved and raises `ConfigError`. The language parser strips
surrounding whitespace, ignores case and accepts underscores in place of hyphens.

| Language | Code | Other accepted spellings |
| --- | --- | --- |
| English | `en` | `en-US`, `en-GB` |
| Japanese | `ja` | `ja-JP`, `jp` |
| Korean | `ko` | `ko-KR`, `kr` |
| Simplified Chinese | `zh-Hans` | `zh-CN`, `chs` |
| Traditional Chinese | `zh-Hant` | `zh-TW`, `cht` |

Character name selection uses the localized response. News and pull records
use service-specific codes. See [language helpers](../api/config.md) and
[sharing an API across languages](initialization.md#share-a-raw-api).

## Request settings

| Setting | Default | Effect |
| --- | --- | --- |
| `timeout` | `20.0` | Positive total timeout in seconds per HTTP attempt |
| `per_token_concurrency` | `1` | Positive number of simultaneous leases per account |
| `min_interval` | `0.0` | Seconds to wait relative to an account's last recorded use |
| `cooldown` | `60.0` | Seconds before an account is eligible again after a cooldown |
| `max_attempts` | `3` | Positive safe-request attempt limit for transient failures |
| `retry_backoff` | `0.25` | Initial exponential backoff in seconds, before jitter |
| `refresh_interval` | `None` | Optional positive renewal interval in seconds, checked on use |
| `user_agent` | `Protocol().user_agent` | User-Agent sent by the transport |

Times must be finite. Delays can be zero. Set `refresh_interval` to choose
your own renewal schedule. The SDK checks it when preparing an account,
so it does not run a background timer. Credential recovery and selection
of another viewer are separate from the transient retry budget. See
[errors and retries](../guides/errors-and-retries.md).

## Cache and persistence

The default `cache=True` enables up to `cache_size=512` response entries.
The key for a signed GET includes the host, language, endpoint, ordered
parameters, role and account scope. Viewer requests share one public scope.
Each explicit owner token has a separate scope.

The usual lifetime is 60 seconds. The high-level wiki methods default to
one hour and banner listings to ten minutes. Their raw counterparts default
to 60 seconds. A positive `ttl` sets the lifetime of a new entry. An existing
entry keeps its original expiry. On methods accepting `ttl`, zero bypasses
both reading and storing the response for that call. It leaves any older
entry intact. A successful write invalidates its account scope.

The optional `login_store` directory holds sensitive credentials. It is
disabled by default. See [authentication](account-tokens.md#what-the-sdk-retains).

## Asset settings

`calculate_stats=True` requests static stats. With
`missing_assets=MissingAssetPolicy.PARTIAL` a failed calculation can return a
usable partial build. `icon_source` defaults to SKPORT. Configure `assets_dir`,
`assets_ref`, `assets_offline` and `assets_auto_update` to control the snapshot.
See [assets and images](../guides/assets-and-images.md) for download behavior and defaults.
