# Authentication and account tokens

**You don't need your main account token for public data or the wiki.**
Create a temporary account at [SKPORT](https://www.skport.com/) and use its
Gryphline account token as your **viewer token**. Any SKPORT account you
control works as a viewer, even without a linked Endfield role.

Only [owner methods](../guides/owner-accounts.md) require the **owner token**
from the account linked to your Endfield role.

## Choose the account for each operation

Pass the viewer token to `SkportClient(tokens=[viewer])`. For owner methods,
pass `token=owner` directly to the method. Keep `owner` out of the viewer list
if you want to reserve it for your own records.

| Operation | Token to use | Target | `client.endfield` methods |
| --- | --- | --- | --- |
| Public profiles and roles | Viewer | Player's SKPORT ID | `skport_profile()`, `verify_skid()`, `resolve()` |
| Public cards and builds | Viewer | Player's SKPORT ID and optional role filters | `profile()`, `card()`, `characters()`, `character()` |
| Public reports | Viewer | Player's visible role | `activity()`, `factory()`, `monument()`, `contract()` |
| Wiki search and listings | Viewer | Search term or category | `wiki_search()`, `wiki_categories()`, `wiki_catalog()`, `wiki_index()` |
| Wiki articles and guides | Viewer | Article ID or IDs | `wiki_item()`, `wiki_items()`, `wiki_operator()`, `wiki_material()`, `wiki_upgrade_guide()` |
| Banners and game labels | Viewer | Published game data | `char_banners()`, `weapon_banners()`, `enums()` |
| Game news | No token sent | Official bulletins | `news()` |
| Your role, card and roster | Owner | Your linked Endfield role | `verify_token()`, `owned_card()`, `owned_characters()`, `owned_character()`, `owned_activity()` |
| Your inventory and pull history | Owner | Your linked Endfield role | `inventory()`, `pulls()` |
| Your attendance and reward claim | Owner | Your linked Endfield role | `attendance()`, `check_in()` |

For public player lookups, use the player's [SKPORT ID](../guides/skport-id-and-privacy.md).
You never need their token. Their privacy settings determine what you can see.

## Prepare your environment

### Get your account token

1. Open the [official SKPORT website](https://www.skport.com/) in your browser.

    ```text
    https://www.skport.com/
    ```

2. **Sign in to the account you want to use.** For public data or the wiki,
   create a temporary account or use any SKPORT account you control. For owner
   methods, sign in to the account linked to your Endfield role.

3. In the **same browser profile**, open the
   [SKPORT account-token page](https://web-api.skport.com/cookie_store/account_token)
   in a new tab while you are still signed in.

    ```text
    https://web-api.skport.com/cookie_store/account_token
    ```

4. Copy **only the account token value** from the response, without quotes or
   surrounding JSON. If you see no token, confirm that you are signed in to
   SKPORT in the same browser profile and reload the token page.

5. Save the value in your secret manager or process environment using the
   variable for your example below. If you need both accounts, switch accounts
   and repeat steps 2–4 to get the second token.

!!! warning "Keep both tokens private"
    Keep tokens, the full response and cached login files out of source control,
    logs, screenshots and support requests.

### Set the variables for the examples

- For the [public profile quickstart](quickstart.md), set `SKPORT_TOKEN` to
  your viewer token and `SKPORT_ID` to the player's community ID.
- For the [wiki and banner scripts](../examples/index.md#viewer-scripts), set
  `SKPORT_TOKENS` to a JSON array. A single viewer token is enough, for
  example `["your-viewer-token"]`.

You can skip owner setup for both. The examples read these variables with
`os.environ` and pass their values to the SDK.

| Variable | Value |
| --- | --- |
| `SKPORT_TOKEN` | Viewer token from any SKPORT account you control, including a temporary account |
| `SKPORT_ID` | Target community ID from the app's profile tab |
| `SKPORT_OWNER_TOKEN` | Token from your linked account, required only for owner methods |
| `SKPORT_TOKENS` | JSON array of token strings used by some [repository examples](../examples/index.md) |

## Verify your own role

This optional example uses both accounts. To verify your own role, pass the
owner token directly to `verify_token()`.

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

The SDK keeps the owner token separate from public requests unless you also
include it in the viewer list. Use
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
