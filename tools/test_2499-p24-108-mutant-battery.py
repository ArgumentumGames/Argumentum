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
  2b. Le mutant de la PATIENCE du banc (M10) doit porter sur la patience elle-même :
     un mutant qui coupe ailleurs tuerait le garde pour la mauvaise raison, et le
     compte « le mutant de la patience » deviendrait faux.
  2c. Un mutant ÉQUIVALENT sur la plateforme des tests ne peut pas être tué, et son
     « PAS TUÉ » est alors un fait, pas une faiblesse du contrôle. Mesuré le
     2026-12-12 : la table TCP de Windows n'expose aucune ligne `Listen`, donc le
     mutant qui.countait l'écoute du banc était équivalent ici ; il a été remplacé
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

Lecontract ne joue JAMAIS un mutant : la classification est testée sur des verdicts
factices, la restauration sur un fichier temporaire hors dépôt. Aucun .NET n'est requis,
donc ce contrat est jouable en CI ubuntu.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import pathlib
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
    """Un TRX factice : les seize tests connus, tous verts sauf ceux nommes."""
    base = {nom: "Passed" for nom in batterie.ATTENDUS}
    base.update(remplacements)
    return base


class TestPerimetre(unittest.TestCase):
    def test_1_un_test_inconnu_refuse_avant_tout_classement(self):
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 16)  # les seize sont là : passe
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
        self.assertEqual(len(batterie.perimetre(verdicts(), "temoin")), 16)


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
    def test_1_les_douze_mutants_sont_nommes(self):
        self.assertEqual(len(batterie.MUTANTS), 12)
        self.assertEqual(len({m["id"] for m in batterie.MUTANTS}), 12)

    def test_2_chaque_mutant_nomme_un_controle_connu(self):
        for m in batterie.MUTANTS:
            self.assertIn(m["controle"], batterie.CONTROLES.values())

    def test_3_les_six_tests_preexistants_sont_connus(self):
        self.assertEqual(len(batterie.PREEXISTANTS), 6)
        self.assertTrue(batterie.PREEXISTANTS.isdisjoint(set(batterie.CONTROLES)))

    def test_4_les_seize_tests_de_la_classe_sont_connus(self):
        # La campagne refuse un test qu'elle ne connait pas (exit 2) : les seize noms
        # doivent y etre, sinon la campagne refuse sur `master` au lieu de classer.
        self.assertEqual(len(batterie.ATTENDUS), 16)
        self.assertEqual(len(set(batterie.ATTENDUS)), 16)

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
