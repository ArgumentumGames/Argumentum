#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la coherence de l'exemple francais de la racine (P24-212, #2438) — std-lib, hors ligne.

    python tools/test_2438-p24-212-coherence-exemple-racine.py
    python tools/test_2438-p24-212-coherence-exemple-racine.py --mutants

POURQUOI CE FICHIER EXISTE. L'exemple francais de la racine des sophismes
(`PK` 0) se repete dans le CSV de reference, dans ses deux copies de `Data/`,
dans les quatre artefacts de carte mentale en francais et dans les sources
FreeMind. Le grain P24-212 en corrige la formule ; l'outil
`tools/2438-p24-212-coherence-exemple-racine.py` verifie que le corpus reste
coherent et que la formule perimee, deduite de l'ontologie figee, ne survit
nulle part ailleurs. Un artefact oublie dans la correction fait diverger la
carte servie de la carte mentale : le site, lui, ne le paie pas.

CE QUI EST ÉPINGLÉ :
  1. les trois CSV portent le meme exemple de la racine ;
  2. la racine est prise sur la ligne `PK` 0, pas sur la premiere ligne ;
  3. chaque wrapper HTML in-line a l'octet pres le `*.content.svg` de son
     dossier, et **exactement un** ;
  4. un artefact qui ne porte qu'une partie des phrases de l'exemple est
     nomme : il est en retard sur le CSV ;
  5. la formule perimee, lue dans l'ontologie figee, ne survit que dans
     l'ontologie figee ;
  6. toutes les fautes sont nommees, pas seulement la premiere ;
  7. un fichier illisible est une anomalie (2), pas un verdict vert ;
  8. le JSON porte les memes fautes que le texte.

LE TÉMOIN. Les cas jouent un petit corpus de synthese : le CSV de reference, ses
deux copies, une paire (wrapper, SVG), une source FreeMind et une ontologie
figee qui porte encore l'ancienne formule.

CONTRÔLE INVERSÉ CÔTÉ OUTIL. Rejouer les commandes de l'auteur ne montre que ce qu'il
a vu : `--mutants` desactive une regle a la fois — la comparaison des trois CSV, le
bloc `<svg>` du wrapper, l'unicite du SVG in-line, la decoupe en phrases, la
recherche de la formule perimee, le balayage du corpus, le dechappement des
entites, la liste des fautes, le code de sortie, l'anomalie, le JSON, la racine,
l'exclusion de l'ontologie — sur une COPIE EN MÉMOIRE de l'outil (le fichier du
depot n'est jamais ecrit), rejoue tout le banc et exige qu'il rougisse. Un mutant
n'est credite tue que si le banc est vert sur l'outil sain ; un mutant dont le
texte n'est pas trouve exactement une fois est MAL FORME, jamais ignore.
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import types
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = pathlib.Path(ICI) / "2438-p24-212-coherence-exemple-racine.py"

spec = importlib.util.spec_from_file_location("coherence", str(OUTIL))
coherence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coherence)

# ------------------------------------------------------------------ le corpus de synthèse

EXEMPLE = ("Tout ce qui est rare est cher. Un cheval bon marché est rare. "
           "Donc un cheval bon marché est cher.")
EXEMPLE_PERIME = ("Tout ce qui rare est cher. Un cheval bon marché est rare. "
                  "Donc un cheval bon marché est cher.")
PHRASE_1 = "Tout ce qui est rare est cher."
PHRASE_2 = "Un cheval bon marché est rare."
PHRASE_3 = "Donc un cheval bon marché est cher."
EXEMPLE_AUTRE = "Un exemple qui n'est pas celui de la racine."

CSV_REFERENCE = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
CSV_MINDMAP = ("Generation/Converters/Argumentum.AssetConverter/Data/Mindmap/"
               "Argumentum Fallacies - Taxonomy.csv")
CSV_2SXC = ("Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/"
            "Argumentum Fallacies - Taxonomy.csv")
SVG_FR = "Cards/Fallacies/Mindmaps/fr/Fallacies_fr.content.svg"
HTML_FR = "Cards/Fallacies/Mindmaps/fr/Fallacies_fr.html"
MM_FR = ("Generation/Converters/Argumentum.AssetConverter/Data/Mindmap/"
         "Argumentum_Fallacies_MindMap_Fr.mm")
