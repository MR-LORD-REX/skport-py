# Save and resume pull history

The [owner account](../guides/owner-accounts.md) must match the SKPORT ID,
role UID and server in any previous save. Use a private file per role.
This example writes the full sync state as JSON and updates a CSV export.

```python
import asyncio
import os
from pathlib import Path

from skport import SkportClient
from skport.games.endfield.models import PullHistory


async def main() -> None:
    path = Path("local/pull-history.json")
    previous = PullHistory.load(path) if path.is_file() else None
    token = os.environ["SKPORT_OWNER_TOKEN"]
    async with SkportClient(tokens=[token]) as client:
        history = await client.endfield.pulls(token, since=previous)

    path.parent.mkdir(parents=True, exist_ok=True)
    history.save(path)
    history.to_csv(path.with_suffix(".csv"))
    print(len(history.records), history.totals.six_star_draws)
    for issue in history.issues:
        print(issue.code, issue.path)


if __name__ == "__main__":
    asyncio.run(main())
```

On subsequent runs, `since` merges records at each stream's sequence
checkpoint. A `pull_history_gap` issue means an old checkpoint fell outside
the available records. A CSV import rebuilds observed totals but omits sync
checkpoints. Keep the JSON file for future refreshes.

See [history models](../models/pulls.md) and
[time cutoffs and pity](../guides/pull-history.md).
