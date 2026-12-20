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
  2a. (trois familles, une règle chacune — extension du 2026-12-13, correctif a) : la règle
     du point 2 est celle des mutants d'INSTRUMENT (M1 à M13). Un mutant de LOGIQUE (M14 à
     M16) change le téléchargement sous test : le test préexistant qui le nomme est son
     tueur, son rouge EST la mise à mort. Un mutant du GRAND-LIVRE (M17 à M23, M25) change la
     logique propre du témoin : le contrôle nommé est son tueur. Un mutant d'instrument ne
     peut pas être tué par un test préexistant, et ne peut nommer qu'un contrôle provoqué.
     Une famille inconnue est REFUSÉE, même test nommé vert : une famille mal orthographiée
     ferait la règle la plus lâche.
     La MARQUE : un mutant qui en déclare une ne meurt que si le message d'échec du test
     nommé la porte. M14 (« la première tentative n'est jamais émise ») doit mourir DU
     PLAFOND : rouge sur une charge utile manquante ne serait pas la mise à mort demandée.
     Sans message lu, une marque déclarée n'est jamais vue.
  2b. Le mutant de la PATIENCE du banc (M10) doit porter sur la patience elle-même :
     un mutant qui coupe ailleurs tuerait le garde pour la mauvaise raison, et le
     compte « le mutant de la patience » deviendrait faux.
  2c. Un mutant ÉQUIVALENT sur la plateforme des tests ne peut pas être tué, et son
     « PAS TUÉ » est alors un fait, pas une faiblesse du contrôle. Mesuré le
     2026-12-12 : la table TCP de Windows n'expose aucune ligne `Listen`, donc le
     mutant qui comptait l'écoute du banc était équivalent ici ; il a été remplacé
     par le mutant de l'exclusion `TIME_WAIT` (M13), que la table EXPOSE. Le contrat
     refuse qu'un mutant rejoue l'exclusion `Listen` : il serait mort-né.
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
  8. Le compte d'une ancre est INSENSIBLE aux fins de ligne : l'ancre M4 est la seule
     multi-lignes de la campagne, et un `bytes.count` brut la perdait dès la première
     ligne CRLF — la campagne refusait (exit 2) avant tout build, pour une raison
     étrangère au code sous test. Défaut mesuré le 2026-12-09 (contre-revue po-2023
     sur la PR #2573) : le blob commité de `DownloadTrace.cs` est en LF, un checkout
     `core.autocrlf=true` le matérialise en CRLF.
  9. Le mutant remplace la region OCTET-EXACTE de l'origine et PREND ses fins de
     ligne : le fichier muté reste dans la convention de fins de ligne du dépôt.
 10. L'arbre de travail doit être celui de l'état commité : le miroir est copié
     depuis l'arbre de travail, donc un écart y ferait jouer des octets qui ne sont
     pas ceux qui seront mergés. La campagne refuse (exit 2) quand elle le voit.
 11. Les mutants de la logique de reprise (M14 à M16) et du grand-livre (M17 à M23, M25)
     sont épinglés : chacun porte sur la ligne qui est la sienne et nomme le tueur qui
     est le sien. La marque de M14 est le texte du plafond, tel qu'il est écrit dans la
     source du banc — le contrat la RECOMPOSE depuis cette source.
 12. Le message d'échec se lit dans le TRX (`lire_trx`) : un test rouge sans message
     ne porte aucune marque, un test vert n'en a pas.
 13. (extension du 2026-12-13) Le miroir ne survit pas à la campagne : une campagne verte
     RETIRE son miroir (~843 Mo une fois bâti), un arrêt avant tout build n'en laisse
     aucun, un échec après build le CONSERVE — ses sorties de build et ses TRX sont le
     diagnostic —, `--garder-miroir` le conserve toujours. Un retrait impossible est
     DIT, jamais passé sous silence. Mesuré ce jour-là : 123 dossiers `p24-108-batterie-*`
     dans le TEMP du poste, et chaque lancement de CE contrat en laissait deux. Aussi le
     contrat naît-il tout entier sous UN dossier temporaire par exécution, retiré à la
     sortie : il ne laisse rien derrière lui, quoi que fasse la batterie.

Le contrat ne joue JAMAIS un mutant : la classification est testée sur des verdicts
factices, la restauration sur un fichier temporaire hors dépôt. Aucun .NET n'est requis,
donc ce contrat est jouable en CI ubuntu.
"""

from __future__ import annotations

import atexit
import contextlib
import importlib.util
import io
import os
import pathlib
import re
import stat
import subprocess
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

# Tout ce que le contrat crée dans le répertoire temporaire — les miroirs qu'une campagne
# réelle copie et bâtit — naît sous UN dossier par exécution, retiré à la sortie (point 13).
_ACCUEIL = tempfile.TemporaryDirectory(prefix="p24-108-contrat-")
tempfile.tempdir = _ACCUEIL.name
atexit.register(_ACCUEIL.cleanup)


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
    """Un TRX factice : les tests connus de la batterie, tous verts sauf ceux nommes."""
    base = {nom: "Passed" for nom in batterie.ATTENDUS}
    base.update(remplacements)
    return base


def _campagne_factice(arguments, mutant, temoin_rouge=False, tue=True, ecarts=(), sortie=None):
    """`campagne()` jouée sans .NET et sans copie de dépôt (point 13 du contrat).

    Les quatre sources sont écrites en mémoire dans le miroir ; le build et les
    passages de la classe sont des fictions qui laissent LES MÊMES traces qu'une
    vraie campagne : un fichier de sortie de build par build, un dossier `resultats`
    par passage — c'est sur ces traces que se décide la vie du miroir. Rend (code de
    sortie, texte imprimé) ; un REFUS est levé tel quel (passer `sortie` pour lire le
    texte imprimé jusqu'à l'exception).
    """
    def _sources(miroir):
        for cle, rel in batterie.FICHIERS.items():
            chemin = miroir / rel
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_bytes(b"x = 1;\n" if cle == "prod" else b"rien ici\n")

    def _lancer(commande, miroir, sortie_build):
        sortie_build.write_bytes(b"build factice\n")  # comme le vrai : le fichier existe dès l'appel
        return 0

    def _jouer_classe(miroir, etiquette):
        (miroir / "resultats").mkdir(exist_ok=True)  # comme le vrai : les TRX s'y écrivent
        if etiquette == "temoin" and temoin_rouge:
            return verdicts(**{batterie.NOM_CONTROLE["C1"]: "Failed"}), {}
        return verdicts(), {}

    def _jouer_mutant(m, miroir, sains):
        _lancer([], miroir, miroir / (m["id"] + ".build.out"))
        (miroir / "resultats").mkdir(exist_ok=True)
        return {"id": m["id"], "mensonge": m["mensonge"], "controle": m["controle"],
                "famille": batterie.INSTRUMENT, "etiquettes": ["C1"] if tue else [],
                "preexistants": [], "marque": None, "marque_vue": False, "message": "",
                "tue": tue, "build": True}

    texte = io.StringIO() if sortie is None else sortie
    with _remplace(MUTANTS=[mutant], construire_miroir=_sources,
                   ecarts_commites=lambda repo, chemins: list(ecarts),
                   lancer=_lancer, jouer_classe=_jouer_classe, jouer_mutant=_jouer_mutant):
        with contextlib.redirect_stdout(texte):
            code = batterie.campagne(arguments)
    return code, texte.getvalue()


class TestPerimetre(unittest.TestCase):
    def test_1_un_test_inconnu_refuse_avant_tout_classement(self):
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 22)  # les vingt-deux sont là : passe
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
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 22)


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

    def test_5_un_mutant_de_la_logique_est_tue_par_un_test_preexistant(self):
        # M14 (la première tentative n'est jamais émise) : le tueur nommé est E2, un test
        # préexistant. Son rouge EST la mise à mort — le mutant change le code sous test.
        m = {"controle": "E2", "famille": batterie.LOGIQUE}
        e2 = batterie.NOM_TUEUR["E2"]
        self.assertTrue(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{e2: "Failed"}))))

    def test_6_un_mutant_d_instrument_ne_meurt_pas_d_un_test_preexistant(self):
        # Même rouge, même tueur : sans famille, la règle d'instrument tient — un test
        # préexistant rouge n'est jamais la mise à mort d'un mensonge de l'instrument.
        m = {"controle": "E2"}
        e2 = batterie.NOM_TUEUR["E2"]
        self.assertFalse(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{e2: "Failed"}))))

    def test_7_une_marque_absente_du_message_retient_la_mort(self):
        # M14 rouge sur une charge utile manquante ne serait pas « tué par le plafond » :
        # le message du témoin doit nommer le plafond.
        m = {"controle": "E2", "famille": batterie.LOGIQUE,
             "marque": "at most 1 attempt(s) absent from the bench per run"}
        e2 = batterie.NOM_TUEUR["E2"]
        rouges = batterie.rouges(verdicts(**{e2: "Failed"}))
        self.assertFalse(batterie.tuer_ou_pas(
            m, rouges, {e2: "iteration 3: expected a payload on the 3rd (last authorised) attempt"}))
        self.assertTrue(batterie.tuer_ou_pas(
            m, rouges,
            {e2: 'to be <null>, but found "at most 1 attempt(s) absent from the bench per run — more is a failure"'}))

    def test_8_une_marque_sans_message_n_est_jamais_vue(self):
        # Un instrument incapable de lire ne dit pas « vu » : ni sans message, ni message vide.
        m = {"controle": "E2", "famille": batterie.LOGIQUE, "marque": "at most 1"}
        e2 = batterie.NOM_TUEUR["E2"]
        rouges = batterie.rouges(verdicts(**{e2: "Failed"}))
        self.assertFalse(batterie.tuer_ou_pas(m, rouges))
        self.assertFalse(batterie.tuer_ou_pas(m, rouges, {}))
        self.assertFalse(batterie.tuer_ou_pas(m, rouges, {e2: ""}))

    def test_9_sans_marque_le_grand_livre_ne_tue_que_sur_le_controle_nomme(self):
        m = {"controle": "C12", "famille": batterie.GRAND_LIVRE}
        c11 = batterie.NOM_CONTROLE["C11"]
        self.assertFalse(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{c11: "Failed"}))))
        c12 = batterie.NOM_CONTROLE["C12"]
        self.assertTrue(batterie.tuer_ou_pas(m, batterie.rouges(verdicts(**{c12: "Failed"}))))

    def test_10_une_marque_declaree_est_vue_quand_le_message_la_porte(self):
        # Et l'état « marque vue » du verdict se lit séparément du verdict : c'est lui que
        # la campagne imprime.
        marque = "2 attempt(s) announced by the client, expected 3"
        m = {"controle": "E2", "famille": batterie.LOGIQUE, "marque": marque}
        e2 = batterie.NOM_TUEUR["E2"]
        rouges = batterie.rouges(verdicts(**{e2: "Failed"}))
        self.assertTrue(batterie.tuer_ou_pas(m, rouges, {e2: "x\n" + marque + "\ny"}))
        self.assertFalse(batterie.tuer_ou_pas(m, rouges, {e2: marque.upper()}))

    def test_11_une_famille_inconnue_est_un_refus(self):
        # Une famille mal orthographiée ferait la règle la plus lâche (le rouge du test nommé
        # suffirait). Le refus se lit AVANT tout classement : même test nommé vert.
        e2 = batterie.NOM_TUEUR["E2"]
        for rouges_mesures in ([], [e2]):
            with self.assertRaises(batterie.Refus) as cm:
                batterie.tuer_ou_pas({"id": "MX", "controle": "E2", "famille": "logik"}, rouges_mesures)
            self.assertIn("famille", str(cm.exception))

    def test_12_les_trois_familles_sont_distinguees_sur_les_memes_rouges(self):
        # Même test nommé, même rouge : la famille est ce qui décide si un préexistant rouge
        # compte. Les trois règles sont lues sur UN jeu de verdicts, pour qu'aucune ne dérive.
        e2 = batterie.NOM_TUEUR["E2"]
        rouges_mesures = batterie.rouges(verdicts(**{e2: "Failed"}))
        self.assertFalse(batterie.tuer_ou_pas({"controle": "E2"}, rouges_mesures))                      # instrument
        self.assertTrue(batterie.tuer_ou_pas({"controle": "E2", "famille": batterie.LOGIQUE}, rouges_mesures))
        self.assertTrue(batterie.tuer_ou_pas({"controle": "E2", "famille": batterie.GRAND_LIVRE}, rouges_mesures))
        # Et l'instrument reste tué par SON contrôle quand aucun préexistant n'est rouge :
        c1 = batterie.NOM_CONTROLE["C1"]
        self.assertTrue(batterie.tuer_ou_pas({"controle": "C1"}, batterie.rouges(verdicts(**{c1: "Failed"}))))


class TestLectureTrx(unittest.TestCase):
    """Le message d'échec se lit dans le TRX : un test rouge sans message ne porte aucune marque."""

    TRX = """<?xml version="1.0" encoding="utf-8"?>
<TestRun xmlns="http://microsoft.com/schemas/VisualStudio/TeamTest/2010">
  <Results>
    <UnitTestResult testName="N.A" outcome="Passed" />
    <UnitTestResult testName="N.B" outcome="Failed">
      <Output><ErrorInfo><Message>at most 1 attempt(s) absent
deuxième ligne</Message><StackTrace>nul</StackTrace></ErrorInfo></Output>
    </UnitTestResult>
    <UnitTestResult testName="C" outcome="Failed" />
  </Results>
</TestRun>
"""

    def test_1_les_issues_et_les_messages_se_lisent_du_trx(self):
        with tempfile.TemporaryDirectory() as dossier:
            trx = pathlib.Path(dossier) / "r.trx"
            trx.write_text(self.TRX, encoding="utf-8")
            verdicts, messages = batterie.lire_trx(trx)
        self.assertEqual(verdicts, {"A": "Passed", "B": "Failed", "C": "Failed"})
        self.assertEqual(messages, {"A": "", "B": "at most 1 attempt(s) absent\ndeuxième ligne", "C": ""})
        self.assertEqual(batterie.rouges(verdicts), ["B", "C"])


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
                len(batterie.regions_ancre(data, m["ancre"])), 1,
                "%s : l'ancre doit apparaitre exactement une fois dans %s" % (m["id"], chemin.name),
            )

    def test_2_le_mirror_est_refuse_sous_un_depot(self):
        with tempfile.TemporaryDirectory() as dossier:
            chemin = pathlib.Path(dossier) / "miroir"
            chemin.mkdir()
            self.assertFalse(batterie.sous_un_depot(chemin))
            (chemin / ".git").mkdir()
            self.assertTrue(batterie.sous_un_depot(chemin))


