#!/usr/bin/env python3
"""Banc hors ligne de tools/134-p24-150-espaces-insecables.py (#134, P24-150).

Bibliotheque standard seule, hors ligne, aucun artefact. Les CSV du checkout
sont lus en lecture seule (jamais ecrits) ; tous les autres cas sont des
fixtures synthetiques ecrites dans un dossier temporaire.

CHAQUE MUTANT SUBIT LA MEME BATTERIE que l'outil sain : un mutant qui ne fait
rougir aucun controle est un SURVIVANT, et le banc echoue. La batterie est donc
une fonction de l'outil (batterie(m)), jamais une liste de controles choisis
a la main pour chaque mutant.

    python -I tools/test_134-p24-150-espaces-insecables.py
"""
import contextlib
import csv
import io
import os
import re
import sys
import tempfile
import types

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "134-p24-150-espaces-insecables.py")
RACINE = os.path.dirname(ICI)
DECK = os.path.join(RACINE, "Cards", "Rules", "Argumentum Rules - Cards.csv")
PP = os.path.join(RACINE, "Cards", "Rules", "Argumentum Rules - Cards Print and Play.csv")
VERTUS = os.path.join(RACINE, "Cards", "Fallacies", "Argumentum Virtues - Taxonomy.csv")
SOPHISMES = os.path.join(RACINE, "Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")

# Les neuf colonnes de prose francaise du CSV des Sophismes (P24-150). Six ne
# portent pas le suffixe _fr, et l'une porte une espace dans son nom
# ("exemple politique"). Toutes les U+00A0 du fichier vivent dans ces
# colonnes : la copie "sans U+00A0" du banc les retire donc toutes.
COLONNES_SOPHISMES = [
    "text_fr", "desc_fr", "example_fr", "nom_vulgaris\xe9", "Remarques", "latin1",
    "exemple politique", "proverbe", "AIF_criticalQuestion"]

with open(OUTIL, encoding="utf-8") as fh:
    SRC = fh.read()

NBSP = "\u00a0"
BOM = b"\xef\xbb\xbf"
NBSP_B = NBSP.encode("utf-8")

SIGNES = "?!:;\u00bb"   # les signes doubles de l'outil (les memes, ecrits ici)
GUILL = "\u00ab"        # le guillemet ouvrant de l'outil

MUT = {}
DEFENSE = {}


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


def defense(nom, raison):
    """Une clause qu'aucun mutant simple ne peut tuer : sa raison est ecrite."""
    DEFENSE[nom] = raison


# ------------------------------------------------------------------------ fixtures

F0_LIGNES = [
    "pk,Text,Text_en",
    'A,"il dit ""oui"" : oui\nsuite ; voila",en a : b',
    "",
    '""',
    'B,"\u00ab bonjour \u00bb et quoi ?",what ?',
    "C,rien ici,plain",
    'D,"fin par virgule : x",',
]


def octets_f0(lignes=None):
    corps = "\r\n".join(F0_LIGNES if lignes is None else lignes) + "\r\n"
    return BOM + corps.encode("utf-8")


def octets_f0_sans_terminateur():
    """Meme fixture, mais le texte s'arrete SUR une virgule (pas de fin de ligne) :
    la derniere rangee garde son champ vide final."""
    return BOM + "\r\n".join(F0_LIGNES).encode("utf-8")


# Deux fixtures a DEUX colonnes, ou le defaut est dans l'une ou l'autre.
# Une requete a deux colonnes qui n'en traiterait qu'une doit se voir ici :
# F1 porte le defaut dans la PREMIERE colonne, F2 dans la DERNIERE.
F1_LIGNES = [
    "pk,Text,Text2",
    'A,"un mot : deux",rien',
    'B,"rien ici",la fin',
]

F2_LIGNES = [
    "pk,Text,Text2",
    'A,"un mot",deux : trois',
    'B,"rien ici","\u00ab bonjour \u00bb et quoi ?"',
]


def octets_lignes(lignes):
    """Un CSV synthetique : BOM, CRLF, texte en UTF-8."""
    corps = "\r\n".join(lignes) + "\r\n"
    return BOM + corps.encode("utf-8")


TMP = tempfile.mkdtemp(prefix="p24-150-")
CLEAN = []


def ecrire(nom, octets):
    chemin = os.path.join(TMP, nom)
    with open(chemin, "wb") as fh:
        fh.write(octets)
    CLEAN.append(chemin)
    return chemin


def lire(chemin):
    with open(chemin, "rb") as fh:
        return fh.read()


# ------------------------------------------------------------------------ outillage

def instrument(src):
    """Le fichier de l'outil, execute dans son propre module (le mutant n'est
    jamais ecrit sur le disque)."""
    m = types.ModuleType("p24_150_espaces")
    m.__file__ = OUTIL
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


def cli(m, argv):
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.main(list(argv))
    except SystemExit as exc:
        rc = exc.code
    return rc, out.getvalue(), err.getvalue()


def nombre(out, motif):
    m = re.search(motif, out)
    return int(m.group(1)) if m else None


