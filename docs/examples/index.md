# Examples

Start with [offline processing](offline.md), [a public player lookup](profile.md)
or [incremental pull history](history.md). The repository also contains
standalone scripts in [`examples/`](https://github.com/MR-LORD-REX/skport-py/tree/main/examples).

## Run a script

From a checkout, [install the package](../getting-started/installation.md#install-from-a-checkout)
and supply [account settings](../getting-started/account-tokens.md) through
your environment. For example, the wiki script accepts an optional article
ID and language.

```bash
python examples/wiki.py --lang en
```

`SKPORT_TOKENS` holds a JSON **array** of viewer token strings. Scripts parse
it with `json.loads`. The quickstart's singular `SKPORT_TOKEN` holds one
plain token. `SKPORT_ID` selects the public profile. `SKPORT_OWNER_TOKEN` is
one account token passed explicitly to owner methods.

## Viewer scripts

All scripts in this table require `SKPORT_TOKENS`.

| Script | Additional inputs and behavior |
| --- | --- |
| [public_profile.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/public_profile.py) | `SKPORT_ID`, optional `ENDFIELD_UID`. Warms the API and prints visible character IDs and names. |
| [character_build.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/character_build.py) | `SKPORT_ID`, optional `ENDFIELD_UID` and `SKPORT_ASSETS_DIR`. Set `SKPORT_UPDATE_ASSETS=1` for an explicit refresh. Requires a visible character. |
| [reports.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/reports.py) | `SKPORT_ID`. Reads activity, Monument and Contingency Contract reports concurrently. |
| [wiki.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/wiki.py) | Optional `--item-id` and `--lang`. Defaults to the first listed operator in English. |
| [banners.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/banners.py) | Reads character and weapon schedules. |
| [game_reference.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/game_reference.py) | Lists profession labels and bulletin text. |

## Owner scripts

Each script here requires `SKPORT_OWNER_TOKEN`. Run with a role that has a
unique default or adapt the [role selection](../guides/owner-accounts.md#select-a-bound-role)
when needed.

| Script | Behavior |
| --- | --- |
| [owner_account.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/owner_account.py) | Also needs `SKPORT_TOKENS`. Reads raw attendance with a separate owner token. |
| [attendance.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/attendance.py) | Lists available rewards without claiming them. |
| [inventory.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/inventory.py) | Counts owned operators and weapons and totals known gear and tactical item quantities. |
| [pull_history.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/pull_history.py) | Updates JSON and CSV. `SKPORT_PULL_HISTORY` can override the default `local/pull-history.json`. |

!!! warning "The check-in example submits a claim"
    [check_in.py](https://github.com/MR-LORD-REX/skport-py/blob/main/examples/check_in.py)
    attempts to claim today's reward on the supplied account. Use
    `attendance.py` for a read-only request.
