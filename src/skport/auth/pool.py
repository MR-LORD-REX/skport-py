"""Per-account authentication, concurrent request limits and public account selection."""

from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from skport.auth.credential import Credential
from skport.auth.flow import AuthFlow
from skport.auth.store import CredentialStore
from skport.config import ClientConfig
from skport.errors import AuthError, ConfigError, PoolExhausted, SkportError
from skport.logging import fingerprint, get_logger

_log = get_logger("pool")


@dataclass(slots=True)
class PoolUnit:
    """Track login state, concurrency and cooldowns for one account.

    [TokenPool][skport.auth.pool.TokenPool] creates one unit per distinct
    token. Use its lease context to access the unit for a request.

    Attributes:
        token: Sensitive account token, omitted from the representation.
        concurrency: Number of simultaneous leases allowed, initially one.
        credential: Current [Credential][skport.auth.credential.Credential],
            or `None` before login or after pool shutdown.
        gate: Semaphore initialized from `concurrency` when the unit is created.
        auth_lock: Lock serializing credential creation and renewal.
        failures: Count of cooldowns recorded since the last reset.
        cooldown_until: Monotonic deadline in seconds, initially zero.
        last_used: Monotonic timestamp in seconds recorded after account use,
            initially zero. Used to calculate the pacing delay.
        last_error: Class name of a recorded preparation error, or `None`
            if no such failure is retained.

    Raises:
        ValueError: A negative concurrency cannot initialize a semaphore.
    """

    token: str = field(repr=False)
    concurrency: int = 1
    credential: Credential | None = field(default=None, repr=False)
    gate: asyncio.Semaphore = field(init=False, repr=False)
    auth_lock: asyncio.Lock = field(init=False, repr=False)
    failures: int = 0
    cooldown_until: float = 0.0
    last_used: float = 0.0
    last_error: str | None = None

    def __post_init__(self) -> None:
        """Create the per-account lease semaphore and credential lock."""
        self.gate = asyncio.Semaphore(self.concurrency)
        self.auth_lock = asyncio.Lock()

    @property
    def fingerprint(self) -> str:
        """Identify this account without exposing the token in diagnostics.

        Returns:
            A 16-character hexadecimal string computed from the current
            token. The pool accepts it in a public lease's exclusion set.
        """
        return fingerprint(self.token)

    @property
    def ready(self) -> bool:
        """Check the cooldown clock for this account.

        Returns:
            `True` if the deadline has passed, even if login is still
            required or all the unit's lease slots are occupied.
        """
        return time.monotonic() >= self.cooldown_until

    def cooldown(self, seconds: float) -> None:
        """Record a failure and defer new leases for this account.

        Args:
            seconds: Delay from now until the unit becomes eligible again.
                Negative values are clamped to zero. Each call increments
                `failures` and replaces the previous deadline.
        """
        self.failures += 1
        self.cooldown_until = time.monotonic() + max(0.0, seconds)