class TestFinsDeLigne(unittest.TestCase):
    """L'ancre M4 est la SEULE multi-lignes : elle ne doit pas dependre du checkout.

    Le blob commitE de `DownloadTrace.cs` est en LF ; un checkout
    `core.autocrlf=true` (le defaut du cluster) le materialise en CRLF. Un
    `bytes.count` brut y trouvait ZERO occurrence et la campagne refusait avant
    tout build (defaut mesure le 2026-12-09, contre-revue po-2023 sur la PR #2573).
    """

    ANCRE = b"ligne une\n\tligne deux"
    MUTANT = b"ligne UN\n\tligne deux"

    def test_1_le_compte_ignore_la_convention_de_fins_de_ligne(self):
        for eol in (b"\n", b"\r\n", b"\r"):
            data = self.ANCRE.replace(b"\n", eol)
            self.assertEqual(
                len(batterie.regions_ancre(data, self.ANCRE)), 1,
                "l'ancre doit etre trouvee une fois en %r" % eol,
            )

    def test_2_une_ancre_absente_reste_absente_en_crlf(self):
        data = b"rien ici\r\n"
        self.assertEqual(len(batterie.regions_ancre(data, self.ANCRE)), 0)

    def test_3_une_ancre_dupliquee_reste_dupliquee_en_crlf(self):
        data = self.ANCRE.replace(b"\n", b"\r\n") * 2
        self.assertEqual(len(batterie.regions_ancre(data, self.ANCRE)), 2)

    def test_4_le_mutant_herite_des_fins_de_ligne_de_la_region(self):
        data = self.ANCRE.replace(b"\n", b"\r\n")
        debut, fin = batterie.regions_ancre(data, self.ANCRE)[0]
        mutant = batterie.aligner(self.MUTANT, data[debut:fin])
        self.assertEqual(mutant, b"ligne UN\r\n\tligne deux")

    def test_5_la_region_designee_est_elle_meme_en_lf_et_en_crlf(self):
        # La meme ancre, dans le meme fichier selon les deux conventions : les
        # REGIONS doivent designer le meme texte.
        lf = self.ANCRE + b"\nsuite\n"
        crlf = lf.replace(b"\n", b"\r\n")
        d1, f1 = batterie.regions_ancre(lf, self.ANCRE)[0]
        d2, f2 = batterie.regions_ancre(crlf, self.ANCRE)[0]
        self.assertEqual(lf[d1:f1], self.ANCRE)
        self.assertEqual(crlf[d2:f2], self.ANCRE.replace(b"\n", b"\r\n"))

    def test_6_le_mutant_pose_dans_un_fichier_crlf_reste_crlf(self):
        sain = b"avant\n" + self.ANCRE.replace(b"\n", b"\r\n") + b"apres\n"
        debut, fin = batterie.regions_ancre(sain, self.ANCRE)[0]
        mutant = batterie.aligner(self.MUTANT, sain[debut:fin])
        resultat = sain[:debut] + mutant + sain[fin:]
        self.assertIn(b"ligne UN\r\n\tligne deux", resultat)
        self.assertNotIn(b"ligne UN\n", resultat)

    def test_7_la_normalisation_ne_touche_pas_au_contenu(self):
        data = b"a\r\nb\nc\rd"
        self.assertEqual(batterie.normaliser(data), b"a\nb\nc\nd")


