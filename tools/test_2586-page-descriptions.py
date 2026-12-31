#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat des descriptions de sous-pages (#2586, grain P24-124) — std-lib, hors ligne.

    python tools/test_2586-page-descriptions.py                 # le registre committé tient-il ?
    python tools/test_2586-page-descriptions.py --self-test     # contrôle inverse par mutants
    python tools/test_2586-page-descriptions.py --registry X    # juge une copie (X.csv)

POURQUOI CE FICHIER EXISTE. Le grain P24-124 écrit au dépôt le registre des descriptions
propres aux cinq sous-pages du site (`docs/dnn-localization/page-descriptions.csv`) : la
description de chaque page, dans les 8 langues, qui remplace celle de l'accueil. Ce contrat
épingle le résultat sans base et sans réseau : un défaut de forme, une cellule perdue, une
description recopiée de l'accueil ou un terme divergent du registre EAV rougit.

CE QUI EST ÉPINGLÉ
  1. FORME D'OCTETS : pas de BOM, enregistrements LF (aucun CR), 6 lignes, UTF-8 valide,
     en-tête exact `key,field,fr,en,ru,pt,es,ar,fa,zh`.
  2. RANGÉES : les 5 routes des sous-pages, dans l'ordre des routes sondées le 18/12
     (`tools/2586-seo-sondes.py`), `field` = `Description` pour chacune.
  3. CELLULES : les 40 cellules non vides, sans espace ni saut de ligne ni tabulation en
     bord, sans balise (< >), longueur 40..200 ; la colonne `fr` (source) tient dans
     100..160 caractères.
  4. UNICITÉ : dans chaque langue, les 5 descriptions sont distinctes deux à deux.
  5. ÉCART N12 (le défaut que le grain ferme) : aucune cellule n'égale la description de
     l'accueil de sa langue — les 8 descriptions servies le 18/12, mesurées par la sonde
     (`HOME`, verbatim) — ni l'ancienne description française commune aux 5 sous-pages
     (`OLD_FR_SHARED`, ce que le site servait avant la pose).
  6. TYPOGRAPHIE FRANÇAISE de la colonne `fr` : aucune apostrophe droite U+0027, aucune
     espace simple devant `:` `?` `!` `;`, aucune espace simple juste après `«` ou avant `»`.
     L'espace insécable U+00A0 est la forme retenue (relevé du registre EAV : 425 U+00A0, 0
     U+202F ; 584 apostrophes U+2019 contre 30 droites).
  7. TERMES DU REGISTRE EAV (source de vérité du lexique du site) :
       - `/Règles` porte le titre du jeu « L’école des menteurs » tel que
         `eav-content.csv`, `Game Rule.Title`, le donne dans 6 langues (en, pt, es, ar, fa,
         zh). Le russe porte sa forme fléchie (« Школу лжецов ») : la sous-chaîne exacte n'y
         est pas, et la règle ne s'y applique pas ;
       - en FR, le titre est intégré en phrase (« … dont l’école des menteurs. ») : l’article
         initial d’un titre en casse de phrase passe en minuscule dans l’intérieur de phrase
         (typographie française) — la majuscule de `Game Rule.Title` vaut pour la position
         de titre, pas pour la phrase. Décision déclarée (19/12, contre-revue de la PR) et
         épinglée par la règle 8 : la divergence de casse fr/registre est un choix, pas un
         oubli ;
       - `/Téléchargements` porte le terme « Print and Play » des `Link.Title` du registre,
         dans les 7 langues (en/pt/es le gardent, ru/ar/fa/zh portent leur terme).
  8. L'EMPREINTE sha256[:16] des 5 cellules `fr` : une retouche d'un caractère rougit.

