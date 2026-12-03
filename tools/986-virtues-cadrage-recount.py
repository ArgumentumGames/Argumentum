#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""#986 (P24-79) — recompter la note de cadrage du paquet Vertus contre ses sources.

    python -I tools/986-virtues-cadrage-recount.py [--repo DÉPÔT] [--ref REF] [--note CHEMIN]
                                                   [--proposition FICHIER] [--audit FICHIER]

Lecture seule : stdlib et un seul `git show`. N'écrit rien, ni dans le dépôt, ni ailleurs.

POURQUOI. La note de cadrage dit, carte par carte, ce que devient chacune des cartes
Vertus, et en tire des totaux (gardées, Repères, négations, taille du paquet après). Un
chiffre recopié n'est pas un chiffre compté ; et une note recomptée sur elle seule est
toujours d'accord avec elle-même : deux tableaux faits de la même erreur passent
ensemble. L'instrument relit donc la note et la compare à des SOURCES :
  --ref          le CSV tel qu'il est dans git à REF : un blob, jamais le fichier de
                 travail, dont les fins de ligne appartiennent à la machine ;
  --proposition  le corps du commentaire c.7340933357 : la proposition de cadrage
                 validée le 02/12/2026 ;
  --audit        le corps du commentaire c.5448310820 : l'audit C2 (#987) du 28/08,
                 dont la note reprend la classe et le motif de chaque carte.

CE QUI EST VÉRIFIÉ
  contre le CSV — toujours
   1. pk : celui de chaque ligne de la note est une carte du deck (`card == "1"`) ;
      aucun manquant, aucun en double, aucun étranger, aucun qui ne soit pas un nombre
      (un tel pk est un défaut nommé, jamais un plantage du tri)
   2. titre : celui de la note est le `title_fr` du CSV, à l'octet
   3. famille : chaque carte est rangée sous la famille de son `family_fr`. La carte
      racine (profondeur 0) porte sa propre famille dans le CSV : elle est comptée dans
      la famille de la section où la note la range, et l'instrument dit laquelle
   4. classe et sort : A « Garde telle quelle », B « Garde, relue », C « Repère » ou
      « Négation… ». Les libellés sont ceux de la proposition, repris tels quels. Une
      classe qui contredit son sort, ou un libellé qu'aucune règle ne reconnaît, est
      un défaut : jamais une carte rangée quelque part par défaut
   5. totaux : ceux des titres de section, du bilan par famille et du tableau des
      chiffres sont recalculés à partir des lignes de la note et du CSV
   6. négations : la table des négations cite les mêmes cartes — aucune deux fois —, les mêmes
      libellés de sort et les descriptions (`description_fr`) du CSV, à l'octet
  contre la proposition — avec --proposition
   7. carte par carte, le titre, la classe, le sort (le suffixe « (reco) » mis à part)
      et le motif de la note sont ceux de la proposition ; le bilan par famille de la
      note est le sien ; les chiffres qu'elle annonce dans son texte (rangées et cartes,
      paquet après, ses trois sortes de négations, l'option) sont ceux de la note
  contre l'audit — avec --audit
   8. la classe et le motif de chaque carte ; le compte (cartes, A, B, C) par famille.
      Un titre ou un motif qui ne diffère que par la typographie est signalé : ce
      n'est pas un défaut

CE QUI N'EST PAS VÉRIFIÉ. Qu'une classe est juste : c'est le jugement de l'audit du
28/08, pas une propriété du CSV. Le site. Ce que deviendront les tests quand la colonne
`card` changera. Les colonnes de prose de la table des négations. Une note qui tombe à
PASS est fidèle à ses sources : elle ne dit pas que la proposition est vraie.

