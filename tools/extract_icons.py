#!/usr/bin/env python3
"""Extract the inventory icons of game items to PNGs (reference art for making mod icons).

    python tools/extract_icons.py OUT_DIR ID [ID ...]   [--game-dir DIR]

Each icon is written as OUT_DIR/<identifier>.png at its native size, and a labelled
contact sheet as OUT_DIR/_sheet.png. Items are looked up in vanilla and in every DLC
under <game>/DLC. If an item has no <InventoryIcon>, its <Sprite> is used.

These are the game's own assets. Keep them out of the published mods and out of git
(art/reference/ is gitignored).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402


def index_items(game: Path) -> dict[str, tuple[Path, Path, object]]:
    """identifier -> (package dir, xml path, element) for vanilla + DLC items."""
    out: dict[str, tuple[Path, Path, object]] = {}
    packages = [(game, game / "Content" / "ContentPackages" / "Vanilla.xml")]
    packages += [(d, d / "filelist.xml") for d in sorted((game / "DLC").glob("*")) if (d / "filelist.xml").is_file()]
    for pkg_dir, filelist in packages:
        for entry in build.read_xml(filelist):
            if not build.is_element(entry) or entry.tag.lower() != "item":
                continue
            rel = entry.get("file").replace("%ModDir%/", "")
            xml = (pkg_dir if "%ModDir%" in entry.get("file") else game) / rel
            for el in build.Vanilla._prefabs(build.read_xml(xml)):
                out.setdefault(el.get("identifier", "").lower(), (pkg_dir, xml, el))
    return out


def resolve_texture(game: Path, pkg_dir: Path, xml: Path, tex: str) -> Path:
    if tex.startswith("%ModDir%/"):
        rel, base = tex[len("%ModDir%/"):], pkg_dir
    elif "/" in tex:
        rel, base = tex, game
    else:
        rel, base = tex, xml.parent
    fixed = build.resolve_case(base, rel)
    if fixed is None:
        raise FileNotFoundError(f"{base / rel}")
    return base / fixed


def crop(img: Image.Image, el) -> Image.Image:
    rect = el.get("sourcerect")
    if rect:
        x, y, w, h = (int(float(v)) for v in rect.split(","))
    elif el.get("sheetindex"):
        cx, cy = (int(v) for v in el.get("sheetindex").split(","))
        w, h = (int(v) for v in el.get("sheetelementsize").split(","))
        x, y = cx * w, cy * h
    else:
        return img
    return img.crop((x, y, x + w, y + h))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--game-dir")
    args = ap.parse_args()
    game = build.load_game(args).dir
    items = index_items(game)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tiles = []
    for ident in args.ids:
        if ident.lower() not in items:
            build.fail(f"item {ident!r} not found")
        pkg_dir, xml, el = items[ident.lower()]
        icon = next((c for c in el if build.is_element(c) and c.tag.lower() == "inventoryicon"), None)
        icon = icon if icon is not None else next(c for c in el if build.is_element(c) and c.tag.lower() == "sprite")
        tex = resolve_texture(game, pkg_dir, xml, icon.get("texture"))
        tile = crop(Image.open(tex).convert("RGBA"), icon)
        tile.save(out / f"{ident}.png")
        tiles.append((ident, tile))
        print(f"{ident:30} {tile.width}x{tile.height}  <- {tex.relative_to(game)}")

    # labelled contact sheet, 6 per row, on a mid-grey background
    cell, label, cols = 128, 18, 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * (cell + label)), (70, 70, 70, 255))
    draw = ImageDraw.Draw(sheet)
    for i, (ident, tile) in enumerate(tiles):
        x, y = (i % cols) * cell, (i // cols) * (cell + label)
        t = tile.copy()
        t.thumbnail((cell - 8, cell - 8), Image.NEAREST if max(tile.size) <= 64 else Image.LANCZOS)
        if max(tile.size) <= 64:
            t = tile.resize((tile.width * 2, tile.height * 2), Image.NEAREST)
        sheet.alpha_composite(t, (x + (cell - t.width) // 2, y + (cell - t.height) // 2))
        draw.text((x + 4, y + cell + 2), ident[:20], fill=(235, 235, 235, 255))
    sheet.save(out / "_sheet.png")


if __name__ == "__main__":
    main()
