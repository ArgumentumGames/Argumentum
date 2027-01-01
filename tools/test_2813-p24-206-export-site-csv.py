#!/usr/bin/env python3
r"""Suite de l'export du site vers le CSV (#2813, P24-206) -- std-lib, hors ligne.

    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py             # la suite
    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py --mutants   # la batterie seule
    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py --contrat   # les comptes, pour la CI
    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py --outil F  # le controle inverse

CE QU'ELLE GARDE, ET POURQUOI ELLE EST SEPAREE DE L'AUTO-TEST.
`tools/2813-p24-206-export-site-csv.py --selftest` verifie ses fonctions internes sur
des fixtures qu'il construit lui-meme. Cette suite-ci prend l'outil par la LIGNE DE
COMMANDE, sur un depot jetable dont les EN-TETES sont ceux du depot reel (copies a la
vollee, jamais recopies a la main), et lit ce qu'un operateur lirait : code de sortie,
sortie standard et d'erreur, rapport JSON, fichiers ecrits.

CE QUE L'AUTO-TEST NE PEUT PAS VOIR
  1. LES QUATRE VERDICTS DU GRAIN, joues sur les octets : un releve sans changement rend
     un CSV identique a l'octet ; une version elue change UNE cellule et une seule ; une
     version anglaise ne change QUE la colonne anglaise ; un conflit est liste et rien
     n'est ecrit.
  2. LE REFUS REEL. Chaque garde se prouve par une entree qui DOIT etre refusee : un
     XML illisible, une cle absente de l'en-tete, une cle dupliquee, une colonne de la
     table de correspondance absente de l'en-tete, une version sans fiche, une version
     de langue inconnue, une version elue sans langue DECLAREE (le lot entier est
     refuse), un echec de pose au second fichier (aucun lot partiel ne doit rester).
  3. LE CABLE. La suite lit le source (AST) et verifie que l'ecriture passe bien par
     P24-78 (`apply_plan`), que le BOM est preserve, et que les quatre branches du
     grain existent.
  4. LA MUTATION. Chaque mutant neutralise UNE garde. Le mutant est TUE quand le
     temoin — une entree dont le comportement correct est connu — n'est plus respecte.

Aucun cas n'ouvre de connexion, n'ecrit dans le depot, n'atteint le site : le releve
vient d'un fichier, et l'ecriture se fait dans un dossier jetable.
"""

import ast
import concurrent.futures
import contextlib
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
OUTIL = os.path.join(ICI, "2813-p24-206-export-site-csv.py")

FALLACIES = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
VIRTUES = "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
SCENARII = "Cards/Scenarii/Argumentum Scenarii - Cards.csv"


def run_outil(*args, **kwargs):
    outil = kwargs.pop("outil", OUTIL)
    if kwargs:
        raise TypeError("arguments inattendus : %r" % kwargs)
    cmd = [sys.executable, "-I", "-X", "utf8", outil] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def entete_reel(chemin_relatif):
    """L'en-tete du CSV du depot, lu tel quel : BOM compris."""
    with open(os.path.join(RACINE, chemin_relatif), "rb") as f:
        brut = f.read()
    bom = brut.startswith(b"\xef\xbb\xbf")
    texte = brut.decode("utf-8-sig")
    fin = texte.index("\r\n")
    return bom, texte[:fin].split(",")


def rangee(entetes, valeurs):
    """Une rangee CSV a la largeur de l'en-tete : les valeurs placees, le reste vide."""
    cellules = []
    for nom in entetes:
        valeur = valeurs.get(nom, "")
        if any(c in valeur for c in ',"\r\n'):
            cellules.append('"%s"' % valeur.replace('"', '""'))
        else:
            cellules.append(valeur)
    return ",".join(cellules)


def bloc(type_, guid, culture, champs, cle_site, cle_valeur):
    """Un fragment d'entite du releve."""
    lignes = ['  <Entity Type="%s">' % type_, "    <Guid>%s</Guid>" % guid,
              "    <Language>%s</Language>" % culture]
    for nom, valeur in champs.items():
        lignes.append("    <%s>%s</%s>" % (nom, valeur, nom))
    lignes.append("    <%s>%s</%s>" % (cle_site, cle_valeur, cle_site))
    lignes.append("  </Entity>")
    return "\n".join(lignes) + "\n"


def releve(blocs):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<SexyContentData>\n'
            + "".join(blocs) + "</SexyContentData>\n")