def comptes_sur_copie_sans(chemin, colonnes):
    """(attendu par colonne, total) : le nombre d'ecarts que l'outil DOIT
    nommer sur la copie ou toutes les U+00A0 sont devenues des espaces
    ordinaires.

    Mesure INDEPENDANTE de l'outil : le lecteur `csv` de la bibliotheque
    standard relit le fichier original, et chaque caractere d'espace
    (ordinaire ou insecable) qui precede un signe double ou qui suit un
    guillemet ouvrant devient une espace ordinaire dans la copie -- et une
    espace ordinaire devant un signe double est un ecart. Tout autre
    caractere d'espace n'en devient pas un.
    """
    with open(chemin, encoding="utf-8-sig", newline="") as fh:
        lignes = list(csv.reader(fh))
    if not lignes:
        return {}, 0
    entete = lignes[0]
    par_colonne = {}
    for c in colonnes:
        if c not in entete:
            raise AssertionError("colonne absente de l'en-tete : %s" % c)
        j = entete.index(c)
        n = 0
        for rang in lignes[1:]:
            if j >= len(rang):
                continue
            cellule = rang[j]
            for k, ch in enumerate(cellule):
                if ch != " " and ch != NBSP:
                    continue
                if k + 1 < len(cellule) and cellule[k + 1] in SIGNES:
                    n += 1
                if k > 0 and cellule[k - 1] == GUILL:
                    n += 1
        par_colonne[c] = n
    return par_colonne, sum(par_colonne.values())


# ------------------------------------------------------------------------ mutants
# Une aiguille par comportement : le mutant coupe une ligne, le controle qui la
# regarde doit rougir.

mutant("signe-colon-perdu", 'SIGNES = "?!:;\\u00bb"', 'SIGNES = "?!;\\u00bb"')
mutant("signe-guillemet-fermant-perdu", 'SIGNES = "?!:;\\u00bb"', 'SIGNES = "?!:;"')
mutant("nbsp-caractere-change", 'NBSP = "\\u00a0"', 'NBSP = "\\u202f"')
mutant("occurrences-avant-vide",
       "    return [(k, cellule[k + 1]) for k in range(len(cellule) - 1)\n"
       "            if cellule[k] == ESPACE and cellule[k + 1] in SIGNES]",
       "    return []")
mutant("occurrences-apres-vide",
       "    return [(k + 1, GUILL) for k in range(len(cellule) - 1)\n"
       "            if cellule[k] == GUILL and cellule[k + 1] == ESPACE]",
       "    return []")
mutant("occurrences-apres-index",
       "    return [(k + 1, GUILL) for k in range(len(cellule) - 1)",
       "    return [(k, GUILL) for k in range(len(cellule) - 1)")
mutant("nbsp-mal-place-vide",
       "def nbsp_mal_places(cellule):",
       "def nbsp_mal_places(cellule):\n    return []")
mutant("nbsp-mal-place-tout-conforme",
       "        if apres in SIGNES or avant == GUILL:\n            continue",
       "        if True:\n            continue")
mutant("apply-ecrit-en-dry-run",
       "    if args.dry_run:\n        out.append(\"  DRY-RUN : rien n'est ecrit\")",
       "    if False:\n        out.append(\"  DRY-RUN : rien n'est ecrit\")")
mutant("apply-sans-colonne-exigee",
       "    if not args.column:\n        raise Refus(\"apply exige --column",
       "    if False:\n        raise Refus(\"apply exige --column")
mutant("check-sans-colonne-exigee",
       "    if not args.column:\n        raise Refus(\"check exige --column",
       "    if False:\n        raise Refus(\"check exige --column")
mutant("check-renvoie-ok",
       "    out.append(\"  %d ecart(s)\" % len(ecarts))\n    return ECART",
       "    out.append(\"  %d ecart(s)\" % len(ecarts))\n    return OK")
mutant("check-sans-ecart-avant",
       "            for k, s in occurrences_avant(v):\n"
       "                ecarts.append((pk_v, c, k, \"espace ordinaire devant le signe %s\" % NOM_SIGNE[s]))",
       "            for k, s in occurrences_avant(v):\n                pass")
mutant("check-sans-ecart-apres",
       "            for k, _s in occurrences_apres(v):\n"
       "                ecarts.append((pk_v, c, k, \"espace ordinaire apres le guillemet ouvrant\"))",
       "            for k, _s in occurrences_apres(v):\n                pass")
mutant("check-sans-ecart-nbsp",
       "            for k, avant, apres in nbsp_mal_places(v):\n"
       "                ecarts.append((pk_v, c, k, \"U+00A0 mal place (entre '%s' et '%s')\" % (avant, apres)))",
       "            for k, avant, apres in nbsp_mal_places(v):\n                pass")
mutant("lecture-reference-desactivee",
       "        self._verifier_lecture()",
       "        pass")
mutant("lecture-reference-valeurs",
       "                if brut != rang[j]:\n                    raise Refus(",
       "                if False:\n                    raise Refus(")
mutant("prove-signe-perdu",
       "                if suivant not in SIGNES and precedent != GUILL:",
       "                if False:")
mutant("prove-colonnes-vides",
       "            if args.column and nom not in args.column:",
       "            if False:")
