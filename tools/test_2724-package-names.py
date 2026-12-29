#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Noms des fichiers du bundle de release — `docs/release-dossier/package-v2.0.0.ps1` et la
liste des actifs de `v2.0.0`. std-lib + un PowerShell, hors ligne, aucun artefact.

    python -I -X utf8 tools/test_2724-package-names.py
    PACKAGE_NAMES_PS=powershell python -I -X utf8 tools/test_2724-package-names.py   # Windows PowerShell 5.1

POURQUOI CE FICHIER EXISTE. Le script d'empaquetage nommait ses quatre types « Print & Play »
avec l'esperluette, la forme du fichier sur disque. GitHub réécrit `&` en `.` dans le nom d'un
actif : publié, le même PDF s'appelle `Print.Play`. Joué sur un bundle aux noms publiés, le
script d'avant P24-176 annonce 32 manquants et 32 inattendus et rend 1 (**mesuré** le 26/12,
rejoué par le mutant M1) ; la dérive du 15/09 l'avait relevée sans la corriger
(`docs/release-dossier/134-release-assets-drift-2026-09-15.md`, §5).

CE QUI EST ÉPINGLÉ :

  1. la LISTE MESURÉE des 105 actifs de la release `v2.0.0` (`FIXTURE`, lue par l'API le
     2026-12-26 à 17:10Z) est exactement ce que dérive la configuration — les 80 noms de PDF
     sous leur forme publiée (`derive_documents` de `tools/135-downloads-assets-table.py`),
     24 archives, et `manifest-v2.0.0.md` ;
  2. le nom du manifeste est le même au script (son défaut), au README du dossier et à la
     release (`manifest-v2.0.0.md`) ;
  3. les 10 clés du script sont les noms publiés, sans `&` ;
  4. `-NamesFile` : joué sur la liste de `v2.0.0`, le script n'annonce aucun manquant, aucun
     inattendu, aucune ambiguïté et rend 0 ; il en va de même des noms d'avant upload, d'une
     liste préfixée par `<lang>/`, de commentaires et de lignes vides ; un manquant, un
     inattendu, un fichier rangé sous une autre langue, et un document présent sous ses deux
     orthographes rendent 1 et sont nommés ; rien n'est écrit et `-Freshness` n'est pas
     demandé ;
  5. sans `-NamesFile` ni `-Freshness`, le script rend 2 et n'écrit rien ; une liste absente
     rend 2 ;
  6. un bundle sur disque passe sous les noms publiés comme sous les noms d'avant upload, et
     son manifeste nomme chaque fichier sous son nom publié ; un document présent sous les
     deux orthographes, un manquant, un inattendu rendent 1 ; le manifeste par défaut s'écrit
     `manifest-v2.0.0.md` à la racine du bundle ; sans `-SkipHashes`, il porte 80 empreintes.
  7. le CONTRÔLE C1 du guide (`docs/release-dossier/134-guide-validation-v2.0.0.md`) compte les
     EMPREINTES et rien d'autre : le motif est lu DANS le guide, il rend 80 sur le manifeste
     PUBLIÉ (actif `manifest-v2.0.0.md` de la release `v2.0.0`, copié tel quel dans
     `tools/2724-manifeste-v2.0.0-publie.md`) comme sur un manifeste NEUF écrit par le script
     d'empaquetage, et dans les DEUX fins de ligne (CRLF sous Windows, LF sous Linux).
     L'ancien motif `'^sha256|^- '` en comptait 112 (publié) et 86 (neuf) : un compte faux ne
     lève aucune erreur — le contrôle passait pour un contrôle qui compte.

CONTRÔLES INVERSES (classe `ControlesInverse`) : neuf mutations du texte du script, chacune
jouée sous PowerShell. Pour chacune, la copie saine rend le verdict attendu (classe
précédente) et la copie mutée laisse passer le défaut nommé — le test épingle la garde, pas
un effet de bord. Une mutation qui ne s'applique plus (son texte a bougé) est ROUGE, jamais
sautée : `M1` rejoue l'état d'avant le grain.
Le contrôle C1 du guide a son inverse à lui (classes `CompteDesEmpreintes` et
`CompteSurManifesteNeuf`) : l'ancien motif et le motif trop large, joués sur les mêmes
témoins, ne rendent pas 80 — et la ligne de commande du guide, jouée TELLE QUELLE sous
PowerShell, rend 80.

