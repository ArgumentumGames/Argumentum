#!/usr/bin/env python3
r"""Suite de l'export du site vers le CSV (#2813, P24-206) -- std-lib, hors ligne.

    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py             # la suite
    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py --mutants   # la batterie seule
    python -I -X utf8 tools/test_2813-p24-206-export-site-csv.py --temoins   # les temoins seuls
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
     Chaque temoin est d'abord joue contre l'outil SAIN, et doit y etre rendu ; un
     plantage n'est pas une mise a mort.
  5. LA FORME REELLE (contre-revue ai-01 du 01/01). L'export du site ecrit une entite
     dans les HUIT langues : le meme `Guid` revient dans huit blocs, et toute valeur
     vide s'ecrit `[]` — « rien ici », pour tout champ. Les cas de `FormeReelle` et
     les temoins de la batterie jouent cette forme : une version ne compte pas pour
     huit, un `[]` ne devient jamais une valeur, les champs d'une version se lisent sur
     sa chaine, une valeur balisee est refusee, et aucune version elue n'est ecartee
     en silence.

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

# Le delai d'un lancement de l'outil. Un mutant qui fait boucler l'outil (la garde
# d'une chaine circulaire, par exemple) doit ROUGIR, pas figer le banc : depasse, il
# est tue, nomme « delai depasse ». Le cas du corpus reel lit l'export natif entier du
# depot : son delai a lui est plus large.
DELAI = 300
DELAI_BATTERIE = 30


def run_outil(*args, **kwargs):
    outil = kwargs.pop("outil", OUTIL)
    delai = kwargs.pop("delai", DELAI)
    if kwargs:
        raise TypeError("arguments inattendus : %r" % kwargs)
    cmd = [sys.executable, "-I", "-X", "utf8", outil] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=delai)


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
        return run_outil("--repo", self.repo, *args, **kwargs)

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

    def test_une_version_elue_sans_fiche_est_refusee(self):
        """Une version ELUE dont la chaine se perd : le lot est refuse, nomme.

        L'outil l'ecartait en silence et sortait 0 (contre-revue ai-01, 01/01). La
        version NON elue, elle, reste une ligne.
        """
        with dans_un_dossier() as fixture:
            blocs = [fixture.version_fallacy("v1", "inconnue", "1", "en", {"Name": "x"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            sortie = resultat.stdout + resultat.stderr
            self.assertEqual(resultat.returncode, 2, sortie)
            self.assertIn("REFUS", sortie)
            self.assertIn("sans fiche", sortie)
        with dans_un_dossier() as fixture:
            blocs = [fixture.version_fallacy("v1", "inconnue", "1", "en", {"Name": "x"},
                                             etat="proposed")]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
            self.assertEqual(resultat.stdout.count("ANOMALIE"), 1, resultat.stdout)

    def test_une_version_elue_de_langue_inconnue_est_refusee(self):
        """Une version ELUE dans une langue que le CSV ne porte pas : le lot est
        refuse, nomme — plus une ligne passe inapercue (contre-revue ai-01, 01/01)."""
        with dans_un_dossier() as fixture:
            blocs = [fixture.fiche_fallacy("g1", "1", "fr-FR", {"Name": "fr un"}),
                     fixture.version_fallacy("v1", "g1", "1", "xx", {"Name": "x"})]
            xml = fixture.ecrire_releve("releve.xml", blocs)
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out)
            sortie = resultat.stdout + resultat.stderr
            self.assertEqual(resultat.returncode, 2, sortie)
            self.assertIn("REFUS", sortie)
            self.assertIn("langue inconnue", sortie)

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
            # le refus NOMME la langue absente : un refus sous un autre nom (« langue
            # inconnue ») cacherait que la garde dediee a disparu
            self.assertIn("sans langue declaree", sortie)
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
# La forme reelle d'un releve qui porte des versions (contre-revue ai-01 du 01/01)
# --------------------------------------------------------------------------------------
# L'export natif du site ecrit une entite dans les HUIT langues : le meme `Guid` revient
# dans huit blocs, et toute valeur vide s'ecrit `[]` — « rien ici », pour tout champ,
# `Pk`, `State` et `Langue` compris. Les fixtures ci-dessous reproduisent le bloc que
# ai-01 a cite (ordre des elements, `[]`, elements vides). Sa mesure dit des sept
# autres blocs, avec `Link`, qu'ils « ne portent que des `[]` » : la fixture les ecrit
# ainsi, ET avec la reference (`Original`) partagee, qui est l'autre lecture possible —
# l'outil doit tenir sous les deux.
LANGUES_REELLES = ("fr-FR", "en-US", "ru-RU", "pt-BR", "es-ES", "ar-SA", "fa-IR", "zh-CN")
CHAMPS_REELS = ("Name", "Description", "Example", "Parent", "Order", "Original", "Pk",
                "InnerContent", "Langue", "State", "Reason")
# Les champs que le bloc cite porte comme ELEMENTS VIDES quand ils sont vides ; tout
# autre champ vide s'ecrit `[]`.
ELEMENTS_VIDES = ("Parent", "Original", "InnerContent")

# Les textes de la fiche 1 du depot de test, dans les deux langues qu'il remplit.
TEXTE_FICHE = {
    "fr-FR": {"Name": "fr un", "Description": "desc fr un", "Example": "ex fr un"},
    "en-US": {"Name": "en one", "Description": "desc en one", "Example": "ex en one"},
}
# La version elue de la contre-revue, telle qu'ai-01 l'a citee : elle change le nom et
# la description anglais, pas l'exemple (`[]`).
TEXTE_ELU = {"Name": "Humor effect (elected version)",
             "Description": "You remember a joke better than a plain fact."}
TEXTE_COMPLET = dict(TEXTE_ELU, Example="a joke is better remembered")


def bloc_reel(type_, guid, culture, valeurs):
    """Un bloc `Entity` de la forme reelle.

    Une valeur s'ecrit telle quelle entre les balises de son champ : un fragment XML y
    devient un ELEMENT ENFANT (`Humor <strong>effect</strong>`), une entite XML y reste
    echappee (`Humor &lt;strong&gt;effect&lt;/strong&gt;`).
    """
    lignes = ['  <Entity Type="%s">' % type_, "    <Guid>%s</Guid>" % guid,
              "    <Language>%s</Language>" % culture]
    for nom in CHAMPS_REELS:
        valeur = valeurs.get(nom, "")
        if valeur == "" and nom in ELEMENTS_VIDES:
            lignes.append("    <%s></%s>" % (nom, nom))
        else:
            lignes.append("    <%s>%s</%s>" % (nom, valeur if valeur != "" else "[]", nom))
    lignes.append("  </Entity>")
    return "\n".join(lignes) + "\n"


def huit_blocs(type_, guid, valeurs_par_culture):
    """Une entite dans les huit langues : le meme `Guid`, un bloc par culture."""
    return "".join(bloc_reel(type_, guid, culture, valeurs_par_culture.get(culture, {}))
                   for culture in LANGUES_REELLES)


def fiche_reelle(guid="g1", pk="1", textes=None, cultures=LANGUES_REELLES):
    """Une fiche de la forme reelle : un bloc par culture, sa cle sur chacun.

    `pk` vide donne la fiche SANS CLE (`Pk` = `[]`) : un noeud de groupe de l'export.
    `cultures` restreint les blocs : un export peut omettre une langue, et la fiche de
    reference est alors absente dans cette langue.
    """
    textes = TEXTE_FICHE if textes is None else textes
    return "".join(bloc_reel("Fallacy", guid, culture,
                             dict(textes.get(culture, {}), Pk=pk)) for culture in cultures)


def version_reelle(guid="v1", original="g1", langue="en", textes=None, mode="Link",
                   etat="elected", reference_partagee=False):
    """Une version de la forme reelle : huit blocs sous le meme `Guid`, sans cle.

    `Resolve` : les huit blocs portent les memes valeurs. `Link` : un seul bloc porte
    les valeurs de la version, les sept autres ne portent QUE des `[]` — la forme
    mesuree par ai-01 ; `reference_partagee` ecrit la reference sur les sept autres
    aussi (l'autre lecture possible de sa mesure). `Pk` vaut `[]` sur les huit blocs :
    sur le releve mesure, seules les versions ont une cle vide.
    """
    textes = TEXTE_ELU if textes is None else textes
    valeurs = dict(textes, Original=original, Langue=langue, State=etat)
    if mode == "Resolve":
        return huit_blocs("Fallacy", guid,
                          dict((culture, valeurs) for culture in LANGUES_REELLES))
    autres = {"Original": original} if reference_partagee else {}
    return (bloc_reel("Fallacy", guid, LANGUES_REELLES[0], valeurs)
            + "".join(bloc_reel("Fallacy", guid, culture, autres)
                      for culture in LANGUES_REELLES[1:]))


def version_desaccord():
    """Une version (`Resolve`) dont deux blocs disent deux choses pour le nom."""
    blocs = version_reelle(mode="Resolve").split("  </Entity>\n")
    blocs[2] = blocs[2].replace("<Name>%s</Name>" % TEXTE_ELU["Name"], "<Name>autre</Name>")
    return "  </Entity>\n".join(blocs)


def blocs_onze(mode):
    """Le releve du critere d'acceptation d'ai-01 : onze versions autour d'une elue.

    « 11 versions, 1 elue, 2 cellules, dans les deux modes. » Une version elue part de
    la fiche 1 ; dix versions proposees l'entourent : sept partent de la fiche 1, deux
    de la fiche 2, une part de la version elue — comme `de8e281c` part d'`efbc5337`
    sur le releve mesure.
    """
    return ([fiche_reelle(), fiche_reelle(guid="g2", pk="2", textes={}),
             version_reelle(guid="v1", original="g1", langue="en", mode=mode)]
            + [version_reelle(guid="p%d" % i, original="g1", langue="en", mode=mode,
                              etat="proposed") for i in range(7)]
            + [version_reelle(guid="q%d" % i, original="g2", langue="en", mode=mode,
                              etat="proposed") for i in range(2)]
            + [version_reelle(guid="r1", original="v1", langue="en", mode=mode,
                              etat="proposed")])


def fiche_avec_element():
    """La fiche 1, dont le nom anglais porte un element enfant."""
    return fiche_reelle(textes=dict(TEXTE_FICHE, **{
        "en-US": dict(TEXTE_FICHE["en-US"], Name="english <em>one</em>")}))


def reference_en_ligne():
    """Un bloc dont la reference (`Original`) est ecrite EN LIGNE : un element enfant."""
    return ('  <Entity Type="Fallacy">\n'
            '    <Guid>g1</Guid>\n'
            '    <Language>fr-FR</Language>\n'
            '    <Name>fr un</Name>\n'
            '    <Original><Entity Type="Fallacy"><Guid>autre</Guid></Entity></Original>\n'
            '    <Pk>1</Pk>\n'
            '  </Entity>\n')


def rendre_la_premiere_rangee_courte(fixture):
    """La premiere rangee du CSV s'arrete a la colonne `example_fr` : les cellules
    anglaises n'y existent plus."""
    chemin = os.path.join(fixture.repo, *FALLACIES.split("/"))
    with open(chemin, "rb") as f:
        lignes = f.read().split(b"\r\n")
    entetes = lignes[0].split(b",")
    fin = [i for i, nom in enumerate(entetes) if nom == b"example_fr"][0] + 1
    lignes[1] = b",".join(lignes[1].split(b",")[:fin])
    with open(chemin, "wb") as f:
        f.write(b"\r\n".join(lignes))


def cellules_de(rapport):
    """Les cellules d'un rapport : paires (colonne, valeur ecrite), triees."""
    return sorted((c["colonne"], c["apres"]) for c in rapport["changements"])


class FormeReelle(unittest.TestCase):
    """Les quatre corrections de la contre-revue ai-01 (01/01), sur la forme reelle.

    1. un champ vide (`[]`) se lit « rien ici » : il ne devient jamais une valeur ;
    2. une version compte pour UNE, dans les huit blocs comme dans un seul ;
    3. une version qui part d'une version elue se lit sur sa chaine, et aucune version
       elue n'est ecartee en silence ;
    4. une valeur qui porte un element ou une balise echappee est refusee, nommee.
    """

    def jouer(self, blocs, depot=None):
        """Lance l'outil sur un releve ; rend (resultat, rapport lu ou None)."""
        with dans_un_dossier() as fixture:
            if depot == "court":
                rendre_la_premiere_rangee_courte(fixture)
            elif depot:
                for avant, apres in depot:
                    fixture.remplacer_cellule(FALLACIES, avant, apres)
            xml = fixture.ecrire_releve("releve.xml", blocs)
            rapport = os.path.join(fixture.dossier, "rapport.json")
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out,
                                      "--rapport", rapport)
            lu = fixture.lire_rapport(rapport) if os.path.exists(rapport) else None
            ecrit = None
            if os.path.exists(fixture.sortie(FALLACIES)):
                ecrit = fixture.lire_sortie(FALLACIES)
            return resultat, lu, ecrit

    def test_1_les_huit_blocs_d_une_version_font_une_version(self):
        """Point 2 : une version ne compte pas pour huit, `Link` comme `Resolve`.

        L'ancien outil annoncait 88 versions la ou le releve en porte 11, et sept fois
        « deux versions elues pour la meme fiche et la meme langue ».
        """
        attendues = [("desc_en", TEXTE_ELU["Description"]),
                     ("example_en", TEXTE_COMPLET["Example"]),
                     ("text_en", TEXTE_ELU["Name"])]
        variantes = [
            ("Resolve", version_reelle(mode="Resolve", textes=TEXTE_COMPLET),
             {"blocs": 16, "fiches": 1, "versions": 1, "blocs_versions": 8, "elues": 1,
              "sans_cle": 0}),
            ("Link", version_reelle(mode="Link", textes=TEXTE_COMPLET),
             {"blocs": 16, "fiches": 1, "versions": 1, "blocs_versions": 1, "elues": 1,
              "sans_cle": 7}),
            ("Link, reference partagee",
             version_reelle(mode="Link", textes=TEXTE_COMPLET, reference_partagee=True),
             {"blocs": 16, "fiches": 1, "versions": 1, "blocs_versions": 8, "elues": 1,
              "sans_cle": 0}),
        ]
        for libelle, version, mesures in variantes:
            resultat, lu, ecrit = self.jouer([fiche_reelle(), version])
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 0, "%s : %s" % (libelle, sortie))
            self.assertNotIn("CONFLIT", sortie, libelle)
            self.assertIsNotNone(lu, "%s : aucun rapport" % libelle)
            self.assertEqual(lu["mesures"]["Fallacies"], mesures, libelle)
            self.assertEqual(cellules_de(lu), sorted(attendues), libelle)
            # le fichier ecrit : trois cellules anglaises, rien d'autre
            self.assertIsNotNone(ecrit, libelle)
            self.assertIn(b"a joke is better remembered", ecrit, libelle)
            self.assertIn(b"fr un", ecrit, libelle)

    def test_2_un_champ_vide_se_lit_vide(self):
        """Point 1 : `[]` et `[""]` se lisent « rien ici » ; un texte blanc aussi.

        L'ancien outil annoncait `example_en : 83 -> 2 car.` : il allait ecrire `[]`
        dans la cellule. Et une fiche sans cle etait cherchee sous la cle `[]`.
        """
        resultat, lu, ecrit = self.jouer([fiche_reelle(), version_reelle(
            mode="Resolve", textes=dict(TEXTE_ELU, Example='[""]'))])
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertEqual(cellules_de(lu), [("desc_en", TEXTE_ELU["Description"]),
                                           ("text_en", TEXTE_ELU["Name"])])
        # l'exemple du depot, intact : `[""]` ne l'a ni remplace, ni raccourci
        self.assertIn(b"ex en one", ecrit)
        self.assertNotIn(b"[]", ecrit)
        self.assertNotIn(b'[""]', ecrit)
        # une fiche sans cle : comptee « sans cle », jamais cherchee sous « [] »
        resultat, lu, _ = self.jouer([fiche_reelle(pk="")])
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertEqual(lu["mesures"]["Fallacies"]["sans_cle"], 8, resultat.stdout)
        self.assertEqual(lu["mesures"]["Fallacies"]["fiches"], 0, resultat.stdout)
        self.assertEqual(cellules_de(lu), [])
        # un texte blanc (des espaces seuls) se lit vide lui aussi : la page ne retient
        # un texte que s'il n'est pas vide apres Trim (`Texts.Of`, `EntryPage.cs`)
        resultat, lu, ecrit = self.jouer([fiche_reelle(), version_reelle(
            mode="Resolve", textes=dict(TEXTE_ELU, Name="   "))])
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertEqual(cellules_de(lu), [("desc_en", TEXTE_ELU["Description"])],
                         resultat.stdout)
        self.assertIn(b",en one,", ecrit)

    def test_3_les_champs_se_lisent_sur_la_chaine(self):
        """Point 3 : la version elue qui part d'une version elue se lit sur sa chaine.

        Sur le releve mesure par ai-01, une version part d'une version ELUE (`de8e281c`
        part de `efbc5337`) : l'ancien outil repondait « version sans fiche — ecartee »,
        zero cellule, code 0.
        """
        premiere = {"Name": TEXTE_ELU["Name"], "Example": TEXTE_COMPLET["Example"]}
        seconde = {"Description": TEXTE_ELU["Description"]}
        for mode in ("Link", "Resolve"):
            resultat, lu, _ = self.jouer([
                fiche_reelle(),
                version_reelle(guid="v1", original="g1", langue="en", textes=premiere,
                               mode=mode),
                version_reelle(guid="v2", original="v1", langue="en", textes=seconde,
                               mode=mode)])
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 0, "%s : %s" % (mode, sortie))
            self.assertEqual(cellules_de(lu), sorted([
                ("desc_en", TEXTE_ELU["Description"]),
                ("example_en", TEXTE_COMPLET["Example"]),
                ("text_en", TEXTE_ELU["Name"])]), mode)
            # l'aieule est PORTEE par sa descendante : une ligne, pas un conflit
            self.assertEqual(len(lu["portees"]), 1, "%s : %s" % (mode, lu["portees"]))
            self.assertIn("guid=v1", lu["portees"][0])
            self.assertIn("guid=v2", lu["portees"][0])
        # une etape ecrite dans une autre langue est sautee : la page du site aussi
        resultat, lu, _ = self.jouer([
            fiche_reelle(),
            version_reelle(guid="v1", original="g1", langue="fr",
                           textes={"Name": "Texte francais (elu)"}, mode="Resolve"),
            version_reelle(guid="v2", original="v1", langue="en", textes=seconde,
                           mode="Resolve")])
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertEqual(cellules_de(lu), [("desc_en", TEXTE_ELU["Description"]),
                                           ("text_fr", "Texte francais (elu)")])

    def test_4_une_chaine_perdue_ou_bouclee_refuse_le_lot(self):
        """Point 3 : chaine perdue ou bouclee — la version elue est refusee, nommee."""
        cas = [
            ("sans fiche", [fiche_reelle(),
                            version_reelle(original="absente", mode="Resolve")]),
            ("boucle", [fiche_reelle(),
                        version_reelle(guid="v1", original="v2", textes=TEXTE_ELU,
                                       mode="Resolve"),
                        version_reelle(guid="v2", original="v1", textes={},
                                       mode="Resolve")]),
        ]
        for motif, blocs in cas:
            resultat, lu, ecrit = self.jouer(blocs)
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 2, "%s : %s" % (motif, sortie))
            self.assertIn("REFUS", sortie, motif)
            self.assertIn(motif, sortie, motif)
            self.assertIn("rien n'a ete ecrit", sortie, motif)
            self.assertIsNone(lu, "%s : un rapport a ete ecrit malgre le refus" % motif)
        # la version NON elue dont la chaine se perd reste une ligne
        resultat, lu, _ = self.jouer([fiche_reelle(), version_reelle(
            original="absente", mode="Resolve", etat="proposed")])
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)
        self.assertEqual(len(lu["anomalies"]), 1, lu["anomalies"])
        self.assertIn("sans fiche", lu["anomalies"][0])
        self.assertEqual(cellules_de(lu), [])

    def test_5_aucune_version_elue_n_est_ecartee_en_silence(self):
        """Point 3 : chacune des raisons d'ecarter une version elue est un refus nomme.

        L'ancien outil ecartait ces versions d'une ligne, puis sortait 0.
        """
        cas = [
            ("langue inconnue", [fiche_reelle(),
                                 version_reelle(langue="xx", mode="Resolve")], None),
            # sur la forme reelle toute fiche a huit blocs : la reference manque quand
            # l'export omet la culture de la version
            ("pas de fiche de reference",
             [fiche_reelle(cultures=("fr-FR", "en-US")),
              version_reelle(langue="ru", mode="Resolve")], None),
            ("absente du CSV", [fiche_reelle(pk="9"), version_reelle(mode="Resolve")],
             None),
            # la cle de la fiche figure deux fois dans le CSV : la seconde rangee la prend
            ("dupliquee dans le CSV", [fiche_reelle(), version_reelle(mode="Resolve")],
             [(b"\r\n2,", b"\r\n1,")]),
            ("trop court", [fiche_reelle(), version_reelle(mode="Resolve")], "court"),
            ("deux blocs", [fiche_reelle(), version_desaccord()], None),
        ]
        for motif, blocs, depot in cas:
            resultat, lu, _ = self.jouer(blocs, depot)
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 2, "%s : %s" % (motif, sortie))
            self.assertIn("REFUS", sortie, motif)
            self.assertIn(motif, sortie, motif)
            self.assertIn("version(s) elue(s) ecartee(s)", sortie, motif)

    def test_6_une_valeur_balisee_est_refusee(self):
        """Point 4 : un element dans la valeur, ou une balise echappee : refus nomme.

        L'ancien outil annoncait `text_en : 12 -> 6 car.` : il prenait le texte d'avant
        la balise et perdait le reste.
        """
        cas = [
            ("element", [fiche_reelle(), version_reelle(
                textes=dict(TEXTE_ELU, Name="Humor <strong>effect</strong>"),
                mode="Resolve")]),
            ("element", [fiche_avec_element(), version_reelle(mode="Resolve")]),
            ("balise", [fiche_reelle(), version_reelle(
                textes=dict(TEXTE_ELU, Name="Humor &lt;strong&gt;effect&lt;/strong&gt;"),
                mode="Resolve")]),
        ]
        for motif, blocs in cas:
            resultat, lu, ecrit = self.jouer(blocs)
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 2, "%s : %s" % (motif, sortie))
            self.assertIn("REFUS", sortie, motif)
            self.assertIn(motif, sortie, motif)
            # ni le texte coupe, ni la balise ne sont entres dans le CSV
            self.assertNotIn(b"Humor", ecrit or b"", motif)
            self.assertNotIn(b"strong", ecrit or b"", motif)

    def test_7_l_etat_et_la_langue_se_lisent_comme_le_site(self):
        """La page compare l'etat sans casse et normalise la langue ; l'outil aussi.

        Trois consequences de la lecture du site (`EntryPage.cs`), hors des quatre
        points : `Elected` est elu, `EN-US` vise la colonne anglaise, et une reference
        ecrite en ligne n'est pas un guid.
        """
        attendues = [("desc_en", TEXTE_ELU["Description"]), ("text_en", TEXTE_ELU["Name"])]
        for libelle, version in (
                ("etat", version_reelle(etat="Elected", mode="Resolve")),
                ("langue", version_reelle(langue="EN-US", mode="Resolve"))):
            resultat, lu, _ = self.jouer([fiche_reelle(), version])
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 0, "%s : %s" % (libelle, sortie))
            self.assertEqual(cellules_de(lu), attendues, libelle)
            self.assertEqual(lu["mesures"]["Fallacies"]["elues"], 1, libelle)
        resultat, _, _ = self.jouer([fiche_reelle(), reference_en_ligne()])
        sortie = (resultat.stdout or "") + (resultat.stderr or "")
        self.assertEqual(resultat.returncode, 2, sortie)
        self.assertIn("REFUS", sortie)
        self.assertIn("Original", sortie)

    def test_8_onze_versions_une_elue_deux_cellules_dans_les_deux_modes(self):
        """Le resultat qu'ai-01 attend de ses deux releves reels, sur la forme reelle.

        « 11 versions, 1 elue, 2 cellules (`text_en` et `desc_en`), dans les deux
        modes. » Les dix versions proposees restent des lignes : ni refus, ni
        conflit, ni anomalie — celle qui part de la version elue trouve sa fiche.
        """
        for mode in ("Link", "Resolve"):
            resultat, lu, ecrit = self.jouer(blocs_onze(mode))
            sortie = (resultat.stdout or "") + (resultat.stderr or "")
            self.assertEqual(resultat.returncode, 0, "%s : %s" % (mode, sortie))
            self.assertNotIn("CONFLIT", sortie, mode)
            self.assertIsNotNone(lu, "%s : aucun rapport" % mode)
            mesures = lu["mesures"]["Fallacies"]
            self.assertEqual((mesures["fiches"], mesures["versions"], mesures["elues"]),
                             (2, 11, 1), "%s : %s" % (mode, mesures))
            self.assertEqual(cellules_de(lu), DEUX_CELLULES, mode)
            self.assertEqual(lu["anomalies"], [], "%s : %s" % (mode, lu["anomalies"]))
            self.assertEqual(lu["portees"], [], "%s : %s" % (mode, lu["portees"]))
            self.assertIn(TEXTE_ELU["Name"].encode(), ecrit, mode)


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

