# Configuration

The package root exports `ClientConfig` and its four setting enums.
The parsing helpers, mappings, host defaults and protocol values live in
`skport.config`. See the [configuration guide](../getting-started/configuration.md)
for examples and request defaults.

```python
from skport import ClientConfig, ImageSource, Language

config = ClientConfig(lang=Language.JA, icon_source=ImageSource.ENKA)
print(config.lang.value, config.region.value)
```

::: skport.config.ClientConfig

::: skport.config.Region

::: skport.config.Language

::: skport.config.ImageSource

::: skport.config.MissingAssetPolicy

::: skport.config.parse_language

::: skport.config.parse_region

::: skport.config.service_language

::: skport.config.Hosts

::: skport.config.Protocol

::: skport.config.LANGUAGE_ALIASES
    options:
      show_attribute_values: true

::: skport.config.SERVICE_LANGUAGES
    options:
      show_attribute_values: true
