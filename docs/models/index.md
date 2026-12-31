# Response models

Endfield's normalized responses are Pydantic 2 models. Import a model from
`skport.games.endfield.models` or use the defining module shown on its page.
[Role][skport.games.endfield.identity.Role] and [Target][skport.games.endfield.identity.Target]
are dataclasses and have their own [identity reference](../api/selection.md).

```python
from skport.games.endfield.models import CharacterBuild, PlayerCard, SocialProfile


def visible_names(card: PlayerCard) -> list[str]:
    return [character.name for character in card.characters]
```

## Read the field tables

- **Required** means a value must be supplied when constructing the model.
  A field with a default can be omitted. Only a type including `None` or
  an unrestricted type such as `Any` admits a null value.
- **New** marks a factory. For example, `list()` creates a fresh empty
  list per instance. An inherited field links to its declaring model.
- Bounds such as `≥ 0` apply to the stored value. A computed field appears
  in normal serialized output. An ordinary property is read on the Python
  object. Neither requires a constructor argument.
- **Used by** links a result back to client methods and containing records.
  Follow the highlighted type names to inspect nested fields.

See [working with responses](../guides/working-with-responses.md) for
serialization, missing values and extra metadata.

## Find a result

| Method or task | Response |
| --- | --- |
| `skport_profile`, `verify_skid`, `verify_token` | [Community and verification](user.md) |
| `profile`, `card`, `owned_card` | [Player cards](profile.md) |
| `characters`, `character`, `owned_characters`, `owned_character` | [Character builds](character.md), [weapons and gear](equipment.md), [skills](skills.md), [stats](stats.md) |
| `activity`, `owned_activity`, `factory` | [Resource meters, regions and crew](world.md) |
| `monument`, `contract` | [Stages, contracts and runs](endgame.md) |
| `attendance`, `check_in`, `inventory` with `raw=False` | [Attendance](attendance.md) and [inventory](inventory.md) |
| `pulls` | [History, checkpoints and pity](pulls.md) |
| `char_banners`, `weapon_banners`, `news`, `enums` | [Schedules, notices and labels](reference.md) |
| Wiki browsing and search | [Categories and summaries](wiki-catalog.md), [articles](wiki.md), [blocks](wiki-blocks.md) |
| Wiki operator data | [Published stats and skills](wiki-operator.md), [upgrade costs](wiki-upgrade.md) |

For fields reused across these results, see [base models and identities](common.md)
and [images, labels and items](images.md).
