#!/usr/bin/env python3
"""#2812 / A01-26 — copies allegees des illustrations, pour la page d'une fiche.

La vue `_FallacyDetail_Root.cshtml` cherche `images/fallacy/<PK>.png` et `images/virtue/0.png` a cote
d'elle, dans le dossier de l'application ; une fiche sans image prend celle de son groupe le plus
proche. Cet outil les fabrique depuis les illustrations du jeu imprime (`Cards/Fallacies/Assets/`),
nommees par `path`. Elles ne sont pas committees : elles se refont a l'identique, et le depot porte
deja les originaux.

    python tools/2812-a01-26-illustrations.py --out <dossier>     fabrique images/ dans <dossier>
    python tools/2812-a01-26-illustrations.py --check             ne fabrique rien, compte seulement

Un sophisme : l'image est posee sur la couleur de sa famille, celle de la carte, lue dans
`src/styles/entry.css`. Elle se partage ainsi telle quelle sur un reseau, ou la transparence
donnerait un fond noir. La racine des sophismes, sans famille, porte les deux oiseaux du dos des
cartes, sur du blanc. Les vertus n'ont qu'une image pour sept couleurs : elle reste detouree.

Sortie 0 : toutes les cartes du jeu ont leur image. 1 : il en manque. Demande Pillow pour fabriquer.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
FACES = ROOT / "Cards/Fallacies/Assets/Fallacy-front"
ROOT_PICTURE = ROOT / "Cards/Fallacies/Assets/Fallacy-back/birds.png"
VIRTUE = ROOT / "Cards/Fallacies/Assets/Virtues-front/1.1.1.png"
STYLES = ROOT / "DNNPlatform/Portals/1/2sxc/Argumentum/src/styles/entry.css"
SIDE = 640  # deux fois la largeur affichee


def family_colors(css):
    """La couleur de chaque famille, telle que la page l'affiche."""
    found = re.findall(r"\.argu-family-([1-7])\s*\{\s*--argu-color:\s*(#[0-9a-fA-F]{6})", css)
    colors = {int(n): c for n, c in found}
    if sorted(colors) != list(range(1, 8)):
        raise SystemExit(f"couleurs de famille illisibles dans {STYLES.name} : {sorted(colors)}")
    return colors


def plan(rows, files):
    """(a fabriquer, cartes sans image, images sans fiche)."""
    by_path = {r["path"]: r for r in rows}
    todo = [(f, by_path[f[:-4]]) for f in sorted(files) if f.endswith(".png") and f[:-4] in by_path]
    missing = [r["PK"] for r in rows if r["carte"].strip() and r["path"] + ".png" not in files]
    orphans = [f for f in sorted(files) if f.endswith(".png") and f[:-4] not in by_path]
    return todo, missing, orphans


def convert(source, target, color):
    from PIL import Image
    image = Image.open(source).convert("RGBA")
    image.thumbnail((SIDE, SIDE), Image.LANCZOS)
    if color:
        ground = Image.new("RGBA", image.size, color)
        ground.alpha_composite(image)
        image = ground.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT)
    else:
        image = image.quantize(256, method=Image.Quantize.FASTOCTREE)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, "PNG", optimize=True)
    return target.stat().st_size


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="dossier ou ecrire images/")
    group.add_argument("--check", action="store_true", help="compter sans rien ecrire")
    args = parser.parse_args(argv)

    with open(CORPUS, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    todo, missing, orphans = plan(rows, {p.name for p in FACES.iterdir()})
    colors = family_colors(STYLES.read_text(encoding="utf-8"))
    print(f"{len(todo)} images de fiche, 1 de racine, 1 de vertu ; cartes sans image : {missing or 'aucune'} ; "
          f"images sans fiche, laissees de cote : {', '.join(orphans) or 'aucune'}")
    if args.out:
        weight = sum(convert(FACES / f, args.out / "images/fallacy" / f"{row['PK']}.png",
                             colors.get(int(row["path"].split(".")[0]))) for f, row in todo)
        weight += convert(ROOT_PICTURE, args.out / "images/fallacy/0.png", "#ffffff")
        weight += convert(VIRTUE, args.out / "images/virtue/0.png", None)
        print(f"{len(todo) + 2} fichiers ecrits, {weight / 1048576:.1f} Mo")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
