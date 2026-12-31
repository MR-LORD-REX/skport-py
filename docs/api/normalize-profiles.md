# Profile and report normalizers

These synchronous helpers convert decoded responses. Pass `data` from the
[raw API](raw.md), with the envelope already removed. They perform no
network requests. For normal use, [Endfield methods](../clients/endfield/index.md)
supply the selected role, roster and artwork preference.

The card builder consumes prepared character models. The activity and world
helpers can read a snapshot without loading assets. A contract or Monument
report can use a matched roster to fill missing team metadata.

::: skport.games.endfield.clean.user.build_social_profile

::: skport.games.endfield.clean.user.build_verified_user

::: skport.games.endfield.clean.profile.build_player_card

::: skport.games.endfield.clean.profile.build_medal

::: skport.games.endfield.clean.progress.build_live_status

::: skport.games.endfield.clean.world.build_regions

::: skport.games.endfield.clean.world.build_factory_state

::: skport.games.endfield.clean.endgame.build_monument_report

::: skport.games.endfield.clean.endgame.build_contract_report

::: skport.games.endfield.clean.attendance.attendance_status

::: skport.games.endfield.clean.attendance.check_in_result

::: skport.games.endfield.clean.inventory.inventory

::: skport.games.endfield.clean.inventory.inventory_wiki_ids

::: skport.games.endfield.clean.inventory.enrich_inventory
