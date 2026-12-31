# Raw Endfield endpoints

The same endpoint group is available as `api.endfield` on
[SkportAPI][skport.api.raw.SkportAPI] and `client.endfield.raw` on
[SkportClient][skport.client.SkportClient]. These methods return decoded data
unless they explicitly construct another type, such as `role_for()`.

```python
target = await client.endfield.resolve(skport_id)
data = await client.endfield.raw.detail(target, lang="en", ttl=0)
print(data["detail"]["base"]["name"])
```

Public reads use [Target][skport.games.endfield.identity.Target].
Owner calls validate a [Role][skport.games.endfield.identity.Role] for the
supplied account. For the nested `pulls` helper, see [pull records](pulls.md).
The [typed client](../clients/endfield/index.md) handles model construction.

::: skport.games.endfield.api.EndfieldRawAPI
