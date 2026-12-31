# Working with responses

Choose a typed model when you want validated fields, computed values and
consistent names. Use the raw response when inspecting a service field that
the normalizer does not expose.

## Choose the return type

| Method | Default | To switch |
| --- | --- | --- |
| `profile`, `card`, `skport_profile`, character and owner build methods | Model or list of models | `raw=True` |
| `attendance`, `check_in`, `inventory` | Decoded service data | `raw=False` |
| `verify_skid`, `verify_token`, reports, `pulls`, wiki and game reference methods | Model or list of models | Use the corresponding [raw helpers](../api/endfield.md) where available |
| `resolve` | [Target][skport.games.endfield.identity.Target] dataclass | Use [`api.binding()`][skport.api.raw.SkportAPI.binding] for the source bindings |

For an existing client, these calls read the same kind of Endfield card.

```python
card = await client.endfield.profile(skport_id)
print(card.player.name, card.counts.characters)

raw = await client.endfield.profile(skport_id, raw=True)
match raw:
    case {"detail": {"base": {"name": str(name)}}}:
        print(name)
    case _:
        print("The response did not include a player name.")
```

With `raw=True`, `profile`, `card`, `owned_card`, `skport_profile`,
`attendance`, `check_in` and `inventory` pass through the envelope's decoded
`data` value. The annotations describe the expected dictionary. An explicit
JSON `null` becomes `None`, and other unexpected shapes pass through too.
A missing `data` key in a successful envelope raises
[DecodeError][skport.errors.DecodeError].

Character methods still select individual records in raw mode. Their results
can therefore differ from the full endpoint response. Raw access follows the
same credential and privacy checks as typed reads.

## Serialize a model

Use `model_dump()` for Python values, `model_dump(mode="json")` for
JSON-compatible containers, or `model_dump_json()` for text. For example,
a resource meter can report an amount above its cap.

```python
from skport.games.endfield.models import ResourceMeter

meter = ResourceMeter(key="sanity", current=105, maximum=100)
print(meter.model_dump_json(include={"key", "current", "maximum", "ratio", "complete"}))
```

```json
{"key":"sanity","current":105.0,"maximum":100.0,"ratio":1.05,"complete":true}
```

`ratio` and `complete` are computed from the stored counts. Other helpers,
such as `StatBlock.attack`, are ordinary properties and do not appear in
a dump. JSON object keys are strings, including the numeric property IDs
in [StatBlock][skport.games.endfield.models.stats.StatBlock].

[OutputModel][skport.games.endfield.models.base.OutputModel] allows additional
keys and validates assignments to declared fields. Each parser chooses which
parts of a service response to retain. Extra keys passed to a model can
survive serialization. Export only fields your application needs, and treat
owner reports and history files as private.

## Reload a model from JSON

When saving a model for later validation, use `round_trip=True` to omit
computed fields. Otherwise, a value such as `ratio` can be read back as an
extra key and become stale when you update the meter.

```python
saved = meter.model_dump_json(round_trip=True)
restored = ResourceMeter.model_validate_json(saved)
restored.current = 25
assert restored.ratio == 0.25
assert not restored.complete
```

For incremental pull history, use the versioned
[`PullHistory.save()` and `PullHistory.load()` format](../examples/history.md)
to retain the player's identity and stream checkpoints.

## Missing and zero

An optional section may be `None`. A declared default can also make
an omitted field look like an observed zero. For regional progress and
settlement meters the parser preserves this distinction.

```python
from skport.games.endfield.models import ResourceMeter

unknown = ResourceMeter(current=4)
observed = ResourceMeter(current=4, maximum=0)
assert unknown.maximum == observed.maximum == 0
assert "maximum" not in unknown.model_fields_set
assert "maximum" in observed.model_fields_set
```

`model_fields_set` describes what was assigned to the model. Some parsers
explicitly supply a fallback. For example, a present activity section uses
zero for a missing numeric meter value. Inspect the raw response when exact
source presence matters.

## Check diagnostics

For a [CharacterBuild][skport.games.endfield.models.character.CharacterBuild],
`stats=None` can mean the calculation was disabled or unavailable. Use
`calculation_state` to distinguish the two. For inventory or wiki results,
an optional metadata lookup can fail while the main result remains usable.

```python
for build in card.characters:
    if build.stats is not None:
        print(build.name, build.stats.attack)
    for issue in build.issues:
        print(issue.code, issue.path, issue.message)
```

See [model fields](../models/index.md) for nested records and
[errors and retries](errors-and-retries.md) for failures that raise exceptions.
