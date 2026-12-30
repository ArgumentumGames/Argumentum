#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de `tools/986-virtues-cadrage-recount.py` — stdlib + git, aucune donnée du dépôt.

    python -I tools/test_986-virtues-cadrage-recount.py

POURQUOI. Un instrument de recomptage qui ne voit rien répond PASS. Chaque défaut qu'il est
censé voir est produit ici sur un petit corpus écrit à la main (7 rangées, 6 cartes), et la
liste des défauts est affirmée ENTIÈRE : autant de défauts que de motifs, chacun égal à son
motif d'un bout à l'autre, aucun de plus. Un défaut non nommé est du bruit ; un défaut attendu
qui manque est un aveugle.

LE CORPUS. La carte racine (pk 0, profondeur 0) porte sa propre famille dans le CSV et la note
la range sous « Famille Un ». Le pk 3 n'est pas une carte (`card` vide), le pk 89 est l'option
non tranchée, le pk 5 porte une apostrophe typographique. Par défaut les totaux de la note et
ses deux sources (proposition validée, audit) SUIVENT ses cartes : une mutation porte alors
le seul défaut qu'elle cause — sauf quand le test donne le total à contredire. Les quinze
chiffres du corpus sont écrits à la main dans `FIGURES`, jamais calculés par l'instrument.

CE QUI EST ÉPINGLÉ
  1.    note saine : aucun défaut, chiffres et constats exacts — en LF comme en CRLF
  2-9.  la note contre le CSV : pk manquant, étranger, en double ; titre modifié ; différence
         de typographie seule ; carte sous la mauvaise famille ; classe contredisant son sort ;
         sort inconnu (et non compté)
  10-12 titres de section, bilan par famille, les deux chiffres de l'option « Raisonnement
         jalonné », dans les quatre sorts du pk 89
  13-15 table absente (INSTRUMENT, jamais PASS), table vide (mesuré), table dans un bloc de
         code (non lue) ; tableau des chiffres ; table des négations
  16    CSV illisible : INSTRUMENT — y compris un CSV qui n'est pas de l'UTF-8, dont le
         décodage planterait et rendrait le code de FAIL
  17-22 l'audit ; la proposition carte à carte ; un sort faux dans les deux tables, vu par les
         chiffres annoncés ; cartes absentes ; bilan et annonces de la proposition ; sources
         illisibles
  23-25 par la ligne de commande, sur un dépôt git jetable : 0 / 1 / 2, et le CSV lu dans le
         blob, pas dans le fichier de travail ; une note, une proposition ou un audit en
         UTF-16 (ce qu'écrit un `>` de Windows PowerShell 5.1) rendent 2, pas un traceback
  26    un pk qui n'est pas un nombre : un défaut nommé, jamais un plantage ; le tri le place
         après les nombres ; la note et l'audit restent lisibles, la proposition refuse
  27    une négation citée deux fois est vue : compter avant de dédupliquer
  28    par la ligne de commande : un pk non numérique rend 1 avec un `→ FAIL` nommant la
         valeur — sans cette garde, le `ValueError` du tri rendait 1 sans verdict, sur stderr
  29    « ² » passe `isdigit()` et fait lever `int()` : les quatre gardes de nombres que `int()`
         lit ensuite le refusent nominativement (`isdecimal`) — INSTRUMENT dans les deux
         sources, défaut nommé dans la note

LES DEUX HELPERS. `verdict(read)` attend un verdict et échoue NOMMÉMENT si autre chose sort —
un Instrument, ou une exception quelconque ; `instrument(text, reader, expected)` attend
INSTRUMENT et échoue nommément sur toute autre exception. Sans eux, retirer une garde
laisserait sortir une exception, et la batterie de mutants compterait ces cas « rouges
seulement par plantage » : vus, mais pas comme un refus nommé. Le code de sortie est affirmé
AVANT la lecture de la dernière ligne de la sortie : un traceback laisse stdout vide, et un
IndexError masquerait le défaut.

CE QUI N'EST PAS ÉPINGLÉ : que la vraie note s'accorde avec le vrai CSV. C'est le rôle de
l'instrument (`python -I tools/986-virtues-cadrage-recount.py --ref REF`) ; son résultat sur
une révision est une mesure datée, pas un contrat de CI — la colonne `card` doit changer.
"""
import collections
import copy
import csv
import importlib.util
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "986-virtues-cadrage-recount.py")
_spec = importlib.util.spec_from_file_location("recount_986", TOOL)      # un nom à tirets ne s'importe pas
rec = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rec)

# ------------------------------------------------------------------ le corpus, écrit à la main
GARDE = "Garde telle quelle"
RELUE = "Garde, relue (geste à rendre visible)"
REPERE = "Repère"
REECRITE = "Négation — réécrire « Titre neuf »"
AUTRE = "Négation — réécrire « Titre autre »"
GESTE = "Négation — garder comme geste"
SORTIE = "Négation — sortir du paquet"
M_ROOT = "propriété de l’argument ; miroir direct du sophisme"
M_UN, M_DEUX = "déjà une disposition", "reformulable en disposition"
M_JALONNE, M_QUATRE = "propriété de l’argument", "négation pure"
M_CINQ = "négation pure"

NATURE = {GARDE: "gardée telle quelle", RELUE: "gardée relue", REPERE: "Repère",
          REECRITE: "négation réécrite", AUTRE: "négation réécrite",
          GESTE: "négation gardée comme geste", SORTIE: "négation hors paquet"}
KEPT_NATURES = ("gardée telle quelle", "gardée relue")
NEGATION_NATURES = ("négation réécrite", "négation gardée comme geste", "négation hors paquet")
IN_PACK = KEPT_NATURES + ("négation réécrite", "négation gardée comme geste")
OPTION = "Option « Raisonnement jalonné »"
WORDS = {0: "aucune", 1: "une", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq"}
L = r"ligne \d+"                                     # un numéro de ligne, jamais affirmé


def node(pk, path, depth, family, title, description, card="1"):
    return {"pk": pk, "path": path, "depth": depth, "family_fr": family, "title_fr": title,
            "description_fr": description, "card": card}


NODES = [
    node("0", "0", "0", "Famille Racine", "Racine", "Description racine."),
    node("1", "0.1", "1", "Famille Un", "Titre un", "Description un."),
    node("2", "0.1.1", "2", "Famille Un", "Titre deux", "Description deux."),
    node("3", "0.1.2", "2", "Famille Un", "Titre trois", "Description trois.", card=""),
    node("4", "0.2", "1", "Famille Deux", "Titre quatre", "Description quatre."),
    node("5", "0.2.1", "2", "Famille Deux", "Titre de l’autre", "Description cinq."),
    node("89", "0.2.2", "2", "Famille Deux", "Titre jalonné", "Description jalonnée."),
]
TITLE = {row["pk"]: row["title_fr"] for row in NODES}
STRAIGHT = "Titre de l'autre"                         # le titre du pk 5, apostrophe droite

# les lignes de la note : (pk, classe, motif, sort)
CARDS = collections.OrderedDict([
    ("Famille Un", [("0", "C", M_ROOT, REPERE), ("1", "A", M_UN, GARDE), ("2", "B", M_DEUX, RELUE)]),
    ("Famille Deux", [("89", "C", M_JALONNE, REPERE), ("4", "C", M_QUATRE, REECRITE),
                      ("5", "C", M_CINQ, AUTRE)])])

# (cartes, gardées, Repères, négations, cartes du paquet après) — comptés à la main
HAND_COUNTED = collections.OrderedDict([("Famille Un", (3, 2, 1, 0, 2)), ("Famille Deux", (3, 0, 1, 2, 2))])
BILAN_ROWS = [(family,) + entry for family, entry in HAND_COUNTED.items()] + [("Total", 6, 2, 2, 2, 4)]
# les quinze chiffres, comptés à la main : 6 cartes = 1 A + 1 B + 4 C ; 2 gardées, 2 Repères,
# 2 négations réécrites ; le paquet garde 1, 2, 4, 5 ; l'option rend le pk 89 : 5 cartes, 1 Repère
FIGURES = collections.OrderedDict([
    ("Rangées du CSV", 7), ("Cartes du deck", 6), ("Classe A", 1), ("Classe B", 1), ("Classe C", 4),
    ("Gardées (A + B)", 2), ("Repères", 2), ("Négations", 2), ("Négations réécrites", 2),
    ("Négation gardée comme geste", 0), ("Négations hors paquet", 0), ("Paquet après", 4),
    ("Cartes hors paquet", 2), (OPTION + " : paquet", 5), (OPTION + " : Repères", 1)])
# (carte, description, sort, piste, pourquoi)
NEGATIONS = [("4 — Titre quatre", "Description quatre.", REECRITE, "piste quatre", "pourquoi quatre"),
             ("5 — Titre de l’autre", "Description cinq.", AUTRE, "piste cinq", "pourquoi cinq")]
# (famille, cartes, A, B, C), compté à la main
AUDIT_FAMILIES = [("Famille Un", 3, 1, 1, 1), ("Famille Deux", 3, 0, 0, 3)]
# les trois phrases de la proposition dont l'instrument lit huit chiffres
ANCHORS = [
    "Elles portent sur les mêmes 6 cartes (`card == \"1\"` sur 7 nœuds).",
    "Les négations : (deux réécrites, aucune gardée, aucune sortie), le paquet compte **4 cartes**.",
    "Si vous la retenez : 1 Repères et 5 cartes dans le paquet."]

CARDS_HEADER = ["pk", "Titre (`title_fr`, CSV `test`)", "Classe (audit #987)",
                "Sort (proposition validée)", "Motif (audit #987)"]
BILAN_HEADER = ["Famille", "Cartes", "Gardées", "Repères", "Négations", "Paquet après"]
NEGATIONS_HEADER = ["Carte", "Description actuelle (fr)", "Sort", "Piste", "Pourquoi"]
FIGURES_HEADER = ["Chiffre", "Valeur", "Nature"]
PROPOSITION_HEADER = ["pk", "Titre (CSV au 01/12)", "Sort proposé", "Motif (audit #987, po-2024, 28/08)"]
PROPOSITION_BILAN_HEADER = ["Famille", "Cartes aujourd'hui", "Gardées", "Repères", "Négations"]
AUDIT_HEADER = ["pk", "Titre", "Cl.", "Justification"]
FIELDS = (("classe", 1), ("motif", 2), ("sort", 3))


# ------------------------------------------------------------------ les cartes, mutées
def fresh():
    """Une copie profonde des cartes de la note."""
    return copy.deepcopy(CARDS)


def edit(cards, family, pk, **fields):
    """Une carte changée — `classe`, `motif` ou `sort`."""
    out = {name: list(rows) for name, rows in (CARDS if cards is None else cards).items()}
    out[family] = [(row[0],) + tuple(fields[name] if name in fields else row[index]
                                     for name, index in FIELDS) if row[0] == pk else row
                   for row in out[family]]
    return out


def drop(cards, family, *pks):
    out = {name: [row for row in rows if not (name == family and row[0] in pks)]
           for name, rows in (CARDS if cards is None else cards).items()}
    return out


def add(cards, family, row):
    out = {name: list(rows) for name, rows in (CARDS if cards is None else cards).items()}
    out[family].append(row)
    return out


def move(cards, out_of, into, *pks):
    cards = CARDS if cards is None else cards
    out = drop(cards, out_of, *pks)
    out[into] = out[into] + [row for row in cards[out_of] if row[0] in pks]
    return out


def sections_of(cards=None):
    return [(family, list(rows)) for family, rows in (CARDS if cards is None else cards).items()]


def source_title(pk):
    """Le titre tel que les sources l'écrivent : apostrophe droite pour le pk 5."""
    return STRAIGHT if pk == "5" else TITLE.get(pk, "Titre " + pk)


# ------------------------------------------------------------------ les totaux, écrits ici
def count(sections, nodes):
    """(cartes, gardées, Repères, négations, après) par famille — indépendamment de l'instrument."""
    deck = [row for row in nodes if row["card"] == "1"]
    out = collections.OrderedDict()
    for family, rows in sections:
        natures = [NATURE[sort] for _, _, _, sort in rows if sort in NATURE]
        listed = {pk for pk, _, _, _ in rows}
        own = [row for row in deck if row["family_fr"] == family and row["depth"] != "0"]
        own += [row for row in deck if row["depth"] == "0" and row["pk"] in listed]
        out[family] = (len(own), sum(nature in KEPT_NATURES for nature in natures),
                       natures.count("Repère"), sum(nature in NEGATION_NATURES for nature in natures),
                       sum(nature in IN_PACK for nature in natures))
    return out


def figures_of(sections, nodes):
    """Les quinze chiffres de la note entière — indépendamment de l'instrument."""
    rows = [row for _, section in sections for row in section]
    natures = [NATURE[sort] for _, _, _, sort in rows if sort in NATURE]
    classes = collections.Counter(classe for _, classe, _, _ in rows)
    after = sum(nature in IN_PACK for nature in natures)
    option = any(pk == "89" and NATURE.get(sort) == "Repère" for pk, _, _, sort in rows)
    out = collections.OrderedDict()
    out["Rangées du CSV"] = len(nodes)
    out["Cartes du deck"] = sum(row["card"] == "1" for row in nodes)
    for letter in "ABC":
        out["Classe " + letter] = classes[letter]
    out["Gardées (A + B)"] = sum(nature in KEPT_NATURES for nature in natures)
    out["Repères"] = natures.count("Repère")
    out["Négations"] = sum(nature in NEGATION_NATURES for nature in natures)
    out["Négations réécrites"] = natures.count("négation réécrite")
    out["Négation gardée comme geste"] = natures.count("négation gardée comme geste")
    out["Négations hors paquet"] = natures.count("négation hors paquet")
    out["Paquet après"] = after
    out["Cartes hors paquet"] = natures.count("Repère") + natures.count("négation hors paquet")
    out[OPTION + " : paquet"] = after + (1 if option else 0)
    out[OPTION + " : Repères"] = natures.count("Repère") - (1 if option else 0)
    return out


def announcements(whole):
    """Les trois phrases de la proposition, écrites d'après ses chiffres."""
    return [
        "Elles portent sur les mêmes %d cartes (`card == \"1\"` sur %d nœuds)."
        % (whole["Cartes du deck"], whole["Rangées du CSV"]),
        "Les négations : (%s réécrites, %s gardée, %s sortie), le paquet compte **%d cartes**."
        % (WORDS[whole["Négations réécrites"]], WORDS[whole["Négation gardée comme geste"]],
           WORDS[whole["Négations hors paquet"]], whole["Paquet après"]),
        "Si vous la retenez : %d Repères et %d cartes dans le paquet."
        % (whole[OPTION + " : Repères"], whole[OPTION + " : paquet"])]


def total_of(counted, width):
    return tuple(sum(entry[k] for entry in counted.values()) for k in range(width))


# ------------------------------------------------------------------ les trois textes
def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]


