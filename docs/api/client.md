# Client and registry

Use [SkportClient][skport.client.SkportClient] for most applications.
It registers [Endfield](../clients/endfield/index.md) by default. For a
complete setup, see [initialization](../getting-started/initialization.md).
The supporting registry and protocol are exported by `skport.games`.

```python
async with SkportClient(tokens=tokens) as client:
    print(client.registry.names)
    await client.warm()
    social = await client.endfield.skport_profile(skport_id)
    print(social.skport_username)
```

::: skport.client.SkportClient

::: skport.games.base.Game

::: skport.games.base.GameClient

::: skport.games.registry.GameFactory
    options:
      show_attribute_values: true

::: skport.games.registry.GameRegistry
