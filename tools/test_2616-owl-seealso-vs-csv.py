#!/usr/bin/env python3
"""Banc hors ligne de tools/2616-owl-seealso-vs-csv.py (#2616, P24-140).

Bibliotheque standard seule, hors ligne, aucun artefact. Les cas sont des fixtures
synthetiques ecrites dans un dossier temporaire ; le temoin reel lit les artefacts
commites du checkout (lecture seule, jamais ecrits).

CHAQUE MUTANT SUBIT LA MEME BATTERIE que l'outil sain : un mutant qui ne fait
rougir aucun controle est un SURVIVANT, et le banc echoue. Un rouge ne tue un
mutant que si le MEME controle est VERT sur l'outil sain : un controle deja rouge
chez le sain ne distingue pas le mutant du sain.

    python -I tools/test_2616-owl-seealso-vs-csv.py
"""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import types

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2616-owl-seealso-vs-csv.py")
RACINE = os.path.dirname(ICI)
REEL_ONTO = os.path.join(RACINE, "docs", "ontology")
REEL_CSV = os.path.join(RACINE, "Cards", "Fallacies")
REEL_REGISTRE = os.path.join(RACINE, "Generation", "Converters", "Argumentum.AssetConverter",
                             "Ontology", "OwlIriRegistry.cs")

with open(OUTIL, encoding="utf-8") as fh:
    SRC = fh.read()

IRI_F = "https://www.argumentum.games/argumentum_fallacies.owl#"
IRI_V = "https://www.argumentum.games/argumentum_virtues.owl#"

CSV_F = """PK,title_en,link_fr,link_en,crossLink_Denounces
0,Alpha,https://fr.example.org/alpha,https://en.example.org/alpha,1
1,Beta,https://fr.example.org/beta,,0
2,Gamma,,https://en.example.org/gamma,0
3,Delta,https://fr.example.org/delta,https://en.example.org/delta,0
4,Epsilon,,,
"""

CSV_V = """pk,title_en,link_fr,link_en
0,Courage,https://fr.example.org/courage,https://en.example.org/courage
1,Prudence,https://fr.example.org/prudence,
"""

REGISTRE = """    internal static class OwlIriRegistry
    {
        internal static readonly IReadOnlyDictionary<string, string> Fallacies = new Dictionary<string, string>
        {
            ["0"] = "alpha",
            ["1"] = "beta",
            ["2"] = "gamma",
            ["3"] = "delta",
            ["4"] = "epsilon",
            ["5"] = "zeta",
        };

        internal static readonly IReadOnlyDictionary<string, string> Virtues = new Dictionary<string, string>
        {
            ["0"] = "courage",
            ["1"] = "prudence",
        };
    }
"""

# Les assertions de la fixture saine : (fragment, langue, adresse).
ASSERTIONS_F = [("alpha", "fr", "https://fr.example.org/alpha"),
                 ("alpha", "en", "https://en.example.org/alpha"),
                 ("beta", "fr", "https://fr.example.org/beta"),
                 ("gamma", "en", "https://en.example.org/gamma"),
                 ("delta", "fr", "https://fr.example.org/delta"),
                 ("delta", "en", "https://en.example.org/delta")]
ASSERTIONS_V = [("courage", "fr", "https://fr.example.org/courage"),
                 ("courage", "en", "https://en.example.org/courage"),
                 ("prudence", "fr", "https://fr.example.org/prudence")]


def texte_owl(iri, assertions, declarations=(), ontology=True, autres=()):
    """Un OWL de la forme que le generateur ecrit : la racine porte l'ontologieIRI, chaque
    assertion porte le sujet (IRI) et la valeur (Literal avec sa langue). `autres` sont des
    annotations qui ne sont pas des adresses (skos:definition)."""
    lignes = ['<?xml version="1.0" encoding="utf-8"?>']
    racine = ('<Ontology xmlns:owl="http://www.w3.org/2002/07/owl#" '
              'xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#" '
              'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"')
    if ontology:
        racine += ' ontologyIRI="%s"' % iri
    lignes.append(racine + ">")
    for fragment in declarations:
        lignes.append("  <Declaration>")
        lignes.append('    <Class IRI="%s%s" />' % (iri, fragment))
        lignes.append("  </Declaration>")
    for fragment, langue, texte in autres:
        lignes.append("  <AnnotationAssertion>")
        lignes.append('    <AnnotationProperty IRI="http://www.w3.org/2004/02/skos/core#definition" />')
        lignes.append('    <IRI>%s%s</IRI>' % (iri, fragment))
        lignes.append('    <Literal xml:lang="%s">%s</Literal>' % (langue, texte))
        lignes.append("  </AnnotationAssertion>")
    for fragment, langue, texte in assertions:
        lignes.append("  <AnnotationAssertion>")
        lignes.append('    <AnnotationProperty IRI="http://www.w3.org/2000/01/rdf-schema#seeAlso" />')
        lignes.append("    <IRI>%s%s</IRI>" % (iri, fragment))
        lignes.append('    <Literal xml:lang="%s">%s</Literal>' % (langue, texte))
        lignes.append("  </AnnotationAssertion>")
    lignes.append("</Ontology>")
    return "\n".join(lignes) + "\n"


