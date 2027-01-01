#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de l'outil 2438-p24-215-plan-liens.py (#2438, P24-215).

Bibliotheque standard seule (`unittest`). Le banc eprouve le contrat de l'outil
sur des Synthetic (un mini CSV, un mini document de tranche), et il ancre deux
faits sur le corpus reel : la forme du CSV des Sophismes, et -- quand les six
documents de tranche sont presents -- le plan de la famille « Tricherie ».

Chaque controle de l'outil (C1 a C7) a ici un mutant : un cas ou le controle
doit s'allumer. Un controle retire fait echouer son test (verifie a la main :
`disable le controle -> le mutant passe -> le banc rougit`).

Run: python tools/test_2438-p24-215-plan-liens.py
"""

import csv
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util

_spec = importlib.util.spec_from_file_location(
    "plan_liens",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "2438-p24-215-plan-liens.py"))
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

CSV_REEL = os.path.join("Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")
DOSSIER_REEL = "docs/taxonomy"

COLONNES = ["PK", "path", "Famille", "text_fr"] + ["crossLink_%s" % v for v in
                                                    ("PredatesOn", "Denounces", "Leverages",
                                                     "Allows", "Opposes", "Inverts",
                                                     "Mirrors", "IsRelatedTo")]


def ecrire_csv(chemin, lignes):
    """Un mini CSV : une ligne d'entete, puis des dicts de cellules."""
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        graveur = csv.DictWriter(f, fieldnames=COLONNES, lineterminator="\r\n")
        graveur.writeheader()
        for ligne in lignes:
            graveur.writerow(ligne)


def noeud(pk, chemin, nom, famille="Tricherie", **liens):
    ligne = {"PK": str(pk), "path": chemin, "Famille": famille, "text_fr": nom}
    for verbe in ("PredatesOn", "Denounces", "Leverages", "Allows",
                  "Opposes", "Inverts", "Mirrors", "IsRelatedTo"):
        ligne["crossLink_%s" % verbe] = liens.get(verbe, "")
    return ligne


def document(verdicts, n_attendu=None, comptes=None, changements=None):
    """Un mini document de tranche : §5 (la table) et §6.1 (les parts)."""
    if n_attendu is None:
        n_attendu = len(verdicts)
    if comptes is None:
        comptes = {}
        for v in verdicts:
            comptes.setdefault(mod.normaliser_verdict(v[4]), []).append("%02d" % v[0])
    lignes = ["# Tranche de test", "", "## 5. Les %d verdicts" % n_attendu, "",
              "| # | source | verbe | cible | verdict | raison |",
              "|---|---|---|---|---|---|"]
    for numero, source, verbe, cible, verdict, raison in verdicts:
        lignes.append("| %02d | %s | `%s` | %s | **%s** | %s |"
                      % (numero, source, verbe, cible, verdict, raison))
    lignes += ["", "### 6.1 Les verdicts, comptés", "",
               "| verdict | liens | part (arrondie) | n° |", "|---|---:|---:|---|"]
    total = 0
    for verdict in ("garder", "retirer", "changer", "inverser le sens"):
        nos = comptes.get(verdict, [])
        if not nos:
            lignes.append("| %s | 0 | 0 %% | — |" % verdict)
            continue
        total += len(nos)
        cellule = ", ".join(nos)
        if verdict == "changer" and changements:
            cellule = " ".join("%s (→ `%s`)" % (n, changements.get(n, "est apparenté à"))
                                for n in nos)
        lignes.append("| %s | %d | 50,0 %% | %s |" % (verdict, len(nos), cellule))
    lignes.append("| **total** | **%d** | **100 %%** | |" % total)
    return "\n".join(lignes) + "\n"


def mini_corpus_inverse(dossier, deja=False):
    """Un mini corpus pour le septieme verdict : Alpha -> Epsilon (hors famille).

    Epsilon ne porte rien, sauf si `deja` : le mutant de C7.
    """
    ecrire_csv(os.path.join(dossier, "mini.csv"), [
        noeud(1, "6.1", "Racine"),
        noeud(2, "6.1.1.1.1.1", "Alpha", Leverages="2.3"),
        noeud(3, "2.3", "Epsilon", famille="Influence",
              Leverages="6.1.1.1.1.1" if deja else ""),
    ])