OWL = "docs/ontology/v2.0.0/argumentum.owl"


def ecrire(racine, chemin, contenu):
    plein = os.path.join(racine, chemin.replace("/", os.sep))
    os.makedirs(os.path.dirname(plein), exist_ok=True)
    mode = "wb" if isinstance(contenu, bytes) else "w"
    with open(plein, mode, **({} if isinstance(contenu, bytes) else {"encoding": "utf-8"})) as f:
        f.write(contenu)


def contenu_csv(exemple=EXEMPLE):
    return ("PK,path,example_fr\r\n"
            "1,1,%s\r\n"
            "0,0,%s\r\n" % (EXEMPLE_AUTRE, exemple))


def contenu_svg(exemple=EXEMPLE):
    """Le SVG porte l'exemple, echappe une fois (comme le `.mm`)."""
    return ('<svg width="10" height="10"><text example="&lt;p&gt;&lt;i&gt;%s&lt;/i&gt;&lt;/p&gt;" /></svg>\n'
            % exemple.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def contenu_html(svg):
    return "<html><body>\n%s\n</body></html>\n" % svg


def contenu_mm(exemple=EXEMPLE):
    return ('<map version="1.0">\n  <node>\n    <richcontent type="html">\n'
            '      <p><i>%s</i></p>\n    </richcontent>\n  </node>\n</map>\n' % exemple)


def contenu_owl(exemple=EXEMPLE_PERIME):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">\n'
            '  <AnnotationAssertion>\n'
            '    <AnnotationProperty IRI="http://www.w3.org/2004/02/skos/core#example" />\n'
            '    <IRI>https://www.argumentum.games/argumentum_fallacies.owl#fallacy</IRI>\n'
            '    <Literal xml:lang="fr">%s</Literal>\n'
            '  </AnnotationAssertion>\n</rdf:RDF>\n' % exemple)


def construire_depot(tmp, exemple=EXEMPLE, exemple_perime=EXEMPLE_PERIME,
                      csv_mindmap=EXEMPLE, svg=None, html=None, mm=None, owl=None):
    """Le corpus de synthèse, dans un repertoire temporaire."""
    racine = os.path.join(tmp, "corpus")
    ecrire(racine, CSV_REFERENCE, contenu_csv(exemple))
    ecrire(racine, CSV_MINDMAP, contenu_csv(csv_mindmap))
    ecrire(racine, CSV_2SXC, contenu_csv(exemple))
    contenu = contenu_svg() if svg is None else svg
    ecrire(racine, SVG_FR, contenu)
    ecrire(racine, HTML_FR, contenu_html(contenu) if html is None else html)
    ecrire(racine, MM_FR, contenu_mm() if mm is None else mm)
    ecrire(racine, OWL, contenu_owl() if owl is None else owl)
    return racine


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p24-212-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def construire(self, **kwargs):
        return construire_depot(self.tmp, **kwargs)

    def jouer(self, racine, fmt="json"):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = coherence.main(["--racine", racine, "--format", fmt])
        return code, sortie.getvalue()


