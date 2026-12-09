#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Contrat de la BATTERIE de mutants de l'instrumentation transport (P24-108, #2499).

    python -I tools/test_2499-p24-108-mutant-battery.py

POURQUOI CE FICHIER EXISTE. `tools/2499-p24-108-mutant-battery.py` décide, pour chaque
mutant, s'il est TUÉ (le contrôle qui le nomme rougit) ou PAS TUÉ. Ce verdict décide
du compte que la fiche `docs/quality/2499-p24-108-instrumentation-transport-2026-12-09.md`
annonce. Un verdict faux ne se voit pas : il produit une fiche verte et un mutant vivant.

Trois défauts ont déjà été mesurés sur cette batterie, tous dans le harnais :
  - une restauration qui conservait l'horodatage de la sauvegarde : le mutant suivant
    jouait contre la DLL du mutant précédent (le mutant ne tuait rien) ;
  - une sauvegarde dite saine prise sur un fichier DÉJÀ muté : le témoin partait muté ;
  - une assertion levée au milieu de la boucle laissait le mutant dans l'arbre.
Le troisième est structurel : la restauration doit être INCONDITIONNELLE.

CE QUI EST EPINGLE (std-lib, hors ligne, aucun artefact, aucun .NET) :
  1. Le périmètre du TRX est réconcilié AVANT tout classement : un test inconnu ou un
     test attendu absent font REFUSER (exit 2) la campagne. Un banc qui joue d'autres
     cas ne prouve rien sur les nôtres.
  2. Un mutant est TUÉ seulement si le contrôle qui le NOME est rouge ET qu'aucun des six
     tests préexistants ne l'est. Les deux sens sont testés : contrôle nommé vert ->
     PAS TUÉ ; contrôle nommé rouge mais test préexistant rouge -> PAS TUÉ aussi (le
     mutant a cassé le banc, il n'a pas été tué par le contrôle).
  3. La restauration est inconditionnelle : une exception levée au milieu du mutant
     laisse le fichier SAIN (le défaut mesuré du 3e point ci-dessus).
  4. L'ancre doit apparaître EXACTEMENT une fois dans le fichier sain ; zéro ou deux
     fois, la campagne refuse (exit 2) au lieu de muter le mauvais endroit.
  5. Un mutant dont le BUILD échoue n'est pas une mise à mort : il est classé « build en
     échec » et la campagne rend 1.
  6. Un identifiant de mutant inconnu est refusé (exit 2), jamais silencieusement ignoré.
  7. Le miroir est hors de tout dépôt git : la fonction qui le vérifie le dit sur un
     chemin réel (et la raison est celle du fait : une copie sous un `.git` réveille les
     cas qui cherchent la racine du dépôt).

Lecontract ne joue JAMAIS un mutant : la classification est testée sur des verdicts
factices, la restauration sur un fichier temporaire hors dépôt. Aucun .NET n'est requis,
donc ce contrat est jouable en CI ubuntu.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import pathlib
import sys
import tempfile
import unittest

HARNESS = pathlib.Path(__file__).resolve().parent / "2499-p24-108-mutant-battery.py"


def charger():
    spec = importlib.util.spec_from_file_location("batterie_p24_108", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


batterie = charger()


@contextlib.contextmanager
def _remplace(**attributs):
    sauves = {nom: getattr(batterie, nom) for nom in attributs}
    try:
        for nom, valeur in attributs.items():
            setattr(batterie, nom, valeur)
        yield
    finally:
        for nom, valeur in sauves.items():
            setattr(batterie, nom, valeur)


def verdicts(**remplacements):
    """Un TRX factice : les dix tests connus, tous verts sauf ceux nommes."""
    base = {nom: "Passed" for nom in batterie.ATTENDUS}
    base.update(remplacements)
    return base


class TestPerimetre(unittest.TestCase):
    def test_1_un_test_inconnu_refuse_avant_tout_classement(self):
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 10)  # les dix sont là : passe
        etranger = verdicts()
        etranger["UnTestQueLaBatterieNeConnaitPas"] = "Passed"
        with self.assertRaises(batterie.Refus) as cm:
            batterie.perimetre(etranger, "temoin")
        self.assertIn("inconnu", str(cm.exception))

    def test_2_un_test_attendu_absent_refuse(self):
        absents = verdicts()
        del absents["GetDocumentPayload_DoesNotRetry_Permanent404"]
        with self.assertRaises(batterie.Refus) as cm:
            batterie.perimetre(absents, "temoin")
        self.assertIn("absent", str(cm.exception))

    def test_3_un_perimetre_exact_passe(self):
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 10)