def line_of(text, line):
    """Le numéro d'une ligne dans un texte — pour les messages qui portent le leur."""
    return text.splitlines().index(line) + 1


def note(cards=None, sections=None, nodes=None, heads=None, bilan=None, figures=None, negations=None,
         titles=None, extra=(), skip=(), tables=True, block=(), tail=(), crlf=False):
    """La note de cadrage du corpus : sections de famille, bilan, négations, chiffres.

    Par défaut chaque total suit les cartes données. Un total donné (`heads`, `bilan`,
    `figures`) remplace le sien ; une valeur `None` retire un chiffre ; une liste vide laisse
    la table sans ligne ; `skip` retire la table entière ; `block` l'ajoute dans un bloc de
    code ; `tail` ajoute des lignes brutes à la fin, hors de toute table.
    """
    sections = sections_of(cards) if sections is None else list(sections)
    nodes = NODES if nodes is None else nodes
    titles = titles or {}
    counted = count(sections, nodes)
    supplied_heads = heads or {}
    heads = {family: entry[:4] for family, entry in counted.items()}
    heads.update(supplied_heads)
    if bilan is None:
        bilan = [(family,) + counted[family] for family in counted] + [("Total",) + total_of(counted, 5)]
    derived = figures_of(sections, nodes)
    if figures is not None:
        derived.update(figures)
        derived = collections.OrderedDict((name, value) for name, value in derived.items() if value is not None)
    lines = ["# Note de cadrage (corpus de test)", "", "## 4. Table carte par carte", ""]
    for family, rows in sections:
        cartes, gardees, reperes, nombre = heads[family]
        lines += ["### %s — %d cartes : %d gardées, %d Repères, %d négation(s)"
                  % (family, cartes, gardees, reperes, nombre), ""]
        if tables:
            lines += table(CARDS_HEADER, [(pk, titles.get(pk, TITLE.get(pk, "Titre " + pk)), classe, sort, motif)
                                          for pk, classe, motif, sort in rows]) + [""]
    if "bilan" not in skip:
        lines += ["## 3. Bilan par famille", ""] + table(BILAN_HEADER, bilan) + [""]
    if "negations" not in skip:
        lines += ["## 5. Les négations", ""] + table(NEGATIONS_HEADER,
                                                     NEGATIONS if negations is None else negations) + [""]
    if "figures" not in skip:
        order = [name for name in rec.FIGURES if name in derived] + \
                [name for name in derived if name not in rec.FIGURES]
        lines += ["## 12. Recompter", ""] + table(FIGURES_HEADER,
                                                  [(name, derived[name], "mesuré") for name in order]
                                                  + list(extra)) + [""]
    if block:
        lines += ["```markdown"] + list(block) + ["```", ""]
    lines += list(tail)
    text = "\n".join(lines) + "\n"
    return text.replace("\n", "\r\n") if crlf else text


