"""Endfield endpoint paths used by the raw client and pull history service.

The game host serves card, wiki, attendance and inventory requests. The
binding, webview and news hosts serve record authorization, pull pages and
bulletins respectively. Client configuration supplies each host.
"""

from typing import Final

DETAIL: Final = "/api/v1/game/endfield/card/detail"
"""Player card snapshot for public targets or authenticated owners."""

CHARACTER: Final = "/api/v1/game/endfield/card/char"
"""Individual character detail for a player role."""

CONTRACT: Final = "/api/v1/game/endfield/card/crisis-contract"
"""Public Contingency Contract progress and run records."""

MONUMENT: Final = "/api/v1/game/endfield/card/indie-hard"
"""Public Monument stages and clear records."""

ENUMS: Final = "/web/v1/game/endfield/enums"
"""Localized labels and icons grouped by game enumeration."""

WIKI_CATALOG: Final = "/web/v1/wiki/item/catalog"
"""Wiki category tree or catalog listings, depending on category filters."""

WIKI_INFO: Final = "/web/v1/wiki/item/info"
"""Single wiki article and its structured document."""

WIKI_ITEMS: Final = "/web/v1/wiki/item/list"
"""Batch of wiki article summaries keyed by article ID."""

WIKI_SEARCH: Final = "/web/v1/wiki/item/search"
"""Localized wiki keyword matches."""

CHAR_BANNERS: Final = "/web/v1/wiki/char-pool"
"""Published character banners and regional schedules."""

WEAPON_BANNERS: Final = "/web/v1/wiki/weapon-pool"
"""Published weapon banners and regional schedules."""

ATTENDANCE: Final = "/web/v1/game/endfield/attendance"
"""Owner attendance calendar on GET and daily reward claim on POST."""

INVENTORY: Final = "/web/v1/game/endfield/team/user-game-data"
"""Operator and item inventory for an authenticated owner role."""

PULL_BINDING: Final = "/account/binding/v1/binding_list"
"""Account bindings used to identify the selected pull-history owner."""

PULL_TOKEN: Final = "/account/binding/v1/u8_token_by_uid"
"""Record authorization for the selected account binding."""

CHAR_PULLS: Final = "/api/record/char"
"""Paginated character pulls for a pool type."""

WEAPON_POOLS: Final = "/api/record/weapon/pool"
"""Weapon pools available in the owner's record history."""

WEAPON_PULLS: Final = "/api/record/weapon"
"""Paginated weapon pulls for a specific pool ID."""

NEWS: Final = "/bulletin/v2/aggregate"
"""Official game bulletin for the requested service language."""

OWNER_PATHS: Final = frozenset({ATTENDANCE, INVENTORY})
"""Paths on which the shared request layer always requires an owner token."""