CE QUE CE BANC NE VOIT PAS :

  - que la release en ligne porte TOUJOURS ces 105 actifs : `FIXTURE` est une photographie ;
    la confrontation en lecture seule reste `tools/135-downloads-assets-table.py --release <tag>` ;
  - le contenu d'un PDF : les fichiers du banc sont vides, leurs empreintes ne valent que
    pour eux ;
  - le titre du manifeste ni le nom du script, qui portent `2.0.0` en dur ;
  - Windows PowerShell 5.1 si `pwsh` est sur la machine : le banc prend le premier shell
    trouvé (`PACKAGE_NAMES_PS` pour en imposer un) ;
  - ce que fait un script qui attend une saisie : passé 120 secondes, l'appel est tué et le
    cas compte pour une erreur. Le script d'avant P24-176, joué sur un bundle sans
    `-Freshness`, demandait ce paramètre au prompt (**mesuré** le 26/12) ; un cas normal dure
    moins de deux secondes.
  - la CASSE des noms, en mode liste : un nom tout en minuscules, une extension `.PDF`,
    `print.play` en minuscules dans un nom, ou une lettre d'un type changée (`Pokercards`)
    rendent 0, `files: 80 / 80` — **mesuré** par web2 le 27/12, contre-revue de #2753 : les
    clés de la table des noms attendus ignorent la casse. Le contrôle exact reste
    `tools/135-downloads-assets-table.py --release <tag>` ; sur disque, sous Windows,
    `Test-Path` ignore aussi la casse (préexistant).
  - le REPLI D'INSTALLATION du job de CI qui joue ce banc : l'image `ubuntu-latest` porte
    déjà un PowerShell, l'étape qui l'installerait sinon n'a jamais tourné — **mesuré** le
    27/12 sur la tête `14a05b7f` ; le banc ne peut pas dire quel shell il joue. Si le repli
    échouait un jour, le pas serait rouge : une panne visible, pas un faux vert.