def proposition_text(cards=None, nodes=None, bilan=None, anchors=None, titles=None, motifs=None,
                     classes=None, sorts=None, without=()):
    """Le corps de la proposition validée : ses tables, son bilan, ses trois annonces.

    Par défaut tables, bilan et annonces suivent les cartes données. `anchors` donné fixe les
    annonces : le texte de la proposition ne suit alors pas ses tableaux.
    """
    sections = sections_of(cards)
    nodes = NODES if nodes is None else nodes
    titles, motifs, classes, sorts = titles or {}, motifs or {}, classes or {}, sorts or {}
    counted = count(sections, nodes)
    said = announcements(figures_of(sections, nodes)) if anchors is None else list(anchors)
    if bilan is None:
        bilan = [(family,) + counted[family][:4] for family in counted] + [("Total",) + total_of(counted, 4)]
    lines = [said[0], ""]
    for family, rows in sections:
        lines += table(PROPOSITION_HEADER,
                       [(pk, titles.get(pk, source_title(pk)),
                         sorts.get(pk, sort) + (" (reco)" if NATURE.get(sort) in NEGATION_NATURES else ""),
                         "%s — %s" % (classes.get(pk, classe), motifs.get(pk, motif)))
                        for pk, classe, motif, sort in rows if pk not in without]) + [""]
    lines += table(PROPOSITION_BILAN_HEADER,
                   [tuple("**%s**" % cell for cell in entry) if entry[0] == "Total" else entry
                    for entry in bilan]) + [""]
    return "\n".join(lines + said[1:]) + "\n"


def audit_text(cards=None, families=None, titles=None, motifs=None, classes=None, without=()):
    """Le corps de l'audit #987 : un compte par famille, puis (pk, titre, classe, justification)."""
    sections = sections_of(cards)
    titles, motifs, classes = titles or {}, motifs or {}, classes or {}
    if families is None:
        families = [(family, len(rows)) + tuple(sum(classe == letter for _, classe, _, _ in rows)
                                                for letter in "ABC") for family, rows in sections]
    lines = table(["Famille", "Cartes", "A", "B", "C", "Taux C"],
                  [("%d. %s" % (number, family), cartes, a, b, c, "—")
                   for number, (family, cartes, a, b, c) in enumerate(families, 1)]) + [""]
    for number, (family, rows) in enumerate(sections, 1):
        lines += ["#### Famille %d — %s" % (number, family), ""]
        lines += table(AUDIT_HEADER,
                       [(pk, titles.get(pk, source_title(pk)), classes.get(pk, classe), motifs.get(pk, motif))
                        for pk, classe, motif, _ in rows if pk not in without]) + [""]
    return "\n".join(lines) + "\n"


def csv_bytes(nodes=None, header=None):
    """Le CSV du corpus : BOM, CRLF, une colonne de plus que celles que l'instrument lit."""
    nodes = NODES if nodes is None else nodes
    header = list(rec.COLUMNS) + ["note"] if header is None else list(header)
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\r\n", extrasaction="ignore")
    writer.writeheader()
    for row in nodes:
        writer.writerow(row)
    return b"\xef\xbb\xbf" + buffer.getvalue().encode("utf-8")


def judge(text, cards=None, nodes=None, proposition=None, audit=None):
    """La note contre le CSV, puis contre deux sources qui suivent ses cartes — sauf si on les donne."""
    if proposition is None:
        proposition = proposition_text(cards=cards, nodes=nodes)
    if audit is None:
        audit = audit_text(cards=cards)
    return rec.check(rec.parse_note(text), list(NODES if nodes is None else nodes),
                     rec.parse_proposition(proposition), rec.parse_audit(audit))


def alone(text, nodes=None):
    """La note contre le CSV seul, sans aucune source."""
    return rec.check(rec.parse_note(text), list(NODES if nodes is None else nodes))


class Contract(unittest.TestCase):
    """La liste des défauts, affirmée entière."""

    def exact(self, defects, *patterns):
        """Autant de défauts que de motifs — chacun égal, d'un bout à l'autre, à un motif ; aucun de plus."""
        self.assertEqual(len(defects), len(patterns), defects)
        left = list(defects)
        for pattern in patterns:
            hits = [defect for defect in left if re.fullmatch(pattern, defect, re.S)]
            self.assertTrue(hits, "\nattendu : %s\nreçu   : %s" % (pattern, defects))
            left.remove(hits[0])

    def only(self, defects, pattern):
        """Un seul défaut, et c'est celui-ci."""
        self.exact(defects, pattern)

    def verdict(self, read):
        """Ce que dit `read()` — un Instrument, ou toute autre exception, là où un verdict est
        attendu est un échec nommé : la batterie de mutants compte les plantages à part, et ce
        compte doit rester vide."""
        try:
            return read()
        except rec.Instrument as exc:
            self.fail("Instrument levé là où un verdict était attendu : %s" % exc)
        except Exception as exc:                             # pylint: disable=broad-except
            self.fail("autre exception là où un verdict était attendu — %s : %s"
                      % (type(exc).__name__, exc))

    def instrument(self, text, reader, expected):
        """Le texte est illisible pour l'instrument : INSTRUMENT, et rien d'autre — ni PASS ni FAIL.

        `expected` est le message exact ; préfixé par `re:`, une expression rationnelle entière
        (les messages qui portent un numéro de ligne).
        """
        try:
            reader(text)
        except rec.Instrument as exc:
            message = str(exc)
        except Exception as exc:                             # pylint: disable=broad-except
            # Une garde retirée laisse sortir une autre exception : vue, mais ce n'est pas un refus.
            self.fail("autre exception que Instrument — %s : %s" % (type(exc).__name__, exc))
        else:
            self.fail("aucun Instrument levé")
        if expected.startswith("re:"):
            self.assertTrue(re.fullmatch(expected[3:], message, re.S), message)
        else:
            self.assertEqual(message, expected)


