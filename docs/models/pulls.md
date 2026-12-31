# Pull history

[`pulls()`][skport.games.endfield.client.EndfieldClient.pulls] returns a history with independent stream
checkpoints. It also accepts a previously saved history as `since`.
Use JSON to preserve those checkpoints and CSV for individual records.

```python
from skport.games.endfield.models import PullHistory

history.save("history.json")
previous = PullHistory.load("history.json")
print(previous.totals.character_draws)
```

Keep these files private. For time cutoffs, gaps and hard-pity coverage, see
[the sync guide](../guides/pull-history.md). `PullPage` represents a parsed
page inside the sync process. The [raw page iterator](../api/pulls.md)
yields decoded service pages.

::: skport.games.endfield.models.pulls.PullHistory

::: skport.games.endfield.models.pulls.PullStream

::: skport.games.endfield.models.pulls.PullCheckpoint

::: skport.games.endfield.models.pulls.PullPool

::: skport.games.endfield.models.pulls.PullPage

::: skport.games.endfield.models.pulls.PullRecord

::: skport.games.endfield.models.pulls.PullTotals

::: skport.games.endfield.models.pulls.BannerPity