⚠️ Sans PowerShell, les classes jouées se SAUTENT au lieu d'échouer, sauf si la variable
`CI` est posée : un saut n'est pas un vert.
"""
import hashlib
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
SCRIPT = REPO / "docs" / "release-dossier" / "package-v2.0.0.ps1"
README = REPO / "docs" / "release-dossier" / "README.md"
CONFIG = REPO / "Generation" / "Converters" / "Argumentum.AssetConverter" / "WebBasedGenerator" \
    / "WebBasedGeneratorConfig.cs"
OUTIL_135 = HERE / "135-downloads-assets-table.py"
MANIFESTE = "manifest-v2.0.0.md"
LANGUES = ("ar", "en", "es", "fa", "fr", "pt", "ru", "zh")
TYPES_PRINT_PLAY = ("TarotCards_Print.Play_A4", "TarotCards_Print.Play_Light_A4",
                    "PokerCards_Print.Play_A4", "PokerCards_Print.Play_Light_A4")

# Les 105 noms d'actifs de la release v2.0.0, MESURES le 2026-12-26 a 17:10:25Z
# (`gh api repos/ArgumentumGames/Argumentum/releases/tags/v2.0.0`, champs `assets[].name`),
# tries. Une photographie : le controle 1 la confronte a la derivation.
FIXTURE = """
Argumentum_Cards_PNG_ar.zip
Argumentum_Cards_PNG_en.zip
Argumentum_Cards_PNG_es.zip
Argumentum_Cards_PNG_fa.zip
Argumentum_Cards_PNG_fr.zip
Argumentum_Cards_PNG_light_ar.zip
Argumentum_Cards_PNG_light_en.zip
Argumentum_Cards_PNG_light_es.zip
Argumentum_Cards_PNG_light_fa.zip
Argumentum_Cards_PNG_light_fr.zip
Argumentum_Cards_PNG_light_pt.zip
Argumentum_Cards_PNG_light_ru.zip
Argumentum_Cards_PNG_light_zh.zip
Argumentum_Cards_PNG_pt.zip
Argumentum_Cards_PNG_ru.zip
Argumentum_Cards_PNG_zh.zip
Argumentum_Fallacies_Web_A0_ar.pdf
Argumentum_Fallacies_Web_A0_en.pdf
Argumentum_Fallacies_Web_A0_es.pdf
Argumentum_Fallacies_Web_A0_fa.pdf
Argumentum_Fallacies_Web_A0_fr.pdf
Argumentum_Fallacies_Web_A0_pt.pdf
Argumentum_Fallacies_Web_A0_ru.pdf
Argumentum_Fallacies_Web_A0_zh.pdf
Argumentum_Fallacies_Web_A4_ar.pdf
Argumentum_Fallacies_Web_A4_en.pdf
Argumentum_Fallacies_Web_A4_es.pdf
Argumentum_Fallacies_Web_A4_fa.pdf
Argumentum_Fallacies_Web_A4_fr.pdf
Argumentum_Fallacies_Web_A4_pt.pdf
Argumentum_Fallacies_Web_A4_ru.pdf
Argumentum_Fallacies_Web_A4_zh.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_ar.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_en.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_es.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_fa.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_pt.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_ru.pdf
Argumentum_Fallacies_Web_Thumbnails_A4_zh.pdf
Argumentum_MindMaps_ar.zip
Argumentum_MindMaps_en.zip
Argumentum_MindMaps_es.zip
Argumentum_MindMaps_fa.zip
Argumentum_MindMaps_fr.zip
Argumentum_MindMaps_pt.zip
Argumentum_MindMaps_ru.zip
Argumentum_MindMaps_zh.zip
Argumentum_PokerCards_Print.Play_A4_ar.pdf
Argumentum_PokerCards_Print.Play_A4_en.pdf
Argumentum_PokerCards_Print.Play_A4_es.pdf
Argumentum_PokerCards_Print.Play_A4_fa.pdf
Argumentum_PokerCards_Print.Play_A4_fr.pdf
Argumentum_PokerCards_Print.Play_A4_pt.pdf
Argumentum_PokerCards_Print.Play_A4_ru.pdf
Argumentum_PokerCards_Print.Play_A4_zh.pdf
Argumentum_PokerCards_Print.Play_Light_A4_ar.pdf
Argumentum_PokerCards_Print.Play_Light_A4_en.pdf
Argumentum_PokerCards_Print.Play_Light_A4_es.pdf
Argumentum_PokerCards_Print.Play_Light_A4_fa.pdf
Argumentum_PokerCards_Print.Play_Light_A4_fr.pdf
Argumentum_PokerCards_Print.Play_Light_A4_pt.pdf
Argumentum_PokerCards_Print.Play_Light_A4_ru.pdf
Argumentum_PokerCards_Print.Play_Light_A4_zh.pdf
Argumentum_PokerCards_ar.pdf
Argumentum_PokerCards_en.pdf
Argumentum_PokerCards_es.pdf
Argumentum_PokerCards_fa.pdf
Argumentum_PokerCards_fr.pdf
Argumentum_PokerCards_pt.pdf
Argumentum_PokerCards_ru.pdf
Argumentum_PokerCards_zh.pdf
Argumentum_TarotCards_Print.Play_A4_ar.pdf
Argumentum_TarotCards_Print.Play_A4_en.pdf
Argumentum_TarotCards_Print.Play_A4_es.pdf
Argumentum_TarotCards_Print.Play_A4_fa.pdf
Argumentum_TarotCards_Print.Play_A4_fr.pdf
Argumentum_TarotCards_Print.Play_A4_pt.pdf
Argumentum_TarotCards_Print.Play_A4_ru.pdf
Argumentum_TarotCards_Print.Play_A4_zh.pdf
Argumentum_TarotCards_Print.Play_Light_A4_ar.pdf
Argumentum_TarotCards_Print.Play_Light_A4_en.pdf
Argumentum_TarotCards_Print.Play_Light_A4_es.pdf
Argumentum_TarotCards_Print.Play_Light_A4_fa.pdf
Argumentum_TarotCards_Print.Play_Light_A4_fr.pdf
Argumentum_TarotCards_Print.Play_Light_A4_pt.pdf
Argumentum_TarotCards_Print.Play_Light_A4_ru.pdf
Argumentum_TarotCards_Print.Play_Light_A4_zh.pdf
Argumentum_TarotCards_Virtues_ar.pdf
Argumentum_TarotCards_Virtues_en.pdf
Argumentum_TarotCards_Virtues_es.pdf
Argumentum_TarotCards_Virtues_fa.pdf
Argumentum_TarotCards_Virtues_fr.pdf
Argumentum_TarotCards_Virtues_pt.pdf
Argumentum_TarotCards_Virtues_ru.pdf
Argumentum_TarotCards_Virtues_zh.pdf
Argumentum_TarotCards_ar.pdf
Argumentum_TarotCards_en.pdf
Argumentum_TarotCards_es.pdf
Argumentum_TarotCards_fa.pdf
Argumentum_TarotCards_fr.pdf
Argumentum_TarotCards_pt.pdf
Argumentum_TarotCards_ru.pdf
Argumentum_TarotCards_zh.pdf
manifest-v2.0.0.md
"""

MARQUEUR = "[package-v2.0.0]"
EMPREINTE = re.compile(r"^- ([a-z]{2})/(\S+) ([0-9A-F]{64})$", re.M)

# --- P24-181 : le controle C1 du guide de validation doit compter les EMPREINTES ---
GUIDE = REPO / "docs" / "release-dossier" / "134-guide-validation-v2.0.0.md"
MANIFESTE_PUBLIE = HERE / "2724-manifeste-v2.0.0-publie.md"
# L'actif `manifest-v2.0.0.md` de la release `v2.0.0` (asset 930732430), telecharge le
# 29/12 01:38Z et copie tel quel : 12 458 o, 147 lignes, fins de ligne LF, 80 empreintes de
# PDF + 24 empreintes d'archives + 8 puces d'en-tete.
SHA256_PUBLIE = "7ef87f543943b0dedc59524a861c7879f5ba6b3cdbf7842e13298f01b6364494"
# Le motif du guide AVANT le grain : il comptait toutes les puces du manifeste, pas les
# empreintes -- 112 lignes sur le manifeste publie, 86 sur un manifeste neuf (mesure 29/12).
MOTIF_ANCIEN = "^sha256|^- "
# Le motif trop large qu'on pourrait lui substituer : il compte en plus les 24 archives du
# manifeste publie -- 104 lignes (mesure 29/12).
MOTIF_TROP_LARGE = "[0-9a-fA-F]{64}"


def powershell():
    """Le shell qui jouera le script : `PACKAGE_NAMES_PS` si pose, sinon le premier trouve."""
    force = os.environ.get("PACKAGE_NAMES_PS")
    for nom in ([force] if force else ["pwsh", "powershell", "powershell.exe"]):
        if shutil.which(nom):
            return nom
    return None


PS = powershell()


def charger_outil_135():
    spec = importlib.util.spec_from_file_location("out135", OUTIL_135)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def noms_publies():
    """Les 80 noms de PDF sous leur forme publiee, derives de la configuration (jamais tape)."""
    docs, _ = charger_outil_135().derive_documents(CONFIG.read_text(encoding="utf-8-sig"))
    return sorted(docs)


def noms_disque(publies):
    """Les memes fichiers avant upload : GitHub reecrit `&` en `.` dans le nom d'un actif."""
    return [n.replace("Print.Play", "Print&Play") for n in publies]


