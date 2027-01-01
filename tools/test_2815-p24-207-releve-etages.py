#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du relevé mensuel des étages (P24-207, #2815) — std-lib, hors ligne.

    python tools/test_2815-p24-207-releve-etages.py
    python tools/test_2815-p24-207-releve-etages.py --mutants

POURQUOI CE FICHIER EXISTE. `tools/2815-p24-207-releve-etages.py` rend le tableau
mensuel des étages du site : ce qui est installé, ce qui est publié, de combien c'est
en retard, et les avis de sécurité parus depuis le relevé. Un relevé qui se trompe
dans le sens « tout va bien » décide qu'on ne monte pas une version de sécurité : le
danger de cet outil n'est pas de compter faux, c'est de dire « à jour » quand il n'a
pas su.

CE QUI EST ÉPINGLÉ :
  1. une version lisible se lit, une version qui n'en est pas une ne se lit pas — et
     une version installée illisible n'est JAMAIS « à jour » ;
  2. une préversion (`-rc2`, `-beta`) n'est pas une version finale : installée, elle
     n'est pas « à jour » ; publiée, elle ne compte pas dans le retard ;
  3. un suffixe de version publiée (`-lts`) ne fait pas une version illisible ;
  4. la dernière version publiée est la PLUS GRANDE, pas la première de la réponse ;
  5. le retard est le nombre de versions publiées plus récentes que l'installée ;
  6. un avis publié le jour du relevé est retenu (>=), un avis de la veille ne l'est pas ;
  7. un avis dont la date est illisible est nommé, jamais rangé ni jeté ;
  8. un dépôt introuvable (404) n'est pas une réponse absente, et l'un comme l'autre
     n'est jamais « à jour » ;
  9. les versions lues mais les avis non lus ne donnent pas « à jour » : l'étage n'est
     pas connu au entier ;
 10. un inventaire absent, sans colonne requise, vide, ou dont une ligne est plus large
     que l'en-tête, est refusé : un inventaire illisible ne prouve rien ;
 11. le tableau nomme chaque état inconnu, et le code de sortie le dit aussi (3) ;
 12. un relevé enregistré dit qu'il est enregistré : il ne se lit pas comme une lecture
     du site ;
 13. un `|` dans un nom est échappé : il ne coupe pas la cellule en deux.

LE TÉMOIN. Les cas 23, 25 et 29 à 34 s'appuient sur des chiffres littéraux, releves sur
les réponses enregistrées du dépôt (les douze lignes, leur dernière version publiée,
leur nombre de versions de retard, leurs avis). Les cas 23 et 24 jouent des versions
INSTALLÉES connues, pour que l'outil puisse rendre « à jour » et « plus récente que la
publiée » : un banc qui ne verrait jamais ces deux états ne les eprouverait pas.

