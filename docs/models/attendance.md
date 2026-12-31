# Attendance and rewards

Pass `raw=False` to [`attendance()`][skport.games.endfield.client.EndfieldClient.attendance] or
[`check_in()`][skport.games.endfield.client.EndfieldClient.check_in] to receive these models. Reading the calendar
leaves the account unchanged. Check-in submits a claim.

```python
for day in status.available_days:
    reward = status.rewards_by_id.get(day.award_id)
    if reward is not None:
        print(reward.name, reward.count)
```

Reward references preserve their original order. A reference can remain
unresolved if a corresponding resource entry is missing.

::: skport.games.endfield.models.attendance.AttendanceStatus

::: skport.games.endfield.models.attendance.AttendanceDay

::: skport.games.endfield.models.attendance.AttendanceReward

::: skport.games.endfield.models.attendance.CheckInResult

::: skport.games.endfield.models.attendance.AttendanceAwardRef
