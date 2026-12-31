// Resolve bookmarks from the previous hash router, including the Pages project prefix.
(() => {
  if (!location.hash.startsWith("#/")) return;
  const base = new URL("../../", document.currentScript.src);
  if (![base.pathname, base.pathname + "index.html"].includes(location.pathname)) return;
  const [route, query] = location.hash.slice(2).split("?");
  const pages = new Map([
    ["overview", ""],
    ["getting-started/installation", "getting-started/installation/"],
    ["getting-started/account-tokens", "getting-started/account-tokens/"],
    ["getting-started/quickstart", "getting-started/quickstart/"],
    ["guides/languages-and-configuration", "getting-started/configuration/"],
    ["reference/client", "api/client/"],
    ["reference/endfield", "clients/endfield/"],
    ["reference/output-models", "models/"],
    ["maintainers/hosting", "development/documentation/"],
    ["maintainers/publishing", "development/releasing/"],
  ]);
  const guides = [
    "assets-and-images", "character-builds", "errors-and-retries", "owner-accounts",
    "public-profiles", "pull-history", "skport-id-and-privacy", "stat-calculation", "wiki",
  ];
  for (const guide of guides) pages.set("guides/" + guide, "guides/" + guide + "/");
  if (!pages.has(route)) return;
  // Some pages were split, and some headings changed when the references moved.
  const sections = new Map([
    ["global-privacy-allow-access-to-your-card", "guides/skport-id-and-privacy/#global-card-visibility"],
    ["section-privacy-choose-which-data-is-public", "guides/skport-id-and-privacy/#choose-which-sections-are-public"],
    ["get-started", "getting-started/quickstart/"],
    ["what-the-client-provides", "clients/#choose-an-interface"],
    ["guides", "#choose-your-next-step"],
    ["reference", "api/#public-entry-points"],
    ["data-and-rendering", "guides/assets-and-images/#select-an-image-source"],
    ["prepare-authentication", "getting-started/account-tokens/"],
    ["powershell", "getting-started/account-tokens/#prepare-your-environment"],
    ["bash-or-zsh", "getting-started/account-tokens/#prepare-your-environment"],
    ["async-applications", "getting-started/initialization/#let-the-client-manage-resources"],
    ["choose-an-account", "getting-started/account-tokens/#choose-the-account-for-each-operation"],
    ["get-the-logged-in-accounts-token", "getting-started/account-tokens/#prepare-your-environment"],
    ["configure-a-public-viewer", "getting-started/account-tokens/#prepare-your-environment"],
    ["keep-owner-access-separate", "guides/owner-accounts/"],
    ["what-to-expect", "getting-started/quickstart/#verify-a-player"],
    ["fetch-one-character", "guides/character-builds/#select-one-character"],
    ["export-a-response", "guides/working-with-responses/#serialize-a-model"],
    ["response-and-credential-storage", "getting-started/configuration/#cache-and-persistence"],
    ["share-an-api-across-languages", "getting-started/initialization/#share-a-raw-api"],
    ["shared-api-pattern", "getting-started/initialization/#share-a-raw-api"],
    ["constructor", "api/client/#skport.client.SkportClient"],
    ["context-manager-and-close", "api/client/#skport.client.SkportClient.close"],
    ["warm", "api/client/#skport.client.SkportClient.warm"],
    ["update_assets", "api/client/#skport.client.SkportClient.update_assets"],
    ["endfield", "clients/endfield/"],
    ["api", "api/raw/"],
    ["verification", "clients/endfield/profiles/"],
    ["public-player-reads", "clients/endfield/profiles/"],
    ["profile-and-card", "clients/endfield/profiles/#skport.games.endfield.client.EndfieldClient.profile"],
    ["reports", "clients/endfield/reports/"],
    ["owner-reads", "clients/endfield/owner/"],
    ["attendance-and-inventory", "guides/owner-accounts/#inventory-and-attendance"],
    ["pull-history", "guides/pull-history/"],
    ["game-reference", "clients/endfield/wiki/"],
    ["raw-endpoint-access", "api/endfield/"],
    ["serialization", "guides/working-with-responses/#serialize-a-model"],
    ["verifieduser", "models/user/#skport.games.endfield.models.user.VerifiedUser"],
    ["socialprofile", "models/user/#skport.games.endfield.models.user.SocialProfile"],
    ["playercard", "models/profile/#skport.games.endfield.models.profile.PlayerCard"],
    ["characterbuild", "models/character/#skport.games.endfield.models.character.CharacterBuild"],
    ["statblock-and-units", "models/stats/"],
    ["equipment-and-weapons", "models/equipment/"],
    ["skills-and-talents", "models/skills/"],
    ["images-and-classification", "models/images/"],
    ["reports-and-shared-models", "models/world/"],
    ["pull-history-and-game-reference", "models/pulls/"],
    ["configure-trusted-publishing", "development/releasing/#configure-pypi-trusted-publishing"],
    ["prepare-a-version", "development/releasing/#prepare-a-new-version"],
    ["push-the-release-tag", "development/releasing/#push-and-approve"],
    ["recover-a-failed-run", "development/releasing/#recover-from-failure"],
  ]);
  for (const method of ["resolve", "verify_skid", "verify_token", "skport_profile", "characters", "character"]) {
    const group = method.startsWith("character") ? "builds" : "profiles";
    sections.set(method, `clients/endfield/${group}/#skport.games.endfield.client.EndfieldClient.${method}`);
  }
  const anchor = new URLSearchParams(query).get("section");
  const target = new URL(sections.get(anchor) || pages.get(route), base);
  if (!sections.has(anchor) && anchor && /^[a-z0-9_-]+$/.test(anchor)) {
    if ((guides.includes(route.slice(7)) && route.startsWith("guides/")) ||
        ["install-from-pypi", "install-from-a-checkout", "supported-languages",
         "request-settings", "asset-settings"].includes(anchor)) target.hash = anchor;
  }
  location.replace(target);
})();
