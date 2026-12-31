"""SKPORT account and community endpoint paths."""

from typing import Final

CARDS: Final = "/api/v1/game/cards"
"""Visible game cards for a public SKPORT user or the selected owner."""

BINDING: Final = "/api/v1/game/player/binding"
"""Game account bindings and role selections used for identity resolution."""

PROFILE: Final = "/api/v2/user"
"""Community profile endpoint used by public and owner identity checks."""

WEB_PROFILE: Final = "/web/v2/user"
"""Web variant of the community profile endpoint."""

USER_ITEMS: Final = "/api/v1/user/items"
"""Paginated community items for a specified user."""

ACCOUNT_BASIC: Final = "/user/info/v1/basic"
"""Gryphline account information for the selected owner."""

THIRD_PARTY: Final = "/user/info/v1/third_party"
"""Third-party account links for the selected owner."""

GRANT: Final = "/user/oauth2/v2/grant"
"""Gryphline application grant endpoint."""

CREDENTIAL: Final = "/web/v1/user/auth/generate_cred_by_code"
"""SKPORT credential exchange endpoint."""

REFRESH: Final = "/web/v1/auth/refresh"
"""SKPORT signing-key renewal endpoint."""
