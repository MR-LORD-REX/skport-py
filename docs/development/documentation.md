# Documentation and GitHub Pages

The [published site](https://mr-lord-rex.github.io/skport-py/) is a static
build of `docs/`. Material provides navigation, search and highlighted code.
The Python handler for mkdocstrings reads Google-style docstrings from `src/`.

## Build and check

```bash
python -m pip install -e ".[docs]"
python -m mkdocs build --strict
python scripts/check_docs.py
python -m mkdocs serve
```

Run the commands from the repository root.
Open the address printed by the development server for a local preview.
Use a fresh server process after changing imported model definitions.
The `site/` output is disposable and ignored by Git.

## Add a reference

Use a defining path, for example the following directive in a model page.

```markdown
::: skport.games.endfield.models.profile.PlayerCard
```

Each object should have one reference location. Link to it from other pages
or docstrings using a qualified identifier.

```markdown
[PlayerCard][skport.games.endfield.models.profile.PlayerCard]
```

The hook in `scripts/model_reference.py` enriches model directives in
`docs/models/`. It reads the declaring class's `Attributes:` with Griffe,
then combines those descriptions with Pydantic's fields, inherited metadata,
defaults, bounds and nested types. It resolves forward references locally.
Mkdocstrings renders each model's introductory text, properties and methods.
The hook links a record back to its parent records, client methods, model
helpers and conversion functions using the annotated inputs and results.
It places each field table inside its class section so that a field search
such as `refresh_at` leads directly to
[ResourceMeter][skport.games.endfield.models.progress.ResourceMeter].
Adding a new model requires exporting it, documenting its declared
fields and placing its directive in a relevant page.

`mkdocs build --strict` fails on unresolved references, missing pages or
invalid configuration. `scripts/check_docs.py` checks docstring coverage and
the rendered site, including exports, module constants, nested links and
return descriptions. It checks the visible field types, defaults and bounds
against the models and verifies that each field appears under its class in
the search index. It compiles Python snippets in the README, documentation
pages and public docstrings. The offline suite also runs selected examples
with fixture responses. Both documentation checks run in CI.

## Enable GitHub Pages

1. Open **Settings → Pages → Build and deployment** in
   [MR-LORD-REX/skport-py](https://github.com/MR-LORD-REX/skport-py).
   Select **GitHub Actions** as the source.
2. Under **Settings → Environments**, review the `github-pages` environment.
   Restrict deployments to the `main` branch. Configure reviewers if desired.
3. Allow the actions referenced in
   [`docs.yml`](https://github.com/MR-LORD-REX/skport-py/blob/main/.github/workflows/docs.yml)
   under your repository or organization policy.
4. After merging, check **Actions → Documentation** and the deployment URL.
   The manual run option on `main` can rebuild the site without a new commit.

Pull requests targeting `main` build and validate with read-only repository
access. Only a push to `main` or a manual run on that branch uploads `site/`
as a Pages artifact. A separate job configures and deploys Pages with
`pages: write` and `id-token: write`. Concurrent production runs are serialized.
PRs have separate concurrency groups and never upload production previews.

The previous site's `#/…` bookmarks are mapped to the new page paths by
`docs/assets/js/legacy-links.js`. New links should point to the MkDocs page
or the generated Python anchor.
