---
hide:
  - navigation
  - toc
---

<div class="intro" markdown>

Python 3.11+ &nbsp; / &nbsp; Global SKPORT

# skport-py

Read Arknights: Endfield profiles, inspect operator builds and work with your own
account data in Python. One asynchronous client handles authentication, requests
and conversion to typed Pydantic models.

[Get started :material-arrow-right:](getting-started/quickstart.md){ .md-button .md-button--primary }
[Explore the API](api/index.md){ .md-button }

</div>

## Read a community profile

Install the [PyPI package](https://pypi.org/project/skport-py/) in a Python environment.

```bash
python -m pip install skport-py
```

Set `SKPORT_TOKEN` to your viewer [account token](getting-started/account-tokens.md)
and `SKPORT_ID` to the [profile ID](guides/skport-id-and-privacy.md) you want to read.
This example reads a [SocialProfile][skport.games.endfield.models.user.SocialProfile]
without downloading game tables.

```python
import asyncio
import os

from skport import SkportClient


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]], lang="en") as client:
        profile = await client.endfield.skport_profile(os.environ["SKPORT_ID"])
        print(profile.skport_username, profile.biography)


asyncio.run(main())
```

For an Endfield game card, use [`profile()`][skport.games.endfield.client.EndfieldClient.profile].
To try the models without an account, start with the [offline walkthrough](examples/offline.md).

## Choose your next step

<div class="grid cards" markdown>

-   :material-gamepad-variant-outline: **[Clients](clients/index.md)**

    Find Endfield methods by task, from role selection to resource reports and wiki search.

-   :material-account-lock-outline: **[Owner accounts](guides/owner-accounts.md)**

    Read your inventory, check attendance and save your pull history with an explicit owner token.

-   :material-chart-box-outline: **[Character builds](guides/character-builds.md)**

    Match equipment to cached Enka data and trace the modifiers behind a calculated stat.

-   :material-code-braces: **[API reference](api/index.md)**

    Look up signatures, configuration defaults, raw endpoints and error handling.

-   :material-file-tree-outline: **[Models](models/index.md)**

    Follow return types into field tables with defaults, validation rules and nested records.

-   :material-console: **[Examples](examples/index.md)**

    Run focused scripts from the repository or follow an annotated example.

</div>

[Installation](getting-started/installation.md) ·
[GitHub](https://github.com/MR-LORD-REX/skport-py) ·
[PyPI](https://pypi.org/project/skport-py/) ·
[Changelog](changelog.md)
