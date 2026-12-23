#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Proposition -> PR : l'outil hors ligne du chemin d'une proposition (#2457, grain P24-78).

    python tools/2457-p24-78-proposition-pr.py --proposals p.jsonl              # essai à blanc
    python tools/2457-p24-78-proposition-pr.py --proposals p.jsonl --apply --body-out body.md
    python tools/2457-p24-78-proposition-pr.py --list-columns                   # la liste FERMEE

POURQUOI CE FICHIER EXISTE. Le modele du site collaboratif (P24-77,
`docs/dnn/2457-modele-site-collaboratif-2026-12-03.md` §4.5 et §8) fait revenir au depot
toute modification d'une carte proposee sur le site : la proposition franchit le seuil de
votes, s'exporte, et devient une PR. Cet outil est l'etape 4 de ce chemin — il ne parle ni
au site ni a GitHub, il ecrit le CSV et redige le corps de la PR.

CE QU'IL GARANTIT, ET COMMENT
  1. UNE SEULE CELLULE par proposition. Le fichier est relu en OCTETS et decoupe en
     enregistrements (le terminateur CRLF de l'enregistrement n'est pas celui d'une cellule :
     les CSV du corpus portent des LF nus DANS les cellules entre guillemets). Seul le span
     du champ vise est remplace ; le BOM, les CRLF, les LF nus et tous les autres octets sont
     laisses tels quels.
  2. LA VALEUR ACTUELLE. `current_value` est une PHOTOGRAPHIE prise a la soumission. Si le CSV
     ne porte plus exactement cette valeur, la proposition est refusee par son nom : ecrire
     par-dessus une valeur qui a bouge effacerait la correction de quelqu'un d'autre.
  3. UNE COLONNE DE LA LISTE FERMEE. Seuls les champs de contenu y figurent ; une cle, un
     chemin, une famille, un lien, un champ de rendu ou d'impression est refuse avec sa raison
     (renommer une famille casse les cartes ; un lien a ses propres gardes).
  4. TOUT OU RIEN. Une seule proposition refusee et rien n'est ecrit, pour aucun jeu de
     donnees : un demi-ensemble applique est plus difficile a relire qu'un refus.
  5. LE COMPTE DE LIGNES. `git diff --numstat` rend les lignes physiques CHANGEES des
     enregistrements touches, pas toutes celles qu'ils occupent. L'outil le PREDIT par les
     spans (les lignes de chaque enregistrement touche, avant et apres, et leur plus longue
     suite commune), le MESURE sur le fichier entier par un autre algorithme, qui ne sait rien
     des enregistrements, et refuse de conclure si les deux divergent.
  6. UN REFUS DIT SA RAISON. Chaque colonne d'un en-tete reel est soit ecrivable, soit
     refusee avec sa raison (cle, structure, rendu, compteur de longueur, colonne de
     travail), quelle que soit sa casse : `--list-columns --reasons` imprime le compte,
     raison par raison, et nomme toute colonne restee sans raison.
  7. PAS DE « PREMIER GAGNANT ». Une cle portee par plusieurs enregistrements, ou une
     colonne qui apparait plusieurs fois dans l'en-tete, rend la cellule visee ambigue :
     refus nomme. Un doublon NON vise ne bloque pas — il ne rend aucune cellule visee
     ambigue. Et `votes` est un entier : un booleen est refuse (en Python, `True` vaut 1).
  8. LA CLE ET L'ETAT, AVANT TOUTE LECTURE DU CSV. Une proposition sans cle (`pk` vide)
     est refusee par son nom : elle ecrirait dans l'enregistrement qui n'a PAS de cle,
     sans que personne l'ait designe. Une proposition dont l'etat n'est ni absent, ni
     « threshold-reached », ni « open » est refusee : une proposition close, ou dont la
     PR est deja ouverte, n'a plus a etre ecrite. Les deux gardes ont chacune leur cas
     et leur mutant dans la suite (P24-110, 2026-12-10 : l'une n'avait pas de temoin,
     l'autre n'existait pas).
  9. UN ENREGISTREMENT DE PLUSIEURS LIGNES PHYSIQUES S'ECRIT (#2578, 2026-12-19). Le corpus
     en porte : les regles, et une partie des sophismes, ont des sauts de ligne dans leurs
     cellules. Jusqu'ici l'outil comptait toutes les lignes d'un enregistrement touche et
     refusait l'ecriture des qu'une ligne de cet enregistrement ne changeait pas. git ne compte
     que les lignes qui changent, et c'est ce compte-la qu'il annonce.