# --------------------------------------------------------------------------------------
# Les temoins de la forme reelle (contre-revue ai-01, 01/01)
# --------------------------------------------------------------------------------------
# Un temoin est une fonction qui rend les BLOCS du releve ; le decorateur porte ce que
# l'outil doit rendre. Tous jouent la forme reelle : huit blocs par entite, `[]` pour
# toute valeur vide.
#
# `attendu` : `code` (0 par defaut) ; `refus` (un motif : code 2, « REFUS » et le mot) ;
# `cellules` (paires (colonne, valeur ecrite), comparees TOUTES) ; `mesures` (un
# sous-ensemble, cle par cle) ; `portees`, `anomalies` (un nombre) ; `intact` (des
# fragments qui doivent rester dans le CSV ecrit) ; `absent` (des fragments qui ne
# doivent pas y entrer).
#
# `depot` : la modification du depot de test avant le lancement — None, ou des
# remplacements d'octets. `courte=True` coupe ensuite la premiere rangee apres
# `example_fr` : ses cellules anglaises n'existent plus.
TEMOINS_REELS = {}


def temoin_reel(attendu, depot=None, courte=False):
    """Enregistre un temoin de la forme reelle sous le nom de sa fonction."""
    def enregistrer(fabrique):
        TEMOINS_REELS[fabrique.__name__] = (fabrique, depot, courte, attendu)
        return fabrique
    return enregistrer


