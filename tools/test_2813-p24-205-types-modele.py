#!/usr/bin/env python3
r"""Suite de la garde des definitions de types 2sxc (#2813, P24-205) -- std-lib, hors ligne.

    python -I -X utf8 tools/test_2813-p24-205-types-modele.py             # la suite
    python -I -X utf8 tools/test_2813-p24-205-types-modele.py --mutants   # la batterie seule
    python -I -X utf8 tools/test_2813-p24-205-types-modele.py --contrat   # les comptes, pour la CI

CE QU'ELLE GARDE, ET POURQUOI ELLE EST SEPAREE DE L'AUTO-TEST.
`tools/2813-p24-205-types-modele.py --selftest` verifie ses fonctions internes sur une
base fictive qu'il construit lui-meme. Cette suite-ci prend l'outil par la LIGNE DE
COMMANDE, ne lit que ce qu'un operateur lirait (code de sortie, sortie standard et
d'erreur, fichiers), joue des documents ECRITS A LA MAIN dans la forme native de 2sxc,
et lit l'ordre des gestes dans le source (AST).

CE QUE L'AUTO-TEST NE PEUT PAS VOIR
  1. LE CABLAGE. L'auto-test teste `controle_forme`, pas l'endroit d'ou elle est
     appelee. Un appel retire -- plus de comparaison a `Entity.cs`, plus de clauses du
     grain -- passe son auto-test. Les cas de `Cablage` lisent le source.
  2. LE REFUS REEL. Chaque garde se prouve par un document qui DOIT etre refuse : un
     champ sans mode de saisie, un mode « unknown », un mode hors catalogue, un nom de
     type avec une espace, un nom de champ avec une espace, deux champs titre, un champ
     sans type, une metadonnee @All en desaccord avec le champ, un `Original` a
     plusieurs valeurs, un `Original` qui vise un autre type, un champ de version
     absent, un `Vote` sans version, un `FieldReport` sans ses cles, un champ d'Entity.cs
     que personne ne declare, une definition qui perd un champ attendu, une exclusion
     devenue obsolete, un `Entity.cs` illisible. Quatre refus de plus (P24-219) : une
     relation qui vise un autre type, une cible posee sur un champ qui n'en a pas par
     construction, le champ titre d'un type, l'identifiant lisible d'un type recree.
     Deux de plus apres la relecture de po-2023 (02/01) : un champ sans cible qui
     devient du texte -- la relation qui portait les blocs de la page a disparu, le
     champ reste --, et une relation ciblee qui devient du texte.
  3. LES DEUX CONTENUS. Le conteneur a un type (le format que l'install 2sxc 22 lit
     encore sur le disque) et le conteneur en bundle (le format que 2sxc 22 livre) sont
     acceptes tous les deux ; un type ecrit a la main est accepte comme celui du lane.
  4. LA MUTATION. Chaque mutant neutralise UNE garde. Le mutant est TUE quand le
     document que la garde refusait devient ACCEPTÉ : la garde etait bien ce qui le
     refusait, et elle a un temoin. Un mutant que rien ne tue -- le document reste
     refuse pour une autre raison -- est un constat contre la suite.

Aucun cas n'ouvre de connexion, n'ecrit dans le depot, n'atteint le site : le site n'est
atteint que par l'import, joue par une autre lane (A01-19).
"""

import ast
import concurrent.futures
import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
OUTIL = os.path.join(ICI, "2813-p24-205-types-modele.py")
DOSSIER_TYPES = os.path.join(
    RACINE, "Generation", "Converters", "Argumentum.AssetConverter", "Dnn2sxc", "ContentTypes"
)
FICHIER_ENTITY = os.path.join(
    RACINE, "Generation", "Converters", "Argumentum.AssetConverter", "Dnn2sxc", "Entity.cs"
)
DOSSIERS_BUNDLES = [
    os.path.join(RACINE, "DNNPlatform", "DesktopModules", "ToSic.Sxc", "App_Data", "system", "bundles"),
    os.path.join(RACINE, "DNNPlatform", "DesktopModules", "ToSIC_SexyContent", "App_Data", "system", "bundles"),
]
TYPES_ATTENDUS = ["Comment", "Fallacy", "FieldReport", "Scenario", "Virtue", "Vote"]
# Les quatre champs sans cible (P24-219) : la relation qui porte les blocs de la page,
# sur les trois types de fiches, et la version d'un vote. Sans cible ne veut pas dire
# sans relation (relecture de po-2023 du 02/01, avis d'ai-01).
SANS_CIBLE_TEMOIN = (
    ("Fallacy", "InnerContent"),
    ("Virtue", "InnerContent"),
    ("Scenario", "InnerContent"),
    ("Vote", "Version"),
)


def run_outil(*args, **kwargs):
    outil = kwargs.pop("outil", OUTIL)
    if kwargs:
        raise TypeError("arguments inattendus : %r" % kwargs)
    cmd = [sys.executable, "-I", "-X", "utf8", outil] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