CE QU'IL NE FAIT PAS
  - Aucune ecriture GitHub, aucun `git` obligatoire (le numstat est imprime s'il est
    disponible, jamais invoque pour decider).
  - Il ne fusionne rien et ne juge pas le seuil : il verifie que la proposition l'a franchi.
  - Le fichier `… Rules - Cards Print and Play.csv` n'est pas une cible : l'enumeration du
    modele est `Fallacies | Virtues | Scenarii | Rules`, et une proposition vise UN jeu.
  - `Scenarii` se cle sur `guid`, sa derniere colonne (posee par P24-122, #2581) : le modele
    et l'export appellent cette cle `ScenarioGuid` — deux noms pour une meme valeur. Si la
    colonne manque de l'en-tete, ce jeu est refuse par son nom, avec la raison.

Usage :
  --proposals F     propositions, une par ligne (JSONL) ; voir FIELDS ci-dessous
  --apply           ecrit ; sans ce drapeau, essai a blanc (rien n'est touche)
  --body-out F      ecrit le corps de la PR (francais) dans F
  --open-prs F      JSON {"open": ["Fallacies", ...]} : refuse un jeu qui a deja une PR ouverte
  --min-votes N     seuil (defaut 5 : arbitrage owner du 2026-12-04)
  --repo P          racine du depot (defaut : deduite de l'emplacement de ce fichier)
  --list-columns    imprime la liste fermee des colonnes ecrivables, et sort
  --reasons         avec --list-columns : le statut des colonnes de l'en-tete REEL
  --self-test       rejoue les controles internes sur une fixture jetable, et sort

Codes de sortie : 0 = rien a refuser (ecrit si --apply) ; 2 = refus nomme, rien ecrit ;
1 = panne d'instrument (entree illisible, verification interne en echec).
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import subprocess
import sys
import tempfile

BOM = b"\xef\xbb\xbf"

# ---------------------------------------------------------------- jeux de donnees
# Le chemin est relatif a la racine du depot. `key` est la cle de jointure du modele (§5).
DATASETS = {
    "Fallacies": {
        "path": "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv",
        "key": "PK",
    },
    "Virtues": {
        "path": "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv",
        "key": "pk",
    },
    "Scenarii": {
        "path": "Cards/Scenarii/Argumentum Scenarii - Cards.csv",
        "key": "guid",
    },
    "Rules": {
        "path": "Cards/Rules/Argumentum Rules - Cards.csv",
        "key": "pk",
    },
}

LATIN = ("fr", "en", "ru", "pt", "ar", "es", "zh", "fa")

# Liste FERMEE des colonnes ecrivables (§4.5 : « l'outil refuse tout nom hors liste »).
# Elle se construit ici, en clair : elle ne se deduit JAMAIS de l'en-tete du fichier, sinon
# une colonne ajoutee plus tard entrerait dans le perimetre sans que personne le decide.
EDITABLE = {
    "Fallacies": tuple(
        [f"text_{l}" for l in LATIN]
        + [f"desc_{l}" for l in LATIN]
        + [f"example_{l}" for l in LATIN]
        + [
            "example_en_bis",
            "nom_vulgarisé",
            "Latin",
            "Simple_name_en",
            "proverbe",
            "exemple politique",
            "political_example_en",
        ]
    ),
    "Virtues": tuple(
        [f"title_{l}" for l in LATIN]
        + [f"description_{l}" for l in LATIN]
        + [f"remark_{l}" for l in LATIN]
    ),
    "Scenarii": tuple(
        [
            # fr : les colonnes nues du fichier
            "titre",
            "baratineur",
            "piocheur",
            "contexte",
            "enjeu",
            "suggestion",
            # en : colonnes nues aussi (titre/contexte/issue sans suffixe)
            "title",
            "smoothTalker",
            "drawer",
            "context",
            "issue",
            "suggestion_en",
        ]
        + [f"{base}_{l}" for l in ("ru", "pt", "ar", "es", "zh", "fa")
           for base in ("title", "smoothTalker", "drawer", "context", "issue", "suggestion")]
    ),
    "Rules": tuple(["Text"] + [f"Text_{l}" for l in LATIN if l != "fr"]),
}

# Colonnes refusees, avec leur raison. Elles existent dans les en-tetes ; les nommer evite
# qu'un refus se lise comme « colonne inconnue » alors qu'elle est connue et hors perimetre.
STRUCTURAL = {
    "PK": "cle de jointure",
    "pk": "cle de jointure",
    "guid": "cle de jointure",
    "path": "chemin positionnel : une insertion decale tout",
    "decimal_path": "chemin derive",
    "decimal_path_padded": "chemin derive",
    "depth": "profondeur derivee",
    "depth_max4": "profondeur derivee",
    "carte": "appartenance au paquet : structurel",
    "card": "appartenance au paquet : structurel",
    "état": "etat editorial de la taxonomie",
    "update": "estampille d'edition",
    "locked": "verrou d'edition",
    "KIDZ": "selection d'edition",
    "coordonnées": "position sur la planche imprimee",
    "CCby": "licence",
    "print_and_play": "selection d'impression",
    "print_&_play_fevrier_2022": "selection d'impression",
    "edition_fevrier_2022": "selection d'impression",
    "édition février 2022": "selection d'impression",
    "variant_class": "selection de variante",
    "image": "rendu",
    "shape": "rendu",
    "svg_color": "rendu",
    "svg_illustration": "rendu",
    "+liens transverses": "liens transverses : graphe du corpus",
    "type lien transverse": "liens transverses : graphe du corpus",
}

# Colonnes connues, hors perimetre, qui ne sont ni cle, ni structure, ni rendu. Les nommer
# evite le refus « colonne inconnue » pour une colonne que le fichier porte depuis toujours.
# - travail : notes et annotations d'edition, lues par aucun gabarit. Decision de
#   coordination du 2026-12-09 pour `Remarques` et `latin1` ; `niveau` est de meme nature.
# - compteurs : formules `= int(len(<colonne de texte>))` du tableur d'origine, valeurs
#   figees dans le CSV (docs/investigations/2026-05-01-formulas-per-spreadsheet.md).
WORK_REASON = "colonne de travail, hors du contenu publie"
COUNTER_REASON = "compteur de longueur, derive d'une colonne de texte"
WORK_COLUMNS = ("niveau", "Remarques", "latin1")
COUNTER_COLUMNS = ("LTfr", "Lfr115", "Lxfr145", "LTen", "Len115", "Lxen145")
STRUCTURAL.update({c: WORK_REASON for c in WORK_COLUMNS})
STRUCTURAL.update({c: COUNTER_REASON for c in COUNTER_COLUMNS})


FAMILY_REASON = "structure de famille : un renommage casse les gabarits et les cartes"


def structural_reason(column: str) -> str | None:
    """Raison du refus structurel, ou None si la colonne n'est pas connue comme structurelle."""
    if column in STRUCTURAL:
        return STRUCTURAL[column]
    if column.startswith("crossLink_"):
        return "lien transverse : graphe du corpus, jamais une cellule de texte"
    if column.startswith("AIF_"):
        return "annotation AIF : graphe du corpus"
    if column.startswith(("link_", "link")):
        if column in ("link_fr", "link_en", "link_ru", "link_pt", "link_ar", "link_es", "link_zh", "link_fa"):
            return "lien : URL servie, avec ses propres gardes"
    # La casse des en-tetes n'est pas uniforme : `family_fr_camelcase` et `Family_ru` sont
    # la meme structure. La regle lit donc le nom SANS sa casse — sinon une colonne de
    # famille tombe dans « colonne inconnue », le message que ce dictionnaire evite.
    if column.lower().startswith(("family_", "subfamily_", "subsubfamily_",
                                 "category_", "subcategory_")):
        return FAMILY_REASON
    if column in ("Famille", "Famille_camelCase", "Sous-Famille", "Soussousfamille",
                  "Family", "Subfamily", "Subsubfamily", "family_fr_camelcase",
                  "catégorie", "sous-catégorie", "category", "subcategory"):
        return FAMILY_REASON
    return None


# ---------------------------------------------------------------- CSV en octets
class Record:
    """Un enregistrement : ses bornes, son terminateur, et les spans de ses cellules."""

    __slots__ = ("start", "end", "term_len", "cells")

    def __init__(self, start, end, term_len, cells):
        self.start = start
        self.end = end
        self.term_len = term_len
        self.cells = cells


def scan(raw: bytes) -> list[Record]:
    """Decoupe en enregistrements et en spans de cellules, sans decoder le contenu.

    Le guillemet n'ouvre une cellule qu'en DEBUT de cellule : un guillemet isole au milieu
    d'un champ nu reste un octet de contenu (et le fichier n'en porte pas — la garde de
    forme le verifie plus bas). Dans une cellule entre guillemets, une virgule et un saut
    de ligne sont du CONTENU : c'est ce qui distingue ce corpus d'un CSV « plat ».
    """
    records: list[Record] = []
    i = 0
    n = len(raw)
    rec_start = 0
    cell_start = 0
    cells: list[tuple[int, int]] = []
    in_quotes = False
    while i < n:
        b = raw[i]
        if in_quotes:
            if b == 0x22:  # "
                if i + 1 < n and raw[i + 1] == 0x22:  # "" -> guillemet echappe
                    i += 2
                    continue
                in_quotes = False
                i += 1
                continue
            i += 1
            continue
        if b == 0x22 and i == cell_start:
            in_quotes = True
            i += 1
            continue
        if b == 0x2C:  # ,
            cells.append((cell_start, i))
            cell_start = i + 1
            i += 1
            continue
        if b == 0x0D and i + 1 < n and raw[i + 1] == 0x0A:
            cells.append((cell_start, i))
            records.append(Record(rec_start, i, 2, cells))
            i += 2
            rec_start = i
            cell_start = i
            cells = []
            continue
        if b == 0x0A:
            cells.append((cell_start, i))
            records.append(Record(rec_start, i, 1, cells))
            i += 1
            rec_start = i
            cell_start = i
            cells = []
            continue
        i += 1
    if rec_start < n:
        cells.append((cell_start, n))
        records.append(Record(rec_start, n, 0, cells))
    if in_quotes:
        raise ValueError("guillemet non ferme : le fichier n'est pas lisible en toute securite")
    return records


def decode_cell(raw: bytes, span: tuple[int, int]) -> str:
    s, e = span
    chunk = raw[s:e]
    if len(chunk) >= 2 and chunk[0] == 0x22 and chunk[-1] == 0x22:
        chunk = chunk[1:-1].replace(b'""', b'"')
    return chunk.decode("utf-8")


def encode_cell(value: str) -> bytes:
    b = value.encode("utf-8")
    if any(ch in b for ch in (b",", b'"', b"\r", b"\n")):
        return b'"' + b.replace(b'"', b'""') + b'"'
    return b


def physical_line_index(raw: bytes) -> list[int]:
    """Pour chaque enregistrement, le numero de sa PREMIERE ligne physique (0-indexe)."""
    out = []
    line = 0
    pos = 0
    for rec in scan(raw):
        out.append(line)
        segment = raw[rec.start:rec.end]
        line += segment.count(b"\n") + (1 if rec.term_len == 2 else 0) + (1 if rec.term_len == 1 else 0)
        # un CRLF compte pour un seul saut ; segment.count(b"\n") compte deja son LF
        if rec.term_len == 2:
            line -= 1
        pos = rec.end + rec.term_len
    return out


# ---------------------------------------------------------------- propositions
REQUIRED = ("dataset", "pk", "column", "current_value", "proposed_value", "reason")


class Refus(Exception):
    """Un refus nomme : la proposition, et la raison. Rien n'est ecrit."""


def load_proposals(path: str) -> list[dict]:
    props = []
    with open(path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{lineno} : JSON invalide ({exc.msg})")
            if not isinstance(obj, dict):
                raise ValueError(f"{path}:{lineno} : une proposition doit etre un objet")
            missing = [f for f in REQUIRED if f not in obj]
            if missing:
                raise ValueError(f"{path}:{lineno} : champs manquants {', '.join(missing)}")
            obj["_line"] = lineno
            props.append(obj)
    return props


def label(p: dict) -> str:
    return f"{p.get('dataset', '?')} pk={p.get('pk', '?')} colonne={p.get('column', '?')}"


# ---------------------------------------------------------------- plan
def plan(props: list[dict], repo: str, min_votes: int, open_prs: set[str]):
    """Verifie chaque proposition contre les octets du CSV. Ne rien ecrire ici."""
    refus: list[str] = []
    by_dataset: dict[str, list[dict]] = {}
    for p in props:
        ds = p["dataset"]
        if ds not in DATASETS:
            refus.append(f"REFUS {label(p)} : jeu inconnu (connus : {', '.join(DATASETS)})")
            continue
        # Une cle vide ne designe personne. Sans ce refus, elle trouve par accident
        # l'enregistrement dont la cellule de cle est vide, et ecrit dedans (constat 8.2
        # de la contre-revue po-2023 du 2026-12-09, c.7549338376).
        if not str(p["pk"]).strip():
            refus.append(f"REFUS {label(p)} : cle vide — la proposition ne designe "
                         f"aucun enregistrement")
            continue
        votes = p.get("votes", 0)
        # `bool` est une sous-classe d'int : sans ce cas, `true` vaudrait 1 vote.
        if isinstance(votes, bool) or not isinstance(votes, int):
            refus.append(f"REFUS {label(p)} : « votes » doit etre un entier")
            continue
        if votes < min_votes:
            refus.append(f"REFUS {label(p)} : {votes} vote(s), seuil {min_votes} non franchi")
            continue
        # Un etat PREVU par le modele, mais ou la proposition n'a plus a s'ecrire (close,
        # rejetee, PR deja ouverte), se dit « non proposable » : « inattendu » laissait croire
        # a une valeur hors modele (P24-115, lecture du merger de #2575, c.7575111767).
        if p.get("state") not in (None, "threshold-reached", "open"):
            refus.append(f"REFUS {label(p)} : etat « {p.get('state')} » non proposable "
                         f"(acceptes : open, threshold-reached, sans etat)")
            continue
        if ds in open_prs:
            refus.append(f"REFUS {label(p)} : une PR CSV est deja ouverte sur {ds} "
                         f"(une seule a la fois, AGENTS.md §4)")
            continue
        if p["column"] in EDITABLE[ds]:
            by_dataset.setdefault(ds, []).append(p)
            continue
        reason = structural_reason(p["column"])
        if reason:
            refus.append(f"REFUS {label(p)} : colonne hors perimetre ({reason})")
        else:
            refus.append(f"REFUS {label(p)} : colonne inconnue de la liste fermee "
                         f"(voir --list-columns {ds})")
    if refus:
        raise Refus("\n".join(refus))

    # le meme triplet ne peut porter qu'une proposition ouverte (§5)
    seen: dict[tuple[str, str, str], dict] = {}
    for ds, items in by_dataset.items():
        for p in items:
            triplet = (ds, str(p["pk"]), p["column"])
            if triplet in seen:
                refus.append(f"REFUS {label(p)} : deux propositions sur la meme cellule "
                             f"(ligne {seen[triplet]['_line']} et ligne {p['_line']})")
                continue
            seen[triplet] = p
    if refus:
        raise Refus("\n".join(refus))

    plans = []
    for ds, items in by_dataset.items():
        path = os.path.join(repo, DATASETS[ds]["path"])
        raw = open(path, "rb").read()
        bom = raw.startswith(BOM)
        body = raw[len(BOM):] if bom else raw
        records = scan(body)
        header = [decode_cell(body, c) for c in records[0].cells]
        key_col = DATASETS[ds]["key"]
        if key_col not in header:
            raise Refus(f"REFUS {ds} : la cle « {key_col} » n'est pas dans l'en-tete du fichier "
                        f"— le jeu n'est pas joignable tant qu'elle manque")
        if header.count(key_col) > 1:
            raise Refus(f"REFUS {ds} : la colonne de cle « {key_col} » apparait "
                        f"{header.count(key_col)} fois dans l'en-tete — la jointure "
                        f"est ambigue")
        ki = header.index(key_col)
        # TOUTES les occurrences de chaque cle : une cle portee par deux enregistrements
        # ne doit pas aller en silence au premier.
        keys_at: dict[str, list[int]] = {}
        for ridx in range(1, len(records)):
            rec = records[ridx]
            if ki >= len(rec.cells):
                continue
            keys_at.setdefault(decode_cell(body, rec.cells[ki]), []).append(ridx)
        changes: list[dict] = []
        for p in items:
            col = p["column"]
            if header.count(col) > 1:
                refus.append(f"REFUS {label(p)} : colonne dupliquee dans l'en-tete "
                             f"({header.count(col)} occurrences) — la cellule visee est "
                             f"ambigue")
                continue
            if col not in header:
                refus.append(f"REFUS {label(p)} : colonne absente de l'en-tete")
                continue
            ci = header.index(col)
            hits = keys_at.get(str(p["pk"]), [])
            if len(hits) > 1:
                refus.append(f"REFUS {label(p)} : cle dupliquee dans le CSV ({len(hits)} "
                             f"enregistrements la portent) — l'enregistrement vise est "
                             f"ambigu")
                continue
            if not hits:
                refus.append(f"REFUS {label(p)} : cle absente du CSV")
                continue
            ridx = hits[0]
            rec = records[ridx]
            if ci >= len(rec.cells):
                refus.append(f"REFUS {label(p)} : enregistrement trop court pour cette colonne "
                             f"({len(rec.cells)} cellules)")
                continue
            span = rec.cells[ci]
            actual = decode_cell(body, span)
            if actual != p["current_value"]:
                refus.append(f"REFUS {label(p)} : la valeur actuelle n'est plus celle de la "
                             f"proposition (CSV {len(actual)} car., proposition "
                             f"{len(p['current_value'])} car.)")
                continue
            if p["proposed_value"] == actual:
                refus.append(f"REFUS {label(p)} : valeur proposee identique a l'actuelle")
                continue
            changes.append({"p": p, "ridx": ridx, "ci": ci, "span": span, "actual": actual})
        if refus:
            continue
        plans.append({"dataset": ds, "path": path, "raw": raw, "bom": bom, "body": body,
                      "records": records, "header": header, "changes": changes})
    if refus:
        raise Refus("\n".join(refus))
    return plans


def apply_plan(pl: dict) -> tuple[bytes, dict]:
    """Applique les changements par span, du plus lointain au plus proche. Rend (octets, plan)."""
    body = pl["body"]
    changes = pl["changes"]
    expected = {(c["ridx"], c["ci"]): c["p"]["proposed_value"] for c in changes}
    ops = [(c["span"][0], c["span"][1], encode_cell(c["p"]["proposed_value"]), c) for c in changes]
    ops.sort(key=lambda o: o[0], reverse=True)
    out = body
    for s, e, new, _c in ops:
        out = out[:s] + new + out[e:]
    after = (BOM if pl["bom"] else b"") + out
    verify(pl["raw"], after, expected, expected_bom=pl["bom"])
    return after, expected


def verify(before: bytes, after: bytes, expected: dict, expected_bom: bool) -> None:
    """Verificateur INDEPENDANT de l'ecriture : relit les deux fichiers en octets.

    Il ne sait rien de la facon dont `after` a ete produit. Il exige : le meme BOM, le meme
    nombre d'enregistrements, le meme nombre de cellules par enregistrement, les memes
    terminateurs, et EXACTEMENT les cellules attendues differentes.
    """
    bom_before = before.startswith(BOM)
    bom_after = after.startswith(BOM)
    if bom_after != bom_before or bom_after != expected_bom:
        raise AssertionError("le BOM a change")
    bb = before[len(BOM):] if bom_before else before
    ba = after[len(BOM):] if bom_after else after
    rb = scan(bb)
    ra = scan(ba)
    if len(rb) != len(ra):
        raise AssertionError(f"nombre d'enregistrements : {len(rb)} -> {len(ra)}")
    diffs = 0
    for i, (x, y) in enumerate(zip(rb, ra)):
        if x.term_len != y.term_len:
            raise AssertionError(f"enregistrement {i} : terminateur {x.term_len} -> {y.term_len}")
        if len(x.cells) != len(y.cells):
            raise AssertionError(f"enregistrement {i} : {len(x.cells)} -> {len(y.cells)} cellules")
        for j, (cx, cy) in enumerate(zip(x.cells, y.cells)):
            vx = decode_cell(bb, cx)
            vy = decode_cell(ba, cy)
            if vx == vy:
                continue
            diffs += 1
            if expected.get((i, j)) != vy:
                raise AssertionError(f"cellule ({i},{j}) modifiee hors plan : {vy[:40]!r}")
    if diffs != len(expected):
        raise AssertionError(f"{diffs} cellule(s) modifiee(s) pour {len(expected)} attendue(s)")


def line_account(pl: dict, after: bytes) -> dict:
    """Predire le compte de `git diff --numstat`, puis le mesurer sur le fichier entier.

    La PREDICTION vient des spans : pour chaque enregistrement touche, ses lignes physiques
    avant et apres, et la longueur de leur plus longue suite commune. git ne compte que les
    lignes qui ne se retrouvent pas : dans un enregistrement de plusieurs lignes physiques
    dont une seule change, il en compte UNE (#2578 — le compte « toutes les lignes de
    l'enregistrement » ne pouvait pas tomber juste, et refusait l'ecriture).

    La MESURE est la meme grandeur sur le fichier ENTIER, par un autre algorithme (Myers),
    qui ne sait ni ce qu'est un enregistrement, ni ce qu'est un span. Les deux doivent tomber
    juste — c'est ce qui autorise a publier « `git diff --numstat` rend N/M ».

    Aucune des deux n'est la diff de `difflib` : elle n'est pas minimale des que des lignes se
    repetent, et son compte n'est alors pas celui de git.

    Les deux comptes sont egaux des qu'un SEUL enregistrement est touche (une fois le prefixe et
    le suffixe communs retires, le minimum du fichier entier est celui de l'enregistrement), et
    le restent dans un lot de plusieurs tant que les lignes changees ne se repondent pas d'un
    enregistrement a l'autre. Sinon l'alignement du fichier entier REUTILISE une ligne interne
    de la cellule de l'un pour celle d'un autre : git compterait moins que la somme des comptes
    par enregistrement. Annoncer cette somme serait un faux compte — le lot est refuse, et les
    memes propositions une par une passent.
    """
    before = pl["raw"]
    bom_b = before.startswith(BOM)
    bom_a = after.startswith(BOM)
    body_b = before[len(BOM):] if bom_b else before
    body_a = after[len(BOM):] if bom_a else after
    records_before = scan(body_b)
    records_after = scan(body_a)
    touched = sorted({c["ridx"] for c in pl["changes"]})
    removed = added = 0
    for r in touched:
        was = _record_lines(body_b, records_before[r])
        now = _record_lines(body_a, records_after[r])
        common = _common_lines(was, now)
        removed += _phys_lines(body_b, records_before[r]) - common
        added += _phys_lines(body_a, records_after[r]) - common
    m_removed, m_added = _measure_lines(before, after)
    if (removed, added) != (m_removed, m_added):
        msg = (f"compte de lignes : spans {removed}/{added}, diff du fichier "
               f"{m_removed}/{m_added}")
        if len(touched) > 1:
            msg += (" ; plusieurs enregistrements touches : une ligne interne de la cellule de "
                    "l'un egale une ligne d'un autre, le compte du lot n'est pas la somme des "
                    "comptes — proposez-les un par un")
        raise AssertionError(msg)
    return {"removed": removed, "added": added, "records": len(touched)}


def _phys_lines(body: bytes, rec: Record) -> int:
    """Lignes physiques occupees par un enregistrement, terminateur compris.

    Un LF nu DANS une cellule entre guillemets est du contenu, mais git le compte comme une
    ligne : c'est pour cela que le compte de lignes ne se deduit pas du nombre d'enregistrements.
    """
    return len(_record_lines(body, rec))


def _record_lines(body: bytes, rec: Record) -> list[bytes]:
    """Les lignes physiques d'un enregistrement, sans leurs LF.

    Une ligne physique se ferme a chaque LF, qu'il soit celui d'un CRLF d'enregistrement ou un
    LF nu DANS une cellule entre guillemets : c'est la ligne de git. Un enregistrement sans
    terminateur ferme sa derniere ligne sur sa fin.
    """
    return _file_lines(body[rec.start:rec.end + rec.term_len])


def _file_lines(raw: bytes) -> list[bytes]:
    """Les lignes physiques d'un fichier, sans leurs LF : la ligne de git, rien d'autre."""
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return lines


def _common_lines(was: list, now: list) -> int:
    """Longueur de la plus longue suite commune de deux listes de lignes (exacte).

    Programme dynamique, en O(len(was) * len(now)) une fois le prefixe et le suffixe communs
    retires. C'est ce que git laisse en place : il retire le reste des premieres et ajoute le
    reste des secondes.
    """
    p = 0
    while p < len(was) and p < len(now) and was[p] == now[p]:
        p += 1
    s = 0
    while s < len(was) - p and s < len(now) - p and was[-1 - s] == now[-1 - s]:
        s += 1
    was = was[p:len(was) - s]
    now = now[p:len(now) - s]
    prev = [0] * (len(now) + 1)
    for x in was:
        cur = [0]
        for j, y in enumerate(now, 1):
            if x == y:
                cur.append(prev[j - 1] + 1)
            else:
                cur.append(cur[-1] if cur[-1] >= prev[j] else prev[j])
        prev = cur
    return prev[-1] + p + s


def _measure_lines(before: bytes, after: bytes) -> tuple[int, int]:
    """(retirees, ajoutees) — le compte de `git diff --numstat`, MESURE sur le fichier entier.

    Les deux fichiers sont ici deux listes de lignes physiques, rien d'autre : ni
    enregistrement, ni span, ni cellule. La distance d'edition minimale donne la plus longue
    suite commune L ; un diff minimal retire `len(avant) - L` lignes et en ajoute
    `len(apres) - L`.
    """
    was = _file_lines(before)
    now = _file_lines(after)
    common = (len(was) + len(now) - _edit_distance(was, now)) // 2
    return len(was) - common, len(now) - common


def _edit_distance(was: list, now: list) -> int:
    """Distance d'edition minimale de deux listes (retraits + ajouts), Myers, 1986.

    Exacte, en O((n + m) * d) ou d est la distance : le prefixe et le suffixe communs sont
    retires d'abord, et il reste a jouer la distance entre les lignes qui changent.
    """
    p = 0
    while p < len(was) and p < len(now) and was[p] == now[p]:
        p += 1
    s = 0
    while s < len(was) - p and s < len(now) - p and was[-1 - s] == now[-1 - s]:
        s += 1
    was = was[p:len(was) - s]
    now = now[p:len(now) - s]
    n, m = len(was), len(now)
    if not n or not m:
        return n + m
    off = n + m
    v = [0] * (2 * off + 1)
    for d in range(n + m + 1):
        for k in range(-d, d + 1, 2):
            if k == -d or (k != d and v[k - 1 + off] < v[k + 1 + off]):
                x = v[k + 1 + off]
            else:
                x = v[k - 1 + off] + 1
            y = x - k
            while x < n and y < m and was[x] == now[y]:
                x += 1
                y += 1
            v[k + off] = x
            if x >= n and y >= m:
                return d
    raise AssertionError("distance d'edition : la recherche n'a pas abouti")


# ---------------------------------------------------------------- liste des raisons
def header_account(ds: str, repo: str) -> dict | None:
    """Statut de chaque colonne de l'EN-TETE REEL d'un jeu. Rend None si le fichier manque.

    Trois statuts, et aucun autre : ecrivable (dans la liste fermee), refusee AVEC sa raison,
    sans raison. Le troisieme est un trou a fermer : il est compte et imprime nom par nom.
    """
    try:
        raw = open(os.path.join(repo, DATASETS[ds]["path"]), "rb").read()
    except OSError:
        return None
    body = raw[len(BOM):] if raw.startswith(BOM) else raw
    header = [decode_cell(body, c) for c in scan(body)[0].cells]
    editable = [c for c in header if c in EDITABLE[ds]]
    refused: dict[str, list[str]] = {}
    unreasoned: list[str] = []
    for col in header:
        if col in editable:
            continue
        reason = structural_reason(col)
        if reason:
            refused.setdefault(reason, []).append(col)
        else:
            unreasoned.append(col)
    return {"header": len(header), "editable": len(editable), "refused": refused,
            "unreasoned": unreasoned}


def print_reasons(ds: str, repo: str) -> None:
    """Imprime le compte d'un en-tete reel : par statut, puis par raison."""
    acct = header_account(ds, repo)
    if acct is None:
        print("en-tete : fichier absent, jeu non joignable")
        return
    n_refused = sum(len(cols) for cols in acct["refused"].values())
    print(f"en-tete : {acct['header']} colonnes | ecrivables {acct['editable']} | "
          f"refusees avec leur raison {n_refused} | sans raison {len(acct['unreasoned'])}")
    for reason, cols in sorted(acct["refused"].items(), key=lambda kv: (-len(kv[1]), kv[0])):
        print(f"  refusees x{len(cols)} ({reason}) : {', '.join(cols)}")
    if acct["unreasoned"]:
        print(f"  SANS RAISON ({len(acct['unreasoned'])}) : {', '.join(acct['unreasoned'])}")


# ---------------------------------------------------------------- corps de PR
def pr_body(plans: list[dict], line_accounts: dict, applied: bool) -> str:
    total = sum(len(p["changes"]) for p in plans)
    out = ["## Proposition -> PR : %d modification(s) votee(s) sur %d jeu(x) de donnees"
           % (total, len(plans)), ""]
    out.append("Outil `tools/2457-p24-78-proposition-pr.py` (grain P24-78), etape 4 du chemin "
               "d'une proposition (`docs/dnn/2457-modele-site-collaboratif-2026-12-03.md` §8). "
               "Chaque cellule a ete ecrite **par span**, et la valeur actuelle du CSV a ete "
               "verifiee avant ecriture. Aucune ecriture n'a ete faite sur le site ni sur GitHub.")
    out.append("")
    for pl in plans:
        ds = pl["dataset"]
        acct = line_accounts[ds]
        out.append(f"### {ds} — `{DATASETS[ds]['path']}`")
        out.append("")
        out.append("| `%s` | colonne | avant | apres | votes | raison |" % DATASETS[ds]["key"])
        out.append("|---|---|---|---|---|---|")
        for c in pl["changes"]:
            p = c["p"]
            out.append("| `%s` | `%s` | %d car. | %d car. | %s | %s |" % (
                p["pk"], p["column"], len(c["actual"]), len(p["proposed_value"]),
                p.get("votes", 0), _cell(p["reason"])))
        out.append("")
        out.append("`git diff --numstat` attendu : `%d %d` (%d enregistrement(s) touche(s))."
                   % (acct["added"], acct["removed"], acct["records"]))
        out.append("")
    out.append("### Ce qui n'est pas verifie")
    out.append("")
    out.append("- Aucune relecture de la qualite editoriale des valeurs proposees : l'outil "
               "applique ce que le seuil a retenu.")
    out.append("- Le contenu des autres jeux de donnees n'est pas relu.")
    out.append("- Aucun rendu : le pipeline et ses PDF ne sont pas rejoues par ce grain.")
    out.append("")
    out.append("_%s_" % ("Ecrit par l'outil P24-78, en attente d'une contre-relecture par une "
                         "autre lane." if applied else "Essai a blanc : rien n'a ete ecrit."))
    return "\n".join(out) + "\n"


def _cell(text: str) -> str:
    return " ".join(str(text).replace("|", "/").split())


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Proposition -> PR (#2457, P24-78).")
    ap.add_argument("--proposals")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--body-out")
    ap.add_argument("--open-prs")
    ap.add_argument("--min-votes", type=int, default=5)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--list-columns", nargs="?", const="*", metavar="DATASET")
    ap.add_argument("--reasons", action="store_true",
                    help="avec --list-columns : statut des colonnes de l'en-tete REEL")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.list_columns:
        names = list(DATASETS) if args.list_columns == "*" else [args.list_columns]
        for ds in names:
            if ds not in DATASETS:
                print(f"jeu inconnu : {ds}", file=sys.stderr)
                return 1
            print(f"== {ds} (cle : {DATASETS[ds]['key']})")
            for col in EDITABLE[ds]:
                print(f"  {col}")
            if args.reasons:
                print_reasons(ds, args.repo)
        return 0

    if args.self_test:
        return self_test()

    if not args.proposals:
        ap.error("--proposals est requis (ou --list-columns / --self-test)")

    try:
        props = load_proposals(args.proposals)
    except (OSError, ValueError) as exc:
        print(f"ERREUR entree : {exc}", file=sys.stderr)
        return 1
    if not props:
        print("aucune proposition dans le fichier : rien a faire", file=sys.stderr)
        return 1

    open_prs = set()
    if args.open_prs:
        try:
            data = json.load(open(args.open_prs, "r", encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERREUR --open-prs : {exc}", file=sys.stderr)
            return 1
        raw = data.get("open", data) if isinstance(data, dict) else data
        open_prs = {str(x) for x in raw}

    try:
        plans = plan(props, args.repo, args.min_votes, open_prs)
    except Refus as exc:
        print(str(exc), file=sys.stderr)
        print("rien n'a ete ecrit.", file=sys.stderr)
        return 2
    except (OSError, ValueError, AssertionError) as exc:
        print(f"ERREUR instrument : {exc}", file=sys.stderr)
        return 1

    accounts = {}
    try:
        for pl in plans:
            after, _expected = apply_plan(pl)
            accounts[pl["dataset"]] = line_account(pl, after)
    except AssertionError as exc:
        print(f"ERREUR verification interne, rien n'a ete ecrit : {exc}", file=sys.stderr)
        return 1

    for pl in plans:
        acct = accounts[pl["dataset"]]
        print(f"{pl['dataset']} : {len(pl['changes'])} cellule(s), enregistrement(s) touche(s) "
              f"{acct['records']}, numstat attendu {acct['added']}/{acct['removed']}")
        for c in pl["changes"]:
            p = c["p"]
            print(f"  pk={p['pk']} {p['column']} : {len(c['actual'])} -> "
                  f"{len(p['proposed_value'])} car. ({p.get('votes', 0)} votes)")

    if args.body_out:
        with open(args.body_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(pr_body(plans, accounts, args.apply))
        print(f"corps de PR ecrit : {args.body_out}")

    if not args.apply:
        print("essai a blanc : aucun fichier modifie (--apply pour ecrire).")
        return 0

    for pl in plans:
        after, _e = apply_plan(pl)
        with open(pl["path"], "wb") as fh:
            fh.write(after)
        print(f"ecrit : {pl['path']}")
    return 0


# ---------------------------------------------------------------- auto-test
FIXTURE = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + '1,/a,"texte, avec virgule","dit ""bonjour"""\r\n'.encode()
    + '2,/b,"deux\r\nlignes","plain"\r\n'.encode()
    + '3,/c,"",""\r\n'.encode()
)


def self_test() -> int:
    """Controles internes sur une fixture jetable : spans, refus, verification, lignes."""
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, DATASETS["Fallacies"]["path"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(FIXTURE)

        def run(props, **kw):
            pfile = os.path.join(td, "p.jsonl")
            with open(pfile, "w", encoding="utf-8") as fh:
                for p in props:
                    fh.write(json.dumps(p) + "\n")
            argv = ["--proposals", pfile, "--repo", td, "--min-votes", "0", "--apply"]
            if kw.get("open_prs"):
                argv += ["--open-prs", kw["open_prs"]]
            return main(argv)

        # 1. lecture : BOM, CRLF, LF nu dans une cellule
        body = FIXTURE[len(BOM):]
        recs = scan(body)
        assert len(recs) == 4, len(recs)
        assert [len(r.cells) for r in recs] == [4, 4, 4, 4]
        assert decode_cell(body, recs[2].cells[2]) == "deux\r\nlignes"
        assert decode_cell(body, recs[1].cells[2]) == "texte, avec virgule"
        print("1 lecture des spans : OK")

        # 2. valeur a guillemets : encode puis decode rend la meme chaine
        for v in ['a,b', 'a"b', 'a\r\nb', 'a\nb', 'plain']:
            enc = encode_cell(v)
            assert decode_cell(enc, (0, len(enc))) == v, v
        print("2 encodage des cellules : OK")

        # 3. refus : valeur actuelle perimee -> exit 2, fichier intact
        bad = {"dataset": "Fallacies", "pk": "1", "column": "text_fr",
               "current_value": "perimee", "proposed_value": "x", "reason": "r"}
        before = open(path, "rb").read()
        rc = run([bad])
        assert rc == 2, rc
        assert open(path, "rb").read() == before
        print("3 refus valeur perimee : OK (exit 2, fichier intact)")

        # 4. refus : colonne structurelle, cle inconnue, colonne inconnue
        for prop, expect in [
            ({"dataset": "Fallacies", "pk": "1", "column": "path",
              "current_value": "/a", "proposed_value": "/z", "reason": "r"}, "structurelle"),
            ({"dataset": "Fallacies", "pk": "99", "column": "text_fr",
              "current_value": "", "proposed_value": "x", "reason": "r"}, "cle"),
            ({"dataset": "Fallacies", "pk": "1", "column": "nawak",
              "current_value": "", "proposed_value": "x", "reason": "r"}, "inconnue"),
        ]:
            rc = run([prop])
            assert rc == 2, (prop["column"], rc)
        assert open(path, "rb").read() == before
        print("4 refus nommes (structurelle, cle, inconnue) : OK")

        # 5. refus : deux propositions sur la meme cellule
        dup = dict(bad, current_value="texte, avec virgule", proposed_value="x")
        rc = run([dup, dict(dup, proposed_value="y")])
        assert rc == 2, rc
        print("5 deux propositions sur une cellule : OK")

        # 6. ecriture : une cellule, octets ailleurs identiques
        good = dict(bad, current_value="texte, avec virgule", proposed_value="nouveau, texte")
        rc = run([good])
        assert rc == 0, rc
        after = open(path, "rb").read()
        assert after.startswith(BOM)
        assert after.count(b"\r\n") == before.count(b"\r\n")
        body_b = before[len(BOM):]
        body_a = after[len(BOM):]
        rec_b = scan(body_b)[1]
        rec_a = scan(body_a)[1]
        assert decode_cell(body_a, rec_a.cells[2]) == "nouveau, texte"
        # prologue et epilogue identiques, a l'octet : rien d'autre n'a bouge
        s, e = rec_b.cells[2]
        new = encode_cell("nouveau, texte")
        delta = len(after) - len(before)
        prefix_b = before[:len(BOM) + s]
        suffix_b = before[len(BOM) + e:]
        assert after.startswith(prefix_b), "le prologue du fichier a change"
        assert after.endswith(suffix_b), "l'epilogue du fichier a change"
        assert after[len(BOM) + s:len(BOM) + s + len(new)] == new
        assert delta == len(new) - (e - s), (delta, len(new), e - s)
        print("6 ecriture d'une cellule : OK")

        # 7. self-test du verificateur : une mutation hors plan est vue
        assert _probe_verify_fails()
        print("7 verificateur : mutation hors plan vue : OK")

        # 7b a 7d. Les trois refus de FORME du verificateur -- BOM, nombre d'enregistrements,
        # terminateur -- avaient chacun leur garde et aucun cas : la garde retiree, la suite
        # restait verte (relecture d'ai-01 de #2679, 23/12, c.7974166550). Chaque sonde exige
        # le refus NOMME ; les trois sont jouees avant l'assertion pour que les lignes
        # impriment OK ou ROUGE par garde, et que la suite puisse exiger la ligne de chacune.
        vus = [
            ("BOM change", "le BOM a change", FIXTURE[len(BOM):]),
            ("nombre d'enregistrements", "nombre d'enregistrements : 4 -> 5",
             FIXTURE + b"4,/d,x,y\r\n"),
            ("terminateur", "enregistrement 3 : terminateur 2 -> 1", FIXTURE[:-2] + b"\n"),
        ]
        resultats = [(quoi, _probe_verify_refuse(debut, after, True))
                     for quoi, debut, after in vus]
        for etiquette, (quoi, vu) in zip(("7b", "7c", "7d"), resultats):
            print(f"{etiquette} verificateur : {quoi} vu : {'OK' if vu else 'ROUGE'}")
        assert all(vu for _, vu in resultats), \
            f"verificateur : refus non vu : {[quoi for quoi, vu in resultats if not vu]}"
        print("7 verificateur : refus de forme (BOM, nombre d'enregistrements, terminateur) vus : OK")

        # 8. compte de lignes : un enregistrement a LF interne compte ses lignes
        open(path, "wb").write(FIXTURE)
        two = {"dataset": "Fallacies", "pk": "2", "column": "text_fr",
               "current_value": "deux\r\nlignes", "proposed_value": "une ligne",
               "reason": "r"}
        pl = plan([two], td, 0, set())[0]
        after, _ = apply_plan(pl)
        acct = line_account(pl, after)
        assert acct == {"removed": 2, "added": 1, "records": 1}, acct
        print("8 compte de lignes physiques : OK", acct)

        # 9. enregistrement de plusieurs lignes physiques : une ligne change, l'autre non
        #    (#2578). L'enregistrement 2 en occupe deux ; sa cellule text_en est sur la seconde.
        open(path, "wb").write(FIXTURE)
        voisin = {"dataset": "Fallacies", "pk": "2", "column": "text_en",
                  "current_value": "plain", "proposed_value": "voisin", "reason": "r"}
        pl = plan([voisin], td, 0, set())[0]
        after, _ = apply_plan(pl)
        acct = line_account(pl, after)
        assert acct == {"removed": 1, "added": 1, "records": 1}, acct
        # le lot mixte : un enregistrement d'une ligne (cle 1) et un de deux (cle 2)
        pl = plan([good, voisin], td, 0, set())[0]
        after, _ = apply_plan(pl)
        acct = line_account(pl, after)
        assert acct == {"removed": 2, "added": 2, "records": 2}, acct
        print("9 enregistrement de plusieurs lignes physiques : OK")

        # 10. les deux algorithmes du compte contre une reference naive, sur tous les couples
        #     courts : la prediction (par enregistrement) et la mesure (fichier entier) rendent
        #     la meme suite commune, et elle est exacte.
        courts = [tuple(s) for n in range(5) for s in itertools.product((0, 1), repeat=n)]
        for a in courts:
            for b in courts:
                attendu = _lcs_naif(a, b)
                if _common_lines(list(a), list(b)) != attendu:
                    raise AssertionError(f"_common_lines({a}, {b}) n'est pas exacte")
                d = _edit_distance(list(a), list(b))
                if (len(a) + len(b) - d) % 2 or (len(a) + len(b) - d) // 2 != attendu:
                    raise AssertionError(f"_edit_distance({a}, {b}) n'est pas exacte")
        print(f"10 suite commune exacte : OK ({len(courts) * len(courts)} couples joues)")

        # 11. lignes repetees : la diff minimale compte 2/1 la ou la diff de difflib dit 3/2.
        #     C'est pourquoi la mesure de l'outil n'est pas celle de difflib.
        avant = [b"a", b"Pa", b"a", b"b", b"aS", b"a"]
        apres = [b"a", b"Pa", b"b", b"bS", b"a"]
        if _measure_lines(b"\n".join(avant) + b"\n", b"\n".join(apres) + b"\n") != (2, 1):
            raise AssertionError("la mesure n'est pas minimale sur des lignes repetees")
        import difflib
        ops = difflib.SequenceMatcher(None, avant, apres, autojunk=False).get_opcodes()
        dif = (sum(i2 - i1 for t, i1, i2, _, _ in ops if t != "equal"),
               sum(j2 - j1 for t, _, _, j1, j2 in ops if t != "equal"))
        if dif != (3, 2):
            raise AssertionError(f"le temoin difflib a bouge : {dif} au lieu de (3, 2)")
        print("11 lignes repetees : la mesure est minimale, pas celle de difflib : OK")

    print("auto-test : VERT")
    return 0


def _lcs_naif(a: tuple, b: tuple) -> int:
    """Reference de l'auto-test : la plus longue suite commune, par recurrence memoisee.

    Ecrite pour n'avoir rien en commun avec les deux algorithmes de l'outil : ni prefixe, ni
    suffixe, ni programme dynamique, ni Myers.
    """
    vu: dict[tuple[int, int], int] = {}

    def chercher(i: int, j: int) -> int:
        if (i, j) in vu:
            return vu[(i, j)]
        if i == len(a) or j == len(b):
            r = 0
        elif a[i] == b[j]:
            r = 1 + chercher(i + 1, j + 1)
        else:
            r = max(chercher(i + 1, j), chercher(i, j + 1))
        vu[(i, j)] = r
        return r

    return chercher(0, 0)


def _probe_verify_fails() -> bool:
    body = FIXTURE[len(BOM):]
    recs = scan(body)
    # mutation hors plan : changer la cellule 1 de l'enregistrement 0
    s, e = recs[0].cells[1]
    mutated = body[:s] + b"/zzz" + body[e:]
    try:
        verify(FIXTURE, BOM + mutated, {(0, 2): "x"}, expected_bom=True)
    except AssertionError:
        return True
    return False


def _probe_verify_refuse(debut: str, after: bytes, expected_bom: bool) -> bool:
    """Vrai si `verify(FIXTURE, after, {}, expected_bom)` leve une AssertionError dont le
    message COMMENCE par `debut` -- le message de la garde eprouvee.

    Un autre refus ne compte pas : c'est la garde nommee qui est sondee, pas le verificateur
    en general. Quand la garde est retiree, `after` ne differe plus de `before` que par sa
    forme (BOM, un enregistrement de plus, un terminateur plus court) et `verify` se tait :
    la sonde rend False.
    """
    try:
        verify(FIXTURE, after, {}, expected_bom=expected_bom)
    except AssertionError as exc:
        return str(exc).startswith(debut)
    return False


if __name__ == "__main__":
    sys.exit(main())
