# Publishing to the Steam Workshop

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
   - MaxMats / MediSil: in `<Mod>/patches.toml`, then run `python tools/build.py generate <Mod>`.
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
- You can still publish from the game's Workshop menu instead. Copy `dist/<Mod>` (from
  `python tools/build.py bundle`) into `LocalMods/` first.
- To test locally, copy or symlink a mod folder into
  `C:\Program Files (x86)\Steam\steamapps\common\Barotrauma\LocalMods\` and enable it in-game.
  Unsubscribe from the Workshop version first so the two copies don't clash.
