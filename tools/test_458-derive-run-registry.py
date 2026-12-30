#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la copie d'exécution du registre du site (#458, #135) — stdlib, hors ligne.

    python -I tools/test_458-derive-run-registry.py

Le registre committé passe, et sa copie porte exactement les mêmes rangées. Puis un défaut est
planté à la fois dans une copie du registre : l'outil doit le nommer, sortir en erreur et ne
rien écrire. Rien ici n'épingle l'empreinte du registre : une PR qui change un texte du site
n'a donc pas à toucher ce fichier.
"""
import csv
import io
import pathlib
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