DEUX_CELLULES = [("desc_en", TEXTE_ELU["Description"]), ("text_en", TEXTE_ELU["Name"])]
TROIS_CELLULES = DEUX_CELLULES + [("example_en", TEXTE_COMPLET["Example"])]


@temoin_reel({"cellules": TROIS_CELLULES,
              "mesures": {"Fallacies": {"blocs": 16, "versions": 1, "blocs_versions": 8,
                                        "elues": 1, "sans_cle": 0}}})
def resolve(fixture):
    """Point 2 : huit blocs d'une version en valent UNE (`Resolve`)."""
    return [fiche_reelle(), version_reelle(mode="Resolve", textes=TEXTE_COMPLET)]


@temoin_reel({"cellules": DEUX_CELLULES, "intact": [b"ex en one"], "absent": [b"[]"]})
def vide(fixture):
    """Point 1 : le bloc elu que cite ai-01 (`Example` = `[]`) : l'exemple ne bouge pas."""
    return [fiche_reelle(), version_reelle(mode="Resolve")]


@temoin_reel({"cellules": [], "mesures": {"Fallacies": {"fiches": 0, "sans_cle": 8}}})
def sans_cle(fixture):
    """Point 1 : une fiche sans cle est comptee « sans cle », jamais cherchee sous `[]`."""
    return [fiche_reelle(pk="")]


