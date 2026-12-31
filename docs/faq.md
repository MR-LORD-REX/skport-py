# Frequently asked questions

## Why is the import different from the package name?

Install `skport-py` and write `from skport import SkportClient`. Use
[the installation check](getting-started/installation.md#install-from-pypi)
to confirm the active interpreter sees the package.

## Does a public lookup require a token?

Yes. Signed public reads use a viewer account. The target is selected by
its SKPORT community ID. That viewer can be separate from your Endfield
account. See [authentication](getting-started/account-tokens.md).

## Which profile method should I use?

Use [`skport_profile()`][skport.games.endfield.client.EndfieldClient.skport_profile]
for the social username, biography and community counts. Use
[`profile()`][skport.games.endfield.client.EndfieldClient.profile] or `card()`
for an Endfield role. For a visibility-independent read of your own card
use [`owned_card()`][skport.games.endfield.client.EndfieldClient.owned_card]
with your account token.

## Why did verification succeed but the card is unavailable?

Verification checks the social profile and visible binding. The player
controls both [global and section visibility](guides/skport-id-and-privacy.md).
If multiple roles match, provide the game UID and server together.
Public data can include only part of the roster.

## Why did I receive a dictionary?

The three methods `attendance()`, `inventory()` and `check_in()` default
to decoded results. Set `raw=False` when calling them for a typed result.
Do not repeat a claim just to convert the output. The
[normalizers](api/normalize-profiles.md) can process a saved response.

## Can I work without a network connection?

You can [process a saved response](examples/offline.md) or load a saved
pull history locally. `assets_offline=True` restricts Enka snapshot downloads.
The client still contacts SKPORT for new profile or owner data.

## Why is a build missing stats?

Check `calculation_state` and `issues`. An unavailable snapshot, unmatched
item or unsupported formula can prevent calculation. A disabled calculation
sets `not_requested`. See [asset updates](guides/assets-and-images.md) and
[the stat guide](guides/stat-calculation.md).

## How do I use this in a notebook or bot?

Create the client in your application's async lifecycle. Await each method
on the running event loop, and call `await client.close()` during shutdown
if the application does not use `async with`. See [initialization](getting-started/initialization.md).
