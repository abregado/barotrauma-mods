# Barotrauma mods: update plan

Target: **Barotrauma v1.15.38.1** ("Companion Update Hotfix 1") + **Home & Harbor DLC v1.29.3.1**
(as installed under `C:\Program Files (x86)\Steam\steamapps\common\Barotrauma`; matches `D:\repos\barotrauma` HEAD).

## Status (2026-12-13)

Decisions: CopperAmmo deleted (already retired on the Workshop). MaxMats leaves character-inventory
stacks at vanilla. MediSil drops its old recipe changes and keeps icons only. BehaviouralTalents is
on hold. No old-version 3-way diff. Publishing uses SteamCMD in CI, with secrets you set up yourself (docs/PUBLISHING.md).

| Item | State |
|---|---|
| `.gitignore`, `.gitattributes`, `MaxMats/.idea` removed | done |
| MorePockets → `itemextensions.xml` (v1.1.0) | done; **needs in-game test** |
| `tools/build.py` (generate / validate / bundle / vdf) | done |
| MaxMats regenerated from 1.15.38.1 (v1.1.0): only `maxstacksize=63` differs from vanilla | done; **needs in-game test** |
| MediSil regenerated from 1.15.38.1 (v1.1.0): only `InventoryIcon` differs from vanilla | done; **needs in-game test** |
| Reference icons for new silhouettes (`tools/extract_icons.py` → `art/reference/`, gitignored) | done |
| `build.yml` / `publish.yml` | written; not yet run (no GitHub remote yet) |
| BehaviouralTalents | on hold |

Correction to §1.2: the DLC adds **2** medicines (`nuggetvirussyringe`, `nuggetvirusantidote`), not 27.
"27" was a count of `identifier=` attributes in its Medical.xml, not of items. The DLC also files 2
prosthetics under the Medical category. Separately, 17 vanilla medical/chem items have no MediSil
icon (e.g. adrenaline, bandage, plastiseal, mindwipe). Overriding the two DLC syringes from MediSil
would break for players who don't own the DLC. Those need a separate "MediSil: Home & Harbor" mod.

---

Original plan follows.

---

## 1. What I found

### 1.1 How the mods are built today

All five are plain XML content packages. Every change to a vanilla item/talent is a **full copy-paste `<Override>`**
of the vanilla definition taken from an old game version (0.21.6.0 or 1.0.8.0). The repo copies match what is
published on the Workshop (only whitespace/BOM differ; the Workshop copies carry an `expectedhash`).

Barotrauma still has **no partial patch mechanism** for prefab attributes (verified in source):

- `<Override>` replaces the whole prefab.
- `variantof` on the same identifier is an inheritance cycle → exception (`PrefabCollection.FindCycles`).
- **New since the mods were written: `<ItemExtensions>`** (`ItemExtensionsFile.cs` / `ItemExtensionPrefab.cs`).
  Any content package can use it. It *appends ItemComponents* to items by identifier (`items="a,b"`) or by tag (`tags="x"`).
  It cannot change item attributes, `Fabricate`, `Deconstruct`, `Price`, sprites, etc.

Consequence: each full override silently reverts everything vanilla changed since 1.0.8 — tags, recipes, prices,
stack limits, new `maxstacksizecharacterinventory`, outpost containers, farming rework and so on.

### 1.2 Per-mod findings

