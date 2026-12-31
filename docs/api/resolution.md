# Asset resolution

[Character builds](../guides/character-builds.md) match source records
to Enka tables before [calculation](calculation.md). The public
`skport.games.endfield.resolve` package exports `resolve_character` and
`canonical_modifier_slots`. The focused modules also expose the following
matching helpers and lookup tables.

An ambiguous match raises [MappingError][skport.errors.MappingError] unless
the resolver can establish equivalent calculation data for the candidates.

::: skport.games.endfield.resolve.resolver.resolve_character

::: skport.games.endfield.resolve.gear.resolve_equipment

::: skport.games.endfield.resolve.gear.canonical_modifier_slots

::: skport.games.endfield.resolve.gear.property_group

::: skport.games.endfield.resolve.gear.rarity

::: skport.games.endfield.resolve.weapon.ordered_weapon_skills

::: skport.games.endfield.resolve.weapon.observed_skill_level

::: skport.games.endfield.resolve.indexes.name_key

::: skport.games.endfield.resolve.indexes.name_index

::: skport.games.endfield.resolve.indexes.choose

::: skport.games.endfield.resolve.resolver.WEAPON_TYPES
    options:
      show_attribute_values: true

::: skport.games.endfield.resolve.gear.SLOTS
    options:
      show_attribute_values: true

::: skport.games.endfield.resolve.gear.PROPERTY_IDS
    options:
      show_attribute_values: true