SORTIE. `OK`/`KO` par contrôle, les chiffres recalculés, puis une ligne finale :
`→ PASS` (exit 0), `→ FAIL` (exit 1 : au moins un écart), `→ INSTRUMENT` (exit 2 : une
source n'a pas pu être lue, ou un tableau nécessaire est absent de la note — un zéro
qui ne vient pas d'un compte ne se rapporte pas comme un compte). Un tableau présent
et vide est mesuré : chaque ligne attendue est un défaut.
"""
import argparse
import collections
import csv
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV_PATH = "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
NOTE_PATH = "docs/taxonomy/986-cadrage-paquet-vertus-2026-12-02.md"
COLUMNS = ("pk", "path", "depth", "family_fr", "title_fr", "description_fr", "card")

SECTION = re.compile(r"^### (.+?) — (\d+) cartes : (\d+) gardées, (\d+) Repères, (\d+) négation\(s\)\s*$")
SEPARATOR = re.compile(r"^\s*\|(\s*:?-{3,}:?\s*\|)+\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
TYPOGRAPHY = re.compile(r"[\s'‘’\"“”«»]+")
TOTAL = "Total"
BILAN = ("cartes", "gardées", "Repères", "négations", "après")
BILAN_WORDS = ("cartes", "gardées", "Repères", "négations", "cartes du paquet après")
OPTION = "Option « Raisonnement jalonné »"
OPTION_PK = "89"              # une option non tranchée, comptée à part
RECO = " (reco)"              # suffixe des recommandations de la proposition, que la note ne reprend pas

# Les libellés de sort sont ceux de la proposition, repris tels quels dans la note.
KEPT = (("Garde telle quelle", "gardée telle quelle", "A"),
        ("Garde, relue (geste à rendre visible)", "gardée relue", "B"))
NEGATION_KINDS = (("réécrire", "négation réécrite"),
                  ("garder comme geste", "négation gardée comme geste"),
                  ("sortir du paquet", "négation hors paquet"))
NEGATIONS = tuple(kind for _, kind in NEGATION_KINDS)
IN_PACK_AFTER = ("gardée telle quelle", "gardée relue", "négation réécrite", "négation gardée comme geste")
FIGURES = ("Rangées du CSV", "Cartes du deck", "Classe A", "Classe B", "Classe C", "Gardées (A + B)",
           "Repères", "Négations", "Négations réécrites", "Négation gardée comme geste",
           "Négations hors paquet", "Paquet après", "Cartes hors paquet",
           OPTION + " : paquet", OPTION + " : Repères")

# Ce que la proposition annonce dans son propre texte : (motif, chiffres de la note lus dans les groupes).
ANCHORS = (
    (r"mêmes (\d+) cartes \(`card == \"1\"` sur (\d+) nœuds\)", ("Cartes du deck", "Rangées du CSV")),
    (r"\((\S+) réécrites?, (\S+) gardée, (\S+) sorties?\), le paquet compte \*\*(\d+) cartes\*\*",
     ("Négations réécrites", "Négation gardée comme geste", "Négations hors paquet", "Paquet après")),
    (r": (\d+) Repères? et (\d+) cartes dans le paquet", (OPTION + " : Repères", OPTION + " : paquet")),
)
NUMBER_WORDS = {"aucun": 0, "aucune": 0, "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5}


class Instrument(Exception):
    """L'instrument n'a pas pu mesurer : rien n'est conclu, ni bien ni mal."""


def pk_order(pk):
    """Clé de tri des pk : les nombres d'abord, puis ce qui n'en est pas — ne lève jamais,
    alors que `key=int` lèverait sur un pk qui n'est pas un nombre."""
    return (0, int(pk)) if pk.isdecimal() else (1, pk)


# ---------------------------------------------------------------- lecture

def git_blob(root, ref, path):
    """Le blob de `path` à `ref` — pas le fichier de travail."""
    done = subprocess.run(["git", "-C", root, "show", "%s:%s" % (ref, path)], capture_output=True)
    if done.returncode != 0:
        raise Instrument("git show %s:%s a échoué : %s"
                         % (ref, path, done.stderr.decode("utf-8", "replace").strip()))
    return done.stdout


def load_csv(blob):
    """Toutes les rangées du CSV. Le BOM n'est pas une lettre du premier nom de colonne."""
    try:
        text = blob.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise Instrument("le CSV n'est pas de l'UTF-8 (%s)" % exc)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    names = reader.fieldnames or []
    if len(set(names)) != len(names):
        raise Instrument("en-tête du CSV : colonnes en double")
    for need in COLUMNS:
        if need not in names:
            raise Instrument("en-tête du CSV : colonne absente, %r" % need)
    rows = list(reader)
    if not rows:
        raise Instrument("le CSV ne contient aucune rangée")
    pks = [row["pk"] for row in rows]
    if len(set(pks)) != len(pks):
        raise Instrument("le CSV contient des pk en double")
    return rows


def prose_lines(text):
    """Le texte ligne à ligne, blocs de code clôturés vidés : un tableau d'exemple n'en est pas un."""
    out, fence = [], None
    for line in text.replace("\r\n", "\n").split("\n"):
        mark = FENCE.match(line)
        if fence is None and not mark:
            out.append(line)
            continue
        if fence is None:
            fence = mark.group(1)
        elif mark and mark.group(1)[0] == fence[0] and len(mark.group(1)) >= len(fence) \
                and line.strip() == mark.group(1):
            fence = None
        out.append("")
    return out


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables(lines):
    """[(en-tête, [(cellules, nº de ligne)], nº de ligne de l'en-tête)] — les tables markdown."""
    found, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and SEPARATOR.match(lines[i + 1]):
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append((cells(lines[j]), j + 1))
                j += 1
            found.append((cells(lines[i]), rows, i + 1))
            i = j
        else:
            i += 1
    return found


def same_typography(left, right):
    """Vrai si deux textes ne diffèrent que par des apostrophes, guillemets ou espaces —
    les guillemets français prennent des espaces, qui tombent avec eux."""
    return TYPOGRAPHY.sub("", left) == TYPOGRAPHY.sub("", right)


# ---------------------------------------------------------------- la note

def sort_kind(sort):
    """(nature, classe attendue) d'un libellé de sort, ou None s'il n'est pas reconnu."""
    if sort == "Repère":
        return "Repère", "C"
    for label, nature, classe in KEPT:
        if sort == label:
            return nature, classe
    if sort.startswith("Négation"):
        found = [kind for needle, kind in NEGATION_KINDS if needle in sort]
        if len(found) == 1:
            return found[0], "C"
    return None


def kind_of_table(header):
    """Le nom d'un tableau de la note, reconnu à son en-tête — sinon None."""
    if len(header) == 5 and header[0] == "pk" and header[1].startswith("Titre") \
            and header[2].startswith("Classe") and header[3].startswith("Sort") and header[4].startswith("Motif"):
        return "cartes"
    if len(header) == 6 and header[0] == "Famille" and header[1].startswith("Cartes"):
        return "bilan par famille"
    if len(header) == 5 and header[0] == "Carte" and header[1].startswith("Description"):
        return "table des négations"
    if len(header) == 3 and header[0] == "Chiffre" and header[1] == "Valeur":
        return "tableau des chiffres"
    return None


def parse_note(text):
    """Les sections, les lignes de carte, le bilan, les chiffres et les négations — ou Instrument."""
    lines = prose_lines(text)
    sections = []
    for number, line in enumerate(lines, 1):
        head = SECTION.match(line)
        if head:
            sections.append({"family": head.group(1), "line": number,
                             "head": tuple(int(head.group(k)) for k in range(2, 6)), "rows": []})
    found, where = {}, {}
    for header, rows, number in tables(lines):
        kind = kind_of_table(header)
        if kind is None:
            continue
        if kind == "cartes":
            owners = [section for section in sections if section["line"] < number]
            if not owners:
                raise Instrument("une table de cartes précède toute section de famille (ligne %d)" % number)
            for row, line in rows:
                if len(row) != 5:
                    raise Instrument("ligne %d : 5 colonnes attendues, %d lues" % (line, len(row)))
                owners[-1]["rows"].append({"pk": row[0], "title": row[1], "classe": row[2], "sort": row[3],
                                           "motif": row[4], "line": line, "family": owners[-1]["family"]})
            found["cartes"] = found.get("cartes", 0) + len(rows)
            continue
        if kind in where:
            raise Instrument("%s : lu deux fois dans la note (lignes %d et %d)" % (kind, where[kind], number))
        found[kind], where[kind] = rows, number
    if "cartes" not in found:
        raise Instrument("aucune table de cartes reconnue dans la note (%d titres de section)" % len(sections))
    for kind, missing in (("bilan par famille", "aucun bilan par famille reconnu"),
                          ("table des négations", "aucune table des négations reconnue"),
                          ("tableau des chiffres", "aucun tableau des chiffres reconnu")):
        if kind not in found:
            raise Instrument("%s dans la note" % missing)
    return {"sections": sections, "bilan": found["bilan par famille"],
            "negations": found["table des négations"], "figure_rows": found["tableau des chiffres"]}


def parse_proposition(text):
    """{pk: (titre, sort, classe, motif)}, le bilan par famille, les chiffres annoncés — ou Instrument."""
    cards, bilan, anchors = {}, [], {}
    for header, rows, number in tables(prose_lines(text)):
        if len(header) == 4 and header[0] == "pk" and header[1].startswith("Titre") \
                and header[2].startswith("Sort"):
            for row, line in rows:
                if len(row) != 4:
                    raise Instrument("proposition ligne %d : 4 colonnes attendues, %d lues" % (line, len(row)))
                lettre, tiret, motif = row[3].partition(" — ")
                if lettre not in ("A", "B", "C") or not tiret:
                    raise Instrument("proposition ligne %d : « pk | titre | sort | classe — motif » attendu, %r"
                                     % (line, row))
                if not row[0].isdecimal():
                    raise Instrument("proposition ligne %d : pk %r n'est pas un nombre" % (line, row[0]))
                if row[0] in cards:
                    raise Instrument("proposition ligne %d : pk %s en double" % (line, row[0]))
                cards[row[0]] = (row[1], row[2], lettre, motif)
        elif len(header) == 5 and header[0] == "Famille" and header[1].startswith("Cartes"):
            for row, line in rows:
                if len(row) != 5 or not all(cell.strip("*").isdecimal() for cell in row[1:]):
                    raise Instrument("proposition ligne %d : « famille | 4 nombres » attendu, %r" % (line, row))
            bilan = rows
    for pattern, names in ANCHORS:
        found = re.search(pattern, text)
        if not found:
            raise Instrument("proposition : annonce introuvable dans le texte : %s" % pattern)
        for name, group in zip(names, found.groups()):
            anchors[name] = NUMBER_WORDS[group] if group in NUMBER_WORDS else int(group)
    if not cards or not bilan:
        raise Instrument("proposition : %d lignes de carte, %d lignes de bilan" % (len(cards), len(bilan)))
    return {"cards": cards, "bilan": bilan, "anchors": anchors}


def parse_audit(text):
    """({pk: (titre, classe, motif)}, [(famille, cartes, A, B, C)]) — ou Instrument si rien n'est reconnu."""
    cards, families = {}, []
    for header, rows, number in tables(prose_lines(text)):
        if len(header) == 4 and header[0] == "pk" and header[2] == "Cl.":
            for row, line in rows:
                if len(row) != 4:
                    raise Instrument("audit ligne %d : 4 colonnes attendues, %d lues" % (line, len(row)))
                cards[row[0]] = (row[1], row[2], row[3])
        elif len(header) == 6 and header[0] == "Famille" and header[1] == "Cartes":
            for row, line in rows:
                named = re.match(r"^\d+\.\s*(.+)$", row[0])
                if not named:
                    continue                               # un Total, une ligne de lecture : pas une famille
                if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:5]):
                    raise Instrument("audit ligne %d : « N. famille | 4 nombres | taux » attendu, %r" % (line, row))
                families.append((named.group(1).strip(),) + tuple(int(cell.strip("*")) for cell in row[1:5]))
    if not cards:
        raise Instrument("aucune ligne de carte reconnue dans l'audit")
    return cards, families