mutant("prove-bom-vide",
       "    if avant.bom != apres.bom:",
       "    if False:")
mutant("prove-total-vide",
       "    if sum(detail.values()) != n_subst:",
       "    if False:")
mutant("prove-longueur-vide",
       "    if i < len(a) or j < len(b):\n        return divergence(",
       "    if False:\n        return divergence(")
mutant("prove-compte-vide",
       "            n_subst += 1",
       "            n_subst += 0")
mutant("lire-source-chemin",
       "    if os.path.exists(source):",
       "    if False:")
mutant("cle-pk-decalee",
       "    return entete[0]\n",
       "    return entete[1]\n")
mutant("en-tete-homonymes-ignore",
       "    if len(set(entete)) != len(entete):",
       "    if False:")
mutant("colonne-nommee-deux-fois-ignore",
       "    if len(set(colonnes)) != len(colonnes):",
       "    if False:")
mutant("colonne-inconnue-ignore",
       "    if inconnues:",
       "    if False:")
mutant("erreur-traitee-comme-ok",
       "        out.append(\"ERREUR : %s: %s\" % (type(e).__name__, e))\n        rc = REFUS",
       "        out.append(\"ERREUR : %s: %s\" % (type(e).__name__, e))\n        rc = OK")
mutant("scan-colonnes-par-defaut",
       '    colonnes = args.column or [c for c in entete if c.endswith("_fr") or c == "Text"]',
       '    colonnes = args.column or [c for c in entete if c.endswith("_fr") or c == "Textx"]')
mutant("marques-avant-vide",
       "    for k, s in occurrences_avant(cellule):\n        marques[k] = s",
       "    for k, s in occurrences_avant(cellule):\n        pass")
mutant("automate-champ-quote-fermant",
       "                champs.append((debut, i))      # i = guillemet fermant (ou fin d'un texte tronque)",
       "                champs.append((debut, i + 1))    # i = guillemet fermant")
mutant("automate-ligne-vide-comptee",
       "            if i > debut_ligne:",
       "            if True:")
mutant("automate-ligne-un-champ-ignoree",
       "            if i > debut_ligne:",
       "            if len(champs) > 1:")
mutant("automate-virgule-finale-ignoree",
       "                    champs.append((n, n))      # le texte s'arrete sur la virgule : un champ vide ferme la rangee",
       "                    pass")
mutant("bom-non-detecte",
       '        self.bom = data[:3] == b"\\xef\\xbb\\xbf"',
       '        self.bom = data[:3] == b"\\xef\\xbb\\xbfZ"')
# Une requete a PLUSIEURS colonnes qui n'en traiterait que les premieres
# laisse la derniere colonne hors controle : le fichier parait conforme.
# Le controle qui tue ces mutants porte un defaut dans la DERNIERE colonne
# d'une requete a deux colonnes (F2).
mutant("scan-derniere-colonne-ignoree",
       "    for c in colonnes:\n"
       "        j = entete.index(c)\n"
       "        cellules = avant = apres = deja = mal = 0",
       "    for c in (colonnes[:-1] if len(colonnes) > 1 else colonnes):\n"
       "        j = entete.index(c)\n"
       "        cellules = avant = apres = deja = mal = 0")
mutant("apply-derniere-colonne-ignoree",
       "    for c in args.column:\n"
       "        j = entete.index(c)\n"
       "        for pk_v, _i, champs in f.donnees(pk):\n"
       "            if j >= len(champs):\n"
       "                continue\n"
       "            d, fin = champs[j]",
       "    for c in (args.column[:-1] if len(args.column) > 1 else args.column):\n"
       "        j = entete.index(c)\n"
       "        for pk_v, _i, champs in f.donnees(pk):\n"
       "            if j >= len(champs):\n"
       "                continue\n"
       "            d, fin = champs[j]")
mutant("check-derniere-colonne-ignoree",
       "    for c in args.column:\n"
       "        j = entete.index(c)\n"
       "        for pk_v, _i, champs in f.donnees(pk):\n"
       "            if j >= len(champs):\n"
       "                continue\n"
       "            v = f.valeur(champs, j)",
       "    for c in (args.column[:-1] if len(args.column) > 1 else args.column):\n"
       "        j = entete.index(c)\n"
       "        for pk_v, _i, champs in f.donnees(pk):\n"
       "            if j >= len(champs):\n"
       "                continue\n"
       "            v = f.valeur(champs, j)")

# Le tri des positions de `apply` etait du code mort (une substitution remplace un
# caractere par un caractere : aucune position ne bouge, l'ordre d'application est
# indifferent) : il a ete retire de l'outil, il n'y a donc pas de mutant a jouer.
# Idem pour le texte converti que calculait `cellule_a_convertir` : `cmd_apply`
# l'ignorait (les substitutions se font a la position mesuree). Le mutant qui
# ecrivait une espace ordinaire a la place de l'insecable etait donc EQUIVALENT :
# il n'a fait rougir aucun controle, et c'est le banc qui l'a montre.

