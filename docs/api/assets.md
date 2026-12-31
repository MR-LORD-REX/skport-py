# Asset management

The shared [AssetManager][skport.assets.store.AssetManager] loads one validated
Enka snapshot at a time. [`client.update_assets()`][skport.client.SkportClient.update_assets]
returns an update report. [Assets and images](../guides/assets-and-images.md)
describes offline behavior and update timing.

```python
snapshot = await client.assets.ensure()
print(snapshot.revision, len(snapshot.table("avatars")))
```

The manager, image helpers and snapshots are exported by `skport.assets`.
Source fetches and manifest checks are available in `skport.assets.source`
and `skport.assets.manifest` for callers managing tables themselves.

::: skport.assets.store.AssetManager

::: skport.assets.store.default_asset_path

::: skport.assets.manifest.AssetSnapshot

::: skport.assets.manifest.AssetUpdate

::: skport.assets.images.enka_image

::: skport.assets.images.enka_item_image

::: skport.assets.source.EnkaSource

::: skport.assets.source.SourceSnapshot

::: skport.assets.source.file_hashes

::: skport.assets.manifest.utc_timestamp

::: skport.assets.manifest.parse_json

::: skport.assets.manifest.validate_tables

::: skport.assets.manifest.git_blob_sha

::: skport.assets.images.ENKA_IMAGE_BASE
    options:
      show_attribute_values: true

::: skport.assets.source.OFFICIAL_RAW_BASE
    options:
      show_attribute_values: true

::: skport.assets.source.OFFICIAL_API_BASE
    options:
      show_attribute_values: true

::: skport.assets.manifest.STORE_TABLES
    options:
      show_attribute_values: true

::: skport.assets.manifest.COMMIT_PATTERN
    options:
      show_attribute_values: true

::: skport.assets.manifest.MAX_ASSET_BYTES
    options:
      show_attribute_values: true