TMP = tempfile.mkdtemp(prefix="p24-140-")
CLEAN = []


def fixture(prefixe, **remplacements):
    """Un dossier de fixture : csv/, onto/, OwlIriRegistry.cs. Les remplacements portent le
    chemin relatif du fichier a remplacer."""
    base = {
        "csv/Argumentum Fallacies - Taxonomy.csv": CSV_F,
        "csv/Argumentum Virtues - Taxonomy.csv": CSV_V,
        "OwlIriRegistry.cs": REGISTRE,
        "onto/argumentum.owl": texte_owl(IRI_F, ASSERTIONS_F, declarations=("alpha", "beta"),
                                        autres=[("alpha", "fr", "Définition d'alpha")]),
        "onto/argumentum_virtues.owl": texte_owl(IRI_V, ASSERTIONS_V),
    }
    base.update(remplacements)
    dossier = os.path.join(TMP, prefixe)
    os.makedirs(dossier)
    for relatif, contenu in base.items():
        chemin = os.path.join(dossier, relatif.replace("/", os.sep))
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        if isinstance(contenu, bytes):
            with open(chemin, "wb") as fh:
                fh.write(contenu)
        else:
            with open(chemin, "w", encoding="utf-8", newline="") as fh:
                fh.write(contenu)
    CLEAN.append(dossier)
    return dossier


# ------------------------------------------------------------------------ outillage

def instrument(src):
    """Le fichier de l'outil, execute dans son propre module (le mutant n'est jamais ecrit
    sur le disque)."""
    m = types.ModuleType("p24_140_owl")
    m.__file__ = OUTIL
    exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


def cli(m, argv):
    """Le code de sortie, la sortie, l'erreur : le code est lu AVANT la sortie."""
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = m.main(list(argv))
    except SystemExit as exc:
        rc = exc.code
    return rc, out.getvalue(), err.getvalue()


def arguments(dossier, avant=None):
    argv = ["--onto", os.path.join(dossier, "onto"),
            "--csv", os.path.join(dossier, "csv"),
            "--registry", os.path.join(dossier, "OwlIriRegistry.cs")]
    if avant:
        argv += ["--before", os.path.join(dossier, avant)]
    return argv


# ------------------------------------------------------------------------ mutants
# Une aiguille par comportement : le mutant coupe une ligne, le controle qui la regarde
# doit rougir.

MUT = {}


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


mutant("par-noeud-desactive",
       "        if servi != attendu:", "        if False:")
mutant("par-noeud-attendu-vide",
       "        for pk in pks:\n            ligne = par_pk.get(pk)\n            if ligne is not None:\n"
       "                attendu.update(cellules(ligne))",
       "        for pk in []:\n            ligne = par_pk.get(pk)\n            if ligne is not None:\n"
       "                attendu.update(cellules(ligne))")
mutant("hors-table-ignore",
       "    hors_table = sorted(sujet for sujet in par_noeud if sujet not in connus)",
       "    hors_table = []")
mutant("iri-sans-fragment",
       "        servi = par_noeud.get(iri + fragment, Counter())",
       "        servi = par_noeud.get(fragment, Counter())")
mutant("epinglage-ignore",
       "    for pk, fragment in epinglages.items():\n        groupes[fragment].append(pk)",
       "    for pk, fragment in []:\n        groupes[fragment].append(pk)")
mutant("sans-epinglage-accepte",
       "    charges = [pk for pk in sans_epinglage if cellules(par_pk[pk])]",
       "    charges = []")
mutant("sans-epinglage-refuse-tout",
       "    charges = [pk for pk in sans_epinglage if cellules(par_pk[pk])]",
       "    charges = list(sans_epinglage)")
mutant("en-tete-repetee-ignoree",
       "                if fois > 1:", "                if False:")
mutant("en-tete-repetee-sans-nom",
       'raise Instrument("%s : l\'en-tête répète la colonne %r (positions %s) : la première "\n'
       '                                     "serait hors mesure" % (nom, colonne, positions))',
       'raise Instrument("%s : l\'en-tête répète une colonne (positions %s) : la première "\n'
       '                                     "serait hors mesure" % (nom, positions))')
mutant("blanc-en-bord-ignore",
       "                if colonne != colonne.strip():", "                if False:")
mutant("blanc-en-bord-rogne",
       "            for position, colonne in enumerate(entete, 1):\n"
       "                if colonne != colonne.strip():\n"
       "                    raise Instrument(\"%s : en-tête, colonne %d : %r porte un blanc en bord\"\n"
       "                                     % (nom, position, colonne))",
       "            for position, colonne in enumerate(entete, 1):\n"
       "                if colonne != colonne.strip():\n"
       "                    entete[position - 1] = colonne.strip()")