class Fixture(object):
    """Une copie jetable des definitions du depot et de `Entity.cs`."""

    def __init__(self, dossier):
        self.dossier = dossier
        self.types = os.path.join(dossier, "types")
        self.entity = os.path.join(dossier, "Entity.cs")
        shutil.copytree(DOSSIER_TYPES, self.types)
        shutil.copy2(FICHIER_ENTITY, self.entity)

    # --- lecture / ecriture des definitions
    def chemin(self, nom):
        return os.path.join(self.types, nom + ".json")

    def doc(self, nom):
        with open(self.chemin(nom), encoding="utf-8") as f:
            return json.load(f)

    def ecrire(self, nom, doc):
        with open(self.chemin(nom), "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")

    def attribut(self, doc, nom_champ):
        for attribut in doc["ContentType"]["Attributes"]:
            if attribut["Name"] == nom_champ:
                return attribut
        raise AssertionError("champ absent : %s" % nom_champ)

    def ecarter(self, nom_type, nom_champ):
        doc = self.doc(nom_type)
        doc["ContentType"]["Attributes"] = [
            a for a in doc["ContentType"]["Attributes"] if a["Name"] != nom_champ
        ]
        self.ecrire(nom_type, doc)

    def meta_de(self, doc, nom_champ, type_meta):
        for meta in self.attribut(doc, nom_champ).get("Metadata") or []:
            if (meta.get("Type") or {}).get("Id") == type_meta:
                return meta
        raise AssertionError("metadonnee absente : %s %s" % (nom_champ, type_meta))

    # --- lecture / ecriture de `Entity.cs`
    def texte_entity(self):
        with open(self.entity, encoding="utf-8") as f:
            return f.read()

    def ecrire_entity(self, texte):
        with open(self.entity, "w", encoding="utf-8", newline="\n") as f:
            f.write(texte)

    # --- le geste
    def lancer(self, outil=OUTIL):
        return run_outil(
            "--types", self.types, "--entity", self.entity, "--bundles", *DOSSIERS_BUNDLES, outil=outil
        )


@contextlib.contextmanager
def dans_un_dossier():
    """Une fixture neuve, effacee a la fin."""
    dossier = tempfile.mkdtemp(prefix="2813-")
    try:
        yield Fixture(dossier)
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


# --------------------------------------------------------------------------------------
# Les documents ecrits a la main
# --------------------------------------------------------------------------------------
def meta_all(nom_champ, mode):
    """La metadonnee `@All` d'un champ : celle que 2sxc porte sur chaque attribut."""
    return {
        "Version": 1,
        "Guid": "0f0f0f0f-1111-2222-3333-444444444444",
        "Type": {"Id": "@All", "Name": "@All"},
        "Attributes": {
            "String": {"Name": {"en-us": nom_champ}, "InputType": {"en-us": mode}},
            "Boolean": {"VisibleInEditUI": {"en-us": True}},
        },
    }


def champ(nom, type_champ, mode, titre=False):
    return {
        "Name": nom,
        "Type": type_champ,
        "InputType": mode,
        "IsTitle": titre,
        "Metadata": [meta_all(nom, mode)],
    }


def meta_entity(cible):
    """La metadonnee `@Entity` d'une relation : elle porte la cible visee."""
    return {
        "Version": 1,
        "Guid": "5e2d950d-90ba-504b-8757-f098c9dcf341",
        "Type": {"Id": "@Entity", "Name": "@Entity"},
        "Attributes": {
            "Boolean": {"AllowMultiValue": {"en-us": False}},
            "String": {"EntityType": {"en-us": cible}},
        },
    }


def champ_entite(nom, cible, mode="entity-default"):
    """Un champ de type `Entity`, avec la cible qu'il vise."""
    return {
        "Name": nom,
        "Type": "Entity",
        "InputType": mode,
        "IsTitle": False,
        "Metadata": [meta_all(nom, mode), meta_entity(cible)],
    }


def type_ecrit(nom, champs, description=""):
    """Un type ecrit a la main, dans la forme native."""
    return {
        "_": {"V": 1},
        "ContentType": {
            "Id": nom,
            "Name": nom,
            "Scope": "Default",
            "Description": description,
            "Attributes": champs,
            "Metadata": [],
            "Entities": [],
        },
    }


# Le type `Comment`, ecrit a la main : il ne vient pas du generateur du lane -- la garde
# doit l'accepter comme elle accepte le sien.
COMMENT_ECRIT = type_ecrit(
    "Comment",
    [
        champ("TargetKind", "String", "string-dropdown"),
        champ("TargetKey", "String", "string-default"),
        champ("Text", "String", "string-default", titre=True),
        champ("Lang", "String", "string-dropdown"),
        champ("Author", "String", "string-default"),
        champ("CreatedAt", "DateTime", "datetime-default"),
        champ("Hidden", "Boolean", "boolean-default"),
        champ_entite("ParentComment", "Comment"),
    ],
    "Un commentaire porte sur une cible, dans une langue.",
)


