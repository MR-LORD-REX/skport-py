# Pull records and pagination

Access the record helper via `client.endfield.raw.pulls`.
[`EndfieldClient.pulls()`][skport.games.endfield.client.EndfieldClient.pulls]
uses `history()` for a complete sync of the available window.
[Incremental sync](../guides/pull-history.md) reuses a saved history.

To read just the first raw page, break out of the asynchronous iterator.

```python
async for page in client.endfield.raw.pulls.iter_character_pages(token=owner_token):
    print(len(page.get("list", [])), page.get("hasMore"))
    break
```

The iterator follows sequential cursors. A missing or repeated continuation
raises [DecodeError][skport.errors.DecodeError].

::: skport.games.endfield.pulls.PullHistoryAPI