mutant("ligne-courte-ignoree",
       '                if len(valeurs) != len(entete):\n'
       '                    raise Instrument("%s : ligne %d : %d champ(s) pour %d colonne(s)"\n'
       '                                     % (nom, numero, len(valeurs), len(entete)))',
       '                if len(valeurs) != len(entete):\n'
       '                    lignes.append(dict(zip(entete, valeurs + [""] * (len(entete) - len(valeurs)))))\n'
       '                    continue')
mutant("pk-casse-exacte",
       '    trouvees = [c for c in entete if c.lower() == "pk"]',
       '    trouvees = [c for c in entete if c == "pk"]')
mutant("adresse-vide-comptee",
       '    return Counter((langue, ligne["link_" + langue]) for langue in LANGS if ligne["link_" + langue].strip())',
       '    return Counter((langue, ligne["link_" + langue]) for langue in LANGS)')
mutant("statut-ecart-ignore",
       "        if manquante or en_trop or blancs:\n            statut = 1",
       "        if False:\n            statut = 1")
mutant("statut-noeud-ignore",
       "        if problemes:\n            statut = 1", "        if False:\n            statut = 1")
mutant("registre-dictionnaire-faux",
       '    marqueur = "IReadOnlyDictionary<string, string> %s = new Dictionary<string, string>" % corpus',
       '    marqueur = "IReadOnlyDictionary<string, string> %s = new Dictionary<string, string>" % "Fallacies"')
mutant("before-identique-toujours",
       "            identique = declare == avant[2] and autres == avant[1]",
       "            identique = True")
mutant("before-different-toujours",
       "            identique = declare == avant[2] and autres == avant[1]",
       "            identique = False")
mutant("before-declarations-ignorees",
       "            identique = declare == avant[2] and autres == avant[1]",
       "            identique = autres == avant[1]")
mutant("before-annotations-ignorees",
       "            identique = declare == avant[2] and autres == avant[1]",
       "            identique = declare == avant[2]")
mutant("ontologyiri-refus-ignore",
       '    if iri is None:\n        raise Instrument("%s : aucune ontologyIRI sur la racine : l\'IRI d\'un nœud ne peut pas être "\n'
       '                         "formée" % nom_csv)',
       '    if iri is None:\n        iri = "https://exemple.invalid/#"')
mutant("deplace-non-nomme",
       '    for (langue, texte) in sorted(set(manquante) & set(en_trop)):',
       "    for (langue, texte) in []:")
mutant("doublon-pk-non-vu",
       "    doublons = sorted((pk for pk, fois in repetes.items() if fois > 1), key=tri_pk)",
       "    doublons = []")


# ------------------------------------------------------------------------ batterie