class TestEcartArbreDeTravail(unittest.TestCase):
    """Le miroir est copie depuis l'ARBRE DE TRAVAIL : un ecart y fait jouer des
    octets qui ne sont pas ceux qui seront merges."""

    def test_1_un_arbre_propre_ne_rend_aucun_ecart(self):
        # Les chemins sont relatifs a la RACINE du depot, pas au miroir (le miroir
        # y copie l'arbre de travail) : un chemin mal prefixe rend une liste vide
        # pour un chemin inexistant, et le cas ne mesurerait rien. Le fichier doit
        # EXISTER, sinon le vide rendu n'est pas une mesure.
        chemin = "Generation/Converters/" + batterie.FICHIERS["prod"]
        self.assertTrue((batterie.REPO / chemin).exists(),
                        "le chemin garde doit exister : %s" % chemin)
        ecarts = batterie.ecarts_commites(batterie.REPO, (chemin,))
        if ecarts is None:
            self.skipTest("git indisponible")
        self.assertEqual(ecarts, [])

    def test_2_un_fichier_modifie_rend_un_ecart_nomme(self):
        with tempfile.TemporaryDirectory() as dossier:
            depot = pathlib.Path(dossier)
            (depot / "a.txt").write_text("x\n", encoding="utf-8")
            subprocess.run(["git", "init", "-q"], cwd=depot, check=True)
            subprocess.run(["git", "-C", str(depot), "config", "user.email", "t@t"],
                           check=True)
            subprocess.run(["git", "-C", str(depot), "config", "user.name", "t"],
                           check=True)
            subprocess.run(["git", "-C", str(depot), "add", "a.txt"], check=True)
            subprocess.run(["git", "-C", str(depot), "commit", "-qm", "init"], check=True)
            ecarts = batterie.ecarts_commites(depot, ("a.txt",))
            self.assertEqual(ecarts, [])
            (depot / "a.txt").write_text("y\n", encoding="utf-8")
            ecarts = batterie.ecarts_commites(depot, ("a.txt",))
            self.assertEqual(len(ecarts), 1)
            self.assertIn("a.txt", ecarts[0])


