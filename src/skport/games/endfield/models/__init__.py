"""Normalized Pydantic models for Endfield clients and renderers.

Import public result types from this package or their defining modules. For example,
`from skport.games.endfield.models import PlayerCard` imports the model used for a typed card response.
Use `model_dump(mode="json")` to prepare a JSON-compatible mapping, including any computed fields.
"""

from skport.games.endfield.models.attendance import (
    AttendanceAwardRef,
    AttendanceDay,
    AttendanceReward,
    AttendanceStatus,
    CheckInResult,
)
from skport.games.endfield.models.banners import Banner, BannerItem, BannerWindow
from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.character import (
    BuildStatus,
    CalculationState,
    CharacterBuild,
    CharacterSummary,
)
from skport.games.endfield.models.endgame import (
    ContractModifier,
    ContractState,
    CrisisContract,
    EnemySummary,
    EventStage,
    MonumentEvent,
    MonumentState,
    StageRun,
    TeamMember,
)
from skport.games.endfield.models.equipment import Equipment, EquipmentSlot, StatLine
from skport.games.endfield.models.equipment_set import EquipmentSet
from skport.games.endfield.models.identity import CharacterIdentity, PlayerIdentity
from skport.games.endfield.models.images import CharacterImages, ImageLinks, ImageSource, SemanticLabel
from skport.games.endfield.models.inventory import (
    Inventory,
    InventoryEntry,
    InventoryMetadataSource,
    InventoryOperator,
    InventorySkill,
)
from skport.games.endfield.models.item import ItemSummary, MedalSummary
from skport.games.endfield.models.profile import OwnershipCounts, PlayerCard, ProfilePrivacy
from skport.games.endfield.models.progress import LiveStatus, ResourceMeter
from skport.games.endfield.models.pulls import (
    BannerPity,
    PullCheckpoint,
    PullHistory,
    PullPage,
    PullPool,
    PullRecord,
    PullStream,
    PullTotals,
)
from skport.games.endfield.models.reference import EnumCatalog, Notice
from skport.games.endfield.models.skills import Skill, SkillForm
from skport.games.endfield.models.stats import (
    StatBlock,
    StatContribution,
    StatModifier,
    StatUnit,
    StatValue,
    format_percent,
)
from skport.games.endfield.models.talents import Potential, TalentNode, TalentTree
from skport.games.endfield.models.user import (
    SocialProfile,
    SocialProfileCounts,
    SocialProfilePendant,
    VerifiedUser,
)
from skport.games.endfield.models.weapon import Gem, GemTerm, Weapon
from skport.games.endfield.models.wiki import (
    WikiAssociation,
    WikiAudio,
    WikiBlock,
    WikiCellSource,
    WikiEntry,
    WikiField,
    WikiInline,
    WikiItemRef,
    WikiListItem,
    WikiMaterial,
    WikiMaterialRecipe,
    WikiPage,
    WikiSection,
    WikiSummary,
    WikiTableCell,
    WikiTag,
)
from skport.games.endfield.models.wiki_catalog import (
    WikiBatchResult,
    WikiCatalogTree,
    WikiCategory,
    WikiIndex,
)
from skport.games.endfield.models.wiki_operator import (
    WikiOperatorReference,
    WikiPublishedValue,
    WikiSkillRank,
    WikiSkillReference,
    WikiStatSnapshot,
)
from skport.games.endfield.models.wiki_upgrade import (
    WikiMaterialAmount,
    WikiUpgradeCost,
    WikiUpgradeGuide,
    WikiUpgradeStep,
    WikiUpgradeTotal,
)
from skport.games.endfield.models.world import (
    AreaProgress,
    Cabin,
    CrewMember,
    FactoryState,
    RegionProgress,
    Settlement,
)

__all__ = [
    "AreaProgress",
    "AttendanceAwardRef",
    "AttendanceDay",
    "AttendanceReward",
    "AttendanceStatus",
    "Banner",
    "BannerItem",
    "BannerPity",
    "BannerWindow",
    "BuildStatus",
    "Cabin",
    "CalculationState",
    "CharacterBuild",
    "CharacterIdentity",
    "CharacterImages",
    "CharacterSummary",
    "CheckInResult",
    "ContractModifier",
    "ContractState",
    "CrisisContract",
    "CrewMember",
    "EnemySummary",
    "EnumCatalog",
    "Equipment",
    "EquipmentSet",
    "EquipmentSlot",
    "EventStage",
    "FactoryState",
    "Gem",
    "GemTerm",
    "ImageLinks",
    "ImageSource",
    "Inventory",
    "InventoryEntry",
    "InventoryMetadataSource",
    "InventoryOperator",
    "InventorySkill",
    "ItemSummary",
    "LiveStatus",
    "MedalSummary",
    "ModelIssue",
    "MonumentEvent",
    "MonumentState",
    "Notice",
    "OutputModel",
    "OwnershipCounts",
    "PlayerCard",
    "PlayerIdentity",
    "Potential",
    "ProfilePrivacy",
    "PullCheckpoint",
    "PullHistory",
    "PullPage",
    "PullPool",
    "PullRecord",
    "PullStream",
    "PullTotals",
    "RegionProgress",
    "ResourceMeter",
    "SemanticLabel",
    "Settlement",
    "Skill",
    "SkillForm",
    "SocialProfile",
    "SocialProfileCounts",
    "SocialProfilePendant",
    "StageRun",
    "StatBlock",
    "StatContribution",
    "StatLine",
    "StatModifier",
    "StatUnit",
    "StatValue",
    "TalentNode",
    "TalentTree",
    "VerifiedUser",
    "TeamMember",
    "Weapon",
    "WikiAssociation",
    "WikiAudio",
    "WikiBatchResult",
    "WikiBlock",
    "WikiCatalogTree",
    "WikiCategory",
    "WikiCellSource",
    "WikiEntry",
    "WikiField",
    "WikiIndex",
    "WikiInline",
    "WikiItemRef",
    "WikiListItem",
    "WikiMaterial",
    "WikiMaterialAmount",
    "WikiMaterialRecipe",
    "WikiOperatorReference",
    "WikiPage",
    "WikiPublishedValue",
    "WikiSection",
    "WikiSkillRank",
    "WikiSkillReference",
    "WikiStatSnapshot",
    "WikiSummary",
    "WikiTableCell",
    "WikiTag",
    "WikiUpgradeCost",
    "WikiUpgradeGuide",
    "WikiUpgradeStep",
    "WikiUpgradeTotal",
    "format_percent",
]
