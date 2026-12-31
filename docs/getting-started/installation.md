# Installation

Use **Python 3.11 or later**. Install the distribution `skport-py` and import
it as `skport`. Pip installs `aiohttp` and Pydantic 2 with the package.

## Create a virtual environment

=== "Linux and macOS"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

=== "Windows PowerShell"

    ```powershell
    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    ```

## Install from PyPI

```bash
python -m pip install skport-py
python -c "import skport; print(skport.__version__)"
```

The second command imports the client and prints its version without contacting
SKPORT. If the import fails, run `python -m pip show skport-py` in the same
environment. Check that your script isn't named `skport.py`.

## Install from a checkout

For local changes, run the following in the repository root.

```bash
python -m pip install -e .
```

The [contributing guide](../development/contributing.md) covers the optional
`dev` and `docs` tools. To make a request, prepare an
[account token](account-tokens.md) and continue to the
[quickstart](quickstart.md). The [offline example](../examples/offline.md)
needs only the installed package.