def mini_corpus(dossier):
    """Un mini CSV et un mini document, cohérents entre eux.

    La couche de la famille porte exactement deux liens, et le document les
    juge tous les deux : c'est ce que C3 exige.
    """
    ecrire_csv(os.path.join(dossier, "mini.csv"), [
        noeud(1, "6.1", "Racine"),
        noeud(2, "6.1.1.1.1.1", "Alpha", Leverages="6.1.1.1.1.2"),
        noeud(3, "6.1.1.1.1.2", "Beta"),
        noeud(4, "6.1.1.1.1.3", "Gamma", Leverages="6.1.1.1.1.1"),
        noeud(5, "2.3", "Epsilon", famille="Influence", Leverages="6.1.1.1.1.1"),
    ])
    doc = document([
        (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Beta (6.1.1.1.1.2)", "retirer",
         "la source n'a pas la cible pour levier"),
        (2, "Gamma (6.1.1.1.1.3)", "Leverages", "Alpha (6.1.1.1.1.1)", "changer le verbe",
         "le résidu est `est apparenté à`, et il est permis ici"),
    ], changements={"02": "est apparenté à"})
    with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
        f.write(doc)


class ParsingTests(unittest.TestCase):
    def test_numeros_avec_plage(self):
        self.assertEqual(mod.parser_numeros("01, 08, 30 à 39"), [1, 8, 30, 31, 32,
                                                                33, 34, 35, 36, 37,
                                                                38, 39])

    def test_numeros_avec_exclusion(self):
        self.assertEqual(mod.parser_numeros("01 à 28 sauf 29, 30 à 39"),
                         [n for n in range(1, 29) if n != 29] + list(range(30, 40)))

    def test_nom_et_chemin(self):
        self.assertEqual(mod.nom_et_chemin("Dogmatisme (6.3.3.1)"), ("Dogmatisme", "6.3.3.1"))

    def test_nom_et_chemin_illisible(self):
        with self.assertRaises(mod.Anomalie):
            mod.nom_et_chemin("Dogmatisme")

    def test_verdict_normalise(self):
        self.assertEqual(mod.normaliser_verdict("**changer le verbe**"), "changer")
        self.assertEqual(mod.normaliser_verdict("**garder**"), "garder")

    def test_changement_avec_deux_verbes(self):
        cambios, sans = mod.parser_changements("06 (→ `inverse`), 17 et 26 (→ `est apparenté à`)")
        self.assertEqual(cambios, {6: "inverse", 17: "est apparenté à", 26: "est apparenté à"})
        self.assertEqual(sans, [])