class NoteAgainstCsv(Contract):
    """La note contre le CSV."""

    def test_01_a_faithful_note_has_no_defect_and_the_figures_are_the_hand_made_ones(self):
        self.assertEqual(list(FIGURES), list(rec.FIGURES))
        self.assertEqual(count(sections_of(), NODES), HAND_COUNTED)
        self.assertEqual(figures_of(sections_of(), NODES), FIGURES)
        self.assertEqual(announcements(FIGURES), ANCHORS)
        self.assertEqual(rec.parse_audit(audit_text())[1], AUDIT_FAMILIES)
        for text in (note(), note(crlf=True)):
            defects, seen, figures = judge(text)
            self.assertEqual(defects, [])
            self.assertEqual(collections.OrderedDict((name, figures[name]) for name in FIGURES), FIGURES)
            self.assertEqual(seen, [
                "pk — 6 lignes dans la note, 6 cartes dans le deck (`card == \"1\"`)",
                "titre — 6 lignes de carte comparées à l'octet à `title_fr`",
                "carte racine : pk 0, `family_fr` = 'Famille Racine' dans le CSV, comptée sous 'Famille Un'",
                "titres de section — 2 recalculés",
                "bilan par famille — 3 lignes recalculées",
                "tableau des chiffres — 15 chiffres recalculés",
                "table des négations — 2 lignes relues",
                "proposition — 6 cartes comparées une à une : titre, classe, sort, motif",
                "proposition — 5 titres identiques à l'octet au `title_fr` du CSV",
                "proposition — bilan par famille : 3 lignes comparées",
                "proposition — 8 chiffres annoncés dans son texte, comparés",
                "typographie — proposition : ne diffère que par la typographie (titre, pk 5)",
                "audit — 6 lignes de carte, 2 familles comparées",
                "typographie — audit : ne diffère que par la typographie (titre, pk 5)"])
        # la racine porte ici la famille d'une section : elle reste comptée une fois, pas deux
        same_family = [dict(NODES[0], family_fr="Famille Un")] + NODES[1:]
        defects, seen, _ = judge(note(), nodes=same_family)
        self.assertEqual(defects, [])
        self.assertIn("carte racine : pk 0, `family_fr` = 'Famille Un' dans le CSV, comptée sous 'Famille Un'",
                      seen)

    def test_02_a_card_of_the_deck_missing_from_the_note_is_named_and_only_it(self):
        cards = drop(None, "Famille Un", "2")
        self.assertEqual([row[0] for row in cards["Famille Un"]], ["0", "1"])      # le témoin : elle est partie
        defects, _, _ = judge(note(cards=cards), cards=cards)
        self.only(defects, "pk 2 : absent de la note")

    def test_26_a_pk_that_is_not_a_number_is_named_and_never_crashes_the_sort(self):
        # Reproduit la contre-lecture po-2023 : `| 0 |` → `| zero |` faisait lever le
        # `ValueError` de `sorted(..., key=int)` — sortie 1, sans verdict final.
        cards = add(None, "Famille Deux", ("zero", "C", M_QUATRE, REPERE))
        defects, _, _ = alone(note(cards=cards))
        self.exact(defects, r"ligne \d+ : pk 'zero' n'est pas un nombre",
                   "pk zero : étranger au deck")                        # après les nombres, sans exception
        for reader, text in ((rec.parse_note, note(cards=cards)),         # la note reste lisible : le défaut
                             (rec.parse_audit, audit_text(cards=cards))):  # est du ressort du verdict, pas
            with self.subTest(reader=reader.__name__):                    # d'un refus d'instrument
                reader(text)                         # un pk non numérique n'empêche pas de lire la note
        self.instrument(proposition_text(cards=cards), rec.parse_proposition,
                        r"re:proposition ligne \d+ : pk 'zero' n'est pas un nombre")

    def test_27_a_negation_listed_twice_is_seen_before_deduplication(self):
        # Le compte précède le `set` : deux lignes pour la même négation ne s'effacent plus.
        defects, seen, _ = alone(note(negations=NEGATIONS + NEGATIONS[:1]))
        self.only(defects, "pk 4 : négation en double dans la table des négations")
        self.assertIn("table des négations — 3 lignes relues", seen)    # les 3 lignes sont lues
        self.exact(alone(note(negations=[NEGATIONS[0], NEGATIONS[0]]))[0],     # le doublon ne masque pas
                   "pk 4 : négation en double dans la table des négations",   # la négation absente
                   "pk 5 : négation absente de la table des négations")

    def test_28_a_pk_that_is_not_a_number_is_a_named_fail_from_the_command_line(self):
        repo = Repo()
        self.addCleanup(repo.discard)
        repo.write(rec.NOTE_PATH, note(cards=add(None, "Famille Deux", ("zero", "C", M_QUATRE, REPERE))))
        repo.commit("pk non numérique")
        code, out = repo.run(proposition=False, audit=False)
        # Avant la garde : 1 aussi — mais par un `ValueError` sur stderr, sans ligne de verdict.
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[-3:],
                         ["KO  ligne %d : pk 'zero' n'est pas un nombre"
                          % line_of(note(cards=add(None, "Famille Deux", ("zero", "C", M_QUATRE, REPERE))),
                                    "| zero | Titre zero | C | Repère | " + M_QUATRE + " |"),
                          "KO  pk zero : étranger au deck", "→ FAIL (2 défauts)"])

    def test_29_a_superscript_two_is_not_a_number_for_a_guard_that_int_reads_next(self):
        # « ² » passe `isdigit()` alors que `int('²')` lève ValueError : une garde de nombres
        # écrite avec `isdigit` laissait passer la cellule, et le plantage remplaçait le refus —
        # le défaut relevé par la contre-lecture, sur une autre garde. Les deux gardes des
        # sources refusent (INSTRUMENT) ; les deux de la note nomment (FAIL).
        two = "²"
        self.assertTrue(two.isdigit())                       # le témoin de la prémisse : c'est bien
        with self.assertRaises(ValueError):                  # `isdigit` qui dit vrai à tort
            int(two)
        self.instrument(proposition_text(bilan=[("Famille Un", two, 2, 1, 0), ("Famille Deux", 3, 0, 1, 2),
                                                ("Total", 6, 2, 2, 2)]),
                        rec.parse_proposition,
                        r"re:proposition ligne \d+ : « famille \| 4 nombres » attendu, .+")
        self.instrument(audit_text(families=[("Famille Un", two, 1, 1, 1), ("Famille Deux", 3, 0, 0, 3)]),
                        rec.parse_audit,
                        r"re:audit ligne \d+ : « N\. famille \| 4 nombres \| taux » attendu, .+")
        self.only(self.verdict(lambda: alone(note(bilan=[("Famille Un", two, 2, 1, 0, 2),
                                                         ("Famille Deux", 3, 0, 1, 2, 2),
                                                         ("Total", 6, 2, 2, 2, 4)]))[0]),
                 r"ligne \d+ du bilan : 6 colonnes attendues, la seconde et les suivantes des nombres")
        self.only(self.verdict(lambda: alone(note(figures={"Cartes du deck": two}))[0]),
                  "chiffre 'Cartes du deck' : ² annoncé, 6 compté")

    def test_03_a_row_that_is_not_a_card_or_is_unknown_is_stranger_to_the_deck(self):
        cards = add(add(None, "Famille Deux", ("3", "C", M_QUATRE, REPERE)), "Famille Deux",
                    ("77", "C", M_QUATRE, REPERE))
        defects, _, figures = judge(note(cards=cards, titles={"3": "Titre trois", "77": "Titre soixante-dix-sept"}),
                                    cards=cards)
        self.only(defects, "pk 3, 77 : étranger au deck")
        self.assertEqual((figures["Classe C"], figures["Repères"]), (6, 4))   # ils comptent quand même

    def test_04_a_card_or_a_section_read_twice_is_named(self):
        doubled = add(None, "Famille Un", CARDS["Famille Un"][1])
        defects, _, figures = alone(note(cards=doubled))
        self.only(defects, "pk 1 : en double dans la note")
        self.assertEqual((figures["Classe A"], figures["Paquet après"]), (2, 5))
        twice = [("Famille Un", CARDS["Famille Un"]), ("Famille Un", CARDS["Famille Un"]),
                 ("Famille Deux", CARDS["Famille Deux"])]
        self.exact(alone(note(sections=twice))[0],
                   "section en double : Famille Un", "pk 0, 1, 2 : en double dans la note")

    def test_05_an_altered_title_is_named_with_its_line(self):
        defects, _, _ = judge(note(titles={"1": "Titre un, modifié"}))
        self.only(defects, L + ", pk 1 : le titre de la note n'est pas le `title_fr` du CSV")

    def test_06_a_typography_only_difference_is_said_and_never_a_defect_of_the_sources(self):
        said = L + ", pk 5 : le titre de la note n'est pas le `title_fr` du CSV \\(à la typographie près\\)"
        for variant in ("Titre de l'autre", "Titre  de l’autre", "« Titre de l’autre »", "Titre de l’autre”",
                        "Titre\tde l’autre"):
            with self.subTest(variant=variant):
                self.only(judge(note(titles={"5": variant}))[0], said)
        self.only(judge(note(titles={"5": "Titre de l’autres"}))[0],
                  L + ", pk 5 : le titre de la note n'est pas le `title_fr` du CSV")
        audit = audit_text(motifs={"0": "propriété de l'argument ; miroir  direct du sophisme"})
        proposition = proposition_text(motifs={"2": "reformulable  en disposition"})
        defects, seen, _ = judge(note(), proposition=proposition, audit=audit)
        self.assertEqual(defects, [])
        self.assertIn("typographie — audit : ne diffère que par la typographie (motif, pk 0, titre, pk 5)", seen)
        self.assertIn("typographie — proposition : ne diffère que par la typographie (motif, pk 2, titre, pk 5)",
                      seen)

    def test_07_a_card_filed_under_the_wrong_family_is_named_with_both_families(self):
        cards = move(None, "Famille Deux", "Famille Un", "4")
        self.assertEqual([row[0] for row in cards["Famille Un"]], ["0", "1", "2", "4"])   # le témoin
        defects, _, _ = judge(note(cards=cards), cards=cards)
        self.only(defects, L + ", pk 4 : rangé sous 'Famille Un', `family_fr` = 'Famille Deux'")
        back = move(cards, "Famille Un", "Famille Deux", "4")
        self.assertEqual(judge(note(cards=back), cards=back)[0], [])          # remise : plus rien

    def test_08_a_class_that_contradicts_its_sort_is_named_and_drives_the_class_figures(self):
        cards = edit(None, "Famille Un", "1", classe="B")
        defects, _, figures = judge(note(cards=cards), cards=cards)
        self.only(defects, L + ", pk 1 : classe 'B' avec le sort 'Garde telle quelle' \\(classe attendue : A\\)")
        self.assertEqual((figures["Classe A"], figures["Classe B"]), (0, 2))  # la classe lue est celle de la note
        cards = edit(None, "Famille Deux", "89", classe="A")
        defects, _, figures = judge(note(cards=cards), cards=cards)
        self.only(defects, L + ", pk 89 : classe 'A' avec le sort 'Repère' \\(classe attendue : C\\)")
        self.assertEqual((figures["Classe A"], figures["Classe C"]), (2, 3))

    def test_09_an_unknown_sort_is_named_and_counted_nowhere(self):
        for sort in ("Garde", "Repères", "Négation", "Négation — réécrire et sortir du paquet",
                     "garde telle quelle", "Garde, relue", "À réécrire"):
            with self.subTest(sort=sort):
                cards = edit(None, "Famille Un", "2", sort=sort)
                defects, _, figures = judge(note(cards=cards), cards=cards)
                self.only(defects, L + ", pk 2 : sort non reconnu : " + re.escape(repr(sort)))
                self.assertEqual((figures["Gardées (A + B)"], figures["Paquet après"]), (1, 3))
        cards = edit(None, "Famille Un", "2", sort="")
        self.only(judge(note(cards=cards), cards=cards)[0], L + r", pk 2 : sort non reconnu : ''")