| Mod | What it does | State on 1.15.38.1 | Recommendation |
|---|---|---|---|
| **CopperAmmo** (2928764931, gv 0.21.6) | Adds copper alternative recipes for SMG mags, coilgun ammo and shotgun shells | **Obsolete.** Vanilla now uses tag-based munition recipes (`munition_core` / `munition_jacket` / `munition_propulsion`), and copper already has `munition_core,munition_jacket,advmunition_jacket`. The override now *removes* that flexibility, reverts stack sizes (8/2, 32/12) and drops `handheldammo` tags. | **Retire.** Mark it deprecated on the Workshop (description and changenote), and optionally hide or unlist it. Keep the source in the repo as an archive, or delete it. |
| **MorePockets** (2928763712, gv 0.21.6) | Adds a 2-slot `smallitem` ItemContainer to 11 uniforms | Works, but the full overrides drop newer tags (`securityofficeroutfit`, `mechanicoutfit`, `engineeroutfit`), `requiredfaction`, and `outpoststoragecab` spawns | **Rewrite as one `ItemExtensions` file.** One `<Extension>` with `items="securityuniform1,…,assistantclothes"` (or tags) adding `<ItemContainer capacity="2"><Containable items="smallitem"/></ItemContainer>`. That's about 10 lines instead of 469, with no vanilla drift ever again. |
| **MaxMats** (2950162761, gv 1.0.8) | Raises `maxstacksize` to 63 on 30 materials, 6 med-plants, 4 seeds, 6 plant products, and adds custom ore sprites (`Minerals.png`) | **Actively harmful now.** It strips `munition_*`, `orematerial`, `scrapcannonammo` and `biofuelprocessable` tags, which **breaks ammo/scrap-cannon/biofuel crafting** while enabled. Plant overrides use the pre-rework `Growable` model (`hardiness`/`productrate`/`seedrate`, only partly mapped by legacy code), reverting the 1.15 farming rework. Also: `texture="minerals.png"` vs file `Minerals.png` is a case mismatch that breaks on Linux/macOS servers. Two entries (`titanium`, `titaniumaluminiumalloy`) need re-checking against current vanilla. | **Regenerate** from current vanilla with a build-time patch script that changes only `maxstacksize` (+ decide on `maxstacksizecharacterinventory`) and the sprite. Drop seed and plant overrides unless stack size is the only change. |
| **MediSil** (2955879358, gv 1.0.8) | Silhouette-style inventory icons for medicines/poisons/buffs (`medicine-sprite-sheet.png`), plus some recipe tweaks (e.g. steroids, combat stimulant, pressure stabilizer) | Loads, but `maxstacksize="8"` now **lowers** vanilla's 32 (the intent was presumably "vanilla"), drops `maxstacksizecharacterinventory`, `faunaresearchitem` tags and 1.x recipe/balance changes. It doesn't cover the DLC's 2 new medicines (see correction above). | **Regenerate** with the patch script: swap only `InventoryIcon` (+ intentional recipe tweaks, see §1.3). Optionally draw icons for DLC medicals. |
| **BehaviouralTalents** (2951740343, gv 1.0.8) | Rebalances ~70 vanilla talents, adds ~25 new talents/afflictions, and restructures all six trees (adds "recipes" subtrees, removes Grayshirt/Politician, etc.) | **Broken refs:** Assistant tree references `jackinthebox` (removed from vanilla); `supersoldiers` uses `MedicalItemDurationMultiplier` (removed in 1.1.4 → `BuffDurationMultiplier`). Vanilla talents now missing from the modded trees: assistant `bagitup, disloyalscum, indenturedservitude, jengamaster, mule, starterquest, tastytarget`; captain `bountyhunter, gunsmith, inspirationalleader, inspiringpresence, logisticsexpert, prodigy, trickledown`, plus `figurehead`; engineer `militaryapplications`. `Medical/afflictions-new.xml` is an empty `<Override/>`. All other ability/condition classes and stat enums still exist. | **Manual rebase** (talents can't be generated). Fix the broken refs, then re-apply the mod's intent per talent onto current vanilla (§1.3) and decide where the new vanilla talents go. This is the bulk of the work. |

All other item, affliction and talent references across all mods still resolve. No other texture paths are missing.

### 1.3 Separating "intent" from "stale vanilla"

The source repo doesn't contain game content, so I can't see what vanilla 1.0.8 looked like, and a plain
mod-vs-current diff mixes deliberate changes with old vanilla. Best fix: **3-way diff**:

1. Download old vanilla content (game build 1.0.8.0 / 0.21.6.0) with
   [DepotDownloader](https://github.com/SteamRE/DepotDownloader) `-app 602960 -depot 602961 -manifest <id>`,
   using manifest IDs from SteamDB. **You run this yourself** (it needs your Steam login).
2. `old vanilla → mod` = the real intent; apply that onto `current vanilla`.

Without that, I'd infer intent by hand (e.g. "maxstacksize=63 everywhere" is obviously intended; recipe changes in
MediSil and talent numbers in BehaviouralTalents are judgement calls that need your review).

---

## 2. Proposed repo layout

```
barotrauma-mods/
  .github/workflows/
    build.yml            # PR + push: validate & bundle zips as artifacts
    publish.yml          # tag / manual: upload changed mods to Workshop
  mods/
    BehaviouralTalents/  # hand-maintained XML (as today)
    MorePockets/         # filelist.xml + itemextensions.xml
    MaxMats/             # patches.yml + Minerals.png  (generated output not committed)
    MediSil/             # patches.yml + medicine-sprite-sheet.png
    CopperAmmo/          # archived / removed
  tools/
    build.py             # apply patches to vanilla XML → dist/<Mod>/, set modversion/gameversion
    validate.py          # well-formedness + reference checks (the checks I ran for this plan)
  workshop/
    <Mod>.vdf.template   # appid 602960, publishedfileid, contentfolder, changenote
    <Mod>/preview.png, description.bbcode (optional)
  docs/UPDATE_PLAN.md
  .gitignore
```

Moving mods under `mods/` is optional. Keeping them at the root also works.

### 2.1 Patch-generator idea (MaxMats, MediSil)

A small YAML per mod, e.g.:

```yaml
source: Content/Items/Materials/materials.xml
items:
  - match: { tag: orematerial }       # or identifiers: [iron, lead, …]
    set: { maxstacksize: 63, maxstacksizecharacterinventory: 63 }
  - match: { identifiers: [iron] }
    child: Sprite
    set: { texture: "%ModDir%/Materials/Minerals.png", sourcerect: "5,55,46,38" }
```

`build.py` reads the vanilla XML, applies the patches, and emits a `<Override>` with only the touched prefabs. After a game
update, re-run it and the override picks up all of vanilla's new changes automatically.

**Vanilla content source for CI:** the Barotrauma **Dedicated Server (app 1026340) downloads anonymously** via
SteamCMD and ships the same `Content/` folder. CI can cache it keyed on the build ID. DLC content may not be in that
depot, so to verify: if it's missing, commit the generated output and run the generator locally instead.

---

## 3. GitHub Actions

### 3.1 `build.yml` (every push/PR)
1. Check out the code and set up Python.
2. (Cached) SteamCMD `+login anonymous +app_update 1026340` → vanilla `Content/`.
3. `tools/build.py` → `dist/<Mod>/`.
4. `tools/validate.py`: XML parses; all `identifier`/`tag`/`TalentOption`/`stattype`/ability class refs resolve
   against vanilla + mod; texture paths exist **case-sensitively** (run on ubuntu); filelist `gameversion` matches.
5. Upload `dist/<Mod>.zip` as workflow artifacts (and attach to a GitHub Release on tags).

### 3.2 `publish.yml` (on tag `ModName-vX.Y.Z` or manual dispatch with a mod choice)
- SteamCMD `workshop_build_item workshop/<Mod>.vdf` with `publishedfileid` set to the existing IDs, so the
  current subscribers and Workshop pages are kept. Leave out title/description so the existing page text is kept.
  Set `changenote` from the tag or release notes.
- Options: raw SteamCMD in the workflow, or [buildalon/upload-steam](https://github.com/buildalon/upload-steam)
  (supports workshop VDFs), or [steam-workshop-deploy](https://github.com/BoldestDungeon/steam-workshop-deploy).
- **Auth:** Workshop uploads need a real Steam account that owns Barotrauma. Steam Guard blocks a plain
  username/password in CI. The usual workaround: log in once locally with SteamCMD and store the resulting
  `config/config.vdf` (base64) as a secret (`STEAM_CONFIG_VDF`) alongside `STEAM_USERNAME`. Store it in a
  GitHub **Environment** that requires your manual approval. Treat that secret like a password: it's a
  session token for your Steam account. A dedicated uploader account only works if Steam allows adding it as a
  contributor on each item and it owns the game.
- **`expectedhash`:** the in-game publisher writes an MD5 `expectedhash` into `filelist.xml`. If it's present and
  wrong, the mod **fails to load** (`ContentPackage.HashMismatches`). If it's absent, no check happens. Plan: CI **omits it**
  (and strips `steamworkshopid`, which the game re-adds on install), matching what the game does on download.
  Optional later: port `ContentPackage.CalculateHash` to Python to restore the integrity check.
- Recommend: keep uploads manual-trigger only at first. Do one test publish to a **new hidden item**
  (`publishedfileid 0`, visibility private) before touching the real ones.

---

## 4. `.gitignore` (to add)

```
# IDE
.idea/
.vscode/
*.DotSettings.user
# build output
dist/
build/
*.zip
# local game / steam caches used by tools
.cache/
steamcmd/
vanilla/
# secrets
config.vdf
*.vdf.local
.env
# OS
Thumbs.db
desktop.ini
.DS_Store
# python
__pycache__/
*.pyc
.venv/
```
Also remove the committed-in-working-tree `MaxMats/.idea/` folder (repo has no commits yet, so it's only untracked).

---

## 5. Execution order

1. **Repo hygiene:** `.gitignore`, delete `MaxMats/.idea`, normalise line endings/BOM (`.gitattributes`: `*.xml text eol=crlf`), first commit of the current published state as a baseline.
2. **Tooling:** `tools/validate.py` (port of this plan's checks) → run it on today's mods to get a baseline report.
3. **(Optional, recommended)** Fetch old vanilla 1.0.8 / 0.21.6 for 3-way intent diffs.
4. **MorePockets** → ItemExtensions rewrite. Test that existing saves keep pocket contents (extension component is appended last, same as the old override, but needs an in-game check).
5. **CopperAmmo** → deprecate.
6. **MaxMats** → patch YAML + generator; fix sprite path case; decide on character-inventory stack cap.
7. **MediSil** → patch YAML (icons only + agreed recipe tweaks); decide on DLC medical icons.
8. **BehaviouralTalents** → fix `jackinthebox`, `MedicalItemDurationMultiplier`, remove empty file; rebase each overridden talent onto current vanilla; place the new vanilla talents; update `texts.xml`.
9. Bump `gameversion="1.15.38.1"` and `modversion` on every filelist.
10. **CI:** `build.yml`, then `publish.yml` with a private test item, then switch to the real IDs.
11. In-game smoke test for each mod (load with the DLC enabled, check the debug console for errors, fabricate ammo with MaxMats on, open the talent trees).

## 6. Decisions needed from you

1. CopperAmmo: retire (recommended) or repurpose?
2. MaxMats: should 63 also apply in character inventory (`maxstacksizecharacterinventory`), or only in containers? Keep seed/plant overrides?
3. MediSil: which recipe changes were deliberate? Should it stay "icons + vanilla stacks"?
4. BehaviouralTalents: keep the Grayshirt/Politician removal? Where should the new vanilla talents go?
5. OK to fetch old game versions with DepotDownloader (you'd run it with your login)?
6. Publishing: comfortable storing a Steam session `config.vdf` as a GitHub secret, or keep publishing manual (CI builds zips, you upload in-game)?
