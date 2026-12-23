#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la copie d'exécution du registre EAV (#458, P23-30, P24-109) - stdlib, hors ligne.

    python -I tools/test_458-derive-run-registry.py

POURQUOI CE FICHIER EXISTE. L'arbitrage ai-01 du 22/11 (option iii) interdit qu'une
URL de pré-release atteigne le site : l'apply du staging se fait sur une COPIE
d'exécution du registre officiel, jamais sur le registre lui-même. Le geste doit
pouvoir se rejouer partout, parce que le dépôt est public et que le jour J repose
sur le registre intact. Ce test éprouve l'outil ``458-derive-run-registry.py``
contre le registre committé, sans toucher à la base.

CE QUI EST ÉPINGLÉ :
  1. Le registre officiel committé passe : 679 corps -> 3 retirées -> 676
     conservées, et l'empreinte de sortie est EXACTEMENT celle mesurée sur le
     registre committé (``02bef458…``, 1 192 822 octets depuis P24-112 (#2472) le 18/12,
     sur l'entrée des six pages traduites dans les 7 langues hors fr — 105 cellules en
     rangées conservées, +16 480 octets ; avant ``9ae50b73…``, 1 176 342 octets depuis
     la passe 2 de P24-120 (#2471)
     le 16/12 sur l'entrée de la passe 2 — les 21 traductions de l'article 8 remplacées
     et la note d'illustration retirée des 8 `Content` ; avant ``9243ce0d…``, 1 176 372
     octets (la chaîne de P24-120, 15/12, sur l'entrée de la chaîne : 4 traductions de
     l'article 8 remplacées) ; avant
     ``14e390df…``, 1 176 357 octets (P24-120, 15/12, sur l'entrée de P24-120 : l'article 8,
     6 rangées nouvelles) ; avant
     ``6fa7a1e8…``, 1 111 205 octets (P24-109, #458 l.123, 10/12, sur l'entrée
     de P24-100) ; ``bf261cc0…``, 1 104 544
     octets (P24-100, #2471, 09/12, règle d'alors : 21 rangées retirées) ;
     ``6d61f7c8…``, 1 091 983 (P24-109, 10/12, sur l'entrée de P24-107) ;
     ``1ab5d009…``, 1 085 322 (P24-107, 08/12) ;
     ``e96671d6…``, 1 085 458 (P24-104) ; ``e4db39b2…``, 1 085 058 (P24-95) ;
     ``f22e43ca…``, 1 083 600 (W2-52) ; ``8b6e9136…`` (P24-83 suite) ;
     ``6e30b8c4…`` (P24-83) ; ``9f13c45b…`` (P24-82) ; ``0890b5f5…``, 1 083 582
     (P24-81) ; ``d920e65d…``, 1 081 676 (P24-73) ; ``2d8eb368…`` (P24-65) ;
     ``03bb92ae…``, 1 187 152 (#2399) ; ``ef3eaa6a…``, 1 187 696 ;
     ``a130a663…``, 1 166 868 (P23-36) ; ``92bf1e06…``, 1 166 864 (P24-32)) -
     toute dérive du registre officiel rougit ici AVANT d'atteindre le staging.
     L'empreinte d'ENTRÉE ne bouge que si le registre est réécrit (c'est arrivé
     le 09/12 : P24-100, #2571, 16 cellules de l'article 6 ; le 15/12 : P24-120,
     #2471, les 27 cellules de l'article 8, 6 rangées nouvelles — la dérivation,
     elle, ne change pas ; le 15/12 encore : la chaîne de P24-120, #2471, 4
     traductions remplacées en rangées conservées — la sortie suit de +15 octets ;
     le 16/12 : la passe 2 de P24-120, #2471, les 21 traductions remplacées et la
     note d'illustration retirée des 8 `Content`, en rangées conservées — la sortie
     suit de -30 octets ; le 18/12 : P24-112, #2472, les 105 traductions des six pages
     (15 clés × 7 langues) en rangées conservées — la sortie suit de +16 480 octets) ;
     P24-109, lui, a changé la dérivation, pas le registre.
  2. Les 3 clés retirées sont nommées : les ``|Link`` des 3 entités Print and
     Play - les seules rangées qui, pour ces cartes, portent une URL de
     pré-release. Historique : 21 (les 3 entités entières, 7 champs chacune) de
     P24-73 à P24-107 ; 22 avant, avec la ligne ``6A24AE92-…|Link``.
  3. P24-109 : la dérivée CONTIENT les 3 ``|Description`` des 3 entités, dans
     leurs 8 langues, identiques au registre officiel (mêmes empreintes fr que
     la fiche P24-103 et ``tools/2495-six-pages-fr-check.py``). Un mutant qui
     les retire rougit - les trois ensemble, et chacune prise seule.
  4. P24-109 : aucune autre rangée ne change. La dérivée est le registre officiel
     moins exactement ces 3 rangées ; contre la dérivée d'avant (reconstruite
     ici sans l'outil, et dont l'empreinte retrouve son épingle — ``ee230cbf…``
     depuis P24-112, la règle d'alors rejouée sur le registre des six pages
     traduites dans les 7 langues hors fr (avant ``cd056e0a…``, depuis la passe 2
     de P24-120, la règle d'alors rejouée sur le registre de l'article 8 après
     remplacement des 21 traductions et retrait de la note d'illustration (avant
     ``c0232059…``) ; ``bf261cc0…`` sur celui de P24-100, la sortie de master
     d'alors)) : 18 rangées ajoutées, 0 retirée, 658 communes identiques, dans le
     même ordre.
  5. P24-109 : les liens d'avant la release n'entrent PAS. Un mutant qui garde
     les ``|Link`` des 3 entités (ou qui ne retire rien) est refusé par la garde
     des URL - STOP nommé, aucune sortie écrite ; la même mutation, garde
     neutralisée, dérive une copie à 40 cellules ``-review``, et c'est alors la
     règle 6, seule, qui le voit.
  6. Seules les 16 URL autorisées des deux cartes de téléchargement contiennent
     ``-review`` dans la sortie - chacune exacte, dans la colonne de sa langue.
     La carte 6A24AE92 garde TOUS ses champs, ``Link`` compris depuis P24-81 :
     la décision de coordination du 02/12 (#135 c.7345303588) prévoit le passage
     de la page sur la pré-version v2.1.0-review ; ce test ne réalise aucun
     déploiement.
  7. Contrôle inverse : une entrée qui n'est pas le registre officiel (un octet
     muté) est refusée par l'épinglage d'empreinte d'entrée - exit non nul, jamais
     une copie dérivée d'un faux registre.
  8. Une URL ``-review`` non autorisée est un STOP nommé : sur une autre ligne
     conservée, y compris une rangée de texte des 3 entités - rangées que la
     garde ne voyait pas avant P24-109 ; sur les deux cartes, l'URL de l'autre
     carte, celle d'une autre langue, l'URL exacte plus un espace ; ``-review``
     hors colonne de langue. Contrôle inverse : la MÊME mutation, la garde
     neutralisée dans une copie du dérivateur, dérive - le refus vient bien de
     cette garde. L'empreinte d'entrée de la copie est réépinglée sur le registre
     muté : sans cela, le STOP viendrait de l'empreinte d'entrée et n'éprouverait
     pas la garde des URL.
  9. Une cellule d'une rangée RETIRÉE n'entre pas dans la copie, même mutée :
     l'URL d'un ``|Link`` des 3 entités remplacée par une autre, la sortie est
     identique à l'octet à celle du registre officiel - garde active ou
     neutralisée.
  10. Les épingles INTERNES du dérivateur ont leur pouvoir, elles aussi : un
     prédicat qui retire une ``|Description`` de plus que ne le disent ses
     épingles est arrêté par l'outil lui-même, et l'arrêt nomme l'épingle qui a
     parlé (présence, périmètre). Contrôle : la même forme de mutant sur une
     rangée ``|Title`` passe les épingles internes - c'est la règle 4 qui la voit.

LES MUTANTS RÉÉPINGLENT L'OUTIL - SAUF LE TÉMOIN DES ÉPINGLES. Qui change le
prédicat de retrait change, dans le même commit, les épingles internes du
dérivateur (P24-109 l'a fait : le périmètre et la présence des
``|Description``). Une copie mutante des règles 5 et 6 réépingle donc ces
épingles sur SON périmètre : sans cela, le refus viendrait d'elles, et le rouge
n'éprouverait aucune règle de ce contrat. La règle 10 fait l'inverse, et ne les
touche pas : c'est le témoin de ces épingles, sans lequel on pourrait les
retirer de l'outil sans que rien ne rougisse. Les règles 3, 4, 5 et 6 sont des
fonctions de ce fichier, appliquées à la sortie saine (aucune violation) et à
chaque sortie mutante (les violations nommées).
"""
import csv
import hashlib
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "458-derive-run-registry.py"
REGISTRY = HERE.parent / "docs" / "dnn-localization" / "eav-content.csv"

OFFICIAL_IN = "aed105acc5a2c07c"
EXPECTED_OUT_SHA = "8b97c652e5e303cdfa6e29c6958571002074b0db2f38cce5bc6177b8706aee15"
EXPECTED_OUT_BYTES = 1189875
# La dérivée d'avant P24-109, reconstruite dans ce test sans passer par l'outil :
# elle doit retrouver cette épingle - le témoin qui valide la reconstruction.
# C'est la règle d'alors (21 rangées retirées) rejouée sur CE registre : depuis
# P24-137 (#2471, 23/12), celui des légendes et de l'article 8 révisé (84 cellules en
# rangées conservées, 1 179 167 octets ; avant : 1 182 114), depuis
# P24-112 (#2472, 18/12), celui des six pages traduites dans les 7 langues hors fr
# (105 cellules en rangées conservées, 1 182 114 octets ; avant : 1 169 681,
# depuis la passe 2 de P24-120 (#2471, 16/12), celui de l'article 8 après
# remplacement des 21 traductions et retrait de la note d'illustration (+65 137
# octets : +65 146 pour les 27 cellules, +15 pour la chaîne, -30 pour la passe 2,
# et 6 fins de rangée)). Sur le registre de P24-100, l'épingle était
# ``bf261cc03328b2b8…``, 1 104 544 octets — la sortie de master d'alors.
PREVIOUS_OUT_SHA = "136b3de4a53800c2bf46e98b73ab5236a9e297f08cd4a382150abfe966607232"
PREVIOUS_OUT_BYTES = 1179167

PP_ENTITIES = (
    "494AB453-EC8B-4372-A6F7-A4A13A142153",   # cartes scénario, P&P complète
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC",   # cartes scénario, P&P allégée
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F",   # cartes d'arguments fallacieux, P&P complète
)
PP_LINK_KEYS = frozenset(g + "|Link" for g in PP_ENTITIES)
PP_TEXT_FIELDS = ("Description", "Icon", "Image", "LinkText", "Title", "Window")
# sha256[:16] du texte `fr`, longueur en caractères, longueur en octets UTF-8.
# Mêmes épingles que docs/dnn-localization/2472-p24-103-libelles-deux-jeux-2026-12-07.md
# (§ 4, DIGEST_FR_KEPT) et tools/2495-six-pages-fr-check.py.
DESCRIPTION_FR = {
    "494AB453-EC8B-4372-A6F7-A4A13A142153": ("00f2616244357f20", 130, 135),
    "8BF57CB5-4AC3-4E21-902C-32700B3C66BC": ("d592cdbbaec20da7", 398, 423),
    "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F": ("00f2616244357f20", 130, 135),
}
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")

EXISTING_CARD = "6A24AE92-8177-44EF-841B-6A7C41937597"
A0_CARD = "C50AC298-0283-46F8-A86D-72E5115F7BF5"
BASE = "https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/"
URL = {"Light": BASE + "Argumentum_TarotCards_Print.Play_Light_A4_",
       "A0": BASE + "Argumentum_Fallacies_Web_A0_"}
URL_PREFIX = {f"{EXISTING_CARD}|Link": "Argumentum_TarotCards_Print.Play_Light_A4_",
              f"{A0_CARD}|Link": "Argumentum_Fallacies_Web_A0_"}
EXPECTED_URLS = {(k, lang): BASE + URL_PREFIX[k] + lang + ".pdf"
                 for k in URL_PREFIX for lang in LANGS}
STOP_URL = "STOP: unauthorized -review cell"

# Ancres du dérivateur, repérées par le DÉBUT de leur ligne - pas par leur texte
# entier : l'outil peut être reformulé sans casser le contrat. Une ancre absente
# n'est pas une erreur de plomberie : la règle qu'elle servait rougira d'elle-même.
L_DROP = "drop = lambda r:"
L_PERIMETER = "assert len(body) == 679"
L_DESCRIPTION = "assert sum(1 for r in kept if r[gi].upper() in ENTITES_PP"
GUARD_HEAD = "assert (r[ki] in allowed and lang in langs and"
GUARD_HEAD_OFF = "assert (True or r[ki] in allowed and lang in langs and"

OFFICIAL = list(csv.reader(io.StringIO(REGISTRY.read_bytes().decode("utf-8"), newline="")))
HDR, BODY = OFFICIAL[0], OFFICIAL[1:]
KI = HDR.index("key")
GI = HDR.index("entity_guid")
FI = HDR.index("field")
BY_KEY = {r[KI]: r for r in BODY}
assert len(BODY) == 679


def serialize(rows):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\r\n").writerows(rows)
    return buf.getvalue().encode("utf-8")


def violations_descriptions(rows):
    """Règle 3 : les 3 |Description des 3 entités P&P, présentes et identiques au registre."""
    present = {r[rows[0].index("key")]: r for r in rows[1:]}
    out = []
    for guid in PP_ENTITIES:
        k = guid + "|Description"
        if k not in present:
            out.append("absente : " + k)
        elif present[k] != BY_KEY[k]:
            out.append("différente du registre : " + k)
    return out


def violations_perimeter(rows):
    """Règle 4 : la dérivée est le registre officiel moins EXACTEMENT les 3 |Link P&P."""
    attendu = [HDR] + [r for r in BODY if r[KI] not in PP_LINK_KEYS]
    return [] if rows == attendu else \
        ["la dérivée n'est pas le registre officiel moins exactement les 3 |Link P&P"]


def violations_liens_pp(rows):
    """Règle 5 : les |Link des 3 entités P&P ne sont pas dans la copie."""
    present = {r[rows[0].index("key")] for r in rows[1:]}
    return sorted(k for k in present if k in PP_LINK_KEYS)


def violations_review(rows):
    """Règle 6 : seules les 16 URL exactes des deux cartes contiennent -review."""
    hdr, body = rows[0], rows[1:]
    seen = {(r[hdr.index("key")], hdr[i]): c for r in body for i, c in enumerate(r) if "-review" in c}
    extra = sorted(k for k in seen if k not in EXPECTED_URLS)
    missing = sorted(k for k in EXPECTED_URLS if k not in seen)
    wrong = sorted(k for k in seen if k in EXPECTED_URLS and seen[k] != EXPECTED_URLS[k])
    return ([f"URL -review en trop : {k[0]}|{k[1]}" for k in extra]
            + [f"URL autorisée manquante : {k[0]}|{k[1]}" for k in missing]
            + [f"URL autorisée altérée : {k[0]}|{k[1]}" for k in wrong])


def run_tool(src, dst, tool=TOOL):
    return subprocess.run(
        [sys.executable, "-I", str(tool), str(src), str(dst)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def read_rows(raw):
    return list(csv.reader(io.StringIO(raw.decode("utf-8"), newline="")))


def write_registry(path, rows):
    path.write_bytes(serialize(rows))
    return path.read_bytes()


def derive_tool(tool_src):
    """Joue une COPIE du dérivateur sur le registre officiel (l'empreinte d'entrée est la sienne)."""
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        tool, dst = td / "derive.py", td / "out.csv"
        tool.write_text(tool_src, encoding="utf-8", newline="")
        proc = run_tool(REGISTRY, dst, tool)
        return proc, (dst.read_bytes() if dst.exists() else b"")


def remplace_ligne(src, prefixe, texte):
    """Remplace, dans la copie, LA ligne qui commence par ``prefixe``.

    Zéro ligne trouvée : la copie reste telle quelle - c'est alors une RÈGLE du
    contrat qui rougira, jamais la plomberie du test. Plus d'une ligne : STOP
    (l'ambiguïté est un défaut). L'indentation de la ligne est conservée.
    """
    lignes = src.split("\n")
    hits = [i for i, l in enumerate(lignes) if l.lstrip().startswith(prefixe)]
    assert len(hits) <= 1, (prefixe, len(hits))
    if hits:
        l = lignes[hits[0]]
        lignes[hits[0]] = l[:len(l) - len(l.lstrip())] + texte
    return "\n".join(lignes)


def ligne_de(src, prefixe):
    """Numéro (à partir de 1) de la ligne qui commence par ``prefixe``, ``None`` si absente."""
    lignes = src.split("\n")
    hits = [i for i, l in enumerate(lignes) if l.lstrip().startswith(prefixe)]
    assert len(hits) <= 1, (prefixe, len(hits))
    return hits[0] + 1 if hits else None


def mutant_tool(drop=None, gone=None, description_pin=None, guard_on=True):
    """Une copie du dérivateur, son PRÉDICAT DE RETRAIT et/ou ses épingles remplacés.

    Un argument resté ``None`` laisse la ligne correspondante de l'outil telle quelle.

    Les épingles internes (périmètre, présence des |Description) peuvent être
    réépinglées sur le périmètre DU MUTANT : qui change le prédicat change
    l'épingle dans le même commit (P24-109 l'a fait) ; sans les réépingler, le
    refus viendrait d'elles, et le rouge n'éprouverait aucune règle du contrat.
    Avec ``guard_on=False``, la garde des URL est neutralisée (contrôle inverse).
    Renvoie la source de la copie, à jouer avec ``derive_tool``.
    """
    src = TOOL.read_text(encoding="utf-8")
    if drop is not None:
        src = remplace_ligne(src, L_DROP, drop)
    if gone is not None:
        src = remplace_ligne(src, L_PERIMETER,
                             "assert len(body) == 679 and len(gone) == %d and len(kept) == %d"
                             % (gone, 679 - gone))
    if description_pin is not None:
        src = remplace_ligne(src, L_DESCRIPTION,
                             "assert sum(1 for r in kept if r[gi].upper() in ENTITES_PP "
                             "and r[fi] == 'Description') == %d" % description_pin)
    if not guard_on:
        src = remplace_ligne(src, GUARD_HEAD, GUARD_HEAD_OFF)
    return src


def derive_mutated(mutate_cell, guard_on):
    """Un registre à UNE cellule mutée, et une copie du dérivateur.

    L'empreinte d'entrée de la copie est réépinglée sur le registre muté : sans cela, le
    STOP viendrait de l'empreinte d'entrée et n'éprouverait pas la garde des URL. Avec
    ``guard_on=False``, la garde des URL est neutralisée dans la copie (contrôle inverse).

    Renvoie (proc, octets de sortie — vides si rien n'a été écrit).
    """
    rows = [r[:] for r in OFFICIAL]
    key_i = {k: i for i, k in enumerate(HDR)}
    hits = [i for i, r in enumerate(rows[1:]) if r[KI] == mutate_cell[0]]
    assert len(hits) == 1, (mutate_cell[0], len(hits))
    row = rows[1 + hits[0]]
    before = row[key_i[mutate_cell[1]]]
    row[key_i[mutate_cell[1]]] = mutate_cell[2]
    assert row[key_i[mutate_cell[1]]] != before
    tool_src = TOOL.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        src, dst, tool = td / "mutated.csv", td / "out.csv", td / "derive.py"
        mutated = write_registry(src, rows)
        pinned = hashlib.sha256(mutated).hexdigest()[:16]
        if tool_src.count("== '%s'" % OFFICIAL_IN) == 1:
            tool_src = tool_src.replace("== '%s'" % OFFICIAL_IN, "== '%s'" % pinned)
        if not guard_on:
            tool_src = remplace_ligne(tool_src, GUARD_HEAD, GUARD_HEAD_OFF)
        tool.write_text(tool_src, encoding="utf-8", newline="")
        proc = run_tool(src, dst, tool)
        return proc, (dst.read_bytes() if dst.exists() else b"")


class DeriveRunRegistryContract(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = pathlib.Path(cls._tmp.name) / "run.csv"
        cls.proc = run_tool(REGISTRY, cls.out)
        cls.out_bytes = cls.out.read_bytes() if cls.out.exists() else b""
        cls.rows = read_rows(cls.out_bytes) if cls.out_bytes else []

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_1_official_registry_passes_with_the_pinned_output(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)
        self.assertIn(f"input sha256[:16] {OFFICIAL_IN}", self.proc.stdout)
        self.assertIn(f"output sha256 {EXPECTED_OUT_SHA}", self.proc.stdout)
        self.assertEqual(len(self.out_bytes), EXPECTED_OUT_BYTES)
        self.assertEqual(hashlib.sha256(self.out_bytes).hexdigest(), EXPECTED_OUT_SHA)
        # P24-120 : le grain écrit le registre (6 rangées), la dérivation ne change pas.
        self.assertIn("removed 3", self.proc.stdout)
        self.assertIn("kept rows 676", self.proc.stdout)

    def test_2_exactly_the_3_link_rows_are_dropped_and_676_kept(self):
        self.assertEqual(len(self.rows) - 1, 676)
        keys = {r[KI] for r in self.rows[1:]}
        for k in PP_LINK_KEYS:
            self.assertNotIn(k, keys, k)
            self.assertIn(f"  - {k}", self.proc.stdout)
        for guid in PP_ENTITIES:
            kept_fields = sorted(k.split("|")[1] for k in keys if k.startswith(guid))
            self.assertEqual(kept_fields, sorted(PP_TEXT_FIELDS), guid)
        # P24-81 : la carte existante et la carte A0 gardent leurs Link.
        self.assertIn(f"{EXISTING_CARD}|Link", keys)
        self.assertIn(f"{A0_CARD}|Link", keys)

    def test_3_the_3_descriptions_are_in_the_copy_identical_to_the_registry(self):
        # contrôle : la règle ne rougit pas sur la sortie saine.
        self.assertEqual(violations_descriptions(self.rows), [])
        hdr = self.rows[0]
        for guid, (sha16, chars, nbytes) in DESCRIPTION_FR.items():
            k = guid + "|Description"
            self.assertIn(k, BY_KEY, f"{k} absente du registre officiel ?")
            r = next(r for r in self.rows[1:] if r[hdr.index("key")] == k)
            self.assertEqual(r, BY_KEY[k], k)
            v = r[hdr.index("fr")]
            self.assertEqual(hashlib.sha256(v.encode("utf-8")).hexdigest()[:16], sha16, k)
            self.assertEqual(len(v), chars, k)
            self.assertEqual(len(v.encode("utf-8")), nbytes, k)
            for lang in LANGS:
                self.assertTrue(r[hdr.index(lang)], (k, lang))

    def test_4_nothing_else_changes_official_minus_exactly_3_rows(self):
        self.assertEqual(violations_perimeter(self.rows), [])
        # la dérivée d'avant P24-109, reconstruite sans l'outil : registre moins
        # les 21 rangées des 3 entités. Le témoin : elle retrouve son épingle.
        prev = [HDR] + [r for r in BODY if r[GI].upper() not in PP_ENTITIES]
        prev_bytes = serialize(prev)
        self.assertEqual(hashlib.sha256(prev_bytes).hexdigest(), PREVIOUS_OUT_SHA)
        self.assertEqual(len(prev_bytes), PREVIOUS_OUT_BYTES)
        old_body = [tuple(r) for r in prev[1:]]
        new_body = [tuple(r) for r in self.rows[1:]]
        added = [r for r in new_body if r not in set(old_body)]
        removed = [r for r in old_body if r not in set(new_body)]
        common = [r for r in old_body if r in set(new_body)]
        self.assertEqual((len(added), len(removed), len(common)), (18, 0, 658))
        self.assertEqual([r for r in new_body if r in set(old_body)], old_body)
        champs = {}
        for r in added:
            champs[r[FI]] = champs.get(r[FI], 0) + 1
        self.assertEqual(champs, {f: 3 for f in PP_TEXT_FIELDS})
        # les 18 ajoutées sont identiques, cellule à cellule, au registre officiel.
        for r in added:
            self.assertEqual(tuple(BY_KEY[r[KI]]), r, r[KI])

    def test_5_links_cannot_enter_the_url_guard_refuses_them(self):
        mutants = [
            # garde les |Link des 3 entités, retire leurs 18 rangées de texte.
            ("M_LIENS_SEULS",
             "drop = lambda r: r[gi].upper() in ENTITES_PP and r[fi] != CHAMP_LIEN", 18, 0),
            # ne retire rien du tout : tout entre, liens compris.
            ("M_RIEN_RETIREE", "drop = lambda r: False", 0, 3),
        ]
        for name, drop, gone, pin in mutants:
            with self.subTest(mutant=name):
                proc, out = derive_tool(mutant_tool(drop, gone, pin))
                self.assertNotEqual(proc.returncode, 0, name)
                self.assertIn(STOP_URL, proc.stderr)
                self.assertEqual(out, b"")
                # contrôle inverse : la garde neutralisée, ça dérive - et les
                # règles du contrat seules le voient (24 cellules en trop).
                proc, out = derive_tool(mutant_tool(drop, gone, pin, guard_on=False))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = read_rows(out)
                self.assertEqual(violations_liens_pp(rows), sorted(PP_LINK_KEYS))
                self.assertEqual(len(violations_review(rows)), 24)
                self.assertNotEqual(hashlib.sha256(out).hexdigest(), EXPECTED_OUT_SHA)

    def test_6_mutant_removing_the_descriptions_goes_red(self):
        # le mutant du grain d'avant : toutes les rangées des 3 entités.
        proc, out = derive_tool(mutant_tool("drop = lambda r: r[gi].upper() in ENTITES_PP", 21, 0))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = read_rows(out)
        v = violations_descriptions(rows)
        self.assertEqual(len(v), 3)
        self.assertTrue(all(x.startswith("absente") for x in v), v)
        self.assertNotEqual(violations_perimeter(rows), [])
        self.assertEqual(violations_liens_pp(rows), [])
        self.assertEqual(violations_review(rows), [])
        self.assertNotEqual(hashlib.sha256(out).hexdigest(), EXPECTED_OUT_SHA)
        # une seule |Description retirée : une seule violation, et elle est nommée.
        for guid in PP_ENTITIES:
            drop = ("drop = lambda r: r[ki] == '%s|Description' or "
                    "(r[gi].upper() in ENTITES_PP and r[fi] == CHAMP_LIEN)" % guid)
            with self.subTest(mutant=f"M_UNE_DESCRIPTION_RETIREE:{guid[:8]}"):
                proc, out = derive_tool(mutant_tool(drop, 4, 2))
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = read_rows(out)
                v = violations_descriptions(rows)
                self.assertEqual(len(v), 1)
                self.assertIn(guid + "|Description", v[0])
                self.assertNotEqual(violations_perimeter(rows), [])
                self.assertNotEqual(hashlib.sha256(out).hexdigest(), EXPECTED_OUT_SHA)

    def test_7_only_the_16_authorized_prerelease_urls_survive(self):
        self.assertEqual(violations_review(self.rows), [])
        hdr, body = self.rows[0], self.rows[1:]
        seen = {(r[hdr.index("key")], hdr[i]): c for r in body for i, c in enumerate(r) if "-review" in c}
        self.assertEqual(len(seen), 16)
        self.assertEqual({k[0] for k in seen}, set(URL_PREFIX))

    def test_8_inverse_control_mutated_input_is_refused(self):
        raw = REGISTRY.read_bytes()
        # Un octet muté dans une cellule conservée (ajout d'un espace en fin de
        # dernière ligne) : ce n'est plus le registre officiel -> STOP, exit non nul.
        mutated = raw[:-2] + b" \r\n" if raw.endswith(b"\r\n") else raw + b" "
        with tempfile.TemporaryDirectory() as td:
            src = pathlib.Path(td) / "mutated.csv"
            dst = pathlib.Path(td) / "out.csv"
            src.write_bytes(mutated)
            proc = run_tool(src, dst)
            self.assertNotEqual(proc.returncode, 0, "un registre muté doit être refusé")
            self.assertIn("STOP", proc.stderr)
            self.assertFalse(dst.exists(), "aucune sortie ne doit être écrite")

    def test_9_review_non_autorise_est_refuse_et_la_garde_est_necessaire(self):
        other = next(r[KI] for r in BODY if r[GI].upper() not in PP_ENTITIES
                     and r[KI] not in (f"{EXISTING_CARD}|Link", f"{A0_CARD}|Link"))
        cases = [(other, "en", URL["A0"] + "en.pdf"),
                 # P24-109 : une rangée de texte des 3 entités, que la garde ne
                 # voyait pas avant (elle était retirée avant la garde).
                 (PP_ENTITIES[0] + "|Description", "en", URL["A0"] + "en.pdf"),
                 (f"{A0_CARD}|Link", "fr", URL["Light"] + "fr.pdf"),
                 (f"{A0_CARD}|Link", "en", URL["A0"] + "fr.pdf"),
                 (f"{A0_CARD}|Link", "fr", URL["A0"] + "fr.pdf "),
                 (f"{EXISTING_CARD}|Link", "field_type", "Hyperlink-review")]
        for case in cases:
            with self.subTest(case=case):
                proc, out = derive_mutated(case, guard_on=True)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(STOP_URL, proc.stderr)
                self.assertEqual(out, b"")
                proc, out = derive_mutated(case, guard_on=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(out)

    def test_10_a_mutated_cell_in_a_dropped_row_never_enters(self):
        case = (PP_ENTITIES[0] + "|Link", "en", "https://example.invalid/anything-review.pdf")
        for guard_on in (True, False):
            with self.subTest(guard_on=guard_on):
                proc, out = derive_mutated(case, guard_on=guard_on)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(hashlib.sha256(out).hexdigest(), EXPECTED_OUT_SHA)
                self.assertEqual(len(out), EXPECTED_OUT_BYTES)

    def test_11_the_tool_s_own_pins_stop_a_predicate_that_drops_a_description(self):
        """Témoin des épingles INTERNES du dérivateur (règle 10).

        Les tests 5 et 6 réépinglent ces épingles, pour que leur rouge vienne des
        règles du contrat. Ici on ne les touche pas, ou une seule : l'outil doit
        s'arrêter tout seul, et la trace doit nommer l'épingle qui a parlé.
        """
        une_description = ("drop = lambda r: r[ki] == '%s|Description' or "
                           "(r[gi].upper() in ENTITES_PP and r[fi] == CHAMP_LIEN)" % PP_ENTITIES[0])
        # (i) périmètre réépinglé sur le mutant, épingle de présence intacte :
        #     c'est ELLE qui parle (la trace la nomme si la ligne existe encore).
        src = mutant_tool(drop=une_description, gone=4)
        proc, out = derive_tool(src)
        self.assertNotEqual(proc.returncode, 0, "l'épingle de présence a laissé passer")
        self.assertEqual(out, b"")
        n = ligne_de(src, L_DESCRIPTION)
        if n is not None:
            self.assertIn(f"line {n},", proc.stderr)
        # (ii) rien de réépinglé : c'est le périmètre qui parle, avec ses comptes.
        src = mutant_tool(drop=une_description)
        proc, out = derive_tool(src)
        self.assertNotEqual(proc.returncode, 0, "l'épingle de périmètre a laissé passer")
        self.assertEqual(out, b"")
        self.assertIn("(679, 4, 675)", proc.stderr)
        n = ligne_de(src, L_PERIMETER)
        if n is not None:
            self.assertIn(f"line {n},", proc.stderr)
        # (iii) contrôle : une rangée |Title en plus, périmètre réépinglé - les
        #       épingles internes ne voient rien (les 3 Description sont là) ;
        #       c'est la règle 4 du contrat qui la voit.
        un_titre = ("drop = lambda r: r[ki] == '%s|Title' or "
                    "(r[gi].upper() in ENTITES_PP and r[fi] == CHAMP_LIEN)" % PP_ENTITIES[0])
        proc, out = derive_tool(mutant_tool(drop=un_titre, gone=4))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        rows = read_rows(out)
        self.assertEqual(violations_descriptions(rows), [])
        self.assertNotEqual(violations_perimeter(rows), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