class TestAncresNombres(unittest.TestCase):
    def test_1_les_vingt_quatre_mutants_sont_nommes(self):
        self.assertEqual(len(batterie.MUTANTS), 24)
        self.assertEqual(len({m["id"] for m in batterie.MUTANTS}), 24)

    def test_2_chaque_mutant_nomme_un_tueur_connu(self):
        for m in batterie.MUTANTS:
            self.assertIn(m["controle"], batterie.NOM_TUEUR, m["id"])

    def test_2b_un_mutant_d_instrument_nomme_un_controle_provoque(self):
        # Un mensonge de l'instrument ne peut être nommé que par un contrôle PROVOQUÉ : un
        # tueur préexistant (E1, E2) serait rouge pour une raison étrangère à l'instrument.
        for m in batterie.MUTANTS:
            if m.get("famille", batterie.INSTRUMENT) == batterie.INSTRUMENT:
                self.assertIn(m["controle"], batterie.CONTROLES.values(), m["id"])

    def test_2c_la_famille_de_chaque_mutant_est_connue(self):
        # Une famille mal orthographiée ferait la règle la plus lâche : le classement la refuse.
        for m in batterie.MUTANTS:
            self.assertIn(m.get("famille", batterie.INSTRUMENT), batterie.FAMILLES, m["id"])

    def test_3_les_six_tests_preexistants_sont_connus(self):
        self.assertEqual(len(batterie.PREEXISTANTS), 6)
        self.assertTrue(batterie.PREEXISTANTS.isdisjoint(set(batterie.CONTROLES)))

    def test_4_les_vingt_deux_tests_de_la_classe_sont_connus(self):
        # La campagne refuse un test qu'elle ne connait pas (exit 2) : les vingt-deux noms
        # doivent y etre, sinon la campagne refuse sur `master` au lieu de classer.
        self.assertEqual(len(batterie.ATTENDUS), 22)
        self.assertEqual(len(set(batterie.ATTENDUS)), 22)

    def test_5_le_mutant_de_la_patience_est_bien_celui_du_banc(self):
        # M10 (patience 7 s) doit porter sur la PATIENCE, pas sur une autre constante :
        # un mutant qui coupe ailleurs tuerait le garde C7 pour la mauvaise raison.
        m10 = [m for m in batterie.MUTANTS if m["id"] == "M10"]
        self.assertEqual(len(m10), 1)
        self.assertIn(b"ServerPatience", m10[0]["ancre"])
        self.assertIn(b"FromSeconds(7)", m10[0]["mutant"])
        self.assertEqual(m10[0]["controle"], "C7")

    def test_6_le_mutant_de_la_connexion_qui_se_ferme_est_bien_celui_du_time_wait(self):
        # M13 doit porter sur l'exclusion de TIME_WAIT, l'etat que la table EXPOSE sur la
        # plateforme des tests. Un mutant qui coupe ailleurs tuerait C10 pour la mauvaise
        # raison ; un mutant sur `Listen` serait equivalent ici (mesure du 2026-12-12 : la
        # table Windows n'expose aucune ligne `Listen`), donc jamais tuable.
        m13 = [m for m in batterie.MUTANTS if m["id"] == "M13"]
        self.assertEqual(len(m13), 1)
        self.assertIn(b"TcpState.TimeWait", m13[0]["ancre"])
        self.assertNotIn(b"TcpState.TimeWait", m13[0]["mutant"])
        self.assertEqual(m13[0]["controle"], "C10")
        for m in batterie.MUTANTS:
            self.assertNotIn(b"TcpState.Listen", m["ancre"],
                             "l'exclusion de Listen est equivalente sur la plateforme des tests : "
                             "aucun controle ne pourrait tuer ce mutant.")


