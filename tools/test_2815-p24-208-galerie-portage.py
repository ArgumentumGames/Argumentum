#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du portage de la galerie 2sxc (P24-208, #2815) — std-lib, hors ligne.

    python tools/test_2815-p24-208-galerie-portage.py
    python tools/test_2815-p24-208-galerie-portage.py --mutants

POURQUOI CE FICHIER EXISTE. `tools/2815-p24-208-galerie-portage.py` compare trois
arbres : l'application installee dans le depot, l'amont 7.1.2 de `2sic/app-gallery`,
et le portage de l'amont 7.21.2. Il rend un verdict par retouche locale : a reporter
ou a abandonner. Un portage qui croit que tout est a reporter fait porter des
dependances d'une chaine de construction disparue ; un portage qui croit que tout
est a abandonner perd une retouche qui matteredait. L'outil ne peut pas se tromper
sans que le site, lui, ne le paie.

CE QUI EST ÉPINGLÉ :
  1. l'application installee est l'amont 7.1.2 plus exactement deux retouches
     (`package.json`, `package-lock.json`) ;
  2. le portage est l'amont 7.21.2 a l'octet pres, sauf la ligne du GUID ;
  3. une retouche dont la dependance a disparu de la version cible est
     « a abandonner », une retouche dont la dependance existe encore est
     « a reporter » ;
  4. le verdict est DEDUIT des manifestes, pas ecrit en dur ;
  5. un portage qui garde le GUID de l'amont est refuse : les deux arbres seraient
     indistinguables pour l'administration ;
  6. un portage dont le `App_Data/app.xml` differe de l'amont par autre chose que
     le GUID est refuse ;
  7. un fichier de l'amont qui manque, ou un fichier en trop, est nomme ;
  8. toutes les fautes sont nommees, pas seulement la premiere ;
  9. un manifeste illisible est une anomalie (2), pas un verdict vert ;
 10. le JSON porte les memes verdicts que le Markdown.

LE TÉMOIN. Les cas jouent un petit dépôt de synthèse (une application installee, un
portage, deux manifestes),.commit dans un dépôt git jetable : l'outil lit les blobs
versionnés, comme en CI. Les chiffres littéraux sont les versions des dependances
(§ 3) et le GUID (§ 5).

CONTRÔLE INVERSÉ CÔTÉ OUTIL. Rejouer les commandes de l'auteur ne montre que ce qu'il
a vu : `--mutants` désactive une règle à la fois — le sha256, les fichiers manquants,
les fichiers en trop, le filtre des retouches attendues, le controle du GUID, la
restauration du GUID amont, la deduction du verdict, la lecture des `devDependencies`,
le code de sortie, la liste des fautes — sur une COPIE EN MÉMOIRE de l'outil (le
fichier du dépôt n'est jamais écrit), rejoue tout le banc et exige qu'il rougisse. Un
mutant n'est crédité tué que si le banc est vert sur l'outil sain ; un mutant dont le
texte n'est pas trouvé exactement une fois est MAL FORME, jamais ignoré.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = pathlib.Path(ICI) / "2815-p24-208-galerie-portage.py"

spec = importlib.util.spec_from_file_location("releve", str(OUTIL))
releve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(releve)

# ------------------------------------------------------------------ le petit dépôt de synthèse

GUID_AMONT = "3bfab1bb-e102-4176-adcf-f70594a6bdfe"
GUID_PORTE = "bda41e07-5e2a-49f1-99dd-703e6a44b8ce"

PKG_712_AMONT = ('{\n  "devDependencies": {\n'
                 '    "optimize-css-assets-webpack-plugin": "^5.0.4",\n'
                 '    "terser-webpack-plugin": "^5.1.1"\n  }\n}\n')
PKG_NOTRE = ('{\n  "devDependencies": {\n'
             '    "optimize-css-assets-webpack-plugin": "^6.0.1",\n'
             '    "terser-webpack-plugin": "^5.4.0"\n  }\n}\n')