# ---------------------------------------------------------------- le compte

def recount(sections, nodes):
    """(chiffres de la note entière, {famille: {chiffre: valeur}}), recalculés des lignes et du CSV."""
    by_pk = {row["pk"]: row for row in nodes}
    deck = [row for row in nodes if row["card"] == "1"]
    per_family = collections.OrderedDict()
    for section in sections:
        kinds = collections.Counter(sort_kind(row["sort"])[0] for row in section["rows"] if sort_kind(row["sort"]))
        # Côté CSV : les cartes de cette famille, plus la carte racine si la note la range
        # ici — la racine porte sa propre famille dans le CSV.
        own = [row for row in deck if row["family_fr"] == section["family"] and row["depth"] != "0"]
        own += [by_pk[row["pk"]] for row in section["rows"]
                if row["pk"] in by_pk and by_pk[row["pk"]]["depth"] == "0" and by_pk[row["pk"]]["card"] == "1"]
        per_family[section["family"]] = {
            "cartes": len(own), "gardées": sum(kinds[nature] for nature in ("gardée telle quelle", "gardée relue")),
            "Repères": kinds["Repère"], "négations": sum(kinds[nature] for nature in NEGATIONS),
            "après": sum(kinds[nature] for nature in IN_PACK_AFTER)}
    rows = [row for section in sections for row in section["rows"]]
    kinds = collections.Counter(sort_kind(row["sort"])[0] for row in rows if sort_kind(row["sort"]))
    classes = collections.Counter(row["classe"] for row in rows)
    option = any(row["pk"] == OPTION_PK and sort_kind(row["sort"]) and sort_kind(row["sort"])[0] == "Repère"
                 for row in rows)
    whole = {
        "Rangées du CSV": len(nodes),
        "Cartes du deck": len(deck),
        "Classe A": classes["A"],
        "Classe B": classes["B"],
        "Classe C": classes["C"],
        "Gardées (A + B)": kinds["gardée telle quelle"] + kinds["gardée relue"],
        "Repères": kinds["Repère"],
        "Négations": sum(kinds[nature] for nature in NEGATIONS),
        "Négations réécrites": kinds["négation réécrite"],
        "Négation gardée comme geste": kinds["négation gardée comme geste"],
        "Négations hors paquet": kinds["négation hors paquet"],
        "Paquet après": sum(kinds[nature] for nature in IN_PACK_AFTER),
        "Cartes hors paquet": kinds["Repère"] + kinds["négation hors paquet"],
        OPTION + " : paquet": sum(kinds[nature] for nature in IN_PACK_AFTER) + (1 if option else 0),
        OPTION + " : Repères": kinds["Repère"] - (1 if option else 0)}
    return whole, per_family