class TotalsAgainstRows(Contract):
    """Les totaux de la note, recomptés de ses lignes."""

    def test_10_a_section_title_is_recounted(self):
        for head, said in (((3, 0, 1, 3), "3 négations annoncés, 2 comptés"),
                           ((3, 0, 0, 2), "0 Repères annoncés, 1 comptés"),
                           ((3, 1, 1, 2), "1 gardées annoncés, 0 comptés")):
            with self.subTest(head=head):
                self.only(judge(note(heads={"Famille Deux": head}))[0],
                          "titre de section 'Famille Deux' : " + said)
        self.only(judge(note(heads={"Famille Un": (4, 2, 1, 0)}))[0],
                  "titre de section 'Famille Un' : 4 cartes annoncés, 3 comptés")

    def test_11_the_family_table_is_recounted_line_by_line(self):
        self.only(judge(note(bilan=BILAN_ROWS[:1] + [("Famille Deux", 3, 0, 1, 2, 3)] + BILAN_ROWS[2:]))[0],
                  L + r" du bilan, Famille Deux : 3 cartes du paquet après annoncés, 2 comptés")
        self.only(judge(note(bilan=BILAN_ROWS[:2] + [("Total", 6, 2, 2, 1, 4)]))[0],
                  L + r" du bilan, Total : 1 négations annoncés, 2 comptés")
        self.only(judge(note(bilan=BILAN_ROWS[:1] + BILAN_ROWS[2:]))[0], "bilan : ligne absente : Famille Deux")
        self.only(judge(note(bilan=BILAN_ROWS[:1] + [("Famille Trois", 1, 1, 0, 0, 1)] + BILAN_ROWS[1:]))[0],
                  L + r" du bilan : 'Famille Trois' n'est pas une famille de la note")
        self.only(judge(note(bilan=BILAN_ROWS + [BILAN_ROWS[1]]))[0], "bilan : ligne en double : Famille Deux")
        for row in (("Total", 6, 2, 2, 2), ("Total", "six", 2, 2, 2, 4)):
            with self.subTest(row=row):
                self.only(judge(note(bilan=BILAN_ROWS[:2] + [row]))[0],
                          L + r" du bilan : 6 colonnes attendues, la seconde et les suivantes des nombres")
        self.assertEqual(judge(note(bilan=BILAN_ROWS[:2] + [("**Total**", "**6**", 2, 2, 2, 4)]))[0], [])   # en gras : lu

    def test_12_the_option_figures_follow_the_sort_of_pk_89_and_nothing_else(self):
        without = [row for row in NODES if row["pk"] != "89"]
        cards = drop(None, "Famille Deux", "89")