PKG_7212_AMONT = '{\n  "devDependencies": {\n    "vite": "^8.1.5"\n  }\n}\n'
PKG_7212_AVEC_TERSER = ('{\n  "devDependencies": {\n    "terser-webpack-plugin": "^6.0.0",\n'
                         '    "vite": "^8.1.5"\n  }\n}\n')

APP_XML = ('<?xml version="1.0" encoding="utf-8"?>\n<SexyContent>\n  <Header>\n'
           '    <App Guid="%s" />\n  </Header>\n</SexyContent>\n')
LOCK_AMONT = '{"lockfileVersion": 3}\n'
LOCK_NOTRE = '{"lockfileVersion": 3, "packages": {"node_modules/terser-webpack-plugin": {}}}\n'
VUE = '<div class="app-ga7-main">@* une vue *@</div>\n'

DOSSIER_INSTALLE = "app/installe"
DOSSIER_PORTE = "app/porte"


def sha256(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def ecrire(racine, chemin, contenu):
    plein = os.path.join(racine, chemin.replace("/", os.sep))
    os.makedirs(os.path.dirname(plein), exist_ok=True)
    mode = "wb" if isinstance(contenu, bytes) else "w"
    kwargs = {} if isinstance(contenu, bytes) else {"encoding": "utf-8", "newline": "\n"}
    with open(plein, mode, **kwargs) as f:
        f.write(contenu)


def manifeste(fichiers, contenus, version, tag, guid=GUID_AMONT):
    return {
        "source": "2sic/app-gallery",
        "tag": tag,
        "version": version,
        "archive": "codeload.github.com/2sic/app-gallery/tar.gz/refs/tags/" + tag,
        "exclus": [],
        "guid_application": guid,
        "fichiers": {rel: {"sha256": sha256(c), "taille": len(c) if isinstance(c, bytes)
                           else len(c.encode("utf-8"))} for rel, c in fichiers.items()},
        "contenus": contenus,
    }


def construire_depot(tmp, paquet_7212=PKG_7212_AMONT, app_xml_porte=None,
                     app_xml_porte_amont=False, extra_porte=None, extra_installe=None,
                     pkg_installe=PKG_NOTRE):
    """Le dépôt de synthèse : l'installé, le portage, les deux manifestes.

    Les écarts se passent par les paramètres : chaque cas fausse une chose.
    """
    racine = os.path.join(tmp, "depot")
    os.makedirs(racine, exist_ok=True)

    # l'application installee : l'amont 7.1.2, plus la retouche sur package.json
    ecrire(racine, DOSSIER_INSTALLE + "/package.json", pkg_installe)
    ecrire(racine, DOSSIER_INSTALLE + "/package-lock.json", LOCK_NOTRE)
    ecrire(racine, DOSSIER_INSTALLE + "/bs5/Album.cshtml", VUE)
    if extra_installe:
        for chemin, contenu in extra_installe.items():
            ecrire(racine, DOSSIER_INSTALLE + "/" + chemin, contenu)

    # le portage : l'amont 7.21.2, le GUID remis
    app_xml = app_xml_porte if app_xml_porte is not None else (
        APP_XML % (GUID_AMONT if app_xml_porte_amont else GUID_PORTE))
    ecrire(racine, DOSSIER_PORTE + "/package.json", paquet_7212)
    ecrire(racine, DOSSIER_PORTE + "/App_Data/app.xml", app_xml)
    ecrire(racine, DOSSIER_PORTE + "/bs5/Album.cshtml", VUE)
    if extra_porte:
        for chemin, contenu in extra_porte.items():
            ecrire(racine, DOSSIER_PORTE + "/" + chemin, contenu)

    # les manifestes d'amont
    m712 = manifeste(
        {"package.json": PKG_712_AMONT, "package-lock.json": LOCK_AMONT,
         "bs5/Album.cshtml": VUE},
        {"package.json": PKG_712_AMONT}, "7.1.2", "v07.01.02")
    m7212 = manifeste(
        {"package.json": paquet_7212, "App_Data/app.xml": APP_XML % GUID_AMONT,
         "bs5/Album.cshtml": VUE},
        {"package.json": paquet_7212}, "7.21.2", "v07.21.02")
    chemin_712 = os.path.join(racine, "m712.json")
    chemin_7212 = os.path.join(racine, "m7212.json")
    for chemin, donnees in ((chemin_712, m712), (chemin_7212, m7212)):
        with open(chemin, "w", encoding="utf-8", newline="\n") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")

    # un commit : l'outil lit les blobs versionnés
    subprocess.run(["git", "-C", racine, "init", "-q"], check=True)
    subprocess.run(["git", "-C", racine, "add", "-A"], check=True)
    subprocess.run(["git", "-C", racine, "-c", "user.email=t@example.invalid",
                    "-c", "user.name=test", "commit", "-q", "-m", "fixture"], check=True)
    return racine, chemin_712, chemin_7212


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="p24-208-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def construire(self, **kwargs):
        racine, m712, m7212 = construire_depot(self.tmp, **kwargs)
        return racine, m712, m7212

    def jouer(self, racine, m712, m7212, fmt="json"):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = releve.main(["--racine", racine, "--manifeste-712", m712,
                                 "--manifeste-7212", m7212,
                                 "--dossier-installe", DOSSIER_INSTALLE,
                                 "--dossier-porte", DOSSIER_PORTE,
                                 "--format", fmt])
        return code, sortie.getvalue()


class Cas(Base):
    # -- 1. le cas conforme

    def test_01_un_portage_conforme_ne_signale_aucune_faute(self):
        racine, m712, m7212 = self.construire()
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 0)
        self.assertEqual(rapport["fautes"], [])

    def test_02_le_verdict_nomme_les_deux_retouches(self):
        racine, m712, m7212 = self.construire()
        _, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        noms = sorted(v[0] for v in rapport["mesures"]["verdicts"])
        self.assertEqual(noms, ["optimize-css-assets-webpack-plugin", "terser-webpack-plugin"])
        verdit = [v for v in rapport["mesures"]["verdicts"] if v[0] == "terser-webpack-plugin"][0]
        self.assertEqual(verdit[1], "^5.1.1")
        self.assertEqual(verdit[2], "^5.4.0")
        self.assertEqual(verdit[4], "a abandonner")

    def test_03_le_portage_ne_differe_de_l_amont_que_par_le_guid(self):
        racine, m712, m7212 = self.construire()
        _, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(rapport["mesures"]["porte"]["differents"], ["App_Data/app.xml"])
        self.assertTrue(rapport["mesures"]["guid"]["ok"])
        self.assertEqual(rapport["mesures"]["guid"]["nouveau"], GUID_PORTE)

    def test_04_l_installe_ne_differe_de_l_amont_que_par_les_deux_fichiers(self):
        racine, m712, m7212 = self.construire()
        _, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(sorted(rapport["mesures"]["installe"]["differents"]),
                         ["package-lock.json", "package.json"])
        self.assertEqual(rapport["mesures"]["installe"]["en_trop"], [])

    # -- 2. les ecarts qui doivent etre refuses

    def test_05_un_fichier_du_portage_modifie_est_nomme(self):
        racine, m712, m7212 = self.construire()
        # on modifie la vue du portage, puis on recommite
        ecrire(racine, DOSSIER_PORTE + "/bs5/Album.cshtml", VUE + "<!-- change -->\n")
        subprocess.run(["git", "-C", racine, "add", "-A"], check=True)
        subprocess.run(["git", "-C", racine, "-c", "user.email=t@example.invalid",
                        "-c", "user.name=test", "commit", "-q", "-m", "c"], check=True)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any("bs5/Album.cshtml" in f for f in rapport["fautes"]), rapport["fautes"])

    def test_06_un_app_xml_modifie_ailleurs_que_le_guid_est_refuse(self):
        racine, m712, m7212 = self.construire(
            app_xml_porte=(APP_XML % GUID_PORTE).replace("SexyContent", "SexyContent modifie"))
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertFalse(rapport["mesures"]["guid"]["ok"])

    def test_07_un_portage_qui_garde_le_guid_amont_est_refuse(self):
        racine, m712, m7212 = self.construire(app_xml_porte_amont=True)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertIn("indistinguables", rapport["mesures"]["guid"]["explication"])

    def test_08_un_fichier_de_l_amont_manquant_est_nomme(self):
        racine, m712, m7212 = self.construire()
        os.remove(os.path.join(racine, DOSSIER_PORTE, "bs5", "Album.cshtml"))
        subprocess.run(["git", "-C", racine, "add", "-A"], check=True)
        subprocess.run(["git", "-C", racine, "-c", "user.email=t@example.invalid",
                        "-c", "user.name=test", "commit", "-q", "-m", "c"], check=True)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any("manquent" in f and "bs5/Album.cshtml" in f
                            for f in rapport["fautes"]), rapport["fautes"])

    def test_09_un_fichier_en_trop_est_nomme(self):
        racine, m712, m7212 = self.construire(extra_porte={"bs5/EnTrop.cshtml": VUE})
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any("bs5/EnTrop.cshtml" in f for f in rapport["fautes"]), rapport["fautes"])

    def test_10_une_retouche_hors_des_deux_fichiers_est_refusee(self):
        racine, m712, m7212 = self.construire()
        ecrire(racine, DOSSIER_INSTALLE + "/bs5/Album.cshtml", VUE + "<!-- retouche -->\n")
        subprocess.run(["git", "-C", racine, "add", "-A"], check=True)
        subprocess.run(["git", "-C", racine, "-c", "user.email=t@example.invalid",
                        "-c", "user.name=test", "commit", "-q", "-m", "c"], check=True)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertTrue(any("s'ecartent de l'amont" in f for f in rapport["fautes"]), rapport["fautes"])

    def test_11_une_dependance_qui_existe_encore_est_a_reporter(self):
        racine, m712, m7212 = self.construire(paquet_7212=PKG_7212_AVEC_TERSER)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        verdit = [v for v in rapport["mesures"]["verdicts"]
                  if v[0] == "terser-webpack-plugin"][0]
        self.assertEqual(verdit[4], "a reporter")
        self.assertEqual(verdit[3], "^6.0.0")

    def test_12_toutes_les_fautes_sont_nommees(self):
        racine, m712, m7212 = self.construire(extra_porte={"bs5/EnTrop.cshtml": VUE})
        ecrire(racine, DOSSIER_PORTE + "/bs5/Album.cshtml", VUE + "<!-- change -->\n")
        subprocess.run(["git", "-C", racine, "add", "-A"], check=True)
        subprocess.run(["git", "-C", racine, "-c", "user.email=t@example.invalid",
                        "-c", "user.name=test", "commit", "-q", "-m", "c"], check=True)
        code, texte = self.jouer(racine, m712, m7212)
        rapport = json.loads(texte)
        self.assertEqual(code, 1)
        self.assertGreaterEqual(len(rapport["fautes"]), 2, rapport["fautes"])
        _, md_texte = self.jouer(racine, m712, m7212, fmt="markdown")
        fautes = md_texte.split("## 4. Les fautes")[-1]
        self.assertIn("bs5/EnTrop.cshtml", fautes)
        self.assertIn("bs5/Album.cshtml", fautes)

    def test_13_un_manifeste_illisible_est_une_anomalie(self):
        racine, m712, m7212 = self.construire()
        with open(m712, "w", encoding="utf-8") as f:
            f.write("{ceci n'est pas du json")
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = releve.main(["--racine", racine, "--manifeste-712", m712,
                                 "--manifeste-7212", m7212])
        self.assertEqual(code, 2)

    def test_14_un_manifeste_incomplet_est_une_anomalie(self):
        racine, m712, m7212 = self.construire()
        with open(m7212, "w", encoding="utf-8") as f:
            json.dump({"source": "x", "tag": "y"}, f)
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = releve.main(["--racine", racine, "--manifeste-712", m712,
                                 "--manifeste-7212", m7212])
        self.assertEqual(code, 2)

    def test_15_le_markdown_porte_les_memes_verdicts(self):
        racine, m712, m7212 = self.construire()
        _, json_texte = self.jouer(racine, m712, m7212, fmt="json")
        _, md_texte = self.jouer(racine, m712, m7212, fmt="markdown")
        rapport = json.loads(json_texte)
        self.assertIn("terser-webpack-plugin", md_texte)
        self.assertIn("a abandonner", md_texte)
        self.assertEqual(len(rapport["mesures"]["verdicts"]), 2)

    def test_16_le_code_de_sortie_refuse_les_fautes(self):
        racine, m712, m7212 = self.construire(app_xml_porte_amont=True)
        code, _ = self.jouer(racine, m712, m7212)
        self.assertEqual(code, 1)