def check(note, nodes, proposition=None, audit=None):
    """([défauts], [constats], chiffres) — la note contre le CSV, puis contre les sources données."""
    defects, seen = [], []
    sections, rows = note["sections"], []
    for section in sections:
        rows += section["rows"]
    figures, per_family = recount(sections, nodes)
    by_pk = {row["pk"]: row for row in nodes}
    deck = {row["pk"] for row in nodes if row["card"] == "1"}
    pks = [row["pk"] for row in rows]

    doubled = [family for family, n in collections.Counter(section["family"] for section in sections).items() if n > 1]
    if doubled:
        defects.append("section en double : %s" % ", ".join(doubled))
    for row in rows:                 # avant tout tri : un pk qui n'est pas un nombre est un défaut nommé,
        if not row["pk"].isdecimal():  # jamais le `ValueError` de `key=int`, qui sortirait en traceback
            defects.append("ligne %d : pk %r n'est pas un nombre" % (row["line"], row["pk"]))
    seen_pks = collections.Counter(pks)
    for label, found in (("en double dans la note", sorted((pk for pk, n in seen_pks.items() if n > 1), key=pk_order)),
                         ("absent de la note", sorted(deck - set(seen_pks), key=pk_order)),
                         ("étranger au deck", sorted(set(seen_pks) - deck, key=pk_order))):
        if found:
            defects.append("pk %s : %s" % (", ".join(found), label))
    seen.append("pk — %d lignes dans la note, %d cartes dans le deck (`card == \"1\"`)" % (len(pks), len(deck)))

    compared, roots = 0, []
    for row in rows:
        source = by_pk.get(row["pk"])
        if source is None or source["card"] != "1":
            continue                                   # déjà signalé : pk étranger au deck
        compared += 1
        if row["title"] != source["title_fr"]:
            how = " (à la typographie près)" if same_typography(row["title"], source["title_fr"]) else ""
            defects.append("ligne %d, pk %s : le titre de la note n'est pas le `title_fr` du CSV%s"
                           % (row["line"], row["pk"], how))
        if source["depth"] == "0":
            roots.append("carte racine : pk %s, `family_fr` = %r dans le CSV, comptée sous %r"
                         % (row["pk"], source["family_fr"], row["family"]))
        elif source["family_fr"] != row["family"]:
            defects.append("ligne %d, pk %s : rangé sous %r, `family_fr` = %r"
                           % (row["line"], row["pk"], row["family"], source["family_fr"]))
        kind = sort_kind(row["sort"])
        if kind is None:
            defects.append("ligne %d, pk %s : sort non reconnu : %r" % (row["line"], row["pk"], row["sort"]))
        elif row["classe"] != kind[1]:
            defects.append("ligne %d, pk %s : classe %r avec le sort %r (classe attendue : %s)"
                           % (row["line"], row["pk"], row["classe"], row["sort"], kind[1]))
    seen.append("titre — %d lignes de carte comparées à l'octet à `title_fr`" % compared)
    seen += sorted(set(roots))

    for section in sections:
        for stated, key, word in zip(section["head"], BILAN[:4], BILAN_WORDS[:4]):
            if stated != per_family[section["family"]][key]:
                defects.append("titre de section %r : %d %s annoncés, %d comptés"
                               % (section["family"], stated, word, per_family[section["family"]][key]))
    seen.append("titres de section — %d recalculés" % len(sections))

    more, said = check_bilan(note["bilan"], per_family)
    defects += more
    seen.append("bilan par famille — %d lignes recalculées" % len(note["bilan"]))
    defects += stated_figures(note["figure_rows"], figures)
    seen.append("tableau des chiffres — %d chiffres recalculés" % len(figures))

    defects += check_negations(note["negations"], rows, by_pk)
    seen.append("table des négations — %d lignes relues" % len(note["negations"]))

    if proposition is not None:
        more, said = check_proposition(proposition, rows, by_pk, per_family, figures)
        defects += more
        seen += said
    if audit is not None:
        more, said = check_audit(audit, rows, by_pk, sections)
        defects += more
        seen += said
    return defects, seen, figures