def batterie(m, prefixe):
    """Les controles de l'outil, joues sur des fixtures FRAICHES.

    Rend une liste de (libelle, vert, detail). Le MEME code sert a l'outil sain et a
    chaque mutant : un mutant qui ne fait rougir aucun controle est un survivant.
    """
    res = []

    def check(libelle, ok, detail=""):
        res.append((libelle, bool(ok), detail))

    def jouer(dossier, avant=None):
        return cli(m, arguments(dossier, avant))

    # --- le temoin sain --------------------------------------------------------
    sain = fixture(prefixe + "-sain")
    rc, out, err = jouer(sain)
    check("les deux ontologies sont conformes (code 0)",
          rc == 0 and out.count("0 écart(s)") == 2
          and out.count("0 adresse(s) sur une IRI hors table") == 2
          and "0 manquante(s), 0 en trop, 0 avec un blanc" in out,
          (rc, out[:400], err[:200]))
    check("le decompte global est annonce (6 adresses Sophismes, 3 Vertus)",
          "argumentum.owl : 6 adresses, 6 cellules CSV" in out
          and "argumentum_virtues.owl : 3 adresses, 3 cellules CSV" in out, out[:300])
    check("le pont epingle est lu : 6 fragments, 0 sans epinglage, 1 epinglage sans ligne",
          "par nœud : 6 fragments (aucun fragment partagé par plusieurs pk), 5 lignes, 0 écart(s)" in out
          and "sans épinglage : 0 ligne(s) ; épinglage sans ligne : 1" in out, out[:400])
    check("la colonne pk est lue quelle que soit sa casse (PK et pk)",
          rc == 0 and "par nœud : 2 fragments" in out, out[:300])

    # --- l'echange de deux adresses entre deux noeuds (le cas de l'ordre) -------
    echange = texte_owl(IRI_F, [("alpha", "fr", "https://fr.example.org/beta"),
                                ("alpha", "en", "https://en.example.org/alpha"),
                                ("beta", "fr", "https://fr.example.org/alpha"),
                                ("gamma", "en", "https://en.example.org/gamma"),
                                ("delta", "fr", "https://fr.example.org/delta"),
                                ("delta", "en", "https://en.example.org/delta")])
    rc, out, err = jouer(fixture(prefixe + "-echange", **{"onto/argumentum.owl": echange}))
    check("l'echange de deux adresses entre deux noeuds : code 1, les deux noeuds sont nommes",
          rc == 1
          and "0 manquante(s), 0 en trop" in out
          and "ECART  alpha (pk 0)" in out and "ECART  beta (pk 1)" in out
          and "MANQUE fr 'https://fr.example.org/alpha'" in out
          and "EN TROP fr 'https://fr.example.org/beta'" in out
          and "DEPLACE  fr 'https://fr.example.org/alpha'" in out,
          (rc, out[:700], err[:200]))

    # --- une adresse deplacee vers un autre noeud --------------------------------
    deplace = texte_owl(IRI_F, [("alpha", "en", "https://en.example.org/alpha"),
                                ("beta", "fr", "https://fr.example.org/beta"),
                                ("gamma", "en", "https://en.example.org/gamma"),
                                ("delta", "fr", "https://fr.example.org/delta"),
                                ("delta", "en", "https://en.example.org/delta"),
                                ("delta", "fr", "https://fr.example.org/alpha")])
    rc, out, err = jouer(fixture(prefixe + "-deplace", **{"onto/argumentum.owl": deplace}))
    check("une adresse deplacee vers un autre noeud : code 1, les deux noeuds sont nommes",
          rc == 1 and "ECART  alpha (pk 0)" in out and "ECART  delta (pk 3)" in out
          and "DEPLACE  fr 'https://fr.example.org/alpha'" in out, (rc, out[:700], err[:200]))

    # --- une adresse servie hors table ------------------------------------------
    hors = texte_owl(IRI_F, [("alpha", "en", "https://en.example.org/alpha"),
                             ("orphelin", "fr", "https://fr.example.org/alpha"),
                             ("beta", "fr", "https://fr.example.org/beta"),
                             ("gamma", "en", "https://en.example.org/gamma"),
                             ("delta", "fr", "https://fr.example.org/delta"),
                             ("delta", "en", "https://en.example.org/delta")])
    rc, out, err = jouer(fixture(prefixe + "-hors", **{"onto/argumentum.owl": hors}))
    check("une adresse servie sur une IRI hors table : code 1, l'IRI est nommee",
          rc == 1 and "HORS TABLE  %sorphelin" % IRI_F in out
          and "1 adresse(s) sur une IRI hors table" in out, (rc, out[:700], err[:200]))

    # --- une cellule CSV ajoutee sans regeneration -----------------------------
    csv_ajout = CSV_F.replace("4,Epsilon,,,", "4,Epsilon,https://fr.example.org/epsilon,,")
    rc, out, err = jouer(fixture(prefixe + "-cellule", **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_ajout}))
    check("une cellule CSV ajoutee sans regeneration : code 1, manque nomme et noeud nomme",
          rc == 1 and "MANQUE fr 'https://fr.example.org/epsilon'" in out
          and "ECART  epsilon (pk 4)" in out, (rc, out[:700], err[:200]))

    # --- une adresse en trop -----------------------------------------------------
    en_trop = texte_owl(IRI_F, ASSERTIONS_F + [("alpha", "fr", "https://fr.example.org/inventee")])
    rc, out, err = jouer(fixture(prefixe + "-entrop", **{"onto/argumentum.owl": en_trop}))
    check("une adresse en trop : code 1, le noeud qui la porte est nomme",
          rc == 1 and "EN TROP fr 'https://fr.example.org/inventee'" in out
          and "ECART  alpha (pk 0)" in out, (rc, out[:700], err[:200]))

    # --- une adresse qui porte un blanc -----------------------------------------
    blanc = texte_owl(IRI_F, [("alpha", "fr", "https://fr.example.org/alpha "),
                              ("alpha", "en", "https://en.example.org/alpha"),
                              ("beta", "fr", "https://fr.example.org/beta"),
                              ("gamma", "en", "https://en.example.org/gamma"),
                              ("delta", "fr", "https://fr.example.org/delta"),
                              ("delta", "en", "https://en.example.org/delta")])
    rc, out, err = jouer(fixture(prefixe + "-blanc", **{"onto/argumentum.owl": blanc}))
    check("une adresse qui porte un blanc : code 1, le compte des blancs est annonce",
          rc == 1 and "1 avec un blanc" in out, (rc, out[:500], err[:200]))

    # --- un blanc des deux cotes : seul le compte global le voit -------------------
    # La cellule et l'adresse servie portent le meme blanc : egales par noeud, l'adresse
    # n'en reste pas moins mal formee, et c'est le compte global qui le dit.
    csv_blanc = CSV_F.replace("https://fr.example.org/alpha", "https://fr.example.org/alpha ")
    rc, out, err = jouer(fixture(prefixe + "-blanc-deux-cotes",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_blanc,
                                     "onto/argumentum.owl": blanc}))
    check("un blanc des deux cotes (cellule et adresse servie) : code 1 par le compte des blancs, "
          "0 ecart par noeud",
          rc == 1 and "0 manquante(s), 0 en trop, 1 avec un blanc" in out
          and "ECART" not in out, (rc, out[:500], err[:200]))

    # --- le fragment partage par deux pk : le partage legitime est un zero ------
    registre_partage = REGISTRE.replace('            ["5"] = "zeta",', '            ["5"] = "zeta",\n            ["6"] = "alpha",')
    csv_partage = CSV_F + "6,Alpha bis,https://fr.example.org/partage,,0\n"
    partage = texte_owl(IRI_F, ASSERTIONS_F + [("alpha", "fr", "https://fr.example.org/partage")])
    rc, out, err = jouer(fixture(prefixe + "-partage",
                                  **{"OwlIriRegistry.cs": registre_partage,
                                     "csv/Argumentum Fallacies - Taxonomy.csv": csv_partage,
                                     "onto/argumentum.owl": partage}))
    check("un fragment porte par deux pk, l'union servie : code 0 (le partage legitime est un zero)",
          rc == 0 and "par nœud : 6 fragments (1 portés par 2 pk), 6 lignes, 0 écart(s)" in out,
          (rc, out[:500], err[:200]))
    rc, out, err = jouer(fixture(prefixe + "-partage-absent",
                                  **{"OwlIriRegistry.cs": registre_partage,
                                     "csv/Argumentum Fallacies - Taxonomy.csv": csv_partage}))
    check("un fragment porte par deux pk, une cellule non servie : code 1, le noeud est nomme",
          rc == 1 and "ECART  alpha (pk 0, 6)" in out
          and "MANQUE fr 'https://fr.example.org/partage'" in out, (rc, out[:700], err[:200]))

    # --- une ligne sans epinglage ------------------------------------------------
    csv_sans = CSV_F + "6,Non epingle,https://fr.example.org/non-epingle,,0\n"
    rc, out, err = jouer(fixture(prefixe + "-sans-epingle",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_sans}))
    check("une ligne sans epinglage qui porte une adresse : code 2, refus nomme",
          rc == 2 and "INSTRUMENT" in out and "sans épinglage" in out and "pk 6" in out,
          (rc, out[:400], err[:200]))
    csv_sans_vide = CSV_F + "6,Non epingle,,,0\n"
    rc, out, err = jouer(fixture(prefixe + "-sans-epingle-vide",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_sans_vide}))
    check("une ligne sans epinglage qui ne porte aucune adresse : code 0, le compte est annonce",
          rc == 0 and "sans épinglage : 1 ligne(s)" in out, (rc, out[:400], err[:200]))

    # --- deux lignes pour le meme pk --------------------------------------------
    csv_doublon = CSV_F + "3,Delta bis,,,\n"
    rc, out, err = jouer(fixture(prefixe + "-doublon-pk",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_doublon}))
    check("deux lignes pour le meme pk : code 2, le refus nomme le pk et le nombre",
          rc == 2 and "INSTRUMENT" in out and "2 ligne(s) pour le pk 3" in out,
          (rc, out[:400], err[:200]))

    # --- l'en-tete : une colonne repetee ----------------------------------------
    csv_repete = CSV_F.replace("PK,title_en,link_fr,link_en,crossLink_Denounces",
                               "PK,title_en,link_fr,link_en,link_en")
    rc, out, err = jouer(fixture(prefixe + "-entete-repete",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_repete}))
    check("un en-tete qui repete une colonne : code 2, la colonne est nommee",
          rc == 2 and "INSTRUMENT" in out and "répète la colonne 'link_en'" in out,
          (rc, out[:400], err[:200]))
    csv_repete_cross = CSV_F.replace("PK,title_en,link_fr,link_en,crossLink_Denounces",
                                     "PK,title_en,link_fr,link_en,crossLink_Denounces,crossLink_Denounces")
    rc, out, err = jouer(fixture(prefixe + "-entete-cross",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_repete_cross}))
    check("un en-tete qui repete une colonne crossLink_* : code 2, la colonne est nommee",
          rc == 2 and "répète la colonne 'crossLink_Denounces'" in out, (rc, out[:400], err[:200]))

    # --- l'en-tete : un blanc en bord -------------------------------------------
    csv_espace = CSV_F.replace("PK,title_en,link_fr,link_en,crossLink_Denounces",
                               "PK,title_en, link_fr,link_en,crossLink_Denounces")
    rc, out, err = jouer(fixture(prefixe + "-entete-espace",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_espace}))
    check("un en-tete qui commence par une espace : code 2, la cellule est nommee",
          rc == 2 and "porte un blanc en bord" in out and "' link_fr'" in out, (rc, out[:400], err[:200]))
    csv_espace_pk = CSV_F.replace("PK,title_en,", " PK,title_en,")
    rc, out, err = jouer(fixture(prefixe + "-entete-espace-pk",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_espace_pk}))
    check("un en-tete dont la premiere colonne commence par une espace : code 2, la cellule est nommee "
          "(pas un refus de colonne pk absente)",
          rc == 2 and "en-tête, colonne 1 : ' PK' porte un blanc en bord" in out, (rc, out[:400], err[:200]))
    csv_espace_fin = CSV_F.replace("PK,title_en,link_fr,link_en,crossLink_Denounces",
                                   "PK,title_en,link_fr,link_en,crossLink_Denounces ")
    rc, out, err = jouer(fixture(prefixe + "-entete-espace-fin",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_espace_fin}))
    check("un en-tete qui finit par une espace : code 2, la cellule est nommee",
          rc == 2 and "porte un blanc en bord" in out and "'crossLink_Denounces '" in out,
          (rc, out[:400], err[:200]))

    # --- une ligne au mauvais nombre de champs ----------------------------------
    csv_court = CSV_F.replace("3,Delta,https://fr.example.org/delta,https://en.example.org/delta,0",
                              "3,Delta,https://fr.example.org/delta")
    rc, out, err = jouer(fixture(prefixe + "-ligne-courte",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_court}))
    check("une ligne avec moins de champs que l'en-tete : code 2, la ligne est nommee",
          rc == 2 and "ligne 5 : 3 champ(s) pour 5 colonne(s)" in out, (rc, out[:400], err[:200]))

    # --- un fichier qui n'est pas de l'UTF-8 -------------------------------------
    rc, out, err = jouer(fixture(prefixe + "-non-utf8",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv":
                                     CSV_F.encode("utf-8").replace(b"Alpha", b"Alph\xffa")}))
    check("un CSV qui n'est pas de l'UTF-8 : code 2, refus nomme",
          rc == 2 and "n'est pas de l'UTF-8" in out, (rc, out[:400], err[:200]))

    # --- une colonne pk absente --------------------------------------------------
    csv_sans_pk = CSV_F.replace("PK,title_en,", "numero,title_en,")
    rc, out, err = jouer(fixture(prefixe + "-sans-pk",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_sans_pk}))
    check("un CSV sans colonne pk : code 2, refus nomme",
          rc == 2 and "aucune colonne 'pk'" in out, (rc, out[:400], err[:200]))

    # --- une colonne link_* absente ----------------------------------------------
    csv_sans_link = CSV_F.replace("PK,title_en,link_fr,link_en,crossLink_Denounces",
                                  "PK,title_en,lien_fr,lien_en,crossLink_Denounces")
    rc, out, err = jouer(fixture(prefixe + "-sans-link",
                                  **{"csv/Argumentum Fallacies - Taxonomy.csv": csv_sans_link}))
    check("un CSV sans colonne link_fr : code 2, la colonne absente est nommee",
          rc == 2 and "la colonne 'link_fr' est absente" in out, (rc, out[:400], err[:200]))

    # --- la table d'epinglage ----------------------------------------------------
    sans_dico = REGISTRE.split("internal static readonly IReadOnlyDictionary<string, string> Virtues")[0]
    rc, out, err = jouer(fixture(prefixe + "-registre-sans-dico",
                                  **{"OwlIriRegistry.cs": sans_dico}))
    check("une table d'epinglage sans le dictionnaire du corpus : code 2, refus nomme",
          rc == 2 and "0 dictionnaire(s) Virtues, 1 attendu" in out, (rc, out[:400], err[:200]))
    rc, out, err = cli(m, ["--onto", os.path.join(sain, "onto"),
                           "--csv", os.path.join(sain, "csv"),
                           "--registry", os.path.join(sain, "registre-absent.cs")])
    check("une table d'epinglage absente : code 2, refus nomme",
          rc == 2 and "table d'épinglage illisible" in out, (rc, out[:400], err[:200]))

    # --- un OWL sans ontologyIRI --------------------------------------------------
    rc, out, err = jouer(fixture(prefixe + "-sans-iri",
                                  **{"onto/argumentum.owl": texte_owl(IRI_F, ASSERTIONS_F, ontology=False)}))
    check("un OWL sans ontologyIRI : code 2, refus nomme",
          rc == 2 and "ontologyIRI" in out, (rc, out[:400], err[:200]))

    # --- un OWL malforme ----------------------------------------------------------
    rc, out, err = jouer(fixture(prefixe + "-malforme",
                                  **{"onto/argumentum.owl": texte_owl(IRI_F, ASSERTIONS_F).replace("</Ontology>", "")}))
    check("un OWL malforme : code 2, refus nomme",
          rc == 2 and "XML illisible" in out, (rc, out[:400], err[:200]))

    # --- un OWL absent -------------------------------------------------------------
    absent = fixture(prefixe + "-absent")
    os.remove(os.path.join(absent, "onto", "argumentum.owl"))
    rc, out, err = jouer(absent)
    check("un OWL absent : code 2, refus nomme",
          rc == 2 and "INSTRUMENT" in out and "FileNotFoundError" in out, (rc, out[:400], err[:200]))

    # --- --before : identique, puis different ------------------------------------
    def dossier_avant(nom, transformer=None):
        """Un dossier --before : les deux OWL du temoin sain, a la racine du dossier."""
        dossier = os.path.join(TMP, prefixe + "-" + nom)
        os.makedirs(dossier)
        CLEAN.append(dossier)
        for owl in ("argumentum.owl", "argumentum_virtues.owl"):
            texte = io.open(os.path.join(sain, "onto", owl), encoding="utf-8", newline="").read()
            if transformer is not None and owl == "argumentum.owl":
                texte = transformer(texte)
            with open(os.path.join(dossier, owl), "w", encoding="utf-8", newline="") as fh:
                fh.write(texte)
        return dossier

    avant = dossier_avant("avant")
    rc, out, err = cli(m, arguments(sain, avant))
    check("--before : une generation identique, rien de deplace : code 0",
          rc == 0 and "hors adresses : 2 déclarations et 1 annotations, identiques" in out
          and out.count("identiques") == 2 and "DIFFÉRENTES" not in out, (rc, out[:700], err[:200]))
    declaration = ('  <Declaration>\n    <Class IRI="%szeta" />\n  </Declaration>\n' % IRI_F)
    avant_decl = dossier_avant("avant-decl",
                               lambda texte: texte.replace("</Ontology>", declaration + "</Ontology>"))
    rc, out, err = cli(m, arguments(sain, avant_decl))
    check("--before : une declaration changee : code 1, la difference est annoncee",
          rc == 1 and "2 déclarations et 1 annotations, DIFFÉRENTES" in out
          and out.count("DIFFÉRENTES") == 1, (rc, out[:700], err[:200]))
    definition = ('  <AnnotationAssertion>\n'
                  '    <AnnotationProperty IRI="http://www.w3.org/2004/02/skos/core#definition" />\n'
                  '    <IRI>%salpha</IRI>\n'
                  '    <Literal xml:lang="fr">Une définition ajoutée.</Literal>\n'
                  '  </AnnotationAssertion>\n' % IRI_F)
    avant_annot = dossier_avant("avant-annot",
                                lambda texte: texte.replace("</Ontology>", definition + "</Ontology>"))
    rc, out, err = cli(m, arguments(sain, avant_annot))
    check("--before : une annotation changee : code 1, la difference est annoncee",
          rc == 1 and "2 déclarations et 1 annotations, DIFFÉRENTES" in out, (rc, out[:700], err[:200]))

    return res