class ControlesTests(unittest.TestCase):
    """Chaque controle a son mutant : le cas qui doit s'allumer."""

    # les deux verdicts du mini corpus, coherents avec le CSV de mini_corpus()
    V1 = (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Beta (6.1.1.1.1.2)", "retirer",
          "la source n'a pas la cible pour levier")
    V2 = (2, "Gamma (6.1.1.1.1.3)", "Leverages", "Alpha (6.1.1.1.1.1)", "changer le verbe",
          "le résidu est `est apparenté à`, et il est permis ici")

    def _tourner(self, dossier, verdicts=None, csv_lignes=None, **kw):
        """Ecrit le mini corpus, fait tourner l'outil, rend (code, rapport)."""
        mini_corpus(dossier)
        if csv_lignes is not None:
            ecrire_csv(os.path.join(dossier, "mini.csv"), csv_lignes)
        if verdicts is not None:
            doc = document(verdicts, **kw)
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
        code, rapport, _ = mod.executer(dossier, os.path.join(dossier, "mini.csv"),
                                        [("mini", "mini.md")])
        return code, rapport

    def test_jeu_de_base_passe(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier)
            self.assertEqual(code, 0, rapport)
            self.assertIn("Les sept controles passent", rapport)

    def test_C1_titre_annonce_un_autre_nombre(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[self.V1, self.V2], n_attendu=3)
            self.assertEqual(code, 2)
            self.assertIn("titre en annonce 3", rapport)

    def test_C1b_part_du_61_contredit_le_55(self):
        """Le §6.1 compte un lien gardé que la table §5 ne porte pas."""
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[self.V1, self.V2],
                                          comptes={"garder": ["03"], "retirer": ["01"],
                                                   "changer": ["02"]})
            self.assertEqual(code, 2)
            self.assertIn("la table §5 en porte 0", rapport)

    def test_C2_lien_juge_absent_du_csv(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[
                (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Gamma (6.1.1.1.1.3)", "retirer", "x"),
                self.V2,
            ], changements={"02": "est apparenté à"})
            self.assertEqual(code, 2)
            self.assertIn("ne porte pas 6.1.1.1.1.3 en crossLink_Leverages", rapport)

    def test_C3_lien_du_csv_non_juge(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[self.V1])
            self.assertEqual(code, 2)
            self.assertIn("lien du CSV non juge", rapport)

    def test_C3b_lien_juge_deux_fois(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[
                self.V1,
                (2, "Alpha (6.1.1.1.1.1)", "Leverages", "Beta (6.1.1.1.1.2)", "garder", "x"),
                (3, "Gamma (6.1.1.1.1.3)", "Leverages", "Alpha (6.1.1.1.1.1)", "changer le verbe",
                 "le résidu est `est apparenté à`"),
            ], changements={"03": "est apparenté à"})
            self.assertEqual(code, 2)
            self.assertIn("lien juge deux fois", rapport)

    def test_C4_raison_sans_le_nouveau_verbe(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[
                self.V1,
                (2, "Gamma (6.1.1.1.1.3)", "Leverages", "Alpha (6.1.1.1.1.1)", "changer le verbe",
                 "aucun verbe n'est nommé ici"),
            ], changements={"02": "est apparenté à"})
            self.assertEqual(code, 2)
            self.assertIn("la raison ne nomme pas le nouveau verbe", rapport)

    def test_C5_nom_du_document_contredit_le_csv(self):
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[
                (1, "Alpha-bis (6.1.1.1.1.1)", "Leverages", "Beta (6.1.1.1.1.2)", "retirer", "x"),
                self.V2,
            ], changements={"02": "est apparenté à"})
            self.assertEqual(code, 2)
            self.assertIn("n'est pas celui du CSV", rapport)

    def test_C1c_verdict_du_55_absent_du_61(self):
        """Le §5 porte un « inverser le sens » que le §6.1 ne compte pas."""
        with tempfile.TemporaryDirectory() as dossier:
            mini_corpus_inverse(dossier)
            doc = "\n".join([
                "# Tranche de test", "",
                "## 5. Les 1 verdicts", "",
                "| # | source | verbe | cible | verdict | raison |",
                "|---|---|---|---|---|---|",
                "| 01 | Alpha (6.1.1.1.1.1) | `Leverages` | Epsilon (2.3) | "
                "**inverser le sens** | l'épreuve echoue dans les deux sens |",
                "", "### 6.1 Les verdicts, comptés", "",
                "| verdict | liens | part (arrondie) | n° |", "|---|---:|---:|---|",
                "| garder | 0 | 0 % | — |",
                "| retirer | 0 | 0 % | — |",
                "| changer | 0 | 0 % | — |",
                "| **total** | **1** | **100 %** | |",
                "",
            ])
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
            code, rapport, _ = mod.executer(dossier, os.path.join(dossier, "mini.csv"),
                                            [("mini", "mini.md")])
            self.assertEqual(code, 2)
            self.assertIn("ne compte pas le verdict", rapport)

    def test_C7_le_lien_inverse_existe_deja(self):
        """Epsilon porte deja Alpha : inverser le sens y doublonnerait."""
        with tempfile.TemporaryDirectory() as dossier:
            mini_corpus_inverse(dossier, deja=True)
            doc = document([
                (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Epsilon (2.3)",
                 "inverser le sens", "l'épreuve echoue dans les deux sens"),
            ])
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
            code, rapport, _ = mod.executer(dossier, os.path.join(dossier, "mini.csv"),
                                            [("mini", "mini.md")])
            self.assertEqual(code, 2)
            self.assertIn("le lien inverse existe deja", rapport)

    def test_C6_la_cellule_d_accueil_porte_deja_la_cible(self):
        """Gamma porte Alpha en `est apparenté à` : le changement de verbe y doublonne."""
        with tempfile.TemporaryDirectory() as dossier:
            code, rapport = self._tourner(dossier, verdicts=[
                self.V1,
                self.V2,
                (3, "Gamma (6.1.1.1.1.3)", "IsRelatedTo", "Alpha (6.1.1.1.1.1)", "garder", "x"),
            ], csv_lignes=[
                noeud(1, "6.1", "Racine"),
                noeud(2, "6.1.1.1.1.1", "Alpha", Leverages="6.1.1.1.1.2"),
                noeud(3, "6.1.1.1.1.2", "Beta"),
                noeud(4, "6.1.1.1.1.3", "Gamma", Leverages="6.1.1.1.1.1",
                      IsRelatedTo="6.1.1.1.1.1"),
            ], changements={"02": "est apparenté à"})
            self.assertEqual(code, 2)
            self.assertIn("porte deja 6.1.1.1.1.1 en crossLink_IsRelatedTo", rapport)