# Les clauses suivantes ne peuvent etre tuees par un mutant simple : leur raison
# est ecrite, et la premiere est mesuree par le temoin de garde.
defense("garde de coherence de apply",
         "un mutant simple ne peut pas la mettre en defaut : les positions de "
         "l'outil sont justes. Le temoin de garde (double mutant) montre qu'elle "
         "transforme une corruption silencieuse en refus nomme.")
defense("comparaison du nombre de champs (lecture de reference)",
         "la comparaison des valeurs refuse deja le meme fichier : la clause ne "
         "change pas le verdict, elle nomme la divergence (nb de champs) plutot "
         "qu'une cellule.")


# ------------------------------------------------------------------------ batterie

def batterie(m, prefixe):
    """Les controles de l'outil, joues sur des fixtures FRAICHES.

    Rend une liste de (libelle, vert, detail). Le MEME code sert a l'outil sain
    et a chaque mutant : un mutant qui ne fait rougir aucun controle est un
    survivant.
    """
    res = []

    def check(libelle, ok, detail=''):
        res.append((libelle, bool(ok), detail))

    def fichier(nom, octets):
        return ecrire("%s-%s" % (prefixe, nom), octets)

    # --- la source de l'outil est en ASCII pur (convention du depot) ----------
    check("source de l'outil : ASCII pur (%d octets)" % len(SRC),
          all(ord(c) < 128 for c in SRC),
          [c for c in SRC if ord(c) >= 128][:10])

    # --- releve --------------------------------------------------------------
    f0 = fichier("f0.csv", octets_f0())
    f0_orig = fichier("f0-orig.csv", octets_f0())

    rc, out, err = cli(m, ["scan", "--file", f0, "--column", "Text"])
    check("scan Text : 3 cellules, 5 avant, 1 apres",
          rc == 0
          and nombre(out, r"cellules=\s*(\d+)") == 3
          and nombre(out, r"avant=\s*(\d+)") == 5
          and nombre(out, r"apres=\s*(\d+)") == 1
          and ":=2" in out and ";=1" in out and "?=1" in out and ">>=1" in out,
          (rc, out[:300], err[:200]))

    rc, out, err = cli(m, ["scan", "--file", f0, "--column", "Text_en"])
    check("scan Text_en : 2 cellules, 2 avant",
          rc == 0 and nombre(out, r"cellules=\s*(\d+)") == 2
          and nombre(out, r"avant=\s*(\d+)") == 2, (rc, out[:300]))

    rc, out, err = cli(m, ["scan", "--file", f0])
    check("scan sans --column : la colonne Text est choisie par defaut",
          rc == 0 and "Text " in out and "Text_en" not in out, (rc, out[:300]))

    # --- cas limite : le texte s'arrete sur une virgule ------------------------
    f_fin = fichier("f0-fin.csv", octets_f0_sans_terminateur())
    rc, out, err = cli(m, ["scan", "--file", f_fin, "--column", "Text"])
    check("un fichier qui s'arrete sur une virgule : lu comme la reference (3 cellules, 5 avant)",
          rc == 0 and nombre(out, r"cellules=\s*(\d+)") == 3
          and nombre(out, r"avant=\s*(\d+)") == 5, (rc, out[:300], err[:200]))

    f_fin_apres = fichier("f0-fin-apres.csv", octets_f0_sans_terminateur())
    rc, out, err = cli(m, ["apply", "--file", f_fin_apres, "--column", "Text"])
    check("un fichier qui s'arrete sur une virgule : apply convertit et relit (6 espaces, dernier octet Virgule)",
          rc == 0 and lire(f_fin_apres).endswith(b",")
          and lire(f_fin_apres).count(NBSP_B) == 6, (rc, out[:300], err[:200]))

    # --- controle : rouge avant la correction ---------------------------------
    rc, out, err = cli(m, ["check", "--file", f0_orig, "--column", "Text"])
    check("check avant : code 1, 6 ecarts nommes (5 avant + 1 apres << )",
          rc == 1 and "6 ecart(s)" in out
          and "espace ordinaire devant le signe" in out
          and "espace ordinaire apres le guillemet ouvrant" in out
          and "  ECART A " in out, (rc, out[:400]))

    rc, out, err = cli(m, ["check", "--file", f0_orig, "--column", "Text_en"])
    check("check avant sur Text_en : code 1, 2 ecarts",
          rc == 1 and "2 ecart(s)" in out, (rc, out[:200]))

    # --- simulation : rien n'est ecrit ---------------------------------------
    avant = lire(f0)
    rc, out, err = cli(m, ["apply", "--file", f0, "--column", "Text", "--dry-run"])
    check("apply --dry-run : code 0, fichier inchange",
          rc == 0 and "DRY-RUN" in out and lire(f0) == avant, (rc, out[:200], err[:200]))

    # --- application ----------------------------------------------------------
    rc, out, err = cli(m, ["apply", "--file", f0, "--column", "Text"])
    apres = lire(f0)
    check("apply : code 0, 6 espaces convertis, fichier relu",
          rc == 0 and "ECRIT ET RELU" in out and "TOTAL : 6 espace(s)" in out,
          (rc, out[:300], err[:200]))
    check("apply : le fichier porte bien U+00A0 (6), BOM et fins de ligne intacts",
          apres.count(NBSP_B) == 6
          and len(apres) == len(avant) + 6
          and apres.startswith(BOM)
          and apres.count(b"\r\n") == avant.count(b"\r\n")
          and apres.count(b"\n") == avant.count(b"\n"),
          (len(apres) - len(avant), apres.count(NBSP_B)))
    rc_en, out_en, _ = cli(m, ["check", "--file", f0, "--column", "Text_en"])
    check("apply : Text_en n'a pas ete touche (2 espaces ordinaires devant un signe)",
          rc_en == 1 and out_en.count("  ECART ") == 2, (rc_en, out_en[:200]))

    rc, out, err = cli(m, ["check", "--file", f0, "--column", "Text"])
    check("check apres : code 0, CONFORME", rc == 0 and "CONFORME" in out, (rc, out[:200]))

    rc, out, err = cli(m, ["apply", "--file", f0, "--column", "Text"])
    check("apply deux fois : rien a ecrire, fichier inchange",
          rc == 0 and "RIEN A ECRIRE" in out and lire(f0) == apres, (rc, out[:200]))

    # --- preuve : l'espace change, aucun mot ne bouge -------------------------
    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", f0, "--column", "Text"])
    check("prove : code 0, 6 substitutions dans 3 cellules (A=2, B=3, D=1)",
          rc == 0
          and "6 substitution(s) U+0020 -> U+00A0 dans 3 cellule(s)" in out
          and re.search(r"^  A\s+Text\s+2 espace", out, re.M)
          and re.search(r"^  B\s+Text\s+3 espace", out, re.M)
          and re.search(r"^  D\s+Text\s+1 espace", out, re.M),
          (rc, out[:500], err[:200]))

    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", f0, "--column", "Text_en"])
    check("prove sur une autre colonne : code 1, hors des colonnes visees",
          rc == 1 and "hors des colonnes visees" in out, (rc, out[:300]))

    # --- la preuve refuse ce qui n'est pas une espace insecable ----------------
    mot = fichier("f0-mot.csv", octets_f0([l.replace("voila", "voil\u00e0") if l.startswith("A,") else l
                                           for l in F0_LIGNES]))
    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", mot, "--column", "Text"])
    check("prove : un mot deplace -> code 1, DIVERGENCE",
          rc == 1 and "DIVERGENCE" in out, (rc, out[:300]))

    # Chaque fixture SUBSTITUE une espace par U+00A0 (meme longueur) : l'alignement
    # la laisse passer, et la couche visee est celle qui doit rougir. Une fixture
    # qui insererait un caractere serait arretee par l'alignement, une couche plus
    # tot : le controle serait rouge sans avoir eprouve ce qu'il nomme.
    mal = fichier("f0-nbsp-mal.csv", octets_f0([l.replace("rien ici", "rien%sici" % NBSP) if l.startswith("C,") else l
                                                for l in F0_LIGNES]))
    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", mal, "--column", "Text"])
    check("prove : une U+00A0 qui ne precede aucun signe double -> code 1",
          rc == 1 and "ne precede aucun signe double" in out, (rc, out[:300]))

    sans_bom = fichier("f0-sans-bom.csv", octets_f0()[3:])
    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", sans_bom, "--column", "Text"])
    check("prove : le BOM a change -> code 1", rc == 1 and "BOM a change" in out, (rc, out[:300]))

    lignes_e = ["pk,Text,Text en"] + F0_LIGNES[1:]
    entete_orig = fichier("f0-entete-orig.csv", octets_f0(lignes_e))
    entete = fichier("f0-entete.csv", octets_f0(["pk,Text,Text%sen" % NBSP] + lignes_e[1:]))
    rc, out, err = cli(m, ["prove", "--before", entete_orig, "--after", entete, "--column", "Text"])
    check("prove : une substitution dans l'en-tete -> code 1",
          rc == 1 and "l'en-tete ou une ligne sans cle a change" in out, (rc, out[:300]))

    plus = fichier("f0-orig-plus.csv", lire(f0_orig) + b"E,texte,x\r\n")
    rc, out, err = cli(m, ["prove", "--before", f0_orig, "--after", plus,
                           "--column", "Text"])
    check("prove : une ligne de plus -> code 1", rc == 1 and "DIVERGENCE" in out, (rc, out[:300]))

    rc, out, err = cli(m, ["check", "--file", mal, "--column", "Text"])
    check("check : une U+00A0 mal place est nommee", rc == 1 and "U+00A0 mal place" in out,
          (rc, out[:300]))

    # --- refus nommes ---------------------------------------------------------
    rc, out, err = cli(m, ["apply", "--file", f0])
    check("apply sans --column : code 2, refus nomme",
          rc == 2 and "REFUS" in out and "exige --column" in out, (rc, out[:200]))

    rc, out, err = cli(m, ["check", "--file", f0])
    check("check sans --column : code 2, refus nomme",
          rc == 2 and "REFUS" in out and "exige --column" in out, (rc, out[:200]))

    rc, out, err = cli(m, ["apply", "--file", f0, "--column", "ColonneAbsente"])
    check("apply sur une colonne absente : code 2, la colonne est nommee",
          rc == 2 and "REFUS" in out and "absente(s) de l'en-tete" in out
          and "ColonneAbsente" in out, (rc, out[:200]))

    rc, out, err = cli(m, ["apply", "--file", f0, "--column", "Text", "--column", "Text"])
    check("apply avec la meme colonne deux fois : code 2, refus nomme",
          rc == 2 and "REFUS" in out and "nommee deux fois" in out, (rc, out[:200]))

    non_utf8 = fichier("non-utf8.csv", BOM + b"pk,Text\r\nA,\xff\xfe\r\n")
    rc, out, err = cli(m, ["scan", "--file", non_utf8, "--column", "Text"])
    check("fichier non UTF-8 : code 2, erreur nommee",
          rc == 2 and "UnicodeDecodeError" in out, (rc, out[:200]))

    residu = fichier("residu.csv", BOM + b'pk,Text,Text_en\r\nA,"abc" ,x\r\n')
    rc, out, err = cli(m, ["scan", "--file", residu, "--column", "Text"])
    check("lecture differente de la reference : code 2, refus nomme",
          rc == 2 and "lecture differente de la reference" in out, (rc, out[:200]))

    homonymes = fichier("homonymes.csv", BOM + b"pk,Text,Text\r\nA,un : mot,deux\r\n")
    rc, out, err = cli(m, ["scan", "--file", homonymes, "--column", "Text"])
    check("en-tete a colonnes homonymes : code 2, refus nomme",
          rc == 2 and "REFUS" in out and "homonymes" in out, (rc, out[:200]))

    # --- requete a deux colonnes ----------------------------------------------
    # Le defaut de F1 est dans la PREMIERE colonne, celui de F2 dans la
    # DERNIERE. Une requete a deux colonnes qui n'en traiterait qu'une se voit
    # ici (F2), et les deux ordres de colonnes doivent donner le meme compte.
    f1 = fichier("f1.csv", octets_lignes(F1_LIGNES))
    rc, out, err = cli(m, ["check", "--file", f1, "--column", "Text", "--column", "Text2"])
    check("check sur deux colonnes : le defaut de la premiere colonne est nomme (1 ecart)",
          rc == 1 and "1 ecart(s)" in out and out.count("  ECART ") == 1
          and out.count(" / Text / ") == 1 and out.count(" / Text2 / ") == 0,
          (rc, out[:300], err[:200]))

    f2 = fichier("f2.csv", octets_lignes(F2_LIGNES))
    rc, out, err = cli(m, ["check", "--file", f2, "--column", "Text", "--column", "Text2"])
    check("check sur deux colonnes : le defaut de la derniere colonne est nomme (4 ecarts, tous Text2)",
          rc == 1 and "4 ecart(s)" in out and out.count("  ECART ") == 4
          and out.count(" / Text2 / ") == 4 and out.count(" / Text / ") == 0,
          (rc, out[:400], err[:200]))

    rc, out, err = cli(m, ["check", "--file", f2, "--column", "Text2", "--column", "Text"])
    check("check sur deux colonnes : l'ordre des colonnes ne change pas le compte",
          rc == 1 and "4 ecart(s)" in out and out.count("  ECART ") == 4
          and out.count(" / Text2 / ") == 4, (rc, out[:400]))

    rc, out, err = cli(m, ["check", "--file", f2, "--column", "Text"])
    check("check sur deux colonnes : la premiere colonne seule est conforme",
          rc == 0 and "CONFORME" in out, (rc, out[:200]))

    # --- apply sur deux colonnes ----------------------------------------------
    f1a = fichier("f1a.csv", octets_lignes(F1_LIGNES))
    rc, out, err = cli(m, ["apply", "--file", f1a, "--column", "Text", "--column", "Text2"])
    check("apply sur deux colonnes : le defaut de la premiere colonne est converti (1 espace)",
          rc == 0 and "TOTAL : 1 espace(s) converti(s)" in out and "ECRIT ET RELU" in out
          and lire(f1a).count(NBSP_B) == 1, (rc, out[:300], err[:200]))

    f2a = fichier("f2a.csv", octets_lignes(F2_LIGNES))
    rc, out, err = cli(m, ["apply", "--file", f2a, "--column", "Text", "--column", "Text2"])
    check("apply sur deux colonnes : le defaut de la derniere colonne est converti (4 espaces)",
          rc == 0 and "TOTAL : 4 espace(s) converti(s)" in out and "ECRIT ET RELU" in out
          and lire(f2a).count(NBSP_B) == 4, (rc, out[:300], err[:200]))
    rc2, out2, _ = cli(m, ["check", "--file", f2a, "--column", "Text", "--column", "Text2"])
    check("apply sur deux colonnes : le fichier relu est conforme",
          rc2 == 0 and "CONFORME" in out2, (rc2, out2[:200]))

    # --- scan sur deux colonnes -----------------------------------------------
    rc, out, err = cli(m, ["scan", "--file", f2, "--column", "Text", "--column", "Text2"])
    lignes_text2 = [l for l in out.splitlines() if l.startswith("  Text2 ")]
    check("scan sur deux colonnes : une ligne par colonne, TOTAL 4",
          rc == 0 and nombre(out, r"TOTAL a convertir : (\d+)") == 4
          and out.count("  Text ") == 1 and out.count("  Text2 ") == 1,
          (rc, out[:400], err[:200]))
    check("scan sur deux colonnes : la derniere colonne est relevee (avant=3, apres=1)",
          len(lignes_text2) == 1
          and re.search(r"avant=\s*3\b", lignes_text2[0])
          and re.search(r"apres=\s*1\b", lignes_text2[0]),
          lignes_text2)

    # --- les CSV reels du checkout (lecture seule) ----------------------------
    # Le temoin portable ne depend pas de l'historique git : en CI, HEAD est le
    # commit teste, la forme ref:chemin y aligne donc deux fichiers identiques
    # (0 substitution) ; la non-vacuite vient du temoin.
    # Chaque CSV reel declare ses colonnes francaises : une seule pour les Regles
    # (Text), quatre pour les Vertus (title_fr, description_fr, remark_fr et
    # AIF_criticalQuestion : cette derniere ne porte pas le suffixe _fr, mais elle
    # est bien de la prose francaise, P24-159), neuf pour les Sophismes
    # (COLONNES_SOPHISMES, P24-150).
    for cle_reel, libelle_reel, chemin_reel, colonnes_reel in (
            ("deck", "deck", DECK, ["Text"]),
            ("pp", "P&P", PP, ["Text"]),
            ("vertus", "Vertus", VERTUS, ["title_fr", "description_fr", "remark_fr", "AIF_criticalQuestion"]),
            ("sophismes", "Sophismes", SOPHISMES, COLONNES_SOPHISMES)):
        col_args = [a for c in colonnes_reel for a in ("--column", c)]
        present = os.path.isfile(chemin_reel)
        rc, out, err = cli(m, ["check", "--file", chemin_reel] + col_args)
        check("check sur le CSV reel (%s) : code 0, CONFORME" % libelle_reel,
              present and rc == 0 and "CONFORME" in out, (present, rc, out[:200]))

        rel = os.path.relpath(chemin_reel, RACINE).replace(os.sep, "/")
        rc, out, err = cli(m, ["prove", "--before", "HEAD:" + rel, "--after", chemin_reel,
                               "--repo", RACINE] + col_args)
        check("prove sur le CSV reel (%s, forme ref:chemin lue par git show) : code 0" % libelle_reel,
              present and rc == 0, (present, rc, out[:200], err[:200]))

        donnees = lire(chemin_reel) if present else b""
        nb = donnees.count(NBSP_B)
        sans = fichier("reel-%s-sans.csv" % cle_reel, donnees.replace(NBSP_B, b" "))
        rc, out, err = cli(m, ["prove", "--before", sans, "--after", chemin_reel] + col_args)
        check("prove sur le CSV reel (%s, temoin sans U+00A0) : code 0, %d substitution(s)"
              % (libelle_reel, nb),
              present and nb >= 1 and rc == 0
              and nombre(out, r"(\d+) substitution\(s\) U\+0020 -> U\+00A0") == nb,
              (present, rc, out[:300], err[:200]))

        rc, out, err = cli(m, ["check", "--file", sans] + col_args)
        check("CSV reel (%s) : sans U+00A0, le controle nomme les espaces ordinaires" % libelle_reel,
              present and nb >= 1 and rc == 1 and "espace ordinaire devant le signe" in out,
              (rc, out[:300]))

        # Le nombre EXACT d'ecarts, mesure par un recomptage independant
        # (le lecteur `csv` de la bibliotheque standard, colonne par colonne),
        # puis compare a la sortie de l'outil. Une requete a plusieurs colonnes
        # qui n'en traiterait qu'une s'y voit : le compte tombe.
        attendu, total_attendu = comptes_sur_copie_sans(chemin_reel, colonnes_reel) if present else ({c: 0 for c in colonnes_reel}, 0)
        rc, out, err = cli(m, ["check", "--file", sans] + col_args)
        check("CSV reel (%s) : sans U+00A0, %d ecart(s) nommes (compte mesure par colonne)"
              % (libelle_reel, total_attendu),
              present and rc == 1 and total_attendu >= 1
              and nombre(out, r"(\d+) ecart\(s\)") == total_attendu,
              (rc, out[:300], attendu, total_attendu))

        # Un temoin PAR COLONNE : mesure a part, un compte par colonne ne peut
        # pas etre tronque par la limite d'affichage des 200 lignes.
        for c in colonnes_reel:
            rc_c, out_c, _ = cli(m, ["check", "--file", sans, "--column", c])
            check("CSV reel (%s) : temoin par colonne %s, %d ecart(s)"
                  % (libelle_reel, c, attendu[c]),
                  present and rc_c == 1 and nombre(out_c, r"(\d+) ecart\(s\)") == attendu[c],
                  (rc_c, out_c[:200], attendu[c]))

        # L'en-tete est conserve octet pour octet. Un nom de colonne qui porte
        # une espace ("exemple politique") disparaitrait sinon de la copie, et
        # l'outil refuserait (code 2, colonne absente) au lieu de nommer le
        # defaut : le temoin aurait mesure le refus, pas la detection.
        fin_entete = donnees.index(b"\n") + 1 if donnees else 0
        avec = fichier("reel-%s-tout.csv" % cle_reel,
                       donnees[:fin_entete] + donnees[fin_entete:].replace(b" ", NBSP_B))
        rc, out, err = cli(m, ["check", "--file", avec] + col_args)
        check("CSV reel (%s) : une U+00A0 entre deux mots est nommee mal placee" % libelle_reel,
              present and rc == 1 and "U+00A0 mal place" in out, (rc, out[:300]))

    return res