# ------------------------------------------------------------------------ temoin reel

def registre_reel(corpus):
    """{pk : fragment} de la table d'epinglage du checkout, relu par le banc (source
    distincte de l'outil)."""
    texte = io.open(REEL_REGISTRE, encoding="utf-8-sig").read()
    marqueur = "IReadOnlyDictionary<string, string> %s = new Dictionary<string, string>" % corpus
    corps = texte.split(marqueur, 1)[1].split("};", 1)[0]
    return dict(re.findall(r'\["(\d+)"\] = "([^"]*)"', corps))


BLOC = re.compile(r"<AnnotationAssertion>(.*?)</AnnotationAssertion>", re.S)
SUJET = re.compile(r"<IRI>([^<]+)</IRI>")
LITTERAL_FR = re.compile(r'<Literal xml:lang="fr">([^<]*)</Literal>')
SEE_ALSO = "http://www.w3.org/2000/01/rdf-schema#seeAlso"


def adresses_fr(texte):
    """[(fragment, adresse fr)] des assertions seeAlso d'un texte OWL — lu par le banc avec une
    methode distincte de celle de l'outil (blocs relies par expression rationnelle, pas
    d'arbre XML) : la mesure du banc ne depend pas du parseur mesure."""
    trouvees = []
    for bloc in BLOC.findall(texte):
        if SEE_ALSO not in bloc:
            continue
        sujet, litteral = SUJET.search(bloc), LITTERAL_FR.search(bloc)
        if sujet and litteral:
            trouvees.append((sujet.group(1).rsplit("#", 1)[-1], litteral.group(1)))
    return trouvees