@temoin_reel({"cellules": TROIS_CELLULES,
              "mesures": {"Fallacies": {"blocs": 16, "versions": 1, "blocs_versions": 8,
                                        "elues": 1, "sans_cle": 0}}})
def lien(fixture):
    """Point 2 : `Link`, reference partagee — huit blocs, une version."""
    return [fiche_reelle(), version_reelle(mode="Link", textes=TEXTE_COMPLET,
                                           reference_partagee=True)]


@temoin_reel({"cellules": TROIS_CELLULES, "portees": 1})
def chaine(fixture):
    """Point 3 : v2 part de v1, qui part de la fiche ; v1 est portee par v2."""
    return [fiche_reelle(),
            version_reelle(guid="v1", original="g1", langue="en",
                           textes={"Name": TEXTE_ELU["Name"],
                                   "Example": TEXTE_COMPLET["Example"]}, mode="Resolve"),
            version_reelle(guid="v2", original="v1", langue="en",
                           textes={"Description": TEXTE_ELU["Description"]}, mode="Resolve")]


@temoin_reel({"refus": "sans fiche"})
def perdue(fixture):
    """Point 3 : la version elue dont la chaine se perd REFUSE le lot."""
    return [fiche_reelle(), version_reelle(original="absente", mode="Resolve")]