# le pk 89 est un Repère : il n'est ni dans le paquet ni hors des 2 Repères du corpus.
# Sans lui (6 rangées, 5 cartes) : C = 3 (0, 4, 5), 1 Repère, hors paquet 1, l'option ne rend rien → 4
        kept = collections.OrderedDict(FIGURES)
        kept.update([("Rangées du CSV", 6), ("Cartes du deck", 5), ("Classe C", 3), ("Repères", 1),
                     ("Cartes hors paquet", 1), (OPTION + " : paquet", 4)])
        defects, _, figures = judge(note(cards=cards, nodes=without), cards=cards, nodes=without)
        self.assertEqual(defects, [])
        self.assertEqual(collections.OrderedDict((name, figures[name]) for name in FIGURES), kept)
        # (sort du pk 89, classe, chiffres qui changent) — les autres restent ceux de `FIGURES`.
        # Gardé : il entre dans le paquet (5) ; geste : dans le paquet ET dans les négations (3) ;
        # sorti : dans les négations, pas dans le paquet (4) — l'option ne rend alors rien.
        for sort, letter, changed in (
                (GARDE, "A", [("Classe A", 2), ("Classe C", 3), ("Gardées (A + B)", 3), ("Repères", 1),
                              ("Paquet après", 5), ("Cartes hors paquet", 1)]),
                (GESTE, "C", [("Repères", 1), ("Négations", 3), ("Négation gardée comme geste", 1),
                              ("Paquet après", 5), ("Cartes hors paquet", 1)]),
                (SORTIE, "C", [("Repères", 1), ("Négations", 3), ("Négations hors paquet", 1),
                               (OPTION + " : paquet", 4)])):
            with self.subTest(sort=sort):
                cards = edit(None, "Famille Deux", "89", classe=letter, sort=sort)
                rows = NEGATIONS if sort == GARDE else NEGATIONS + [
                    ("89 — Titre jalonné", "Description jalonnée.", sort, "piste", "pourquoi")]
                expected = collections.OrderedDict(FIGURES)
                expected.update(changed)
                defects, _, figures = judge(note(cards=cards, negations=rows), cards=cards)
                self.assertEqual(defects, [])
                self.assertEqual(collections.OrderedDict((name, figures[name]) for name in FIGURES), expected)

    def test_13_a_missing_table_is_an_instrument_failure_an_empty_one_is_measured(self):
        for skip, message in ((("bilan",), "aucun bilan par famille reconnu dans la note"),
                             (("negations",), "aucune table des négations reconnue dans la note"),
                             (("figures",), "aucun tableau des chiffres reconnu dans la note")):
            with self.subTest(skip=skip):
                self.instrument(note(skip=skip), rec.parse_note, message)
        self.instrument(note(tables=False), rec.parse_note,
                        "aucune table de cartes reconnue dans la note (2 titres de section)")
        text = note()
        twice = text + text
        first = line_of(twice, "| " + " | ".join(BILAN_HEADER) + " |")
        self.instrument(twice, rec.parse_note,
                        "bilan par famille : lu deux fois dans la note (lignes %d et %d)"
                        % (first, first + text.count("\n")))
        self.instrument("\n".join(table(CARDS_HEADER, [("1", "Titre un", "A", GARDE, M_UN)])) + "\n\n" + text,
                        rec.parse_note,
                        "une table de cartes précède toute section de famille (ligne 1)")
        whole = "| 2 | Titre deux | B | Garde, relue (geste à rendre visible) | " + M_DEUX + " |"
        broken = text.replace(whole, whole[:whole.rindex(" | ")])
        self.assertNotEqual(broken, text)                                   # le témoin : la ligne est bien cassée
        self.instrument(broken, rec.parse_note, "re:ligne %d : 5 colonnes attendues, 4 lues"
                        % line_of(broken, whole[:whole.rindex(" | ")]))
        self.exact(alone(note(bilan=[]))[0], "bilan : ligne absente : Famille Deux",
                   "bilan : ligne absente : Famille Un", "bilan : ligne absente : Total")
        self.exact(alone(note(figures={name: None for name in FIGURES}))[0],
                   *["chiffre absent de la note : %s" % re.escape(name) for name in FIGURES])
        self.exact(alone(note(negations=[]))[0], "pk 4 : négation absente de la table des négations",
                   "pk 5 : négation absente de la table des négations")
        in_code = note(block=table(BILAN_HEADER, [("Famille Un", 9, 9, 9, 9, 9)]))
        self.assertEqual(self.verdict(lambda: alone(in_code)[0]), [])          # un tableau cité n'en est pas un
        head_without_rule = note(tail=("", "| Chiffre | Valeur | Nature |", "| Paquet après | 9 | mesuré |"))
        self.assertEqual(self.verdict(lambda: alone(head_without_rule)[0]), [])  # sans ligne de séparation : pas une table

    def test_14_the_figure_table_is_read_line_by_line(self):
        self.only(judge(note(figures={"Cartes du deck": 5}))[0],
                  "chiffre 'Cartes du deck' : 5 annoncé, 6 compté")
        self.only(judge(note(figures={"Cartes du deck": "six"}))[0],
                  "chiffre 'Cartes du deck' : six annoncé, 6 compté")
        self.only(judge(note(figures={"Repères": None}))[0], "chiffre absent de la note : Repères")
        self.only(judge(note(figures={"Autre chiffre": 1}))[0],
                  r"chiffre inconnu dans la note : Autre chiffre \(ligne \d+\)")
        self.only(judge(note(extra=(("Repères", 2, "mesuré"),)))[0], L + r" des chiffres : Repères en double")
        self.only(judge(note(extra=(("Cartes du deck", 6, "mesuré", "de trop"),)))[0],
                  L + r" des chiffres : 3 colonnes attendues, 4 lues")
        self.assertEqual(judge(note(figures={"Cartes du deck": "**6**"}))[0], [])    # en gras : lu

    def test_15_the_negation_table_says_the_csv_not_the_note(self):
        five = ("5 — Titre de l’autre", "Description cinq.", AUTRE, "piste cinq", "pourquoi cinq")
        four = ("4 — Titre quatre", "Description quatre.", REECRITE, "piste quatre", "pourquoi quatre")
        self.assertEqual([row[0].partition(" — ")[0] for row in NEGATIONS], ["4", "5"])   # le témoin
        for line in table(NEGATIONS_HEADER, NEGATIONS):
            self.assertIn(line, note().splitlines())                         # la table par défaut est celle-ci
        self.only(judge(note(negations=NEGATIONS[:1]))[0], "pk 5 : négation absente de la table des négations")
        self.only(judge(note(negations=[("77 — Titre", "Description.", REECRITE, "piste", "pourquoi")] + NEGATIONS))[0],
                  L + r" des négations : '77' n'est pas une ligne de la table carte par carte")
        self.only(judge(note(negations=NEGATIONS + [("1 — Titre un", "Description un.", GARDE, "piste", "pourquoi")]))[0],
                  L + r" des négations : pk 1 n'est pas une négation dans la table carte par carte")
        self.only(judge(note(negations=[four, five[:2] + (REECRITE,) + five[3:]]))[0],
                  L + r" des négations, pk 5 : le sort " + re.escape(repr(REECRITE))
                  + r" n'est pas celui de la table carte par carte \(" + re.escape(repr(AUTRE)) + r"\)")
        self.only(judge(note(negations=[("4 — Titre quatre modifié",) + four[1:], five]))[0],
                  L + r" des négations, pk 4 : le titre n'est pas le `title_fr` du CSV")
        self.only(judge(note(negations=[("4",) + four[1:], five]))[0],
                  L + r" des négations, pk 4 : le titre n'est pas le `title_fr` du CSV")
        for description, how in (("Description quatre modifiée.", ""), ("Description  quatre.", r" \(à la typographie près\)")):
            with self.subTest(description=description):
                self.only(judge(note(negations=[four[:1] + (description,) + four[2:], five]))[0],
                          L + r" des négations, pk 4 : la description n'est pas le `description_fr` du CSV" + how)
        # une ligne illisible ne cite rien : la négation manque aussi — deux défauts, dans cet ordre
        self.exact(judge(note(negations=[four[:4], five]))[0],
                   L + r" des négations : 5 colonnes attendues, 4 lues",
                   "pk 4 : négation absente de la table des négations")

    def test_16_an_unreadable_csv_is_refused(self):
        self.instrument(csv_bytes().decode("utf-8").encode("utf-16"), rec.load_csv,
                        r"re:le CSV n'est pas de l'UTF-8 \(.*\)")   # un traceback rendrait le code de FAIL
        for blob, message in ((csv_bytes(nodes=[]), "le CSV ne contient aucune rangée"),
                              (b"pk,path\r\n1,0\r\n", "en-tête du CSV : colonne absente, 'depth'"),
                              (csv_bytes(header=list(rec.COLUMNS) + ["pk"]), "en-tête du CSV : colonnes en double"),
                              (csv_bytes(nodes=NODES + [node("1", "9", "1", "F", "T", "D")]),
                               "le CSV contient des pk en double")):
            with self.subTest(message=message):
                with self.assertRaises(rec.Instrument) as caught:
                    rec.load_csv(blob)
                self.assertEqual(str(caught.exception), message)
        said = '« Oui », dit-il'
        description = 'Une virgule, un "guillemet"\net une ligne'
        rows = rec.load_csv(csv_bytes(nodes=NODES + [node("9", "0.3", "1", "Famille Trois", said, description)]))
        self.assertEqual([row["pk"] for row in rows], ["0", "1", "2", "3", "4", "5", "89", "9"])
        self.assertEqual(rows[0]["card"], "1")                               # le BOM n'est pas une lettre de « pk »
        self.assertEqual((rows[7]["title_fr"], rows[7]["description_fr"]), (said, description))


