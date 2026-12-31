# Changelog

Highlights from the [repository tags](https://github.com/MR-LORD-REX/skport-py/tags).
Check `skport.__version__` when comparing an installed package with this site,
which follows the default branch.

## [1.0.0](https://github.com/MR-LORD-REX/skport-py/compare/v0.1.4...v1.0.0) · 2026-12-31

- Migrated the documentation to MkDocs Material with generated Python and Pydantic references.
- Added docstring and site checks and prepared tag-based PyPI Trusted Publishing.
- Included the offline tests, sanitized fixtures and their Markdown examples in
  the source distribution. Release checks run those tests against the built wheel.

## [0.1.4](https://github.com/MR-LORD-REX/skport-py/compare/v0.1.3...v0.1.4) · 2026-11-27

Added typed SKPORT social profiles. Use `skport_profile()` for community data
and `profile()` or `card()` for the Endfield game card. Code that used the
earlier raw community response can call `skport_profile(skport_id, raw=True)`.

## [0.1.3](https://github.com/MR-LORD-REX/skport-py/compare/v0.1.2...v0.1.3) · 2026-11-26

Expanded wiki discovery, article parsing, operator references and upgrade
guides. Added optional inventory enrichment and linked banner metadata.

## [0.1.2](https://github.com/MR-LORD-REX/skport-py/compare/v0.1.1...v0.1.2) · 2026-11-26

Added typed attendance, inventory, game reference and banner results.
Expanded pull history synchronization, calculations and export support.

## [0.1.1](https://github.com/MR-LORD-REX/skport-py/tree/v0.1.1) · 2026-11-25

The tagged package includes Endfield player verification, profile and build
models, owner reads, and static calculations from cached game data.
