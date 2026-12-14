# Publishing to the Steam Workshop

There are two ways to publish. **Local publishing from the game is the current default.**

## A. From the game client (local)

### One-time setup

Link the repo's mod folders into the game's `LocalMods` folder:

```powershell
.\tools\link-localmods.ps1
```

This creates directory junctions (no admin rights needed), so the game loads the mods straight
from the repo. The script refuses to replace a real folder. The game's old local copies from
2026-12-13 are backed up in `<game>\LocalMods_backup_2026-12-13`.

You're still subscribed to your own Workshop items, so the game sees two copies of each mod. In
the mod list, enable the **local** copy (the one without the Workshop icon) and leave the
Workshop copy disabled.

### Each release

1. Bump `modversion`:
   - MaxMats / MediSil: in `patches/<Mod>.toml`, then run `python tools/build.py generate <Mod>`.
   - MorePockets: in `MorePockets/filelist.xml`.
2. Run `python tools/build.py validate` and test in-game.
3. In the game: **Mods → Publish**, pick the mod. **Keep the version the dialog shows** (it's
   read from the repo's `filelist.xml`), write a change note, and publish. To change the preview
   image, click **Browse** and pick `workshop/<Mod>/preview.png` (kept outside the mod folder so
   it isn't uploaded as mod content; max 1 MB).
4. After publishing, the game rewrites the mod's `filelist.xml` in the repo: it re-saves
   `modversion` and `steamworkshopid`. Check `git diff`, run `python tools/build.py validate`
   (it regenerates MaxMats/MediSil filelists from `patches/<Mod>.toml`), and commit.

Notes:
- The game uploads everything in the mod folder except files starting with `.`. That's why
  the patch specs live in `patches/`, not in the mod folders.
- The game strips `steamworkshopid` and writes a correct `expectedhash` into the *uploaded* copy itself.

## B. From GitHub Actions (SteamCMD)

`.github/workflows/publish.yml` uploads MaxMats, MediSil and MorePockets to their **existing**
Workshop items using SteamCMD. Title, description, preview image, tags and visibility on the
Workshop page are left as they are. Only the files and a change note are updated.

## One-time setup

### 1. Create a saved SteamCMD login

The workflow can't type your password or a Steam Guard code, so it reuses a login that you save
once on your own PC. The account must own Barotrauma and be the owner of the Workshop items.

1. Download SteamCMD for Windows: <https://developer.valvesoftware.com/wiki/SteamCMD#Windows>
   and extract it to e.g. `C:\steamcmd`.
2. Log in once. Enter your password and Steam Guard code when it asks:
   ```powershell
   C:\steamcmd\steamcmd.exe +login YOUR_STEAM_USERNAME +quit
   ```
3. Turn the saved login into a secret value:
   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\steamcmd\config\config.vdf")) | Set-Clipboard
   ```

> `config.vdf` works like a password for your Steam account. Don't commit it or share it.
> If you ever think it has leaked, sign out of all devices from Steam (Account → Manage Steam Guard
> → Deauthorize all other devices) and redo this step.

### 2. Create the GitHub environment and secrets

In the GitHub repo: **Settings → Environments → New environment** named `steam-workshop`.

- **Required reviewers:** add yourself, so every upload waits for your approval.
- **Deployment branches and tags:** optionally limit it to `main` and tags matching `*-v*`.
- **Environment secrets:**
  - `STEAM_USERNAME`: your Steam login name
  - `STEAM_CONFIG_VDF`: the base64 text from step 1.3

## Publishing a mod

1. Bump `modversion`:
   - MaxMats / MediSil: in `patches/<Mod>.toml`, then run `python tools/build.py generate <Mod>`.
   - MorePockets: in `MorePockets/filelist.xml`.
2. Run `python tools/build.py validate` locally (this also checks against your game install) and commit.
3. Either:
   - **Tag it** (the version must match `modversion`). The tag message becomes the Workshop change note:
     ```powershell
     git tag -a MaxMats-v1.1.0 -m "Rebuilt for Barotrauma 1.15.38.1"
     ```
     ```powershell
     git push origin MaxMats-v1.1.0
     ```
     This also creates a GitHub release with the zip.
   - **Or run it by hand:** Actions → *Publish to Steam Workshop* → Run workflow → pick the mod.
4. Approve the deployment when GitHub asks.

## When the login stops working

Steam eventually expires saved logins, and changing your password or Steam Guard settings
invalidates them. The job then fails with a login error. Redo steps 1.2–1.3 and update
`STEAM_CONFIG_VDF`.

## Notes

- The bundle strips `steamworkshopid` and `expectedhash` from `filelist.xml`. The game adds the
  workshop ID itself when it installs a mod. A wrong `expectedhash` makes the mod refuse to load,
  and when it's absent the game skips the check.
- For local testing and in-game publishing, see section A (`tools/link-localmods.ps1`).