class TokenPool:
    """Reuse credentials and bound concurrent requests for each account.

    Public leases rotate through eligible accounts, preferring free slots.
    An explicit owner token always selects that same account. New owner
    accounts are retained separately and stay out of public rotation.
    Await `close()` after the last lease when managing a pool directly.

    Attributes:
        config (ClientConfig): Account concurrency, pacing, cooldown and renewal settings.
        flow (AuthFlow): Shared service for logins and renewals.
        store (CredentialStore | None): Optional persistence across runs,
            or `None` for in-memory state.
        units (list[PoolUnit]): Public accounts in first occurrence order.
            Inspect this list without changing its members.
    """

    def __init__(
        self,
        tokens: list[str],
        config: ClientConfig,
        flow: AuthFlow,
        store: CredentialStore | None = None,
    ) -> None:
        """Prepare the public rotation without starting network requests.

        Args:
            tokens: Nonempty list of public viewer account tokens. Tokens are
                trimmed and deduplicated while preserving their initial order.
            config: Validated account and optional persistence settings.
            flow: Authentication service. Its transport remains caller-owned.
            store: Optional credential store overriding `config.login_store`.
                If only a directory is configured the pool creates its own
                store using the deployment name as its namespace.

        Raises:
            ConfigError: The list is empty or a token is blank or invalid.
        """
        normalized = list(dict.fromkeys(self._token(token) for token in tokens))
        if not normalized:
            raise ConfigError("at least one public account token is required")
        self.config = config
        self.flow = flow
        self.store = store
        if self.store is None and config.login_store is not None:
            self.store = CredentialStore(config.login_store, namespace=config.region.value)
        self.units = [PoolUnit(token, config.per_token_concurrency) for token in normalized]
        self._by_token = {unit.token: unit for unit in self.units}
        self._order = deque(self.units)
        self._index_lock = asyncio.Lock()
        self._close_lock = asyncio.Lock()
        self._closing = self._closed = False

    @staticmethod
    def _token(token: str) -> str:
        if not isinstance(token, str) or not token.strip():
            raise ConfigError("account tokens must be nonempty strings")
        return token.strip()

    def _assert_open(self) -> None:
        if self._closing or self._closed:
            raise ConfigError("token pool is closed")

    def __len__(self) -> int:
        """Count the distinct accounts in public rotation."""
        return len(self.units)

    @property
    def warm(self) -> bool:
        """Check the readiness of the entire public rotation without I/O.

        Returns:
            `True` if there is at least one public unit and every public
            unit has a credential and is outside cooldown. A successful
            `warm_all()` can leave this false when only some accounts warmed.
        """
        return bool(self.units) and all(unit.credential is not None and unit.ready for unit in self.units)

    def unit_for(self, token: str) -> PoolUnit:
        """Find or create the unit for an explicit account without logging in.

        Args:
            token: Nonblank owner account token. Surrounding whitespace is stripped.

        Returns:
            The existing [PoolUnit][skport.auth.pool.PoolUnit] for that
            token or a retained owner-only unit. A public token reuses its
            public unit and concurrency limit.

        Raises:
            ConfigError: The pool is closing or closed, or the token is invalid.
        """
        self._assert_open()
        normalized = self._token(token)
        if normalized not in self._by_token:
            self._by_token[normalized] = PoolUnit(normalized, self.config.per_token_concurrency)
        return self._by_token[normalized]

    async def warm_all(self) -> list[PoolUnit]:
        """Prepare all public accounts concurrently under their lease limits.

        Credentials are loaded or obtained as needed and renewed when due.
        Individual SDK errors are logged by type and account fingerprint.

        Returns:
            A nonempty list of successfully prepared
            [PoolUnit][skport.auth.pool.PoolUnit] objects in public list order.

        Raises:
            ConfigError: The pool is closing or closed when warming starts.
            PoolExhausted: Every public unit failed or was cooling down.
        """
        self._assert_open()
        units = tuple(self.units)
        results = await asyncio.gather(*(self._warm_one(unit) for unit in units), return_exceptions=True)
        healthy: list[PoolUnit] = []
        for unit, result in zip(units, results, strict=True):
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, SkportError):
                _log.warning("account %s could not warm: %s", unit.fingerprint, type(result).__name__)
            elif isinstance(result, BaseException):
                raise result
            else:
                healthy.append(unit)
        if not healthy:
            raise self._exhausted()
        return healthy

    async def _warm_one(self, unit: PoolUnit) -> None:
        async with unit.gate:
            self._assert_open()
            if not unit.ready:
                raise self._exhausted()
            try:
                await self._ready(unit)
            except SkportError as exc:
                self._failed(unit, exc)
                raise
            finally:
                unit.last_used = time.monotonic()

    async def credential_for(self, token: str) -> Credential:
        """Prepare an owner credential and release the lease before returning.

        Args:
            token: Owner account token. The account need not belong to the
                public rotation.

        Returns:
            The unit's shared [Credential][skport.auth.credential.Credential].
            It can change during subsequent renewals or shutdown. Use
            `lease()` to hold an account slot throughout an operation.

        Raises:
            ConfigError: The token is invalid, the pool is closed or saving failed.
            PoolExhausted: The selected account is cooling down.
            AuthError: The account login was rejected.
            SkportError: Another authentication or transport error occurred.
        """
        async with self.lease(token=token) as unit:
            assert unit.credential is not None
            return unit.credential

    async def _prepare(self, unit: PoolUnit) -> Credential:
        if unit.credential is not None:
            return unit.credential
        async with unit.auth_lock:
            if unit.credential is None:
                self._check_available(unit)
                stored = self.store.load(unit.token) if self.store else None
                unit.credential = stored or await self.flow.authenticate(unit.token)
                if stored is None:
                    self._save(unit)
                unit.failures = 0
                unit.cooldown_until = 0.0
                unit.last_error = None
            return unit.credential

    def _save(self, unit: PoolUnit) -> None:
        if self.store is not None and unit.credential is not None:
            self.store.save(unit.credential)

    @staticmethod
    def _check_available(unit: PoolUnit) -> None:
        if not unit.ready:
            raise PoolExhausted(
                "selected account is cooling down",
                retry_after=max(0.0, unit.cooldown_until - time.monotonic()),
                context={"account": unit.fingerprint},
            )

    def _failed(self, unit: PoolUnit, error: SkportError) -> None:
        if unit.ready:
            unit.last_error = type(error).__name__
            unit.cooldown(self.config.cooldown)
        unit.last_used = time.monotonic()

    async def _ready(self, unit: PoolUnit) -> None:
        self._assert_open()
        self._check_available(unit)
        remaining = self.config.min_interval - (time.monotonic() - unit.last_used)
        if remaining > 0:
            await asyncio.sleep(remaining)
        credential = await self._prepare(unit)
        if credential.refresh_due(self.config.refresh_interval):
            await self.renew(unit, credential.generation)

    async def renew(self, unit: PoolUnit, generation: int) -> Credential:
        """Renew a leased unit once for the observed credential generation.

        Renewal runs under the account's authentication lock. A changed
        generation means another caller already renewed this account. An
        explicit refresh rejection triggers a full login for the same account
        and clears the old secret fields on replacement.

        Args:
            unit: Account unit whose lease the caller holds.
            generation: Credential generation observed before requesting renewal.

        Returns:
            The current [Credential][skport.auth.credential.Credential],
            which can be a replacement object after a new login.

        Raises:
            AuthError: No credential exists or a new login was rejected.
            ConfigError: The transport is closed or persistence failed.
            NetworkError: The exchange failed to complete.
            DecodeError: The service returned malformed credential data.
            APIError: An endpoint reported a rate limit or other HTTP failure.
        """
        async with unit.auth_lock:
            credential = unit.credential
            if credential is None:
                raise AuthError("account has no credential to renew")
            if credential.generation != generation:
                return credential
            try:
                await self.flow.refresh(credential)
            except AuthError:
                replacement = await self.flow.authenticate(unit.token)
                replacement.generation = credential.generation + 1
                credential.clear()
                unit.credential = replacement
            self._save(unit)
            unit.failures = 0
            unit.cooldown_until = 0.0
            unit.last_error = None
            assert unit.credential is not None
            return unit.credential

    @asynccontextmanager
    async def lease(
        self,
        *,
        token: str | None = None,
        exclude: set[str] | None = None,
    ) -> AsyncIterator[PoolUnit]:
        """Reserve one account slot for the duration of an `async with` block.

        On entry the pool applies pacing, loads or obtains a credential and
        renews it if needed. Public selection skips failed preparations.
        Explicit account failures propagate without trying a different account.
        The slot is released on exit, including cancellation.

        Args:
            token: Optional owner token. If omitted, choose from public accounts.
            exclude: Optional set of account fingerprints or token strings
                to skip during public selection. Prefer fingerprints. An
                explicit owner selection ignores this set.

        Yields:
            The selected [PoolUnit][skport.auth.pool.PoolUnit] with its
            credential prepared and one lease slot held.

        Raises:
            ConfigError: The pool is closed, the explicit token is invalid,
                or the selected owner's credentials cannot be saved.
            PoolExhausted: No public account can be prepared or the explicitly
                selected account is cooling down.
            AuthError: The selected owner's account login failed.
            SkportError: Another SDK error occurred while preparing the owner.
        """
        self._assert_open()
        if token is not None:
            unit = self.unit_for(token)
            async with unit.gate:
                try:
                    try:
                        await self._ready(unit)
                    except SkportError as exc:
                        self._failed(unit, exc)
                        raise
                    yield unit
                finally:
                    unit.last_used = time.monotonic()
            return
        excluded = set(exclude or ())
        while True:
            unit = await self._pick(excluded)
            async with unit.gate:
                self._assert_open()
                if not unit.ready:
                    excluded.add(unit.fingerprint)
                    continue
                try:
                    await self._ready(unit)
                except SkportError as exc:
                    self._failed(unit, exc)
                    excluded.add(unit.fingerprint)
                    continue
                failures = unit.failures
                try:
                    yield unit
                    if unit.failures == failures:
                        unit.failures = 0
                        unit.cooldown_until = 0.0
                        unit.last_error = None
                finally:
                    unit.last_used = time.monotonic()
                return

    async def _pick(self, excluded: set[str]) -> PoolUnit:
        async with self._index_lock:
            self._assert_open()
            candidates = [
                (index, unit)
                for index, unit in enumerate(self._order)
                if unit.ready and unit.fingerprint not in excluded and unit.token not in excluded
            ]
            if not candidates:
                raise self._exhausted()
            available = [(index, unit) for index, unit in candidates if not unit.gate.locked()]
            index, unit = (available or candidates)[0]
            self._order.rotate(-(index + 1))
            return unit

    def _exhausted(self) -> PoolExhausted:
        return PoolExhausted(
            "no public account is available",
            context={
                "accounts": {
                    unit.fingerprint: {"failures": unit.failures, "error": unit.last_error}
                    for unit in self.units
                }
            },
        )

    async def close(self) -> None:
        """Stop new leases and wait for outstanding account slots to release.

        Clears in-memory secret fields for public and owner units and empties
        the pool. Persisted files and the flow's transport are left in place.
        Repeated calls are harmless. Call this after leaving all leases to
        avoid waiting on a slot held by the current task.
        """
        async with self._close_lock:
            if self._closed:
                return
            self._closing = True
            for unit in list(self._by_token.values()):
                acquired = 0
                try:
                    for _ in range(unit.concurrency):
                        await unit.gate.acquire()
                        acquired += 1
                    if unit.credential is not None:
                        unit.credential.clear()
                    unit.credential = None
                    unit.token = ""
                finally:
                    for _ in range(acquired):
                        unit.gate.release()
            self._by_token.clear()
            self._order.clear()
            self.units.clear()
            self._closed = True
