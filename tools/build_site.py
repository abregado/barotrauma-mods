"""Build the GitHub Pages site into site/.

    python tools/build_site.py              # index page + talent viewer (needs the game installed)
    python tools/build_site.py --no-viewer  # index page only

The text for each mod is in tools/site/mods.toml. Name, version, game version and Workshop id are
read from each mod's filelist.xml. The talent viewer is built by tools/talent_viewer.py and embeds
the game's talent icons. CI has no copy of the game, so build the site locally and commit site/;
.github/workflows/pages.yml only publishes it.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "site" / "mods.toml"
OUT = ROOT / "site"
VIEWER = "talent-viewer.html"


def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)


def markdown(text: str) -> str:
    """Paragraphs, '- ' lists, **bold** and *italic*: all the text in mods.toml uses."""
    out: list[str] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if all(ln.startswith("- ") for ln in lines):
            out.append("<ul>" + "".join(f"<li>{inline(ln[2:])}</li>" for ln in lines) + "</ul>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def package(mod_dir: str) -> dict[str, str]:
    root = ET.parse(ROOT / mod_dir / "filelist.xml").getroot()
    return {k: root.get(k, "") for k in ("name", "modversion", "gameversion", "steamworkshopid")}


def mod_card(mod: dict) -> str:
    pkg = package(mod["dir"])
    slug = mod["dir"].lower()
    ws = pkg["steamworkshopid"]
    links = []
    if ws:
        links.append(f'<a class="button" href="https://steamcommunity.com/sharedfiles/filedetails/?id={ws}">Steam Workshop</a>')
    if mod.get("viewer"):
        links.append(f'<a class="button primary" href="{VIEWER}">Open the talent viewer</a>')
    status = f'<p class="status">{inline(mod["status"])}</p>' if mod.get("status") else ""
    return f"""
<section class="mod" id="{slug}">
  <h2>{html.escape(pkg["name"] or mod["dir"])}</h2>
  <p class="tagline">{inline(mod["tagline"])}</p>
  <p class="meta">Version {html.escape(pkg["modversion"])} &middot; built for Barotrauma {html.escape(pkg["gameversion"])}</p>
  {status}
  {markdown(mod["body"])}
  <p class="links">{" ".join(links)}</p>
</section>"""


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: dark; --bg:#0f1418; --card:#172027; --line:#26333d; --text:#dbe4ea; --muted:#8fa1ad; --accent:#4fc3a1; }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); font:16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }}
  main {{ max-width: 860px; margin: 0 auto; padding: 32px 20px 64px; }}
  header h1 {{ margin: 0 0 8px; font-size: 2rem; }}
  header p {{ color: var(--muted); margin: 0 0 12px; }}
  nav a {{ color: var(--accent); margin-right: 14px; text-decoration: none; }}
  .mod {{ background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 20px 24px; margin-top: 24px; }}
  .mod h2 {{ margin: 0; }}
  .tagline {{ margin: 4px 0 0; font-size: 1.1rem; }}
  .meta {{ color: var(--muted); font-size: .9rem; margin: 4px 0 12px; }}
  .status {{ border-left: 3px solid #d9a441; padding: 4px 10px; color: #e8c98a; }}
  li {{ margin: 4px 0; }}
  .links {{ margin-top: 16px; }}
  .button {{ display:inline-block; padding: 8px 14px; border-radius: 6px; border: 1px solid var(--line); color: var(--text); text-decoration:none; margin: 0 8px 8px 0; }}
  .button:hover {{ border-color: var(--accent); }}
  .button.primary {{ background: var(--accent); color: #062018; border-color: var(--accent); font-weight: 600; }}
  footer {{ color: var(--muted); font-size: .85rem; margin-top: 40px; }}
</style>
</head>
<body>
<main>
<header>
  <h1>{title}</h1>
  {intro}
  <nav>{nav}</nav>
</header>
{cards}
<footer>Barotrauma is made by FakeFish and Undertow Games. Talent icons in the viewer are the game's own art.</footer>
</main>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-viewer", action="store_true", help="skip the talent viewer (no game install needed)")
    ap.add_argument("--game-dir", help="passed to tools/talent_viewer.py")
    args = ap.parse_args()

    cfg = tomllib.loads(SRC.read_text(encoding="utf-8"))
    mods = cfg["mod"]
    OUT.mkdir(exist_ok=True)

    nav = " ".join(f'<a href="#{m["dir"].lower()}">{html.escape(package(m["dir"])["name"] or m["dir"])}</a>' for m in mods)
    page = PAGE.format(
        title=html.escape(cfg["site"]["title"]),
        intro=markdown(cfg["site"]["intro"]),
        nav=nav,
        cards="\n".join(mod_card(m) for m in mods),
    )
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"wrote {OUT / 'index.html'}")

    if not args.no_viewer:
        cmd = [sys.executable, str(ROOT / "tools" / "talent_viewer.py"), "--out", str(OUT / VIEWER)]
        if args.game_dir:
            cmd += ["--game-dir", args.game_dir]
        subprocess.run(cmd, check=True)
        viewer = OUT / VIEWER
        text = viewer.read_text(encoding="utf-8")
        back = '<a href="./" style="color:inherit;opacity:.75;font-size:.85rem;text-decoration:none">&larr; All mods</a>\n  '
        if "&larr; All mods" not in text:
            text = text.replace("<h1>Talent tree viewer</h1>", back + "<h1>Talent tree viewer</h1>", 1)
            viewer.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