def echange_reel(chemin, fragments):
    """Le texte de l'OWL du checkout où deux adresses fr sont echangees entre deux noeuds
    (deux noeuds a un seul pk, dont l'adresse n'apparait qu'une fois dans le fichier).
    Rend (texte, (fragment a, fragment b)), ou (None, None) si le fichier ne s'y prête pas."""
    texte = io.open(chemin, encoding="utf-8", newline="").read()
    cibles = []
    for fragment, adresse in adresses_fr(texte):
        if fragment in fragments and texte.count("<Literal xml:lang=\"fr\">%s</Literal>" % adresse) == 1:
            cibles.append((fragment, adresse))
    distincts = []
    vus = set()
    for fragment, adresse in cibles:
        if fragment not in vus:
            vus.add(fragment)
            distincts.append((fragment, adresse))
    if len(distincts) < 2 or distincts[0][1] == distincts[1][1]:
        return None, None
    (frag_a, adr_a), (frag_b, adr_b) = distincts[0], distincts[1]
    marque = "<Literal xml:lang=\"fr\">%s</Literal>" % adr_a
    nouveau = texte.replace(marque, "@@P24-140@@")
    nouveau = nouveau.replace("<Literal xml:lang=\"fr\">%s</Literal>" % adr_b, marque)
    nouveau = nouveau.replace("@@P24-140@@", "<Literal xml:lang=\"fr\">%s</Literal>" % adr_b)
    return nouveau, (frag_a, frag_b)