class Cas(Base):
    # -- 1. le cas conforme

    def test_01_un_corpus_coherent_ne_signale_aucune_faute(self):
        racine = self.construire()
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 0)
        self.assertEqual(rapport["fautes"], [])

    def test_02_les_trois_csv_portent_le_meme_exemple(self):
        racine = self.construire()
        _, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(len(rapport["exemples_par_csv"]), 3)
        self.assertEqual(set(rapport["exemples_par_csv"].values()), {EXEMPLE})

    def test_03_la_racine_est_prise_sur_la_ligne_pk_0(self):
        racine = self.construire()
        _, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(rapport["exemple"], EXEMPLE)
        self.assertNotEqual(rapport["exemple"], EXEMPLE_AUTRE)

    def test_04_le_wrapper_in_line_le_svg_de_son_dossier(self):
        racine = self.construire()
        _, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(len(rapport["wrappers"]), 1)
        self.assertIn(SVG_FR, rapport["wrappers"][0])

    def test_05_l_ontologie_figee_est_nommee_comme_origine(self):
        racine = self.construire()
        _, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(list(rapport["variantes_perimees"].values()), [OWL])
        self.assertEqual(rapport["survivants"], [])

    # -- 2. les ecarts qui doivent etre refuses

    def test_06_une_copie_de_csv_divergente_est_nommee(self):
        racine = self.construire(csv_mindmap=EXEMPLE_AUTRE)
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any(CSV_MINDMAP in f for f in rapport["fautes"]), rapport["fautes"])

    def test_07_un_wrapper_qui_in_line_un_autre_svg_est_nomme(self):
        svg = contenu_svg()
        racine = self.construire(html=contenu_html(svg.replace("width=\"10\"", "width=\"20\"")))
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any(HTML_FR in f for f in rapport["fautes"]), rapport["fautes"])

    def test_08_un_wrapper_qui_in_line_deux_svg_est_nomme(self):
        racine = self.construire()
        with open(os.path.join(racine, SVG_FR.replace("/", os.sep)), encoding="utf-8") as f:
            contenu = f.read()
        ecrire(racine, "Cards/Fallacies/Mindmaps/fr/Copie_fr.content.svg", contenu)
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any("2" in f and HTML_FR in f for f in rapport["fautes"]), rapport["fautes"])

    def test_09_un_artefact_qui_ne_porte_qu_une_part_de_l_exemple_est_nomme(self):
        racine = self.construire(mm=contenu_mm(PHRASE_2))
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any(MM_FR in f and "1 phrase(s)" in f
                            for f in rapport["fautes"]), rapport["fautes"])

    def test_10_un_artefact_echappe_par_entites_est_vu(self):
        echappe = (PHRASE_2 + " " + PHRASE_3).replace("é", "&#233;")
        racine = self.construire(mm=contenu_mm(echappe))
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any(MM_FR in f and "2 phrase(s)" in f
                            for f in rapport["fautes"]), rapport["fautes"])

    def test_11_la_formule_perimee_est_nommee_hors_de_l_ontologie(self):
        racine = self.construire(mm=contenu_mm(EXEMPLE_PERIME))
        code, texte = self.jouer(racine)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any(MM_FR in f and "perimee" in f
                            for f in rapport["fautes"]), rapport["fautes"])

    def test_12_un_csv_manquant_est_une_anomalie(self):
        racine = self.construire()
        os.remove(os.path.join(racine, CSV_REFERENCE.replace("/", os.sep)))
        code, texte = self.jouer(racine)
        self.assertEqual(code, 2)
        self.assertEqual(texte, "")

    def test_13_le_code_de_sortie_refuse_les_fautes(self):
        racine = self.construire(mm=contenu_mm(EXEMPLE_PERIME))
        code, _ = self.jouer(racine)
        self.assertEqual(code, 1)

    def test_14_toutes_les_fautes_sont_nommees(self):
        racine = self.construire(csv_mindmap=EXEMPLE_AUTRE, mm=contenu_mm(PHRASE_2))
        code, texte = self.jouer(racine, fmt="texte")
        self.assertEqual(code, 1)
        self.assertIn(CSV_MINDMAP, texte)
        self.assertIn(MM_FR, texte)

    def test_15_le_json_reporte_les_memes_fautes(self):
        racine = self.construire(csv_mindmap=EXEMPLE_AUTRE, mm=contenu_mm(PHRASE_2))
        code_json, texte_json = self.jouer(racine, fmt="json")
        code_texte, texte_texte = self.jouer(racine, fmt="texte")
        rapport = json.loads(texte_json)
        self.assertEqual(code_json, code_texte)
        self.assertEqual(len(rapport["fautes"]), 2)
        for faute in rapport["fautes"]:
            self.assertIn(faute.splitlines()[0], texte_texte)


# ------------------------------------------------------------------ contrôle inverse : les mutants

