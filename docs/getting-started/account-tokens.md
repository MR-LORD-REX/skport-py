# Authentication and account tokens

The client accepts a Gryphline account token for an account you control.
SKPORT authenticates signed lookups even when the target profile is public.
The SDK has no interactive login screen.

## Choose the account for each operation

| Operation | Credential | Target |
| --- | --- | --- |
| Public profiles, cards and reports | A viewer in `tokens=[...]` | A SKPORT community ID and optional role filters |
| Wiki and banner reads | A viewer in the pool | A search, article ID or category |
| Owner roster, inventory, attendance and pull records | The owner's token passed to the method | A bound role on that account |

A viewer can use a separate account without an Endfield binding. Public reads
follow the target's [privacy settings](../guides/skport-id-and-privacy.md).
For your own account, use the token associated with the Endfield binding.

## Prepare your environment

Sign in to the [official SKPORT website](https://www.skport.com/) with your own
account. Use the site's
[account-token response](https://web-api.skport.com/cookie_store/account_token)
for that signed-in account. Store only the account token value in private
application settings. Keep the response, credentials and any cached login files
out of source control, logs and support requests.

The examples read these environment variables with `os.environ`. Supply them
through your application's secret manager or process environment. The library
itself reads the arguments you pass in Python.

| Variable | Value |
| --- | --- |
| `SKPORT_TOKEN` | A single viewer account token for the quickstart |
| `SKPORT_ID` | Target community ID from the app's profile tab |
| `SKPORT_OWNER_TOKEN` | Your Endfield account token for owner operations |
| `SKPORT_TOKENS` | JSON array of token strings used by some [repository examples](../examples/index.md) |

## Verify your own role

```python
import os

from skport import SkportClient


async def verify_owner() -> None:
    viewer = os.environ["SKPORT_TOKEN"]
    owner = os.environ["SKPORT_OWNER_TOKEN"]
    async with SkportClient(tokens=[viewer]) as client:
        user = await client.endfield.verify_token(owner)
        print(user.in_game_name, user.server_name)
```

An explicit token outside the viewer pool gets a retained owner account
that the pool keeps out of public rotation. A token you include in the viewer
list remains eligible for public requests. Use
[role selection](../guides/owner-accounts.md#select-a-bound-role) when the
account has multiple Endfield bindings.

## What the SDK retains

The [token pool][skport.auth.pool.TokenPool] exchanges a token for a reusable
SKPORT credential on demand. A rejected credential on a safe read can trigger
one renewal and a retry. An owner request stays on its selected account.
The optional `refresh_interval` controls proactive renewal on use.

By default credentials stay in memory. Setting `ClientConfig.login_store`
enables a directory of plaintext JSON files containing reusable credentials and
signing keys. The cache excludes the original account token. Restrict file
permissions to the application account, and remove persistent entries separately
when retiring an account. Closing the client releases owned in-memory resources.

See [configuration](configuration.md) and [errors and retries](../guides/errors-and-retries.md).