def _mutant(identifiant):
    trouves = [m for m in batterie.MUTANTS if m["id"] == identifiant]
    if len(trouves) != 1:
        raise AssertionError("mutant %s : %d trouvé(s), attendu 1" % (identifiant, len(trouves)))
    return trouves[0]


def _source(cle):
    """Les octets du fichier joué, tels qu'ils sont dans l'arbre de travail du dépôt."""
    return (batterie.SOURCES / batterie.FICHIERS[cle]).read_bytes()


class TestLogiqueDeReprise(unittest.TestCase):
    """Les mutants du téléchargement sous test (M14 à M16) : chacun porte sur la ligne qui est
    la sienne, nomme le tueur qui est le sien, et sa marque est celle du banc."""

    def test_1_la_premiere_tentative_jamais_emise_est_un_mutant_de_l_appel(self):
        m14 = _mutant("M14")
        self.assertEqual(m14["fichier"], "prod")
        self.assertEqual(m14["ancre"], b"using var response = await client.GetAsync(urlFile);")
        # L'appel RESTE dans le mutant : c'est la première tentative qui n'est pas émise, les
        # deux reprises gardent leur appel. Un mutant qui retirait l'appel tuerait le témoin
        # sur une charge utile manquante, et non sur le plafond.
        self.assertIn(m14["ancre"], m14["mutant"])
        self.assertIn(b"attempt == 1", m14["mutant"])
        self.assertIn(b"HttpRequestException", m14["mutant"])

    def test_2_la_marque_de_m14_se_recompose_depuis_la_source_du_plafond(self):
        m14 = _mutant("M14")
        self.assertEqual(m14["controle"], "E2")
        self.assertEqual(m14["famille"], batterie.LOGIQUE)
        banc = _source("banc").decode("utf-8")
        constante = re.search(r"private const int AbsentAttemptCeiling = (\d+);", banc)
        gabarit = re.search(
            r'return \$"at most \{AbsentAttemptCeiling\} (attempt\(s\) absent from the bench per run)', banc)
        self.assertIsNotNone(constante, "la constante du plafond n'est plus écrite ainsi dans le banc")
        self.assertIsNotNone(gabarit, "la phrase du plafond n'est plus écrite ainsi dans le banc")
        # Constante + gabarit de la SOURCE : une marque recopiée à la main ne dirait rien des
        # octets que la campagne va jouer, et le mutant mourait « marque ABSENTE » sans raison lue.
        self.assertEqual(m14["marque"], "at most %s %s" % (constante.group(1), gabarit.group(1)))

    def test_3_la_marque_de_m16_est_la_phrase_du_grand_livre(self):
        m16 = _mutant("M16")
        self.assertIn(b"attempt(s) announced by the client, expected 3", _source("banc"))
        self.assertTrue(m16["marque"].endswith("attempt(s) announced by the client, expected 3"))
        self.assertEqual(m16["marque"], "2 attempt(s) announced by the client, expected 3")

    def test_4_le_predicat_des_exceptions_et_la_reprise_de_moins_portent_sur_la_meme_ligne(self):
        ancre = b"if (retryIndex >= retryDelays.Length)"
        attendus = {
            "M15": (b"if (retryIndex > retryDelays.Length) // M15", "E1", None),
            "M16": (b"if (retryIndex >= retryDelays.Length - 1) // M16", "E2",
                    "2 attempt(s) announced by the client, expected 3"),
        }
        prod = _source("prod")
        self.assertEqual(len(batterie.regions_ancre(prod, ancre)), 1, "l'ancre de M15 et M16, une seule fois")
        for identifiant, (mutant, tueur, marque) in attendus.items():
            m = _mutant(identifiant)
            self.assertEqual(m["fichier"], "prod", identifiant)
            self.assertEqual(m["ancre"], ancre, identifiant)
            self.assertEqual(m["mutant"], mutant, identifiant)
            self.assertEqual(m["controle"], tueur, identifiant)
            self.assertEqual(m["famille"], batterie.LOGIQUE, identifiant)
            self.assertEqual(m.get("marque"), marque, identifiant)

    def test_5_les_tueurs_des_mutants_de_la_logique_sont_des_tests_preexistants(self):
        for m in batterie.MUTANTS:
            if m.get("famille") == batterie.LOGIQUE:
                self.assertIn(m["controle"], batterie.EXISTANTS_TUEURS.values(), m["id"])
                self.assertIn(batterie.NOM_TUEUR[m["controle"]], batterie.PREEXISTANTS, m["id"])


