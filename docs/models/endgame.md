# Monument and contracts

[`monument()`][skport.games.endfield.client.EndfieldClient.monument] groups stages into events.
[`contract()`][skport.games.endfield.client.EndfieldClient.contract] normalizes the service's `crisisContract` data
for Contingency Contract. Both reports reuse run and team records.

A stage can carry a clear flag without a detailed best run. Check the
corresponding `normal` or `hard` record before reading its team. Run times
are in seconds.

::: skport.games.endfield.models.endgame.MonumentState

::: skport.games.endfield.models.endgame.MonumentEvent

::: skport.games.endfield.models.endgame.EventStage

::: skport.games.endfield.models.endgame.ContractState

::: skport.games.endfield.models.endgame.CrisisContract

::: skport.games.endfield.models.endgame.ContractModifier

::: skport.games.endfield.models.endgame.StageRun

::: skport.games.endfield.models.endgame.TeamMember

::: skport.games.endfield.models.endgame.EnemySummary
