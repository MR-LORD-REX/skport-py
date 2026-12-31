"""Published wiki upgrade steps, cost observations, and selected material totals."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Literal

from pydantic import Field, computed_field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.wiki import WikiCellSource, WikiSummary

WikiUpgradeKind = Literal["level", "promotion", "outfitting", "talent", "skill", "potential"]
"""Progression categories recognized by the wiki upgrade parser and reported in `missing_groups`."""

WikiCostStatus = Literal["known", "none", "partial", "unknown"]
"""Coverage of one cost observation before resolving alternative recipes for a step."""


class WikiMaterialAmount(OutputModel):
    """A material cited in a wiki upgrade cost or selection total.

    The wiki article ID remains usable even when enrichment cannot supply a summary.

    Attributes:
        wiki_id: Wiki article ID for the material, used to combine quantities.
        quantity: Nonnegative published or summed quantity, or `None` when unavailable.
        summary: Resolved [WikiSummary][skport.games.endfield.models.wiki.WikiSummary] for this material, if
            loaded.
        sources: Published cells supporting this amount.
    """

    wiki_id: str
    quantity: int | None = Field(default=None, ge=0)
    summary: WikiSummary | None = None
    sources: list[WikiCellSource] = Field(default_factory=list)


class WikiUpgradeCost(OutputModel):
    """One cost observation for an upgrade step.

    The guide groups equivalent observations and keeps conflicting recipes as separate options. A merged cell
    spanning several upgrades can be marked `shared` to avoid counting it repeatedly.

    Attributes:
        status: `known` for fully quantified materials, `none` for an explicit no-cost marker, `partial` for
            shared or incomplete amounts, or `unknown` when no price can be established.
        materials: Material references and any observed quantities.
        sources: Source cells that provided equivalent observations or identified the missing cost.
        note: Plain text associated with the cost, excluding inline item links.
        shared: Whether the cost spans multiple steps and cannot be allocated to this one alone.
    """

    status: WikiCostStatus = "unknown"
    materials: list[WikiMaterialAmount] = Field(default_factory=list)
    sources: list[WikiCellSource] = Field(default_factory=list)
    note: str = ""
    shared: bool = False


class WikiUpgradeStep(OutputModel):
    """One selectable milestone in a wiki upgrade guide.

    Use its `id` with `WikiUpgradeGuide.total()`. The computed `cost_status` distinguishes a single published
    price from conflicting alternatives and is included in model dumps.

    Attributes:
        id: Identifier within this guide, derived from the milestone or source coordinates.
        kind: Progression family, one of `level`, `promotion`, `outfitting`, `talent`, `skill` or `potential`.
        label: Localized name, milestone or rank heading.
        source: Location of the step's heading or label in the article.
        costs: Distinct [WikiUpgradeCost][skport.games.endfield.models.wiki_upgrade.WikiUpgradeCost]
            observations in first-seen order.
        effect: Published effect or advancement text, when available.
        requirements: Distinct requirement texts in source order.
        icon: Icon from the relevant row or skill tab when available.
        from_level: Positive prerequisite level parsed for a promotion, when known.
        to_level: Level milestone or resulting promotion level cap, when recognized.
        rank: Positive skill rank, mastery tier, phase or potential number when available.
        mastery: Whether the skill rank is a mastery tier.
        skill_id: Tab ID for a skill step, or `None` for other steps.
        skill_name: Skill name from the tab, empty for unrelated steps.
        skill_kind: Skill classification from the tab, empty when unavailable.
    """

    id: str
    kind: WikiUpgradeKind
    label: str
    source: WikiCellSource
    costs: list[WikiUpgradeCost] = Field(default_factory=list)
    effect: str = ""
    requirements: list[str] = Field(default_factory=list)
    icon: ImageLinks = Field(default_factory=ImageLinks)
    from_level: int | None = Field(default=None, ge=1)
    to_level: int | None = Field(default=None, ge=1)
    rank: int | None = Field(default=None, ge=1)
    mastery: bool = False
    skill_id: str | None = None
    skill_name: str = ""
    skill_kind: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cost_status(self) -> WikiCostStatus | Literal["alternative"]:
        """Summarize the available cost options for this step.

        Returns:
            `alternative` for multiple observations, the sole observation's status for one option, or
            `unknown` when there are no costs.
        """
        if len(self.costs) > 1:
            return "alternative"
        return self.costs[0].status if self.costs else "unknown"


class WikiUpgradeTotal(OutputModel):
    """Combined material amounts for selected upgrade steps.

    The computed `complete` flag concerns only the selection. Missing guide categories and unresolved display
    metadata are independent of this flag.

    Attributes:
        step_ids: Selected step IDs in first-seen order, with duplicates removed.
        materials: Known, assignable quantities summed by wiki article ID.
        unpriced_step_ids: Selected steps with no chosen price or a partial or unknown cost.
    """

    step_ids: list[str] = Field(default_factory=list)
    materials: list[WikiMaterialAmount] = Field(default_factory=list)
    unpriced_step_ids: list[str] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def complete(self) -> bool:
        """Return `True` when no selected step is unpriced, including an empty selection."""
        return not self.unpriced_step_ids


class WikiUpgradeGuide(OutputModel):
    """Selectable operator upgrades returned by `wiki_upgrade_guide()`.

    Choose steps from one localized article and use `total()` to aggregate their material requirements. Check
    `missing_groups` and `issues` when evaluating the article's coverage.

    Attributes:
        summary: Source article metadata, including the actual locale when available.
        requested_locale: Original language requested by the client, preserved across fallback.
        steps: Recognized milestones and unlocks in article order.
        missing_groups: Progression families with no recognized step in this article.
        issues: Article diagnostics, conflicting cost options and optional material lookup failures.
    """

    summary: WikiSummary
    requested_locale: str | None = None
    steps: list[WikiUpgradeStep] = Field(default_factory=list)
    missing_groups: list[WikiUpgradeKind] = Field(default_factory=list)
    issues: list[ModelIssue] = Field(default_factory=list)

    @property
    def material_ids(self) -> list[str]:
        """Collect the materials referenced anywhere in this guide.

        Returns:
            A list of unique wiki article IDs in first-seen order across every step and cost alternative.
        """
        return list(
            dict.fromkeys(
                amount.wiki_id for step in self.steps for cost in step.costs for amount in cost.materials
            )
        )

    def total(
        self,
        step_ids: Iterable[str],
        *,
        cost_choices: Mapping[str, int] | None = None,
    ) -> WikiUpgradeTotal:
        """Sum the known material quantities for selected steps.

        A single cost is selected automatically. Missing prices, unresolved alternatives and partial or
        unknown observations are listed in `unpriced_step_ids`. Known amounts from a partial price still
        contribute unless shared across steps. The guide itself is unchanged.

        Args:
            step_ids: Iterable of step IDs in this guide. Repeated IDs count once.
            cost_choices: Optional mapping from selected step IDs to zero-based integer indices in each step's
                `costs`. Omit it to leave conflicting costs unresolved.

        Returns:
            A [WikiUpgradeTotal][skport.games.endfield.models.wiki_upgrade.WikiUpgradeTotal] with the selected
            IDs, material totals and unpriced steps.

        Raises:
            ValueError: A step ID is unknown, a choice refers to an unselected step, or a choice is a boolean,
                a non-integer or an out-of-range index.
        """
        selected = list(dict.fromkeys(step_ids))
        choices = cost_choices or {}
        steps = {step.id: step for step in self.steps}
        unknown = set(selected).difference(steps)
        if unknown:
            raise ValueError(f"Unknown wiki upgrade step: {min(unknown)}")
        if choices.keys() - set(selected):
            raise ValueError("Cost choices must select previously selected upgrade steps")

        amounts: dict[str, WikiMaterialAmount] = {}
        unpriced: list[str] = []
        for step_id in selected:
            step = steps[step_id]
            choice = choices.get(step_id)
            cost: WikiUpgradeCost | None
            if choice is not None:
                if (
                    isinstance(choice, bool)
                    or not isinstance(choice, int)
                    or not 0 <= choice < len(step.costs)
                ):
                    raise ValueError(f"Invalid cost choice for wiki upgrade step: {step_id}")
                cost = step.costs[choice]
            else:
                cost = step.costs[0] if len(step.costs) == 1 else None
            if cost is None or cost.status in {"partial", "unknown"}:
                unpriced.append(step_id)
            if cost is None or cost.shared:
                continue
            for amount in cost.materials:
                if amount.quantity is None:
                    continue
                previous = amounts.get(amount.wiki_id)
                if previous is None:
                    amounts[amount.wiki_id] = amount.model_copy(deep=True)
                    continue
                previous.quantity = (previous.quantity or 0) + amount.quantity
                previous.summary = previous.summary or amount.summary
                previous.sources.extend(source for source in amount.sources if source not in previous.sources)

        return WikiUpgradeTotal(
            step_ids=selected, materials=list(amounts.values()), unpriced_step_ids=unpriced
        )
