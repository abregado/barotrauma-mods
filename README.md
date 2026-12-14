# Barotrauma mods

| Mod | What it does | How it's built | Workshop |
|---|---|---|---|
| **MaxMats** | Materials, med-plants, seeds and plant products stack to 63 in containers (character inventory keeps the vanilla limit) | Generated from vanilla by `patches/MaxMats.toml` | [2950162761](https://steamcommunity.com/sharedfiles/filedetails/?id=2950162761) |
| **MediSil** | Silhouette inventory icons for medicines, poisons and buffs | Generated from vanilla by `patches/MediSil.toml` | [2955879358](https://steamcommunity.com/sharedfiles/filedetails/?id=2955879358) |
| **MorePockets** | Pockets and tool loops on job uniforms | Hand-written `ItemExtensions` (no overrides) | [2928763712](https://steamcommunity.com/sharedfiles/filedetails/?id=2928763712) |
| **BehaviouralTalents** | Talent tree rework | Hand-written; *not yet updated for 1.15, and excluded from tooling and CI* | [2951740343](https://steamcommunity.com/sharedfiles/filedetails/?id=2951740343) |

Current target: Barotrauma **1.15.38.1** (Home & Harbor DLC 1.29.3.1).

## Tooling

Needs Python 3.11+. `tools/extract_icons.py` also needs Pillow.

```powershell
python tools/build.py generate     # rebuild MaxMats/MediSil overrides from your installed game
```
```powershell
python tools/build.py validate     # check all mods (full check needs the game installed)
```
```powershell
python tools/build.py bundle       # -> dist/<Mod>/ and dist/<Mod>.zip
```

**After a game update:** run `generate`, then `validate`, check the diff, bump `modversion`, then
commit and publish. The generated XML files say "GENERATED" at the top. Edit `patches/<Mod>.toml`, not
those files.

`patches/<Mod>.toml` format:

```toml
[package]
name = "MaxMats"
modversion = "1.1.0"
steamworkshopid = "2950162761"

[[patch]]
items = ["iron", "lead"]          # vanilla item identifiers
set = { maxstacksize = 63 }       # root attributes to set
# replace.InventoryIcon = { ... } # replace (or add) a child element with these attributes

[patch_defaults]                  # optional; merged into every [[patch]]
```

Reference icons for drawing new MediSil silhouettes:

```powershell
python tools/extract_icons.py art/reference/MediSil/dlc nuggetvirussyringe nuggetvirusantidote
```

`art/reference/` is gitignored because it contains the game's own art.

Talent tree viewer (vanilla and BehaviouralTalents side by side, with tooltips and picking):

```powershell
python tools/talent_viewer.py      # -> build/talent-viewer.html, open it in a browser
```

The page embeds the game's talent icons. Local builds go to the gitignored `build/` folder.

## Website (GitHub Pages)

`site/` is a small public page describing each mod, plus the talent viewer (icons included).
Mod text lives in `tools/site/mods.toml`; versions and Workshop ids come from each `filelist.xml`.

```powershell
python tools/build_site.py      # -> site/index.html and site/talent-viewer.html (needs the game installed)
```

Commit `site/` after rebuilding. `.github/workflows/pages.yml` publishes it on push to `main`.
CI can't build it, because the viewer needs the game files.
One-time setup: repository **Settings > Pages > Source: GitHub Actions**.
Ideas and feasibility notes for the talent rework: [docs/TALENT_IDEAS.md](docs/TALENT_IDEAS.md).

## Testing and publishing locally

```powershell
.\tools\link-localmods.ps1
```

This links the mods into the game's `LocalMods` folder so the game loads them from this repo and can publish them from its Workshop menu. See [docs/PUBLISHING.md](docs/PUBLISHING.md).

## CI

- `.github/workflows/build.yml`: validates and bundles on every push and PR, and uploads the zips as artifacts.
- `.github/workflows/pages.yml`: publishes `site/` to GitHub Pages.
- `.github/workflows/publish.yml`: uploads to the Workshop. See [docs/PUBLISHING.md](docs/PUBLISHING.md).