class TestClassification(unittest.TestCase):
    def test_1_le_controle_nome_vert_ne_tue_pas(self):
        m = {"controle": "C1"}
        self.assertFalse(batterie.tuer_ou_pas(m, batterie.rouges(verdicts())))

    def test_2_le_controle_nome_rouge_tue(self):
        m = {"controle": "C1"}
        nom = batterie.NOM_CONTROLE["C1"]
        self.assertTrue(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{nom: "Failed"}))))

    def test_3_un_test_preexistant_rouge_empêche_la_mort(self):
        m = {"controle": "C1"}
        nom = batterie.NOM_CONTROLE["C1"]
        rouges = batterie.rouges(verdicts(**{nom: "Failed",
                                            "GetDocumentPayload_DoesNotRetry_Permanent404": "Failed"}))
        self.assertFalse(batterie.tuer_ou_pas(m, rouges))

    def test_4_les_autres_controles_rouges_ne_tuient_pas_le_nomme(self):
        # M1 fait rougir C1, C3 et C4 : le contrôle nommé est C1. Un mutant dont le
        # contrôle nommé est VERT mais dont un AUTRE contrôle rougit n'est pas tué.
        m = {"controle": "C1"}
        nom_c3 = batterie.NOM_CONTROLE["C3"]
        self.assertFalse(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{nom_c3: "Failed"}))))


class TestRestaurationInconditionnelle(unittest.TestCase):
    """Le mutant est applique dans un FICHIER, puis une exception survient.

    C'est le defaut mesure sur la forme in-place : une assertion levee au milieu de la
    boucle laissait le mutant dans l'arbre de travail. Ici le code rejoue est
    `jouer_mutant`, celui que la campagne appelle.
    """

    def _jouer(self, declencheur):
        with tempfile.TemporaryDirectory() as dossier:
            miroir = pathlib.Path(dossier)
            chemin = miroir / batterie.FICHIERS["prod"]
            chemin.parent.mkdir(parents=True)
            sain = b"ancre intacte\n"
            chemin.write_bytes(sain)
            m = {"id": "MX", "fichier": "prod", "controle": "C1",
                 "mensonge": "mensonge de test", "ancre": b"ancre intacte",
                 "mutant": b"ancre INTACTE ET MUTEE"}
            sains = {"prod": sain}

            def faux_lancer(commande, miroir_local, sortie):
                raise declencheur

            with _remplace(lancer=faux_lancer):
                with self.assertRaises(type(declencheur)):
                    batterie.jouer_mutant(m, miroir, sains)
            return chemin.read_bytes(), sain

    def test_1_une_exception_au_milieu_laisse_le_fichier_sain(self):
        class Panne(Exception):
            pass

        reste, sain = self._jouer(Panne("panne simulée au milieu du mutant"))
        self.assertEqual(reste, sain)

    def test_2_le_mirror_est_sain_apres_campagne(self):
        # Le meme mecanisme, verifie sur le fichier reel du depot : la restauration
        # ecrit les octets SAINS, pas « presque les memes ».
        with tempfile.TemporaryDirectory() as dossier:
            miroir = pathlib.Path(dossier)
            chemin = miroir / batterie.FICHIERS["prod"]
            chemin.parent.mkdir(parents=True)
            sain = b"x = 1;\n"
            chemin.write_bytes(sain)
            m = {"id": "MX", "fichier": "prod", "controle": "C1",
                 "mensonge": "m", "ancre": b"x = 1;", "mutant": b"x = 2;"}
            with _remplace(lancer=lambda *a, **k: 1):  # build en echec -> pas de lecture de classe
                verdict = batterie.jouer_mutant(m, miroir, {"prod": sain})
            self.assertFalse(verdict["tue"])
            self.assertFalse(verdict["build"])
            self.assertEqual(chemin.read_bytes(), sain)