def temoin_reel(m):
    """Les artefacts commites du checkout : ils doivent etre conformes, et l'echange de deux
    adresses reelles doit rougir — alors que l'outil sans la comparaison par noeud, lui, ne
    voit rien."""
    res = []

    def check(libelle, ok, detail=""):
        res.append((libelle, bool(ok), detail))

    rc, out, err = cli(m, [])
    fragments_f = len(set(registre_reel("Fallacies").values()))
    fragments_v = len(set(registre_reel("Virtues").values()))
    check("les artefacts du checkout sont conformes (code 0, 0 ecart par noeud)",
          rc == 0 and out.count("0 écart(s)") == 2
          and "par nœud : %d fragments" % fragments_f in out
          and "par nœud : %d fragments" % fragments_v in out, (rc, out[:500], err[:300]))

    dossier = os.path.join(TMP, "reel-echange")
    os.makedirs(os.path.join(dossier, "onto"))
    pins = registre_reel("Fallacies")
    groupes = {}
    for pk, fragment in pins.items():
        groupes.setdefault(fragment, []).append(pk)
    simples = {f for f, pks in groupes.items() if len(pks) == 1}
    nouveau, paires = echange_reel(os.path.join(REEL_ONTO, "argumentum.owl"), simples)
    if nouveau is None:
        check("l'echange de deux adresses reelles : deux noeuds a un seul pk sont disponibles",
              False, "aucun couple trouve dans argumentum.owl")
        return res
    with open(os.path.join(dossier, "onto", "argumentum.owl"), "w", encoding="utf-8", newline="") as fh:
        fh.write(nouveau)
    shutil.copy(os.path.join(REEL_ONTO, "argumentum_virtues.owl"),
                os.path.join(dossier, "onto", "argumentum_virtues.owl"))
    argv = ["--onto", os.path.join(dossier, "onto"), "--csv", REEL_CSV, "--registry", REEL_REGISTRE]
    rc, out, err = cli(m, argv)
    frag_a, frag_b = paires
    check("l'echange de deux adresses reelles entre deux noeuds : code 1, les deux noeuds sont nommes",
          rc == 1 and "0 manquante(s), 0 en trop" in out
          and ("ECART  %s (" % frag_a) in out and ("ECART  %s (" % frag_b) in out,
          (rc, out[:900], err[:200]))
    check("l'echange de deux adresses reelles : le decompte global ne voit rien",
          "0 manquante(s), 0 en trop" in out, out[:300])
    return res


