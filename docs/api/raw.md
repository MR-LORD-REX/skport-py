# Raw SKPORT API

`skport.SkportAPI` shares a session, credential pool and response cache across
community, account and game endpoints. Its constructor and methods
`request`, `external_request`, `warm`, `refresh`, `with_language` and `close`
come from [RequestAPI][skport.api.base.RequestAPI]. The
[request pipeline](requests.md) documents each inherited method.

```python
from skport import SkportAPI

async with SkportAPI(tokens=tokens) as api:
    target = await api.resolve_target(skport_id)
    data = await api.endfield.detail(target, ttl=0)
    print(data["detail"]["base"]["name"])
```

Most raw reads return the decoded envelope's `data`, which can be a mapping,
a list or `None`. `resolve_target` returns a validated
[Target][skport.games.endfield.identity.Target] dataclass.
`skport.api.AccountRawAPI` is an alias of the same API class.

::: skport.api.raw.SkportAPI

::: skport.api.raw.AccountRawAPI