@temoin_reel({"code": 0, "cellules": [], "anomalies": 1})
def perdue_non_elue(fixture):
    """Point 3 : la version NON elue dont la chaine se perd reste une ligne."""
    return [fiche_reelle(), version_reelle(original="absente", mode="Resolve",
                                           etat="proposed")]


@temoin_reel({"cellules": DEUX_CELLULES,
              "mesures": {"Fallacies": {"fiches": 2, "versions": 11, "elues": 1}},
              "anomalies": 0, "portees": 0})
def onze(fixture):
    """Le critere d'acceptation d'ai-01 : 11 versions, 1 elue, 2 cellules (`Resolve`).

    Les dix proposees ont leur fiche : aucune n'est une anomalie."""
    return blocs_onze("Resolve")


@temoin_reel({"refus": "boucle"})
def boucle(fixture):
    """Point 3 : deux versions qui partent l'une de l'autre refusent le lot."""
    return [fiche_reelle(),
            version_reelle(guid="v1", original="v2", textes=TEXTE_ELU, mode="Resolve"),
            version_reelle(guid="v2", original="v1", textes={}, mode="Resolve")]


@temoin_reel({"refus": "langue inconnue"})
def langue(fixture):
    return [fiche_reelle(), version_reelle(langue="xx", mode="Resolve")]