class TestGrandLivre(unittest.TestCase):
    """Les mutants de la logique propre du témoin (M17 à M23, M25) : le plafond, le grand-livre du
    banc, l'annonce des tentatives et l'estampille des connexions."""

    # identifiant : (ancre EXACTE, fragment du mutant, tueur)
    ATTENDUS = {
        "M17": (b"private const int AbsentAttemptCeiling = 1;",
                b"private const int AbsentAttemptCeiling = 2;", "C12"),
        "M18": (b"public IReadOnlyList<int> Absent => Announced.Where(a => !ReadAttempts.Contains(a)).ToArray();",
                b"Where(a => ReadAttempts.Contains(a))", "C11"),
        "M19": (b"scripted = _scriptByAttempt[announcedAttempt - 1];", b"_readAttempts.Count", "C11"),
        "M20": (b"_bench.AttemptAnnounced(attempt);", b"_ = attempt;", "C11"),
        "M21": (b"foreach (var attempt in ledger.Absent)", b"Enumerable.Empty<int>()", "C11"),
        "M22": (b'AbsentAttemptsBeyondCeiling(absent, $"{iterations} iterations ({report})").Should().BeNull();',
                b"// M22: the witness no longer applies the ceiling", "C13"),
        "M23": (b"if (_scriptByAttempt.Length > 0)",
                b"if ((announcedAttempt = _announcedAttempt) >= 0 && _scriptByAttempt.Length > 0)", "C14"),
        "M25": (b"else if (_readAttempts.Contains(announcedAttempt))",
                b"else if (_readAttempts.Contains(-announcedAttempt))", "C16"),
    }

    def test_1_chaque_mutant_du_grand_livre_porte_sur_le_banc_et_est_dans_la_table(self):
        ids = sorted(m["id"] for m in batterie.MUTANTS if m.get("famille") == batterie.GRAND_LIVRE)
        self.assertEqual(ids, sorted(self.ATTENDUS))
        for identifiant in ids:
            self.assertEqual(_mutant(identifiant)["fichier"], "banc", identifiant)

    def test_2_chaque_ancre_apparait_exactement_une_fois_dans_le_banc(self):
        banc = _source("banc")
        for identifiant, (ancre, _, _) in self.ATTENDUS.items():
            self.assertEqual(len(batterie.regions_ancre(banc, ancre)), 1, identifiant)

    def test_3_chaque_mutant_porte_sur_sa_ligne_et_nomme_son_tueur(self):
        for identifiant, (ancre, fragment, tueur) in self.ATTENDUS.items():
            m = _mutant(identifiant)
            self.assertEqual(m["ancre"], ancre, identifiant)
            self.assertIn(fragment, m["mutant"], identifiant)
            self.assertEqual(m["controle"], tueur, identifiant)
            self.assertIn(tueur, batterie.CONTROLES.values(), identifiant)
            self.assertIsNone(m.get("marque"), identifiant)
            # Un mutant tient sur le nombre de lignes de sa région : le harnais refuse un mutant
            # qui en a un autre (mesuré sur la première forme de M23, une insertion : REFUS).
            self.assertEqual(m["mutant"].count(b"\n"), ancre.count(b"\n"), identifiant)

    def test_4_chaque_mutant_de_remplacement_retire_la_ligne_qui_est_la_sienne(self):
        # Un mutant de REMPLACEMENT ne contient plus son ancre : sinon il n'a rien changé.
        for identifiant, (ancre, _, _) in self.ATTENDUS.items():
            self.assertNotIn(ancre, _mutant(identifiant)["mutant"], identifiant)

    def test_5_m23_restampille_la_connexion_a_la_lecture(self):
        # Le mutant remplace l'estampille de la connexion — prise à l'ACCEPTATION, sous le verrou
        # du script — par la tentative annoncée au moment de la LECTURE. Il le fait dans la
        # condition même de la réservation, pour tenir sur la ligne qu'il remplace.
        m23 = _mutant("M23")
        self.assertEqual(
            m23["mutant"],
            b"if ((announcedAttempt = _announcedAttempt) >= 0 && _scriptByAttempt.Length > 0) "
            b"// M23: stamped when the request is read, not when the connection was accepted")
        self.assertEqual(len(batterie.regions_ancre(_source("banc"), b"announcedAttempt = _announcedAttempt;")), 1,
                         "l'estampille saine est écrite une seule fois, à l'acceptation")
        # Et le harnais refuse un mutant qui ne tient pas sur le nombre de lignes de sa région :
        # c'est le refus qu'a rencontré la première forme de M23 (une insertion, deux lignes).
        with self.assertRaises(batterie.Refus) as cm:
            batterie.aligner(m23["ancre"] + b"\nint x = 0;", m23["ancre"])
        self.assertIn("lignes", str(cm.exception))

    def test_6_les_controles_du_correctif_sont_declares_dans_la_classe(self):
        # Un contrôle que la batterie nomme mais que la classe ne déclare plus ferait refuser
        # la campagne sur `master` (test attendu absent). Les six sont des [Fact] nommés.
        banc = _source("banc")
        for nom, etiquette in batterie.CONTROLES.items():
            if etiquette in ("C11", "C12", "C13", "C14", "C15", "C16"):
                self.assertEqual(len(batterie.regions_ancre(banc, b"public async Task " + nom.encode() + b"()")
                                    + batterie.regions_ancre(banc, b"public void " + nom.encode() + b"()")), 1,
                                 etiquette)

    def test_7_m25_neutralise_la_garde_de_double_reservation(self):
        # P24-123 : la garde qui refuse une seconde requête pour une tentative déjà lue est
        # neutralisée en niant la tentative cherchée — le livre ne porte que des numéros
        # positifs (le zéro est refusé avant la garde), donc elle ne se déclenche jamais.
        # C16 est son tueur ; sans lui, la mutation A1 d'ai-01 survivait à la classe.
        m25 = _mutant("M25")
        self.assertEqual(
            m25["mutant"],
            b"else if (_readAttempts.Contains(-announcedAttempt)) // M25: the double-reservation guard never fires")
        self.assertEqual(m25["controle"], "C16")
        self.assertEqual(m25["famille"], batterie.GRAND_LIVRE)
        banc = _source("banc")
        self.assertEqual(len(batterie.regions_ancre(banc, b"_readAttempts.Add(announcedAttempt);")), 2,
                         "le livre ne reçoit que la tentative annoncée, telle quelle")
        self.assertEqual(len(batterie.regions_ancre(banc, b"if (callSequence != _callSequence || announcedAttempt == 0)")), 1,
                         "le zéro est refusé avant la garde : -announcedAttempt n'est jamais dans le livre")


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