def check_bilan(bilan, per_family):
    """La table « Famille | Cartes | Gardées | Repères | Négations | Paquet après », Total compris."""
    defects, names = [], []
    for row, line in bilan:
        name = row[0].strip("*")
        if name == TOTAL:
            mine = [sum(entry[key] for entry in per_family.values()) for key in BILAN]
        elif name in per_family:
            mine = [per_family[name][key] for key in BILAN]
        else:
            defects.append("ligne %d du bilan : %r n'est pas une famille de la note" % (line, name))
            continue
        names.append(name)
        if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:]):
            defects.append("ligne %d du bilan : 6 colonnes attendues, la seconde et les suivantes des nombres" % line)
            continue
        cells_ = (int(cell.strip("*")) for cell in row[1:])
        for key, word, stated, counted in zip(BILAN, BILAN_WORDS, cells_, mine):
            if stated != counted:
                defects.append("ligne %d du bilan, %s : %d %s annoncés, %d comptés" % (line, name, stated, word, counted))
    owed = set(per_family) | {TOTAL}
    for name in sorted(owed - set(names)):
        defects.append("bilan : ligne absente : %s" % name)
    for name in sorted({entry for entry in names if names.count(entry) > 1}):
        defects.append("bilan : ligne en double : %s" % name)
    return defects, []