def archives():
    return sorted("Argumentum_Cards_PNG%s_%s.zip" % (suffixe, l)
                  for l in LANGUES for suffixe in ("", "_light")) + \
        sorted("Argumentum_MindMaps_%s.zip" % l for l in LANGUES)


def jouer(script, *args, timeout=120):
    """Le script joué sous PowerShell : code de retour, sorties standard et d'erreur en texte.

    Au-delà de la borne l'appel est tué et le cas compte pour une erreur : un script qui attend
    une saisie (paramètre obligatoire demandé au prompt) ne suspend pas le banc."""
    commande = [PS, "-NoProfile"]
    if os.name == "nt":
        commande += ["-ExecutionPolicy", "Bypass"]
    return subprocess.run(commande + ["-File", str(script)] + [str(a) for a in args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def lignes(sortie, marqueur):
    return [l for l in sortie.splitlines() if marqueur in l]


def motif_du_guide():
    """Le motif que le guide donne a `Select-String` pour compter les empreintes.

    Lu dans le guide lui-meme : le banc garde la COMMANDE du guide, pas une recopie du motif."""
    texte = GUIDE.read_text(encoding="utf-8")
    motifs = re.findall(r"Select-String -Path manifest-v2\.0\.0\.md -Pattern '([^']+)'", texte)
    if len(motifs) != 1:
        raise AssertionError("le guide doit porter exactement une commande Select-String sur le "
                             "manifeste : %d trouvee(s)" % len(motifs))
    return motifs[0]


def commande_du_guide():
    """La ligne de commande du guide, jouee telle quelle (elle lit `manifest-v2.0.0.md`)."""
    texte = GUIDE.read_text(encoding="utf-8")
    lignes_c1 = [l.strip() for l in texte.splitlines()
                  if "Select-String -Path manifest-v2.0.0.md" in l]
    if len(lignes_c1) != 1:
        raise AssertionError("le guide doit porter exactement une commande Select-String sur le "
                             "manifeste : %d trouvee(s)" % len(lignes_c1))
    return lignes_c1[0]


def compter(motif, donnees):
    """Nombre de LIGNES qui portent le motif. Les octets sont decoupes sur les trois fins de
    ligne (CRLF, LF, CR) : le compte ne depend pas de la fin de ligne du fichier."""
    rx = re.compile(motif.encode("ascii"))
    return sum(1 for ligne in donnees.splitlines() if rx.search(ligne))


def compter_naif(motif, donnees):
    """Le piege : un decoupage sur le seul LF laisse le CR en fin de ligne, et un motif
    ancre en fin de ligne ne trouve plus rien -- 0 au lieu de 80 (mesure 29/12)."""
    rx = re.compile(motif.encode("ascii"))
    return sum(1 for ligne in donnees.split(b"\n") if rx.search(ligne))


def jouer_commande(commande, cwd):
    """La commande du guide, jouee telle quelle sous le shell de la machine, dans `cwd`."""
    return subprocess.run([PS, "-NoProfile", "-Command", commande], cwd=str(cwd),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def ecrire_liste(dossier, lignes_liste):
    chemin = dossier / "noms.txt"
    chemin.write_text("\n".join(lignes_liste) + "\n", encoding="utf-8", newline="\n")
    return chemin


def poser_bundle(dossier, noms):
    for nom in noms:
        langue = nom.rsplit("_", 1)[1][:-4]
        cible = dossier / "bundle" / langue / nom
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes(b"%PDF-1.7\n")


class SansPowerShell(unittest.TestCase):
    """La porte commune aux classes jouees : sans shell, saut hors CI, echec en CI."""

    @classmethod
    def setUpClass(cls):
        if PS is None:
            if os.environ.get("CI"):
                raise AssertionError("CI sans PowerShell : le script d'empaquetage ne peut pas "
                                     "etre joue (instrument absent)")
            raise unittest.SkipTest("aucun PowerShell sur cette machine : contrat LU, pas JOUE")


class ContratLu(unittest.TestCase):
    """Ce qui se lit sans jouer : la liste mesuree, le nom du manifeste, les cles."""

    def test_01_la_liste_mesuree_est_celle_que_derive_la_configuration(self):
        publies = noms_publies()
        attends = sorted(publies + archives() + [MANIFESTE])
        self.assertEqual(len(publies), 80)
        self.assertEqual(sum("Print.Play" in n for n in publies), 32)
        self.assertEqual(FIXTURE.split(), attends)

    def test_02_le_nom_du_manifeste_est_le_meme_au_script_au_readme_et_a_la_release(self):
        script = SCRIPT.read_text(encoding="utf-8")
        defaut = re.findall(r"^\$manifestName = '([^']+)'$", script, re.M)
        self.assertEqual(defaut, [MANIFESTE])
        rangees = [l for l in README.read_text(encoding="utf-8").splitlines()
                   if "package-v2.0.0.ps1" in l and l.startswith("|")]
        self.assertEqual(len(rangees), 2, rangees)
        cites = set()
        for l in rangees:
            cites.update(re.findall(r"manifest-v\d+\.\d+\.\d+\.md", l))
        self.assertEqual(cites, {MANIFESTE})
        self.assertIn(MANIFESTE, FIXTURE.split())

    def test_03_les_cles_du_script_sont_les_noms_publies(self):
        script = SCRIPT.read_text(encoding="utf-8")
        bloc = re.search(r"^\$types = @\(\n(.*?)^\)\n", script, re.M | re.S)
        self.assertIsNotNone(bloc, "bloc $types introuvable")
        cles = re.findall(r"'([^']+)'", bloc.group(1))
        attendus = sorted({re.sub(r"^Argumentum_|_[a-z]{2}\.pdf$", "", n) for n in noms_publies()})
        self.assertEqual(sorted(cles), attendus)
        self.assertEqual(len(cles), 10)
        self.assertFalse([c for c in cles if "&" in c])


class ListeDeNoms(SansPowerShell):
    """Le mode `-NamesFile` : le meme controle, sur une liste, sans bundle."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="p24-176-liste-")
        self.ajout(self._tmp.cleanup)
        self.dossier = pathlib.Path(self._tmp.name)
        self.publies = noms_publies()

    def ajout(self, fonction):
        self.addCleanup(fonction)

    def sain(self, lignes_liste):
        chemin = ecrire_liste(self.dossier, lignes_liste)
        return jouer(SCRIPT, "-NamesFile", chemin)

    def test_04_temoin_la_liste_de_v2_0_0_passe(self):
        p = self.sain(FIXTURE.split())
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "names:"), [
            "%s names: 105 read, 80 pdf, 25 other (not bundle PDFs)" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf in list: 80)" % MARQUEUR])
        for marqueur in ("MISSING", "UNEXPECTED", "AMBIGUOUS"):
            self.assertEqual(lignes(p.stdout, marqueur), [])

    def test_05_la_liste_des_noms_d_avant_upload_passe(self):
        p = self.sain(noms_disque(self.publies))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"),
                         ["%s files: 80 / 80 (pdf in list: 80)" % MARQUEUR])

    def test_06_prefixe_de_langue_commentaires_et_lignes_vides(self):
        source = ["# les actifs de la release v2.0.0", ""] + \
            ["%s/%s" % (n.rsplit("_", 1)[1][:-4], n) for n in self.publies] + ["", "# fin"]
        p = self.sain(source)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "names:"),
                         ["%s names: 80 read, 80 pdf, 0 other (not bundle PDFs)" % MARQUEUR])

    def test_07_un_manquant_est_annonce(self):
        manque = "Argumentum_PokerCards_Print.Play_Light_A4_fa.pdf"
        p = self.sain([n for n in FIXTURE.split() if n != manque])
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "MISSING"), [
            "%s MISSING 1: fa/PokerCards_Print.Play_Light_A4" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 79 / 80 (pdf in list: 79)" % MARQUEUR])

    def test_08_un_inattendu_est_annonce(self):
        p = self.sain(FIXTURE.split() + ["Argumentum_TarotCards_Print.Play_A5_fr.pdf"])
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "UNEXPECTED"), [
            "%s UNEXPECTED 1: Argumentum_TarotCards_Print.Play_A5_fr.pdf" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "MISSING"), [])

    def test_09_les_deux_orthographes_d_un_document_sont_annoncees(self):
        p = self.sain(FIXTURE.split() + ["Argumentum_PokerCards_Print.Play_A4_fr.pdf".replace(
            "Print.Play", "Print&Play")])
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "AMBIGUOUS"), [
            "%s AMBIGUOUS 1: fr/PokerCards_Print.Play_A4 (Argumentum_PokerCards_Print.Play_A4_fr.pdf "
            "and Argumentum_PokerCards_Print&Play_A4_fr.pdf)" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf in list: 81)" % MARQUEUR])

    def la_liste_ou_le_tarot_fr_est_range_sous_en(self):
        """Le document fr manque a sa place et reapparait sous `en/` : sans la garde du dossier,
        il serait credite au fr (la garde d'ambiguite, elle, ne le voit pas : il n'y a qu'un nom)."""
        return [n for n in FIXTURE.split() if n != "Argumentum_TarotCards_fr.pdf"] + \
            ["en/Argumentum_TarotCards_fr.pdf"]

    def test_10_un_fichier_range_sous_une_autre_langue_est_inattendu(self):
        p = self.sain(self.la_liste_ou_le_tarot_fr_est_range_sous_en())
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "UNEXPECTED"), [
            "%s UNEXPECTED 1: en/Argumentum_TarotCards_fr.pdf" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "MISSING"), [
            "%s MISSING 1: fr/TarotCards" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 79 / 80 (pdf in list: 80)" % MARQUEUR])

    def test_11_aucun_manifeste_n_est_ecrit_et_freshness_n_est_pas_demandee(self):
        chemin = ecrire_liste(self.dossier, FIXTURE.split())
        cible = self.dossier / MANIFESTE
        p = jouer(SCRIPT, "-NamesFile", chemin, "-ManifestPath", cible)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse(cible.exists())
        self.assertEqual(sorted(x.name for x in self.dossier.iterdir()), ["noms.txt"])

    def test_12_sans_freshness_ni_liste_le_script_refuse(self):
        vide = self.dossier / "vide"
        vide.mkdir()
        cible = self.dossier / MANIFESTE
        p = jouer(SCRIPT, "-BundleDir", vide, "-ManifestPath", cible)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "-Freshness final|stale is required"), [
            "%s -Freshness final|stale is required (or -NamesFile, for a dry run on a list)" % MARQUEUR])
        self.assertFalse(cible.exists())

    def test_13_une_liste_absente_est_refusee(self):
        p = jouer(SCRIPT, "-NamesFile", self.dossier / "absente.txt")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertEqual(len(lignes(p.stdout, "NamesFile not found:")), 1)


class BundleSurDisque(SansPowerShell):
    """Le mode bundle : les deux orthographes sur disque, un seul fichier par document."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="p24-176-bundle-")
        self.addCleanup(self._tmp.cleanup)
        self.dossier = pathlib.Path(self._tmp.name)
        self.publies = noms_publies()

    def manifeste(self):
        return (self.dossier / "bundle" / MANIFESTE).read_text(encoding="utf-8")

    def test_14_temoin_un_bundle_aux_noms_publies_passe_et_ecrit_le_manifeste_par_son_nom(self):
        poser_bundle(self.dossier, self.publies)
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf on disk: 80)" % MARQUEUR])
        texte = self.manifeste()
        self.assertNotIn("Print&Play", texte)
        # la table d'inventaire nomme les quatre types sous leur nom publie
        for type_publie in TYPES_PRINT_PLAY:
            self.assertIn("| %s |" % type_publie, texte)
        self.assertNotIn("## Empreintes sha256", texte)

    def test_15_un_bundle_aux_noms_d_avant_upload_passe_et_le_manifeste_nomme_les_noms_publies(self):
        poser_bundle(self.dossier, noms_disque(self.publies))
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf on disk: 80)" % MARQUEUR])
        texte = self.manifeste()
        self.assertNotIn("Print&Play", texte)
        self.assertIn("| PokerCards_Print.Play_Light_A4 |", texte)

    def test_16_les_deux_orthographes_d_un_document_dans_le_bundle_font_echouer(self):
        poser_bundle(self.dossier, self.publies)
        double = self.dossier / "bundle" / "fr" / "Argumentum_PokerCards_Print&Play_A4_fr.pdf"
        double.write_bytes(b"%PDF-1.7\n")
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "AMBIGUOUS"), [
            "%s AMBIGUOUS 1: fr/PokerCards_Print.Play_A4 (PokerCards_Print.Play_A4 and "
            "PokerCards_Print&Play_A4)" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 79 / 80 (pdf on disk: 81)" % MARQUEUR])
        self.assertFalse((self.dossier / "bundle" / MANIFESTE).exists())

    def test_17_un_manquant_et_un_inattendu_sont_annonces(self):
        noms = [n for n in self.publies if n != "Argumentum_TarotCards_Virtues_zh.pdf"]
        poser_bundle(self.dossier, noms + ["Argumentum_TarotCards_Virtues_A5_zh.pdf"])
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(lignes(p.stdout, "MISSING"), ["%s MISSING 1: zh/TarotCards_Virtues" % MARQUEUR])
        self.assertEqual(lignes(p.stdout, "UNEXPECTED"), [
            "%s UNEXPECTED 1: zh/Argumentum_TarotCards_Virtues_A5_zh.pdf" % MARQUEUR])

    def test_18_sans_skiphashes_le_manifeste_porte_80_empreintes(self):
        poser_bundle(self.dossier, self.publies)
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        portees = EMPREINTE.findall(self.manifeste())
        self.assertEqual(len(portees), 80)
        attendus = sorted((n.rsplit("_", 1)[1][:-4], re.sub(r"^Argumentum_|_[a-z]{2}\.pdf$", "", n))
                          for n in self.publies)
        self.assertEqual(sorted((l, t) for l, t, _ in portees), attendus)
        self.assertEqual(sum("Print.Play" in t for _, t, _ in portees), 32)


class ControlesInverse(SansPowerShell):
    """Neuf mutations du script : chacune laisse passer le defaut que la garde arrete."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="p24-176-mutant-")
        self.addCleanup(self._tmp.cleanup)
        self.dossier = pathlib.Path(self._tmp.name)
        self.source = SCRIPT.read_text(encoding="utf-8")
        self.publies = noms_publies()

    def mutant(self, nom, remplacements):
        texte = self.source
        for ancien, neuf in remplacements:
            self.assertEqual(texte.count(ancien), 1,
                             "mutation %s non applicable : %r" % (nom, ancien[:60]))
            texte = texte.replace(ancien, neuf)
        chemin = self.dossier / ("package-%s.ps1" % nom)
        chemin.write_text(texte, encoding="utf-8", newline="\n")
        return chemin

    def cles_a_l_esperluette(self):
        return [("'TarotCards_Print.Play_A4'", "'TarotCards_Print&Play_A4'"),
                ("'TarotCards_Print.Play_Light_A4'", "'TarotCards_Print&Play_Light_A4'"),
                ("'PokerCards_Print.Play_A4'", "'PokerCards_Print&Play_A4'"),
                ("'PokerCards_Print.Play_Light_A4'", "'PokerCards_Print&Play_Light_A4'")]

    def test_19_m1_les_cles_a_l_esperluette_laisse_32_manquants_sur_les_noms_publies(self):
        """L'etat d'avant le grain : un bundle aux noms publies rend 1, 32 manquants, 32 inattendus."""
        poser_bundle(self.dossier, self.publies)
        p = jouer(self.mutant("m1", self.cles_a_l_esperluette()), "-Freshness", "final",
                  "-BundleDir", self.dossier / "bundle", "-SkipHashes")
        self.assertEqual(p.returncode, 1)
        self.assertTrue(lignes(p.stdout, "MISSING 32:"), p.stdout)
        self.assertTrue(lignes(p.stdout, "UNEXPECTED 32:"), p.stdout)

    def test_20_m2_ambiguite_non_vue_en_liste(self):
        chemin = self.mutant("m2", [(
            '        if ($present.ContainsKey($key)) { $ambiguous += "$key ($($present[$key]) and $flat)" }',
            "        if ($false) { $ambiguous += '' }")])
        p = jouer(chemin, "-NamesFile", ecrire_liste(
            self.dossier, FIXTURE.split() + ["Argumentum_PokerCards_Print&Play_A4_fr.pdf"]))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"),
                         ["%s files: 80 / 80 (pdf in list: 81)" % MARQUEUR])

    def test_21_m3_ambiguite_non_vue_sur_disque(self):
        chemin = self.mutant("m3", [(
            '        if ($hits.Count -gt 1) { $ambiguous += "$l/$t ($($hits -join \' and \'))"; continue }',
            "        if ($hits.Count -gt 1) { }")])
        poser_bundle(self.dossier, self.publies)
        (self.dossier / "bundle" / "fr" / "Argumentum_PokerCards_Print&Play_A4_fr.pdf").write_bytes(b"x")
        p = jouer(chemin, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf on disk: 81)" % MARQUEUR])

    def test_22_m4_dossier_de_langue_non_verifie(self):
        chemin = self.mutant("m4", [(
            "        if ($dir -and $dir -ne ($key -split '/')[0]) { $unexpected += $n; continue }",
            "        if ($false) { }")])
        liste = [n for n in FIXTURE.split() if n != "Argumentum_TarotCards_fr.pdf"] + \
            ["en/Argumentum_TarotCards_fr.pdf"]
        p = jouer(chemin, "-NamesFile", ecrire_liste(self.dossier, liste))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf in list: 80)" % MARQUEUR])

    def test_23_m5_toute_ligne_est_prise_pour_un_pdf(self):
        chemin = self.mutant("m5", [(
            "    $pdfNames = @($lines | Where-Object { $_ -match '\\.pdf$' })",
            "    $pdfNames = @($lines | Where-Object { $true })")])
        p = jouer(chemin, "-NamesFile", ecrire_liste(self.dossier, FIXTURE.split()))
        self.assertEqual(p.returncode, 1)
        self.assertTrue(lignes(p.stdout, "UNEXPECTED 25:"), p.stdout)

    def test_24_m6_garde_freshness_retiree(self):
        chemin = self.mutant("m6", [("if (-not $Freshness) {", "if ($false) {")])
        vide = self.dossier / "vide"
        vide.mkdir()
        p = jouer(chemin, "-BundleDir", vide, "-ManifestPath", self.dossier / "m.md")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertTrue(lignes(p.stdout, "MISSING 8:"), p.stdout)

    def test_25_m7_nom_du_manifeste_change(self):
        chemin = self.mutant("m7", [("$manifestName = 'manifest-v2.0.0.md'", "$manifestName = 'manifest.md'")])
        poser_bundle(self.dossier, self.publies)
        p = jouer(chemin, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse((self.dossier / "bundle" / MANIFESTE).exists())
        self.assertTrue((self.dossier / "bundle" / "manifest.md").exists())

    def test_26_m8_une_seule_orthographe_reconnue(self):
        chemin = self.mutant("m8", [(
            "    if ($t.Contains('Print.Play')) { return @($t, $t.Replace('Print.Play', 'Print&Play')) }",
            "    if ($false) { return @($t) }")])
        poser_bundle(self.dossier, noms_disque(self.publies))
        p = jouer(chemin, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 1)
        self.assertTrue(lignes(p.stdout, "MISSING 32:"), p.stdout)

    def test_27_m9_les_inattendus_ne_sont_plus_verifies_sur_disque(self):
        chemin = self.mutant("m9", [(
            "$unexpected = @($foundRel | Where-Object { $expectedRel -notcontains $_ })",
            "$unexpected = @()")])
        poser_bundle(self.dossier, self.publies + ["Argumentum_TarotCards_Virtues_A5_fr.pdf"])
        p = jouer(chemin, "-Freshness", "final", "-BundleDir", self.dossier / "bundle",
                  "-SkipHashes")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(lignes(p.stdout, "files:"), [
            "%s files: 80 / 80 (pdf on disk: 81)" % MARQUEUR])


class CompteDesEmpreintes(unittest.TestCase):
    """Le contrôle C1 du guide sur le manifeste PUBLIÉ : lu, sans PowerShell, partout."""

    def setUp(self):
        self.donnees = MANIFESTE_PUBLIE.read_bytes()
        self.motif = motif_du_guide()

    def test_28_le_manifeste_publie_est_copie_tout_quel_de_l_actif_de_la_release(self):
        # La règle `text eol=lf` de .gitattributes garde le témoin en LF sur tout checkout :
        # un checkout à core.autocrlf=true le réécrirait en CRLF et l'empreinte ne tiendrait plus.
        self.assertEqual(hashlib.sha256(self.donnees).hexdigest(), SHA256_PUBLIE,
                         "le témoin n'est plus l'actif publié : ses fins de ligne ont été "
                         "réécrites (règle `text eol=lf` de .gitattributes) ou le fichier a bougé")
        self.assertFalse(self.donnees.startswith(b"\xef\xbb\xbf"), "le témoin porte un BOM")
        lignes_ = self.donnees.splitlines()
        self.assertEqual(len(lignes_), 147)
        self.assertEqual(self.donnees.count(b"\r\n"), 0, "l'actif publié est en LF")
        self.assertEqual(len(EMPREINTE.findall(self.donnees.decode("utf-8"))), 80)
        self.assertEqual(sum(1 for l in lignes_ if b".zip " in l), 24)

    def test_29_le_motif_du_guide_compte_80_empreintes_sur_le_manifeste_publie(self):
        self.assertEqual(compter(self.motif, self.donnees), 80)
        # ce qu'il garde : ni les archives, ni les puces d'en-tête
        gardees = [l for l in self.donnees.splitlines()
                   if re.search(self.motif.encode("ascii"), l)]
        self.assertFalse([l for l in gardees if b".zip" in l or l.startswith(b"- **")], gardees)

    def test_30_les_deux_fins_de_ligne_donnent_le_meme_compte(self):
        crlf = self.donnees.replace(b"\n", b"\r\n")
        self.assertEqual(crlf.count(b"\r\n"), 147)
        self.assertEqual(len(crlf) - len(self.donnees), 147)
        self.assertEqual(compter(self.motif, crlf), 80)
        # Le piège : découpé sur le seul LF, un manifeste CRLF garde son CR en fin de ligne,
        # et le motif ancré en fin de ligne ne trouve plus rien.
        self.assertEqual(compter_naif(self.motif, crlf), 0)

    def test_31_l_ancien_motif_et_le_motif_trop_large_ne_comptent_pas_80(self):
        self.assertEqual(compter(MOTIF_ANCIEN, self.donnees), 112)      # 80 + 24 archives + 8 puces
        self.assertEqual(compter(MOTIF_TROP_LARGE, self.donnees), 104)  # 80 + 24 archives
        self.assertNotEqual(self.motif, MOTIF_ANCIEN)
        self.assertNotEqual(self.motif, MOTIF_TROP_LARGE)


class CompteSurManifesteNeuf(SansPowerShell):
    """Le contrôle C1 du guide sur un manifeste NEUF, et sa commande jouée telle quelle."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="p24-181-bundle-")
        self.addCleanup(self._tmp.cleanup)
        self.dossier = pathlib.Path(self._tmp.name)
        poser_bundle(self.dossier, noms_publies())
        p = jouer(SCRIPT, "-Freshness", "final", "-BundleDir", self.dossier / "bundle")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.fichier = self.dossier / "bundle" / MANIFESTE
        self.neuf = self.fichier.read_bytes()

    @staticmethod
    def autre_fin_de_ligne(donnees):
        """Les mêmes lignes, avec l'autre fin de ligne (CRLF ↔ LF)."""
        if donnees.count(b"\r\n"):
            return donnees.replace(b"\r\n", b"\n")
        return donnees.replace(b"\n", b"\r\n")

    def test_32_le_motif_du_guide_compte_80_empreintes_sur_un_manifeste_neuf(self):
        motif = motif_du_guide()
        self.assertEqual(compter(motif, self.neuf), 80)
        autre = self.autre_fin_de_ligne(self.neuf)
        self.assertNotEqual(autre, self.neuf, "le manifeste neuf n'a pas de fin de ligne connue")
        self.assertEqual(len(autre.splitlines()), len(self.neuf.splitlines()))
        self.assertEqual(compter(motif, autre), 80)

    def test_33_l_ancien_motif_compte_86_sur_un_manifeste_neuf(self):
        # 80 empreintes + 6 puces d'en-tête, et 0 ligne `sha256` : le script d'aujourd'hui
        # écrit `- <langue>/<type> <sha256>`.
        self.assertEqual(compter(MOTIF_ANCIEN, self.neuf), 86)
        self.assertEqual(compter("^sha256", self.neuf), 0)

    def test_34_la_commande_du_guide_jouee_telle_quelle_rend_80(self):
        commande = commande_du_guide()
        temoins = [("publie-lf", MANIFESTE_PUBLIE.read_bytes())]
        temoins.append(("publie-crlf", self.autre_fin_de_ligne(temoins[0][1])))
        temoins.append(("neuf", self.neuf))
        temoins.append(("neuf-autre", self.autre_fin_de_ligne(self.neuf)))
        for nom, octets in temoins:
            with self.subTest(manifeste=nom):
                dossier = self.dossier / ("c1-" + nom)
                dossier.mkdir()
                (dossier / MANIFESTE).write_bytes(octets)
                p = jouer_commande(commande, dossier)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertEqual(p.stdout.strip(), "80", p.stdout + p.stderr)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if PS is not None:
        # ecrit et vide avant le banc : en CI, la derniere ligne du journal est le verdict
        print("PowerShell joue : %s" % PS)
        sys.stdout.flush()
    unittest.main(argv=[sys.argv[0]])
