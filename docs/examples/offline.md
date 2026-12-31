# Process a saved response offline

Try the same normalizer used by [`skport_profile()`][skport.games.endfield.client.EndfieldClient.skport_profile]
without opening a connection. This small example supplies the decoded data
object with the keys the [social parser][skport.games.endfield.clean.user.build_social_profile]
expects.

```python
from skport.games.endfield.clean.user import build_social_profile

data = {
    "user": {"basicUser": {"id": "100", "nickname": "Example"}},
    "userRts": {"fans": "12", "follow": 0},
}
profile = build_social_profile(data, expected_id="100")
assert profile.skport_username == "Example"
assert profile.counts.followers == 12
assert profile.counts.following == 0
assert profile.counts.likes_received is None

print(profile.model_dump_json(include={"skport_id", "skport_username", "counts"}))
```

```json
{"skport_id":"100","skport_username":"Example","counts":{"following":0,"followers":12,"likes_received":null}}
```

The input includes a literal zero for following and omits likes. The
[response model](../models/user.md) preserves the difference. Passing a
different `expected_id` raises [DecodeError][skport.errors.DecodeError].

## Try a captured loadout

From a checkout, the [sanitized character fixture](https://github.com/MR-LORD-REX/skport-py/tree/main/tests/fixtures/calculation)
includes a matching subset of Enka data. Run the reference calculation test
after installing the [development dependencies](../development/contributing.md).

```bash
python -m pytest tests/contract/test_captured_snapshots.py -k captured_character_calculates_reference_stats
```

This checks the [calculation pipeline](../guides/stat-calculation.md) against
eight manually derived values, including 6,040 HP and 3,977 attack.