# --------------------------------------------------------------------------------------
# 1. Le depot, tel qu'il est
# --------------------------------------------------------------------------------------
class Depot(unittest.TestCase):
    def test_les_six_definitions_sont_au_depot(self):
        lus = sorted(
            os.path.splitext(n)[0]
            for n in os.listdir(DOSSIER_TYPES)
            if n.endswith(".json")
        )
        self.assertEqual(lus, TYPES_ATTENDUS)

    def test_la_garde_est_verte_sur_le_depot(self):
        resultat = run_outil()
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertIn("VERDICT : VERT", resultat.stdout)
        for ligne in resultat.stdout.strip().splitlines():
            print(ligne)

    def test_auto_test_de_l_outil(self):
        resultat = run_outil("--selftest")
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertRegex(resultat.stdout, r"SELFTEST: (\d+)/\1")
        self.assertGreaterEqual(int(resultat.stdout.split("SELFTEST:")[1].split("/")[0]), 8)
        for ligne in resultat.stdout.strip().splitlines():
            print(ligne)

    def test_json_et_contrat(self):
        resultat = run_outil("--json")
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        verdict = json.loads(resultat.stdout)
        self.assertEqual(verdict["verdict"], "VERT", verdict["problemes"])
        self.assertEqual(verdict["mesures"]["types"], 6)
        self.assertEqual(verdict["mesures"]["champs"], 76)
        self.assertEqual(verdict["mesures"]["entity_cs"], 26)


# --------------------------------------------------------------------------------------
# 2. La forme native : ce qui doit etre refuse
# --------------------------------------------------------------------------------------
class FormeNative(unittest.TestCase):
    def refuser(self, mutation, motif):
        with dans_un_dossier() as fixture:
            mutation(fixture)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 1, resultat.stdout + resultat.stderr)
            self.assertIn("VERDICT : ROUGE", resultat.stdout)
            self.assertIn(motif, resultat.stdout)

    def test_un_champ_sans_mode_de_saisie(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            attribut = fixture.attribut(doc, "Pk")
            del attribut["InputType"]
            meta = fixture.meta_de(doc, "Pk", "@All")
            del meta["Attributes"]["String"]["InputType"]
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "Fallacy.Pk : champ sans mode de saisie")

    def test_un_mode_inconnu(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.attribut(doc, "Pk")["InputType"] = "unknown"
            fixture.meta_de(doc, "Pk", "@All")["Attributes"]["String"]["InputType"]["en-us"] = "unknown"
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "unknown")

    def test_un_mode_hors_catalogue(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.attribut(doc, "Pk")["InputType"] = "string-defaut"
            fixture.meta_de(doc, "Pk", "@All")["Attributes"]["String"]["InputType"]["en-us"] = "string-defaut"
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "mode de saisie inconnu de 2sxc")

    def test_un_nom_de_type_avec_une_espace(self):
        def mutation(fixture):
            fixture.ecrire(
                "Rapport Spatial", type_ecrit("Rapport Spatial", [champ("Titre", "String", "string-default", True)])
            )
        self.refuser(mutation, "nom de type inutilisable comme classe")

    def test_un_nom_de_champ_avec_une_espace(self):
        def mutation(fixture):
            fixture.ecrire(
                "Rapport", type_ecrit("Rapport", [champ("Rapport annuel", "String", "string-default", True)])
            )
        self.refuser(mutation, "nom de champ inutilisable comme classe")

    def test_deux_champs_titre(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.attribut(doc, "Pk")["IsTitle"] = True
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "champ(s) titre")

    def test_un_champ_sans_type(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            del fixture.attribut(doc, "Pk")["Type"]
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "Fallacy.Pk : champ sans type")

    def test_la_metadonnee_doit_porter_le_meme_mode(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.meta_de(doc, "Pk", "@All")["Attributes"]["String"]["InputType"]["en-us"] = "string-dropdown"
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "@All")

    def test_un_mode_incompatible_avec_le_type(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.attribut(doc, "Pk")["InputType"] = "number-default"
            fixture.meta_de(doc, "Pk", "@All")["Attributes"]["String"]["InputType"]["en-us"] = "number-default"
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "pour un champ de type")

    def test_les_deux_contenus_sont_acceptes(self):
        with dans_un_dossier() as fixture:
            doc = fixture.doc("Vote")
            bundle = {
                "_": {"V": 1},
                "Bundles": [
                    {
                        "Name": "default",
                        "ContentTypes": [{"ContentType": doc["ContentType"], "Entities": []}],
                        "Entities": [],
                    }
                ],
            }
            fixture.ecrire("Vote", bundle)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)

    def test_un_document_ecrit_a_la_main_est_accepte(self):
        with dans_un_dossier() as fixture:
            fixture.ecrire("Comment", COMMENT_ECRIT)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)