def temoin_de_garde():
    """La garde de coherence de apply : un double mutant montre qu'elle vit.

    L'index de l'espace qui suit un guillemet ouvrant derive d'un caractere :
    SEUL, le defaut est refuse et nomme (c'est la garde) ; AVEC la garde
    coupee, il remplace le guillemet par une espace insecable, en silence.
    """
    aiguille, remplacement, _n = MUT["occurrences-apres-index"]
    seul = instrument(SRC.replace(aiguille, remplacement))
    cible = ecrire("temoin-seul.csv", octets_f0())
    rc_seul, out_seul, _ = cli(seul, ["apply", "--file", cible, "--column", "Text"])
    refuse = rc_seul == 2 and "l'espace attendu a disparu" in out_seul and lire(cible) == octets_f0()

    garde = ("        if nouveau[pos] != ESPACE:\n"
             "            raise Refus(\"position %d : l'espace attendu a disparu (calcul incoherent)\" % pos)",
             "        if False:\n            pass")
    double = SRC.replace(aiguille, remplacement).replace(garde[0], garde[1])
    assert double != SRC.replace(aiguille, remplacement), "la garde n'a pas ete trouvee"
    cible2 = ecrire("temoin-double.csv", octets_f0())
    rc_double, out_double, _ = cli(instrument(double), ["apply", "--file", cible2, "--column", "Text"])
    contenu = lire(cible2)
    corrompu = rc_double == 0 and "\u00ab".encode("utf-8") not in contenu
    return ("temoin de garde : l'index fautif seul est refuse et nomme ; la garde coupee, "
            "il remplace le guillemet en silence", refuse and corrompu,
            (rc_seul, out_seul[:160], rc_double, out_double[:160]))


