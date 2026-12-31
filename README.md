# skport-py

An asynchronous Python client for global SKPORT and Arknights: Endfield.
Read community profiles and game cards, inspect character builds, browse the
wiki, or sync your own pull history. Typed results are Pydantic models.
The raw API is available when you need the original response data.

[Documentation](https://mr-lord-rex.github.io/skport-py/) ·
[PyPI](https://pypi.org/project/skport-py/) ·
[Examples](https://github.com/MR-LORD-REX/skport-py/tree/main/examples) ·
[Issues](https://github.com/MR-LORD-REX/skport-py/issues)

## Install

Use Python 3.11 or newer. Install `skport-py` and import `skport`.

```bash
python -m pip install skport-py
```

## Read a community profile

Set `SKPORT_TOKEN` to a viewer [account token](https://mr-lord-rex.github.io/skport-py/getting-started/account-tokens/)
and `SKPORT_ID` to the target's [SKPORT community ID](https://mr-lord-rex.github.io/skport-py/guides/skport-id-and-privacy/).
Keep the token private. The example reads the values from the environment.

```python
import asyncio
import os

from skport import SkportClient


async def main() -> None:
    async with SkportClient(tokens=[os.environ["SKPORT_TOKEN"]], lang="en") as client:
        profile = await client.endfield.skport_profile(os.environ["SKPORT_ID"])
        print(profile.skport_username, profile.biography)


if __name__ == "__main__":
    asyncio.run(main())
```

For game data, follow the [quickstart](https://mr-lord-rex.github.io/skport-py/getting-started/quickstart/)
to select a visible Endfield role and read its card. [Owner operations](https://mr-lord-rex.github.io/skport-py/guides/owner-accounts/)
require the owner's account token explicitly. You can also
[try a saved response offline](https://mr-lord-rex.github.io/skport-py/examples/offline/).

## Develop locally

From a checkout, install the development and documentation extras in a virtual
environment. The default test suite runs offline.

```bash
python -m pip install -e ".[dev,docs]"
python -m pytest
python -m mkdocs build --strict
python scripts/check_docs.py
python -m mkdocs serve
```

See [Contributing](https://mr-lord-rex.github.io/skport-py/development/contributing/)
for lint, type and release checks.

## Credits and license

Character and equipment data from [Enka.Network](https://enka.network/)
support static stat calculations. SKPORT is the default artwork source.
For illustrated cards, see [endfield-cards](https://github.com/MR-LORD-REX/endfield-cards).

Released under [GPL-3.0-only](https://github.com/MR-LORD-REX/skport-py/blob/main/LICENSE.txt).