def stated_figures(figure_rows, figures):
    """Le tableau des chiffres : chaque chiffre attendu est là, une fois, juste — et aucun autre."""
    defects, stated = [], collections.OrderedDict()
    for row, line in figure_rows:
        if len(row) != 3:
            defects.append("ligne %d des chiffres : 3 colonnes attendues, %d lues" % (line, len(row)))
        else:
            stated.setdefault(row[0], []).append((row[1], line))
    for name, value in figures.items():
        if name not in stated:
            defects.append("chiffre absent de la note : %s" % name)
            continue
        for _, line in stated[name][1:]:
            defects.append("ligne %d des chiffres : %s en double" % (line, name))
        text = stated[name][0][0]
        if not text.strip("*").isdecimal() or int(text.strip("*")) != value:
            defects.append("chiffre %r : %s annoncé, %d compté" % (name, text, value))
    for name in stated:
        if name not in figures:
            defects.append("chiffre inconnu dans la note : %s (ligne %d)" % (name, stated[name][0][1]))
    return defects


def check_negations(negations, rows, by_pk):
    """La table des négations dit les mêmes cartes, les mêmes sorts et les descriptions du CSV.

    Les lignes sont comptées avant d'être dédupliquées : une carte citée deux fois est un
    défaut — un `set` de cartes lues l'effacerait, et la table passerait à PASS.
    """
    defects, listed = [], set()
    counts = collections.Counter()
    card_of = {row["pk"]: row for row in rows}
    for row, line in negations:
        if len(row) != 5:
            defects.append("ligne %d des négations : 5 colonnes attendues, %d lues" % (line, len(row)))
            continue
        pk, _, title = row[0].partition(" — ")
        counts[pk] += 1
        card = card_of.get(pk)
        if card is None:
            defects.append("ligne %d des négations : %r n'est pas une ligne de la table carte par carte" % (line, pk))
            continue
        listed.add(pk)
        kind = sort_kind(card["sort"])
        if kind is None or kind[0] not in NEGATIONS:
            defects.append("ligne %d des négations : pk %s n'est pas une négation dans la table carte par carte"
                           % (line, pk))
        elif row[2] != card["sort"]:
            defects.append("ligne %d des négations, pk %s : le sort %r n'est pas celui de la table carte par carte (%r)"
                           % (line, pk, row[2], card["sort"]))
        source = by_pk.get(pk)
        if source is None or source["card"] != "1":    # déjà signalé : pk étranger au deck
            continue
        if title != source["title_fr"]:
            defects.append("ligne %d des négations, pk %s : le titre n'est pas le `title_fr` du CSV" % (line, pk))
        if row[1] != source["description_fr"]:
            how = " (à la typographie près)" if same_typography(row[1], source["description_fr"]) else ""
            defects.append("ligne %d des négations, pk %s : la description n'est pas le `description_fr` du CSV%s"
                           % (line, pk, how))
    announced = {row["pk"] for row in rows if sort_kind(row["sort"]) and sort_kind(row["sort"])[0] in NEGATIONS}
    for pk in sorted({pk for pk, n in counts.items() if n > 1}, key=pk_order):
        defects.append("pk %s : négation en double dans la table des négations" % pk)
    for pk in sorted(announced - listed, key=pk_order):
        defects.append("pk %s : négation absente de la table des négations" % pk)
    return defects