# --------------------------------------------------------------------------------------
# 3. La liste des champs contre `Entity.cs`
# --------------------------------------------------------------------------------------
class ComparaisonEntityCs(unittest.TestCase):
    def refuser(self, mutation, motif):
        with dans_un_dossier() as fixture:
            mutation(fixture)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 1, resultat.stdout + resultat.stderr)
            self.assertIn(motif, resultat.stdout)

    def test_un_champ_manquant_dans_la_definition(self):
        def mutation(fixture):
            fixture.ecarter("Fallacy", "Pk")
        self.refuser(mutation, "Fallacy : champ attendu absent : Pk")

    def test_un_champ_en_trop_dans_la_definition(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            doc["ContentType"]["Attributes"].append(champ("Extra", "String", "string-default"))
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "Fallacy : champ inattendu : Extra")

    def test_entity_cs_ajoute_un_champ(self):
        def mutation(fixture):
            texte = fixture.texte_entity()
            ancre = '        [XmlElement(ElementName = "Pk")]'
            ajout = (
                '        [XmlElement(ElementName = "Nouveau")]\n'
                "        public string Nouveau { get; set; }\n"
            )
            fixture.ecrire_entity(texte.replace(ancre, ajout + ancre, 1))
        self.refuser(mutation, "Entity.cs : champ non declare par un type de fiche : Nouveau")

    def test_entity_cs_illisible(self):
        def mutation(fixture):
            fixture.ecrire_entity("public class Entity { public string A { get; set; } }\n")
        self.refuser(mutation, "lecture partielle")

    def test_une_exclusion_devient_obsolete(self):
        def mutation(fixture):
            texte = fixture.texte_entity()
            ancre = '        [XmlElement(ElementName = "Pk")]'
            ajout = (
                '        [XmlElement(ElementName = "Reason")]\n'
                "        public string Reason { get; set; }\n"
            )
            fixture.ecrire_entity(texte.replace(ancre, ajout + ancre, 1))
        self.refuser(mutation, "l'exclusion de Reason n'a plus lieu d'etre")


# --------------------------------------------------------------------------------------
# 4. Les clauses du grain
# --------------------------------------------------------------------------------------
class ClausesDuGrain(unittest.TestCase):
    def refuser(self, mutation, motif):
        with dans_un_dossier() as fixture:
            mutation(fixture)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 1, resultat.stdout + resultat.stderr)
            self.assertIn(motif, resultat.stdout)

    def test_un_champ_de_version_absent(self):
        self.refuser(lambda f: f.ecarter("Virtue", "Reason"), "Virtue.Reason : champ de version absent")

    def test_un_original_a_plusieurs_valeurs(self):
        def mutation(fixture):
            doc = fixture.doc("Virtue")
            fixture.meta_de(doc, "Original", "@Entity")["Attributes"]["Boolean"]["AllowMultiValue"]["en-us"] = True
            fixture.ecrire("Virtue", doc)
        self.refuser(mutation, "Virtue.Original : accepte plusieurs valeurs")

    def test_un_original_qui_vise_un_autre_type(self):
        def mutation(fixture):
            doc = fixture.doc("Virtue")
            fixture.meta_de(doc, "Original", "@Entity")["Attributes"]["String"]["EntityType"]["en-us"] = "Fallacy"
            fixture.ecrire("Virtue", doc)
        self.refuser(mutation, "Virtue.Original : vise")

    def test_un_vote_sans_version(self):
        self.refuser(lambda f: f.ecarter("Vote", "Version"), "Vote.Version : champ absent")

    def test_un_fieldreport_sans_ses_cles(self):
        self.refuser(lambda f: f.ecarter("FieldReport", "ScenarioGuid"), "FieldReport.ScenarioGuid : champ absent")

    def test_un_etat_de_version_absent_de_la_liste(self):
        def mutation(fixture):
            doc = fixture.doc("Fallacy")
            fixture.meta_de(doc, "State", "@string-dropdown")["Attributes"]["String"]["DropdownValues"]["en-us"] = (
                ":Non applicable\nproposed:Proposée"
            )
            fixture.ecrire("Fallacy", doc)
        self.refuser(mutation, "Fallacy.State : etat « elected » absent de la liste")

    def test_une_valeur_de_vote_absente_de_la_liste(self):
        def mutation(fixture):
            doc = fixture.doc("Vote")
            fixture.meta_de(doc, "Value", "@number-dropdown")["Attributes"]["String"]["DropdownValues"]["en-us"] = "1:+1"
            fixture.ecrire("Vote", doc)
        self.refuser(mutation, "Vote.Value : valeur « -1 » absente de la liste")

    # --- P24-219 : les cibles des relations -------------------------------------------
    def test_une_relation_qui_vise_un_autre_type(self):
        def mutation(fixture):
            doc = fixture.doc("Virtue")
            fixture.meta_de(doc, "Family", "@Entity")["Attributes"]["String"]["EntityType"]["en-us"] = "Fallacy"
            fixture.ecrire("Virtue", doc)
        self.refuser(mutation, "Virtue.Family : vise « Fallacy » (attendu « Virtue »)")

    def test_une_cible_posee_sur_un_champ_sans_cible(self):
        self.refuser(
            lambda f: mutation_cible_absente("Vote", "Version", "Fallacy")(f),
            "Vote.Version : vise « Fallacy » (sans cible : c'est voulu)",
        )

    # --- Relecture de po-2023 (02/01) : sans cible ne veut pas dire sans relation ------
    def test_une_relation_sans_cible_devenue_texte_est_refusee(self):
        for type_nom, nom in SANS_CIBLE_TEMOIN:
            with self.subTest(champ="%s.%s" % (type_nom, nom)):
                self.refuser(
                    mutation_relation_devenue_texte(type_nom, nom),
                    "%s.%s : type « String » (attendu « Entity » : sans cible ne veut pas dire sans relation)"
                    % (type_nom, nom),
                )

    def test_une_relation_ciblee_devenue_texte_est_refusee(self):
        self.refuser(
            mutation_relation_devenue_texte("Virtue", "Family"),
            "Virtue.Family : type « String » (attendu « Entity »)",
        )