@temoin_reel({"refus": "pas de fiche de reference"}, depot=[(b",en one,", b",fr un,")])
def reference(fixture):
    """La fiche n'a pas de bloc anglais, et le depot porte le texte francais dans la
    colonne anglaise : lire le bloc francais comme base ecrit la colonne anglaise."""
    return [fiche_reelle(cultures=("fr-FR",)),
            version_reelle(langue="en", textes={"Name": TEXTE_ELU["Name"]}, mode="Resolve")]


@temoin_reel({"refus": "absente du CSV"})
def cle_absente(fixture):
    return [fiche_reelle(pk="9"), version_reelle(mode="Resolve")]


@temoin_reel({"refus": "dupliquee dans le CSV"}, depot=[(b"\r\n2,", b"\r\n1,")])
def cle_dupliquee(fixture):
    return [fiche_reelle(), version_reelle(mode="Resolve")]


@temoin_reel({"refus": "trop court"}, depot=[(b",ex fr un,", b",en one,")], courte=True)
def courte(fixture):
    """La rangee n'a plus de cellules anglaises, et sa derniere cellule (l'exemple
    francais) porte le texte anglais du depot : la lire a la place de `text_en` ecrase
    l'exemple francais."""
    return [fiche_reelle(), version_reelle(
        textes={"Name": TEXTE_ELU["Name"]}, mode="Resolve")]


@temoin_reel({"refus": "deux blocs"})
def desaccord(fixture):
    return [fiche_reelle(), version_desaccord()]


@temoin_reel({"refus": "element"})
def element_version(fixture):
    """Point 4 : la balise est dans la valeur de la version."""
    return [fiche_reelle(), version_reelle(
        textes=dict(TEXTE_ELU, Name="Humor <strong>effect</strong>"), mode="Resolve")]


@temoin_reel({"refus": "element"}, depot=[(b",en one,", b",english ,")])
def element_fiche(fixture):
    """Point 4 : la balise est dans la valeur de la fiche (la base). Le depot porte ce
    que le parseur en lit (« english », sans l'element) : croire cette base tronquee
    ferait ecrire."""
    return [fiche_avec_element(), version_reelle(mode="Resolve")]


@temoin_reel({"refus": "balise"})
def echappee(fixture):
    """Point 4 : la balise echappee (`&lt;strong&gt;`) est refusee aussi."""
    return [fiche_reelle(), version_reelle(
        textes=dict(TEXTE_ELU, Name="Humor &lt;strong&gt;effect&lt;/strong&gt;"),
        mode="Resolve")]


@temoin_reel({"cellules": [("desc_en", TEXTE_ELU["Description"])], "intact": [b",en one,"]})
def blanche(fixture):
    """Point 1 : un texte blanc (des espaces seuls) se lit vide, comme la page le lit
    (`Texts.Of`, `EntryPage.cs` : le texte est retenu s'il n'est pas vide apres Trim)."""
    return [fiche_reelle(), version_reelle(textes=dict(TEXTE_ELU, Name="   "),
                                           mode="Resolve")]


@temoin_reel({"cellules": DEUX_CELLULES, "mesures": {"Fallacies": {"elues": 1}}})
def etat(fixture):
    """`Elected` est elu pour le site : il l'est pour l'outil."""
    return [fiche_reelle(), version_reelle(etat="Elected", mode="Resolve")]


@temoin_reel({"cellules": DEUX_CELLULES})
def langue_normalisee(fixture):
    """`EN-US` vise la colonne anglaise, comme sur le site."""
    return [fiche_reelle(), version_reelle(langue="EN-US", mode="Resolve")]


@temoin_reel({"refus": "Original"})
def en_ligne(fixture):
    return [fiche_reelle(), reference_en_ligne()]


@temoin_reel({"cellules": [("desc_en", TEXTE_ELU["Description"]),
                           ("text_fr", "Texte francais (elu)")]})
def autre_langue(fixture):
    """v1 (fr) part de la fiche, v2 (en) part de v1 : v2 ne lit pas le nom de v1."""
    return [fiche_reelle(),
            version_reelle(guid="v1", original="g1", langue="fr",
                           textes={"Name": "Texte francais (elu)"}, mode="Resolve"),
            version_reelle(guid="v2", original="v1", langue="en",
                           textes={"Description": TEXTE_ELU["Description"]}, mode="Resolve")]


def jouer_temoin_reel(temoin, fixture, chemin_outil):
    """Joue un temoin de la forme reelle contre l'outil sain ou le mutant."""
    fabrique, depot, courte, attendu = TEMOINS_REELS[temoin]
    for avant, apres in depot or ():
        fixture.remplacer_cellule(FALLACIES, avant, apres)
    if courte:
        rendre_la_premiere_rangee_courte(fixture)
    xml = fixture.ecrire_releve("releve.xml", fabrique(fixture))
    rapport = os.path.join(fixture.dossier, "rapport.json")
    try:
        resultat = fixture.lancer("--releve", xml, "--out", fixture.out, "--rapport",
                                  rapport, outil=chemin_outil, delai=DELAI_BATTERIE)
    except subprocess.TimeoutExpired:
        return "tue", "delai depasse (%d s) : l'outil boucle" % DELAI_BATTERIE
    lu = fixture.lire_rapport(rapport) if os.path.exists(rapport) else None
    ecrit = None
    if os.path.exists(fixture.sortie(FALLACIES)):
        ecrit = fixture.lire_sortie(FALLACIES)
    return juger_temoin_reel(attendu, resultat, lu, ecrit)