def check_proposition(proposition, rows, by_pk, per_family, figures):
    """La note contre la proposition validée : chaque carte, son bilan, ses chiffres annoncés."""
    defects, typos = [], []
    cards, mine = proposition["cards"], {row["pk"]: row for row in rows}
    for label, pks in (("absentes de la note", sorted(set(cards) - set(mine), key=pk_order)),
                       ("absentes de la proposition", sorted(set(mine) - set(cards), key=pk_order))):
        if pks:
            defects.append("proposition — pk %s : %s" % (", ".join(pks), label))
    identical = 0
    for pk, (title, sort, classe, motif) in cards.items():
        row = mine.get(pk)
        if row is None:
            continue
        source = by_pk.get(pk)
        if source is not None and source["card"] == "1":
            if title == source["title_fr"]:
                identical += 1
            elif same_typography(title, source["title_fr"]):
                typos.append("titre, pk %s" % pk)
            else:
                defects.append("proposition, pk %s : le titre %r n'est pas le `title_fr` du CSV" % (pk, title))
        if classe != row["classe"]:
            defects.append("pk %s : classe %r dans la note, %r dans la proposition" % (pk, row["classe"], classe))
        stated = sort[:len(sort) - len(RECO)] if sort.endswith(RECO) else sort
        if stated != row["sort"]:
            defects.append("pk %s : le sort de la note %r n'est pas celui de la proposition %r"
                           % (pk, row["sort"], stated))
        if motif != row["motif"]:
            if same_typography(motif, row["motif"]):
                typos.append("motif, pk %s" % pk)
            else:
                defects.append("pk %s : le motif de la note diffère de la proposition" % pk)
    for row, line in proposition["bilan"]:
        name = row[0].strip("*")
        entries = list(per_family.values()) if name == TOTAL else [per_family[name]] if name in per_family else []
        if not entries:
            defects.append("proposition, bilan ligne %d : %r n'est pas une famille de la note" % (line, name))
            continue
        stated = tuple(int(cell.strip("*")) for cell in row[1:])
        counted = tuple(sum(entry[key] for entry in entries) for key in BILAN[:4])
        if stated != counted:
            defects.append("proposition, bilan %s : %d cartes, %d gardées, %d Repères, %d négations annoncés ; "
                           "la note en compte %d, %d, %d, %d" % ((name,) + stated + counted))
    for name, stated in proposition["anchors"].items():
        if stated != figures[name]:
            defects.append("proposition : %s annoncé à %d dans son texte, compté %d dans la note"
                           % (name, stated, figures[name]))
    seen = ["proposition — %d cartes comparées une à une : titre, classe, sort, motif" % len(cards),
            "proposition — %d titres identiques à l'octet au `title_fr` du CSV" % identical,
            "proposition — bilan par famille : %d lignes comparées" % len(proposition["bilan"]),
            "proposition — %d chiffres annoncés dans son texte, comparés" % len(proposition["anchors"])]
    if typos:
        seen.append("typographie — proposition : ne diffère que par la typographie (%s)" % ", ".join(typos))
    return defects, seen


