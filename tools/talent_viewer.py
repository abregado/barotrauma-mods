#!/usr/bin/env python3
"""Build an interactive talent-tree viewer: build/talent-viewer.html

    python tools/talent_viewer.py [--game-dir DIR] [--out FILE]

Reads the talent trees, talents and English texts of your installed game, then layers each
talent mod in this repo on top (currently BehaviouralTalents), and writes one self-contained
HTML page with both variants. Open it in a browser: hover for tooltips, click to pick talents.

The page embeds the game's own talent icons, so it is written to build/ (gitignored) and must
not be published or committed. Re-run after a game update or after editing the mod's XML.
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402

TEMPLATE = Path(__file__).parent / "talent_viewer.html"
DEFAULT_OUT = build.ROOT / "build" / "talent-viewer.html"
# Mods in this repo that change talents. Each becomes a variant in the viewer.
TALENT_MODS = ["BehaviouralTalents"]
ICON_SIZE = 64
JOB_ORDER = ["captain", "securityofficer", "medicaldoctor", "engineer", "mechanic", "assistant"]

COLORS = {"gui.orange": "#f0a040", "gui.green": "#7fd36b", "gui.red": "#ff6b5b"}


# --------------------------------------------------------------------------- content loading

def entries(filelist: ET.Element, kind: str) -> list[str]:
    return [e.get("file") for e in filelist if build.is_element(e) and e.tag.lower() == kind.lower()]


def resolve(file: str, pkg_dir: Path, game: Path) -> Path:
    file = file.replace("\\", "/")
    if file.startswith("%ModDir%/"):
        return pkg_dir / file[len("%ModDir%/"):]
    return game / file


def children(root: ET.Element, tag: str):
    """Elements named tag at the root, inside <Override>, or inside a list element."""
    for el in root.iter():
        if build.is_element(el) and el.tag.lower() == tag.lower():
            yield el


def load_texts(paths: list[Path], into: dict[str, str]) -> None:
    for p in paths:
        root = build.read_xml(p)
        for el in root:
            if build.is_element(el) and el.text is not None:
                into[el.tag.lower()] = el.text


def raw_xml(el: ET.Element) -> str:
    el = _strip_comments(el)
    ET.indent(el, space="  ")
    return ET.tostring(el, encoding="unicode").strip()


def _strip_comments(el: ET.Element) -> ET.Element:
    out = ET.Element(el.tag, el.attrib)
    out.text, out.tail = el.text, el.tail
    for c in el:
        if build.is_element(c):
            out.append(_strip_comments(c))
    return out


# --------------------------------------------------------------------------- text formatting

MARKUP = re.compile(r"‖color:([^‖]+)‖(.*?)‖end‖", re.S)


def css_color(name: str) -> str:
    name = name.strip().lower()
    if name in COLORS:
        return COLORS[name]
    if re.fullmatch(r"[\d,\s]+", name):
        parts = [p.strip() for p in name.split(",")][:3]
        return f"rgb({','.join(parts)})"
    return "#e6d8a8"


def to_html(text: str) -> str:
    """Escape, then turn the game's ‖color:x‖...‖end‖ markup and newlines into HTML."""
    out, pos = [], 0
    for m in MARKUP.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        out.append(f'<span style="color:{css_color(m.group(1))}">{html.escape(m.group(2))}</span>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out).replace("\n", "<br>")


def text_or_literal(value: str, texts: dict[str, str]) -> str:
    parts = [v.strip() for v in value.split(",")]
    if len(parts) > 1 and all(p.lower() in texts for p in parts):
        return ", ".join(texts[p.lower()] for p in parts)
    return texts.get(value.lower(), value)


def describe(talent: ET.Element, texts: dict[str, str]) -> list[str]:
    lines = []
    for d in talent:
        if not build.is_element(d) or d.tag.lower() != "description":
            continue
        if (d.get("linebreak") or "").lower() == "true" and not d.get("tag"):
            lines.append("")
            continue
        tag = (d.get("tag") or "").lower()
        raw = texts.get(tag)
        if raw is None:
            lines.append(f'<span class="missing">missing text: {html.escape(tag)}</span>')
            continue
        line = to_html(raw)
        for r in d:
            if not build.is_element(r) or r.tag.lower() != "replace":
                continue
            value = text_or_literal(r.get("value", ""), texts)
            color = css_color(r.get("color", "")) if r.get("color") else None
            rep = html.escape(value)
            if color:
                rep = f'<span style="color:{color}">{rep}</span>'
            line = line.replace(html.escape(r.get("tag", "")), rep)
        lines.append(line)
    return lines


# --------------------------------------------------------------------------- icons

class Icons:
    def __init__(self):
        self.sheets: dict[Path, Image.Image] = {}
        self.data: dict[str, str] = {}

    def get(self, icon: ET.Element | None, pkg_dir: Path, game: Path) -> str | None:
        if icon is None or not icon.get("texture"):
            return None
        path = resolve(icon.get("texture"), pkg_dir, game)
        if not path.is_file():
            return None
        if icon.get("sourcerect"):
            x, y, w, h = (int(v) for v in icon.get("sourcerect").split(","))
        elif icon.get("sheetindex"):
            cx, cy = (int(v) for v in icon.get("sheetindex").split(","))
            w, h = (int(v) for v in (icon.get("sheetelementsize") or "128,128").split(","))
            x, y = cx * w, cy * h
        else:
            x = y = 0
            w = h = None
        key = f"{path.name}:{x},{y},{w},{h}"
        if key in self.data:
            return key
        sheet = self.sheets.get(path)
        if sheet is None:
            sheet = self.sheets[path] = Image.open(path).convert("RGBA")
        if w is None:
            w, h = sheet.size
        img = sheet.crop((x, y, x + w, y + h)).resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=82, method=6)
        self.data[key] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        return key