# --------------------------------------------------------------------------------------
# 4 bis. L'identite des types de fiches et les lignes de saisie
# --------------------------------------------------------------------------------------
class IdentiteEtSaisie(unittest.TestCase):
    def refuser(self, mutation, motif):
        with dans_un_dossier() as fixture:
            mutation(fixture)
            resultat = fixture.lancer()
            self.assertEqual(resultat.returncode, 1, resultat.stdout + resultat.stderr)
            self.assertIn("VERDICT : ROUGE", resultat.stdout)
            self.assertIn(motif, resultat.stdout)

    def test_un_identifiant_homonyme_est_refuse(self):
        self.refuser(
            lambda f: mutation_id("Fallacy", "Fallacy")(f), "Fallacy : identifiant « Fallacy »"
        )

    def test_un_identifiant_de_virtue_est_refuse(self):
        self.refuser(
            lambda f: mutation_id("Virtue", "Virtue")(f), "Virtue : identifiant « Virtue »"
        )

    def test_un_identifiant_de_scenario_est_refuse(self):
        self.refuser(
            lambda f: mutation_id("Scenario", "Scenario")(f), "Scenario : identifiant « Scenario »"
        )

    def test_les_lignes_de_saisie_peuvent_disparaitre(self):
        self.refuser(
            lambda f: mutation_sans_lignes("Scenario", "Context")(f),
            "Scenario.Context : aucune metadonnee @string-default",
        )

    def test_un_champ_partage_manquant_est_refuse(self):
        self.refuser(lambda f: f.ecarter("Virtue", "Order"), "Virtue : champ attendu absent : Order")

    # --- P24-219 : le champ titre et l'identifiant lisible ------------------------------
    def test_le_champ_titre_peut_changer(self):
        self.refuser(
            lambda f: mutation_titre_perdu("Virtue", "Name", "Example")(f),
            "Virtue : le champ titre « Name » ne porte pas IsTitle",
        )

    def test_un_identifiant_lisible_peut_devenir_un_guid(self):
        self.refuser(
            lambda f: mutation_id("Vote", "11111111-2222-3333-4444-555555555555")(f),
            "Vote : identifiant « 11111111-2222-3333-4444-555555555555 » au lieu du nom lisible « Vote »",
        )


# --------------------------------------------------------------------------------------
# 5. Le cablage : l'ordre des gestes, lu dans le source
# --------------------------------------------------------------------------------------
class Cablage(unittest.TestCase):
    def setUp(self):
        with open(OUTIL, encoding="utf-8") as f:
            self.source = f.read()
        self.arbre = ast.parse(self.source)

    def appels_de(self, nom_fonction):
        for noeud in ast.walk(self.arbre):
            if isinstance(noeud, ast.FunctionDef) and noeud.name == nom_fonction:
                return [
                    appel.func.id
                    for appel in ast.walk(noeud)
                    if isinstance(appel, ast.Call) and isinstance(appel.func, ast.Name)
                ]
        raise AssertionError("fonction absente : %s" % nom_fonction)

    def test_la_garde_appelle_les_familles(self):
        appels = self.appels_de("controler")
        for famille in (
            "controle_forme",
            "controle_champs",
            "controle_clauses",
            "controle_cibles",
            "controle_titres",
            "controle_identifiants_lisibles",
            "controle_identifiants",
            "controle_lignes_de_saisie",
        ):
            self.assertIn(famille, appels, appels)

    def test_le_point_d_entree_appelle_la_garde(self):
        appels = self.appels_de("main")
        self.assertIn("controler", appels, appels)
        self.assertIn("auto_test", appels, appels)

    def test_les_definitions_par_defaut_sont_celles_du_depot(self):
        spec = importlib.util.spec_from_file_location("outil_2813", OUTIL)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(os.path.samefile(module.DOSSIER_TYPES_DEFAUT, DOSSIER_TYPES))
        self.assertTrue(os.path.samefile(module.FICHIER_ENTITY_DEFAUT, FICHIER_ENTITY))


# --------------------------------------------------------------------------------------
# 6. La batterie de mutants
# --------------------------------------------------------------------------------------
ANCRE_MODE = '            problemes.append("%s : champ sans mode de saisie" % cible)'
ANCRE_UNKNOWN = '            problemes.append("%s : mode de saisie « unknown »" % cible)'
ANCRE_HORS_CATALOGUE = (
    '                problemes.append("%s : mode de saisie inconnu de 2sxc : « %s »" % (cible, mode))'
)
ANCRE_SANS_TYPE = '            problemes.append("%s : champ sans type" % cible)'
ANCRE_TITRE = '        problemes.append("%s : %d champ(s) titre (un seul attendu)" % (nom, titres))'
ANCRE_MULTI = (
    '            problemes.append("%s.Original : accepte plusieurs valeurs (attendu une seule)" % type_nom)'
)
ANCRE_ATTENDU = '            problemes.append("%s : champ attendu absent : %s" % (type_nom, manquant))'
ANCRE_NON_DECLARE = (
    '        problemes.append("Entity.cs : champ non declare par un type de fiche : %s" % nom)'
)
ANCRE_NOM_TYPE = """        problemes.append(
            "%s : nom de type inutilisable comme classe (« %s ») — mesure du 30/12 : "
            "« class Scenario Category » ne compile pas" % (nom, type_nom)
        )"""