class AgainstSources(Contract):
    """La note contre l'audit et contre la proposition validée."""

    def test_17_the_audit_is_compared_card_by_card_and_family_by_family(self):
        self.only(judge(note(), audit=audit_text(classes={"1": "B"}))[0],
                  "pk 1 : classe 'A' dans la note, 'B' dans l'audit")
        self.only(judge(note(), audit=audit_text(motifs={"1": "un autre motif"}))[0],
                  "pk 1 : le motif de la note diffère de l'audit")
        self.only(judge(note(), audit=audit_text(titles={"1": "Titre un modifié"}))[0],
                  "audit, pk 1 : le titre 'Titre un modifié' n'est pas le `title_fr` du CSV")
        self.only(judge(note(), audit=audit_text(families=AUDIT_FAMILIES[:1] + [("Famille Deux", 3, 0, 1, 2)]))[0],
                      r"famille 'Famille Deux' : l'audit compte \(cartes, A, B, C\) = \(3, 0, 1, 2\), la note \(3, 0, 0, 3\)")
        self.only(judge(note(), audit=audit_text(families=[("Famille Un", 4, 1, 1, 1), AUDIT_FAMILIES[1]]))[0],
                      r"famille 'Famille Un' : l'audit compte \(cartes, A, B, C\) = \(4, 1, 1, 1\), la note \(3, 1, 1, 1\)")
        self.only(judge(note(), audit=audit_text(without=("2",)))[0], "pk 2 : absent de l'audit")
        defects, seen, _ = judge(note(), audit=audit_text(families=AUDIT_FAMILIES + [("Famille Trois", 1, 0, 0, 1)]))
        self.assertEqual(defects, [])                                        # une famille que la note n'a pas : rien
        self.assertIn("audit — 6 lignes de carte, 3 familles comparées", seen)

    def test_18_the_proposition_is_compared_card_by_card(self):
        self.only(judge(note(), proposition=proposition_text(titles={"1": "Titre un modifié"}))[0],
                  "proposition, pk 1 : le titre 'Titre un modifié' n'est pas le `title_fr` du CSV")
        self.only(judge(note(), proposition=proposition_text(classes={"1": "B"}))[0],
                  "pk 1 : classe 'A' dans la note, 'B' dans la proposition")
        self.only(judge(note(), proposition=proposition_text(sorts={"1": RELUE}))[0],
                  re.escape("pk 1 : le sort de la note %r n'est pas celui de la proposition %r" % (GARDE, RELUE)))
        self.only(judge(note(), proposition=proposition_text(motifs={"1": "un autre motif"}))[0],
                  "pk 1 : le motif de la note diffère de la proposition")
        self.assertEqual(judge(note(), proposition=proposition_text())[0], [])
        self.only(judge(note(), proposition=proposition_text(sorts={"4": REECRITE + " (recommandé)"}))[0],
                  re.escape("pk 4 : le sort de la note %r n'est pas celui de la proposition %r"
                            % (REECRITE, REECRITE + " (recommandé)")))
        _, seen, _ = judge(note())
        for said in ("proposition — 6 cartes comparées une à une : titre, classe, sort, motif",
                     "proposition — 5 titres identiques à l'octet au `title_fr` du CSV",
                     "proposition — bilan par famille : 3 lignes comparées",
                     "proposition — 8 chiffres annoncés dans son texte, comparés"):
            self.assertIn(said, seen)
        same = judge(note(), proposition=proposition_text(titles={"5": TITLE["5"]}))
        self.assertEqual(same[0], [])                                        # le titre à l'octet : plus rien à dire
        self.assertEqual(same[1], [
            "proposition — 6 titres identiques à l'octet au `title_fr` du CSV" if line.startswith("proposition — 5 titres")
            else line for line in seen if not line.startswith("typographie — proposition")])

    def test_19_a_sort_wrong_in_both_tables_is_still_seen_by_the_announced_figures(self):
        cards = edit(None, "Famille Deux", "4", sort=REPERE)
        self.assertEqual([sort for _, _, _, sort in cards["Famille Deux"]], [REPERE, REPERE, AUTRE])   # le témoin
        proposition = proposition_text(cards=cards, anchors=ANCHORS)     # tables suivies, texte inchangé
        self.exact(judge(note(cards=cards), proposition=proposition, audit=audit_text(cards=cards))[0],
                   L + r" des négations : pk 4 n'est pas une négation dans la table carte par carte",
                   "proposition : Négations réécrites annoncé à 2 dans son texte, compté 1 dans la note",
                   "proposition : Paquet après annoncé à 4 dans son texte, compté 3 dans la note",
                   "proposition : " + re.escape(OPTION) + r" : Repères annoncé à 1 dans son texte, compté 2 dans la note",
                   "proposition : " + re.escape(OPTION) + r" : paquet annoncé à 5 dans son texte, compté 4 dans la note")

    def test_20_a_card_absent_from_the_proposition_or_from_the_note_is_named_both_ways(self):
        self.only(judge(note(), proposition=proposition_text(without=("2",)))[0],
                  "proposition — pk 2 : absentes de la proposition")
        self.only(judge(note(), proposition=proposition_text(without=("2", "89")))[0],
                  "proposition — pk 2, 89 : absentes de la proposition")
        # une proposition qui oublie aussi la carte dans ses totaux : tout ce qu'elle sous-estime est nommé
        self.exact(judge(note(), proposition=proposition_text(cards=drop(None, "Famille Un", "2")))[0],
                   "proposition — pk 2 : absentes de la proposition",
                   "proposition, bilan Famille Un : 3 cartes, 1 gardées, 1 Repères, 0 négations annoncés ; "
                   "la note en compte 3, 2, 1, 0",
                   "proposition, bilan Total : 6 cartes, 1 gardées, 2 Repères, 2 négations annoncés ; "
                   "la note en compte 6, 2, 2, 2",
                   "proposition : Paquet après annoncé à 3 dans son texte, compté 4 dans la note",
                   "proposition : " + re.escape(OPTION) + r" : paquet annoncé à 4 dans son texte, compté 5 dans la note")
        # l'inverse : la note oublie la carte, la proposition est complète. Les « cartes » d'une famille
        # se comptent dans le CSV (pk 2 en fait partie), les sorts dans les lignes de la note. La carte
        # retirée est « Garde, relue » : les Repères (2) et ceux de l'option (1) ne bougent pas.
        cards = drop(None, "Famille Un", "2")
        self.exact(judge(note(cards=cards), proposition=proposition_text(), audit=audit_text(cards=cards))[0],
                   "pk 2 : absent de la note", "proposition — pk 2 : absentes de la note",
                   "proposition, bilan Famille Un : 3 cartes, 2 gardées, 1 Repères, 0 négations annoncés ; "
                   "la note en compte 3, 1, 1, 0",
                   "proposition, bilan Total : 6 cartes, 2 gardées, 2 Repères, 2 négations annoncés ; "
                   "la note en compte 6, 1, 2, 2",
                   "proposition : Paquet après annoncé à 4 dans son texte, compté 3 dans la note",
                   "proposition : " + re.escape(OPTION) + r" : paquet annoncé à 5 dans son texte, compté 4 dans la note")

    def test_21_the_proposition_own_family_table_and_announced_figures_are_read(self):
        base = [(family,) + entry[:4] for family, entry in HAND_COUNTED.items()] + [("Total", 6, 2, 2, 2)]
        self.only(judge(note(), proposition=proposition_text(bilan=[("Famille Un", 3, 3, 1, 0)] + base[1:]))[0],
                  "proposition, bilan Famille Un : 3 cartes, 3 gardées, 1 Repères, 0 négations annoncés ; "
                  "la note en compte 3, 2, 1, 0")
        self.only(judge(note(), proposition=proposition_text(bilan=base[:2] + [("Total", 6, 2, 2, 3)]))[0],
                  "proposition, bilan Total : 6 cartes, 2 gardées, 2 Repères, 3 négations annoncés ; "
                  "la note en compte 6, 2, 2, 2")
        self.only(judge(note(), proposition=proposition_text(bilan=base[:1] + [("Famille Trois", 1, 1, 0, 0)] + base[1:]))[0],
                  r"proposition, bilan ligne \d+ : 'Famille Trois' n'est pas une famille de la note")
        for number, old, new, said in (
                (0, "mêmes 6 cartes", "mêmes 5 cartes",
                 "Cartes du deck annoncé à 5 dans son texte, compté 6 dans la note"),
                (0, "sur 7 nœuds", "sur 8 nœuds",
                 "Rangées du CSV annoncé à 8 dans son texte, compté 7 dans la note"),
                (1, "deux réécrites", "trois réécrites",
                 "Négations réécrites annoncé à 3 dans son texte, compté 2 dans la note"),
                (1, "**4 cartes**", "**5 cartes**", "Paquet après annoncé à 5 dans son texte, compté 4 dans la note"),
                (2, "1 Repères", "2 Repères", OPTION + " : Repères annoncé à 2 dans son texte, compté 1 dans la note"),
                (2, "5 cartes dans le paquet", "6 cartes dans le paquet",
                 OPTION + " : paquet annoncé à 6 dans son texte, compté 5 dans la note")):
            with self.subTest(said=said):
                anchors = list(ANCHORS)
                self.assertIn(old, anchors[number])                        # le témoin : la phrase est bien là
                anchors[number] = anchors[number].replace(old, new)
                self.only(judge(note(), proposition=proposition_text(anchors=anchors))[0],
                          "proposition : " + re.escape(said))
        digits = list(ANCHORS)
        digits[1] = "Les négations : (2 réécrites, 0 gardée, 0 sortie), le paquet compte **4 cartes**."
        self.assertEqual(judge(note(), proposition=proposition_text(anchors=digits))[0], [])   # en chiffres : lu

    def test_22_an_unreadable_source_raises_and_is_never_a_verdict(self):
        base = [(family,) + entry[:4] for family, entry in HAND_COUNTED.items()]
        whole = "| 1 | Titre un | Garde telle quelle | A — " + M_UN + " |"
        self.assertEqual(proposition_text().count(whole), 1)                 # le témoin : la ligne à casser
        for text, expected in (
                (proposition_text(bilan=base + [("Total", "six", 2, 2, 2)]),
                 r"re:proposition ligne \d+ : « famille \| 4 nombres » attendu, "
                 r"\['\*\*Total\*\*', '\*\*six\*\*', '\*\*2\*\*', '\*\*2\*\*', '\*\*2\*\*'\]"),
                (proposition_text(bilan=[]), "proposition : 6 lignes de carte, 0 lignes de bilan"),
                ("\n".join(ANCHORS), "proposition : 0 lignes de carte, 0 lignes de bilan"),
                (proposition_text(anchors=[ANCHORS[0], "Les négations : deux réécrites, aucune gardée, aucune "
                                           "sortie ; le paquet compte 4 cartes.", ANCHORS[2]]),
                 "proposition : annonce introuvable dans le texte : " + rec.ANCHORS[1][0]),
                (proposition_text() + proposition_text(), r"re:proposition ligne \d+ : pk 0 en double"),
                (proposition_text().replace(whole, "| 1 | Titre un | A — " + M_UN + " |"),
                 r"re:proposition ligne \d+ : 4 colonnes attendues, 3 lues"),
                (proposition_text().replace(whole, "| 1 | Titre un | Garde telle quelle | " + M_UN + " |"),
                 r"re:proposition ligne \d+ : « pk \| titre \| sort \| classe — motif » attendu, "
                 r"\['1', 'Titre un', 'Garde telle quelle', '" + re.escape(M_UN) + r"'\]"),
                (proposition_text().replace(whole, "| 1 | Titre un | Garde telle quelle | X — " + M_UN + " |"),
                 r"re:proposition ligne \d+ : « pk \| titre \| sort \| classe — motif » attendu, "
                 r"\['1', 'Titre un', 'Garde telle quelle', 'X — " + re.escape(M_UN) + r"'\]")):
            with self.subTest(expected=expected[:70]):
                self.instrument(text, rec.parse_proposition, expected)
        self.instrument("aucune table", rec.parse_audit, "aucune ligne de carte reconnue dans l'audit")
        self.instrument(audit_text().replace("| 1 | Titre un | A | " + M_UN + " |", "| 1 | Titre un | A |"),
                        rec.parse_audit, r"re:audit ligne \d+ : 4 colonnes attendues, 3 lues")
        # une famille numérotée dont une colonne n'est pas un nombre : refusée, jamais ignorée en silence
        malformed = audit_text(families=[("Famille Un", 3, "x", 1, 1), AUDIT_FAMILIES[1]])
        self.assertEqual(malformed.count("| 1. Famille Un |"), 1)                # le témoin : la ligne à casser
        self.instrument(malformed, rec.parse_audit,
                        r"re:audit ligne \d+ : « N\. famille \| 4 nombres \| taux » attendu, \['1\. Famille Un', "
                        r"'3', 'x', '1', '1', '—'\]")