# (nom, texte à remplacer, texte de remplacement). Le texte à remplacer doit se trouver
# EXACTEMENT une fois dans l'outil : sinon le mutant est mal formé, et le banc le dit.
MUTANTS = (
    ("les trois csv ne sont pas compares",
     "if exemples[relatif] != reference:", "if False:"),
    ("le bloc svg du wrapper n'est pas compare",
     "matchs = sorted(c for c, e in elements.items() if e == bloc)",
     "matchs = sorted(elements)"),
    ("l'unicite du svg in-line n'est pas exigee",
     "if len(matchs) != 1:", "if len(matchs) < 1:"),
    ("une quote-partie de l'exemple suffit",
     "if presentes and len(presentes) != len(attendu):",
     "if presentes and len(presentes) < 1:"),
    ("l'exemple n'est pas decoupe en phrases",
     'morceaux = re.split(r"(?<=[.!?])\\s+", texte.strip())',
     "morceaux = [texte.strip()]"),
    ("la formule perimee n'est pas cherchee",
     "variantes = formule_perimee(racine, exemple)", "variantes = {}"),
    ("le corpus n'est pas balaye dans Data",
     "for relatif in CORPUS:", 'for relatif in ("Cards/Fallacies",):'),
    ("les entites ne sont pas dechappees",
     "        texte = html.unescape(texte)", "        texte = texte"),
    ("seule la premiere faute est nommee",
     'for faute in rapport["fautes"]:', 'for faute in rapport["fautes"][:1]:'),
    ("les fautes ne sont pas comptees",
     'return 1 if rapport["fautes"] else 0', "return 0"),
    ("l'anomalie ne sort pas en 2",
     "        return 2", "        return 1"),
    ("le json ne porte pas les fautes",
     'sys.stdout.write(json.dumps(rapport, ensure_ascii=False, indent=2) + "\\n")',
     'sys.stdout.write(json.dumps({k: v for k, v in rapport.items() if k != "fautes"}, ensure_ascii=False, indent=2) + "\\n")'),
    ("la racine n'est pas prise sur pk 0",
     'if ligne[i_pk].strip() == RACINE_PK:', "if True:"),
    ("l'ontologie figee est balayee comme le corpus",
     'CORPUS = (\n    "Cards/Fallacies",',
     'CORPUS = (\n    "docs/ontology",\n    "Cards/Fallacies",'),
)


def outil_mute(source, ancien, nouveau):
    """Une copie en mémoire de l'outil, une règle désactivée."""
    if source.count(ancien) != 1:
        return None
    module = types.ModuleType("coherence_mutant")
    module.__file__ = str(OUTIL)
    exec(compile(source.replace(ancien, nouveau), str(OUTIL), "exec"), module.__dict__)
    return module


def banc_sous(outil):
    """Le banc entier, chargé neuf, son outil remplacé par `outil`."""
    spec = importlib.util.spec_from_file_location("coherence_banc_sous_mutant", __file__)
    banc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(banc)
    banc.coherence = outil
    return unittest.defaultTestLoader.loadTestsFromModule(banc)


def jouer(suite):
    with contextlib.redirect_stdout(io.StringIO()):
        resultat = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    rouges = [cas.id().rsplit(".", 1)[-1] for cas, _ in resultat.failures + resultat.errors]
    return resultat.wasSuccessful(), rouges


def campagne_des_mutants():
    source = OUTIL.read_text(encoding="utf-8")
    sain, _ = jouer(banc_sous(coherence))
    if not sain:
        print("BANC ROUGE SUR L OUTIL SAIN : aucun mutant ne peut etre credite")
        return 1
    survcus, mal_formes = [], []
    print("banc vert sur l outil sain ; %d mutants" % len(MUTANTS))
    for nom, ancien, nouveau in MUTANTS:
        mutant = outil_mute(source, ancien, nouveau)
        if mutant is None:
            mal_formes.append(nom)
            print("  MAL FORME  %s" % nom)
            continue
        vert, rouges = jouer(banc_sous(mutant))
        if vert:
            survcus.append(nom)
            print("  A SURVECU  %s" % nom)
        else:
            print("  TUE        %s -- rouge : %s" % (nom, ", ".join(rouges[:3])))
    print("%d mutants : %d tues, %d ont survecu, %d mal formes"
          % (len(MUTANTS), len(MUTANTS) - len(survcus) - len(mal_formes),
             len(survcus), len(mal_formes)))
    return 1 if (survcus or mal_formes) else 0


if __name__ == "__main__":
    if "--mutants" in sys.argv[1:]:
        sys.exit(campagne_des_mutants())
    unittest.main()