# ------------------------------------------------------------------ contrôle inverse : les mutants

# (nom, texte à remplacer, texte de remplacement). Le texte à remplacer doit se trouver
# EXACTEMENT une fois dans l'outil : sinon le mutant est mal formé, et le banc le dit.
MUTANTS = (
    ("le sha256 des fichiers n'est pas compare",
     "if data is None or sha256(data) != attendu[\"sha256\"]:",
     "if data is None:"),
    ("les fichiers manquants ne sont pas vus",
     "if rel not in relative:", "if False:"),
    ("les fichiers en trop ne sont pas vus",
     "en_trop = sorted(rel for rel in relative if rel not in attendus)",
     "en_trop = []"),
    ("une retouche hors des deux fichiers attendus passe",
     "ecarts_installes = [f for f in differents if f not in RETOUCHES_ATTENDUES]",
     "ecarts_installes = []"),
    ("le portage est compare au mauvais manifeste",
     "ecarts_portes = [f for f in differents_p if f != ECART_ATTENDU_PORTE]",
     "ecarts_portes = []"),
    ("le GUID amont passe",
     "if nouveau == ancien:", "if False:"),
    ("la restauration du GUID n'est pas verifiee",
     "if sha256(restaure) != attendu[\"sha256\"]:",
     "if False:"),
    ("le verdict est toujours a abandonner",
     "if nom not in cible:", "if False:"),
    ("la deduction des retouches est vide",
     "for nom in sorted(set(amont) | set(notre)):",
     "for nom in []:"),
    ("les devDependencies ne sont pas lues",
     "for cle in (\"dependencies\", \"devDependencies\"):",
     "for cle in (\"dependencies\",):"),
    ("les fautes ne sont pas comptees",
     "return 1 if rapport[\"fautes\"] else 0", "return 0"),
    ("seule la premiere faute est nommee",
     "lignes += [\"- \" + f for f in rapport[\"fautes\"]]",
     "lignes += ([\"- \" + rapport[\"fautes\"][0]] if rapport[\"fautes\"] else [])"),
)


def outil_mute(source, ancien, nouveau):
    """Une copie en mémoire de l'outil, une règle désactivée."""
    if source.count(ancien) != 1:
        return None
    module = types.ModuleType("releve_mutant")
    module.__file__ = str(OUTIL)
    exec(compile(source.replace(ancien, nouveau), str(OUTIL), "exec"), module.__dict__)
    return module


def banc_sous(outil):
    """Le banc entier, chargé neuf, son outil remplacé par `outil`."""
    spec = importlib.util.spec_from_file_location("releve_banc_sous_mutant", __file__)
    banc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(banc)
    banc.releve = outil
    return unittest.defaultTestLoader.loadTestsFromModule(banc)


def jouer(suite):
    with contextlib.redirect_stdout(io.StringIO()):
        resultat = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    rouges = [cas.id().rsplit(".", 1)[-1] for cas, _ in resultat.failures + resultat.errors]
    return resultat.wasSuccessful(), rouges


def campagne_des_mutants():
    source = OUTIL.read_text(encoding="utf-8")
    sain, _ = jouer(banc_sous(releve))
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
