# Contributing

Use Python 3.11 or later and a fresh [virtual environment](../getting-started/installation.md#create-a-virtual-environment).
Run commands from a checkout of [MR-LORD-REX/skport-py](https://github.com/MR-LORD-REX/skport-py).

```bash
python -m pip install -e ".[dev,docs]" packaging
python -m pytest -q
python -m ruff check src examples tests scripts .github/scripts
python -m ruff format --check src examples tests scripts .github/scripts
python -m mypy src/skport examples
python -m unittest discover -s .github/scripts -p test_release.py
```

The default pytest run includes docstring examples from `src/skport` and
excludes tests marked `live`. Unit tests cover concurrency, caching, request
recovery, model validation and calculation. Contract tests use sanitized
fixtures to check request shapes, conversions and scripts from the guides.
The separate release tests validate metadata, tags and checksums. Pull
requests run the offline suite on Python 3.11 and 3.14. The 3.11 job also
checks the release helpers, lint, formatting and types.

## Change a method or model

1. Follow the [request path](project-structure.md) to identify the owning
   endpoint, normalizer and output type.
2. Add offline tests for the observed response, including omitted values
   and failures where relevant. Remove tokens, credentials, identifying
   information, headers and private payloads from fixtures.
3. Describe each public parameter, return value and supported exception in
   a Google-style docstring. For model fields, write an `Attributes:` section
   on the declaring class. Keep types, constraints and defaults in Python.
4. Add a reference directive in the appropriate topic, then run the
   [strict site and coverage checks](documentation.md#build-and-check).
   Review at least one affected guide, method and return model together.

## Reproduce a focused check

```bash
python -m pytest tests/contract/test_pulls.py -q
python -m pytest tests/contract/test_documentation.py -q
python -m pytest tests/unit/test_output_models.py -q
```

Use the [fixture notes](https://github.com/MR-LORD-REX/skport-py/tree/main/tests/fixtures/skport)
to understand which fields have been replaced or reduced. Keep live account
files outside the tracked tree. Include the affected behavior, tests and
documentation changes in your pull request.