POURQUOI LE REGISTRE EST LU DANS LE BLOB (P24-202, #1460). Le contrat juge le registre tel
qu'il est COMMITTÉ (`git show HEAD:docs/dnn-localization/page-descriptions.csv`), pas le fichier
du checkout : sur un poste où git réécrit les fins de ligne (`core.autocrlf=true`, le défaut de
Git pour Windows), le checkout porte des CRLF là où le blob porte des LF — le contrat rougissait
alors sur la machine, pas sur le dépôt (mesuré le 29/12 sur un poste Windows ; reproduit ici :
checkout réécrit en CRLF, `contrat : ROUGE (1 défaut(s))`, `[bytes] CR`). Le registre EAV est
lu dans son blob lui aussi. `--registry X` juge le fichier X tel quel : une copie en CRLF y
reste rouge (mutant M2), car on juge alors la copie, pas le dépôt.

CONDITION D'EXÉCUTION (câblage `.github/workflows/python-tools-tests.yml`, job
`page-descriptions-contract`) : std-lib seule, hors ligne, aucun artefact ; lit les blobs
committés des deux fichiers du dépôt, `docs/dnn-localization/page-descriptions.csv` et
`docs/dnn-localization/eav-content.csv` ; à défaut (dépôt sans git, fichier absent de HEAD),
les fichiers du dépôt lui-même ; aucun réseau, aucune base, aucun appel payant.