ANCRE_NOM_CHAMP = """            problemes.append(
                "%s : nom de champ inutilisable comme classe (« %s ») — le 30/12, "
                "« Smooth talker » a ete renomme « SmoothTalker »" % (cible, champ)
            )"""
ANCRE_ALL = """                problemes.append(
                    "%s : la metadonnee @All annonce le mode « %s », le champ porte « %s »"
                    % (cible, mode_meta, mode)
                )"""
ANCRE_CHAMPS = "    problemes += controle_champs(definitions, noms_entity)"
ANCRE_CLAUSES = "    problemes += controle_clauses(definitions)"
ANCRE_IDENTIFIANT = (
    '            problemes.append("%s : identifiant « %s » au lieu de « %s »" '
    "% (type_nom, ident, IDENTIFIANTS_EXPECTES[type_nom]))"
)
ANCRE_LIGNES = (
    '                problemes.append("%s.%s : %s de saisie (attendu au moins %d lignes)" '
    "% (type_nom, nom, decrit, LIGNES_SAISIE_MIN))"
)
# --- P24-219 : une ancre par clause, pour un mutant par clause ------------------------
ANCRE_CIBLES = "    problemes += controle_cibles(definitions)"
ANCRE_TITRES = "    problemes += controle_titres(definitions)"
ANCRE_LISIBLES = "    problemes += controle_identifiants_lisibles(definitions)"
# --- Relecture de po-2023 (02/01) : une ancre par moitie de l'exigence de type --------
# Les dix-huit relations ciblees d'un cote, les quatre champs sans cible de l'autre.
ANCRE_CIBLES_TYPE = """            problemes.append(
                "%s.%s : type « %s » (attendu « Entity »)" % (type_nom, nom, attribut.get("Type"))
            )"""
ANCRE_SANS_CIBLE_TYPE = """            problemes.append(
                "%s.%s : type « %s » (attendu « Entity » : sans cible ne veut pas dire sans relation)"
                % (type_nom, nom, attribut.get("Type"))
            )"""

PASS = "            pass  # mutant : la garde est neutralisee"
PASS_LONG = "                pass  # mutant : la garde est neutralisee"
PASS_CLAUSE = "    pass  # mutant : la clause est neutralisee"


def mutation_champ(nom_type, nom_champ, **changements):
    """Une mutation d'un champ, jouable sur une fixture."""

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        attribut = fixture.attribut(doc, nom_champ)
        for clef, valeur in changements.items():
            if valeur is None:
                attribut.pop(clef, None)
            else:
                attribut[clef] = valeur
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_sans_mode(nom_type, nom_champ):
    """Le mode de saisie retire du champ, metadonnee `@All` comprise."""

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        del fixture.attribut(doc, nom_champ)["InputType"]
        del fixture.meta_de(doc, nom_champ, "@All")["Attributes"]["String"]["InputType"]
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_mode(nom_type, nom_champ, mode):
    """Un mode de saisie change, metadonnee `@All` comprise (une seule regle violee)."""

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        fixture.attribut(doc, nom_champ)["InputType"] = mode
        fixture.meta_de(doc, nom_champ, "@All")["Attributes"]["String"]["InputType"]["en-us"] = mode
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_meta(nom_type, nom_champ, type_meta, chemin, valeur):
    def mutation(fixture):
        doc = fixture.doc(nom_type)
        groupe, clef = chemin.split(".", 1)
        fixture.meta_de(doc, nom_champ, type_meta)["Attributes"][groupe][clef]["en-us"] = valeur
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_cible_absente(nom_type, nom_champ, cible):
    """Une cible posee sur un champ qui n'en a pas : la cle `String.EntityType` est creee.

    `Vote.Version` et les `InnerContent` portent une metadonnee `@Entity` **sans**
    `String.EntityType` : c'est leur etat de depart, mesure sur le depot.
    """

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        attribut = fixture.attribut(doc, nom_champ)
        meta = None
        for candidate in attribut.get("Metadata") or []:
            if (candidate.get("Type") or {}).get("Id") == "@Entity":
                meta = candidate
                break
        if meta is None:
            raise AssertionError("metadonnee @Entity absente : %s %s" % (nom_champ, nom_type))
        groupe = (meta.setdefault("Attributes", {})).setdefault("String", {})
        groupe["EntityType"] = {"en-us": cible}
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_relation_devenue_texte(nom_type, nom_champ, mode="string-default"):
    """Un champ de type `Entity` devient du texte : le champ reste, la relation disparait.

    Mutation de la relecture de po-2023 (02/01) : `Type` passe de `Entity` a `String`,
    le mode de saisie suit (`@All` comprise), la metadonnee `@Entity` reste. Une seule
    regle est violee : le type du champ.
    """

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        attribut = fixture.attribut(doc, nom_champ)
        attribut["Type"] = "String"
        attribut["InputType"] = mode
        fixture.meta_de(doc, nom_champ, "@All")["Attributes"]["String"]["InputType"]["en-us"] = mode
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_titre_perdu(nom_type, nom_titre, nom_autre):
    """Le champ titre change de nom : un autre champ le devient, le nombre de titres reste un.

    Sans cette precaution, `controle_forme` refuserait le document pour son compte
    (deux titres, ou zero) et le mutant de la clause des titres ne serait pas tue.
    """

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        fixture.attribut(doc, nom_titre)["IsTitle"] = False
        fixture.attribut(doc, nom_autre)["IsTitle"] = True
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_entity(nom_champ):
    """Une mutation de `Entity.cs` : un champ de plus dans la classe."""

    def mutation(fixture):
        texte = fixture.texte_entity()
        ancre = '        [XmlElement(ElementName = "Pk")]'
        ajout = (
            '        [XmlElement(ElementName = "%s")]\n'
            "        public string %s { get; set; }\n" % (nom_champ, nom_champ)
        )
        fixture.ecrire_entity(texte.replace(ancre, ajout + ancre, 1))

    return mutation


