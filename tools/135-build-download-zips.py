#!/usr/bin/env python3
"""#135 — construction des zips de téléchargement, avec essai à blanc obligatoire.

Table de correspondance DÉCIDÉE (#135 c.6650903268, ai-01 05/11) — ce script l'exécute :

- **Cartes numériques** : un zip par langue des PNG du jeu **carré**,
  ``density-0/Fallacies-Web`` (779 × 779), et non du jeu Tarot ``density-0/Fallacies``
  (826 × 1417), que ce script prenait jusqu'au 23/12. La page dit « Déclinées en format
  carré », et l'archive servie depuis le 18/08 vient de ``Fallacies-Web/``.
  Le nombre de faces attendues est DÉRIVÉ du CSV (colonne ``carte`` non vide) —
  jamais codé en dur (#1288 : le compte fait partie du contrat, il bouge avec le CSV).
  **Identité dérivée (11/11, pool #458 c.6788623855)** : chaque fichier PNG est
  joint à une rangée du deck via la colonne ``path`` (code hiérarchique) +
  séparateur **double point** + slug (``text_<lang>`` normalisé). Un PNG qui ne
  correspond à aucune rangée du deck est signalé **nominativement avec son PK
  CSV et son état ``carte``** (arbre pré-#1288 : ``1.2.2..`` = PK 96, retiré du
  deck le 05/09). Un compte juste ne suffit pas : un arbre de 175 dont le deck
  est faux doit rougir.
  Le jeu carré n'a pas de dos : tout PNG du dossier est une face du deck.
- **Manifeste** (``--build``) : ``manifest.json`` + ``manifest.md`` avec tailles
  et sha256 de chaque zip et de chaque fichier, deck dérivé, HEAD du dépôt.
- **Cartes légères** : un zip par langue des PNG de ``density-0/Fallacies-Web-Thumbnails``
  (590 × 590) : les mêmes cartes, même gabarit, rendues plus petit. Ce jeu est dans tout
  arbre de release ; son absence bloque donc ``--build``. (Le script cherchait une
  ``density-1`` qui n'existe plus, et concluait que le paquet disparaissait.)
- **Format** : chaque PNG des deux jeux est carré, et le jeu léger est plus petit que le
  grand. C'est la garde qui aurait vu les faces Tarot.
- **Cartes mentales** : les SVG du DÉPÔT (``Cards/Fallacies/Mindmaps/<lang>/``),
  5 par langue : 3 Fallacies (main + content + links) + 2 Virtues (content + links).

Par défaut : **dry-run** (aucune écriture). ``--build`` écrit les zips et REFUSE
(exit 2) si une entrée manque ou si un compte dévie du CSV — le build réel a lieu
au tag, sur l'arbre de la release finale. ``--self-test`` plante un corpus synthétique
avec des trous connus et exige que CHACUN soit signalé : un instrument qui ne sait pas
rougir ne mesure rien.

Sortie : table lisible (ou ``--json``), exit 0 en dry-run même avec avertissements
(un avertissement du dry-run est une information sur l'arbre, pas un échec).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import struct
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

LANGS = ["ar", "en", "es", "fa", "fr", "pt", "ru", "zh"]

# 5 SVG par langue, sur le modèle mesuré du dépôt (CLAUDE.md §Mindmaps) :
# Fallaces = triplet, Virtues = paire, variante FR-only « cards » hors paquet
# (décision de packaging à part, cf. essai à blanc 2026-11-05).
MINDMAP_PATTERNS = [
    "Fallacies_{lang}.svg",
    "Fallacies_{lang}.content.svg",
    "Fallacies_{lang}.links.svg",
    "Argumentum_Virtues_MindMap_{lang}.content.svg",
    "Argumentum_Virtues_MindMap_{lang}.links.svg",
]

# Dossiers de l'arbre de génération, sous <lang>/ : noms des jeux de cartes
# (KnownCardSets.FallaciesWeb et FallaciesWebThumbnails, CardSetInfo.cs).
CARDS_DIR = "Images/density-0/Fallacies-Web"
LIGHT_DIR = "Images/density-0/Fallacies-Web-Thumbnails"

TAXONOMY_CSV = Path("Cards/Fallacies") / "Argumentum Fallacies - Taxonomy.csv"


def expected_faces(repo: Path) -> int:
    """Faces attendues = lignes du CSV avec 'carte' non vide. Dérivé, jamais en dur."""
    with open(repo / TAXONOMY_CSV, encoding="utf-8-sig") as f:
        return sum(1 for r in csv.DictReader(f) if (r.get("carte") or "").strip())


# Nom d'une carte des deux jeux carrés : « argumentum_fallacies_<path>..<nom>.png ».
# Le convertisseur n'ajoute « _face » que si le document a un dos (ImageFileGenerator.cs,
# ``if (!configDocument.NoBack)``) : c'est le cas du Tarot, pas de ces deux jeux. Un nom en
# « _face » est donc une image d'un autre jeu, et il est refusé. (Aucun nom de carte ne finit
# par « face » dans les 8 langues.)
FACE_RE = re.compile(r"^argumentum_fallacies_(?P<rest>.+)(?<!_face)\.png$")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def derive_deck(repo: Path) -> dict:
    """{path_code: row} pour les lignes 'carte' non vide. Abort sur path dupliqué."""
    deck = {}
    with open(repo / TAXONOMY_CSV, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not (row.get("carte") or "").strip():
                continue
            if "path" not in (reader.fieldnames or []):
                # corpus minimal (compte-seul) : pas de colonne path -> identité non vérifiable
                deck[f"#{row.get('pk') or row.get('PK')}"] = row
                continue
            code = (row.get("path") or "").strip()
            if not code:
                raise SystemExit(f"ABORT: ligne deck PK={row.get('PK')} a carte mais path vide")
            if code in deck:
                raise SystemExit(f"ABORT: deux lignes deck partagent path {code!r} "
                                 f"(PK {deck[code]['PK']} et {row.get('PK')})")
            deck[code] = row
    if not deck:
        raise SystemExit("ABORT: dérivation du deck vide — l'instrument est cassé, pas la donnée")
    return deck


def derive_full_map(repo: Path) -> dict:
    """{path: (PK, carte)} sur TOUTES les lignes — annotation ; le deck reste l'autorité."""
    fm = {}
    with open(repo / TAXONOMY_CSV, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            p = (row.get("path") or "").strip()
            if p and p not in fm:
                fm[p] = (row.get("PK") or row.get("pk") or "?", (row.get("carte") or "").strip())
    return fm


def _annotate(rest: str, full_map) -> str:
    """Identifie le code propre d'un nom de fichier dans le CSV complet (deck ou non)."""
    cands = [p for p in full_map if rest.startswith(p + "..")]
    if not cands:
        return "code CSV inconnu"
    p = max(cands, key=len)
    pk, carte = full_map[p]
    return f"PK {pk} · carte={'vide' if not carte else carte}"


def match_faces(deck: dict, face_names: list, full_map=None, want_slug: dict = None):
    """Joint les noms de fichiers aux codes ``path`` du deck (plus long préfixe ``..``).

    Format mesuré : ``argumentum_fallacies_<path>..<slug>.png`` (double point).
    Retourne (matched, extra, missing, collisions) — extra = [(nom, annotation PK)] ;
    collisions indécidables = le fichier doit rougir, jamais deviner.
    """
    want_slug = want_slug or {}
    full_map = full_map or {}
    homes, extra = {}, []
    for name in face_names:
        rest = FACE_RE.match(name).group("rest")
        cands = [p for p in deck if rest.startswith(p + "..")]
        if not cands:
            extra.append((name, _annotate(rest, full_map)))
            continue
        homes.setdefault(max(cands, key=len), []).append(name)

    matched, collisions = {}, {}
    for p, names in sorted(homes.items()):
        if len(names) == 1:
            matched[p] = names[0]
            continue
        want = want_slug.get(p)

        def _slug_of(n, p=p):
            r = FACE_RE.match(n).group("rest")
            return r[len(p) + 2:] if r.startswith(p + "..") else None
        hit = [n for n in names if want and _slug_of(n) == want]
        if len(hit) == 1:
            matched[p] = hit[0]
            extra.extend((n, _annotate(FACE_RE.match(n).group("rest"), full_map)
                          + " · collision gagnée par le slug")
                         for n in names if n != hit[0])
        else:
            collisions[p] = sorted(names)
    missing = sorted(set(deck) - set(matched))
    return matched, extra, missing, collisions


def png_size(p: Path) -> tuple[int, int] | None:
    """(largeur, hauteur) lues dans l'en-tête ; None si ce n'est pas un PNG."""
    with p.open("rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def survey_cards(tree: Path, lang: str, sub: str) -> dict:
    """Inventorie un jeu de cartes d'une langue. Signale, ne devine pas."""
    d = tree / lang / sub
    pngs = sorted(d.glob("*.png")) if d.is_dir() else []
    named = [p.name for p in pngs if FACE_RE.match(p.name)]
    sizes = {p.name: png_size(p) for p in pngs}
    return {
        "dir": str(d),
        "exists": d.is_dir(),
        "faces": len(pngs),
        "bytes": sum(p.stat().st_size for p in pngs),
        "named_faces": named,
        "unnamed": sorted(set(sizes) - set(named)),
        "not_square": sorted(n for n, wh in sizes.items() if wh is None or wh[0] != wh[1]),
        "widths": sorted({wh[0] for wh in sizes.values() if wh}),
    }


def survey_mindmaps(repo: Path, lang: str) -> dict:
    base = repo / "Cards/Fallacies/Mindmaps" / lang
    present, holes = [], []
    for pat in MINDMAP_PATTERNS:
        p = base / pat.format(lang=lang)
        (present if p.is_file() else holes).append(p.name)
    files = [base / n for n in present]
    return {
        "dir": str(base),
        "present": present,
        "holes": holes,
        "bytes": sum(p.stat().st_size for p in files),
    }


def survey(tree: Path, repo: Path, langs: list[str]) -> dict:
    want = expected_faces(repo)
    deck = derive_deck(repo)
    full_map = derive_full_map(repo)
    cards, light, mind = {}, {}, {}
    for lang in langs:
        c = survey_cards(tree, lang, CARDS_DIR)
        c["expected_faces"] = want
        c["face_delta"] = c["faces"] - want
        cards[lang] = c
        light[lang] = survey_cards(tree, lang, LIGHT_DIR)
        light[lang]["expected_faces"] = want
        light[lang]["face_delta"] = light[lang]["faces"] - want
        mind[lang] = survey_mindmaps(repo, lang)
    return {
        "expected_faces_from_csv": want,
        "deck": deck,
        "full_map": full_map,
        "cards_png": cards,
        "cards_light": light,
        "mindmaps": mind,
    }


def card_failures(c: dict, sub: str, lang: str, s: dict) -> list[str]:
    """Ce qui bloque --build pour UN jeu de cartes d'une langue."""
    where = f"{lang}: {sub}"
    if not c["exists"]:
        return [f"{where} absent"]
    out = []
    if c["face_delta"] != 0:
        out.append(f"{where} : {c['faces']} faces != {c['expected_faces']} attendues (CSV)")
    if c["not_square"]:
        out.append(f"{where} : {len(c['not_square'])} PNG non carrés ou illisibles, "
                   f"dont {c['not_square'][0]}")
    if c["unnamed"]:
        out.append(f"{where} : nom hors du motif des faces : {', '.join(c['unnamed'][:4])}")
    # Identité dérivée (11/11) : jointure path→PNG, annotation PK.
    want_slug = {p: (row.get("text_" + lang) or "").strip().lower().replace(" ", "_")
                 for p, row in s["deck"].items()}
    _m, extra, missing, collisions = match_faces(
        s["deck"], c["named_faces"], s["full_map"], want_slug)
    for name, why in extra:
        out.append(f"{where} : PNG hors deck : {name} ({why})")
    if missing:
        out.append(f"{where} : rangées deck sans PNG : "
                   + ", ".join(missing[:8]) + ("…" if len(missing) > 8 else ""))
    for p, names in sorted(collisions.items()):
        out.append(f"{where} : collision indécidable sur path {p} : {names}")
    return out


def hard_failures(s: dict, langs: list[str]) -> list[str]:
    """Ce qui bloque --build (exit 2). Le dry-run n'échoue pas sur ces points."""
    out = []
    for lang in langs:
        c, lt = s["cards_png"][lang], s["cards_light"][lang]
        out += card_failures(c, CARDS_DIR, lang, s)
        out += card_failures(lt, LIGHT_DIR, lang, s)
        if c["widths"] and lt["widths"] and max(lt["widths"]) >= min(c["widths"]):
            out.append(f"{lang}: le jeu léger ({max(lt['widths'])} px) n'est pas plus petit "
                       f"que le grand ({min(c['widths'])} px)")
        holes = s["mindmaps"][lang]["holes"]
        if holes:
            out.append(f"{lang}: SVG mindmap manquants : {', '.join(holes)}")
    return out


def write_manifest(written: list[Path], s: dict, out: Path, repo: Path) -> None:
    """Tailles + sha256 par zip et par fichier ; comptes dérivés, jamais en dur."""
    import subprocess
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True, cwd=repo).stdout.strip()
    manifest = {
        "repo_head": head,
        "tool": "tools/135-build-download-zips.py",
        "deck_derived": {"faces": s["expected_faces_from_csv"],
                         "join": "CSV colonne path (code hiérarchique) + '..' + slug text_<lang>"},
        "zips": [],
    }
    lines = [f"# Manifeste #135 — HEAD {head}", "",
             f"- faces dérivées du CSV : {s['expected_faces_from_csv']}"]
    for zpath in written:
        per_file = {}
        with zipfile.ZipFile(zpath) as z:
            names = z.namelist()
        # les sources sont les fichiers originaux (zips déjà écrits) : empreintes du zip
        # et de chaque entrée relue depuis le zip (empreinte du contenu compressé = entrée).
        with zipfile.ZipFile(zpath) as z:
            for n in sorted(names):
                per_file[n] = hashlib.sha256(z.read(n)).hexdigest()
        entry = {"zip": zpath.name, "bytes": zpath.stat().st_size,
                 "sha256": sha256_file(zpath), "entries": len(names),
                 "per_file_sha256": per_file}
        manifest["zips"].append(entry)
        lines.append(f"- {zpath.name} : {entry['entries']} fichiers, "
                     f"{entry['bytes']:,} o, sha256 `{entry['sha256'][:16]}…`")
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    (out / "manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_zips(s: dict, tree: Path, repo: Path, langs: list[str], out: Path) -> list[Path]:
    """Écrit les zips. À n'appeler qu'après hard_failures() == []."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for lang in langs:
        for stem, sub in (("Argumentum_Cards_PNG", CARDS_DIR),
                          ("Argumentum_Cards_PNG_light", LIGHT_DIR)):
            zpath = out / f"{stem}_{lang}.zip"
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                for p in sorted((tree / lang / sub).glob("*.png")):
                    z.write(p, arcname=f"{lang}/{p.name}")
            written.append(zpath)
        zpath = out / f"Argumentum_MindMaps_{lang}.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            base = repo / "Cards/Fallacies/Mindmaps" / lang
            for pat in MINDMAP_PATTERNS:
                p = base / pat.format(lang=lang)
                if p.is_file():
                    z.write(p, arcname=f"{lang}/{p.name}")
        written.append(zpath)
    return written


def render(s: dict, langs: list[str]) -> str:
    lines = []
    lines.append(f"Faces attendues (CSV 'carte' non vide) : {s['expected_faces_from_csv']}")
    lines.append("")
    for title, key, sub in (("Cartes numériques", "cards_png", CARDS_DIR),
                            ("Cartes légères", "cards_light", LIGHT_DIR)):
        lines.append(f"## {title} ({sub})")
        lines.append("| langue | faces | attendu | écart | côté (px) | taille |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for lang in langs:
            c = s[key][lang]
            side = ", ".join(map(str, c["widths"])) or "—"
            lines.append(f"| {lang} | {c['faces'] if c['exists'] else 'ABSENT'} "
                         f"| {c['expected_faces']} | {c['face_delta']:+d} | {side} "
                         f"| {c['bytes']:,} o |")
        lines.append("")
    lines.append("## Cartes mentales (SVG du dépôt, 5/langue)")
    lines.append("| langue | présents | manquants | taille |")
    lines.append("|---|---:|---|---:|")
    for lang in langs:
        m = s["mindmaps"][lang]
        lines.append(
            f"| {lang} | {len(m['present'])}/5 | {', '.join(m['holes']) or '—'} | {m['bytes']:,} o |"
        )
    return "\n".join(lines)


def _png(w: int, h: int) -> bytes:
    """Un vrai PNG gris de w × h, pour les corpus de l'essai."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\x80" * w) * h))
            + chunk(b"IEND", b""))


# Deck de l'essai : trois cartes, plus un nœud sans carte (PK 96) dont l'image traîne
# dans les vieux arbres.
_DECK_CSV = ("pk,path,carte,text_fr,text_en\n"
             "70,1.2,1,Préjugé,Prejudice\n"
             "96,1.2.2,,,\n"
             "108,1.2.2.4,1,Appel à la nature,Appeal to nature\n"
             "200,1.3,1,Faux dilemme,False dilemma\n")
_FACES = ["argumentum_fallacies_1.2..préjugé.png",
          "argumentum_fallacies_1.2.2.4..appel_à_la_nature.png",
          "argumentum_fallacies_1.3..faux_dilemme.png"]
_HORS_DECK = "argumentum_fallacies_1.2.2..appel_à_la_nature.png"


def _corpus(root: Path, langs: list[str]) -> tuple[Path, Path]:
    """(arbre, dépôt) sains : les deux jeux carrés et les cinq SVG de chaque langue."""
    repo, tree = root / "repo", root / "tree"
    (repo / TAXONOMY_CSV).parent.mkdir(parents=True)
    (repo / TAXONOMY_CSV).write_text(_DECK_CSV, encoding="utf-8-sig")
    for lang in langs:
        for sub, side in ((CARDS_DIR, 12), (LIGHT_DIR, 9)):
            d = tree / lang / sub
            d.mkdir(parents=True)
            for n in _FACES:
                (d / n).write_bytes(_png(side, side))
        m = repo / "Cards/Fallacies/Mindmaps" / lang
        m.mkdir(parents=True)
        for pat in MINDMAP_PATTERNS:
            (m / pat.format(lang=lang)).write_text("<svg/>")
    return tree, repo


def self_test() -> int:
    """Un corpus sain, puis un défaut planté à la fois — chacun DOIT être signalé,
    dans la langue et le jeu où il est, et nulle part ailleurs."""
    import shutil

    langs = ["en", "fr"]
    fails = []

    def case(name: str, plant, want: list[str]) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="135-selftest-"))
        try:
            tree, repo = _corpus(tmp, langs)
            plant(tree, repo)
            hf = hard_failures(survey(tree, repo, langs), langs)
            for w in want:
                if not any(w in h for h in hf):
                    fails.append(f"{name} : « {w} » n'est PAS signalé : {hf}")
            if any(h.startswith("en") for h in hf):
                fails.append(f"{name} : langue saine signalée à tort : {hf}")
            if not want and hf:
                fails.append(f"{name} : corpus sain signalé à tort : {hf}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def portrait(sub: str):
        def plant(tree: Path, repo: Path) -> None:
            for n in _FACES:
                (tree / "fr" / sub / n).write_bytes(_png(7, 12))
        return plant

    def same_size(tree: Path, repo: Path) -> None:
        for n in _FACES:
            (tree / "fr" / LIGHT_DIR / n).write_bytes(_png(12, 12))

    def drop_light(tree: Path, repo: Path) -> None:
        shutil.rmtree(tree / "fr" / LIGHT_DIR)

    def swap(tree: Path, repo: Path) -> None:
        d = tree / "fr" / CARDS_DIR
        (d / _FACES[2]).unlink()
        (d / _HORS_DECK).write_bytes(_png(12, 12))

    # une face Tarot remise au carré garde son nom : c'est lui qui la dénonce, à compte égal
    def tarot_name(tree: Path, repo: Path) -> None:
        d = tree / "fr" / CARDS_DIR
        (d / _FACES[2]).rename(d / _FACES[2].replace(".png", "_face.png"))

    case("sain", lambda t, r: None, [])
    case("SVG manquant",
         lambda t, r: (r / "Cards/Fallacies/Mindmaps/fr/Fallacies_fr.links.svg").unlink(),
         ["Fallacies_fr.links.svg"])
    case("face manquante", lambda t, r: (t / "fr" / LIGHT_DIR / _FACES[0]).unlink(),
         [f"fr: {LIGHT_DIR} : 2 faces != 3", "sans PNG : 1.2"])
    # même COMPTE que le deck, une carte retirée et une image étrangère : l'identité tranche
    case("image étrangère, compte juste", swap, ["PNG hors deck", "PK 96", "sans PNG : 1.3"])
    case("dos ou planche dans le dossier",
         lambda t, r: (t / "fr" / CARDS_DIR / "card_001.png").write_bytes(_png(12, 12)),
         ["4 faces != 3", "nom hors du motif des faces : card_001.png"])
    case("nom d'un autre jeu, compte juste", tarot_name,
         ["nom hors du motif des faces : argumentum_fallacies_1.3..faux_dilemme_face.png",
          "sans PNG : 1.3"])
    # le défaut du 23/12 : des faces Tarot (portrait) à la place des cartes carrées
    case("faces portrait (grand jeu)", portrait(CARDS_DIR), [f"{CARDS_DIR} : 3 PNG non carrés"])
    case("faces portrait (jeu léger)", portrait(LIGHT_DIR), [f"{LIGHT_DIR} : 3 PNG non carrés"])
    case("PNG illisible",
         lambda t, r: (t / "fr" / CARDS_DIR / _FACES[0]).write_bytes(b"x" * 10),
         ["1 PNG non carrés ou illisibles"])
    case("jeu léger aussi grand que l'autre", same_size, ["n'est pas plus petit"])
    case("jeu léger absent", drop_light, [f"fr: {LIGHT_DIR} absent"])

    # build_zips() sur le corpus sain : zips complets, lisibles, bien nommés, et chaque zip
    # de cartes vient du bon jeu (la taille des images le dit).
    tmp = Path(tempfile.mkdtemp(prefix="135-selftest-"))
    try:
        tree, repo = _corpus(tmp, langs)
        written = build_zips(survey(tree, repo, langs), tree, repo, langs, tmp / "zips")
        want_zips = {}
        for lang in langs:
            faces = sorted(f"{lang}/{n}" for n in _FACES)
            want_zips[f"Argumentum_Cards_PNG_{lang}.zip"] = (faces, 12)
            want_zips[f"Argumentum_Cards_PNG_light_{lang}.zip"] = (faces, 9)
            want_zips[f"Argumentum_MindMaps_{lang}.zip"] = (
                sorted(f"{lang}/{pat.format(lang=lang)}" for pat in MINDMAP_PATTERNS), None)
        names = sorted(p.name for p in written)
        if names != sorted(want_zips):
            fails.append(f"build : zips écrits {names} != {sorted(want_zips)}")
        for zname, (entries, side) in want_zips.items():
            with zipfile.ZipFile(tmp / "zips" / zname) as z:
                if z.testzip():
                    fails.append(f"build : {zname} entrée corrompue")
                if sorted(z.namelist()) != entries:
                    fails.append(f"build : {zname} contenu {sorted(z.namelist())} != {entries}")
                if side and any(z.read(n) != _png(side, side) for n in z.namelist()):
                    fails.append(f"build : {zname} ne vient pas du jeu de {side} px")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for f in fails:
        print(f"SELF-TEST FAIL — {f}")
    if fails:
        return 1
    print("SELF-TEST PASS — dix défauts plantés un à un, chacun signalé dans sa langue et "
          "son jeu ; corpus sain muet ; build_zips() : zips complets, chacun de son jeu")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", help="répertoire Target de l'arbre de génération (ex: bin/Release/net9.0-windows/Target)")
    ap.add_argument("--repo", default=".", help="racine du dépôt (CSV + Mindmaps)")
    ap.add_argument("--langs", default=",".join(LANGS))
    ap.add_argument("--out", default=None, help="répertoire de sortie des zips (build)")
    ap.add_argument("--build", action="store_true", help="écrire les zips (refuse sur entrée manquante)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true", help="corpus synthétiques à trous connus")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    langs = [l.strip() for l in args.langs.split(",") if l.strip()]
    repo = Path(args.repo).resolve()
    tax = repo / TAXONOMY_CSV
    if not tax.is_file():
        # Remarque relecture #2154 : un --repo invalide tombait en FileNotFoundError brut
        # dans expected_faces(). Sortie propre, code 2, message qui nomme l'attendu.
        print(
            f"--repo invalide : {tax} introuvable.\n"
            f"  --repo attend la RACINE du dépôt (celle qui contient {TAXONOMY_CSV.as_posix()}), "
            f"reçu : {args.repo}",
            file=sys.stderr,
        )
        return 2
    if not args.tree:
        print("--tree requis (ou --self-test)", file=sys.stderr)
        return 2
    tree = Path(args.tree).resolve()

    s = survey(tree, repo, langs)
    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print(render(s, langs))

    hf = hard_failures(s, langs)
    if hf:
        print()
        print("## Bloque un --build (le dry-run, lui, rend son verdict) :")
        for h in hf:
            print(f"- {h}")
    if args.build:
        if hf:
            print("BUILD REFUSÉ — entrées manquantes ou comptes en écart (ci-dessus).", file=sys.stderr)
            return 2
        out = Path(args.out or tree.parent / "zips-135").resolve()
        written = build_zips(s, tree, repo, langs, out)
        print()
        for p in written:
            print(f"écrit : {p.name} — {p.stat().st_size:,} o")
        write_manifest(written, s, out, repo)
        print(f"manifeste : {out / 'manifest.json'} (+ manifest.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