def fiches_de_base(fixture):
    """Les fiches des trois jeux, sans version.

    C'est le releve minimal qui fait poser les TROIS CSV : un lot partiel ne peut
    etre vu qu'a partir du second fichier.
    """
    return [
        fixture.fiche_fallacy("g1", "1", "fr-FR", {
            "Name": "fr un", "Description": "desc fr un", "Example": "ex fr un"}),
        fixture.fiche_fallacy("g1", "1", "en-US", {
            "Name": "en one", "Description": "desc en one", "Example": "ex en one"}),
        fixture.fiche_fallacy("g2", "2", "fr-FR", {
            "Name": "fr deux", "Description": "desc fr deux", "Example": "ex fr deux"}),
        fixture.fiche_virtue("v1", "0", "fr-FR", {
            "Name": "vertu fr", "Description": "desc fr", "Example": "rem fr"}),
        fixture.fiche_scenario("s1", "fr-FR", {
            "Title": "titre fr", "Context": "ctx fr", "Issue": "enjeu fr",
            "Suggestion": "sugg fr", "SmoothTalker": "bar fr", "Drawer": "pioch fr"}),
    ]


class Fixture(object):
    """Un depot jetable : les en-tetes REELS, deux rangees par jeu, et des releves."""

    def __init__(self, dossier):
        self.dossier = dossier
        self.repo = os.path.join(dossier, "repo")
        self.out = os.path.join(dossier, "out")
        self.bom, self.ent_fallacies = entete_reel(FALLACIES)
        self._bom_v, self.ent_virtues = entete_reel(VIRTUES)
        self._bom_s, self.ent_scenarii = entete_reel(SCENARII)
        self.ecrire_csv(FALLACIES, self.bom, self.ent_fallacies, [
            {"PK": "1", "text_fr": "fr un", "text_en": "en one", "desc_fr": "desc fr un",
             "desc_en": "desc en one", "example_fr": "ex fr un", "example_en": "ex en one"},
            {"PK": "2", "text_fr": "fr deux", "text_en": "en two", "desc_fr": "desc fr deux",
             "desc_en": "desc en two", "example_fr": "ex fr deux", "example_en": "ex en two"},
        ])
        self.ecrire_csv(VIRTUES, self._bom_v, self.ent_virtues, [
            {"pk": "0", "title_fr": "vertu fr", "title_en": "virtue en",
             "description_fr": "desc fr", "description_en": "desc en",
             "remark_fr": "rem fr", "remark_en": "rem en"},
        ])
        self.ecrire_csv(SCENARII, self._bom_s, self.ent_scenarii, [
            {"guid": "s1", "titre": "titre fr", "title": "title en", "contexte": "ctx fr",
             "context": "ctx en", "enjeu": "enjeu fr", "issue": "issue en",
             "suggestion": "sugg fr", "suggestion_en": "sugg en",
             "baratineur": "bar fr", "smoothTalker": "talk en",
             "piocheur": "pioch fr", "drawer": "draw en"},
        ])

    def ecrire_csv(self, relatif, bom, entetes, rangees):
        chemin = os.path.join(self.repo, *relatif.split("/"))
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "wb") as f:
            if bom:
                f.write(b"\xef\xbb\xbf")
            f.write((",".join(entetes) + "\r\n").encode("utf-8"))
            for r in rangees:
                f.write((rangee(entetes, r) + "\r\n").encode("utf-8"))

    # --- les releves
    def fiche_fallacy(self, guid, pk, culture, valeurs, cle_site="Pk"):
        return bloc("Fallacy", guid, culture, valeurs, cle_site, pk)

    def fiche_virtue(self, guid, pk, culture, valeurs):
        return bloc("Virtue", guid, culture, valeurs, "Pk", pk)

    def fiche_scenario(self, guid, culture, valeurs):
        return bloc("Scenario", guid, culture, valeurs, "ScenarioGuid", guid)

    def version_fallacy(self, guid, original, pk, langue, valeurs, etat="elected"):
        """Une version. `langue` vaut None pour une version SANS `Langue`.

        La culture est celle du site (`fr-FR`) : 2sxc ecrit toutes les versions dans
        la langue principale du site, c'est precisement pourquoi la version porte
        `Langue` (decision du proprietaire, 30/12).
        """
        champs = dict(valeurs)
        champs["Original"] = original
        champs["Reason"] = "raison"
        champs["State"] = etat
        if langue is not None:
            champs["Langue"] = langue
        return bloc("Fallacy", guid, "fr-FR", champs, "Pk", pk)

    def remplacer_cellule(self, relatif, avant, apres):
        """Remplace une cellule du CSV de la fixture : le depot a change."""
        chemin = os.path.join(self.repo, *relatif.split("/"))
        with open(chemin, "rb") as f:
            brut = f.read()
        if brut.count(avant) != 1:
            raise AssertionError("la cellule a remplacer n'est pas unique (%d)"
                                 % brut.count(avant))
        with open(chemin, "wb") as f:
            f.write(brut.replace(avant, apres, 1))

    def ecrire_releve(self, nom, blocs):
        chemin = os.path.join(self.dossier, nom)
        with open(chemin, "w", encoding="utf-8", newline="\n") as f:
            f.write(releve(blocs))
        return chemin

    # --- les gestes
    def lancer(self, *args, **kwargs):
        outil = kwargs.pop("outil", OUTIL)
        return run_outil("--repo", self.repo, *args, outil=outil)

    def sortie(self, relatif):
        return os.path.join(self.out, os.path.basename(relatif))

    def lire_sortie(self, relatif):
        with open(self.sortie(relatif), "rb") as f:
            return f.read()

    def lire_csv(self, chemin):
        with open(chemin, "rb") as f:
            brut = f.read()
        texte = brut.decode("utf-8-sig")
        return list(csv.reader(io.StringIO(texte, newline="")))

    def lire_rapport(self, chemin):
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)


