"""Validated deployment settings and service-specific language codes."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from skport.errors import ConfigError


class Region(StrEnum):
    """Select the service deployment when building a client configuration.

    Attributes:
        GLOBAL (Region): Supported `"global"` deployment for SKPORT and Gryphline.
        CN (Region): Reserved `"cn"` deployment. Selecting it raises `ConfigError`.
    """

    GLOBAL = "global"
    CN = "cn"


class Language(StrEnum):
    """Choose the response language for the global SKPORT services.

    [parse_language][skport.config.parse_language] also accepts regional
    aliases, such as `"ja-JP"` for Japanese.

    Attributes:
        EN (Language): English (`"en"`), the default for new clients.
        JA (Language): Japanese (`"ja"`).
        KO (Language): Korean (`"ko"`).
        ZH_HANS (Language): Simplified Chinese (`"zh-Hans"`).
        ZH_HANT (Language): Traditional Chinese (`"zh-Hant"`).
    """

    EN = "en"
    JA = "ja"
    KO = "ko"
    ZH_HANS = "zh-Hans"
    ZH_HANT = "zh-Hant"


class ImageSource(StrEnum):
    """Choose which artwork URL to prefer in normalized results.

    [ImageLinks][skport.games.endfield.models.images.ImageLinks] falls back
    to the other candidate when the preferred URL is missing. Choosing a
    URL performs no HTTP availability check.

    Attributes:
        SKPORT (ImageSource): Prefer the URL supplied by the service (`"skport"`).
        ENKA (ImageSource): Prefer the URL derived from canonical Enka metadata (`"enka"`).
    """

    SKPORT = "skport"
    ENKA = "enka"


class MissingAssetPolicy(StrEnum):
    """Control how character builds handle unavailable canonical data.

    Attributes:
        PARTIAL (MissingAssetPolicy): Keep available data and report enrichment failures
            in the build's `issues` (`"partial"`). Stats can be absent.
        RAISE (MissingAssetPolicy): Propagate asset loading, mapping or calculation
            errors (`"raise"`).
    """

    PARTIAL = "partial"
    RAISE = "raise"


LANGUAGE_ALIASES = {
    "en": Language.EN,
    "en-us": Language.EN,
    "en-gb": Language.EN,
    "ja": Language.JA,
    "ja-jp": Language.JA,
    "jp": Language.JA,
    "ko": Language.KO,
    "ko-kr": Language.KO,
    "kr": Language.KO,
    "zh-hans": Language.ZH_HANS,
    "zh-cn": Language.ZH_HANS,
    "chs": Language.ZH_HANS,
    "zh-hant": Language.ZH_HANT,
    "zh-tw": Language.ZH_HANT,
    "cht": Language.ZH_HANT,
}
"""Normalized input spellings accepted by [parse_language][skport.config.parse_language]."""

SERVICE_LANGUAGES = {
    Language.EN: ("en-us", "en", "EN"),
    Language.JA: ("ja-jp", "ja", "JP"),
    Language.KO: ("ko-kr", "ko", "KR"),
    Language.ZH_HANS: ("zh-cn", "zh-cn", "CHS"),
    Language.ZH_HANT: ("zh-tw", "zh-tw", "CHT"),
}
"""Service code tuples by language. News and pull records use the first code."""


def parse_language(value: str | Language) -> Language:
    """Resolve a language member or common locale spelling.

    Args:
        value: Language or alias from `LANGUAGE_ALIASES`. Strings are trimmed,
            lowercased and normalized from underscores to hyphens.

    Returns:
        The corresponding [Language][skport.config.Language] member.

    Raises:
        ConfigError: The input is not a string or names an unsupported locale.
    """
    if isinstance(value, Language):
        return value
    if not isinstance(value, str):
        raise ConfigError("language must be a string")
    key = value.strip().replace("_", "-").lower()
    try:
        return LANGUAGE_ALIASES[key]
    except KeyError as exc:
        raise ConfigError(f"unsupported SKPORT language {value!r}") from exc


def parse_region(value: str | Region) -> Region:
    """Validate the deployment before selecting service hosts.

    Args:
        value: Deployment name or enum member. Case and surrounding
            whitespace are ignored for strings.

    Returns:
        [Region][skport.config.Region].GLOBAL, the supported deployment.

    Raises:
        ConfigError: The deployment is unknown or unsupported, including CN.
    """
    try:
        region = value if isinstance(value, Region) else Region(value.strip().lower())
    except (AttributeError, ValueError) as exc:
        raise ConfigError("unsupported region") from exc
    if region is not Region.GLOBAL:
        raise ConfigError("CN deployment is not supported yet")
    return region


def service_language(value: str | Language) -> str:
    """Translate a SKPORT locale for the news and pull-record services.

    Args:
        value: A language member or any alias accepted by `parse_language`.

    Returns:
        The regional query string, such as `"en-us"` or `"zh-tw"`.

    Raises:
        ConfigError: The locale is unsupported.
    """
    return SERVICE_LANGUAGES[parse_language(value)][0]


@dataclass(frozen=True, slots=True)
class Hosts:
    """Immutable service base URLs selected by `ClientConfig.hosts`.

    Attributes:
        account: Gryphline authentication and publisher account details.
        game: SKPORT credentials, social profiles and signed game requests.
        binding: Game account bindings for owner pull-history access.
        webview: Character and weapon pull records.
        news: Game bulletin and announcement feed.
    """

    account: str = "https://as.gryphline.com"
    game: str = "https://zonai.skport.com"
    binding: str = "https://binding-api-account-prod.gryphline.com"
    webview: str = "https://ef-webview.gryphline.com"
    news: str = "https://game-hub.gryphline.com"

    @classmethod
    def for_region(cls, region: Region) -> Hosts:
        """Select the default service URLs for a deployment.

        Args:
            region: Deployment selected by the client configuration.

        Returns:
            A new [Hosts][skport.config.Hosts] instance for the global services.

        Raises:
            ConfigError: The deployment is unsupported.
        """
        parse_region(region)
        return cls()


@dataclass(frozen=True, slots=True)
class Protocol:
    """Immutable settings shared by global SKPORT request builders.

    Attributes:
        app_code: Application identifier for the SKPORT login grant.
        gacha_app_code: Application identifier for owner pull-record grants.
        platform: Web client platform code sent during login and signing.
        version: Web client version used in request headers.
        user_agent: Default HTTP user agent for a new client configuration.
        origin: Origin used to construct game request Origin and Referer headers.
        bulletin_code: Game identifier included in bulletin queries.
    """

    app_code: str = "6eb76d4e13aa36e6"
    gacha_app_code: str = "3dacefa138426cfe"
    platform: str = "3"
    version: str = "1.0.0"
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/145.0.0.0 Safari/537.36"
    )
    origin: str = "https://game.skport.com"
    bulletin_code: str = "endfield_U35PW8"


@dataclass(slots=True)
class ClientConfig:
    """Configure requests, account reuse and Endfield data enrichment.

    Pass this dataclass to [SkportClient][skport.client.SkportClient] or
    [SkportAPI][skport.api.raw.SkportAPI] at construction. Initialization
    normalizes language and deployment, converts image and asset policies to
    enum members, and expands user directories. Some request resources copy
    these settings at creation, so configure them before constructing the API.

    Attributes:
        lang: Default response language. Defaults to English and accepts
            aliases supported by [parse_language][skport.config.parse_language].
        region: Service deployment. Only `Region.GLOBAL` is available.
        timeout: Positive total HTTP timeout in seconds per attempt, initially 20.
        per_token_concurrency: Maximum simultaneous leases per account.
            The default of one serializes requests for each token.
        cooldown: Nonnegative delay in seconds after a preparation failure,
            public authentication failure or public rate limit. Defaults to 60.
        min_interval: Nonnegative delay in seconds since the previous use of an account
            completed. Zero disables this additional delay.
        refresh_interval: Optional positive interval in seconds for proactive
            credential renewal when an account is prepared. `None` leaves
            renewal to explicit calls and authentication recovery.
        cache: Enable in-memory caching of eligible signed GET requests by default.
        cache_size: Maximum number of retained responses, initially 512.
        login_store: Optional private directory for credential JSON files.
            The default `None` keeps login state in memory. Files contain
            sensitive, unencrypted credentials and signing keys.
        max_attempts: Positive attempt limit including the first try for
            retryable reads. Defaults to three. Authentication recovery and
            selection of another public account are separate.
        retry_backoff: Nonnegative base delay in seconds for exponential
            retries. Defaults to 0.25 before jitter and any longer server delay.
        user_agent: HTTP User-Agent value, defaulting to `Protocol().user_agent`.
        icon_source: Preferred artwork provider. Defaults to SKPORT.
        calculate_stats: Calculate static stats when data permits. Disabling
            this still allows resolution of canonical metadata.
        missing_assets: Return partial builds by default or propagate errors
            with [MissingAssetPolicy][skport.config.MissingAssetPolicy].RAISE.
        assets_dir: Optional snapshot directory. The default is `.sk_assets`
            in the working directory when the asset manager is created.
        assets_ref: Nonblank Enka source ref for downloads and updates.
            Defaults to `"master"`. A full commit pins a revision.
        assets_offline: Restrict canonical assets to a validated local snapshot.
            This is off by default and only affects Enka downloads.
        assets_auto_update: Opt into an initial refresh of cached tables and
            a refresh attempt on missing mappings. Defaults to `False`.

    Raises:
        ConfigError: A locale, region, policy or asset ref is invalid, a
            duration is non-finite or outside its range, or a concurrency,
            cache size or attempt limit is not a positive integer.
    """

    lang: Language = Language.EN
    region: Region = Region.GLOBAL
    timeout: float = 20.0
    per_token_concurrency: int = 1
    cooldown: float = 60.0
    min_interval: float = 0.0
    refresh_interval: float | None = None
    cache: bool = True
    cache_size: int = 512
    login_store: Path | None = None
    max_attempts: int = 3
    retry_backoff: float = 0.25
    user_agent: str = field(default_factory=lambda: Protocol().user_agent)
    icon_source: ImageSource = ImageSource.SKPORT
    calculate_stats: bool = True
    missing_assets: MissingAssetPolicy = MissingAssetPolicy.PARTIAL
    assets_dir: Path | None = None
    assets_ref: str = "master"
    assets_offline: bool = False
    assets_auto_update: bool = False

    @property
    def hosts(self) -> Hosts:
        """Resolve the current deployment to its service endpoints.

        Returns:
            A fresh [Hosts][skport.config.Hosts] for the configured region.

        Raises:
            ConfigError: The region has been changed to an unsupported value.
        """
        return Hosts.for_region(self.region)

    @property
    def protocol(self) -> Protocol:
        """Get the default login, signing and bulletin settings.

        Returns:
            A fresh [Protocol][skport.config.Protocol] for the global deployment.
        """
        return Protocol()

    def __post_init__(self) -> None:
        """Normalize deployment, locale and paths and validate configured limits."""
        self.lang = parse_language(self.lang)
        self.region = parse_region(self.region)
        try:
            self.icon_source = ImageSource(self.icon_source)
            self.missing_assets = MissingAssetPolicy(self.missing_assets)
        except ValueError as exc:
            raise ConfigError("unsupported image source or missing-asset policy") from exc
        if not isinstance(self.assets_ref, str) or not self.assets_ref.strip():
            raise ConfigError("assets_ref must name an upstream branch or commit")
        if self.assets_dir is not None:
            self.assets_dir = Path(self.assets_dir).expanduser()
        positive = {"timeout": self.timeout}
        if self.refresh_interval is not None:
            positive["refresh_interval"] = self.refresh_interval
        for name, value in positive.items():
            if not math.isfinite(value) or value <= 0:
                raise ConfigError(f"{name} must be finite and greater than zero")
        for name in ("cooldown", "min_interval", "retry_backoff"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ConfigError(f"{name} must be finite and nonnegative")
        for name in ("per_token_concurrency", "cache_size", "max_attempts"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ConfigError(f"{name} must be a positive integer")
        if self.login_store is not None:
            self.login_store = Path(self.login_store).expanduser()