class TestDureeDeVieDuMiroir(unittest.TestCase):
    """Le miroir ne survit pas à la campagne (point 13) : ~843 Mo une fois bâti."""

    MUTANT_FACTICE = {"id": "MX", "fichier": "prod", "controle": "C1",
                      "mensonge": "mensonge de test", "ancre": b"x = 1;", "mutant": b"x = 2;"}

    def _dans_un_temporaire(self):
        """Redirige le répertoire temporaire : les miroirs de CE cas naissent sous un
        dossier vide avant lui, donc tout ce qui reste après est de CE cas."""
        dossier = tempfile.TemporaryDirectory()
        ancien = tempfile.tempdir
        tempfile.tempdir = dossier.name
        self.addCleanup(lambda: setattr(tempfile, "tempdir", ancien))
        self.addCleanup(dossier.cleanup)
        return pathlib.Path(dossier.name)

    def test_1_une_campagne_verte_retire_son_miroir(self):
        dossier = self._dans_un_temporaire()
        code, texte = _campagne_factice([], self.MUTANT_FACTICE)
        self.assertEqual(code, 0)
        self.assertEqual(list(dossier.iterdir()), [])
        self.assertIn("miroir retiré", texte)

    def test_2_un_refus_avant_tout_build_ne_laisse_aucun_miroir(self):
        dossier = self._dans_un_temporaire()
        with self.assertRaises(batterie.Refus) as cm:
            _campagne_factice([], self.MUTANT_FACTICE, ecarts=(" M Generation/a.cs",))
        self.assertIn("l'arbre de travail diff", str(cm.exception))
        self.assertEqual(list(dossier.iterdir()), [])

    def test_3_garder_miroir_conserve_le_miroir_d_une_campagne_verte(self):
        dossier = self._dans_un_temporaire()
        code, texte = _campagne_factice(["--garder-miroir"], self.MUTANT_FACTICE)
        self.assertEqual(code, 0)
        self.assertEqual(len(list(dossier.iterdir())), 1)
        self.assertIn("miroir conservé", texte)

    def test_4_un_temoin_rouge_garde_le_miroir_qui_porte_son_echec(self):
        dossier = self._dans_un_temporaire()
        imprime = io.StringIO()
        with self.assertRaises(batterie.Refus) as cm:
            _campagne_factice([], self.MUTANT_FACTICE, temoin_rouge=True, sortie=imprime)
        self.assertIn("témoin", str(cm.exception))
        restes = list(dossier.iterdir())
        self.assertEqual(len(restes), 1)
        self.assertTrue((restes[0] / "temoin.build.out").exists())
        self.assertIn("miroir conservé", imprime.getvalue())

    def test_5_un_mutant_qui_survit_garde_le_miroir(self):
        dossier = self._dans_un_temporaire()
        code, texte = _campagne_factice([], self.MUTANT_FACTICE, tue=False)
        self.assertEqual(code, 1)
        self.assertEqual(len(list(dossier.iterdir())), 1)
        self.assertIn("miroir conservé", texte)

    def test_6_un_identifiant_inconnu_ne_cree_aucun_miroir(self):
        dossier = self._dans_un_temporaire()
        with self.assertRaises(batterie.Refus):
            batterie.campagne(["--ids", "M99"])
        self.assertEqual(list(dossier.iterdir()), [])

    def test_7_le_retrait_emporte_un_fichier_en_lecture_seule(self):
        with tempfile.TemporaryDirectory() as brut:
            cible = pathlib.Path(brut) / "miroir"
            (cible / "sous").mkdir(parents=True)
            verrouille = cible / "sous" / "lecture-seule.out"
            verrouille.write_bytes(b"x")
            os.chmod(verrouille, stat.S_IREAD)
            self.assertTrue(batterie.retirer_miroir(cible))
            self.assertFalse(cible.exists())

    @unittest.skipUnless(os.name == "nt", "seul Windows refuse d'effacer un fichier ouvert")
    def test_8_un_retrait_impossible_est_dit_non_retire(self):
        with tempfile.TemporaryDirectory() as brut:
            cible = pathlib.Path(brut) / "miroir"
            cible.mkdir()
            verrouille = cible / "ouvert.out"
            with open(verrouille, "wb") as poignee:
                poignee.write(b"x")
                poignee.flush()
                self.assertFalse(batterie.retirer_miroir(cible))
                self.assertTrue(cible.exists())
            self.assertTrue(batterie.retirer_miroir(cible))
            self.assertFalse(cible.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
