#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la copie d'exécution du registre du site (#458, #135) — stdlib, hors ligne.

    python -I tools/test_458-derive-run-registry.py

Le registre committé passe, et sa copie porte exactement les mêmes rangées. Puis un défaut est
planté à la fois dans une copie du registre : l'outil doit le nommer, sortir en erreur et ne
rien écrire. Rien ici n'épingle l'empreinte du registre : une PR qui change un texte du site
n'a donc pas à toucher ce fichier.

Un cas de plus : la garde « la copie relue diffère du registre », elle, compare la copie que
l'outil écrit à ce qu'il vient de lire — aucun contenu du registre ne peut la déclencher. Elle
s'éprouve donc par une injection de faute dans le pas d'écriture de l'outil, faite dans une
copie hors du dépôt (P24-154, #2724) : la garde doit s'y déclencher, nommer l'écart, sortir en
erreur et ne rien écrire.
"""
import contextlib
import csv
import io
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ICI = pathlib.Path(__file__).resolve().parent
OUTIL = ICI / "458-derive-run-registry.py"
REGISTRE = ICI.parent / "docs" / "dnn-localization" / "eav-content.csv"

LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
BASE = "https://github.com/ArgumentumGames/Argumentum/releases/latest/download/"
AFFICHE = "C50AC298-0283-46F8-A86D-72E5115F7BF5|Link"
CARTES_PNG = "CA1C2089-710E-4F85-8C6B-EDE5BDE53253|Link"
# Les fichiers attendus sont réécrits ici, sans lire la table de l'outil : une faute de frappe
# dans l'un ne peut pas se confirmer elle-même dans l'autre.
FICHIERS = ("Argumentum_Cards_PNG_", "Argumentum_Cards_PNG_light_", "Argumentum_MindMaps_",
            "Argumentum_Fallacies_Web_A0_", "Argumentum_TarotCards_Print.Play_A4_",
            "Argumentum_TarotCards_Print.Play_Light_A4_", "Argumentum_PokerCards_Print.Play_A4_",
            "Argumentum_PokerCards_Print.Play_Light_A4_")


def lire(brut):
    return list(csv.reader(io.StringIO(brut.decode("utf-8"), newline="")))


OFFICIEL = lire(REGISTRE.read_bytes())
TETE = OFFICIEL[0]


def jouer(brut):
    """(code de sortie, sortie d'erreur, octets de la copie ou None) de l'outil sur ``brut``."""
    with tempfile.TemporaryDirectory() as td:
        src, dst = pathlib.Path(td) / "registre.csv", pathlib.Path(td) / "copie.csv"
        src.write_bytes(brut)
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(OUTIL), str(src), str(dst)],
                           capture_output=True, env={"PYTHONIOENCODING": "utf-8", **__import__("os").environ})
        return p.returncode, p.stderr.decode("utf-8", "replace"), dst.read_bytes() if dst.exists() else None


def avec(cle, colonne, valeur):
    """Le registre committé, une seule cellule changée."""
    rangees = [r[:] for r in OFFICIEL]
    cibles = [r for r in rangees[1:] if r[0] == cle]
    assert len(cibles) == 1, (cle, len(cibles))
    i = TETE.index(colonne)
    assert cibles[0][i] != valeur, "la mutation ne change rien"
    cibles[0][i] = valeur
    return rangees


def octets(rangees):
    t = io.StringIO(newline="")
    csv.writer(t, lineterminator="\n").writerows(rangees)
    return t.getvalue().encode("utf-8")


def outil_fautif():
    """Une copie de l'outil dont le pas d'écriture perd la dernière colonne de chaque rangée.

    Le dépôt n'est pas touché : c'est une copie, écrite dans un dossier de travail, que le
    cas joue. Le défaut est dans l'écriture, pas dans la lecture : les refus que l'outil tire
    du registre restent justes, et c'est la relecture de la copie qui doit s'en apercevoir.
    """
    source = OUTIL.read_text(encoding="utf-8")
    fautif, n = re.subn(r"\.writerows\(rangees\)",
                        ".writerows([r[:-1] for r in rangees])", source)
    if n != 1:
        raise AssertionError("l'injection de faute n'a pas pris : le pas d'écriture a changé (%d)" % n)
    return fautif


@contextlib.contextmanager
def outil_au_banc(texte):
    """Joue ``texte`` à la place de l'outil le temps du bloc, puis remet l'outil du banc.

    La copie est écrite hors du dépôt. L'outil du banc est remis en sortant du bloc, **même si
    le bloc lève** : sinon, un cas qui échoue laisserait le banc sur la copie fautive pour tous
    les cas suivants, et aucun d'eux ne le verrait.
    """
    global OUTIL
    with tempfile.TemporaryDirectory() as td:
        precedent, OUTIL = OUTIL, pathlib.Path(td) / "458-derive-run-registry-fautif.py"
        OUTIL.write_text(texte, encoding="utf-8")
        try:
            yield
        finally:
            OUTIL = precedent


class CopieDExecution(unittest.TestCase):

    def refuse(self, brut, *mots):
        code, err, copie = jouer(brut)
        self.assertNotEqual(code, 0)
        self.assertIsNone(copie, "aucune copie ne doit être écrite")
        for m in mots:
            self.assertIn(m, err)
        return err

    def test_1_le_registre_committe_passe_et_la_copie_a_les_memes_rangees(self):
        code, err, copie = jouer(REGISTRE.read_bytes())
        self.assertEqual(code, 0, err)
        self.assertEqual(lire(copie), OFFICIEL)
        self.assertEqual(copie.count(b"\r\n") >= len(OFFICIEL), True)

    def test_2_les_64_liens_de_la_page_sont_ceux_de_la_derniere_release(self):
        liens = sorted(c for r in OFFICIEL[1:] if r[TETE.index("field")] == "Link"
                       for c in r if c.startswith("https://github.com/ArgumentumGames/Argumentum/releases/"))
        voulus = sorted(BASE + f + l + (".zip" if f.split("_")[1] in ("Cards", "MindMaps") else ".pdf")
                        for f in FICHIERS for l in LANGS)
        self.assertEqual(liens, voulus)
        self.assertEqual([r[0] for r in OFFICIEL[1:] if any("/Portals/1/Downloads/" in c for c in r)], [])

    def test_3_une_pre_version_est_refusee_dans_n_importe_quelle_cellule(self):
        ailleurs = next(r[0] for r in OFFICIEL[1:] if r[0].endswith("|Title"))
        vieux = "https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/x.pdf"
        for cle, col, v in ((AFFICHE, "fr", vieux), (ailleurs, "zh", vieux), (ailleurs, "field_type", "a-review")):
            with self.subTest(cle=cle, col=col):
                self.refuse(octets(avec(cle, col, v)), "pré-version", cle, f"[{col}]")

    def test_4_un_lien_qui_n_est_pas_le_fichier_de_sa_langue_est_refuse(self):
        bon = BASE + "Argumentum_Fallacies_Web_A0_"
        cas = [(AFFICHE, "en", bon + "fr.pdf"),                         # la langue d'une autre colonne
               (AFFICHE, "en", bon + "en.pdf "),                        # une espace en trop
               (AFFICHE, "en", ""),                                     # vide : le site servirait le français
               (AFFICHE, "en", BASE + "Argumentum_Cards_PNG_en.zip"),   # le fichier d'une autre carte
               (AFFICHE, "en", bon.replace("latest/download", "download/v2.0.0") + "en.pdf"),
               (CARTES_PNG, "fr", "/Portals/1/Downloads/Argumentum_Arguments_Fallacieux_Cartes_numériques.zip")]
        for cle, col, v in cas:
            with self.subTest(v=v):
                self.refuse(octets(avec(cle, col, v)), "lien inattendu", cle, f"[{col}]")

    def test_5_une_carte_retiree_ou_en_double_est_refusee(self):
        sans = [r for r in OFFICIEL if r[0] != CARTES_PNG]
        self.refuse(octets(sans), "lien absent", CARTES_PNG)
        double = OFFICIEL + [next(r for r in OFFICIEL if r[0] == CARTES_PNG)]
        self.refuse(octets(double), "même clé")

    def test_6_une_marque_d_ordre_des_octets_est_refusee(self):
        self.refuse(b"\xef\xbb\xbf" + REGISTRE.read_bytes(), "marque d'ordre")

    def test_7_un_texte_change_passe_et_arrive_tel_quel(self):
        cle = next(r[0] for r in OFFICIEL[1:] if r[0].endswith("|Title"))
        rangees = avec(cle, "fr", "Un titre, « neuf »\nsur deux lignes")
        code, err, copie = jouer(octets(rangees))
        self.assertEqual(code, 0, err)
        self.assertEqual(lire(copie), rangees)

    def test_8_une_copie_reprise_differente_du_registre_est_refusee(self):
        """La garde « la copie relue diffère du registre », éprouvée par injection de faute.

        Elle compare la copie que l'outil écrit à ce qu'il vient de lire : aucun contenu du
        registre ne la déclenche. Le défaut planté est dans l'écriture — la copie perd sa
        dernière colonne — et la garde doit le nommer, sortir en erreur, ne rien écrire.

        La copie se joue à la place de l'outil (``outil_au_banc``) : ``OUTIL`` désigne, le
        temps du bloc, une copie écrite hors du dépôt. La remise de l'outil du banc est
        contrôlée sur les deux sorties du bloc — qui lève, puis nominale : sans elle, le banc
        resterait sur la copie fautive pour les cas suivants, sans qu'aucun ne le voie.
        """
        outil_du_banc = OUTIL
        fautif = outil_fautif()  # lit l'outil du dépôt : avant le remplacement
        with self.assertRaises(RuntimeError):
            with outil_au_banc("# copie jamais jouée\n"):
                raise RuntimeError("le cas lève")
        self.assertIs(OUTIL, outil_du_banc, "l'outil du banc doit être remis quand le bloc lève")
        with outil_au_banc(fautif):
            code, err, copie = jouer(REGISTRE.read_bytes())
        self.assertNotEqual(code, 0, "la garde doit refuser l'écart")
        self.assertIn("la copie relue diffère du registre", err)
        stops = [l for l in err.splitlines() if l.startswith("STOP:")]
        self.assertEqual(len(stops), 1, stops)
        self.assertIsNone(copie, "aucune copie ne doit être écrite")
        self.assertIs(OUTIL, outil_du_banc, "l'outil du banc doit être remis à la fin du bloc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