# --------------------------------------------------------------------------- trees

def parse_tree(tree: ET.Element, texts: dict[str, str]) -> dict:
    subtrees = []
    for st in tree:
        if not build.is_element(st) or st.tag.lower() != "subtree":
            continue
        ident = st.get("identifier", "")
        name_id = (st.get("nameidentifier") or f"talenttree.{ident}").lower()
        stages = []
        for opts in st:
            if not build.is_element(opts) or opts.tag.lower() != "talentoptions":
                continue
            items = []
            for o in opts:
                if not build.is_element(o):
                    continue
                if o.tag.lower() == "talentoption":
                    items.append({"talent": o.get("identifier", "").lower()})
                elif o.tag.lower() == "showcasetalent":
                    items.append({
                        "showcase": o.get("identifier", "").lower(),
                        "options": [c.get("identifier", "").lower() for c in o
                                    if build.is_element(c) and c.tag.lower() == "talentoption"],
                    })
            maxc = int(opts.get("maxchosentalents") or 1)
            req = int(opts.get("requiredtalents") or maxc)
            stages.append({"required": req, "max": maxc, "items": items})
        subtrees.append({
            "id": ident,
            "name": texts.get(name_id, ident),
            "type": st.get("type", "specialization").lower(),
            "requires": [r.strip() for r in (st.get("requires") or "").split(",") if r.strip()],
            "blocks": [b.strip() for b in (st.get("blocks") or "").split(",") if b.strip()],
            "stages": stages,
        })
    return {"subtrees": subtrees}


def tree_talents(tree: dict) -> list[str]:
    out = []
    for st in tree["subtrees"]:
        for stage in st["stages"]:
            for it in stage["items"]:
                if "talent" in it:
                    out.append(it["talent"])
                else:
                    out.append(it["showcase"])
                    out.extend(it["options"])
    return out


# --------------------------------------------------------------------------- variants