class Repo:
    """Un dépôt git jetable : le CSV, la note et ses deux sources, commités une fois."""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="986-recount-")
        self.note = self.write(rec.NOTE_PATH, note())
        self.proposition = self.write("proposition.md", proposition_text())
        self.audit = self.write("audit.md", audit_text())
        self.write_bytes(rec.CSV_PATH, csv_bytes())
        self.git("init", "-q")
        self.commit("corpus")

    def git(self, *args):
        quiet = ["-c", "core.autocrlf=false", "-c", "gc.auto=0", "-c", "user.name=test",
                 "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false",
                 "-c", "core.hooksPath=" + self.path(".no-hooks")]
        done = subprocess.run(["git", "-C", self.root] + quiet + list(args), capture_output=True)
        if done.returncode:
            raise AssertionError(done.stderr.decode("utf-8", "replace"))
        return done.stdout.decode("utf-8", "replace")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def path(self, rel):
        return os.path.join(self.root, rel.replace("/", os.sep))

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with io.open(self.path(rel), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return self.path(rel)

    def write_bytes(self, rel, data):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with io.open(self.path(rel), "wb") as handle:
            handle.write(data)

    def run(self, *args, **given):
        command = [sys.executable, "-I", "-X", "utf8", TOOL, "--repo", self.root]
        for name in ("note", "proposition", "audit"):
            path = given.get(name, getattr(self, name))
            if path:
                command += ["--" + name, path]
        done = subprocess.run(command + list(args), capture_output=True)
        return done.returncode, done.stdout.decode("utf-8", "replace")

    def discard(self):
        """Le dépôt n'existe plus — l'absence est mesurée, pas supposée."""
        if os.path.exists(self.root):
            for base, _, files in os.walk(self.root):
                for name in files:
                    os.chmod(os.path.join(base, name), stat.S_IWRITE)
            shutil.rmtree(self.root)
        return not os.path.exists(self.root)


class CommandLine(Contract):
    """L'instrument par sa ligne de commande, sur un dépôt jetable."""

    def test_23_pass_and_its_readout_with_and_without_the_sources(self):
        repo = Repo()
        self.addCleanup(repo.discard)
        code, out = repo.run()
        self.assertEqual((code, out.splitlines()[-1]), (0, "→ PASS"))
        for line in ("CSV  Cards/Fallacies/Argumentum Virtues - Taxonomy.csv @ HEAD — 7 rangées",
                     "note docs/taxonomy/986-cadrage-paquet-vertus-2026-12-02.md",
                     "proposition proposition.md", "audit audit.md",
                     "     %-46s 5" % (OPTION + " : paquet"),
                     "OK  audit — 6 lignes de carte, 2 familles comparées"):
            self.assertIn(line, out.splitlines())
        self.assertEqual([line for line in out.splitlines() if line.startswith("KO  ")], [])
        code, out = repo.run(proposition=False, audit=False)
        self.assertEqual((code, out.splitlines()[-1]), (0, "→ PASS"))
        self.assertEqual([line for line in out.splitlines()
                          if line.startswith(("proposition", "audit", "OK  proposition", "OK  audit",
                                              "typographie", "KO  "))], [])

    def test_24_a_wrong_figure_is_one_defect_and_exit_1(self):
        repo = Repo()
        self.addCleanup(repo.discard)
        repo.write(rec.NOTE_PATH, note(figures={"Cartes du deck": 5}))
        repo.commit("un chiffre faux")
        code, out = repo.run()
        self.assertEqual((code, out.splitlines()[-2:]),
                         (1, ["KO  chiffre 'Cartes du deck' : 5 annoncé, 6 compté", "→ FAIL (1 défaut)"]))
        repo.write(rec.NOTE_PATH, note(figures={"Cartes du deck": 5, "Repères": None}))
        repo.commit("deux chiffres faux")
        code, out = repo.run()
        self.assertEqual((code, out.splitlines()[-3:]),
                         (1, ["KO  chiffre 'Cartes du deck' : 5 annoncé, 6 compté",
                              "KO  chiffre absent de la note : Repères", "→ FAIL (2 défauts)"]))

    def test_25_what_cannot_be_measured_is_exit_2_and_the_csv_is_read_in_the_blob(self):
        repo = Repo()
        self.addCleanup(repo.discard)
        code, out = repo.run("--ref", "aucune-revision")
        last = out.splitlines()[-1]
        self.assertEqual(code, 2)
        self.assertTrue(last.startswith("→ INSTRUMENT : git show aucune-revision:" + rec.CSV_PATH
                                         + " a échoué : "), last)
        for name in ("note", "proposition", "audit"):
            with self.subTest(source=name):
                code, out = repo.run(**{name: repo.path("absente.md")})
                self.assertEqual(code, 2)
                self.assertTrue(out.splitlines()[-1].startswith("→ INSTRUMENT : "))
        code, _ = repo.run(proposition=repo.write("illisible.md", "aucune table"))
        self.assertEqual(code, 2)
        for name in ("note", "proposition", "audit"):
            with self.subTest(source=name, encoding="utf-16"):
                path = repo.write("utf16-" + name, "texte")
                repo.write_bytes("utf16-" + name, "texte".encode("utf-16"))
                code, out = repo.run(**{name: path})
                # Un traceback rendrait le code de FAIL, sortie standard vide.
                self.assertEqual(code, 2, "code %r, sortie standard %r" % (code, out))
                last = out.splitlines()[-1]
                self.assertTrue(last.startswith("→ INSTRUMENT : utf16-" + name + " n'est pas de l'UTF-8 ("), last)
        trapped = [dict(row, title_fr="Titre un PIÉGÉ") if row["pk"] == "1" else row for row in NODES]
        repo.write_bytes(rec.CSV_PATH, csv_bytes(trapped))
        code, out = repo.run()                                                  # fichier de travail seul : rien
        self.assertEqual((code, out.splitlines()[-1]), (0, "→ PASS"))
        repo.commit("CSV piégé")
        code, out = repo.run()
        wrong = [line for line in out.splitlines() if line.startswith("KO  ")]
        self.exact(wrong, r"KO  ligne \d+, pk 1 : le titre de la note n'est pas le `title_fr` du CSV",
                   "KO  proposition, pk 1 : le titre 'Titre un' n'est pas le `title_fr` du CSV",
                   "KO  audit, pk 1 : le titre 'Titre un' n'est pas le `title_fr` du CSV")
        self.assertEqual((code, out.splitlines()[-1]), (1, "→ FAIL (3 défauts)"))
        repo.write_bytes(rec.CSV_PATH, csv_bytes(NODES + [node("1", "9", "1", "F", "T", "D")]))
        repo.commit("pk en double")
        code, out = repo.run()
        self.assertEqual((code, out.splitlines()[-1]), (2, "→ INSTRUMENT : le CSV contient des pk en double"))
        self.assertTrue(repo.discard())
        self.assertFalse(os.path.exists(repo.root))


if __name__ == "__main__":
    unittest.main()
