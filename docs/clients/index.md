# Game clients

A game client turns one game's service data into Python objects. The main
[SkportClient][skport.client.SkportClient] manages the underlying API and
creates each registered game client on first access.

## Available clients

| Game | Access | Start here |
| --- | --- | --- |
| Arknights: Endfield | `client.endfield` | [Endfield client](endfield/index.md) |

The global SKPORT deployment currently has one built-in game integration.
Within an open `SkportClient`, all three expressions below select the same
cached instance.

```python
from skport import Game

ef = client.endfield
assert client.game(Game.ENDFIELD) is ef
assert client.game("endfield") is ef
```

## Choose an interface

- Use the [Endfield client](endfield/index.md) to retrieve validated models
  for a profile, build, owner operation or wiki entry.
- Use [`client.endfield.raw`](../api/endfield.md) for decoded game responses
  and [`client.api`](../api/raw.md) for community and account reads.
- See the [registry](../api/client.md) for factory registration, name lookup
  and shutdown when integrating another game.

Calls to the network are asynchronous. For application startup and shutdown
patterns, see [initialization](../getting-started/initialization.md).