class PlanTests(unittest.TestCase):
    def test_operations_et_cellules(self):
        with tempfile.TemporaryDirectory() as dossier:
            mini_corpus(dossier)
            entetes, lignes, _ = mod.lire_csv(os.path.join(dossier, "mini.csv"))
            liens, hors = mod.liens_de_la_famille(entetes, lignes)
            self.assertEqual(hors, [])
            with open(os.path.join(dossier, "mini.md"), encoding="utf-8") as f:
                texte = f.read()
            tranche = mod.lire_tranche(texte, "mini.md")
            tranche["tranche"] = "mini"
            operations, cellules = mod.construire_plan([tranche], liens)
            self.assertEqual(len(operations), 2)
            retrait = [o for o in operations if o["verdict"] == "retirer"][0]
            self.assertEqual(retrait["source"], "6.1.1.1.1.1")
            self.assertEqual(retrait["cible"], "6.1.1.1.1.2")
            changement = [o for o in operations if o["verdict"] == "changer"][0]
            self.assertEqual(changement["nouveau_verbe"], "IsRelatedTo")
            par_cle = {(c["source"], c["colonne"]): c for c in cellules}
            # le retrait vide la cellule
            self.assertEqual(par_cle[("6.1.1.1.1.1", "crossLink_Leverages")]["apres"], "")
            # le changement deplace la cible vers la cellule d'accueil, classee
            avant = par_cle[("6.1.1.1.1.3", "crossLink_IsRelatedTo")]["avant"]
            apres = par_cle[("6.1.1.1.1.3", "crossLink_IsRelatedTo")]["apres"]
            self.assertEqual(avant, "")
            self.assertEqual(apres, "6.1.1.1.1.1")
            # la cellule d'origine du changement est videe
            self.assertEqual(par_cle[("6.1.1.1.1.3", "crossLink_Leverages")]["apres"], "")

    def test_inversion_ecrit_dans_l_autre_cellule(self):
        """« Inverser le sens » vide une cellule et ecrit dans celle d'en face."""
        with tempfile.TemporaryDirectory() as dossier:
            mini_corpus_inverse(dossier)
            entetes, lignes, _ = mod.lire_csv(os.path.join(dossier, "mini.csv"))
            liens_tous = mod.liens_de_tous_les_noeuds(entetes, lignes)
            doc = document([
                (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Epsilon (2.3)",
                 "inverser le sens", "l'épreuve echoue dans les deux sens"),
            ])
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
            tranche = mod.lire_tranche(doc, "mini.md")
            tranche["tranche"] = "mini"
            operations, cellules = mod.construire_plan([tranche], liens_tous)
            self.assertEqual(len(operations), 1)
            operation = operations[0]
            self.assertEqual(operation["verdict"], "inverser le sens")
            self.assertTrue(operation["sens_inverse"])
            self.assertEqual(operation["source_apres"], "2.3")
            self.assertEqual(operation["cible_apres"], "6.1.1.1.1.1")
            par_cle = {(c["source"], c["colonne"]): c for c in cellules}
            # la cellule de la source est videe
            self.assertEqual(
                par_cle[("6.1.1.1.1.1", "crossLink_Leverages")]["apres"], "")
            # la cellule de l'autre bout recoit la source
            ecrite = par_cle[("2.3", "crossLink_Leverages")]
            self.assertEqual(ecrite["avant"], "")
            self.assertEqual(ecrite["apres"], "6.1.1.1.1.1")


