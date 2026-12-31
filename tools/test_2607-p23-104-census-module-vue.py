#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du census « module -> page -> vue -> fichier servi » (P23-104, #2607) — std-lib, hors ligne.

    python tools/test_2607-p23-104-census-module-vue.py

POURQUOI CE FICHIER EXISTE. `tools/2607-p23-104-census-module-vue.py` établit le lien
entre un module DNN et la vue `.cshtml` qu'il rend. Ce lien vit en base : le relevé est
fait sur le poste qui sert le site, l'analyse est faite ici, hors ligne. Sans contrat,
l'outil pourrait rendre un tableau propre et faux — les deux pièges mesurés le 30/12/2026
sont chacun arrivé pendant l'écriture (un GUID de gabarit n'est pas unique ; un module se
reconnaît à sa définition, pas à ses réglages).

CE QUI EST ÉPINGLÉ :
  1. le périmètre est la DÉFINITION 2sxc du module, pas la présence d'un réglage : un
     module sans réglage est compté, avec ses poses, et son lien est non mesurable ;
  2. un réglage 2sxc porté par un module dont la définition n'est pas dans le relevé est
     NOMMÉ (`reglages_hors_definition`), jamais fondu dans la ligne d'un autre ;
  3. le gabarit est cherché par (GUID, application DU GROUPE DE CONTENU) : le même GUID
     est porté par une entité de chaque génération d'application ;
  4. l'application d'un module est départagée par la zone de l'application de son groupe
     de contenu, pas par le nom seul (un nom est porté par une application par zone) ;
  5. le dossier servi est celui de l'APPLICATION DU GABARIT, l'entité « fantôme » écartée ;
  6. une pose supprimée, ou une pose sur une page supprimée, n'est pas une vue servie ;
  7. les liens non mesurables (ni réglage, ni groupe, groupe absent ou ambigu, gabarit
     absent ou porté ailleurs, dossier absent) sont NOMMÉS — une absence de fichier est
     un état distinct, jamais la conclusion d'un lien impossible à établir ;
  8. la portée statique suit les inclusions (`Html.Partial`, `Html.RenderPartial`,
     `RenderPage`), sans tenir compte de la casse, et nomme ce qu'elle ne résout pas ;
  9. les vues servies se partagent en trois blocs disjoints qui s'additionnent ;
 10. la garde SQL refuse toute écriture, l'inventaire refuse d'écrire dans l'arbre servi,
     et un relevé vide ou incomplet sort en 2 ou en 1 — jamais en 0 ;
 11. les chiffres de la fiche sont ANCRÉS sur le relevé committé, et chacun bouge quand
     le fait qu'il mesure bouge (contrôle inverse sur une copie du relevé);
 12. un nom de vue qui porte un barre verticale (« Text | image 2:1 », mesuré le
     30/12/2026) est ÉCHAPPÉ dans la table : il ne coupe pas la cellule en deux.

Le test 15 et 16 lisent `docs/dnn/releve-2607-census-module-vue-2026-12-30/` : c'est une
pièce du dépôt, son absence est un échec, pas un saut.

    python tools/test_2607-p23-104-census-module-vue.py --mutants

