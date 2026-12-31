# Owner operations

Pass the owner's token on each call. If needed, specify a
[bound role](../../guides/owner-accounts.md#select-a-bound-role). The token
can be separate from the viewer pool. See [owner builds](builds.md) and
[owner activity](reports.md) for related operations.

```python
import os

owner = os.environ["SKPORT_OWNER_TOKEN"]
status = await client.endfield.attendance(owner, raw=False)
inventory = await client.endfield.inventory(owner, raw=False, enrich=True)
print(len(status.available_days), len(inventory.operators))
```

!!! warning "Only check_in submits a claim"
    `attendance()` reads state. `check_in()` attempts to claim the reward
    and changes the account when successful. Both methods and `inventory()`
    default to raw data. Specify `raw=False` for typed responses.
    After a timeout, [check the calendar](../../guides/owner-accounts.md#check-the-calendar-after-a-timeout)
    before considering another claim.

For records and continuation state, see [incremental pull history](../../guides/pull-history.md).

::: skport.games.endfield.client.EndfieldClient.owned_card

::: skport.games.endfield.client.EndfieldClient.attendance

::: skport.games.endfield.client.EndfieldClient.check_in

::: skport.games.endfield.client.EndfieldClient.inventory

::: skport.games.endfield.client.EndfieldClient.pulls