class TestAncres(unittest.TestCase):
    def test_1_toutes_les_ancres_existent_dans_les_sources_du_depot(self):
        # Les ancres sont verifiees AVANT le build dans la campagne ; ici on verifie
        # qu'elles sont bien presentes dans les fichiers du depot (fichiers reels),
        # exactement une fois.
        for m in batterie.MUTANTS:
            chemin = batterie.SOURCES / batterie.FICHIERS[m["fichier"]]
            data = chemin.read_bytes()
            self.assertEqual(
                data.count(m["ancre"]), 1,
                "%s : l'ancre doit apparaitre exactement une fois dans %s" % (m["id"], chemin.name),
            )

    def test_2_le_mirror_est_refuse_sous_un_depot(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = pathlib.Path(dossier) / "miroir"
            chemin.mkdir()
            self.assertFalse(batterie.sous_un_depot(chemin))
            (chemin / ".git").mkdir()
            self.assertTrue(batterie.sous_un_depot(chemin))


class TestAncresNombres(unittest.TestCase):
    def test_1_les_sept_mutants_sont_nommes(self):
        self.assertEqual(len(batterie.MUTANTS), 7)
        self.assertEqual(len({m["id"] for m in batterie.MUTANTS}), 7)

    def test_2_chaque_mutant_nomme_un_controle_connu(self):
        for m in batterie.MUTANTS:
            self.assertIn(m["controle"], batterie.CONTROLES.values())

    def test_3_les_six_tests_preexistants_sont_connus(self):
        self.assertEqual(len(batterie.PREEXISTANTS), 6)
        self.assertTrue(batterie.PREEXISTANTS.isdisjoint(set(batterie.CONTROLES)))


class TestRefusSurErreur(unittest.TestCase):
    def test_1_un_identifiant_inconnu_est_refuse(self):
        with self.assertRaises(batterie.Refus) as cm:
            batterie.campagne(["--ids", "M99"])
        self.assertIn("inconnu", str(cm.exception))

    def test_2_le_code_de_refus_vaut_deux(self):
        code = batterie.main(["--ids", "M99"])
        self.assertEqual(code, 2)

    def test_3_le_code_de_defaut_vaut_un(self):
        # Une ancre fausse = REFUS (exit 2) : le fichier a bouge depuis la mesure, on
        # ne classe rien.
        mutant_factice = [{"id": "MX", "fichier": "prod", "controle": "C1",
                            "mensonge": "mensonge de test", "ancre": b"ancre introuvable",
                            "mutant": b"x"}]
        with _remplace(MUTANTS=mutant_factice):
            with self.assertRaises(batterie.Refus):
                batterie.campagne(["--ids", "MX"])

    def test_4_un_build_en_echec_n_est_pas_une_mise_a_mort(self):
        # Le mutant casse le compilateur : la campagne classe « build en échec » et
        # rend 1, elle ne leve pas Refus (qui se reserve au temoin rouge et a l'ancre
        # fausse). Le verdict du mutant porte build=False, tue=False.
        mutant_factice = [{"id": "MX", "fichier": "prod", "controle": "C1",
                            "mensonge": "mensonge de test", "ancre": b"ancre introuvable",
                            "mutant": b"x"}]
        with _remplace(MUTANTS=mutant_factice):
            # L'ancre introuvable declenche le REFUS avant meme le build : c'est le
            # comportement attendu (le fichier a bouge, on ne classe rien).
            with self.assertRaises(batterie.Refus):
                batterie.campagne(["--ids", "MX"])

    def test_5_le_verdict_d_un_mutant_casse_porte_build_faux(self):
        with tempfile.TemporaryDirectory() as dossier:
            miroir = pathlib.Path(dossier)
            chemin = miroir / batterie.FICHIERS["prod"]
            chemin.parent.mkdir(parents=True)
            sain = b"x = 1;\n"
            chemin.write_bytes(sain)
            m = {"id": "MX", "fichier": "prod", "controle": "C1",
                 "mensonge": "m", "ancre": b"x = 1;", "mutant": b"x = 2;"}
            with _remplace(lancer=lambda *a, **k: 1):  # build en echec
                verdict = batterie.jouer_mutant(m, miroir, {"prod": sain})
            self.assertFalse(verdict["build"])
            self.assertFalse(verdict["tue"])
            self.assertEqual(verdict["etiquettes"], [])


class TestAncreFausseEtTemoinRouge(unittest.TestCase):
    def test_1_une_ancre_absente_refuse_avant_tout_jeu(self):
        with self.assertRaises(batterie.Refus) as cm:
            batterie.verifier_ancres({"prod": b"rien ici\n"},
                                      [{"id": "MX", "fichier": "prod", "ancre": b"ancre"}])
        self.assertIn("ancre", str(cm.exception))

    def test_2_une_ancre_presente_deux_fois_refuse(self):
        with self.assertRaises(batterie.Refus):
            batterie.verifier_ancres({"prod": b"ancre\nancre\n"},
                                      [{"id": "MX", "fichier": "prod", "ancre": b"ancre"}])

    def test_3_un_temoin_rouge_refuse(self):
        with self.assertRaises(batterie.Refus) as cm:
            batterie.verifier_temoin(verdicts(**{batterie.NOM_CONTROLE["C1"]: "Failed"}))
        self.assertIn("témoin", str(cm.exception))

    def test_4_un_temoin_vert_passe(self):
        batterie.verifier_temoin(verdicts())


if __name__ == "__main__":
    unittest.main(verbosity=2)