CONTROLE INVERSE COTE OUTIL. Rejouer les commandes de l'auteur ne montre que ce qu'il a
vu : `--mutants` désactive une règle à la fois — le périmètre, la recherche du gabarit,
l'exclusion du fantôme, la casse, une garde — sur une COPIE EN MEMOIRE de l'outil (le
fichier du dépôt n'est jamais écrit), rejoue tout le banc et exige qu'il rougisse. Un
mutant n'est crédité tué que si le banc est vert sur l'outil sain ; un mutant dont le
texte n'est pas trouvé exactement une fois est MAL FORME, jamais ignoré.
"""
import collections
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import shutil
import sys
import tempfile
import types
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
TOOL = HERE / "2607-p23-104-census-module-vue.py"
RELEVE = REPO / "docs" / "dnn" / "releve-2607-census-module-vue-2026-12-30"

_spec = importlib.util.spec_from_file_location("census_module_vue", TOOL)
census = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(census)

LIEE, ABSENTE, NON_MESURABLE = census.LIEE, census.ABSENTE, census.NON_MESURABLE
TOUS = census.RELEVE_ORDRE + (census.SERVI,)

# ---------------------------------------------------------------- le monde de référence
# Les valeurs sont des chaînes : le lecteur de la base rend tout en chaîne.

APP_NOM = "22222222-2222-2222-2222-222222222222"      # porté par les applications 2 et 3
APP_FANTOME = "44444444-4444-4444-4444-444444444444"  # l'application 4, sans dossier servi

TABLES = {
    "reglages": [
        {"module_id": "10", "setting_name": "TsDynDataContentGroup", "setting_value": "g1"},
        {"module_id": "20", "setting_name": "TsDynDataApp", "setting_value": APP_NOM},
        {"module_id": "20", "setting_name": "TsDynDataContentGroup", "setting_value": "g2"},
        {"module_id": "50", "setting_name": "TsDynDataContentGroup", "setting_value": "g3"},
        {"module_id": "60", "setting_name": "TsDynDataContentGroup", "setting_value": "g4"},
        {"module_id": "70", "setting_name": "TsDynDataContentGroup", "setting_value": "g5"},
        {"module_id": "80", "setting_name": "TsDynDataContentGroup", "setting_value": "g-absent"},
        {"module_id": "90", "setting_name": "TsDynDataContentGroup", "setting_value": "g1"},
        {"module_id": "91", "setting_name": "TsDynDataContentGroup", "setting_value": "g6"},
    ],
    "modules": [
        {"module_id": "10", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "20", "definition_name": "App", "definition_key": "2sxc-app",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "30", "definition_name": "App", "definition_key": "2sxc-app",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "40", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "50", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "60", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "70", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "80", "definition_name": "App", "definition_key": "2sxc-app",
         "portal_id": "1", "is_deleted": "0"},
        {"module_id": "91", "definition_name": "Content", "definition_key": "2sxc",
         "portal_id": "1", "is_deleted": "0"},
    ],
    "poses": [
        {"tab_module_id": "1", "tab_id": "100", "module_id": "10", "module_title": "Accueil",
         "is_deleted": "0"},
        {"tab_module_id": "2", "tab_id": "102", "module_id": "10", "module_title": "Accueil",
         "is_deleted": "0"},
        {"tab_module_id": "3", "tab_id": "100", "module_id": "20", "module_title": "App",
         "is_deleted": "0"},
        {"tab_module_id": "4", "tab_id": "100", "module_id": "30",
         "module_title": "App sans reglage", "is_deleted": "0"},
        {"tab_module_id": "5", "tab_id": "101", "module_id": "40",
         "module_title": "Content sans reglage", "is_deleted": "1"},
        {"tab_module_id": "6", "tab_id": "100", "module_id": "50",
         "module_title": "Gabarit ailleurs", "is_deleted": "0"},
        {"tab_module_id": "7", "tab_id": "100", "module_id": "60", "module_title": "Vue absente",
         "is_deleted": "0"},
        {"tab_module_id": "8", "tab_id": "100", "module_id": "70", "module_title": "Fantome",
         "is_deleted": "0"},
        {"tab_module_id": "9", "tab_id": "100", "module_id": "80", "module_title": "Groupe absent",
         "is_deleted": "0"},
        {"tab_module_id": "10", "tab_id": "100", "module_id": "90",
         "module_title": "Definition inconnue", "is_deleted": "0"},
        {"tab_module_id": "11", "tab_id": "100", "module_id": "91", "module_title": "Groupe ambigu",
         "is_deleted": "0"},
    ],
    "onglets": [
        {"tab_id": "100", "tab_name": "Accueil", "tab_path": "", "is_deleted": "0"},
        {"tab_id": "101", "tab_name": "Ancienne", "tab_path": "", "is_deleted": "0"},
        {"tab_id": "102", "tab_name": "Supprimee", "tab_path": "", "is_deleted": "1"},
    ],
    "applications": [
        {"app_id": "1", "zone_id": "3", "app_name": "11111111-1111-1111-1111-111111111111"},
        {"app_id": "2", "zone_id": "2", "app_name": APP_NOM},
        {"app_id": "3", "zone_id": "3", "app_name": APP_NOM},
        {"app_id": "4", "zone_id": "3", "app_name": APP_FANTOME},
    ],
    "entites-application": [
        {"entity_id": "900", "app_id": "1", "entity_guid": "e900", "folder": "Content"},
        {"entity_id": "901", "app_id": "2", "entity_guid": "e901", "folder": "Accordion"},
        # L'entité fantôme de l'application 3 : son dossier est le nom de l'application.
        {"entity_id": "902", "app_id": "3", "entity_guid": "e902", "folder": APP_NOM},
        {"entity_id": "903", "app_id": "3", "entity_guid": "e903", "folder": "Accordion"},
        {"entity_id": "904", "app_id": "4", "entity_guid": "e904", "folder": APP_FANTOME},
    ],
    "groupes-contenu": [
        {"content_group_id": "500", "app_id": "1", "content_group_guid": "g1", "template_guid": "t1"},
        {"content_group_id": "501", "app_id": "3", "content_group_guid": "g2", "template_guid": "t2"},
        {"content_group_id": "502", "app_id": "1", "content_group_guid": "g3", "template_guid": "t3"},
        {"content_group_id": "503", "app_id": "1", "content_group_guid": "g4", "template_guid": "t5"},
        {"content_group_id": "504", "app_id": "4", "content_group_guid": "g5", "template_guid": "t6"},
        {"content_group_id": "505", "app_id": "1", "content_group_guid": "g6", "template_guid": "t1"},
        {"content_group_id": "506", "app_id": "1", "content_group_guid": "g6", "template_guid": "t1"},
    ],
    "contenus-groupe": [
        {"content_group_id": "500", "content_guid": "c1"},
        {"content_group_id": "501", "content_guid": "c2"},
    ],
    # `t2` est porté par une entité de l'application 2 (ancienne génération) et une de
    # l'application 3 : le chemin n'est pas le même.
    "vues": [
        {"entity_id": "700", "app_id": "1", "entity_guid": "t1", "view_name": "Text",
         "view_path": "bs4/Content/_Text.cshtml"},
        {"entity_id": "701", "app_id": "2", "entity_guid": "t2", "view_name": "Accordion",
         "view_path": "_Old.cshtml"},
        {"entity_id": "702", "app_id": "3", "entity_guid": "t2", "view_name": "Accordion",
         "view_path": "bs5/_Accordion.cshtml"},
        {"entity_id": "703", "app_id": "2", "entity_guid": "t3", "view_name": "Elsewhere",
         "view_path": "_Elsewhere.cshtml"},
        {"entity_id": "704", "app_id": "1", "entity_guid": "t5", "view_name": "Absent",
         "view_path": "bs4/Content/_Absent.cshtml"},
        {"entity_id": "705", "app_id": "4", "entity_guid": "t6", "view_name": "Fantome",
         "view_path": "_Fantome.cshtml"},
    ],
    "servi": [
        {"path": "Content/bs4/Content/_Text.cshtml", "size": "10", "sha256": "a", "api": "Razor12",
         "inclus": ["../shared/_Assets.cshtml", "../shared/_Missing.cshtml"]},
        {"path": "Content/bs4/shared/_Assets.cshtml", "size": "10", "sha256": "b",
         "api": "Razor12", "inclus": []},
        {"path": "Accordion/bs5/_Accordion.cshtml", "size": "10", "sha256": "c", "api": "Razor12",
         "inclus": ["./_PART.cshtml"]},
        {"path": "Accordion/bs5/_Part.cshtml", "size": "10", "sha256": "d", "api": "Razor12",
         "inclus": []},
        {"path": "Accordion/_Old.cshtml", "size": "10", "sha256": "e", "api": "Razor12", "inclus": []},
    ],
}


def ecrire_releve(dossier, monde, **remplacements):
    """Écrit les dix rangées d'un relevé ; une rangée nommée remplace celle du monde."""
    dossier = pathlib.Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    for nom in TOUS:
        with open(dossier / (nom + ".jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for ligne in remplacements.get(nom, monde[nom]):
                fh.write(json.dumps(ligne, ensure_ascii=False, sort_keys=True) + "\n")
    return dossier


def lire_releve(dossier):
    """Les dix rangées d'un relevé écrit, en dictionnaire de listes."""
    dossier = pathlib.Path(dossier)
    return {nom: census.lire_rangees(dossier / (nom + ".jsonl")) for nom in TOUS}


def recenser(monde=None, **remplacements):
    dossier = ecrire_releve(tempfile.mkdtemp(prefix="census-"), monde or TABLES, **remplacements)
    try:
        return census.recenser(census.charger_releve(dossier))
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


def modules_par_id(rec):
    return {m["module_id"]: m for m in rec["modules"]}


# ---------------------------------------------------------------- les règles

class ReglesDuCensus(unittest.TestCase):
    def test_01_le_lien_module_vue_est_etabli(self):
        rec = recenser()
        m = modules_par_id(rec)
        self.assertEqual(m[10]["etat"], LIEE)
        self.assertEqual(m[10]["fichier_servi"], "Content/bs4/Content/_Text.cshtml")
        self.assertEqual(m[10]["api"], "Razor12")
        self.assertEqual(m[10]["dossier"], "Content")
        self.assertEqual(m[10]["vue"], "Text")
        self.assertEqual(m[10]["contenus"], 1)
        self.assertEqual(m[20]["etat"], LIEE)
        self.assertEqual(m[20]["fichier_servi"], "Accordion/bs5/_Accordion.cshtml")

    def test_02_le_gabarit_est_celui_de_l_application_du_groupe(self):
        # Contrôle inverse du piège n° 3 : cherché par son GUID seul, `t2` désigne deux
        # entités ; c'est l'application du groupe de contenu (3) qui départage.
        rec = recenser()
        m = modules_par_id(rec)
        self.assertEqual(m[20]["app_groupe"], 3)
        self.assertEqual(m[20]["app_vue"], 3)
        self.assertNotEqual(m[20]["chemin_vue"], "_Old.cshtml")
        # Le module d'application porte un nom partagé par deux zones : la zone du groupe
        # tranche (piège n° 4).
        self.assertEqual(m[20]["app_module"], 3)
        self.assertEqual(m[20]["app_module_candidates"], [2, 3])

    def test_03_le_perimetre_est_la_definition_pas_le_reglage(self):
        rec = recenser()
        m = modules_par_id(rec)
        # Huit modules de définition 2sxc, plus un réglage sans définition : neuf lignes.
        self.assertEqual(sorted(m), [10, 20, 30, 40, 50, 60, 70, 80, 90, 91])
        # Le module 30 ne porte aucun réglage, et il est posé sur une page vivante.
        self.assertEqual(m[30]["reglages"], [])
        self.assertEqual(m[30]["etat"], NON_MESURABLE)
        self.assertIn("aucun reglage", m[30]["raison"])
        self.assertEqual(m[30]["poses_actives"], 1)
        # Le module 40 n'a qu'une pose supprimée.
        self.assertEqual(m[40]["poses_actives"], 0)
        self.assertEqual(m[40]["poses_supprimees"], 1)
        # Un réglage 2sxc sur un module sans définition 2sxc dans le relevé : nommé.
        self.assertEqual(rec["reglages_hors_definition"], [90])
        self.assertEqual(m[90]["etat"], NON_MESURABLE)
        self.assertIn("definition", m[90]["raison"])
        self.assertEqual(m[90]["fichier_servi"], "")

    def test_04_une_pose_supprimee_ou_une_page_supprimee_ne_sert_pas(self):
        rec = recenser()
        m = modules_par_id(rec)
        # Le module 10 est posé sur une page vivante ET sur une page supprimée.
        self.assertEqual(m[10]["poses_actives"], 1)
        self.assertEqual(m[10]["poses_supprimees"], 1)
        self.assertEqual(m[10]["pages"], ["Accueil"])
        # Une vue liée à un module sans pose active n'est pas rendue : elle est comptée à part.
        vue = "Content/bs4/Content/_Text.cshtml"
        rec2 = recenser(poses=[p for p in TABLES["poses"] if p["tab_id"] != "100"
                               or p["module_id"] != "10"])
        self.assertNotIn(vue, rec2["vues_rendues"])
        self.assertEqual(rec2["vues_liees_sans_pose_active"], {vue: [10]})
        # Une vue liée à un module posé ET à un module sans pose est rendue, comptée une fois.
        self.assertIn(vue, rec["vues_rendues"])
        self.assertNotIn(vue, rec["vues_liees_sans_pose_active"])

    def test_05_les_liens_non_mesurables_sont_nommes(self):
        rec = recenser()
        m = modules_par_id(rec)
        attendus = {
            80: "n'est pas dans la base",              # groupe de contenu absent
            91: "ambigu",                              # groupe porté par deux entités
            50: "application du groupe",               # gabarit porté par une autre application
            70: "dossier servi",                       # application du gabarit sans dossier
        }
        for module_id, motif in attendus.items():
            self.assertEqual(m[module_id]["etat"], NON_MESURABLE, module_id)
            self.assertIn(motif, m[module_id]["raison"], module_id)
            self.assertEqual(m[module_id]["fichier_servi"], "", module_id)
        # Le gabarit dont personne ne dispose : nommé lui aussi. Copie profonde des
        # rangées : le monde de référence est partagé par tous les tests.
        groupes = [dict(g) for g in TABLES["groupes-contenu"]]
        groupes[2]["template_guid"] = "t-personne"
        m2 = modules_par_id(recenser(**{"groupes-contenu": groupes}))
        self.assertEqual(m2[50]["etat"], NON_MESURABLE)
        self.assertIn("n'est pas dans la base", m2[50]["raison"])
        # Contrôle inverse : une vue ABSENTE de l'arbre est un autre état, pas celui-là.
        self.assertEqual(m[60]["etat"], ABSENTE)
        self.assertIn("arbre servi", m[60]["raison"])
        self.assertEqual({i for i, x in m.items() if x["etat"] == ABSENTE}, {60})

    def test_06_le_fantome_d_application_est_ecarte(self):
        entites = TABLES["entites-application"]
        self.assertEqual(census.dossiers_de_app(3, APP_NOM, entites), ["Accordion"])
        self.assertEqual(census.dossiers_de_app(4, APP_FANTOME, entites), [])
        # Deux dossiers servis pour une même application : le lien n'est pas mesurable.
        deux = entites + [{"entity_id": "905", "app_id": "1", "entity_guid": "e905",
                           "folder": "Content-bs5"}]
        self.assertEqual(census.dossiers_de_app(1, "1111", deux), ["Content", "Content-bs5"])
        m = modules_par_id(recenser(**{"entites-application": deux}))
        self.assertEqual(m[10]["etat"], NON_MESURABLE)
        self.assertIn("ambigu", m[10]["raison"])

    def test_07_la_portee_statique_suit_les_inclusions(self):
        rec = recenser()
        portee = rec["portee_statique"]
        self.assertEqual(sorted(portee["vues"]), [
            "Accordion/bs5/_Accordion.cshtml",
            "Accordion/bs5/_Part.cshtml",
            "Content/bs4/Content/_Text.cshtml",
            "Content/bs4/shared/_Assets.cshtml",
        ])
        # L'inclusion écrite `_PART.cshtml` est résolue sans casse, et le chemin du disque
        # est celui qui est gardé.
        self.assertIn("Accordion/bs5/_Part.cshtml", portee["vues"])
        self.assertNotIn("Accordion/bs5/_PART.cshtml", portee["vues"])
        # Ce qui n'est pas résolu est nommé, pas abandonné.
        self.assertEqual(portee["inclusions_non_resolues"],
                         [{"source": "Content/bs4/Content/_Text.cshtml",
                           "include": "../shared/_Missing.cshtml"}])
        self.assertEqual(portee["apis"], {"Razor12": 4})
        # Contrôle inverse : sur une recherche à la casse exacte, `_PART.cshtml` ne serait
        # pas trouvé — le défaut que la recherche sans casse corrige (mesuré le 30/12/2026 :
        # 17 inclusions non résolues avant la correction, 0 après).
        index = {s["path"].casefold(): s for s in TABLES["servi"]}
        self.assertNotIn("Accordion/bs5/_PART.cshtml", index)
        self.assertIn("Accordion/bs5/_PART.cshtml".casefold(), index)

    def test_08_la_partition_des_vues_servies_additionne(self):
        rec = recenser()
        self.assertEqual(rec["vues_servies"], 5)
        self.assertEqual(len(rec["vues_rendues"]) + len(rec["vues_liees_sans_pose_active"])
                         + len(rec["vues_servies_sans_module"]), rec["vues_servies"])
        self.assertEqual(sorted(rec["vues_rendues"]),
                         ["Accordion/bs5/_Accordion.cshtml", "Content/bs4/Content/_Text.cshtml"])
        self.assertEqual(rec["vues_rendues"]["Accordion/bs5/_Accordion.cshtml"], [20])
        self.assertEqual(sorted(rec["vues_servies_sans_module"]), [
            "Accordion/_Old.cshtml", "Accordion/bs5/_Part.cshtml",
            "Content/bs4/shared/_Assets.cshtml"])

    def test_09_les_titres_sont_relus_comme_un_visiteur_les_lis(self):
        poses = [dict(p) for p in TABLES["poses"]]
        poses[0]["module_title"] = "Version &quot;Print and Play&quot;"
        m = modules_par_id(recenser(poses=poses))
        self.assertIn('Version "Print and Play"', m[10]["titres"])

    def test_10_l_affichage_porte_les_comptes(self):
        dossier = ecrire_releve(tempfile.mkdtemp(prefix="census-aff-"), TABLES)
        try:
            sortie = io.StringIO()
            with contextlib.redirect_stdout(sortie):
                code = census.main(["census", "--releves", str(dossier)])
            texte = sortie.getvalue()
        finally:
            shutil.rmtree(dossier, ignore_errors=True)
        self.assertEqual(code, 0)
        self.assertIn("10 (8 portent un reglage 2sxc, 2 n'en portent aucun)", texte)
        self.assertIn("poses sur une page active : 9 ; sans pose active : 1", texte)
        self.assertIn("2 liee(s), 1 absente(s), 7 non mesurable(s)", texte)
        self.assertIn("vues servies : 5 = rendues par un module pose : 2, liees a un module "
                      "sans pose active : 0, sans module : 3", texte)
        self.assertIn("VUES ABSENTES DE L'ARBRE SERVI (1)", texte)
        self.assertIn("REGLAGES 2SXC SUR UN MODULE D'AUTRE DEFINITION (attendu : aucun) : 90",
                      texte)
        # L'application sans dossier servi et celle au dossier ambigu sont deux cas nommés.
        self.assertIn("app 4 (sans dossier servi)", texte)
        self.assertIn("- module 50 : le gabarit n'est pas dans l'application du groupe (porteur : app 2)", texte)
        self.assertIn("- module 70 : l'application du gabarit n'a aucun dossier servi", texte)

    def test_10b_le_nom_de_vue_avec_un_barre_verticale_ne_coupe_pas_la_table(self):
        # Un nom de vue peut contenir un barre verticale (« Text | image 2:1 », mesure
        # sur le relevé commite) : non echappe, il coupe la cellule en deux.
        vues = [dict(v) for v in TABLES["vues"]]
        vues[0]["view_name"] = "Text | image 2:1"
        sortie = io.StringIO()
        census.afficher(recenser(vues=vues), sortie=sortie)
        lignes = [l for l in sortie.getvalue().splitlines() if l.startswith("| 10 ")]
        self.assertEqual(len(lignes), 1)
        self.assertIn("Text \\| image 2:1", lignes[0])
        # Neuf colonnes : le nom de la vue n'en ajoute aucune.
        self.assertEqual(len(lignes[0].split(" | ")), 9)


# ---------------------------------------------------------------- gardes et codes de sortie

class GardesEtCodesDeSortie(unittest.TestCase):
    def lancer(self, *arguments):
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = census.main(list(arguments))
        return code, sortie.getvalue()

    def test_11_un_releve_vide_sort_en_2_et_un_releve_incomplet_en_1(self):
        vide = {nom: [] for nom in TOUS}
        dossier = ecrire_releve(tempfile.mkdtemp(prefix="census-vide-"), vide)
        try:
            code, texte = self.lancer("census", "--releves", str(dossier))
            self.assertEqual((code, "RIEN A MESURER" in texte), (2, True))
            # Une rangée manquante est une erreur, pas un zéro.
            (dossier / "poses.jsonl").unlink()
            code, texte = self.lancer("census", "--releves", str(dossier))
            self.assertEqual((code, "rangee manquante" in texte), (1, True))
            # Une rangée illisible, une colonne absente, un dossier introuvable : idem.
            (dossier / "poses.jsonl").write_text("{pas du json\n", encoding="utf-8")
            self.assertEqual(self.lancer("census", "--releves", str(dossier))[0], 1)
            (dossier / "poses.jsonl").write_text('{"module_id": "10"}\n', encoding="utf-8")
            code, texte = self.lancer("census", "--releves", str(dossier))
            self.assertEqual((code, "colonne(s) manquante(s)" in texte), (1, True))
            self.assertEqual(self.lancer("census", "--releves", str(dossier / "absent"))[0], 1)
        finally:
            shutil.rmtree(dossier, ignore_errors=True)

    def test_12_compare_dit_si_deux_releves_differerent(self):
        a = ecrire_releve(tempfile.mkdtemp(prefix="census-a-"), TABLES)
        b = ecrire_releve(tempfile.mkdtemp(prefix="census-b-"), TABLES)
        try:
            code, texte = self.lancer("compare", "--a", str(a), "--b", str(b))
            self.assertEqual((code, "IDENTIQUE" in texte), (0, True))
            # Une ligne de moins côté B : les relevés diffèrent, sur la rangée nommée.
            lignes = (b / "servi.jsonl").read_text(encoding="utf-8").splitlines()
            (b / "servi.jsonl").write_text("\n".join(lignes[:-1]) + "\n",
                                           encoding="utf-8", newline="\n")
            code, texte = self.lancer("compare", "--a", str(a), "--b", str(b))
            self.assertEqual(code, 3)
            self.assertIn("DIFFERENT", texte)
            self.assertIn("servi : 5 ligne(s) en A, 4 en B", texte)
            # Une rangée absente est une erreur, pas une différence.
            (b / "vues.jsonl").unlink()
            self.assertEqual(self.lancer("compare", "--a", str(a), "--b", str(b))[0], 1)
        finally:
            shutil.rmtree(a, ignore_errors=True)
            shutil.rmtree(b, ignore_errors=True)

    def test_13_la_garde_sql_refuse_toute_ecriture(self):
        # Chaque instruction émise passe la garde : le `sql` de l'outil est jouable tel quel.
        for nom, sql, _colonnes in census.REQUETES:
            self.assertEqual(census.controler_select(sql), sql.strip(), nom)
        self.assertEqual(len(census.REQUETES), 9)
        self.assertEqual(census.RELEVE_ORDRE, tuple(nom for nom, _sql, _c in census.REQUETES))
        refuses = [
            "DELETE FROM Modules",
            "UPDATE Modules SET IsDeleted = 1",
            "INSERT INTO Modules VALUES (1)",
            "SELECT * FROM Modules INTO x",
            "SELECT 1; SELECT 2",
            "SELECT 1 -- un commentaire",
            "SELECT * FROM Modules /* en ligne */",
            "SELECT * FROM OPENROWSET(x)",
            "WITH x AS (SELECT 1) SELECT * FROM x",
            # Ni un mot interdit, ni un SELECT : sans le controle du debut, elle passerait.
            "SHOW DATABASES",
            "PRINT 'x'",
        ]
        for sql in refuses:
            with self.assertRaises(ValueError, msg=sql):
                census.controler_select(sql)
        # Contrôle inverse : ce que la garde laisse passer est bien une lecture.
        self.assertEqual(census.controler_select("select ModuleID from Modules"), "select ModuleID from Modules")

    def test_14_l_inventaire_refuse_d_ecrire_dans_l_arbre_servi(self):
        racine = pathlib.Path(tempfile.mkdtemp(prefix="census-arbre-"))
        ailleurs = pathlib.Path(tempfile.mkdtemp(prefix="census-sortie-"))
        try:
            (racine / "App").mkdir()
            contenu = b"@inherits Custom.Hybrid.Razor12\r\n@Html.Partial(\"./_Part.cshtml\")\r\n"
            (racine / "App" / "_Vue.cshtml").write_bytes(contenu)
            (racine / "App" / "_Part.cshtml").write_bytes(b"@inherits Custom.Hybrid.Razor14\n")
            (racine / "App" / "sans-heritage.cshtml").write_bytes(b"rien\n")
            (racine / "App" / "lisez-moi.txt").write_bytes(b"pas une vue\n")
            with self.assertRaises(ValueError):
                census.inventaire(str(racine), str(racine / "servi.jsonl"))
            with self.assertRaises(ValueError):
                census.inventaire(str(racine / "absent"), str(ailleurs / "servi.jsonl"))
            self.assertFalse((racine / "servi.jsonl").exists())
            # Hors de l'arbre : une rangée par vue `.cshtml`, rien d'autre, arbre intact.
            sortie = ailleurs / "servi.jsonl"
            with contextlib.redirect_stdout(io.StringIO()) as flux:
                self.assertEqual(census.inventaire(str(racine), str(sortie)), 0)
            self.assertIn("vues inventoriees : 3", flux.getvalue())
            par_chemin = {l["path"]: l for l in census.lire_rangees(sortie)}
            self.assertEqual(sorted(par_chemin), ["App/_Part.cshtml", "App/_Vue.cshtml",
                                                  "App/sans-heritage.cshtml"])
            self.assertEqual(par_chemin["App/_Vue.cshtml"]["api"], "Razor12")
            self.assertEqual(par_chemin["App/_Part.cshtml"]["api"], "Razor14")
            self.assertEqual(par_chemin["App/sans-heritage.cshtml"]["api"], "")
            self.assertEqual(par_chemin["App/_Vue.cshtml"]["inclus"], ["./_Part.cshtml"])
            self.assertEqual(par_chemin["App/_Vue.cshtml"]["size"], len(contenu))
            self.assertEqual(par_chemin["App/_Vue.cshtml"]["sha256"],
                             hashlib.sha256(contenu).hexdigest())
            self.assertEqual(sorted(p.name for p in (racine / "App").iterdir()),
                             ["_Part.cshtml", "_Vue.cshtml", "lisez-moi.txt", "sans-heritage.cshtml"])
        finally:
            shutil.rmtree(racine, ignore_errors=True)
            shutil.rmtree(ailleurs, ignore_errors=True)


# ---------------------------------------------------------------- ancrage sur le relevé committé

class AncrageSurLeReleveCommite(unittest.TestCase):
    """Les chiffres de la fiche sont ceux du relevé committé — et ils en dépendent."""

    @classmethod
    def setUpClass(cls):
        if not (RELEVE / "servi.jsonl").is_file():
            raise AssertionError("relevé committé absent : %s" % RELEVE)
        cls.monde = lire_releve(RELEVE)
        cls.rec = census.recenser(census.charger_releve(RELEVE))

    def test_15_les_chiffres_annonces(self):
        rec = self.rec
        m = modules_par_id(rec)
        lignes = rec["modules"]
        poses = [x for x in lignes if x["poses_actives"] and not x["module_supprime"]]
        # 35 modules de définition 2sxc, 28 portent un réglage, 15 sont posés sur une page active.
        self.assertEqual(len(lignes), 35)
        self.assertEqual(sum(1 for x in lignes if x["reglages"]), 28)
        self.assertEqual(len(poses), 15)
        etats = [x["etat"] for x in lignes]
        self.assertEqual((etats.count(LIEE), etats.count(ABSENTE), etats.count(NON_MESURABLE)),
                         (22, 0, 13))
        self.assertEqual(rec["reglages_hors_definition"], [])
        # 256 vues servies = 8 rendues + 2 liées à aucun module posé + 246 sans module.
        self.assertEqual(rec["vues_servies"], 256)
        self.assertEqual((len(rec["vues_rendues"]), len(rec["vues_liees_sans_pose_active"]),
                          len(rec["vues_servies_sans_module"])), (8, 2, 246))
        self.assertEqual(sorted(rec["vues_rendues"]), [
            "Accordion4/bs5/_Accordion.cshtml",
            "Argumentum/_RulesExplorer_RuleList.cshtml",
            "Content/bs4/Content/_Text and Image.cshtml",
            "Content/bs4/Content/_Text only.cshtml",
            "Content/bs4/Content/_Title only.cshtml",
            "Content/bs4/Link/_List of image-links.cshtml",
            "News5/bs4/_List.cshtml",
            "QrCode2/_QRCode.cshtml",
        ])
        api_des = lambda chemin: sorted(x["api"] for x in poses if x["fichier_servi"] == chemin)
        self.assertEqual({chemin: api_des(chemin) for chemin in rec["vues_rendues"]}, {
            "Accordion4/bs5/_Accordion.cshtml": ["Razor12", "Razor12"],
            "Argumentum/_RulesExplorer_RuleList.cshtml": ["Razor14"],
            "Content/bs4/Content/_Text and Image.cshtml": ["Razor12", "Razor12"],
            "Content/bs4/Content/_Text only.cshtml": ["Razor12"] * 3,
            "Content/bs4/Content/_Title only.cshtml": ["Razor12"],
            "Content/bs4/Link/_List of image-links.cshtml": ["Razor12"],
            "News5/bs4/_List.cshtml": ["Razor12", "Razor12"],
            "QrCode2/_QRCode.cshtml": ["Razor12"],
        })
        self.assertEqual(rec["vues_rendues"]["Accordion4/bs5/_Accordion.cshtml"], [578, 600])
        self.assertEqual(rec["vues_rendues"]["Argumentum/_RulesExplorer_RuleList.cshtml"], [602])
        # Les deux modules posés dont le lien n'est pas mesurable sont nommés.
        sans_vue = [x["module_id"] for x in poses if x["etat"] != LIEE]
        self.assertEqual(sans_vue, [597, 629])
        self.assertIn("aucun groupe de contenu", m[597]["raison"])
        self.assertIn("aucun reglage", m[629]["raison"])
        # La portée statique : huit vues d'entrée, dix inclusions, rien d'irrésolu.
        portee = rec["portee_statique"]
        self.assertEqual(len(portee["vues"]), 18)
        self.assertEqual(portee["apis"], {"Razor12": 17, "Razor14": 1})
        self.assertEqual(portee["inclusions_non_resolues"], [])
        # Les deux pièges sont réels dans CE relevé : sans eux, les règles seraient vides.
        porteurs = collections.Counter(v["entity_guid"].casefold() for v in self.monde["vues"])
        self.assertEqual(sum(1 for n in porteurs.values() if n > 1), 81)
        self.assertTrue(any(not x["reglages"] for x in lignes))
        # L'arbre : 226 Razor12, 28 Razor14, 2 sans `@inherits`, 26 dossiers d'application.
        apis = collections.Counter(s["api"] or "" for s in self.monde["servi"])
        self.assertEqual(dict(apis), {"Razor12": 226, "Razor14": 28, "": 2})
        self.assertEqual(len({s["path"].split("/")[0] for s in self.monde["servi"]}), 26)

    def test_16_les_chiffres_bougent_avec_le_releve(self):
        """Contrôle inverse : chaque figure annoncée bouge quand le fait bouge."""
        monde = self.monde

        def muter(nom, garde):
            return [l for l in monde[nom] if garde(l)]

        dossier = pathlib.Path(tempfile.mkdtemp(prefix="census-ancre-"))
        try:
            # (a) la pose du module 602 disparaît : la vue Razor14 n'est plus rendue.
            ecrire_releve(dossier, monde,
                          poses=muter("poses", lambda l: str(l["module_id"]) != "602"))
            rec = census.recenser(census.charger_releve(dossier))
            self.assertNotIn("Argumentum/_RulesExplorer_RuleList.cshtml", rec["vues_rendues"])
            self.assertEqual(rec["portee_statique"]["apis"], {"Razor12": 17})

            # (b) les deux modules de l'accordéon n'ont plus de pose : la vue n'est plus rendue.
            ecrire_releve(dossier, monde,
                          poses=muter("poses", lambda l: str(l["module_id"]) not in ("578", "600")))
            rec = census.recenser(census.charger_releve(dossier))
            self.assertNotIn("Accordion4/bs5/_Accordion.cshtml", rec["vues_rendues"])
            self.assertEqual(rec["vues_liees_sans_pose_active"]["Accordion4/bs5/_Accordion.cshtml"],
                             [578, 600])
            self.assertEqual(len(rec["vues_rendues"]), 7)

            # (c) le gabarit de la vue Razor14 pointe sur un fichier absent : elle devient absente.
            vues = [dict(v, view_path="_RulesExplorer_PasLa.cshtml")
                    if v["view_path"] == "_RulesExplorer_RuleList.cshtml" else v
                    for v in monde["vues"]]
            ecrire_releve(dossier, monde, **{"vues": vues})
            rec = census.recenser(census.charger_releve(dossier))
            absentes = [x["module_id"] for x in rec["modules"] if x["etat"] == ABSENTE]
            self.assertEqual(absentes, [602])

            # (d) le module 602 perd son groupe de contenu : le lien n'est plus mesurable.
            ecrire_releve(dossier, monde, reglages=muter(
                "reglages", lambda l: not (str(l["module_id"]) == "602"
                                           and l["setting_name"] == "TsDynDataContentGroup")))
            rec = census.recenser(census.charger_releve(dossier))
            self.assertIn(602, [x["module_id"] for x in rec["modules"] if x["etat"] == NON_MESURABLE])
            self.assertNotIn("Argumentum/_RulesExplorer_RuleList.cshtml", rec["vues_rendues"])

            # (e) le périmètre : un module de définition 2sxc en moins dans le relevé.
            ecrire_releve(dossier, monde,
                          modules=muter("modules", lambda l: str(l["module_id"]) != "629"))
            rec = census.recenser(census.charger_releve(dossier))
            self.assertNotIn(629, modules_par_id(rec))

            # (f) cherché par son GUID seul, un gabarit désigne une vue d'une autre génération :
            #     le contrôle inverse du piège, sur une copie où l'application du groupe est
            #     celle d'une ancienne génération.
            groupes = [dict(g, app_id=str(min(int(v["app_id"]) for v in monde["vues"]
                                               if v["entity_guid"].casefold()
                                               == g["template_guid"].casefold())))
                       if g["content_group_guid"].casefold() in
                       {r["setting_value"].casefold() for r in monde["reglages"]
                        if str(r["module_id"]) in ("578", "600")} else g
                       for g in monde["groupes-contenu"]]
            ecrire_releve(dossier, monde, **{"groupes-contenu": groupes})
            rec = census.recenser(census.charger_releve(dossier))
            self.assertNotIn("Accordion4/bs5/_Accordion.cshtml", rec["vues_rendues"])
        finally:
            shutil.rmtree(dossier, ignore_errors=True)


# ---------------------------------------------------------------- contrôle inverse : les mutants

# (nom, texte a remplacer, texte de remplacement). Le texte a remplacer doit se trouver
# EXACTEMENT une fois dans l'outil : sinon le mutant est mal forme, et le banc le dit.
MUTANTS = (
    ("perimetre : seulement les modules portant un reglage",
     "sorted(set(modules) | set(reglages))", "sorted(reglages)"),
    ("perimetre : un reglage sans definition est perdu",
     "sorted(set(modules) | set(reglages))", "sorted(set(modules))"),
    ("un reglage 2sxc sans definition 2sxc est lie comme les autres",
     "        if module_id not in modules:", "        if False:"),
    ("un module sans reglage est traite comme un module sans groupe",
     "        elif not regl:", "        elif False:"),
    ("gabarit cherche par son GUID seul",
     "trouvees = vues.get((app_groupe, guid_vue), [])",
     "trouvees = [x for (_a, _g), ls in vues.items() if _g == guid_vue for x in ls]"),
    ("application du module non departagee par la zone",
     "    if len(candidats) > 1 and app_preferee is not None:", "    if False:"),
    ("entite fantome d'application conservee",
     "return sorted({d for d in candidats if d.casefold() != app_name.casefold()})",
     "return sorted({d for d in candidats})"),
    ("une pose supprimee est comptee active",
     'if en_booleen(pose.get("is_deleted"), "is_deleted") or', "if False or"),
    ("une pose sur une page supprimee est comptee active",
     '                    en_booleen(onglet.get("is_deleted"), "is_deleted"):',
     "                    False:"),
    ("une vue liee a un module pose et a un module sans pose est comptee deux fois",
     "    liees_non_posees = {k: v for k, v in liees_non_posees.items() if k not in rendues}",
     "    liees_non_posees = dict(liees_non_posees)"),
    ("une vue liee a un module SANS pose est comptee rendue",
     '        cible = ligne["fichier_servi"]\n'
     '        if ligne["poses_actives"] and not ligne["module_supprime"]:',
     '        cible = ligne["fichier_servi"]\n        if True:'),
    ("inclusions resolues a la casse exacte",
     "trouve = index.get(candidat.casefold())", "trouve = index.get(candidat)"),
    ("Razor14 non reconnu",
     '    if "razor14" in minuscule:', "    if False:"),
    ("un releve vide sort en 0", "    if not module_ids:", "    if False:"),
    ("garde SQL : separateurs et commentaires acceptes",
     '    if ";" in texte or "--" in texte or "/*" in texte:', "    if False:"),
    ("garde SQL : mots interdits acceptes",
     "    hit = INTERDITS.search(texte)", "    hit = None"),
    ("garde SQL : une instruction ne commençant pas par SELECT est acceptee",
     '    if not re.match(r"select\\s", texte, re.IGNORECASE):', "    if False:"),
    ("inventaire : la sortie peut etre dans l'arbre servi",
     "    if os.path.commonpath([racine, sortie]) == racine:", "    if False:"),
    ("booleen : la valeur 1 n'est plus vraie",
     '    if texte in ("true", "1"):', '    if texte in ("true",):'),
    ("affichage : le barre verticale d'un nom de vue n'est pas echappe",
     '.replace("|", "\\\\|")', '.replace("|", "")'),
)


def outil_mute(source, ancien, nouveau):
    """Une copie en memoire de l'outil, une regle desactivee."""
    if source.count(ancien) != 1:
        return None
    module = types.ModuleType("census_mutant")
    module.__file__ = str(TOOL)
    exec(compile(source.replace(ancien, nouveau), str(TOOL), "exec"), module.__dict__)
    return module


def banc_sous(outil):
    """Le banc entier, charge neuf, son outil remplace par `outil`."""
    spec = importlib.util.spec_from_file_location("census_banc_sous_mutant", __file__)
    banc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(banc)
    banc.census = outil
    banc.LIEE, banc.ABSENTE, banc.NON_MESURABLE = outil.LIEE, outil.ABSENTE, outil.NON_MESURABLE
    banc.TOUS = outil.RELEVE_ORDRE + (outil.SERVI,)
    return unittest.defaultTestLoader.loadTestsFromModule(banc)


def jouer(suite):
    with contextlib.redirect_stdout(io.StringIO()):
        resultat = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    rouges = [t.id().rsplit(".", 1)[-1] for t, _ in resultat.failures + resultat.errors]
    return resultat.wasSuccessful(), rouges


def campagne_des_mutants():
    source = TOOL.read_text(encoding="utf-8")
    sain, _ = jouer(banc_sous(census))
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
