# Endpoint paths

These constants are relative paths used by the [raw API](raw.md).
The account and game clients choose the corresponding host from
[Hosts][skport.config.Hosts]. A path alone does not specify authentication,
method or response shape. Use the typed or raw helpers for those details.

::: skport.api.endpoints
    options:
      show_attribute_values: true
      show_root_full_path: true

::: skport.games.endfield.endpoints
    options:
      show_attribute_values: true
      show_root_full_path: true