# ------------------------------------------------------------------------ main

def main():
    sain = instrument(SRC)
    checks = batterie(sain, "sain")
    sain_res = list(checks)
    libelle, ok, detail = temoin_de_garde()
    checks.append((libelle, ok, detail))

    survivants = []
    for nom in sorted(MUT):
        aiguille, remplacement, _n = MUT[nom]
        src = SRC.replace(aiguille, remplacement)
        if src == SRC:
            survivants.append("%s : la mutation n'a rien change" % nom)
            continue
        m = instrument(src)
        try:
            res = batterie(m, "mut-" + nom)
        except Exception as exc:  # noqa: BLE001 - un plantage sous mutation est nomme, jamais un bilan absent
            checks.append(("mutant %s : rouge (la batterie plante : %s)"
                           % (nom, type(exc).__name__), True, str(exc)[:160]))
            continue
        assert len(res) == len(sain_res), "la batterie n'a pas le meme nombre de controles"
        # Un rouge ne tue un mutant que si le meme controle (meme position) est
        # VERT sur l'outil sain : un controle deja rouge chez le sain ne
        # distingue pas le mutant du sain.
        rouges = [(l, d) for k, (l, v, d) in enumerate(res) if not v and sain_res[k][1]]
        if not rouges:
            survivants.append("%s : SURVIVANT (%d controle(s) rouge(s), aucun vert chez le sain)"
                              % (nom, len([1 for l, v, _d in res if not v])))
        # Le libelle du premier controle qui tue est imprime : un rouge est nomme,
        # jamais un plantage muet.
        checks.append(("mutant %s : rouge (%s)" % (nom, rouges[0][0]) if rouges
                       else "mutant %s : rouge" % nom, bool(rouges), rouges[0] if rouges else ""))

    failed = [(l, d) for l, ok, d in checks if not ok]
    for label, ok, detail in checks:
        print("%s %s%s" % ("[OK]  " if ok else "[ROUGE]", label,
                           "" if ok else "  --  %s" % (detail,)))
    print("")
    print("BANC: %s (%d controles, %d rouges, %d mutants joues, %d survivants)"
          % ("PASS" if not failed else "FAIL", len(checks), len(failed), len(MUT), len(survivants)))
    for s in survivants:
        print("  SURVIVANT : %s" % s)
    if DEFENSE:
        print("GARDES DE DEFENSE (aucun mutant simple ne les tue) : %d" % len(DEFENSE))
        for nom, raison in sorted(DEFENSE.items()):
            print("  %s : %s" % (nom, raison))
    for chemin in CLEAN:
        try:
            os.remove(chemin)
        except OSError:
            pass
    try:
        os.rmdir(TMP)
    except OSError:
        pass
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
