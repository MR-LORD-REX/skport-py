# Publishing a release

[`publish.yml`](https://github.com/MR-LORD-REX/skport-py/blob/main/.github/workflows/publish.yml)
publishes a verified wheel and source archive to
[PyPI](https://pypi.org/project/skport-py/) and then attaches the same files
to a GitHub release. Only creation of a matching release tag can reach
publication. Updating or deleting a tag skips the build.

## Configure GitHub once

1. Open **Settings → Environments → New environment** in
   [MR-LORD-REX/skport-py](https://github.com/MR-LORD-REX/skport-py).
   Name it exactly `pypi`.
2. Enable **Required reviewers** for production releases. Choose trusted
   maintainers and enable **Prevent self-review** where supported. Ensure an
   eligible reviewer other than the tag creator is available.
3. Under **Deployment branches and tags**, use **Selected branches and tags**.
   Add a **tag** rule for `v*`. Do not add branch rules to this environment.
4. Under **Settings → Rules → Rulesets**, protect `v*` tags against unauthorized
   creation, updates and deletion. Restrict release access to trusted
   maintainers. Review the tagged source and workflow before approving a job.
5. Allow the GitHub-maintained actions and
   `pypa/gh-action-pypi-publish@release/v1` in the repository's Actions policy.
   The final job needs permission to create a GitHub release.

## Configure PyPI Trusted Publishing

Sign in as a maintainer of the existing `skport-py` project.
Open [Manage project → Publishing](https://pypi.org/manage/project/skport-py/settings/publishing/)
and add a **GitHub** trusted publisher using the following exact values.

| Setting | Value |
| --- | --- |
| PyPI project | `skport-py` |
| Owner | `MR-LORD-REX` |
| Repository | `skport-py` |
| Workflow filename | `publish.yml` |
| Environment | `pypi` |

The file in Git is `.github/workflows/publish.yml`. Enter just the filename
on PyPI. Remove any obsolete trust for the former `release.yml` publisher
and revoke any legacy publishing token when no other release process needs it.
No PyPI secret is required. Consult
[PyPI's Trusted Publisher documentation](https://docs.pypi.org/trusted-publishers/)
for permission and identity troubleshooting.

## Prepare a new version

Update the literal `__version__` in `src/skport/_version.py` and the
[changelog](../changelog.md). Setuptools reads that literal. Use a canonical
[PEP 440](https://packaging.python.org/en/latest/specifications/version-specifiers/)
version without a local suffix. The tag must be exactly `v` followed by
that version, including any prerelease suffix such as `rc1`.
Check that the target version has never been published.

Use a clean checkout with an empty `dist/` directory. Install the tools,
run the [offline checks](contributing.md), and reproduce the release validation.
The following commands use Bash.

```bash
python -m pip install -e ".[dev,docs]" packaging twine
tag="v$(python -c 'import skport; print(skport.__version__)')"
python .github/scripts/release.py check-tag --tag "$tag"
python -m mkdocs build --strict
python scripts/check_docs.py
python -m build
python -m twine check --strict dist/*
python .github/scripts/release.py check-dist
```

The distribution check requires exactly one wheel and one `.tar.gz`.
It compares both filenames and their embedded names and versions against
project metadata. By default it writes `release-artifacts/SHA256SUMS`.
From the checkout root, run `sha256sum --check release-artifacts/SHA256SUMS`
to check the local files on Linux. Local validation never uploads files.

### Test the installed wheel

The release job installs the wheel and runs the offline tests from the
source archive. This catches missing modules, test data and documentation
examples. To reproduce the check in Bash on Linux or macOS, use a temporary
environment so the checkout's editable installation stays intact.

```bash
work="$(mktemp -d)"
python -m venv "$work/venv"
"$work/venv/bin/python" -m pip install dist/*.whl pytest pytest-asyncio
mkdir "$work/source"
tar -xzf dist/*.tar.gz --strip-components=1 -C "$work/source"
(
    cd "$work/source" || exit 1
    "$work/venv/bin/python" -I -m pytest -q -o pythonpath= tests
)
```

`-I` isolates the interpreter from user and environment import paths.
The empty `pythonpath` override keeps pytest from loading the unpacked
`src/` tree. The earlier checkout run covers the SDK docstrings.

## Push and approve

Merge the reviewed release changes and check out the intended commit on
`main`. Confirm `git status` is clean, then create and push just the new tag.
Run these commands in the same Bash session after validating `$tag`.

```bash
git tag -a "$tag" -m "Release $tag"
git push origin "$tag"
```

1. **Validate and build** checks the tag, release-helper tests, offline suite,
   Ruff, mypy, strict documentation and documentation coverage. It builds once,
   runs Twine and the metadata checks, and exercises the installed wheel
   with the source archive's offline tests. It uploads the validated `dist/`
   directory and a top-level `SHA256SUMS` as a single artifact for 14 days.
2. **Publish to PyPI** waits for `pypi` protection rules. Verify the tag,
   commit, checks and artifact before approving. The job downloads the exact
   build artifact by ID, checks its digest, verifies the manifest against
   the build job's hash and checks each distribution. Only
   this job has `id-token: write` in the publishing workflow. The PyPA action
   exchanges the GitHub OIDC identity for short-lived PyPI access and
   publishes the files under `release-artifacts/dist/` with attestations.
3. **Create GitHub release** runs only after publication. It downloads the
   same artifact, checks the hashes and attaches both files and `SHA256SUMS`.
   This is the only job with `contents: write`. Prereleases are marked as such.

Check the [PyPI files](https://pypi.org/project/skport-py/#files) and
[GitHub releases](https://github.com/MR-LORD-REX/skport-py/releases) after the run.

## Recover from failure

- For a tag mismatch, correct the version or choose the correct new tag.
  Do not move a published tag.
- If approval or OIDC fails, check the environment rules and all five
  publisher values. Check PyPI before retrying any failed upload.
- If PyPI accepted both files but the GitHub release job failed, rerun **only
  failed jobs** while the artifact is retained. An existing release for the
  same tag can have its attached files replaced by the validated copies.
- For a package correction, publish a new version. PyPI does not allow
  overwriting a previously uploaded distribution.