def check_audit(audit, rows, by_pk, sections):
    """La note contre l'audit : classe et motif de chaque carte, titres, compte par famille."""
    defects, typos = [], []
    cards, families = audit
    counted = {entry[0]: tuple(entry[1:]) for entry in families}
    compared = 0
    for row in rows:
        if row["pk"] not in cards:
            defects.append("pk %s : absent de l'audit" % row["pk"])
            continue
        compared += 1
        title, classe, motif = cards[row["pk"]]
        if classe != row["classe"]:
            defects.append("pk %s : classe %r dans la note, %r dans l'audit" % (row["pk"], row["classe"], classe))
        if motif != row["motif"]:
            if same_typography(motif, row["motif"]):
                typos.append("motif, pk %s" % row["pk"])
            else:
                defects.append("pk %s : le motif de la note diffère de l'audit" % row["pk"])
        source = by_pk.get(row["pk"])
        if source is not None and source["card"] == "1" and title != source["title_fr"]:
            if same_typography(title, source["title_fr"]):
                typos.append("titre, pk %s" % row["pk"])
            else:
                defects.append("audit, pk %s : le titre %r n'est pas le `title_fr` du CSV" % (row["pk"], title))
    for section in sections:
        mine = section["rows"]
        counts = (len(mine),) + tuple(sum(1 for row in mine if row["classe"] == c) for c in "ABC")
        if section["family"] in counted and counted[section["family"]] != counts:
            defects.append("famille %r : l'audit compte (cartes, A, B, C) = %s, la note %s"
                           % (section["family"], counted[section["family"]], counts))
    seen = ["audit — %d lignes de carte, %d familles comparées" % (compared, len(families))]
    if typos:
        seen.append("typographie — audit : ne diffère que par la typographie (%s)" % ", ".join(typos))
    return defects, seen


# ---------------------------------------------------------------- entrée

def shown(path, root):
    try:
        return os.path.relpath(path, root).replace(os.sep, "/")
    except ValueError:                                  # un autre disque, sous Windows
        return path


def utf8(path, root=ROOT):
    """Le texte d'un fichier en UTF-8. Un `>` de Windows PowerShell 5.1 écrit de l'UTF-16."""
    with io.open(path, encoding="utf-8") as handle:
        try:
            return handle.read()
        except UnicodeDecodeError as exc:
            raise Instrument("%s n'est pas de l'UTF-8 (%s) — un `>` de Windows PowerShell 5.1 écrit de l'UTF-16"
                             % (shown(path, root), exc))


def run(argv=None, root=ROOT):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except AttributeError:
            pass
    parser = argparse.ArgumentParser(description="Recompte la note de cadrage #986 contre le CSV et ses sources.")
    parser.add_argument("--repo", default=root, help="racine du dépôt git (défaut : celui qui contient l'instrument)")
    parser.add_argument("--ref", default="HEAD", help="révision git d'où lire le CSV (défaut : HEAD)")
    parser.add_argument("--note", default=os.path.join(ROOT, NOTE_PATH), help="la note de cadrage")
    parser.add_argument("--proposition", help="corps du commentaire c.7340933357 (proposition validée), en markdown")
    parser.add_argument("--audit", help="corps du commentaire c.5448310820 (audit #987), en markdown")
    args = parser.parse_args(argv)
    root = args.repo
    try:
        nodes = load_csv(git_blob(root, args.ref, CSV_PATH))
        note = parse_note(utf8(args.note, root))
        sources = []
        for path, reader in ((args.proposition, parse_proposition), (args.audit, parse_audit)):
            if not path:
                sources.append(None)
                continue
            sources.append(reader(utf8(path, root)))
    except (Instrument, OSError) as exc:
        print("→ INSTRUMENT : %s" % exc)
        return 2
    proposition, audit = sources
    print("CSV  %s @ %s — %d rangées" % (CSV_PATH, args.ref, len(nodes)))
    print("note %s" % shown(args.note, root))
    for name, path in (("proposition", args.proposition), ("audit", args.audit)):
        if path:
            print("%s %s" % (name.ljust(4), shown(path, root)))
    defects, seen, figures = check(note, nodes, proposition, audit)
    for line in seen:
        print("OK  " + line)
    for name, value in figures.items():
        print("     %-46s %s" % (name, value))
    for defect in defects:
        print("KO  " + defect)
    if not defects:
        print("→ PASS")
        return 0
    print("→ FAIL (%d défaut%s)" % (len(defects), "" if len(defects) == 1 else "s"))
    return 1


if __name__ == "__main__":
    sys.exit(run())
