#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat des lancements d'interprete et des textes imprimes : chacun dit `-X utf8`, la lecture
dit son encodage, et la docstring d'un test tient dans la page du poste (#1460, P24-202).

    python -I -X utf8 tools/test_1460-lancements-enfants-utf8.py

CE QUE CE BANC GARDE. Un enfant lance par `[sys.executable, "-I", ...]` est coupe de son
environnement : `-I` implique `-E`, qui ignore PYTHONIOENCODING et PYTHONUTF8. L'enfant ecrit
donc dans la page de codes du poste -- UTF-8 en CI (`ubuntu-latest`) et sur un poste a ACP 65001,
cp1252 sur un poste Windows francais -- quand le banc le lit en UTF-8. Un enfant lance sans `-X
utf8` fait de meme, avec ou sans `-I`. Sur ce poste-la : un plantage muet dans le fil de lecture
(`stdout` vaut alors `None`), des litteraux accentues qui ne se retrouvent jamais, ou un enfant
qui plante en imprimant un caractere que la page ne porte pas. Le meme commit est vert en CI et
rouge sur le poste. Rapport de web2 le 30/12/2026 sur #1460 : les 100 commandes Python de la CI,
jouees sur un poste cp1252, font 11 rouges sur 8 bancs.

CE QUI EST PINGE, dans tout fichier Python suivi par git :
  1. LE MECANISME, sur tout siege : un enfant lance par `-I -X utf8` ecrit de l'UTF-8 sur sa
     sortie standard, meme quand l'environnement annonce une autre page de codes ; un enfant muet
     (`-I` seul, ou sans `-X utf8`) ecrit dans la page du poste, pas dans celle de l'environnement.
  2. L'ENFANT : chaque lancement de l'interprete porte `-X utf8`, avec ou sans `-I`.
  3. LA LECTURE : chaque `subprocess.run` alimente par un de ces lancements, pris en mode texte,
     dit son `encoding` -- sans lui, un banc qui n'est pas en mode UTF-8 decoderait dans la page
     du poste un enfant qui ecrit en UTF-8 : le piege inverse, sur les autres postes.
  4. AUCUN ANGLE MORT SUR `-I` : chaque litteral `"-I"` (ou `'-I'`) est vu par l'analyseur, soit
     dans un lancement, soit nomme -- liste construite autrement, `-I` d'un autre programme.
     Rien n'est ignore en silence.
  5. LA REGRESSION EST VUE, des deux cotes : sur une copie d'un banc reel du depot, retirer `-X
     utf8` d'un seul lancement nomme ce lancement ; retirer `encoding` d'une seule lecture nomme
     cette lecture ; la copie intacte ne nomme rien.
  6. LES TEMOINS SONT DECLARES : ce banc lance deux enfants muets, ecrits expres (le temoin du
     mecanisme et son contre-temoin) ; l'emulateur de siege cp1252 reconnait `-I` pour le
     remplacer et n'en lance aucun ; la campagne de siege lance le banc comme la CI le fait, sans
     `-X utf8`. Inventaire tient leur compte exact, rien de plus.
  7. LA DOCSTRING : la docstring de chaque fonction `test*` s'encode en cp1252. `unittest`
     l'imprime -- et un caractere que la page du poste ne porte pas leve `UnicodeEncodeError`
     DANS le lanceur : le banc est rouge avant d'avoir mesure quoi que ce soit, et son rouge ne
     dit rien du code qu'il eprouve.

POURQUOI LE DEPOT ENTIER. Le rapport de web2 (30/12, sur son poste cp1252) nomme onze commandes
rouges sur huit bancs, trois rejoues avec une option de plus. Quatre causes y sont lues dans le
code, et elles ne se ressemblent pas. Huit commandes tiennent au LANCEMENT (22 lancements muets
dans six bancs, le banc de la charpente compris) : l'enfant ecrit dans la page du poste, et le banc
le lit en UTF-8. Une tient au TEXTE : `unittest` imprime la docstring de chaque cas, et le banc de
la charpente y mettait un caractere que cp1252 ne porte pas -- le lanceur leve alors
`UnicodeEncodeError`, et le banc est rouge avant d'avoir rien mesure. Une tient a une LECTURE sans
encodage : le banc du menu OWL relit sa source par un enveloppeur qui avait perdu son `encoding`.
Une tient aux FINS DE LIGNE du checkout, et ne releve pas de ce banc. Une porte limitee aux
`test_*.py` ne verrait pas les outils (`2457-p23-69-app60-schema.py` n'est pas un `test_*.py`) ;
une porte limitee aux lancements `-I` ne verrait pas le banc de la charpente, qui lance ses deux
enfants sans `-I` ; une porte limitee aux lancements ne verrait ni le texte imprime ni la lecture
sans encodage. Au 2026-12-30, les 74 lancements de l'interprete vivent sous `tools/`, `scripts/`
et `Validation/`.

Std-lib seule, hors ligne, aucun artefact, aucun reseau ; `git` pour la liste des fichiers suivis,
trois enfants pour le temoin du mecanisme. Sortie : unittest (`Ran N tests`, `OK`). Un montage
impossible (git ou l'interpreteur absent) est un rouge nomme : rien n'a ete mesure.
"""
import ast
import codecs
import locale
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
MOI = Path(__file__).resolve()
FORMES_UTF8 = ("utf8", "utf8=1")
# Planchers mesures le 2026-12-30 sur 1991631c : 355 fichiers Python suivis, dont 74 lancements de
# l'interprete ecrits en liste -- 54 portant `-I` (17 corrects, 37 muets), 20 sans `-I`, tous muets.
PLANCHER_FICHIERS = 300
PLANCHER_LANCEMENTS = 54


def fichiers_suivis(racine):
    """Tout fichier Python suivi par git -- le perimetre du contrat."""
    brut = subprocess.run(["git", "-C", str(racine), "ls-files", "-z", "--", "*.py"],
                          capture_output=True, check=True).stdout
    noms = [n for n in brut.decode("utf-8").split("\0") if n]
    return sorted(n for n in noms if n.endswith(".py"))


def lancements(arbre):
    """Les listes et tuples qui lancent l'interprete (`sys.executable` en tete), avec ou sans `-I` :
    {liste: chaines}."""
    trouves = {}
    for noeud in ast.walk(arbre):
        if isinstance(noeud, (ast.List, ast.Tuple)) and noeud.elts \
                and isinstance(noeud.elts[0], ast.Attribute) and noeud.elts[0].attr == "executable":
            trouves[noeud] = [e.value for e in noeud.elts
                              if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return trouves


def porte_utf8(chaines):
    if any(c.startswith("-Xutf8") for c in chaines):
        return True
    if "-X" not in chaines:
        return False
    i = chaines.index("-X")
    return i + 1 < len(chaines) and chaines[i + 1] in FORMES_UTF8


def analyser(texte):
    """Rend {muets, corrects, inconnus, lectures, hors_page} : cinq listes de numeros de ligne.

    muets     : lancements de l'interprete sans `-X utf8`
    corrects  : lancements de l'interprete avec `-X utf8`
    inconnus  : litteraux `"-I"` qui ne sont dans aucun lancement reconnu -- l'instrument les nomme
                au lieu de les laisser passer
    lectures  : `subprocess.run` alimente par un lancement de l'interprete, pris en mode texte,
                sans `encoding`
    hors_page : fonctions `test*` dont la docstring porte un caractere que la page cp1252 ne porte
                pas -- `unittest` imprime cette docstring, et l'imprimeur leve alors
                `UnicodeEncodeError` sur un poste qui n'est pas en mode UTF-8
    """
    arbre = ast.parse(texte)
    listes = lancements(arbre)
    muets = sorted(n.lineno for n, c in listes.items() if not porte_utf8(c))
    corrects = sorted(n.lineno for n, c in listes.items() if porte_utf8(c))
    vus = {id(e) for n in listes for e in n.elts
           if isinstance(e, ast.Constant) and e.value == "-I"}
    inconnus = sorted(n.lineno for n in ast.walk(arbre)
                      if isinstance(n, ast.Constant) and n.value == "-I" and id(n) not in vus)
    return {"muets": muets, "corrects": corrects, "inconnus": inconnus,
            "lectures": lectures_sans_encodage(arbre, listes),
            "hors_page": docstrings_hors_page(arbre)}


def docstrings_hors_page(arbre):
    """Les lignes des fonctions `test*` dont la docstring ne s'encode pas en cp1252.

    `unittest` imprime la description de chaque cas : la premiere ligne de sa docstring. Un
    caractere que la page du poste ne porte pas (`\\u26d4`, `\\u26a0`) fait lever
    `UnicodeEncodeError` a l'imprimeur lui-meme -- le banc est rouge, et son rouge ne dit rien du
    code qu'il eprouve. Mesure le 2026-12-30 sur 1991631c : 265 docstrings de fonctions `test*`
    lues dans 18 des 355 fichiers Python suivis, 2 hors cp1252, toutes deux dans le banc de la
    charpente -- les lignes nommees sont celles des `def` (114 et 138) ; les caracteres sont dans
    les docstrings (115 et 141).
    """
    lignes = []
    for n in ast.walk(arbre):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test"):
            doc = ast.get_docstring(n)
            if doc:
                try:
                    doc.encode("cp1252")
                except UnicodeEncodeError:
                    lignes.append(n.lineno)
    return sorted(lignes)


def lectures_sans_encodage(arbre, listes):
    """Les `subprocess.run` alimentes par un lancement de l'interprete (la liste elle-meme, ou un nom
    auquel elle est assignee), lus en mode texte, sans `encoding`."""
    identifiants = {id(n) for n in listes}
    noms = {x.id for n in ast.walk(arbre) if isinstance(n, ast.Assign)
            and any(id(x) in identifiants for x in ast.walk(n.value))
            for x in ast.walk(ast.Tuple(elts=n.targets, ctx=ast.Load())) if isinstance(x, ast.Name)}
    trouves = []
    for n in ast.walk(arbre):
        if not (isinstance(n, ast.Call) and ast.unparse(n.func) == "subprocess.run" and n.args):
            continue
        alimente = any(id(x) in identifiants or (isinstance(x, ast.Name) and x.id in noms)
                       for x in ast.walk(n.args[0]))
        cles = {k.arg: k.value for k in n.keywords}
        texte = any(ast.unparse(cles[c]) == "True" for c in ("text", "universal_newlines") if c in cles)
        if alimente and texte and "encoding" not in cles:
            trouves.append(n.lineno)
    return sorted(trouves)


def analyser_fichier(racine, rel):
    return analyser((racine / rel).read_text(encoding="utf-8-sig"))


def nom_codec(nom):
    """Le nom canonique : `cp65001` et `utf-8` sont la meme page."""
    try:
        return codecs.lookup(nom).name
    except LookupError:
        return nom


def page_du_poste():
    lire = getattr(locale, "getencoding", None) or locale.getpreferredencoding
    return lire()


EN_TETE = "import subprocess, sys\n"
UTF8_E = "\u00e9\n".encode("utf-8")
CP1252_E = "\u00e9\n".encode("cp1252")


class Mecanisme(unittest.TestCase):
    """Le mecanisme, sur tout siege : c'est lui que la correction achete. Les deux lancements muets
    (le temoin `-I` seul, son contre-temoin sans `-I`) sont ecrits expres -- Inventaire tient leur
    compte."""

    CODE = "print('\\u00e9')"
    PAGE = "import sys; print(sys.stdout.encoding)"
    ENV = dict(os.environ, PYTHONIOENCODING="cp1252")   # ce qu'un banc croit pouvoir imposer

    def octets(self, r):
        """La sortie d'un enfant qui a tourne ; Windows traduit la fin de ligne en mode texte."""
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        return r.stdout.replace(b"\r\n", b"\n")

    def test_un_enfant_lance_par_I_et_X_utf8_ecrit_de_l_utf8(self):
        """Sur tout siege, meme quand l'environnement annonce une autre page de codes."""
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", self.CODE],
                           capture_output=True, env=self.ENV)
        self.assertEqual(self.octets(r), UTF8_E, "l'enfant lance par -I -X utf8 doit ecrire de l'UTF-8")

    def test_la_page_de_codes_d_un_enfant_muet_est_celle_du_poste(self):
        """Sans -X utf8, l'enfant suit le poste, pas l'environnement (`-E` l'ignore). Sur un poste
        cp1252 il ecrit en cp1252 quand le banc le lit en UTF-8 : c'est le defaut."""
        r = subprocess.run([sys.executable, "-I", "-c", self.PAGE], capture_output=True, env=self.ENV)
        page = self.octets(r).decode("ascii").strip()
        print("page de codes d'un enfant muet (-I seul) sur ce siege : %s" % page, file=sys.stderr)
        self.assertEqual(nom_codec(page), nom_codec(page_du_poste()),
                         "l'enfant muet doit ecrire dans la page du poste")

    def test_sans_I_l_enfant_suite_l_environnement(self):
        """Temoin de l'instrument : sur ce siege, la comparaison sait voir une page autre que l'UTF-8."""
        r = subprocess.run([sys.executable, "-c", self.CODE], capture_output=True, env=self.ENV)
        self.assertEqual(self.octets(r), CP1252_E, "sans -I, l'enfant suit PYTHONIOENCODING")


class Inventaire(unittest.TestCase):
    """Le perimetre reel du depot."""

    # Les trois fichiers suivis autorises a porter autre chose que zero, et ce qu'ils doivent porter
    # EXACTEMENT : (lancements sans -X utf8, lectures sans encoding, litteraux `-I` hors lancement).
    # Tout autre fichier : zero. Un compte qui change est un rouge nomme, pas une exemption muette.
    TEMOINS = {
        # ce banc : le temoin du mecanisme (`-I` seul) et son contre-temoin (sans `-I`) ; les deux
        # litteraux sont ceux de l'analyseur
        "tools/test_1460-lancements-enfants-utf8.py": (2, 0, 2),
        # l'emulateur de siege cp1252 : il reconnait `-I` pour le remplacer a la relance, il n'en
        # lance aucun
        "tools/1460-p24-202-emule-siege-cp1252.py": (0, 0, 2),
        # la campagne de siege : elle lance le banc SANS `-X utf8`, comme la CI le fait sur un poste
        # qui n'est pas en mode UTF-8 -- sinon le siege cp1252 n'existerait plus
        "tools/1460-p24-202-campagne-siege-cp1252.py": (1, 0, 0),
    }
    CLES = ("muets", "lectures", "inconnus")
    EMULATEUR = "tools/1460-p24-202-emule-siege-cp1252.py"

    @classmethod
    def setUpClass(cls):
        cls.fichiers = [(rel, analyser_fichier(RACINE, rel)) for rel in fichiers_suivis(RACINE)]

    def comptes(self, rang):
        """Chaque fichier porte exactement son compte : zero, sauf les temoins declares.

        Le rouge nomme TOUS les fichiers en faulte. Un controle qui s'arrete au premier ne dit pas
        combien il en reste a corriger -- et le prochain tour decouvre le suivant."""
        cle = self.CLES[rang]
        ecarts = ["%s : %d attendus, %d vus : %s" % (rel, self.TEMOINS.get(rel, (0, 0, 0))[rang],
                                                       len(r[cle]), r[cle])
                  for rel, r in self.fichiers if len(r[cle]) != self.TEMOINS.get(rel, (0, 0, 0))[rang]]
        self.assertFalse(ecarts, "%s : %d fichier(s) en faulte\n%s" % (cle, len(ecarts), "\n".join(ecarts)))

    def test_le_perimetre_nest_pas_vide(self):
        """Sans quoi le controle serait vert parce qu'il ne verrait rien."""
        self.assertGreaterEqual(len(self.fichiers), PLANCHER_FICHIERS,
                                "fichiers Python suivis : %d" % len(self.fichiers))

    def test_aucun_lancement_muet(self):
        """Chaque lancement de l'interprete porte `-X utf8`, avec ou sans `-I`."""
        self.comptes(0)

    def test_aucune_lecture_sans_encodage(self):
        """Chaque lecture en mode texte d'un enfant lance par l'interprete dit son encodage."""
        self.comptes(1)

    def test_aucun_litteral_I_inconnu(self):
        """Aucun litteral `-I` n'echappe a l'analyseur."""
        self.comptes(2)

    def test_aucune_docstring_de_test_hors_cp1252(self):
        """`unittest` imprime la docstring de chaque cas : elle doit tenir dans la page d'un poste
        Windows francais. Sinon le banc est rouge pour une raison qui n'est pas la sienne -- et son
        rouge ne dit rien du code qu'il eprouve."""
        vus = ["%s:%d" % (rel, l) for rel, r in self.fichiers for l in r["hors_page"]]
        self.assertEqual(vus, [], "docstrings hors cp1252 : %s" % vus)

    def test_les_temoins_declares_sont_des_fichiers_suivis(self):
        """Une cle du tableau sans fichier suivi est un temoin qui ne garde rien."""
        suivis = {rel for rel, _ in self.fichiers}
        self.assertEqual(sorted(set(self.TEMOINS) - suivis), [])

    def test_le_perimetre_contient_des_lancements_corrects(self):
        """Le controle voit les lancements : il en trouve, il n'est pas muet."""
        total = sum(len(r["corrects"]) for _, r in self.fichiers)
        self.assertGreaterEqual(total, PLANCHER_LANCEMENTS, "lancements corrects vus : %d" % total)

    def test_ce_banc_se_mesure_lui_meme(self):
        """Les deux temoins muets de Mecanisme sont dans cette classe ; le lancement correct est
        le sien ; les litteraux `-I` de l'instrument sont dans l'analyseur."""
        texte = MOI.read_text(encoding="utf-8-sig")
        r = analyser(texte)
        classes = [n for n in ast.walk(ast.parse(texte))
                   if isinstance(n, ast.ClassDef) and n.name == Mecanisme.__name__]
        self.assertEqual(len(classes), 1, "la classe du mecanisme doit exister une fois")
        for ligne in r["muets"]:
            self.assertTrue(classes[0].lineno <= ligne <= classes[0].end_lineno,
                            "un lancement muet hors de %s, ligne %d" % (Mecanisme.__name__, ligne))
        self.assertEqual(len(r["corrects"]), 1, "un seul lancement correct : %s" % r["corrects"])
        self.assertTrue(classes[0].lineno <= r["corrects"][0] <= classes[0].end_lineno,
                        "le lancement correct doit etre dans %s" % Mecanisme.__name__)
        fonctions = [n for n in ast.walk(ast.parse(texte)) if isinstance(n, ast.FunctionDef)
                     and n.name == "analyser"]
        self.assertEqual(len(fonctions), 1, "la fonction qui lit le litteral -I")
        for ligne in r["inconnus"]:
            self.assertTrue(fonctions[0].lineno <= ligne <= fonctions[0].end_lineno,
                            "litteral -I hors de l'analyseur, ligne %d" % ligne)

    def test_l_emulateur_reconnait_I_sans_le_lancer(self):
        """Les litteraux `-I` de l'emulateur sont dans sa fonction de relance : il reconnait
        l'option pour la remplacer, il ne lance aucun enfant muet."""
        texte = (RACINE / self.EMULATEUR).read_text(encoding="utf-8-sig")
        r = analyser(texte)
        fonctions = [n for n in ast.walk(ast.parse(texte)) if isinstance(n, ast.FunctionDef)
                     and n.name == "run_emule"]
        self.assertEqual(len(fonctions), 1, "la fonction de relance de l'emulateur doit exister une fois")
        for ligne in r["inconnus"]:
            self.assertTrue(fonctions[0].lineno <= ligne <= fonctions[0].end_lineno,
                            "litteral -I hors de run_emule, ligne %d" % ligne)


class Formes(unittest.TestCase):
    """L'instrument lui-meme : il doit voir chaque forme, pas une seule."""

    MUET = EN_TETE + 'subprocess.run([sys.executable, "-I", "t.py"], capture_output=True)\n'
    CORRECT = EN_TETE + 'subprocess.run([sys.executable, "-I", "-X", "utf8", "t.py"])\n'
    COLLE = EN_TETE + 'subprocess.run([sys.executable, "-Xutf8", "-I", "t.py"])\n'
    EGAL = EN_TETE + 'subprocess.run([sys.executable, "-X", "utf8=1", "-I", "t.py"])\n'
    NU = EN_TETE + 'subprocess.run([sys.executable, "t.py"], capture_output=True)\n'
    NU_CORRECT = EN_TETE + 'subprocess.run((sys.executable, "-X", "utf8", "t.py"))\n'
    AUTRE = "import subprocess\n" + 'subprocess.run(["grep", "-I", "mot"])\n'
    CONSTRUIT = EN_TETE + 'drapeaux = ["-I", "t.py"]\nsubprocess.run([sys.executable] + drapeaux)\n'
    DOC_HORS_PAGE = EN_TETE + 'def test_un_cas(self):\n    """\\u26d4 piege : ..."""\n'
    DOC_DANS_PAGE = EN_TETE + 'def test_un_cas(self):\n    """Piege : ..."""\n'
    DOC_HORS_TEST = EN_TETE + 'def une_fonction(self):\n    """\\u26d4 piege : ..."""\n'

    def test_l_enfant(self):
        self.assertEqual(analyser(self.MUET)["muets"], [2])
        self.assertEqual(analyser(self.CORRECT)["corrects"], [2])
        self.assertEqual(analyser(self.COLLE)["corrects"], [2])
        self.assertEqual(analyser(self.EGAL)["corrects"], [2])
        self.assertEqual(analyser(self.CORRECT)["muets"], [])
        self.assertEqual(analyser(self.NU)["muets"], [2], "un lancement sans -I est vu, et muet")
        self.assertEqual(analyser(self.NU_CORRECT)["corrects"], [2])

    def test_aucun_angle_mort(self):
        """Le `-I` d'un autre programme et la liste construite autrement sont nommes."""
        self.assertEqual(analyser(self.AUTRE)["inconnus"], [2])
        self.assertEqual(analyser(self.CONSTRUIT)["inconnus"], [2])
        self.assertEqual(analyser(self.CONSTRUIT)["muets"], [3], "la liste `[sys.executable] + x` est un lancement")

    def test_la_lecture(self):
        """La liste elle-meme, ou un nom auquel elle est assignee : la lecture doit dire son encodage."""
        directe = EN_TETE + 'subprocess.run([sys.executable, "-I", "-X", "utf8", "t.py"], text=True)\n'
        dite = EN_TETE + 'subprocess.run([sys.executable, "-I", "-X", "utf8", "t.py"], text=True, encoding="utf-8")\n'
        par_nom = EN_TETE + 'cmd = [sys.executable, "-I", "-X", "utf8", "t.py"]\nr = subprocess.run(cmd + ["a"], universal_newlines=True)\n'
        nue = EN_TETE + 'subprocess.run([sys.executable, "t.py"], capture_output=True, text=True)\n'
        octets = EN_TETE + 'r = subprocess.run([sys.executable, "-I", "-X", "utf8", "t.py"], capture_output=True)\n'
        hors = EN_TETE + 'r = subprocess.run(["git", "log"], capture_output=True, text=True)\n'
        self.assertEqual(analyser(directe)["lectures"], [2])
        self.assertEqual(analyser(dite)["lectures"], [])
        self.assertEqual(analyser(par_nom)["lectures"], [3])
        self.assertEqual(analyser(nue)["lectures"], [2], "la lecture d'un lancement sans -I est vue")
        self.assertEqual(analyser(octets)["lectures"], [])
        self.assertEqual(analyser(hors)["lectures"], [])

    def test_la_docstring(self):
        """Seule la docstring d'une fonction `test*` est lue : c'est elle qu'un lanceur imprime."""
        self.assertEqual(analyser(self.DOC_HORS_PAGE)["hors_page"], [2])
        self.assertEqual(analyser(self.DOC_DANS_PAGE)["hors_page"], [])
        self.assertEqual(analyser(self.DOC_HORS_TEST)["hors_page"], [])


class Regression(unittest.TestCase):
    """La regression doit etre vue, des deux cotes : sur une copie d'un banc reel du depot."""

    REL = "tools/test_458-p24-97-insert.py"
    REL_NU = "tools/test_1460-structure-charpente-pilot.py"

    def test_le_retrait_de_X_utf8_d_un_lancement_est_nomme(self):
        texte = (RACINE / self.REL).read_text(encoding="utf-8-sig")
        intact = analyser(texte)
        self.assertEqual((intact["muets"], intact["lectures"]), ([], []), "la copie intacte ne nomme rien")
        self.assertGreaterEqual(len(intact["corrects"]), 2)
        retire = re.subn(r'("-I"), ("-X"), ("utf8"), ', r"\1, ", texte, count=1)
        self.assertEqual(retire[1], 1, "le retrait doit viser un seul lancement")
        mute = analyser(retire[0])
        self.assertEqual(mute["muets"], [intact["corrects"][0]], "le lancement retire doit etre nomme (ligne)")
        self.assertEqual(len(mute["corrects"]), len(intact["corrects"]) - 1)

    def test_le_retrait_de_X_utf8_d_un_lancement_nu_est_nomme(self):
        """Le banc que web2 a vu rouge : son enfant est lance sans `-I`."""
        texte = (RACINE / self.REL_NU).read_text(encoding="utf-8-sig")
        self.assertNotIn('"-I"', texte, "le temoin doit etre de la famille des lancements sans -I")
        intact = analyser(texte)
        self.assertEqual((intact["muets"], intact["lectures"]), ([], []), "la copie intacte ne nomme rien")
        self.assertGreaterEqual(len(intact["corrects"]), 2)
        retire = re.subn(r'\[sys\.executable, ("-X"), ("utf8"), ', "[sys.executable, ", texte, count=1)
        self.assertEqual(retire[1], 1, "le retrait doit viser un seul lancement")
        mute = analyser(retire[0])
        self.assertEqual(mute["muets"], [intact["corrects"][0]], "le lancement retire doit etre nomme (ligne)")
        self.assertEqual(len(mute["corrects"]), len(intact["corrects"]) - 1)

    def test_une_docstring_hors_cp1252_est_nommee(self):
        """Le banc que web2 a vu rouge : sa deuxieme cause etait une docstring imprimee par le
        lanceur de tests, et qui ne tenait pas dans la page du poste."""
        texte = (RACINE / self.REL_NU).read_text(encoding="utf-8-sig")
        self.assertEqual(analyser(texte)["hors_page"], [], "la copie intacte ne nomme rien")
        vise = re.search('"""Pi\u00e8ge : ', texte)          # la docstring corrigee du cas 6
        self.assertIsNotNone(vise, "le banc temoin doit porter la docstring corrigee")
        attendue = texte[:vise.start()].count("\n")          # la fonction est declaree la ligne d'avant
        mute = texte[:vise.start()] + '"""\\u26d4 ' + vise.group(0)[3:] + texte[vise.end():]
        self.assertEqual(analyser(mute)["hors_page"], [attendue],
                         "la docstring qui ne tient pas dans la page doit etre nommee (ligne de la fonction)")

    def test_le_retrait_de_l_encodage_d_une_lecture_est_nomme(self):
        texte = (RACINE / self.REL).read_text(encoding="utf-8-sig")
        self.assertEqual(analyser(texte)["lectures"], [], "la copie intacte ne nomme rien")
        vise = re.search(r'text=True, encoding="utf-8"\)', texte)          # la premiere lecture epinglee
        self.assertIsNotNone(vise, "le banc temoin doit porter une lecture epinglee")
        attendue = texte[:texte.rfind("subprocess.run(", 0, vise.start())].count("\n") + 1   # ligne de l'appel
        retire = texte[:vise.start()] + "text=True)" + texte[vise.end():]
        self.assertEqual(retire.count(vise.group(0)), texte.count(vise.group(0)) - 1,
                         "le retrait doit avoir enleve une lecture epinglee, et une seule")
        self.assertEqual(analyser(retire)["lectures"], [attendue], "la lecture retiree doit etre nommee (ligne)")


if __name__ == "__main__":
    unittest.main()