def mutation_type_en_plus(nom_fichier, nom_type, champs):
    """Un type de plus dans le dossier, ecrit a la main."""

    def mutation(fixture):
        fixture.ecrire(nom_fichier, type_ecrit(nom_type, champs))

    return mutation


def mutation_id(nom_type, identifiant):
    """L'identifiant du type de contenu change : l'import creerait un second type."""

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        doc["ContentType"]["Id"] = identifiant
        fixture.ecrire(nom_type, doc)

    return mutation


def mutation_sans_lignes(nom_type, nom_champ):
    """La metadonnee `@string-default` -- le nombre de lignes de saisie -- est retiree."""

    def mutation(fixture):
        doc = fixture.doc(nom_type)
        attribut = fixture.attribut(doc, nom_champ)
        attribut["Metadata"] = [
            meta
            for meta in attribut.get("Metadata") or []
            if (meta.get("Type") or {}).get("Id") != "@string-default"
        ]
        fixture.ecrire(nom_type, doc)

    return mutation


MUTANTS = [
    ("le mode de saisie n'est plus exige", ANCRE_MODE, PASS,
     mutation_sans_mode("Fallacy", "Pk"), "champ sans mode de saisie"),
    ("le mode « unknown » est accepte", ANCRE_UNKNOWN, PASS,
     mutation_mode("Fallacy", "Pk", "unknown"), "unknown"),
    ("un mode hors catalogue est accepte", ANCRE_HORS_CATALOGUE,
     '                pass  # mutant : la garde est neutralisee',
     mutation_mode("Fallacy", "Pk", "string-defaut"), "inconnu de 2sxc"),
    ("un champ sans type est accepte", ANCRE_SANS_TYPE, PASS,
     mutation_champ("Fallacy", "Pk", Type=None), "champ sans type"),
    ("deux champs titre sont acceptes", ANCRE_TITRE,
     '        pass  # mutant : la garde est neutralisee',
     mutation_champ("Fallacy", "Pk", IsTitle=True), "titre"),
    ("un Original a plusieurs valeurs est accepte", ANCRE_MULTI, PASS,
     mutation_meta("Virtue", "Original", "@Entity", "Boolean.AllowMultiValue", True),
     "plusieurs valeurs"),
    ("un champ attendu peut disparaitre", ANCRE_ATTENDU,
     '            pass  # mutant : la garde est neutralisee',
     lambda f: f.ecarter("Fallacy", "Pk"), "champ attendu absent"),
    ("un champ d'Entity.cs peut n'etre declare par personne", ANCRE_NON_DECLARE,
     '            pass  # mutant : la garde est neutralisee',
     mutation_entity("Nouveau"), "non declare par un type de fiche"),
    ("un nom de type avec une espace est accepte", ANCRE_NOM_TYPE,
     '        pass  # mutant : la garde est neutralisee',
     mutation_type_en_plus(
         "Rapport Spatial", "Rapport Spatial", [champ("Titre", "String", "string-default", True)]
     ),
     "inutilisable comme classe"),
    ("un nom de champ avec une espace est accepte", ANCRE_NOM_CHAMP,
     '            pass  # mutant : la garde est neutralisee',
     mutation_type_en_plus(
         "Rapport", "Rapport", [champ("Rapport annuel", "String", "string-default", True)]
     ),
     "inutilisable comme classe"),
    ("la metadonnee @All peut contredire le champ", ANCRE_ALL,
     '                pass  # mutant : la garde est neutralisee',
     mutation_meta("Fallacy", "Pk", "@All", "String.InputType", "string-dropdown"), "@All"),
    ("la comparaison a Entity.cs peut disparaitre", ANCRE_CHAMPS,
     '    pass  # mutant : la garde est neutralisee',
     lambda f: f.ecarter("Fallacy", "Pk"), "champ attendu absent"),
    ("les clauses du grain peuvent disparaitre", ANCRE_CLAUSES,
     '    pass  # mutant : la garde est neutralisee',
     mutation_meta("Virtue", "Original", "@Entity", "Boolean.AllowMultiValue", True),
     "plusieurs valeurs"),
    ("l'identifiant de Fallacy peut changer", ANCRE_IDENTIFIANT, PASS,
     mutation_id("Fallacy", "Fallacy"), "identifiant"),
    ("l'identifiant de Virtue peut changer", ANCRE_IDENTIFIANT, PASS,
     mutation_id("Virtue", "Virtue"), "identifiant"),
    ("l'identifiant de Scenario peut changer", ANCRE_IDENTIFIANT, PASS,
     mutation_id("Scenario", "Scenario"), "identifiant"),
    ("les lignes de saisie peuvent disparaitre", ANCRE_LIGNES, PASS_LONG,
     mutation_sans_lignes("Fallacy", "Description"), "de saisie"),
    ("un champ partage peut disparaitre", ANCRE_ATTENDU,
     '            pass  # mutant : la garde est neutralisee',
     lambda f: f.ecarter("Virtue", "Order"), "champ attendu absent"),
    # --- P24-219 : un mutant par clause -------------------------------------------------
    ("une relation peut viser un autre type", ANCRE_CIBLES, PASS_CLAUSE,
     mutation_meta("Virtue", "Family", "@Entity", "String.EntityType", "Fallacy"), "vise"),
    ("le champ titre d'un type peut changer", ANCRE_TITRES, PASS_CLAUSE,
     mutation_titre_perdu("Virtue", "Name", "Example"), "champ titre"),
    ("un identifiant lisible peut devenir un guid", ANCRE_LISIBLES, PASS_CLAUSE,
     mutation_id("Vote", "11111111-2222-3333-4444-555555555555"), "identifiant"),
    # --- Relecture de po-2023 (02/01) : un mutant par moitie de l'exigence de type -----
    ("un champ sans cible peut devenir du texte", ANCRE_SANS_CIBLE_TYPE, PASS,
     mutation_relation_devenue_texte("Fallacy", "InnerContent"),
     "sans cible ne veut pas dire sans relation"),
    ("une relation ciblee peut devenir du texte", ANCRE_CIBLES_TYPE, PASS,
     mutation_relation_devenue_texte("Virtue", "Family"), "attendu « Entity »"),
]


