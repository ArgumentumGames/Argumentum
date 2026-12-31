#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du banc des mini-applications 2sxc (#2812, grain W2-116) - stdlib, hors ligne.

    python tools/test_2812-w2-116-banc-mini-apps.py
    python tools/test_2812-w2-116-banc-mini-apps.py --self-test

Ce test eprouve l OUTIL `tools/2812-w2-116-banc-mini-apps.py`, pas le site : il ne compile
aucune vue et ne touche ni l arbre servi ni le cache. Il verifie les decisions que l outil
prend sur des entrees factices :

  1. l aplatissement des vues : deux vues de meme nom dans deux dossiers donnent deux noms
     differents, et un nom sans separateur de chemin (le banc ecrit un .generated.cs par vue,
     deux vues de meme nom se marcheraient dessus) ;
  2. la lecture d un journal de banc : une epreuve en echec reste un echec, et son message
     d erreur est garde ;
  3. la classification d une erreur : PROPRE_APP (le code de l application), API_2SXC,
     API_DNN, LANG_VERSION ;
  4. les identifiants que le code de l application definit lui-meme ;
  5. le lien entre une source generee par le site et l application qui l a produite : une
     simple mention dans un COMMENTAIRE ne suffit pas (mesure du 30/12/2026 : une vue de
     News5 cite Gallery7 dans un commentaire, et Gallery7 n a jamais ete compile) ;
  6. le choix du lot temoin : un lot que le site a compile (DLL presente) avant un lot plus
     recent que le site n a pas compile ;
  7. l extraction d une archive publiee : un membre qui sort du dossier d extraction est
     refuse et signale ;
  8. les sources .cs de l application installee qui ne sont pas dans AppCode (les aides que
     2sxc instancie a l execution) ;
  9. le verdict d un etat : OK, NON_CONCLUANT, INCOMPATIBLE ;
 10. la reprise d une archive deja telechargee ;
 11. l erreur de parse Razor : elle est CITEE (ligne et colonne), pas seulement comptee -- et
     entiere : un message rogne de ses six premiers caracteres n est pas la citation ;
 12. le branchement des erreurs d un etat : une erreur de parse entre dans le verdict ;
 13. la ligne du tableau : autant de cases que l en-tete (mesure du 30/12/2026 : une faute de frappe
     dans cette ligne a passe tous les tests et tue tous les mutants, seule une vraie mesure l a vue).

Chaque regle a son mutant : le mutant -- le code de l outil change -- doit la faire echouer.
C est le controle inverse : un test qui passe avec la garde enleve ne prouve rien.

Le mutant est joue sur une COPIE de l outil, dans un dossier temporaire : le depot n est
jamais modifie.
"""
import argparse
import importlib.util
import io
import os
import pathlib
import re
import shutil
import sys
import tarfile
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
OUTIL = HERE / "2812-w2-116-banc-mini-apps.py"

# Le code de l outil, et les mutations qui doivent faire echouer chaque regle.
MUTATIONS = {
    "aplat": ('return chemin_relatif.replace("\\\\", "/").replace("/", "__")',
              'return chemin_relatif'),
    "journal": ('resultats[dernier] = [m.group(2) == "COMPILE", int(m.group(3)), []]',
                'resultats[dernier] = [True, int(m.group(3)), []]'),
    "classification": ('return "PROPRE_APP", message', 'return "AUTRE", message'),
    "identifiants": ('noms.update(re.findall(motif, texte))', 'pass'),
    "mention": ('return set(LIGNE_2SXC.findall(texte))',
                'return set(re.findall(r"[A-Za-z0-9_]+", texte))'),
    "lot": ('candidates = sorted(candidats, key=lambda c: (not c[3], -c[4]))',
            'candidates = sorted(candidats, key=lambda c: (-c[4],))'),
    "extraction": ('tf.extract(membre, destination, filter="data")',
                   'tf.extract(membre, destination, filter="fully_trusted")'),
    "aides": ('if not s.lower().startswith(prefixe)]', 'if True]'),
    "verdict": ('if all(c == "PROPRE_APP" for c in couches):', 'if False:'),
    "archive": ('return chemin if chemin.is_file() else None', 'return chemin'),
    "parse": ('parses.setdefault(en_parse, []).append(s.strip()[len("parse "):])', 'pass'),
    "troncature_parse": ('s.strip()[len("parse "):]', 's.strip()[len("      parse "):]'),
    "branchement_parse": ('            couches.append("PARSE_RAZOR")', '            pass'),
    "tableau": ('str(enregistrement.get("vues_parse", "-")),', 'str("-"),'),
}

JOURNAL_ECHEC = """references : 259 (non gerees ignorees 1) | Global.asax : App_global.asax.jaxlbkpf.dll | lot : 7 source(s)
T-temoin-cache             COMPILE | erreurs 0
bs5---Album | erreurs de parse Razor : 0
V-bs5---Album            ECHEC    | erreurs 2
      out\\src\\bs5___Album.cshtml(12,18): error CS0234: The type or namespace name 'Razor' does not exist in the namespace 'AppCode'
      out\\src\\bs5___Album.generated.cs(30,9): error CS0115: '_Page_bs5___Album.Execute()': no suitable method found to override
