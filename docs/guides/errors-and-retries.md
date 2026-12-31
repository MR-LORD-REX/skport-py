# Errors and retries

SDK exceptions derive from [SkportError][skport.errors.SkportError]. Catch a specific exception when your
application can handle that condition, or catch `SkportError` at its integration
boundary.

## Handle a public lookup

```python
import asyncio
import os

from skport import PrivacyError, SkportClient, SkportError, TargetNotFound


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]]) as client:
        try:
            card = await client.endfield.profile(skport_id=os.environ["SKPORT_ID"])
        except PrivacyError:
            print("This player's requested information is private.")
        except TargetNotFound:
            print("No matching visible Endfield account was found.")
        except SkportError as error:
            print(type(error).__name__, error.status, error.path)
        else:
            print(card.player.name)


if __name__ == "__main__":
    asyncio.run(main())
```

## Choose the appropriate response

- `ConfigError`: correct invalid arguments, unsupported settings, or selectors.
- `AuthError`: the supplied account token or an authenticated session was rejected.
- `PoolExhausted`: no viewer is available or the selected owner is cooling down.
  Check `retry_after` for a suggested delay.
- `TargetNotFound`: check the target ID and role filters. Default selection may be ambiguous.
- `PrivacyError` or `ForbiddenError`: handle source visibility or permission restrictions.
- `RateLimitError`: respect the upstream delay and reduce request volume if needed.
- `NetworkError` or `ServerError`: a request failed or the upstream service is unavailable.
- `DecodeError`: the service did not return the expected response structure.
- `AssetError`, `MappingError`, or `UnsupportedFormula`: canonical enrichment failed.
- `AlreadyCheckedIn`: the owner has already claimed the daily attendance reward.
- `APIError`: another unsuccessful business or HTTP response was received.

Errors expose request context such as `status`, `code`, `path`, `attempt`, and
`retry_after` when available. Missing numeric metadata defaults to `None`.
The path defaults to an empty string and excludes query parameters. Error
classification depends on the endpoint, operation and response. For example,
business code `10001` can indicate an expired session, a missing binding or
a duplicate attendance claim. A null wiki item raises
[WikiNotFound][skport.errors.WikiNotFound].

The [exception reference](../api/exceptions.md) shows the inheritance
hierarchy. Pydantic `ValidationError` can propagate from model construction,
and local history exports can raise `OSError`. Handle these separately.

## Automatic retries

Safe reads retry transient network/server failures and rate-limit responses,
using the configured attempt limit and any supplied `Retry-After` delay.
Authenticated reads can refresh a rejected session before repeating the read.
Owner calls retain the supplied account identity during recovery.

The SDK sends a write such as `check_in()` once. A timeout can occur after
the service accepts a claim. Before considering another attempt,
[read the calendar without using cached data](owner-accounts.md#check-the-calendar-after-a-timeout).

## Missing canonical data

By default, a failed build resolution or calculation returns a partial build
with `issues`, `stats=None`, and `calculation_state="unavailable"`. The SKPORT fetch succeeded, and the build lacks some enrichment.

Use `ClientConfig(missing_assets="raise")` to propagate enrichment errors.
An explicit `await client.update_assets()` raises `AssetError` on failure while
preserving the previous valid snapshot.

## Enable diagnostic logging

```python
from skport.logging import configure

configure(level="DEBUG")
```

Logging is opt-in and does not configure the root logger. SDK request logs contain
the HTTP method, endpoint path, status and duration. Your own
application should likewise avoid logging account tokens and raw login data.

See [configuration](../getting-started/configuration.md) for timeout and retry settings.