def juger_temoin_reel(attendu, resultat, lu, ecrit):
    """Rend (verdict, detail) : TUE quand l'attendu n'est plus rendu.

    Un plantage n'est pas un tue (« casse ») : il ne dit pas quelle garde manquait.
    """
    if "Traceback" in (resultat.stderr or ""):
        return "casse", (resultat.stderr or "").strip().splitlines()[-1]
    sortie = (resultat.stdout or "") + (resultat.stderr or "")
    if "refus" in attendu:
        # Un refus n'ecrit NI rapport, NI CSV : l'attendu d'un refus est cela seul.
        ecrites = cellules_de(lu) if lu is not None else None
        if resultat.returncode != 2:
            return "tue", "plus de refus (code %d), cellules ecrites : %s" % (
                resultat.returncode, "aucun rapport" if ecrites is None else ecrites)
        if "REFUS" not in sortie:
            return "tue", "code 2 sans « REFUS » : le lot est arrete pour une autre raison"
        if attendu["refus"] not in sortie:
            return "tue", "le refus ne nomme plus « %s »" % attendu["refus"]
        if ecrit is not None:
            return "tue", "un CSV a ete ecrit malgre le refus"
        return "non_vu", "le refus est rendu, rien n'a ete ecrit"
    if resultat.returncode != attendu.get("code", 0):
        return "tue", "code %d au lieu de %d" % (resultat.returncode, attendu.get("code", 0))
    ecrites = cellules_de(lu) if lu is not None else None
    if ecrites != sorted(attendu.get("cellules", [])):
        return "tue", "cellules ecrites %r au lieu de %r" % (
            ecrites, sorted(attendu.get("cellules", [])))
    for jeu, mesures in attendu.get("mesures", {}).items():
        lues = (lu or {}).get("mesures", {}).get(jeu, {})
        for cle, valeur in mesures.items():
            if lues.get(cle) != valeur:
                return "tue", "mesure %s.%s = %r au lieu de %r" % (
                    jeu, cle, lues.get(cle), valeur)
    for cle in ("portees", "anomalies"):
        if cle in attendu and len((lu or {}).get(cle, [])) != attendu[cle]:
            return "tue", "%s : %d au lieu de %d" % (
                cle, len((lu or {}).get(cle, [])), attendu[cle])
    for fragment in attendu.get("intact", ()):
        if ecrit is None or fragment not in ecrit:
            return "tue", "« %s » n'est plus dans le CSV ecrit" % fragment
    for fragment in attendu.get("absent", ()):
        if ecrit is not None and fragment in ecrit:
            return "tue", "« %s » est entre dans le CSV" % fragment
    return "non_vu", "l'attendu est encore rendu"