ECHEC : 1 epreuves en echec
"""

JOURNAL_PARSE = """references : 259 (non gerees ignorees 1) | Global.asax : App_global.asax.jaxlbkpf.dll | lot : 7 source(s)
T-temoin-cache             COMPILE | erreurs 0
Dynamic-Data | erreurs de parse Razor : 1
      parse Dynamic Data.cshtml(14,5) : The block is missing a closing "}" character
V-Dynamic-Data             COMPILE | erreurs 0
Dynamic-Form | erreurs de parse Razor : 0
V-Dynamic-Form             COMPILE | erreurs 0
ECHEC : 1 epreuves en echec
"""


def charger(source):
    """Charge l outil depuis un texte source ; rend le module."""
    with tempfile.TemporaryDirectory(prefix="2812-banc-") as tmp:
        chemin = pathlib.Path(tmp) / "outil.py"
        chemin.write_text(source, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("outil_2812", str(chemin))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


def source_outil():
    return OUTIL.read_text(encoding="utf-8")


def muter(source, nom):
    """Le texte de l outil avec la mutation `nom` appliquee ; None si le motif est absent."""
    avant, apres = MUTATIONS[nom]
    if avant not in source:
        return None
    return source.replace(avant, apres, 1)


class Regles(unittest.TestCase):
    """Les regles du contrat, une methode par regle."""

    @classmethod
    def setUpClass(cls):
        cls.module = charger(source_outil())

    # 1. aplatissement
    def test_aplat(self):
        mod = self.module
        a = mod.aplat("bs5/Album.cshtml")
        b = mod.aplat("bs4/Album.cshtml")
        self.assertEqual(a, "bs5__Album.cshtml")
        self.assertNotEqual(a, b, "deux vues de meme nom doivent donner deux noms")
        self.assertNotIn("/", a, "le nom a plat ne doit pas garder de separateur")

    # 2. lecture d un journal
    def test_journal(self):
        lu = self.module.lire_journal(JOURNAL_ECHEC)
        self.assertTrue(lu["temoin"][0], "le temoin reussit")
        self.assertFalse(lu["vues"]["V-bs5---Album"][0], "une epreuve en echec reste un echec")
        self.assertEqual(lu["vues"]["V-bs5---Album"][1], 2)
        self.assertIn("CS0234", lu["vues"]["V-bs5---Album"][2][0])
        self.assertEqual(lu["parse"]["bs5---Album"], 0)

    # 3. classification d une erreur
    def test_classification(self):
        mod = self.module
        propres = {"DetailRazor"}
        cas = [
            ("x.cshtml(1,1): error CS0234: The type or namespace name 'DetailRazor' does not exist",
             "PROPRE_APP"),
            ("x.cshtml(1,1): error CS1061: 'ToSic.Sxc.Services.IRenderService' does not contain a definition for 'Render3'",
             "API_2SXC"),
            ("x.cshtml(1,1): error CS0115: '_Page_x.CustomizeSearch(Dictionary<string, List<ISearchItem>>, IModule, DateTime)': no suitable method found to override",
             "API_DNN"),
            ("x.cshtml(1,1): error CS8370: Feature 'init-only setters' is not available in C# 9.0",
             "LANG_VERSION"),
        ]
        for ligne, attendu in cas:
            self.assertEqual(mod.classer_erreur(ligne, propres)[0], attendu, ligne)

    # 4. identifiants propres
    def test_identifiants(self):
        with tempfile.TemporaryDirectory(prefix="2812-id-") as tmp:
            source = pathlib.Path(tmp) / "AppRazor.cs"
            source.write_text("namespace AppCode.Razor {\n  public partial class AppRazor {}\n}\n",
                              encoding="utf-8")
            noms = self.module.identifiants_propres([str(source)])
        self.assertIn("AppRazor", noms)

    # 5. mention dans un commentaire
    def test_mention(self):
        mod = self.module
        texte = ('#line 2 "C:\\site\\Portals\\1\\2sxc\\News5\\bs5\\_Details.cshtml"\n'
                 '    public class _Page_x : Custom.Hybrid.Razor12 {\n'
                 '        // convention as Gallery7/bs5/_Album.cshtml\n')
        self.assertEqual(mod.applications_du_cache(texte), {"News5"},
                         "une mention dans un commentaire ne prouve rien")
        self.assertEqual(mod.vue_du_cache(texte, "News5"), {"bs5/_Details.cshtml"})
        self.assertEqual(mod.vue_du_cache(texte, "Gallery7"), set())

    # 6. choix du lot temoin
    def test_lot(self):
        mod = self.module
        with tempfile.TemporaryDirectory(prefix="2812-cache-") as tmp:
            racine = pathlib.Path(tmp)
            # un lot compile par le site, et un lot plus recent que le site n a pas compile ;
            # le cache a deux niveaux : root/<a>/<b>/App_Web_<lot>.N.cs
            for nom, compile, age in (("aaa", True, 100), ("bbb", False, 200)):
                dossier = racine / nom / "sous"
                dossier.mkdir(parents=True)
                source = dossier / ("App_Web_%s.0.cs" % nom)
                source.write_text(
                    '#line 2 "C:\\site\\Portals\\1\\2sxc\\News5\\bs5\\_Details.cshtml"\n'
                    '    public class _Page_%s : Custom.Hybrid.Razor12 {\n' % nom, encoding="utf-8")
                os.utime(source, (age, age))
                if compile:
                    (dossier / ("App_Web_%s.dll" % nom)).write_bytes(b"x")
            lot = mod.lot_du_cache(str(racine), "News5")
            self.assertIsNotNone(lot)
            self.assertEqual(lot[1], "App_Web_aaa", "un lot compile par le site prime")
            self.assertIsNone(mod.lot_du_cache(str(racine), "Gallery7"))

    # 7. extraction d une archive
    def test_extraction(self):
        mod = self.module
        with tempfile.TemporaryDirectory(prefix="2812-archive-") as tmp:
            racine = pathlib.Path(tmp)
            archive = racine / "app.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                info = tarfile.TarInfo("app/bs5/Album.cshtml")
                data = b"<p>x</p>"
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
                evasion = tarfile.TarInfo("../evade.txt")
                evasion.size = 3
                tf.addfile(evasion, io.BytesIO(b"no\n"))
            destination = racine / "extrait"
            extraite, refuses = mod.extraire(archive, destination)
            self.assertIsNotNone(extraite)
            self.assertTrue((destination / "app" / "bs5" / "Album.cshtml").is_file())
            self.assertFalse((racine / "evade.txt").exists(), "un membre hors dossier est refuse")
            self.assertEqual(len(refuses), 1, "le membre refuse est signale")

    # 8. aides hors AppCode
    def test_aides(self):
        mod = self.module
        with tempfile.TemporaryDirectory(prefix="2812-app-") as tmp:
            app = pathlib.Path(tmp) / "News5"
            (app / "AppCode" / "Data").mkdir(parents=True)
            (app / "AppCode" / "Data" / "News.Generated.cs").write_text("class News {}", encoding="utf-8")
            (app / "shared").mkdir()
            (app / "shared" / "Helpers.cs").write_text("class Helpers {}", encoding="utf-8")
            hors = mod.sources_hors(str(app), "AppCode")
            self.assertEqual(hors, ["shared/Helpers.cs"])
            self.assertEqual(mod.sources_dossier(str(app), "AppCode"), ["Data/News.Generated.cs"])

    # 9. verdict
    def test_verdict(self):
        mod = self.module
        self.assertEqual(mod.verdict([]), "OK")
        self.assertEqual(mod.verdict(["PROPRE_APP", "PROPRE_APP"]), "NON_CONCLUANT")
        self.assertEqual(mod.verdict(["PROPRE_APP", "API_2SXC"]), "INCOMPATIBLE")

    # 10. archive deja telechargee
    def test_archive(self):
        mod = self.module
        with tempfile.TemporaryDirectory(prefix="2812-dl-") as tmp:
            dossier = pathlib.Path(tmp) / "QrCode2"
            dossier.mkdir()
            (dossier / "app-qr.tar.gz").write_bytes(b"x")
            self.assertIsNotNone(mod.archive_deja_telechargee(tmp, "QrCode2", "app-qr"))
            self.assertIsNone(mod.archive_deja_telechargee(tmp, "Faq4", "app-faq"))

    # 11. erreur de parse Razor citee
    def test_parse(self):
        mod = self.module
        lu = mod.lire_journal(JOURNAL_PARSE)
        self.assertEqual(lu["parse"]["Dynamic-Data"], 1)
        self.assertIn("Dynamic-Data", lu["parses"], "l erreur de parse doit etre citee")
        self.assertEqual(len(lu["parses"]["Dynamic-Data"]), 1)
        # le message est entier : le nom de la vue compris (mesure du 30/12/2026 : la ligne
        # rogneuse etait coupee d apres sa longueur NON rogneuse, et « Dynamic Data.cshtml »
        # arrivait « c Data.cshtml » ; un assertIn sur la fin du message ne le voyait pas)
        self.assertEqual(lu["parses"]["Dynamic-Data"][0],
                         'Dynamic Data.cshtml(14,5) : The block is missing a closing "}" character',
                         "l erreur de parse est citee entiere, depuis le nom de la vue")
        self.assertNotIn("Dynamic-Form", lu["parses"], "une vue sans erreur de parse n en cite aucune")
        self.assertTrue(lu["vues"]["V-Dynamic-Data"][0], "le code genere compile : seul le parse echoue")
        self.assertEqual(mod.verdict(["PARSE_RAZOR"]), "INCOMPATIBLE",
                         "une vue refusee par le parseur du site ne tient pas sur cette pile")

    # 12. branchement des erreurs d un etat
    def test_erreurs_d_etat(self):
        mod = self.module
        couches, erreurs = mod.erreurs_d_etat(mod.lire_journal(JOURNAL_PARSE))
        self.assertEqual(couches, ["PARSE_RAZOR"], "l erreur de parse entre dans le verdict")
        self.assertEqual(erreurs[0]["vue"], "Dynamic-Data")
        self.assertEqual(erreurs[0]["couche"], "PARSE_RAZOR")
        self.assertTrue(erreurs[0]["message"].startswith("Dynamic Data.cshtml(14,5)"),
                        "le detail cite la vue depuis son premier caractere")
        self.assertEqual(mod.verdict(couches), "INCOMPATIBLE")
        couches2, erreurs2 = mod.erreurs_d_etat(mod.lire_journal(JOURNAL_ECHEC))
        self.assertEqual(len(erreurs2), 2, "les deux erreurs de compilation sont citees")
        self.assertEqual(erreurs2[0]["vue"], "V-bs5---Album")

    # 13. ligne du tableau : autant de cases que l en-tete
    def test_ligne_tableau(self):
        mod = self.module
        en_tetes = mod.ENTETE_TABLEAU.split("\t")
        ligne = mod.ligne_tableau({
            "variante": "pub", "application": "MobiusForms5", "version_publiee": "6.24.3", "vues": 9,
            "vues_ok": 9, "vues_echec": 0, "vues_parse": 2, "vues_non_mesurees": 0, "temoin_ok": True,
            "code_application_ok": True, "code_sources": 54, "verdict": "INCOMPATIBLE", "code": 1})
        self.assertEqual(len(ligne.split("\t")), len(en_tetes))
        self.assertEqual(dict(zip(en_tetes, ligne.split("\t"))),
                         {"variante": "pub", "application": "MobiusForms5", "version": "6.24.3", "vues": "9",
                          "vues_ok": "9", "vues_echec": "0", "non_mesurees": "0", "vues_parse": "2",
                          "temoin": "oui", "code_app": "oui", "code_sources": "54", "verdict": "INCOMPATIBLE",
                          "code": "1"})
        absente = mod.ligne_tableau({"variante": "inst", "application": "X"})
        cases = dict(zip(en_tetes, absente.split("\t")))
        self.assertEqual(len(absente.split("\t")), len(en_tetes), "un etat sans mesure a autant de cases")
        self.assertEqual(cases["vues_parse"], "-")
        self.assertEqual(cases["code_app"], "-", "sans code d application compile, le banc ne dit ni oui ni non")


REGLE = {
    "aplat": "aplat",
    "journal": "journal",
    "classification": "classification",
    "identifiants": "identifiants",
    "mention": "mention",
    "lot": "lot",
    "extraction": "extraction",
    "aides": "aides",
    "verdict": "verdict",
    "archive": "archive",
    "parse": "parse",
    "troncature_parse": "parse",
    "branchement_parse": "erreurs_d_etat",
    "tableau": "ligne_tableau",
}


class Mutants(unittest.TestCase):
    """Le controle inverse : chaque mutant doit faire echouer sa regle."""

    def test_mutants(self):
        source = source_outil()
        for nom in MUTATIONS:
            with self.subTest(mutant=nom):
                mutant = muter(source, nom)
                self.assertIsNotNone(mutant, "motif de mutation introuvable : %s" % nom)
                self.assertNotEqual(mutant, source, "la mutation %s ne change rien" % nom)
                module = charger(mutant)
                cas = Regles(methodName="test_%s" % REGLE[nom])
                cas.module = module
                with self.assertRaises(AssertionError, msg="le mutant %s survit" % nom):
                    getattr(cas, "test_%s" % REGLE[nom])()


def self_test():
    """Le controle inverse joue sur le module mutant, hors du processus de test."""
    source = source_outil()
    echecs = []
    for nom in MUTATIONS:
        mutant = muter(source, nom)
        if mutant is None:
            echecs.append("%s : motif de mutation introuvable" % nom)
            continue
        module = charger(mutant)
        methode = getattr(Regles, "test_%s" % REGLE[nom])
        cas = Regles("test_%s" % REGLE[nom])
        cas.module = module
        try:
            methode(cas)
        except AssertionError:
            continue
        except Exception as exc:  # pragma: no cover - un mutant qui casse autrement echoue aussi
            echecs.append("%s : mutant leve %r" % (nom, exc))
            continue
        echecs.append("%s : le mutant survit" % nom)
    for ligne in echecs:
        print("SELF-TEST ECHEC " + ligne)
    print("self-test : %d mutant(s), %d echec(s)" % (len(MUTATIONS), len(echecs)))
    return 1 if echecs else 0


def main():
    analyseur = argparse.ArgumentParser(description="contrat du banc des mini-applications 2sxc (#2812)")
    analyseur.add_argument("--self-test", action="store_true", help="joue les mutants en controle inverse")
    args = analyseur.parse_args()
    if args.self_test:
        return self_test()
    unittest.main(argv=[sys.argv[0]], exit=True, verbosity=2)


if __name__ == "__main__":
    sys.exit(main())
