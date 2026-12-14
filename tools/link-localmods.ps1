<#
.SYNOPSIS
  Links mod folders from this repo into Barotrauma's LocalMods folder (as directory junctions),
  so the game loads them straight from the repo and can publish them from its Workshop menu.

.DESCRIPTION
  Junctions don't need admin rights or Windows Developer Mode.
  An existing real folder in LocalMods is never deleted: the script stops and tells you to move it.
  Re-running is safe; existing links are re-pointed at this repo.

  Remove a link with:  Remove-Item "<LocalMods>\MaxMats"
  (removing a junction does not touch the repo folder it points to).

.EXAMPLE
  .\tools\link-localmods.ps1
  .\tools\link-localmods.ps1 -Mods BehaviouralTalents
  .\tools\link-localmods.ps1 -GameDir "D:\SteamLibrary\steamapps\common\Barotrauma"
#>
param(
  [string[]]$Mods = @("MaxMats", "MediSil", "MorePockets"),
  [string]$GameDir = $(if ($env:BAROTRAUMA_DIR) { $env:BAROTRAUMA_DIR } else { "C:\Program Files (x86)\Steam\steamapps\common\Barotrauma" })
)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$localMods = Join-Path $GameDir "LocalMods"
if (-not (Test-Path -LiteralPath $localMods)) { throw "LocalMods not found at $localMods (use -GameDir)" }

foreach ($mod in $Mods) {
  $target = Join-Path $repo $mod
  $link = Join-Path $localMods $mod
  if (-not (Test-Path -LiteralPath (Join-Path $target "filelist.xml"))) { throw "$target has no filelist.xml" }

  $existing = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
  if ($existing) {
    if ($existing.LinkType -in @("Junction", "SymbolicLink")) {
      $existing.Delete()  # removes only the link, never the target's contents
    } else {
      throw "$link is a real folder. Move or back it up first, then re-run."
    }
  }
  New-Item -ItemType Junction -Path $link -Target $target | Out-Null
  Write-Host "linked $link -> $target"
}