MUTANTS = [
    ("une version n'est plus une version", "return bool(self.champs.get(\"Original\", \"\").strip())",
     "return False", "version_en", "ecrit"),
    ("un etat non elu est accepte", "if not version.est_elue():", "if False:",
     "proposee", "ecrit"),
    ("la langue de la version est ignoree",
     "return self.champs.get(\"Langue\", \"\").strip().lower().replace(\"_\", \"-\").split(\"-\")[0]",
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
    # --- la forme reelle (contre-revue ai-01, 01/01) : un mutant, un temoin, un tueur
    ("un champ vide reste ecrit `[]`", "if texte.strip() in VIDE:", "if False:",
     "vide", "reel"),
    ("un texte blanc sur une version vaut une valeur",
     "if texte is not None and texte.strip():", "if texte is not None:",
     "blanche", "reel"),
    ("les huit blocs d'une version en valent huit",
     "versions = fusionner(blocs_versions)", "versions = blocs_versions",
     "resolve", "reel"),
    ("deux blocs de meme guid font deux versions",
     'groupes.setdefault(bloc.guid or "\\x00%d" % id(bloc), []).append(bloc)',
     'groupes.setdefault("\\x00%d" % id(bloc), []).append(bloc)', "lien", "reel"),
    ("la chaine s'arrete au premier pas", "for pas in chaine:",
     "for pas in chaine[:1]:", "chaine", "reel"),
    ("une version elue portee par une autre est lue quand meme",
     "portees.setdefault(id(basse), version.etiquette())", PASS, "chaine", "reel"),
    ("la chaine ne remonte pas d'une version a l'autre",
     "pas = par_guid.get(cible)", "pas = None", "chaine", "reel"),
    ("une version elue ecartee ne refuse plus le lot", "if ecartees:", "if False:",
     "perdue", "reel"),
    ("une version elue sans fiche est ecartee en silence",
     "ecartees.append(Ecart.SANS_FICHE % (etiquette, raison))", PASS, "perdue", "reel"),
    ("la fiche de reference est prise dans une autre langue",
     'base = fiche["cultures"].get(CODE_CULTURE[code])',
     'base = (fiche["cultures"].get(CODE_CULTURE[code])\n                      or next(iter(fiche["cultures"].values())))',
     "reference", "reel"),
    ("une version elue de langue inconnue est ecartee en silence",
     "ecartees.append(Ecart.LANGUE % (etiquette, code))", PASS, "langue", "reel"),
    ("deux blocs qui discordent ne sont plus un refus",
     "ecartees.append(Ecart.DESACCORD % (etiquette, decidants[0], deux))", PASS,
     "desaccord", "reel"),
    ("les ecarts entre blocs ne sont pas releves",
     'elif champs[champ] != valeur and champ != "Language":', "elif False:",
     "desaccord", "reel"),
    ("une cle dupliquee dans le CSV est dite absente",
     '"dupliquee dans le CSV" if fiche["cle"] in table else "absente du CSV"',
     '"absente du CSV"', "cle_dupliquee", "reel"),
    ("une cle absente du CSV est dite dupliquee",
     '"dupliquee dans le CSV" if fiche["cle"] in table else "absente du CSV"',
     '"dupliquee dans le CSV"', "cle_absente", "reel"),
    ("un enregistrement trop court est lu sur sa derniere cellule",
     "                if ci >= len(rec.cells):\n"
     "                    ecartees.append(Ecart.COURTE % (etiquette, colonne))\n"
     "                    continue",
     "                if ci >= len(rec.cells):\n                    ci = len(rec.cells) - 1",
     "courte", "reel"),
    ("un element dans la valeur de la version passe",
     "if champ_site in source.balises or champ_site in base.balises:",
     "if champ_site in base.balises:", "element_version", "reel"),
    ("un element dans la valeur de la fiche passe",
     "if champ_site in source.balises or champ_site in base.balises:",
     "if champ_site in source.balises:", "element_fiche", "reel"),
    ("une balise echappee passe dans le CSV", "if balise:", "if False:",
     "echappee", "reel"),
    ("l'element enfant n'est pas releve", "if len(enfant):", "if False:",
     "element_version", "reel"),
    ("l'etat se lit avec la casse", "return self.etat.lower() == ETAT_ELU",
     "return self.etat == ETAT_ELU", "etat", "reel"),
    ("la langue declaree n'est pas normalisee",
     '.lower().replace("_", "-").split("-")[0]', "", "langue_normalisee", "reel"),
    ("une reference ecrite en ligne passe pour une fiche",
     'if "Original" in entite.balises:', "if False:", "en_ligne", "reel"),
    ("une etape ecrite dans une autre langue est lue",
     "if pas.code() != code:", "if False:", "autre_langue", "reel"),
    ("une chaine circulaire n'est pas vue", "if id(pas) in vus:", "if False:",
     "boucle", "reel"),
    ("une version non elue qui a sa fiche est dite sans fiche",
     "                if fiche is None:\n                    plan[\"anomalies\"].append(",
     "                if True:\n                    plan[\"anomalies\"].append(",
     "onze", "reel"),
]


def play(mutant, dossier):
    """Joue un mutant : fabrique le temoin, lance l'outil, rend le verdict.

    Le verdict est « tue » quand le mutant ne respecte PLUS le comportement attendu du
    temoin ; « non_vu » quand il le respecte encore (la garde n'etait pas ce qui le
    produisait) ; « casse » quand il plante ; « leve » quand l'ancre n'est pas unique.
    Un temoin de la forme reelle (`TEMOINS_REELS`) se joue contre l'outil et se juge sur
    son attendu (`juger_temoin_reel`) ; un outil qui boucle est tue, nomme « delai
    depasse ».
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
        if temoin in TEMOINS_REELS:
            return jouer_temoin_reel(temoin, fixture, chemin_outil)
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
        try:
            resultat = fixture.lancer("--releve", xml, "--out", fixture.out,
                                      outil=chemin_outil, delai=DELAI_BATTERIE)
        except subprocess.TimeoutExpired:
            return "tue", "delai depasse (%d s) : l'outil boucle" % DELAI_BATTERIE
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
            # une version sans langue declaree doit etre REFUSEE (code 2), et le refus
            # doit NOMMER la langue absente : sans cette garde, l'ecart « langue
            # inconnue » refuserait encore, code 2, sous un autre nom.
            if resultat.returncode != 2:
                return "tue", ("la version sans langue declaree n'a pas ete refusee "
                               "(code %d)" % resultat.returncode)
            if "sans langue declaree" not in (resultat.stdout or "") + (resultat.stderr or ""):
                return "tue", "le refus ne nomme plus la langue absente"
            return "non_vu", "la version sans langue declaree est refusee, nommee"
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

    def test_les_temoins_de_la_forme_reelle_sont_rendus_par_l_outil_sain(self):
        """Un temoin que l'outil SAIN ne rendrait pas tuerait chaque mutant sans rien
        prouver : chacun est joue contre l'outil sain, et doit etre rendu (« non_vu »)."""
        temoins = sorted(TEMOINS_REELS)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executeur:
            resultats = list(executeur.map(self.temoin_sain, temoins))
        for temoin, (verdict, detail) in zip(temoins, resultats):
            if verdict != "non_vu":
                print("TEMOIN %s : l'outil sain ne le rend pas (%s)" % (temoin, detail))
        rendus = sum(1 for verdict, _ in resultats if verdict == "non_vu")
        print("TEMOINS : %d temoins de la forme reelle joues, %d rendus par l'outil sain"
              % (len(resultats), rendus))
        self.assertTrue(all(verdict == "non_vu" for verdict, _ in resultats))

    def temoin_sain(self, temoin):
        with dans_un_dossier() as fixture:
            return jouer_temoin_reel(temoin, fixture, OUTIL)

    def test_batterie(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executeur:
            resultats = list(executeur.map(self.jouer, MUTANTS))
        joues = len(resultats)
        tues = sum(1 for verdict, _ in resultats if verdict == "tue")
        non_vus = sum(1 for verdict, _ in resultats if verdict == "non_vu")
        casses = sum(1 for verdict, _ in resultats if verdict == "casse")
        leves = sum(1 for verdict, _ in resultats if verdict == "leve")
        for mutant, (verdict, detail) in zip(MUTANTS, resultats):
            # Chaque tueur est NOMME : la table de la fiche se copie de cette sortie.
            if verdict == "tue":
                print("TUE %s | temoin %s | %s" % (mutant[0], mutant[3], detail))
            else:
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
            "plancher_auto_test": 64,
        }, ensure_ascii=False))
        return 0
    if "--temoins" in argv:
        # les temoins de la forme reelle contre l'outil (sain, ou celui de --outil)
        suite = unittest.TestSuite([Batterie(
            "test_les_temoins_de_la_forme_reelle_sont_rendus_par_l_outil_sain")])
    elif "--mutants" in argv:
        suite = unittest.TestLoader().loadTestsFromTestCase(Batterie)
    else:
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    resultat = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if resultat.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
