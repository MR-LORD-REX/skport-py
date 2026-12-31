"""Endfield role identities and unambiguous public target selection."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from skport.errors import ConfigError, DecodeError, TargetNotFound


@dataclass(frozen=True, slots=True)
class Role:
    """An immutable Endfield role from an account's game bindings.

    Use `Role(role_id, server_id)` as an owner selector. Owner methods check
    that pair against the supplied token's bindings and use the matched role.
    [parse_roles][skport.games.endfield.identity.parse_roles] fills in any
    additional metadata available in the binding response.

    Attributes:
        role_id: Required game UID, converted to a trimmed string.
        server_id: Required server identifier, converted to a trimmed string.
        nickname: In-game name, empty if absent.
        level: Reported role level, defaulting to zero.
        is_default: Whether this role is the default within its account.
        is_banned: Ban flag reported by the service. Selection retains
            flagged roles.
        server_type: Service's server type, empty if absent.
        server_name: Server display name, empty if absent.
        account_uid: UID of the binding containing this role, empty if absent.
        is_default_binding: Whether the account is selected for Endfield.
            `None` means the response supplied no account selection flag.

    Raises:
        ConfigError: Either required identifier is null, boolean or blank.
    """

    role_id: str
    server_id: str
    nickname: str = ""
    level: int = 0
    is_default: bool = False
    is_banned: bool = False
    server_type: str = ""
    server_name: str = ""
    account_uid: str = ""
    is_default_binding: bool | None = None

    def __post_init__(self) -> None:
        """Validate and normalize the role and server IDs before using this frozen record."""
        object.__setattr__(self, "role_id", _identifier(self.role_id, "role_id"))
        object.__setattr__(self, "server_id", _identifier(self.server_id, "server_id"))

    @property
    def game_role(self) -> str:
        """Format this role for owner requests.

        Returns:
            The computed header string `3_<roleId>_<serverId>`.
        """
        return f"3_{self.role_id}_{self.server_id}"


@dataclass(frozen=True, slots=True)
class Target:
    """Immutable identifiers for one player's Endfield card.

    [resolve][skport.games.endfield.client.EndfieldClient.resolve] checks
    public bindings and returns a target ready for raw card requests.
    Direct construction only normalizes the three identifiers to trimmed
    strings. It performs no network lookup.

    Attributes:
        user_id: SKPORT community ID.
        role_id: Endfield game UID associated with the community account.
        server_id: Server identifier for that game UID.

    Raises:
        ConfigError: Any identifier is null, boolean or blank.
    """

    user_id: str
    role_id: str
    server_id: str

    def __post_init__(self) -> None:
        """Normalize the three IDs and reject null, boolean or blank values."""
        for field_name in ("user_id", "role_id", "server_id"):
            object.__setattr__(self, field_name, _identifier(getattr(self, field_name), field_name))

    def query(self) -> dict[str, str]:
        """Build query parameters for public card and report requests.

        Returns:
            A new dictionary mapping `roleId`, `serverId` and `userId` to
            their normalized string values.

        Examples:
            >>> from skport import Target
            >>> Target("123", "456", "2").query()
            {'roleId': '456', 'serverId': '2', 'userId': '123'}
        """
        return {"roleId": self.role_id, "serverId": self.server_id, "userId": self.user_id}


def _identifier(value: Any, field_name: str) -> str:
    """Normalize a required identity without accepting missing or boolean values."""
    if value is None or isinstance(value, bool) or not str(value).strip():
        raise ConfigError(f"{field_name} must be a nonempty identifier")
    return str(value).strip()


def parse_roles(data: Mapping[str, Any]) -> tuple[Role, ...]:
    """Extract Endfield roles across all non-deleted account bindings.

    The app's `defaultUid` takes precedence over each binding's `isDefault`.
    Within a binding, a complete `defaultRole` pair takes precedence over
    individual role flags. Entries without a truthy role ID or with a missing
    server ID are skipped.

    Args:
        data: Decoded `data` object returned by
            [binding][skport.api.raw.SkportAPI.binding].

    Returns:
        A tuple of [Role][skport.games.endfield.identity.Role] objects in
        encounter order, possibly empty. For duplicate role, server and
        account triples the last record supplies the values.

    Raises:
        DecodeError: The response or a binding, default role, app or role
            entry has an unexpected object shape.
        ConfigError: A retained role has an invalid role or server identifier.
        ValueError: A level string cannot be converted to an integer.
    """
    if not isinstance(data, Mapping):
        raise DecodeError("game binding data must be an object")
    result: dict[tuple[str, str, str], Role] = {}
    for app in data.get("list") or []:
        if not isinstance(app, Mapping):
            raise DecodeError("game binding app entries must be objects")
        if app.get("appCode") != "endfield":
            continue
        for binding in app.get("bindingList") or []:
            if not isinstance(binding, Mapping):
                raise DecodeError("game binding entries must be objects")
            if binding.get("isDelete"):
                continue
            default = binding.get("defaultRole") or {}
            if not isinstance(default, Mapping):
                raise DecodeError("default game role must be an object")
            default_uid = app.get("defaultUid")
            default_binding: bool | None
            if default_uid is not None and str(default_uid).strip():
                default_binding = str(binding.get("uid")) == str(default_uid)
            else:
                default_binding = bool(binding["isDefault"]) if "isDefault" in binding else None
            for item in binding.get("roles") or []:
                if not isinstance(item, Mapping):
                    raise DecodeError("game role entries must be objects")
                if not item.get("roleId") or item.get("serverId") is None:
                    continue
                role = Role(
                    role_id=item["roleId"],
                    server_id=item["serverId"],
                    nickname=str(item.get("nickname") or ""),
                    level=int(item.get("level") or 0),
                    is_default=(
                        str(default.get("roleId")) == str(item["roleId"])
                        and str(default.get("serverId")) == str(item["serverId"])
                    )
                    if default.get("roleId") is not None and default.get("serverId") is not None
                    else bool(item.get("isDefault")),
                    is_banned=bool(item.get("isBanned")),
                    server_type=str(item.get("serverType") or ""),
                    server_name=str(item.get("serverName") or ""),
                    account_uid=str(binding.get("uid") or ""),
                    is_default_binding=default_binding,
                )
                result[(role.role_id, role.server_id, role.account_uid)] = role
    return tuple(result.values())


def select_role(
    roles: tuple[Role, ...],
    *,
    role_id: str | int | None = None,
    server_id: str | int | None = None,
) -> Role:
    """Select one role using exact filters or the account defaults.

    A single match always wins. Without filters, multiple matches are
    narrowed to the selected account and then its default role. A unique
    role default across accounts is accepted when all account selection
    flags are absent. Explicit filters must identify a unique match on
    their own.

    Args:
        roles: Candidate roles, usually from `parse_roles()`.
        role_id: Optional game UID matched by its string representation.
        server_id: Optional server ID matched by its string representation.

    Returns:
        The matching [Role][skport.games.endfield.identity.Role] from `roles`.

    Raises:
        TargetNotFound: No role matches, or the selection remains ambiguous.

    Examples:
        >>> from skport import Role
        >>> from skport.games.endfield.identity import select_role
        >>> roles = (Role("456", "2", is_default=True), Role("789", "3"))
        >>> select_role(roles).role_id
        '456'
        >>> select_role(roles, server_id=3).game_role
        '3_789_3'
    """
    candidates = [
        role
        for role in roles
        if (role_id is None or role.role_id == str(role_id))
        and (server_id is None or role.server_id == str(server_id))
    ]
    if not candidates:
        raise TargetNotFound("no visible Endfield role matches the supplied identifiers")
    if len(candidates) == 1:
        return candidates[0]
    if role_id is None and server_id is None:
        preferred = [role for role in candidates if role.is_default_binding is True]
        if len(preferred) == 1:
            return preferred[0]
        if len({role.account_uid for role in preferred}) > 1:
            raise TargetNotFound("multiple default Endfield accounts; provide both role_id and server_id")
        if not preferred and all(role.is_default_binding is None for role in candidates):
            preferred = candidates
        defaults = [role for role in preferred if role.is_default]
        if len(defaults) == 1:
            return defaults[0]
    raise TargetNotFound("multiple Endfield roles match; provide both role_id and server_id")