class Package:
    """Talents/trees/texts as XML elements, with the package dir their paths resolve against."""

    def __init__(self):
        self.talents: dict[str, tuple[ET.Element, Path]] = {}
        self.trees: dict[str, ET.Element] = {}
        self.text_files: list[Path] = []

    def load(self, filelist: ET.Element, pkg_dir: Path, game: Path) -> None:
        for f in entries(filelist, "Talents"):
            for t in children(build.read_xml(resolve(f, pkg_dir, game)), "Talent"):
                self.talents[t.get("identifier", "").lower()] = (t, pkg_dir)
        for f in entries(filelist, "TalentTrees"):
            for t in children(build.read_xml(resolve(f, pkg_dir, game)), "TalentTree"):
                self.trees[t.get("jobidentifier", "").lower()] = t
        for f in entries(filelist, "Text"):
            p = resolve(f, pkg_dir, game)
            if pkg_dir != game or "/English/" in str(p).replace("\\", "/"):
                self.text_files.append(p)


def build_variant(name: str, label: str, layers: list[Package], vanilla_talents: dict,
                  icons: Icons, game: Path) -> dict:
    texts: dict[str, str] = {}
    talents: dict[str, tuple[ET.Element, Path, str]] = {}
    trees: dict[str, ET.Element] = {}
    for i, layer in enumerate(layers):
        load_texts(layer.text_files, texts)
        for ident, (el, pkg_dir) in layer.talents.items():
            source = "vanilla" if i == 0 else ("override" if ident in vanilla_talents else "new")
            talents[ident] = (el, pkg_dir, source)
        trees.update(layer.trees)

    out_talents = {}
    for ident, (el, pkg_dir, source) in talents.items():
        icon = next((c for c in el if build.is_element(c) and c.tag.lower() == "icon"), None)
        out_talents[ident] = {
            "name": texts.get((el.get("nameidentifier") or f"talentname.{ident}").lower(), ident),
            "desc": describe(el, texts),
            "icon": icons.get(icon, pkg_dir, game),
            "tint": el.get("coloroverride"),
            "source": source,
            "xml": raw_xml(el),
        }
    out_trees = {}
    for job in sorted(trees, key=lambda j: JOB_ORDER.index(j) if j in JOB_ORDER else 99):
        out_trees[job] = parse_tree(trees[job], texts)
        out_trees[job]["name"] = texts.get(f"jobname.{job}", job)
    return {"id": name, "label": label, "talents": out_talents, "trees": out_trees}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-dir")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    vanilla = build.load_game(args)
    game = vanilla.dir
    icons = Icons()

    base = Package()
    base.load(build.read_xml(game / "Content" / "ContentPackages" / "Vanilla.xml"), game, game)

    vanilla_variant = build_variant("vanilla", f"Vanilla {vanilla.version}", [base], base.talents, icons, game)
    variants = [vanilla_variant]
    for mod in TALENT_MODS:
        mod_dir = build.ROOT / mod
        fl = build.read_xml(mod_dir / "filelist.xml")
        pkg = Package()
        pkg.load(fl, mod_dir, game)
        v = build_variant(mod.lower(), f"{mod} {fl.get('modversion', '')}".strip(), [base, pkg],
                          base.talents, icons, game)
        # For changed talents, keep vanilla's text so the tooltip can compare.
        for ident, t in v["talents"].items():
            if t["source"] == "override":
                t["vanilla"] = vanilla_variant["talents"][ident]["desc"]
        variants.append(v)

    # Which job each vanilla talent belongs to (by vanilla tree membership).
    vanilla_jobs = {}
    for job, tree in vanilla_variant["trees"].items():
        for ident in tree_talents(tree):
            vanilla_jobs.setdefault(ident, job)

    data = {"game": vanilla.version, "variants": variants, "icons": icons.data, "vanillaJobs": vanilla_jobs}
    page = TEMPLATE.read_text(encoding="utf-8").replace(
        "/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    kb = args.out.stat().st_size // 1024
    print(f"wrote {args.out} ({kb} KiB, {len(icons.data)} icons, variants: "
          f"{', '.join(v['label'] for v in variants)})")


if __name__ == "__main__":
    main()