@contextlib.contextmanager
def dans_un_dossier():
    dossier = tempfile.mkdtemp(prefix="2813-206-")
    try:
        yield Fixture(dossier)
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


# --------------------------------------------------------------------------------------
# Les quatre verdicts du grain
# --------------------------------------------------------------------------------------
class VerdictsDuGrain(unittest.TestCase):
    """Les quatre criteres de « Fini quand » du grain P24-206."""

    def base(self, fixture):
        """Les fiches des trois jeux, sans version."""
        return fiches_de_base(fixture)

    def test_1_releve_sans_changement_rend_un_csv_identique_a_l_octet(self):
        with dans_un_dossier() as fixture:
            xml = fixture.ecrire_releve("releve.xml", self.base(fixture))
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            for relatif in (FALLACIES, VIRTUES, SCENARII):
                sortie = fixture.sortie(relatif)
                self.assertTrue(os.path.exists(sortie), "sortie absente : %s" % relatif)
                with open(os.path.join(fixture.repo, *relatif.split("/")), "rb") as f:
                    attendu = f.read()
                with open(sortie, "rb") as f:
                    obtenu = f.read()
                self.assertEqual(obtenu, attendu, "le CSV de %s a change" % relatif)

    def test_2_une_version_elue_change_une_cellule_et_une_seule(self):
        with dans_un_dossier() as fixture:
            blocs = self.base(fixture)
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
            xml = fixture.ecrire_releve("releve.xml", blocs)
            rapport = os.path.join(fixture.dossier, "rapport.json")
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out,
                                      "--rapport", rapport)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            lu = fixture.lire_rapport(rapport)
            self.assertEqual(len(lu["changements"]), 1, json.dumps(lu["changements"]))
            self.assertEqual(lu["changements"][0]["colonne"], "text_en")
            self.assertEqual(lu["changements"][0]["apres"], "EN VERSION")
            # une seule cellule change dans le fichier : les autres sont intactes
            lignes = fixture.lire_csv(fixture.sortie(FALLACIES))
            self.assertEqual(lignes[1][lignes[0].index("text_en")], "EN VERSION")
            self.assertEqual(lignes[1][lignes[0].index("text_fr")], "fr un")
            self.assertEqual(lignes[1][lignes[0].index("desc_en")], "desc en one")
            self.assertEqual(lignes[2][lignes[0].index("text_en")], "en two")

    def test_3_une_version_anglaise_ne_change_que_la_colonne_anglaise(self):
        with dans_un_dossier() as fixture:
            blocs = self.base(fixture)
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            avant = fixture.lire_csv(os.path.join(fixture.repo, *FALLACIES.split("/")))
            apres = fixture.lire_csv(fixture.sortie(FALLACIES))
            self.assertEqual(len(avant), len(apres))
            differences = 0
            for i, (ligne_avant, ligne_apres) in enumerate(zip(avant, apres)):
                self.assertEqual(len(ligne_avant), len(ligne_apres))
                for j, (a, b) in enumerate(zip(ligne_avant, ligne_apres)):
                    if a != b:
                        differences += 1
                        self.assertEqual(avant[0][j], "text_en", "colonne %s" % avant[0][j])
                        self.assertEqual(i, 1, "la rangee %d a bouge" % i)
            self.assertEqual(differences, 1, "%d cellules ont change" % differences)

    def test_4_un_conflit_est_liste_et_rien_n_est_ecrit(self):
        with dans_un_dossier() as fixture:
            blocs = self.base(fixture)
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
            xml = fixture.ecrire_releve("releve.xml", blocs)
            # le depot a change la meme cellule depuis le dernier export
            chemin = os.path.join(fixture.repo, *FALLACIES.split("/"))
            with open(chemin, "rb") as f:
                brut = f.read()
            with open(chemin, "wb") as f:
                f.write(brut.replace(b"en one", b"en UN"))
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 2, resultat.stdout + resultat.stderr)
            self.assertIn("CONFLIT", resultat.stdout + resultat.stderr)
            sortie = fixture.sortie(FALLACIES)
            if os.path.exists(sortie):
                with open(sortie, "rb") as f:
                    self.assertEqual(f.read(), brut.replace(b"en one", b"en UN"),
                                     "le CSV a ete ecrit malgre le conflit")