CONTRÔLE INVERSÉ CÔTÉ OUTIL. Rejouer les commandes de l'auteur ne montre que ce qu'il a
vu : `--mutants` désactive une règle à la fois — la date illisible, la version illisible,
la préversion, le dépôt introuvable, les avis non lus, le jour du relevé, la préversion
publiée, le compte du retard, la dernière publiée, l'inventaire vide, la colonne
manquante, la ligne trop large, l'échappement, le code de sortie, l'égalité « à jour »,
la distinction 404 — sur une COPIE EN MÉMOIRE de l'outil (le fichier du dépôt n'est
jamais écrit), rejoue tout le banc et exige qu'il rougisse. Un mutant n'est crédité tué
que si le banc est vert sur l'outil sain ; un mutant dont le texte n'est pas trouvé
exactement une fois est MAL FORME, jamais ignoré.
"""
import contextlib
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

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
OUTIL = HERE / "2815-p24-207-releve-etages.py"
INVENTAIRE = HERE / "2815-p24-207-inventaire-etages.csv"
REPONSES = HERE / "2815-p24-207-reponses"

_spec = importlib.util.spec_from_file_location("releve_etages", OUTIL)
releve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(releve)

A_JOUR = releve.A_JOUR
EN_RETARD = releve.EN_RETARD
AVANCE = releve.AVANCE
VERSION_INLISIBLE = releve.VERSION_INLISIBLE
VERSION_NON_FINAL = releve.VERSION_NON_FINAL
DATE_INVALIDE = releve.DATE_INVALIDE
DEPOT_INTROUVABLE = releve.DEPOT_INTROUVABLE
REPONSE_ABSENTE = releve.REPONSE_ABSENTE

# Les douze lignes du dépôt, releve sur les réponses enregistrées : le nom, la version
# installée, la dernière version publiée, le nombre de versions de retard, les avis
# parus depuis le relevé. Ce sont des littéraux : ils disent ce que le dépôt contient,
# pas ce que l'outil en fait.
ATTENDU = (
    ("DNN Platform", "10.4.1", "v10.5.0", 1, 16),
    ("2sxc", "22.01.00", "v23.00.00", 3, 0),
    ("Image Gallery", "7.1.2", "v07.21.02", 14, 0),
    ("Timeline", "3.0.0", "v03.21.02", 9, 0),
    ("Image Hotspots", "3.0.1", "v03.21.02", 10, 0),
    ("Image Compare", "2.0.1", "v02.21.02", 9, 0),
    ("PodCast", "2.1.2", "v02.21.02", 12, 0),
    ("FAQ", "4.1.1", "v04.21.02", 9, 0),
    ("Counter", "2.1.1", "v02.21.02", 8, 0),
    ("QR Code", "2.0.2", "v02.21.03", 10, 0),
    ("News", "5.0.2", "v05.21.02", 11, 0),
    ("Mobius Forms", "5.3.2", "v06.24.03", 23, 0),
)


# ------------------------------------------------------------------ les utilitaires du banc

def reponses_de_test(dossier, depot, versions, avis=None, erreur=None):
    """Ecrit les réponses d'un dépôt dans un dossier de test.

    `versions` est une liste de (balise, publie_le) ; `avis` une liste de
    (identifiant, publie_le). `erreur` (un code) ecrit une reponse d'API en erreur.
    """
    dossier.mkdir(parents=True, exist_ok=True)
    base = "repos__%s__" % depot.replace("/", "__")
    if erreur is not None:
        charge = {"__erreur__": {"status": erreur, "message": "Not Found"}}
        (dossier / (base + "releases.json")).write_text(
            json.dumps(charge, indent=1), encoding="utf-8")
        (dossier / (base + "advisories.json")).write_text(
            json.dumps(charge, indent=1), encoding="utf-8")
        return
    (dossier / (base + "releases.json")).write_text(json.dumps(
        [{"tag_name": balise, "published_at": publie, "prerelease": False, "draft": False}
         for balise, publie in versions], indent=1), encoding="utf-8")
    (dossier / (base + "advisories.json")).write_text(json.dumps(
        [{"ghsa_id": identifiant, "published_at": publie, "severity": "high",
          "summary": "un avis"} for identifiant, publie in (avis or [])], indent=1),
        encoding="utf-8")


def inventaire_de_test(dossier, lignes, entete="etage,nom,version,date_releve,depot,source"):
    """Ecrit un inventaire de test ; `lignes` est une liste de listes de champs."""
    dossier.mkdir(parents=True, exist_ok=True)
    texte = entete + "\n" + "".join(",".join(ligne) + "\n" for ligne in lignes)
    chemin = dossier / "inventaire.csv"
    chemin.write_text(texte, encoding="utf-8")
    return chemin


def rendre(*arguments):
    """Appelle la commande de l'outil en processus et rend (code, stdout, stderr).

    En processus et non par un sous-processus : la campagne de mutants rejoue le banc
    avec une copie de l'outil, et un mutant du code de sortie doit pouvoir la tuer.
    """
    sortie, erreur = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreur):
        code = releve.main(list(arguments))
    return (code, sortie.getvalue(), erreur.getvalue())


# ------------------------------------------------------------------ les versions

class Versions(unittest.TestCase):
    def test_01_les_versions_lisibles_se_lisent(self):
        for texte, attendu in (("22.01.00", (22, 1)), ("v10.5.0", (10, 5)),
                                ("10.5.0.1", (10, 5, 0, 1)), ("7.21.2", (7, 21, 2)),
                                ("v2.21.3", (2, 21, 3))):
            self.assertEqual(releve.decouper_version(texte)[0], attendu, texte)

    def test_02_les_versions_illisibles_ne_se_lisent_pas(self):
        for texte in ("", "   ", "inconnue", "derniere", "10.4.1 (patche maison)",
                      "22.01.00.beta", None, "v"):
            self.assertIsNone(releve.decouper_version(texte), repr(texte))

    def test_03_un_suffixe_lts_est_lisible_une_preversion_non(self):
        self.assertEqual(releve.decouper_version("v19.03.05-lts"), ((19, 3, 5), "lts"))
        self.assertEqual(releve.decouper_version("v9.5.0-rc2"), ((9, 5), "rc2"))
        self.assertTrue(releve.PREVERSION_RE.match("rc2"))
        self.assertTrue(releve.PREVERSION_RE.match("beta"))
        self.assertFalse(releve.PREVERSION_RE.match("lts"))

    def test_04_comparer_complete_les_composants_manquants(self):
        self.assertEqual(releve.comparer((10, 4, 1), (10, 5)), -1)
        self.assertEqual(releve.comparer((10, 5), (10, 5, 0)), 0)
        self.assertEqual(releve.comparer((22, 1), (23, 0)), -1)
        self.assertEqual(releve.comparer((23, 0), (22, 1)), 1)


# ------------------------------------------------------------------ les réponses

class Reponses(unittest.TestCase):
    def test_05_une_preversion_publiee_n_est_pas_une_version(self):
        publiees, illisibles = releve.versions_publiees([
            {"tag_name": "v10.5.0", "published_at": "2026-12-30T00:00:00Z",
             "prerelease": False, "draft": False},
            {"tag_name": "v10.6.0-rc1", "published_at": "2027-01-02T00:00:00Z",
             "prerelease": True, "draft": False},
            {"tag_name": "v10.7.0", "published_at": "2027-01-03T00:00:00Z",
             "prerelease": False, "draft": True},
        ])
        self.assertEqual([item[1] for item in publiees], ["v10.5.0"])
        self.assertEqual(illisibles, 0)

    def test_06_une_balise_illisible_est_comptee_a_part(self):
        publiees, illisibles = releve.versions_publiees([
            {"tag_name": "nightly", "published_at": "2027-01-02T00:00:00Z",
             "prerelease": False, "draft": False},
            {"tag_name": "v10.5.0", "published_at": "2026-12-30T00:00:00Z",
             "prerelease": False, "draft": False},
        ])
        self.assertEqual([item[1] for item in publiees], ["v10.5.0"])
        self.assertEqual(illisibles, 1)

    def test_07_le_retard_compte_les_versions_plus_recentes(self):
        publiees, _ = releve.versions_publiees([
            {"tag_name": "v10.4.1", "published_at": "2026-10-28T00:00:00Z",
             "prerelease": False, "draft": False},
            {"tag_name": "v10.5.0", "published_at": "2026-12-30T00:00:00Z",
             "prerelease": False, "draft": False},
            {"tag_name": "v10.6.0", "published_at": "2027-01-05T00:00:00Z",
             "prerelease": False, "draft": False},
        ])
        compte, plus_recente = releve.retard((10, 4, 1), publiees)
        self.assertEqual(compte, 2)
        self.assertEqual(plus_recente[1], "v10.6.0")

    def test_08_la_derniere_publiee_est_la_plus_grande_pas_la_premiere(self):
        publiees, _ = releve.versions_publiees([
            {"tag_name": "v10.6.0", "published_at": "2027-01-05T00:00:00Z",
             "prerelease": False, "draft": False},
            {"tag_name": "v10.5.0", "published_at": "2026-12-30T00:00:00Z",
             "prerelease": False, "draft": False},
        ])
        _compte, plus_recente = releve.retard((10, 4, 1), publiees)
        self.assertEqual(plus_recente[1], "v10.6.0")

    def test_09_un_avis_du_jour_du_releve_est_retenu(self):
        retenus, sans_date = releve.advisories_depuis([
            {"ghsa_id": "GHSA-1", "published_at": "2026-12-29T23:59:59Z"},
            {"ghsa_id": "GHSA-2", "published_at": "2026-12-30T00:00:00Z"},
            {"ghsa_id": "GHSA-3", "published_at": "2026-12-31T10:00:00Z"},
        ], "2026-12-30")
        self.assertEqual([avis["ghsa_id"] for avis in retenus], ["GHSA-2", "GHSA-3"])
        self.assertEqual(sans_date, [])

    def test_10_un_avis_sans_date_est_nomme(self):
        retenus, sans_date = releve.advisories_depuis([
            {"ghsa_id": "GHSA-1", "published_at": None},
            {"ghsa_id": "GHSA-2", "published_at": "hier"},
            {"ghsa_id": "GHSA-3", "published_at": "2026-12-31T10:00:00Z"},
        ], "2026-12-30")
        self.assertEqual([avis["ghsa_id"] for avis in retenus], ["GHSA-3"])
        self.assertEqual(len(sans_date), 2)


# ------------------------------------------------------------------ l'inventaire

class Inventaire(unittest.TestCase):
    def setUp(self):
        self.dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-207-inv-"))

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def test_11_linventaire_commite_a_douze_lignes(self):
        lignes = releve.lire_inventaire(INVENTAIRE)
        self.assertEqual(len(lignes), 12)
        self.assertEqual([ligne["nom"] for ligne in lignes],
                         [attendu[0] for attendu in ATTENDU])
        for ligne, attendu in zip(lignes, ATTENDU):
            self.assertEqual(ligne["version"], attendu[1])

    def test_12_un_inventaire_absent_est_refuse(self):
        with self.assertRaises(releve.Anomalie):
            releve.lire_inventaire(self.dossier / "absent.csv")

    def test_13_un_inventaire_sans_colonne_requise_est_refuse(self):
        chemin = inventaire_de_test(self.dossier, [["DNN", "DNN", "10.4.1"]],
                                    entete="etage,nom,version")
        with self.assertRaises(releve.Anomalie):
            releve.lire_inventaire(chemin)

    def test_14_un_inventaire_vide_est_refuse(self):
        chemin = inventaire_de_test(self.dossier, [])
        with self.assertRaises(releve.Anomalie):
            releve.lire_inventaire(chemin)

    def test_15_une_ligne_trop_large_est_refusee(self):
        # Une virgule dans une valeur sans guillemets : la ligne a un champ de trop.
        chemin = inventaire_de_test(self.dossier, [["DNN", "DNN Platform", "10.4.1",
                                                     "2026-12-30", "dnnsoftware/Dnn.Platform",
                                                     "#2815 (rapporte, ai-01)"]])
        with self.assertRaises(releve.Anomalie):
            releve.lire_inventaire(chemin)

    def test_16_un_nom_vide_est_refuse(self):
        chemin = inventaire_de_test(self.dossier, [["DNN", "", "10.4.1", "2026-12-30",
                                                     "dnnsoftware/Dnn.Platform"]])
        with self.assertRaises(releve.Anomalie):
            releve.lire_inventaire(chemin)


# ------------------------------------------------------------------ les états

class Etats(unittest.TestCase):
    """Les états d'un étage, sur un inventaire et des réponses de test.

    Le dépôt de test est `dnnsoftware/Dnn.Platform` ; les versions publiées sont
    v10.4.1 et v10.5.0 ; la version installée change selon le cas.
    """

    def setUp(self):
        self.dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-207-etats-"))
        self.reponses = self.dossier / "reponses"
        reponses_de_test(self.reponses, "dnnsoftware/Dnn.Platform",
                         [("v10.4.1", "2026-10-28T00:00:00Z"),
                          ("v10.5.0", "2026-12-30T00:00:00Z")],
                         avis=[("GHSA-1", "2026-12-31T00:00:00Z")])
        self.inventaire = inventaire_de_test(
            self.dossier, [["DNN", "DNN Platform", "10.4.1", "2026-12-30",
                            "dnnsoftware/Dnn.Platform"]])

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def etat(self):
        lignes = releve.lire_inventaire(self.inventaire)
        return releve.mesurer(lignes[0], self.reponses, False)

    def test_17_une_version_illisible_n_est_pas_a_jour(self):
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,inconnue,2026-12-30,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        mesure = self.etat()
        self.assertEqual(mesure["etat"], VERSION_INLISIBLE)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_18_une_preversion_installee_nest_pas_a_jour(self):
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,10.5.0-rc1,2026-12-30,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        mesure = self.etat()
        self.assertEqual(mesure["etat"], VERSION_NON_FINAL)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_19_une_date_illisible_nest_pas_a_jour(self):
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,10.4.1,hier,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        mesure = self.etat()
        self.assertEqual(mesure["etat"], DATE_INVALIDE)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_20_un_depot_introuvable_nest_pas_a_jour(self):
        reponses_de_test(self.reponses, "dnnsoftware/Dnn.Platform", [], erreur=404)
        mesure = self.etat()
        self.assertEqual(mesure["etat"], DEPOT_INTROUVABLE)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_21_une_reponse_absente_nest_pas_a_jour(self):
        (self.reponses / "repos__dnnsoftware__Dnn.Platform__releases.json").unlink()
        mesure = self.etat()
        self.assertEqual(mesure["etat"], REPONSE_ABSENTE)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_22_les_avis_non_lus_empechent_a_jour(self):
        # Les versions sont lues et la version installée est la dernière publiée :
        # sans les avis, l'étage n'est pas connu au entier.
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,10.5.0,2026-12-30,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        (self.reponses / "repos__dnnsoftware__Dnn.Platform__advisories.json").unlink()
        mesure = self.etat()
        self.assertEqual(mesure["etat"], REPONSE_ABSENTE)
        self.assertNotEqual(mesure["etat"], A_JOUR)

    def test_23_une_version_egale_a_la_publiee_est_a_jour(self):
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,10.5.0,2026-12-30,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        mesure = self.etat()
        self.assertEqual(mesure["etat"], A_JOUR)
        self.assertEqual(mesure["retard"], 0)
        self.assertEqual(len(mesure["avis"]), 1)

    def test_24_une_version_plus_recente_est_avance(self):
        self.inventaire.write_text(
            "etage,nom,version,date_releve,depot\nDNN,DNN Platform,10.6.0,2026-12-30,"
            "dnnsoftware/Dnn.Platform\n", encoding="utf-8")
        mesure = self.etat()
        self.assertEqual(mesure["etat"], AVANCE)

    def test_25_une_version_ancienne_est_en_retard_avec_le_compte(self):
        mesure = self.etat()
        self.assertEqual(mesure["etat"], EN_RETARD)
        self.assertEqual(mesure["retard"], 1)
        self.assertEqual(mesure["derniere"], "v10.5.0")


# ------------------------------------------------------------------ le rendu

class Rendu(unittest.TestCase):
    def setUp(self):
        self.dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-207-rendu-"))
        self.reponses = self.dossier / "reponses"
        reponses_de_test(self.reponses, "dnnsoftware/Dnn.Platform",
                         [("v10.5.0", "2026-12-30T00:00:00Z")],
                         avis=[("GHSA-1", "2026-12-31T00:00:00Z")])

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def mesures(self, nom="DNN | Platform", version="10.4.1"):
        ligne = {"etage": "DNN", "nom": nom, "version": version,
                 "date_releve": "2026-12-30", "depot": "dnnsoftware/Dnn.Platform",
                 "source": "", "numero": 2}
        return [releve.mesurer(ligne, self.reponses, False)]

    def test_26_le_tableau_nomme_les_etats_inconnus(self):
        ligne = {"etage": "DNN", "nom": "DNN Platform", "version": "inconnue",
                 "date_releve": "2026-12-30", "depot": "dnnsoftware/Dnn.Platform",
                 "source": "", "numero": 2}
        mesures = [releve.mesurer(ligne, self.reponses, False)]
        rendu = releve.tableau_markdown(mesures, {"titre": "t", "origine": "o"})
        self.assertIn("version installée illisible", rendu)
        self.assertIn("À examiner", rendu)
        self.assertIn("version installée illisible : 1", rendu)

    def test_27_le_vertical_dun_nom_est_echappe(self):
        rendu = releve.tableau_markdown(self.mesures(), {"titre": "t", "origine": "o"})
        self.assertIn("DNN \\| Platform", rendu)
        for ligne in rendu.split("\n"):
            if ligne.startswith("| DNN |"):
                # Huit colonnes : le tableau a bien huit cellules, le `|` du nom n'en
                # a pas fait une neuvième.
                self.assertEqual(len(ligne.split(" | ")), 8)

    def test_28_le_json_porte_les_memes_chiffres(self):
        mesures = self.mesures()
        charge = releve.tableau_json(mesures, {"titre": "t", "origine": "o"})
        self.assertEqual(charge["lignes"][0]["etat"], EN_RETARD)
        self.assertEqual(charge["lignes"][0]["retard"], 1)
        self.assertEqual(charge["lignes"][0]["derniere_publiee"], "v10.5.0")


# ------------------------------------------------------------------ la commande

class Commande(unittest.TestCase):
    def setUp(self):
        self.dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-207-cmd-"))

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def test_29_la_commande_rend_le_tableau_du_depot_et_sort_en_0(self):
        code, sortie, _erreur = rendre("--inventaire", str(INVENTAIRE),
                                       "--reponses", str(REPONSES))
        self.assertEqual(code, 0)
        self.assertIn("| Étage | Composant |", sortie)
        for nom, version, derniere, retard, avis in ATTENDU:
            self.assertIn("| %s |" % nom, sortie)
            self.assertIn("| %s |" % version, sortie)
            self.assertIn(derniere, sortie)
        self.assertIn("16", sortie)

    def test_30_la_commande_sort_en_3_quand_un_etat_est_inconnu(self):
        vide = self.dossier / "vide"
        vide.mkdir()
        code, _sortie, _erreur = rendre("--inventaire", str(INVENTAIRE),
                                        "--reponses", str(vide))
        self.assertEqual(code, 3)

    def test_31_la_commande_sort_en_2_sur_un_inventaire_illisible(self):
        code, _sortie, _erreur = rendre("--inventaire", str(self.dossier / "absent.csv"))
        self.assertEqual(code, 2)

    def test_32_la_commande_strict_sort_en_3_si_un_etage_est_en_retard(self):
        code, _sortie, _erreur = rendre("--inventaire", str(INVENTAIRE),
                                        "--reponses", str(REPONSES), "--strict")
        self.assertEqual(code, 3)

    def test_33_le_releve_enregistre_ne_dit_pas_etre_une_lecture_du_site(self):
        _code, sortie, _erreur = rendre("--inventaire", str(INVENTAIRE),
                                         "--reponses", str(REPONSES))
        self.assertIn("réponses enregistrées", sortie)
        self.assertIn("ce n'est pas une lecture du site", sortie)

    def test_34_une_commande_vraie_rend_le_tableau(self):
        # Un sous-processus : la commande est une commande, pas seulement une fonction.
        commande = [sys.executable, "-I", "-X", "utf8", str(OUTIL),
                    "--inventaire", str(INVENTAIRE), "--reponses", str(REPONSES)]
        proc = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("| Étage | Composant |", proc.stdout)
        self.assertEqual(proc.stdout.count("\n| DNN |"), 1)

    def test_35_le_json_de_la_commande_porte_les_douze_lignes(self):
        sortie = self.dossier / "releve.json"
        code, _sortie, _erreur = rendre("--inventaire", str(INVENTAIRE),
                                        "--reponses", str(REPONSES),
                                        "--format", "json", "--sortie", str(sortie))
        self.assertEqual(code, 0)
        charge = json.loads(sortie.read_text(encoding="utf-8"))
        self.assertEqual(len(charge["lignes"]), 12)
        self.assertEqual([ligne["derniere_publiee"] for ligne in charge["lignes"]],
                         [attendu[2] for attendu in ATTENDU])
        self.assertEqual([ligne["retard"] for ligne in charge["lignes"]],
                         [attendu[3] for attendu in ATTENDU])
        self.assertEqual([len(ligne["avis"]) for ligne in charge["lignes"]],
                         [attendu[4] for attendu in ATTENDU])


# ------------------------------------------------------------------ contrôle inverse : les mutants

# (nom, texte à remplacer, texte de remplacement). Le texte à remplacer doit se trouver
# EXACTEMENT une fois dans l'outil : sinon le mutant est mal formé, et le banc le dit.
MUTANTS = (
    ("une date de relevé illisible passe",
     "if not DATE_RE.match(date_releve):", "if False:"),
    ("une version installée illisible est dite à jour",
     "return (VERSION_INLISIBLE,", "return (A_JOUR,"),
    ("une préversion installée est dite à jour",
     "if suffixe and PREVERSION_RE.match(suffixe):", "if False:"),
    ("un dépôt introuvable est dit à jour",
     '"etat": DEPOT_INTROUVABLE,', '"etat": A_JOUR,'),
    ("des versions lues et des avis non lus donnent à jour",
     "if etat in ETATS_ETABLIS and etat_avis != \"ok\":", "if False:"),
    ("un avis du jour du relevé est écarté",
     "if jour >= date_releve:", "if jour > date_releve:"),
    ("une préversion publiée compte dans le retard",
     "if reponse.get(\"draft\") or reponse.get(\"prerelease\"):", "if False:"),
    ("le compte du retard est nul",
     "compte = sum(1 for item in publiees if comparer(item[0], installee) > 0)",
     "compte = 0"),
    ("la dernière publiée est la première de la liste",
     "plus_recente = max(publiees, key=lambda item: item[0])",
     "plus_recente = publiees[0]"),
    ("un inventaire vide passe",
     "if not lignes:", "if False:"),
    ("une colonne requise manquante passe",
     "if manquantes:", "if False:"),
    ("une ligne plus large que l'en-tête passe",
     "if brut.get(None):", "if False:"),
    ("le vertical d'un nom n'est pas échappé",
     '.replace("|", "\\\\|")', '.replace("|", "")'),
    ("un état inconnu ne sort pas en 3",
     "if inconnus:", "if False:"),
    ("une version égale à la publiée n'est pas à jour",
     "elif comparer(installee, plus_recente[0]) == 0:", "elif False:"),
    ("un dépôt introuvable devient une réponse absente",
     "if isinstance(charge, dict) and \"__erreur__\" in charge:", "if False:"),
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