class Batterie(unittest.TestCase):
    """Chaque mutant neutralise UNE garde ; le document temoin doit etre accepte."""

    def jouer(self, mutant):
        nom, ancre, remplacement, mutation, motif = mutant
        with open(OUTIL, encoding="utf-8") as f:
            source = f.read()
        if source.count(ancre) != 1:
            return "leve", "l'ancre n'apparait pas une seule fois (%d)" % source.count(ancre)
        mutant_source = source.replace(ancre, remplacement, 1)
        dossier = tempfile.mkdtemp(prefix="2813-mut-")
        try:
            chemin = os.path.join(dossier, "mutant.py")
            with open(chemin, "w", encoding="utf-8", newline="\n") as f:
                f.write(mutant_source)
            with dans_un_dossier() as fixture:
                mutation(fixture)
                resultat = fixture.lancer(outil=chemin)
            if "Traceback" in (resultat.stderr or ""):
                return "casse", resultat.stderr.strip().splitlines()[-1]
            if resultat.returncode == 0:
                return "tue", "le mutant accepte le document que la garde doit refuser"
            if motif in (resultat.stdout or ""):
                return "non_vu", "le mutant refuse encore, pour le motif : %s" % motif
            return "non_vu", "le document reste refuse pour une autre raison : %s" % (
                resultat.stdout.strip().splitlines()[-1] if resultat.stdout else ""
            )
        finally:
            shutil.rmtree(dossier, ignore_errors=True)

    def test_batterie(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executeur:
            resultats = list(executeur.map(self.jouer, MUTANTS))
        joues = len(resultats)
        tues = sum(1 for verdict, _ in resultats if verdict == "tue")
        non_vus = sum(1 for verdict, _ in resultats if verdict == "non_vu")
        casses = sum(1 for verdict, _ in resultats if verdict == "casse")
        leves = sum(1 for verdict, _ in resultats if verdict == "leve")
        for mutant, (verdict, detail) in zip(MUTANTS, resultats):
            # Une ligne par mutant : la table publiee dans la fiche est COPIEE de
            # celle-ci, jamais ecrite a la main.
            print("MUTANT | %s | %s | %s" % (mutant[0], verdict, detail))
            if verdict != "tue":
                print("MUTANT %s : %s (%s)" % (mutant[0], verdict, detail))
        print("BATTERIE : %d mutants joues, %d tues, %d non vus, %d casses, %d leves"
              % (joues, tues, non_vus, casses, leves))
        self.assertEqual((tues, non_vus, casses, leves), (joues, 0, 0, 0))


def compter(suite):
    """Le nombre de cas d'une suite, a toute profondeur."""
    total = 0
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            total += compter(item)
        else:
            total += 1
    return total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--contrat" in argv:
        # Les comptes, pour la CI : ils sont lus par le job, jamais ecrits deux fois.
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
        print(json.dumps({
            "cas": compter(suite),
            "mutants": len(MUTANTS),
            "plancher_auto_test": 8,
        }, ensure_ascii=False))
        return 0
    if "--mutants" in argv:
        suite = unittest.TestLoader().loadTestsFromTestCase(Batterie)
    else:
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    resultat = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if resultat.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