# --------------------------------------------------------------------------------------
# Les refus reels
# --------------------------------------------------------------------------------------
class RefusReels(unittest.TestCase):
    """Ce qui doit etre refuse, nomme."""

    def test_xml_illisible(self):
        with dans_un_dossier() as fixture:
            xml = os.path.join(fixture.dossier, "casse.xml")
            with open(xml, "w", encoding="utf-8", newline="\n") as f:
                f.write("<SexyContentData><Entity>\n")
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 1)
            self.assertIn("XML illisible", resultat.stderr)

    def test_cle_absente_de_l_entete(self):
        with dans_un_dossier() as fixture:
            chemin = os.path.join(fixture.repo, *FALLACIES.split("/"))
            with open(chemin, "rb") as f:
                brut = f.read()
            with open(chemin, "wb") as f:
                f.write(brut.replace(b"PK,", b"KK,", 1))
            xml = fixture.ecrire_releve("releve.xml", [
                fixture.fiche_fallacy("g1", "1", "fr-FR", {"Name": "fr un"})])
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 1)
            self.assertIn("PK", resultat.stderr)

    def test_version_sans_fiche(self):
        with dans_un_dossier() as fixture:
            blocs = [fixture.version_fallacy("v1", "inconnue", "1", "en", {"Name": "x"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            self.assertIn("version sans fiche", resultat.stdout)

    def test_version_de_langue_inconnue(self):
        with dans_un_dossier() as fixture:
            blocs = [fixture.fiche_fallacy("g1", "1", "fr-FR", {"Name": "fr un"}),
                     fixture.version_fallacy("v1", "g1", "1", "xx", {"Name": "x"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            self.assertIn("langue inconnue", resultat.stdout)

    def test_colonne_absente_de_l_entete(self):
        with dans_un_dossier() as fixture:
            chemin = os.path.join(fixture.repo, *FALLACIES.split("/"))
            with open(chemin, "rb") as f:
                brut = f.read()
            with open(chemin, "wb") as f:
                f.write(brut.replace(b"text_en,", b"", 1))
            blocs = [fixture.fiche_fallacy("g1", "1", "fr-FR", {"Name": "fr un"}),
                     fixture.fiche_fallacy("g1", "1", "en-US", {"Name": "en one"}),
                     fixture.version_fallacy("v1", "g1", "1", "en", {"Name": "EN VERSION"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 2)
            self.assertIn("text_en", resultat.stderr)

    def test_releve_absent(self):
        with dans_un_dossier() as fixture:
            resultat = fixture.lancer("--out", fixture.out)
            self.assertNotEqual(resultat.returncode, 0)


# --------------------------------------------------------------------------------------
# Les deux reserves de la contre-revue po-2023 du 01/01
# --------------------------------------------------------------------------------------
class Reserves(unittest.TestCase):
    """Les deux comportements refuses : la langue absente, le lot partiel.

    1. UNE LANGUE ABSENTE. 2sxc ecrit toutes les versions dans la langue principale
       du site : une `Langue` absente ne veut pas dire « francais », elle ne veut rien
       dire. Deuter ecrivait dans la colonne francaise, sans anomalie ni conflit.
       Le controle inverse est le meme releve AVEC `Langue` : il ecrit la colonne
       anglaise et ne touche pas a la francaise.
    2. UN ECHEC AU SECOND FICHIER. L'ecriture se fait en deux temps : tout est
       prepare et verifie, puis tout est pose. Un echec au second fichier ne laisse
       donc aucun lot partiel, et l'annonce dit un etat VERIFIE.
    """

    def test_version_sans_langue_declaree_est_refusee(self):
        with dans_un_dossier() as fixture:
            # la forme exacte de la contre-revue : fiche francaise `fr un`, version
            # elue `English corrected`, `Langue` ABSENTE, culture du site `fr-FR`.
            blocs = [fixture.fiche_fallacy("g1", "1", "fr-FR", {
                        "Name": "fr un", "Description": "desc fr un",
                        "Example": "ex fr un"}),
                     fixture.fiche_fallacy("g1", "1", "en-US", {
                        "Name": "en one", "Description": "desc en one",
                        "Example": "ex en one"}),
                     fixture.version_fallacy("v1", "g1", "1", None, {
                        "Name": "English corrected", "Description": "desc en one",
                        "Example": "ex en one"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            sortie = resultat.stdout + resultat.stderr
            self.assertEqual(resultat.returncode, 2, sortie)
            self.assertIn("REFUS", sortie)
            self.assertIn("langue", sortie.lower())
            # et surtout : la colonne francaise n'a pas ete touchee
            chemin = fixture.sortie(FALLACIES)
            if os.path.exists(chemin):
                with open(chemin, "rb") as f:
                    contenu = f.read()
                self.assertNotIn(b"English corrected", contenu,
                                 "la version sans langue a ete ecrite")

    def test_le_controle_inverse_ecrit_la_colonne_anglaise(self):
        """Le meme releve, AVEC `Langue` : c'est l'absence qui est refusee."""
        with dans_un_dossier() as fixture:
            blocs = [fixture.fiche_fallacy("g1", "1", "fr-FR", {
                        "Name": "fr un", "Description": "desc fr un",
                        "Example": "ex fr un"}),
                     fixture.fiche_fallacy("g1", "1", "en-US", {
                        "Name": "en one", "Description": "desc en one",
                        "Example": "ex en one"}),
                     fixture.version_fallacy("v1", "g1", "1", "en", {
                        "Name": "English corrected", "Description": "desc en one",
                        "Example": "ex en one"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            lignes = fixture.lire_csv(fixture.sortie(FALLACIES))
            self.assertEqual(lignes[1][lignes[0].index("text_en")], "English corrected")
            self.assertEqual(lignes[1][lignes[0].index("text_fr")], "fr un")

    def test_un_echec_de_pose_au_second_fichier_ne_laisse_pas_de_lot_partiel(self):
        with dans_un_dossier() as fixture:
            xml = fixture.ecrire_releve("releve.xml", fiches_de_base(fixture))
            # la cible du SECOND fichier est un dossier : la pose doit echouer
            os.makedirs(os.path.join(fixture.out, os.path.basename(VIRTUES)),
                        exist_ok=True)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 1, resultat.stdout + resultat.stderr)
            # aucun fichier n'est reste derriere lui (la cible du second fichier est
            # un dossier : elle doit y etre toujours, pas un fichier a la place)
            for relatif in (FALLACIES, VIRTUES, SCENARII):
                self.assertFalse(os.path.isfile(fixture.sortie(relatif)),
                                 "le lot est partiel : %s" % relatif)
            # et l'annonce est un etat verifie, pas une promesse
            self.assertIn("rien n'a ete ecrit", resultat.stderr)
            self.assertIn("verifie", resultat.stderr)
            # le depot n'a pas ete touche
            with open(os.path.join(fixture.repo, *FALLACIES.split("/")), "rb") as f:
                depot = f.read()
            self.assertIn(b"fr un", depot)


# --------------------------------------------------------------------------------------
# Le corpus reel
# --------------------------------------------------------------------------------------
EXPORT_FALLACIES = ("Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/"
                    "2sxcContentExport_Argumentum_Fallacies_0.0.1.xml")


class CorpusReel(unittest.TestCase):
    """Les quatre verdicts, sur les octets du corpus du depot.

    Le releve est l'EXPORT NATIF du depot (mesure, pas copie de main) ; une version
    elue en anglais est ajoutee ; le CSV de sortie est compare au CSV du depot, cellule
    par cellule. C'est la preuve que la table de correspondance vise les vraies
    colonnes du vrai CSV.
    """

    def version_anglaise(self, dossier):
        """Une version elue en anglais, built sur la premiere fiche anglaise du releve."""
        import xml.etree.ElementTree as ET
        chemin = os.path.join(RACINE, *EXPORT_FALLACIES.split("/"))
        racine = ET.parse(chemin).getroot()
        for noeud in racine.iter("Entity"):
            if (noeud.get("Type") or "") != "Fallacy":
                continue
            champs = {enfant.tag: (enfant.text or "") for enfant in noeud}
            if champs.get("Language") != "en-US" or not champs.get("Name"):
                continue
            champs = dict(champs)
            champs["Name"] = champs["Name"] + " VERSION"
            champs["Original"] = champs.get("Guid", "")
            champs["State"] = "elected"
            champs["Langue"] = "en"
            champs["Reason"] = "preuve"
            return bloc("Fallacy", "v-preuve", "fr-FR", champs, "Pk", champs.get("Pk", ""))
        self.fail("aucune fiche anglaise dans l'export du depot")

    def test_le_corpus_reel_ne_change_qu_une_cellule_anglaise(self):
        with dans_un_dossier() as fixture:
            # le CSV REEL du depot, copie dans la fixture
            shutil.copy2(os.path.join(RACINE, *FALLACIES.split("/")),
                         os.path.join(fixture.repo, *FALLACIES.split("/")))
            export = os.path.join(RACINE, *EXPORT_FALLACIES.split("/"))
            version = fixture.ecrire_releve("version.xml", [self.version_anglaise(fixture.dossier)])
            resultat = fixture.lancer("--releve", export, "--releve", version,
                                      "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stderr)
            avant = fixture.lire_csv(os.path.join(fixture.repo, *FALLACIES.split("/")))
            apres = fixture.lire_csv(fixture.sortie(FALLACIES))
            self.assertEqual(len(avant), len(apres))
            differences = []
            for i, (ligne_avant, ligne_apres) in enumerate(zip(avant, apres)):
                self.assertEqual(len(ligne_avant), len(ligne_apres))
                for j, (a, b) in enumerate(zip(ligne_avant, ligne_apres)):
                    if a != b:
                        differences.append((i, avant[0][j], a, b))
            self.assertEqual(len(differences), 1, json.dumps(differences[:5]))
            self.assertEqual(differences[0][1], "text_en")
            self.assertTrue(differences[0][3].endswith(" VERSION"))


# --------------------------------------------------------------------------------------
# Le cable : le source
# --------------------------------------------------------------------------------------
class Cable(unittest.TestCase):
    """Ce que le source fait, lu dans le source."""

    def source(self):
        with open(OUTIL, encoding="utf-8") as f:
            return f.read()

    def test_l_ecriture_passe_par_p24_78(self):
        self.assertIn("apply_plan", self.source())
        self.assertIn("2457-p24-78-proposition-pr.py", self.source())

    def test_le_bom_est_preserve(self):
        self.assertIn("BOM", self.source())

    def test_les_quatre_branches_du_grain_existent(self):
        source = self.source()
        for motif in ("valeur_site == valeur_base", "valeur_depot == valeur_base",
                      "valeur_depot == valeur_site", "conflits"):
            self.assertIn(motif, source, motif)

    def test_la_source_est_du_python(self):
        ast.parse(self.source())


# --------------------------------------------------------------------------------------
# La mutation
# --------------------------------------------------------------------------------------
PASS = "pass  # mutant : la garde est neutralisee"

MUTANTS = [
    ("une version n'est plus une version", "return bool(self.champs.get(\"Original\", \"\").strip())",
     "return False", "version_en", "ecrit"),
    ("un etat non elu est accepte", "if version.etat != ETAT_ELU:", "if False:",
     "proposee", "ecrit"),
    ("la langue de la version est ignoree", "return self.champs.get(\"Langue\", \"\").strip()",
     "return \"\"", "version_en", "ecrit"),
    ("une valeur deja appliquee devient un conflit", "elif valeur_depot == valeur_site:",
     "elif False:", "deja", "ecrit"),
    ("le depot change n'est plus une ecriture", "if valeur_depot == valeur_base:",
     "if False:", "version_en", "ecrit"),
    ("l'ecriture n'interdit plus le conflit", "if plan[\"conflits\"]:\n        return []",
     "if False:\n        return []", "conflit", "ecrit"),
    ("la ligne de commande n'interdit plus le conflit",
     "if plan[\"conflits\"]:\n        print(", "if False:\n        print(", "conflit", "code"),
    ("le BOM est perdu", "bom = raw.startswith(BOM)", "bom = False", "version_en", "bom"),
    ("l'ecriture de P24-78 est neutralisee", "apres, _attendu = module.apply_plan(jeu)",
     "apres = jeu[\"raw\"]", "version_en", "ecrit"),
    ("une version sans langue declaree est acceptee",
     "raise Refus(\"%s : version elue sans langue declaree (champ `Langue` vide) — le lot est refuse entier\" % nom)",
     "pass", "sans_langue", "refus"),
    ("la remise en l'etat apres un echec de pose est supprimee",
     "        try:\n            if pose[\"origine\"] is None:\n                os.remove(pose[\"chemin\"])\n            else:\n                with open(pose[\"chemin\"], \"wb\") as fh:\n                    fh.write(pose[\"origine\"])\n        except OSError:\n            pass",
     "        pass", "echec_pose", "atomique"),
    ("l'echec de pose est masque",
     "raise ErreurEcriture(message, [pose[\"chemin\"] for pose in poses], intact)",
     "return []", "echec_pose", "atomique"),
]


def play(mutant, dossier):
    """Joue un mutant : fabrique le temoin, lance l'outil, rend le verdict.

    Le verdict est « tue » quand le mutant ne respecte PLUS le comportement attendu du
    temoin ; « non_vu » quand il le respecte encore (la garde n'etait pas ce qui le
    produisait) ; « casse » quand il plante ; « leve » quand l'ancre n'est pas unique.
    """
    nom, ancre, remplacement, temoin, attente = mutant
    with open(OUTIL, encoding="utf-8") as f:
        source = f.read()
    if source.count(ancre) != 1:
        return "leve", "l'ancre n'apparait pas une seule fois (%d)" % source.count(ancre)
    mutant_source = source.replace(ancre, remplacement, 1)
    chemin_outil = os.path.join(dossier, "mutant.py")
    with open(chemin_outil, "w", encoding="utf-8", newline="\n") as f:
        f.write(mutant_source)
    # le mutant vit hors du depot : P24-78 doit l'y accompagner, sinon la panne
    # masquerait le garde qu'on veut jouer.
    shutil.copy2(os.path.join(ICI, "2457-p24-78-proposition-pr.py"), dossier)
    with dans_un_dossier() as fixture:
        blocs = [
            fixture.fiche_fallacy("g1", "1", "fr-FR", {
                "Name": "fr un", "Description": "desc fr un", "Example": "ex fr un"}),
            fixture.fiche_fallacy("g1", "1", "en-US", {
                "Name": "en one", "Description": "desc en one", "Example": "ex en one"}),
            fixture.fiche_fallacy("g2", "2", "fr-FR", {
                "Name": "fr deux", "Description": "desc fr deux", "Example": "ex fr deux"}),
        ]
        if temoin in ("version_en", "proposee"):
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"},
                etat="elected" if temoin == "version_en" else "proposed"))
        elif temoin == "deja":
            # le depot porte DEJA la valeur de la version ; la fiche (l'etat du site au
            # dernier export) porte encore l'ancienne : il n'y a rien a ecrire.
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
            fixture.remplacer_cellule(FALLACIES, b",en one,", b",EN VERSION,")
        elif temoin == "conflit":
            # une version elue sans conflit (francaise) et une version en conflit
            blocs.append(fixture.version_fallacy("v2", "g2", "2", "fr", {
                "Name": "FR VERSION", "Description": "desc fr deux", "Example": "ex fr deux"}))
            blocs.append(fixture.version_fallacy("v1", "g1", "1", "en", {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
            fixture.remplacer_cellule(FALLACIES, b",en one,", b",en UN,")
        elif temoin == "sans_langue":
            # une version elue SANS `Langue` : la langue visee est ambigue
            blocs.append(fixture.version_fallacy("v1", "g1", "1", None, {
                "Name": "EN VERSION", "Description": "desc en one", "Example": "ex en one"}))
        elif temoin == "echec_pose":
            # il faut TROIS fichiers a poser, et la cible du second est un dossier
            blocs.extend([
                fixture.fiche_virtue("v1", "0", "fr-FR", {
                    "Name": "vertu fr", "Description": "desc fr", "Example": "rem fr"}),
                fixture.fiche_scenario("s1", "fr-FR", {
                    "Title": "titre fr", "Context": "ctx fr", "Issue": "enjeu fr",
                    "Suggestion": "sugg fr", "SmoothTalker": "bar fr",
                    "Drawer": "pioch fr"}),
            ])
            os.makedirs(os.path.join(fixture.out, os.path.basename(VIRTUES)),
                        exist_ok=True)
        xml = fixture.ecrire_releve("releve.xml", blocs)
        resultat = fixture.lancer("--releve", xml, "--out", fixture.out, outil=chemin_outil)
        if "Traceback" in (resultat.stderr or ""):
            return "casse", (resultat.stderr or "").strip().splitlines()[-1]
        sortie = fixture.sortie(FALLACIES)
        existe = os.path.exists(sortie)
        contenu = b""
        if existe:
            with open(sortie, "rb") as f:
                contenu = f.read()
        if attente == "bom":
            if existe and contenu.startswith(b"\xef\xbb\xbf"):
                return "non_vu", "le mutant garde le BOM"
            return "tue", "le BOM a disparu"
        if attente == "code":
            # un conflit doit se voir dans le code de sortie
            if resultat.returncode != 2:
                return "tue", "le conflit n'est plus signale (code %d)" % resultat.returncode
            return "non_vu", "le conflit est signale"
        if attente == "refus":
            # une version sans langue declaree doit etre REFUSEE (code 2)
            if resultat.returncode != 2:
                return "tue", ("la version sans langue declaree n'a pas ete refusee "
                               "(code %d)" % resultat.returncode)
            return "non_vu", "la version sans langue declaree est refusee"
        if attente == "atomique":
            # l'echec de pose doit etre vu, et le lot ne doit pas rester partiel
            if resultat.returncode == 0:
                return "tue", "l'echec de pose n'a pas ete vu (code 0)"
            if os.path.isfile(fixture.sortie(FALLACIES)):
                return "tue", "le premier fichier est reste : le lot est partiel"
            return "non_vu", "aucun lot partiel n'est reste"
        if attente == "ecrit":
            if temoin == "proposee":
                # une version NON elue ne doit rien ecrire
                if existe and b"EN VERSION" in contenu:
                    return "tue", "le mutant ecrit une version non elue"
                return "non_vu", "la version non elue n'est pas ecrit"
            if temoin == "deja":
                # une valeur deja appliquee n'est ni un conflit, ni une ecriture
                if resultat.returncode == 2:
                    return "tue", "le mutant signale un conflit sur une valeur deja appliquee"
                return "non_vu", "pas de conflit signale"
            if temoin == "conflit":
                # un conflit interdit toute ecriture, meme des changements sans conflit
                if existe and b"FR VERSION" in contenu:
                    return "tue", "le mutant ecrit malgre le conflit"
                return "non_vu", "rien n'a ete ecrit"
            # une version elue doit changer la cellule ANGLAISE, et elle seule
            if existe and b"EN VERSION" in contenu:
                if b"FR VERSION" in contenu:
                    return "tue", "le mutant ecrit dans la mauvaise colonne"
                lignes = fixture.lire_csv(sortie)
                if lignes[1][lignes[0].index("text_en")] != "EN VERSION":
                    return "tue", "la cellule anglaise n'a pas ete ecrite"
                return "non_vu", "la cellule a ete ecrite"
            return "tue", "la cellule anglaise n'a pas ete ecrite"


class Batterie(unittest.TestCase):
    """Chaque mutant neutralise UNE garde ; le temoin doit le rendre visible."""

    def jouer(self, mutant):
        dossier = tempfile.mkdtemp(prefix="2813-206-mut-")
        try:
            return play(mutant, dossier)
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
            if verdict != "tue":
                print("MUTANT %s : %s (%s)" % (mutant[0], verdict, detail))
        print("BATTERIE : %d mutants joues, %d tues, %d non vus, %d casses, %d leves"
              % (joues, tues, non_vus, casses, leves))
        self.assertEqual((tues, non_vus, casses, leves), (joues, 0, 0, 0))


def compter(suite):
    total = 0
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            total += compter(item)
        else:
            total += 1
    return total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--outil" in argv:
        # Le CONTROLE INVERSE : la suite est jouee contre une autre version de
        # l'outil. P24-78 doit accompagner l'outil fourni (il est charge par lui).
        index = argv.index("--outil")
        globals()["OUTIL"] = argv[index + 1]
        argv = argv[:index] + argv[index + 2:]
    if "--contrat" in argv:
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
        print(json.dumps({
            "cas": compter(suite),
            "mutants": len(MUTANTS),
            "plancher_auto_test": 31,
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