CE QUI N'EST PAS ÉPINGLÉ
  - Le rendu servi : aucune page n'est demandée, aucun réseau. La sonde est
    `tools/2586-seo-sondes.py`, jouée à la main ; la pose est web2.
  - Les 35 cellules traduites une à une (la chaîne #2182 peut les revoir sur contre-revue) ;
    seuls les termes du registre y sont tenus (règle 7) et leur forme (règle 3).
"""
import argparse
import csv
import hashlib
import io
import pathlib
import re
import subprocess
import sys
import tempfile

REGISTRY = "docs/dnn-localization/page-descriptions.csv"
EAV = "docs/dnn-localization/eav-content.csv"

# La racine du dépôt : le banc lit les fichiers du dépôt qu'il accompagne, pas ceux du
# répertoire courant (la CI joue depuis la racine ; un agent, depuis n'importe où).
RACINE = pathlib.Path(__file__).resolve().parent.parent

HEADER = ["key", "field", "fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
LANGS = ["en", "ru", "pt", "es", "ar", "fa", "zh"]
ALL_LANGS = ["fr"] + LANGS
ROUTES = ["/Argumentation", "/Règles", "/Téléchargements", "/Amis", "/Actus"]
FIELD = "Description"

MIN_LEN, MAX_LEN = 40, 200
FR_MIN_LEN, FR_MAX_LEN = 100, 160

# Empreintes sha256[:16] des cellules `fr` (sha256 de l'UTF-8 de la valeur).
FR_PIN = {
    "/Argumentation": "3949c6058e49ec2b",
    "/Règles": "25dd59cb9ee010a6",
    "/Téléchargements": "640b679caccedbb1",
    "/Amis": "46e594f11efa7556",
    "/Actus": "2d9d116eb898b46b",
}

# Descriptions de l'accueil servies le 2026-12-18 (sonde 2586, 48 requêtes, 48 x 200),
# verbatim. Aucune description de sous-page ne doit les reprendre (écart N12).
HOME = {
    "fr": "Argumentum est un jeu de cartes sur l'argumentation et l'apprentissage des arguments fallacieux",
    "en": "Argumentum is a card game about argumentation and learning to spot fallacious arguments",
    "ru": "Argumentum — карточная игра об аргументации, которая учит распознавать софизмы и некорректные аргументы.",
    "pt": "Argumentum é um jogo de cartas sobre argumentação que ensina a reconhecer argumentos falaciosos.",
    "es": "Argumentum es un juego de cartas sobre argumentación que enseña a reconocer argumentos falaces.",
    "ar": "أرغومنتوم لعبة ورق عن الحِجاج وتعلّم اكتشاف الحجج المغالطة.",
    "fa": "آرگومنتوم یک بازی کارتی درباره استدلال\u200cورزی و یادگیری تشخیص استدلال\u200cهای مغالطه\u200cآمیز است.",
    "zh": "Argumentum 是一款卡牌游戏，帮助玩家学习论证，并学会识别谬误论证。",
}

# Ce que les 5 sous-pages servaient en français avant la pose (mesuré le 18/12).
OLD_FR_SHARED = ("Argumentum est un jeu de cartes d'éducation à l'argumentation "
                 "et de découverte des arguments fallacieux")

GAME_TITLE_FR = "L’école des menteurs"
# Langues dont la cellule /Règles porte le titre du registre VERBATIM. Le russe porte sa
# forme fléchie (« включая «Школу лжецов» ») : la sous-chaîne exacte n'y est pas.
TITLE_VERBATIM = ("en", "pt", "es", "ar", "fa", "zh")

QUOTED = re.compile(r"[«“\"]([^»”\"]+)[»”\"]")
FR_PUNCT = ":?!;"


def blob_commite(chemin, racine=None):
    """Les octets de `chemin` tels qu'ils sont COMMITTÉS, pas tels qu'ils sont sur le disque.

    `git show` rend le blob brut : le filtre de smudge (celui qui réécrit les fins de ligne
    à l'écriture du checkout) n'y passe pas. C'est ce qui distingue le dépôt de la machine.

    Rend (octets, motif) : le motif est None quand le blob a été lu, sinon il dit pourquoi
    il ne l'a pas été (pas de dépôt, fichier absent de HEAD…).
    """
    base = pathlib.Path(racine) if racine is not None else RACINE
    fait = subprocess.run(["git", "-C", str(base), "show", "HEAD:" + chemin.replace("\\", "/")],
                           capture_output=True)
    if fait.returncode == 0:
        return fait.stdout, None
    lignes = fait.stderr.decode("utf-8", "replace").strip().splitlines()
    return None, (lignes[-1] if lignes else "git show a échoué (%d)" % fait.returncode)


def registre_defaut(racine=None):
    """Le registre jugé par défaut : (octets, avertissement).

    Les octets sont ceux du blob committé. Si git ne le rend pas (pas de dépôt, fichier
    absent de HEAD), ceux du fichier du dépôt — et l'avertissement le dit, pour que la
    retombée ne passe pas inaperçue.
    """
    brut, motif = blob_commite(REGISTRY, racine)
    if brut is not None:
        return brut, None
    base = pathlib.Path(racine) if racine is not None else RACINE
    return (base / REGISTRY).read_bytes(), (
        f"{REGISTRY} n'a pas pu être lu dans HEAD ({motif}) : le fichier du dépôt est jugé à la place")


def source_eav():
    """Le registre EAV : son blob committé quand il est lisible, sinon le fichier du dépôt.

    Le blob et le fichier ne se distinguent que par les fins de ligne réécrites par git ;
    le csv lit les deux. On préfère le blob : le contrat porte sur ce qui est committé.
    """
    octets, _ = blob_commite(EAV)
    if octets is not None:
        return octets
    return str(RACINE / EAV)


def sha16(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def registry_terms(source):
    """(titre du jeu {lang: valeur}, terme Print and Play {lang: valeur}) lus dans l'EAV.

    `source` : les octets du registre EAV (son blob committé) ou le chemin d'un fichier.

    Lève AssertionError si le registre EAV ne porte plus la source ou s'il porte deux termes
    différents pour le même libellé : le contrat est alors aveugle et doit rougir, pas se taire.
    """
    if isinstance(source, (bytes, bytearray)):
        rows = list(csv.DictReader(io.StringIO(bytes(source).decode("utf-8"), newline="")))
        ou = f"{EAV} (blob)"
    else:
        rows = list(csv.DictReader(open(source, encoding="utf-8", newline="")))
        ou = str(source)
    titles = [r for r in rows
              if r.get("content_type") == "Game Rule" and r.get("field") == "Title"
              and (r.get("fr") or "") == GAME_TITLE_FR]
    assert len(titles) == 1, f"Game Rule.Title « {GAME_TITLE_FR} » : {len(titles)} rangée(s) dans {ou}"
    title = {l: (titles[0].get(l) or "").strip() for l in LANGS}
    for l in LANGS:
        assert title[l], f"Game Rule.Title : la langue {l} est vide dans {ou}"

    pnp_rows = [r for r in rows
                if r.get("content_type") == "Link" and r.get("field") == "Title"
                and "print and play" in (r.get("fr") or "").lower()]
    assert pnp_rows, f"aucun Link.Title « Print and Play » dans {ou}"
    pnp = {}
    for l in LANGS:
        found = set()
        for r in pnp_rows:
            m = QUOTED.search(r.get(l) or "")
            if m:
                found.add(m.group(1).strip())
        assert len(found) == 1, f"Link.Title « Print and Play », langue {l} : {sorted(found)} dans {ou}"
        pnp[l] = found.pop()
    return title, pnp


def typography_problems(key, value):
    """Règle 6 : typographie française de la colonne fr. Liste vide = conforme."""
    problems = []
    for i, ch in enumerate(value):
        if ch == "'":
            problems.append(f"[typo] {key} fr : apostrophe droite U+0027 (position {i})")
        elif ch == " " and i + 1 < len(value) and value[i + 1] in FR_PUNCT:
            problems.append(f"[typo] {key} fr : espace simple avant {value[i + 1]!r} (position {i})")
        elif ch == "«" and i + 1 < len(value) and value[i + 1] == " ":
            problems.append(f"[typo] {key} fr : espace simple après « (position {i})")
        elif ch == "»" and i > 0 and value[i - 1] == " ":
            problems.append(f"[typo] {key} fr : espace simple avant » (position {i})")
    return problems


def check(registry_path=None, eav_path=None, octets=None):
    """Les défauts du registre — liste vide = il tient. Chaque défaut porte sa règle en tête.

    `octets` : les octets du registre à juger. À défaut, le fichier `registry_path` est lu
    tel qu'il est sur le disque (`--registry X`, les mutants de l'auto-test : on juge une
    copie). `eav_path` : un chemin ou des octets ; à défaut, le blob committé de l'EAV.
    """
    problems = []
    if octets is None:
        if registry_path is None:
            raise AssertionError("check : ni octets ni chemin de registre")
        octets = pathlib.Path(registry_path).read_bytes()
    raw = octets
    if raw.startswith(b"\xef\xbb\xbf"):
        problems.append("[bytes] BOM : le registre ne doit pas en porter")
    if b"\r" in raw:
        problems.append("[bytes] CR : enregistrements LF seulement")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return problems + [f"[bytes] UTF-8 invalide : {e}"]
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    if len(lines) != 1 + len(ROUTES):
        problems.append(f"[bytes] {len(lines)} ligne(s) (attendu {1 + len(ROUTES)})")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        return problems + ["[bytes] registre vide"]
    hdr = rows[0]
    if hdr != HEADER:
        return problems + [f"[bytes] en-tête inattendu : {hdr!r}"]
    body = rows[1:]
    for r in body:
        if len(r) != len(HEADER):
            problems.append(f"[bytes] rangée de {len(r)} champ(s) (attendu {len(HEADER)})")
    good = [r for r in body if len(r) == len(HEADER)]
    keys = [r[0] for r in good]
    if keys != ROUTES:
        problems.append(f"[routes] clés {keys!r} (attendu {ROUTES!r})")
    for r in good:
        if r[1] != FIELD:
            problems.append(f"[routes] {r[0]} : field {r[1]!r} (attendu {FIELD!r})")

    title, pnp = registry_terms(eav_path if eav_path is not None else source_eav())
    by_key = {r[0]: r for r in good}
    for key in ROUTES:
        r = by_key.get(key)
        if r is None:
            continue
        for lang in ALL_LANGS:
            v = r[HEADER.index(lang)]
            if not v.strip():
                problems.append(f"[cell] {key} {lang} : cellule vide")
                continue
            if v != v.strip() or v != v.strip(" \u00a0"):
                problems.append(f"[cell] {key} {lang} : espace en bord")
            if any(c in v for c in "\n\r\t"):
                problems.append(f"[cell] {key} {lang} : saut de ligne ou tabulation")
            if "<" in v or ">" in v:
                problems.append(f"[cell] {key} {lang} : balise < >")
            if lang == "fr":
                if not (FR_MIN_LEN <= len(v) <= FR_MAX_LEN):
                    problems.append(f"[len] {key} fr : {len(v)} caractères (attendu {FR_MIN_LEN}..{FR_MAX_LEN})")
                if sha16(v) != FR_PIN[key]:
                    problems.append(f"[fr-pin] {key} fr : empreinte {sha16(v)} (épinglée {FR_PIN[key]})")
                problems.extend(typography_problems(key, v))
            elif not (MIN_LEN <= len(v) <= MAX_LEN):
                problems.append(f"[len] {key} {lang} : {len(v)} caractères (attendu {MIN_LEN}..{MAX_LEN})")
            if v in HOME.values():
                problems.append(f"[n12] {key} {lang} : reprend la description de l'accueil")
            if lang == "fr" and v == OLD_FR_SHARED:
                problems.append(f"[n12] {key} fr : reprend l'ancienne description commune des sous-pages")
        if key == "/Règles":
            # Décision déclarée (19/12) : en phrase, l'article initial du titre passe en
            # minuscule — le « L » majuscule de Game Rule.Title vaut pour une position de
            # titre. Épingle la casse pour qu'un futur retour à la majuscule change les
            # deux ensemble, en connaissance de cause.
            if "l’école des menteurs" not in r[HEADER.index("fr")]:
                problems.append("[term] /Règles fr : le titre en phrase doit porter "
                                "l’article initial en minuscule (« l’école des menteurs »)")
            for lang in TITLE_VERBATIM:
                if title[lang] not in r[HEADER.index(lang)]:
                    problems.append(f"[term] /Règles {lang} : titre du registre absent ({title[lang]!r})")
        if key == "/Téléchargements":
            for lang in LANGS:
                if pnp[lang] not in r[HEADER.index(lang)]:
                    problems.append(f"[term] /Téléchargements {lang} : terme du registre absent ({pnp[lang]!r})")

    for lang in ALL_LANGS:
        vals = [r[HEADER.index(lang)] for r in good if r[HEADER.index(lang)].strip()]
        seen = {}
        for v in vals:
            seen[v] = seen.get(v, 0) + 1
        for v, n in seen.items():
            if n > 1:
                problems.append(f"[unique] {lang} : {n} rangées partagent la même description")
    return problems


def write_rows(rows, bom=False, crlf=False):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n" if crlf else "\n")
    w.writerows(rows)
    raw = buf.getvalue().encode("utf-8")
    return (b"\xef\xbb\xbf" + raw) if bom else raw


def temoin_blob(brut):
    """P24-202 : le registre jugé par défaut est le BLOB committé, pas le fichier du checkout.

    Dépôt jetable : le registre y est committé en LF, puis le fichier du checkout est réécrit
    en CRLF — l'état d'un poste où git réécrit les fins de ligne (`core.autocrlf=true`).
    Attendu : le blob rendu est celui committé, sans CR ; le fichier du checkout, lui, en
    porte (sinon le témoin ne prouve rien). Rend la liste des défauts (vide = il tient).
    """
    defauts = []
    with tempfile.TemporaryDirectory() as td:
        depot = pathlib.Path(td) / "depot"
        depot.mkdir()

        def git(*args):
            fait = subprocess.run(
                ["git", "-C", str(depot), "-c", "core.autocrlf=false",
                 "-c", "user.name=banc", "-c", "user.email=banc@example.invalid",
                 "-c", "commit.gpgsign=false"] + list(args), capture_output=True)
            if fait.returncode != 0:
                defauts.append("témoin du blob : git %s a échoué : %s"
                               % (args[0], fait.stderr.decode("utf-8", "replace").strip()[:200]))
            return fait.returncode == 0

        nom = REGISTRY
        if git("init", "-q"):
            cible = depot / nom
            cible.parent.mkdir(parents=True)
            cible.write_bytes(brut)
            if git("add", nom) and git("commit", "-q", "-m", "registre"):
                cible.write_bytes(brut.replace(b"\n", b"\r\n"))
                if b"\r" not in cible.read_bytes():
                    defauts.append("témoin du blob : le checkout du dépôt jetable ne porte aucun CR "
                                   "— le témoin ne prouve rien")
                lus, avertissement = registre_defaut(depot)
                if avertissement is not None:
                    defauts.append("témoin du blob : %s" % avertissement)
                elif lus != brut:
                    defauts.append("témoin du blob : le registre rendu diffère des octets committés "
                                   "(%d octets lus, %d attendus)" % (len(lus), len(brut)))
    return defauts


def selftest():
    """Chaque mutant doit rougir sur la règle visée ; le fichier sain doit rester vert ;
    le registre jugé par défaut doit être le blob committé, pas le fichier du checkout."""
    failures = []
    raw, avertissement = registre_defaut()
    if avertissement is not None:
        print("avertissement :", avertissement)
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))
    hdr = rows[0]
    col = {name: hdr.index(name) for name in hdr}
    text = raw.decode("utf-8")

    def set_cell(name, key, lang, value):
        out = [list(r) for r in rows]
        for r in out[1:]:
            if r[0] == key:
                r[col[lang]] = value
                return out
        raise AssertionError(f"clé introuvable : {key}")

    def cell(key, lang):
        for r in rows[1:]:
            if r[0] == key:
                return r[col[lang]]
        raise AssertionError(key)

    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "registry.csv"

        def run(name, raw_bytes, expected):
            p.write_bytes(raw_bytes)
            got = check(str(p))
            if not any(g.startswith(expected) for g in got):
                failures.append(f"{name} : attendu {expected}, obtenu {got[:3]}")
            return got

        # Témoin : le registre sain, réécrit par le banc, reste vert.
        p.write_bytes(raw)
        healthy = check(str(p))
        if healthy:
            failures.append(f"témoin sain : {healthy[:3]}")
            return failures

        cases = [
            ("M1 BOM", write_rows(rows, bom=True), "[bytes]"),
            ("M2 CRLF", write_rows(rows, crlf=True), "[bytes]"),
            ("M3 rangée retirée", write_rows(rows[:-1]), "[routes]"),
            ("M4 ordre des routes", write_rows([rows[0], rows[2], rows[1]] + rows[3:]), "[routes]"),
            ("M5 champ faux", write_rows(set_cell("field", "/Amis", "field", "Titre")), "[routes]"),
            ("M6 cellule vide", write_rows(set_cell("vide", "/Amis", "en", "")), "[cell]"),
            ("M7 espace en bord", write_rows(set_cell("bord", "/Actus", "fa", " " + cell("/Actus", "fa"))), "[cell]"),
            ("M8 saut de ligne", write_rows(set_cell("nl", "/Actus", "en", cell("/Actus", "en") + "\n")), "[cell]"),
            ("M9 balise", write_rows(set_cell("html", "/Actus", "pt", "<b>" + cell("/Actus", "pt") + "</b>")), "[cell]"),
            ("M10 trop long", write_rows(set_cell("long", "/Amis", "ru", cell("/Amis", "ru") + " x" * 40)), "[len]"),
            ("M11 fr trop court", write_rows(set_cell("court", "/Actus", "fr", "Trop court.")), "[len]"),
            ("M12 doublon dans une langue", write_rows(set_cell("doublon", "/Actus", "en", cell("/Règles", "en"))), "[unique]"),
            ("M13 description de l'accueil", write_rows(set_cell("accueil", "/Argumentation", "en", HOME["en"])), "[n12]"),
            ("M14 ancienne description fr", write_rows(set_cell("ancienne", "/Règles", "fr", OLD_FR_SHARED)), "[n12]"),
            ("M15 apostrophe droite", write_rows(set_cell("apos", "/Amis", "fr", cell("/Amis", "fr").replace("\u2019", "'"))), "[typo]"),
            ("M16 espace avant deux-points", write_rows(set_cell("colon", "/Actus", "fr", cell("/Actus", "fr").replace("\u00a0:", " :"))), "[typo]"),
            ("M17 titre du jeu en anglais", write_rows(set_cell("titre", "/Règles", "en", cell("/Règles", "en").replace("The school of liars", "School for Liars"))), "[term]"),
            ("M18 terme Print and Play en russe", write_rows(set_cell("pnp-ru", "/Téléchargements", "ru", cell("/Téléchargements", "ru").replace("Распечатай и играй", "самостоятельной печати"))), "[term]"),
            ("M19 terme Print and Play en chinois", write_rows(set_cell("pnp-zh", "/Téléchargements", "zh", cell("/Téléchargements", "zh").replace("打印即玩", "即印即玩"))), "[term]"),
            ("M20 fr retouché d'un caractère", write_rows(set_cell("pin", "/Argumentation", "fr", cell("/Argumentation", "fr") + " ")), "[fr-pin]"),
            # 19/12, contre-revue de la PR : les deux clauses « » de la règle 6 n'avaient
            # pas de mutant (aucune cellule fr ne porte de guillemet). Le span ajouté ne
            # porte qu'UN des deux défauts : « + espace simple, puis insécable avant »
            # (M21) ; insécable après «, puis espace simple avant » (M22).
            ("M21 espace simple après «", write_rows(set_cell("ouv", "/Actus", "fr",
                                                             cell("/Actus", "fr") + " « X\u00a0»")), "[typo]"),
            ("M22 espace simple avant »", write_rows(set_cell("ferm", "/Actus", "fr",
                                                              cell("/Actus", "fr") + " «\u00a0X »")), "[typo]"),
            # 19/12, contre-revue de la PR : la casse du titre intégré en phrase (règle 7,
            # décision déclarée) — retour à la majuscule = rouge sur la règle qui l'épingle.
            ("M23 titre majuscule en phrase", write_rows(set_cell("maj", "/Règles", "fr",
                                                                  cell("/Règles", "fr").replace(
                                                                      "dont l’école", "dont L’école"))), "[term]"),
        ]
        for name, mutant, expected in cases:
            run(name, mutant, expected)

    # P24-202 : un checkout réécrit en CRLF ne doit plus faire rougir le registre committé.
    failures.extend(temoin_blob(raw))
    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=None,
                    help="juge ce fichier tel quel, au lieu du registre committé dans HEAD")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        failures = selftest()
        for line in failures:
            print("FAIL", line)
        print("auto-test :", "VERT (23 mutants + témoin sain + témoin du blob)" if not failures
              else f"ROUGE ({len(failures)})")
        return 1 if failures else 0
    if a.registry:
        found = check(a.registry)
    else:
        brut, avertissement = registre_defaut()
        if avertissement is not None:
            print("avertissement :", avertissement)
        found = check(octets=brut)
    for line in found:
        print("FAIL", line)
    if found:
        print(f"contrat : ROUGE ({len(found)} défaut(s))")
        return 1
    print(f"contrat : VERT ({len(ROUTES)} routes x {len(ALL_LANGS)} langues, "
          f"{len(ROUTES) * len(ALL_LANGS)} cellules)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