class CorpusReelTests(unittest.TestCase):
    """Deux ancrages sur le corpus reel."""

    def test_forme_du_csv(self):
        with open(CSV_REEL, "rb") as f:
            octets = f.read()
        self.assertTrue(octets.startswith(b"\xef\xbb\xbf"), "le BOM doit etre present")
        entetes, lignes, _ = mod.lire_csv(CSV_REEL)
        self.assertEqual(len(entetes), 106)
        liens, hors = mod.liens_de_la_famille(entetes, lignes)
        self.assertEqual(hors, [])
        noeuds = sum(1 for l in lignes if l[entetes.index("path")].startswith("6."))
        self.assertEqual(noeuds, 393)

    def test_etat_de_la_couche_transverse(self):
        """La couche de la famille est dans un etat connu : avant ou apres l'application."""
        entetes, lignes, _ = mod.lire_csv(CSV_REEL)
        liens, _ = mod.liens_de_la_famille(entetes, lignes)
        nombre = len(mod.tous_les_liens(liens))
        self.assertIn(nombre, (210, 62),
                      "la couche de la famille porte %d liens (210 avant l'application, "
                      "62 apres) : un etat nouveau demande un arbitrage" % nombre)

    def test_plan_de_la_famille_si_les_documents_sont_presents(self):
        """Quand les six tranches sont fusionnees, le plan se construit et se verifie."""
        manquants = [f for _, f in mod.TRANCHES
                     if not os.path.exists(os.path.join(DOSSIER_REEL, f))]
        if manquants:
            self.skipTest("les six documents de tranche ne sont pas dans le depot : %s"
                          % ", ".join(manquants))
        code, rapport, plan = mod.executer(DOSSIER_REEL, CSV_REEL)
        self.assertEqual(code, 0, rapport)
        self.assertIn("210 liens de la couche", rapport)
        self.assertEqual(plan["totaux"]["liens"], 210)
        self.assertEqual(plan["totaux"]["operations"], 164)
        self.assertEqual(plan["totaux"]["cellules"], 168)


class PlanFilaireTests(unittest.TestCase):
    """Le plan est lu a travers `executer` : son cablage y est epingle."""

    def test_inversion_la_cellule_hote_garde_ses_liens(self):
        """La cellule de l'autre bout porte deja un lien : il doit survivre au plan."""
        with tempfile.TemporaryDirectory() as dossier:
            ecrire_csv(os.path.join(dossier, "mini.csv"), [
                noeud(1, "6.1", "Racine"),
                noeud(2, "6.1.1.1.1.1", "Alpha", Leverages="2.3"),
                noeud(3, "2.3", "Epsilon", famille="Influence", Leverages="1.1"),
                noeud(4, "1.1", "Delta", famille="Insuffisance"),
            ])
            doc = document([
                (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Epsilon (2.3)",
                 "inverser le sens", "l'epreuve echoue dans un seul sens"),
            ])
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
            code, rapport, plan = mod.executer(
                dossier, os.path.join(dossier, "mini.csv"), [("mini", "mini.md")])
            self.assertEqual(code, 0, rapport)
            par_cle = {(c["source"], c["colonne"]): c for c in plan["cellules"]}
            hote = par_cle[("2.3", "crossLink_Leverages")]
            self.assertEqual(hote["avant"], "1.1")
            self.assertEqual(hote["apres"], "1.1;6.1.1.1.1.1")

    def test_C7_l_autre_noeud_est_absent_du_csv(self):
        """La source cite un chemin sans rangee : l'inversion doit etre refusee."""
        with tempfile.TemporaryDirectory() as dossier:
            ecrire_csv(os.path.join(dossier, "mini.csv"), [
                noeud(1, "6.1", "Racine"),
                noeud(2, "6.1.1.1.1.1", "Alpha", Leverages="9.9"),
            ])
            doc = document([
                (1, "Alpha (6.1.1.1.1.1)", "Leverages", "Nulle part (9.9)",
                 "inverser le sens", "l'epreuve echoue dans un seul sens"),
            ])
            with open(os.path.join(dossier, "mini.md"), "w", encoding="utf-8") as f:
                f.write(doc)
            code, rapport, plan = mod.executer(
                dossier, os.path.join(dossier, "mini.csv"), [("mini", "mini.md")])
            self.assertEqual(code, 2, rapport)
            self.assertIn("le noeud 9.9 n'existe pas dans le CSV", rapport)
            self.assertIsNone(plan)


if __name__ == "__main__":
    unittest.main()