# ------------------------------------------------------------------------ main

def main():
    sain = instrument(SRC)
    checks = batterie(sain, "sain")
    sain_res = list(checks)
    for libelle, ok, detail in temoin_reel(sain):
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
            checks.append(("mutant %s : rouge (la batterie plante : %s)" % (nom, type(exc).__name__),
                           True, str(exc)[:160]))
            continue
        assert len(res) == len(sain_res), "la batterie n'a pas le meme nombre de controles"
        rouges = [(l, d) for k, (l, v, d) in enumerate(res) if not v and sain_res[k][1]]
        if not rouges:
            survivants.append("%s : SURVIVANT (aucun controle rouge, aucun vert chez le sain)"
                              % nom)
        checks.append(("mutant %s : rouge" % nom, bool(rouges), rouges[0] if rouges else ""))

    failed = [(l, d) for l, ok, d in checks if not ok]
    for label, ok, detail in checks:
        print("%s %s%s" % ("[OK]  " if ok else "[ROUGE]", label,
                           "" if ok else "  --  %s" % (detail,)))
    print("")
    print("BANC: %s (%d controles, %d rouges, %d mutants joues, %d survivants)"
          % ("PASS" if not failed else "FAIL", len(checks), len(failed), len(MUT), len(survivants)))
    for s in survivants:
        print("  SURVIVANT : %s" % s)
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
