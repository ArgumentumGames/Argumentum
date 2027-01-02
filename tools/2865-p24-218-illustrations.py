#!/usr/bin/env python3
"""#2865 / P24-218 — copies allégées des illustrations, pour la page d'un scénario.

La vue `_ScenarioDetail_Root.cshtml` cherche `images/scenario/<Guid>.png` à côté d'elle, dans le
dossier de l'application : l'illustration de la catégorie d'un scénario — le dos de la carte
imprimée, le même pour les sept catégories — et trois vignettes, `drawer.png`, `smooth-talker.png`
et `quote.png`. Une catégorie montre la sienne ; sans fichier, la carte n'a pas d'image, et un
rôle ou la suggestion s'écrit sans sa vignette. Cet outil les fabrique depuis les illustrations
du jeu imprimé (`Cards/Scenarii/Assets/`) : le Guid d'une catégorie est lu dans l'export suivi, et
le rôle de chaque vignette dans le gabarit de la carte imprimée. Ils ne sont pas commités : ils
se refont à l'identique, et le dépôt porte déjà les originaux.

    python tools/2865-p24-218-illustrations.py --out <dossier>     fabrique images/scenario/ dans <dossier>
    python tools/2865-p24-218-illustrations.py --check             ne fabrique rien, compte seulement

Une catégorie est posée sur du blanc, comme sur la page : une image à transparence, partagée sur
un réseau, y prend un fond noir. Les vignettes restent détourées, elles s'écrivent dans la carte.

Sortie 0 : l'export porte ses 7 catégories, chacune a son illustration, et les trois vignettes
existent. 1 : il en manque. Demande Pillow pour alléger les dos de carte.
"""
import argparse
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "Cards/Scenarii/Assets/Scenario-front"
BACKS = ROOT / "Cards/Scenarii/Assets/Scenario-back"
PRINTED = ROOT / "Cards/Scenarii/Argumentum_Scenarii_Face_fr.json"
EXPORT = (ROOT / "Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc"
          / "2sxcContentExport_Argumentum_Scenarii_0.0.1.xml")
FOLDER = "images/scenario"
SIDE = 576  # deux fois la hauteur affichee (17rem = 272 px)
CATEGORIES = 7  # mesure du 02/01/2027 sur l'export suivi : 7 categories sous la racine
# Le nom de chaque vignette sur la page, par le rôle que lui donne la carte imprimée.
NAMES = {"piocheur": "drawer", "baratineur": "smooth-talker", "suggestion": "quote"}


def icons():
    """{nom sur la page: fichier d'origine}, lu dans le gabarit de la carte imprimée (analyse JSON)."""
    template = json.loads(PRINTED.read_text(encoding="utf-8-sig"))["mustache"]
    found = re.findall(r'<div class="(\w+)"[^>]*>\s*<img src="[^"]*/([\w-]+\.png)"', template)
    roles = {NAMES[role]: FRONT / file for role, file in found if role in NAMES}
    if sorted(roles) != sorted(NAMES.values()):
        raise SystemExit(f"vignettes illisibles dans {PRINTED.name} : {found}")
    return roles


def categories():
    """{titre français: Guid} des catégories de l'export suivi : les filles de la racine, bloc de français.

    Les deux relations y sont des Guid, écrits dans le seul bloc de français : `Category` mène à la
    racine pour une catégorie, à sa catégorie pour une sous-catégorie et pour un scénario, qui est
    le seul à porter aussi `Subcategory`."""
    blocks = [(entity.findtext("Guid").strip().lower(), (entity.findtext("Category") or "").strip().lower(),
               entity.find("Subcategory") is not None, (entity.findtext("Title") or "").strip().casefold())
              for entity in ElementTree.parse(str(EXPORT)).getroot().iter("Entity")
              if (entity.findtext("Language") or "").strip().lower().startswith("fr")]
    roots = {guid for guid, category, _sub, _title in blocks if not category}
    return {title: guid for guid, category, sub, title in blocks if category in roots and not sub}


def plan():
    """(à fabriquer : {cible: source}, catégories sans illustration, illustrations sans catégorie)."""
    labels = categories()
    files = {file.stem[4:].casefold(): file for file in BACKS.glob("img-*.png")}
    todo = {f"{FOLDER}/{labels[label]}.png": file for label, file in sorted(files.items()) if label in labels}
    return todo, sorted(set(labels) - set(files)), sorted(set(files) - set(labels))


def lighten(source, target):
    from PIL import Image
    image = Image.open(source).convert("RGBA")
    image.thumbnail((SIDE, SIDE), Image.LANCZOS)
    ground = Image.new("RGBA", image.size, "#ffffff")
    ground.alpha_composite(image)
    target.parent.mkdir(parents=True, exist_ok=True)
    ground.convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT).save(target, "PNG", optimize=True)
    return target.stat().st_size


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="dossier ou ecrire images/scenario/")
    group.add_argument("--check", action="store_true", help="compter sans rien ecrire")
    args = parser.parse_args(argv)
    todo, missing, orphans = plan()
    roles = icons()
    count = len(todo) + len(missing)
    print(f"{count} catégories à l'export, {len(todo)} illustrations de catégorie, {len(roles)} vignettes ; "
          f"catégories sans illustration : {', '.join(missing) or 'aucune'} ; "
          f"illustrations sans catégorie, laissées de côté : {', '.join(orphans) or 'aucune'}")
    if count != CATEGORIES:
        print(f"l'export porte {count} catégories, pas {CATEGORIES} - remesurer avant de repingler")
    if args.out and count == CATEGORIES and not missing:
        weight = sum(lighten(source, args.out / target) for target, source in todo.items())
        (args.out / FOLDER).mkdir(parents=True, exist_ok=True)
        for name, source in roles.items():
            shutil.copyfile(source, args.out / FOLDER / f"{name}.png")
            weight += source.stat().st_size
        print(f"{len(todo) + len(roles)} fichiers écrits, {weight / 1048576:.1f} Mo")
    return 1 if count != CATEGORIES or missing else 0


if __name__ == "__main__":
    sys.exit(main())
