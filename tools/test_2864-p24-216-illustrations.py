#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Suite des illustrations : la liste, le manifeste, le tri (#2864, P24-216) -- std-lib, hors ligne.

    python -I -X utf8 tools/test_2864-p24-216-illustrations.py             # la suite
    python -I -X utf8 tools/test_2864-p24-216-illustrations.py --mutants    # la batterie seule
    python -I -X utf8 tools/test_2864-p24-216-illustrations.py --temoins    # les témoins seuls
    python -I -X utf8 tools/test_2864-p24-216-illustrations.py --contrat    # les comptes, pour la CI
    python -I -X utf8 tools/test_2864-p24-216-illustrations.py --outil F   # le contrôle inverse

CE QU'ELLE GARDE, ET POURQUOI ELLE EST SÉPARÉE DE L'AUTO-TEST.
`tools/2864-p24-216-illustrations.py` n'a pas d'auto-test : cette suite-ci le prend par la
LIGNE DE COMMANDE, sur un dépôt jetable dont l'EN-TÊTE est celui du dépôt réel (copié à la
volée, jamais recopié à la main) et dont la colonne « carte » porte son vocabulaire réel
(1, 2, ou vide), et lit ce qu'un opérateur lirait : code de sortie, sortie standard et
d'erreur, rapport JSON, fichiers écrits.

  1. LA LISTE. Les fiches sans image, la racine hors liste, le tableau des niveaux, les
     images sans fiche, les images identiques octet pour octet, le lot et sa reprise.
  2. LE MANIFESTE. Chaque faute est nommée : en-tête, image absente du dossier, image sans
     ligne, origine hors vocabulaire ou non écrite, champ obligatoire vide, choix qui n'est
     pas « retenu », date dans le futur ou illisible, deux lignes pour la même image, clé
     qui n'est pas celle de la fiche, fichier écrit sous un autre dossier. Ce qui reste à
     compléter est compté, et devient fautif sous `--strict`.
  3. LE TRI. Les défauts de l'étape 3 de l'Epic, chacun refusé avec sa preuve : un fichier
     illisible, une image trop petite ou trop lourde, une seconde encre qui se voit (un
     bruit de quelques unités n'en est pas une), pas de fond transparent, une ligne de
     texte -- huit signes ou plus, dont un troué, aux largeurs variées : une rangée de
     traits ou de signes égaux n'en est pas une --, la copie d'une référence, le doublon
     dans le dossier.
  4. LA FORME RÉELLE. Sur le dépôt réel : la liste de l'outil est comparée à un RECOMPTAGE
     INDÉPENDANT (le CSV et le dossier des illustrations relus ici, sans aucune fonction de
     l'outil), et le manifeste commité se vérifie sans faute. Les chiffres datés de l'Epic
     (#2864, état du 01/01/2027) ne sont pas épinglés ici : la liste est celle du jour, et
     le premier lot illustré la change.
  5. LA MUTATION. Chaque mutant neutralise UNE garde. Le mutant est TUÉ quand le témoin --
     une entrée dont le comportement correct est connu -- n'est plus respecté. Chaque
     témoin est d'abord joué contre l'outil SAIN, et doit y être rendu ; un plantage n'est
     pas une mise à mort.

Aucun cas n'ouvre de connexion, n'écrit dans le dépôt, n'atteint le site : le dépôt de
travail est un dossier jetable.
"""

import concurrent.futures
import contextlib
import csv
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
OUTIL = os.path.join(ICI, "2864-p24-216-illustrations.py")

CSV_FICHES = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
DOSSIER_IMAGES = "Cards/Fallacies/Assets/Fallacy-front"
MANIFESTE = "manifeste.csv"
# Les paliers de l'Epic (#2864) et le seuil « même image » de l'outil, recopiés ici pour
# les attendus : ils se changent dans les deux fichiers, du même commit.
PALIERS = ((1, 3, "1 à 3"), (4, 4, "4"), (5, 5, "5"), (6, 6, "6"), (7, 7, "7"),
           (8, 99, "8 et plus"))
SEUIL_MEME = 8
SIGNATURE = b"\x89PNG\r\n\x1a\n"
DELAI = 120
POIDS_MAX = 2 * 1024 * 1024

BILAN = re.compile(r"MANIFESTE : (\S+) — (\d+) lignes?, (\d+) fautes?, (\d+) à compléter\n")
MEME = "(distance 0 sur 64, au plus %d)" % SEUIL_MEME
BILAN_TRI = "(seuil « même image » : %d sur 64)" % SEUIL_MEME


def run_outil(*args, **kwargs):
    # L'outil se résout À L'APPEL : `--outil F` le remplace après le chargement du module.
    outil = kwargs.pop("outil", None) or globals().get("OUTIL")
    delai = kwargs.pop("delai", DELAI)
    if kwargs:
        raise TypeError("arguments inattendus : %r" % kwargs)
    cmd = [sys.executable, "-I", "-X", "utf8", outil] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=delai)


# --------------------------------------------------------------------------------------
# Fabriquer des images
# --------------------------------------------------------------------------------------

def png_rgba(largeur, hauteur, pixels, niveau=6):
    """Un PNG 8 bits RGBA non entrelacé (filtre 0) : pixels = largeur * hauteur * 4 octets.
    `niveau` est le niveau de compression zlib (0 : le fichier pèse son poids brut)."""
    brut = bytearray()
    pas = largeur * 4
    for y in range(hauteur):
        brut.append(0)
        brut.extend(pixels[y * pas:(y + 1) * pas])

    def bloc(marque, corps):
        return (struct.pack(">I", len(corps)) + marque + corps
                + struct.pack(">I", zlib.crc32(marque + corps) & 0xFFFFFFFF))

    entete = struct.pack(">IIBBBBB", largeur, hauteur, 8, 6, 0, 0, 0)
    return (SIGNATURE + bloc(b"IHDR", entete)
            + bloc(b"IDAT", zlib.compress(bytes(brut), niveau)) + bloc(b"IEND", b""))


def _bloc_png(marque, corps):
    return (struct.pack(">I", len(corps)) + marque + corps
            + struct.pack(">I", zlib.crc32(marque + corps) & 0xFFFFFFFF))


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def png_avec_filtres(largeur, hauteur, pixels, filtres, niveau=6):
    """Un PNG 8 bits RGBA non entrelacé dont chaque rangée porte le filtre imposé (0 à 4 :
    aucun, Sub, Up, Average, Paeth), `filtres` se répétant d'une rangée à l'autre."""
    pas = largeur * 4
    brut = bytearray()
    precedent = bytes(pas)
    for y in range(hauteur):
        rang = pixels[y * pas:(y + 1) * pas]
        filtre = filtres[y % len(filtres)]
        brut.append(filtre)
        if filtre == 0:
            brut.extend(rang)
        elif filtre == 1:
            brut.extend((rang[i] - (rang[i - 4] if i >= 4 else 0)) & 255 for i in range(pas))
        elif filtre == 2:
            brut.extend((rang[i] - precedent[i]) & 255 for i in range(pas))
        elif filtre == 3:
            brut.extend((rang[i] - (((rang[i - 4] if i >= 4 else 0) + precedent[i]) >> 1)) & 255
                        for i in range(pas))
        elif filtre == 4:
            brut.extend((rang[i] - _paeth(rang[i - 4] if i >= 4 else 0, precedent[i],
                                          precedent[i - 4] if i >= 4 else 0)) & 255
                        for i in range(pas))
        else:
            raise ValueError("filtre inconnu : %r" % (filtre,))
        precedent = rang
    entete = struct.pack(">IIBBBBB", largeur, hauteur, 8, 6, 0, 0, 0)
    return (SIGNATURE + _bloc_png(b"IHDR", entete)
            + _bloc_png(b"IDAT", zlib.compress(bytes(brut), niveau)) + _bloc_png(b"IEND", b""))


def png_palette(largeur, hauteur, indices, palette, alphas, niveau=6):
    """Un PNG 8 bits à palette (type 3) : `indices` = un octet par pixel, `palette` =
    [(r, g, b)] et `alphas` = un octet par entrée, écrits dans le bloc tRNS."""
    brut = bytearray()
    for y in range(hauteur):
        brut.append(0)
        brut.extend(indices[y * largeur:(y + 1) * largeur])
    entete = struct.pack(">IIBBBBB", largeur, hauteur, 8, 3, 0, 0, 0)
    return (SIGNATURE + _bloc_png(b"IHDR", entete)
            + _bloc_png(b"PLTE", bytes(v for rgb in palette for v in rgb))
            + _bloc_png(b"tRNS", bytes(alphas))
            + _bloc_png(b"IDAT", zlib.compress(bytes(brut), niveau)) + _bloc_png(b"IEND", b""))


class Toile(object):
    """Une image qu'on dessine."""

    def __init__(self, largeur, hauteur, fond=(0, 0, 0, 0)):
        self.largeur = largeur
        self.hauteur = hauteur
        self.pixels = bytearray(bytes(fond) * (largeur * hauteur))

    def point(self, x, y, couleur):
        if 0 <= x < self.largeur and 0 <= y < self.hauteur:
            i = (y * self.largeur + x) * 4
            self.pixels[i:i + 4] = bytes(couleur)

    def rectangle(self, x0, y0, x1, y1, couleur):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.point(x, y, couleur)

    def disque(self, cx, cy, r, couleur):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.point(x, y, couleur)

    def part_transparente(self):
        """La part de pixels tout à fait transparents : le recomptage de la plaque."""
        alphas = self.pixels[3::4]
        return alphas.count(0) / (self.largeur * self.hauteur)

    def png(self, niveau=6):
        return png_rgba(self.largeur, self.hauteur, bytes(self.pixels), niveau)


ENCRE = (0x81, 0x1D, 0xA3, 255)  # teinte 284,8 degrés
NOIR = (0, 0, 0, 255)
PRESQUE = (0x89, 0x23, 0xA7, 255)  # l'encre à onze unités RGB et 1,6 degré : un bruit d'encodage
HALO = (0xC5, 0x64, 0xE6, 255)  # même teinte que l'encre (0,007 degré), 119 unités RGB plus clair
TEINTE_PROCHE = (0x66, 0x1D, 0xAB, 255)  # 13,9 degrés de l'encre : la même encre
TEINTE_ECARTEE = (0x61, 0x1D, 0xAB, 255)  # 16,0 degrés de l'encre : une autre encre
DEMI = (0, 0, 0, 128)  # un pixel couvert à moitié : la moitié de l'encre seulement
VIDE = (0, 0, 0, 0)


def toile_saine(largeur=800, hauteur=800):
    """Un dessin qui ne ressemble pas à une ligne de texte : un disque plein."""
    toile = Toile(largeur, hauteur)
    toile.disque(largeur // 2, hauteur // 2, min(largeur, hauteur) // 3, ENCRE)
    return toile


def plaque_saine(largeur=800, hauteur=800):
    """Une plaque qui passe les règles : fond transparent, une teinte, pas de texte."""
    return toile_saine(largeur, hauteur).png()


def cadre(toile, x0, y0, x1, y1, mur=6):
    """Un signe troué : un rectangle d'encre au milieu duquel le fond est démasqué."""
    toile.rectangle(x0, y0, x1, y1, ENCRE)
    toile.rectangle(x0 + mur, y0 + mur, x1 - mur, y1 - mur, VIDE)


def plaque_texte(largeur=800, hauteur=800):
    """Une plaque qui porte une ligne de texte : huit signes troués, de même hauteur, étroits
    et larges deux fois plus larges, à 12 px l'un de l'autre, sur une même base."""
    toile = Toile(largeur, hauteur)
    x = 100
    for i in range(8):
        cadre(toile, x, 300, x + (24 if i % 2 == 0 else 45), 330)
        x += (24 if i % 2 == 0 else 45) + 12
    return toile.png()


def plaque_deux_teintes(largeur=800, hauteur=800):
    """La plaque saine, plus un carré noir de 100 px de côté au milieu du disque : une seconde
    encre qui se voit."""
    toile = toile_saine(largeur, hauteur)
    toile.rectangle(largeur // 2 - 50, hauteur // 2 - 50, largeur // 2 + 50, hauteur // 2 + 50,
                    NOIR)
    return toile.png()


def plaque_bruit(largeur=800, hauteur=800):
    """La plaque saine, plus UN pixel noir dans le disque : un bruit, pas une seconde encre."""
    toile = toile_saine(largeur, hauteur)
    toile.point(largeur // 2 + 5, hauteur // 2 + 5, NOIR)
    return toile.png()


def plaque_hachures(largeur=800, hauteur=800):
    """Une rangée de traits sans trou, étroits et larges, posée sur le coin bas gauche de
    l'image : le fond extérieur n'est pas un trou, et ce n'est pas une ligne de texte."""
    toile = Toile(largeur, hauteur)
    x = 0
    for i in range(12):
        toile.rectangle(x, hauteur - 30, x + (6 if i % 2 == 0 else 20), hauteur, ENCRE)
        x += (6 if i % 2 == 0 else 20) + 12
    return toile.png()


def plaque_uniformes(largeur=800, hauteur=800):
    """Huit signes troués, tous de même largeur, à 12 px l'un de l'autre, sur une même base :
    sans variation de largeur, ce n'est pas une ligne de texte."""
    toile = Toile(largeur, hauteur)
    x = 100
    for i in range(8):
        cadre(toile, x, 300, x + 30, 330)
        x += 42
    return toile.png()


def plaque_opaque(largeur=800, hauteur=800):
    """Le même dessin sur papier blanc opaque : plus de fond transparent."""
    toile = Toile(largeur, hauteur, fond=(255, 255, 255, 255))
    toile.disque(largeur // 2, hauteur // 2, min(largeur, hauteur) // 3, ENCRE)
    return toile.png()


def plaque_lourde():
    """Une plaque d'une seule teinte dont le fichier pèse plus de 2 MiB (900 x 900 x 4
    octets, sans compression)."""
    return Toile(900, 900, fond=ENCRE).png(niveau=0)


def plaque_bandes(largeurs, retouche=None):
    """Des barres verticales d'encre, une par colonne de l'empreinte (9 colonnes, 8 rangées) :
    la largeur de la barre c fait le bit c de l'empreinte (la colonne c plus posée que la c+1),
    et le même dans les 8 rangées. `retouche` = (colonne, largeur dans la seule rangée haute) :
    change le bit de cette colonne dans la première rangée de l'empreinte, et là seulement."""
    toile = Toile(800, 800)
    bornes = [c * 800 // 9 for c in range(10)]
    for c, w in enumerate(largeurs):
        toile.rectangle(bornes[c], 0, bornes[c] + w, 800, ENCRE)
    if retouche:
        c, w = retouche
        toile.rectangle(bornes[c] + largeurs[c], 0, bornes[c] + w, 100, ENCRE)
    return toile.png()


def plaque_bandeau(couleur, largeur=800, hauteur=800):
    """La plaque saine, plus un bandeau de cette couleur posé en travers du disque."""
    toile = toile_saine(largeur, hauteur)
    toile.rectangle(250, 380, 550, 420, couleur)
    return toile.png()


def plaque_part_hors_teinte(largeur_noir, hauteur_noir):
    """De l'encre pleine (400 x 400 px) plus un carré noir de largeur_noir x hauteur_noir px :
    la part de l'encre posée hors teinte se calcule (le carré / 160 000 + le carré)."""
    toile = Toile(800, 800)
    toile.rectangle(100, 100, 500, 500, ENCRE)
    toile.rectangle(600, 600, 600 + largeur_noir, 600 + hauteur_noir, NOIR)
    return toile.png()


def plaque_palette():
    """Le disque sain, encodé en PNG à palette (type 3) : l'indice 0 est l'encre opaque,
    l'indice 1 le fond transparent (tRNS)."""
    pixels = toile_saine().pixels
    indices = bytes(0 if pixels[i * 4 + 3] == 255 else 1 for i in range(800 * 800))
    return png_palette(800, 800, indices, [ENCRE[:3], (0, 0, 0)], [255, 0])


def plaque_filtree(filtres):
    """Le disque sain, dont chaque rangée porte le filtre PNG imposé (0 à 4)."""
    return png_avec_filtres(800, 800, bytes(toile_saine().pixels), filtres)


def entete_reel(chemin_relatif):
    """L'en-tête du CSV du dépôt, lu tel quel : BOM compris."""
    with open(os.path.join(RACINE, chemin_relatif), "rb") as f:
        brut = f.read()
    bom = brut.startswith(b"\xef\xbb\xbf")
    texte = brut.decode("utf-8-sig")
    fin = texte.index("\r\n")
    return bom, texte[:fin].split(",")


def rangee(entetes, valeurs):
    """Une rangée CSV à la largeur de l'en-tête : les valeurs placées, le reste vide."""
    cellules = []
    for nom in entetes:
        valeur = valeurs.get(nom, "")
        if any(c in valeur for c in ',"\r\n'):
            cellules.append('"%s"' % valeur.replace('"', '""'))
        else:
            cellules.append(valeur)
    return ",".join(cellules)


# --------------------------------------------------------------------------------------
# Le dépôt jetable
# --------------------------------------------------------------------------------------

COLONNES_MANIFESTE = ["fichier", "clé", "origine", "modèle ou œuvre", "licence", "consigne",
                      "date", "choix"]

# Les fiches de la fixture : (PK, chemin, carte, nom, exemple). Deux ont leur image (1,
# 4.1) quand le scénario l'écrit ; 4.1.2 est une carte du deck SANS illustration, et dit la
# valeur brute « 2 ». La colonne « carte » vaut 1, 2 ou vide dans le CSV réel (mesuré le
# 02/01/2027 : 86 « 1 », 89 « 2 », 1 233 vides).
FICHES = [
    ("0", "0", "", "Racine", "exemple racine"),
    ("1", "1", "1", "Un", "exemple un"),
    ("41", "4.1", "2", "Quatre un", "exemple quatre un"),
    ("411", "4.1.1", "", "Quatre un un", "exemple quatre un un"),
    ("4111", "4.1.1.1", "", "Quatre un un un", "exemple quatre un un un"),
    ("41111", "4.1.1.1.1", "", "Quatre un un un un", "exemple quatre un un un un"),
    ("411111", "4.1.1.1.1.1", "", "Quatre un un un un un", "exemple quatre un un un un un"),
    ("412", "4.1.2", "2", "Quatre un deux", "exemple quatre un deux"),
]

# Les fiches de la fixture sans leur image quand `1.png` et `4.1.png` sont écrites.
SANS_IMAGE = ["4.1.1", "4.1.1.1", "4.1.1.1.1", "4.1.1.1.1.1", "4.1.2"]


class Fixture(object):
    """Un dépôt jetable : l'en-tête RÉEL du CSV des sophismes, huit fiches, des images."""

    def __init__(self, dossier, outil=None):
        self.dossier = dossier
        self.outil = outil if outil is not None else OUTIL
        self.repo = os.path.join(dossier, "repo")
        self.images = os.path.join(self.repo, *DOSSIER_IMAGES.split("/"))
        self.propositions = os.path.join(dossier, "propositions")
        self.references = os.path.join(dossier, "references")
        for chemin in (self.images, self.propositions, self.references):
            os.makedirs(chemin)
        self.manifeste = os.path.join(self.repo, MANIFESTE)
        self.bom, self.entete = entete_reel(CSV_FICHES)
        self.ecrire_csv([
            {"PK": pk, "path": chemin, "carte": carte, "text_fr": nom, "nom_vulgarisé": "",
             "example_fr": exemple} for pk, chemin, carte, nom, exemple in FICHES])

    def ecrire_csv(self, rangees):
        chemin = os.path.join(self.repo, *CSV_FICHES.split("/"))
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "wb") as f:
            if self.bom:
                f.write(b"\xef\xbb\xbf")
            f.write((",".join(self.entete) + "\r\n").encode("utf-8"))
            for r in rangees:
                f.write((rangee(self.entete, r) + "\r\n").encode("utf-8"))

    def ecrire_image(self, nom, octets, dossier=None):
        chemin = os.path.join(dossier or self.images, nom)
        with open(chemin, "wb") as f:
            f.write(octets)

    def ecrire_les_deux_images(self):
        """`1.png` et `4.1.png`, de contenu différent (pas une paire identique)."""
        self.ecrire_image("1.png", plaque_saine())
        self.ecrire_image("4.1.png", plaque_saine(801, 800))

    def ecrire_manifeste(self, lignes, en_tete=None):
        sortie = io.StringIO()
        redacteur = csv.writer(sortie, lineterminator="\r\n")
        redacteur.writerow(en_tete if en_tete is not None else COLONNES_MANIFESTE)
        for ligne in lignes:
            redacteur.writerow(ligne)
        with open(self.manifeste, "wb") as f:
            f.write(b"\xef\xbb\xbf" + sortie.getvalue().encode("utf-8"))

    def lire_manifeste(self):
        with open(self.manifeste, "rb") as f:
            return f.read()

    def lancer(self, *args, **kwargs):
        kwargs["outil"] = self.outil
        return run_outil("--depot", self.repo, *args, **kwargs)

    def verifier(self, *autres):
        return self.lancer("manifeste", "--verifier", "--manifeste", self.manifeste, *autres)

    def trier(self, *args):
        """Le tri SANS références (chaque scénario dit les siennes)."""
        return self.lancer("tri", self.propositions, "--pas-de-references", *args)


@contextlib.contextmanager
def dans_un_dossier(outil=None):
    dossier = tempfile.mkdtemp(prefix="2864-216-")
    try:
        yield Fixture(dossier, outil=outil)
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


def ligne_manifeste(nom, cle, origine="paquet imprimé", champs=None):
    """Une ligne de manifeste pour une image du dossier des illustrations de la fixture."""
    valeurs = {"modèle ou œuvre": "", "licence": "", "consigne": "", "date": "",
               "choix": "retenu"}
    valeurs.update(champs or {})
    return ["%s/%s" % (DOSSIER_IMAGES, nom), cle, origine, valeurs["modèle ou œuvre"],
            valeurs["licence"], valeurs["consigne"], valeurs["date"], valeurs["choix"]]


COMPLETE = {"modèle ou œuvre": "l'œuvre", "licence": "la licence", "consigne": "la scène",
            "date": "2027-01-02"}


# --------------------------------------------------------------------------------------
# Les témoins : une entrée, un comportement attendu
# --------------------------------------------------------------------------------------

SCENARIOS = {}


def scenario(nom):
    def enregistrer(fonction):
        SCENARIOS[nom] = fonction
        return fonction
    return enregistrer


def attendu(resultat, code, contient=(), absent=(), conditions=()):
    """Ce qu'un témoin attend : le code, des motifs dans la sortie ou hors d'elle, et des
    conditions (une chaîne quand elles échouent, rien sinon) sur les fichiers écrits."""
    return {"code": code, "resultat": resultat, "contient": list(contient),
            "absent": list(absent), "conditions": [c for c in conditions if c]}


def _lignes_csv(brut):
    return list(csv.reader(io.StringIO(brut.decode("utf-8-sig"), newline="")))


# ---- la liste -----------------------------------------------------------------------


@scenario("liste")
def _liste(fixture):
    """La liste : la racine hors liste, le tableau des niveaux 1 à 6, les fiches une à une."""
    fixture.ecrire_les_deux_images()
    return attendu(fixture.lancer("liste"), 0, [
        "FICHES : 8 · AVEC LEUR IMAGE : 2 · SANS IMAGE : 6 · À ILLUSTRER : 5\n",
        "LA RACINE « 0 » EST HORS LISTE", "IMAGES SANS FICHE : 0\n",
        "\n1 à 3 | 2 | 4\n", "\n4 | 1 | 1\n", "\n5 | 1 | 1\n", "\n6 | 1 | 1\n",
        "\n7 | 0 | 0\n", "\n8 et plus | 0 | 0\n",
        "\n4.1.1\t411\tnon\tQuatre un un\t\n4.1.1.1\t4111\tnon\tQuatre un un un\t\n",
        "\n4.1.1.1.1.1\t411111\tnon\tQuatre un un un un un\t\n4.1.2\t412\t2\tQuatre un deux\t\n"],
        ["Racine\t", "\n4.1\t41\t", "\n1\t1\t1\t", "IMAGES IDENTIQUES"])


@scenario("liste_identiques")
def _liste_identiques(fixture):
    """Deux images identiques octet pour octet sont nommées, une seule fois."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_image("4.1.png", plaque_saine())
    return attendu(fixture.lancer("liste"), 0, [
        "IMAGES IDENTIQUES OCTET POUR OCTET : 1 paire — 1.png = 4.1.png\n"], ["2 paires"])


@scenario("liste_identiques_meme_taille")
def _liste_identiques_meme_taille(fixture):
    """Deux images de MÊME TAILLE en octets (zlib sans compression) dont un pixel diffère :
    elles ne sont pas identiques, la paire n'est pas nommée."""
    toile = toile_saine()
    autre = toile_saine()
    autre.point(1, 1, ENCRE)  # un pixel d'encre hors du disque : les octets ne sont plus les mêmes
    a, b = toile.png(niveau=0), autre.png(niveau=0)
    if len(a) != len(b):
        return attendu(fixture.lancer("liste"), 0, ["TAILLES DIFFERENTES : %d et %d"
                                                     % (len(a), len(b))])
    fixture.ecrire_image("1.png", a)
    fixture.ecrire_image("4.1.png", b)
    return attendu(fixture.lancer("liste"), 0, ["IMAGES SANS FICHE : 0\n"],
                   ["IMAGES IDENTIQUES"])


@scenario("liste_sans_fiche")
def _liste_sans_fiche(fixture):
    """Une image sans fiche est nommée."""
    fixture.ecrire_image("7.7.png", plaque_saine())
    return attendu(fixture.lancer("liste"), 0, ["IMAGES SANS FICHE : 1 — 7.7.png\n"])


@scenario("liste_lot")
def _liste_lot(fixture):
    """Un lot : des fiches voisines dans l'arbre, borné à la taille, la reprise dite."""
    fixture.ecrire_les_deux_images()
    return attendu(fixture.lancer("liste", "--lot", "4.1", "--taille", "2"), 0, [
        "LOT SOUS « 4.1 » : 2 fiches, de 4.1.1 à 4.1.1.1 — 3 restent, reprendre avec "
        "--apres 4.1.1.1\n",
        "\n4.1.1\t411\tnon\tQuatre un un\texemple quatre un un\n",
        "\n4.1.1.1\t4111\tnon\tQuatre un un un\texemple quatre un un un\n"],
        ["\n4.1.1.1.1\t", "\n4.1.2\t"])


@scenario("liste_apres")
def _liste_apres(fixture):
    """La reprise après la dernière fiche sortie : une carte du deck dit sa valeur."""
    fixture.ecrire_les_deux_images()
    return attendu(fixture.lancer("liste", "--lot", "4.1", "--taille", "2", "--apres",
                                  "4.1.1.1.1.1"), 0, [
        "LOT SOUS « 4.1 » : 1 fiche, de 4.1.2 à 4.1.2\n",
        "\n4.1.2\t412\t2\tQuatre un deux\texemple quatre un deux\n"],
        ["\n4.1.1\t", "restent"])


@scenario("liste_lot_racine")
def _liste_lot_racine(fixture):
    """Le lot commence par la fiche qui lui donne son nom, et tient tout entier : la racine
    du lot fait partie de ses voisines."""
    fixture.ecrire_les_deux_images()
    return attendu(fixture.lancer("liste", "--lot", "4.1.1"), 0, [
        "LOT SOUS « 4.1.1 » : 4 fiches, de 4.1.1 à 4.1.1.1.1.1\nchemin\tclé\tcarte\tnom\t"
        "exemple\n4.1.1\t411\tnon\tQuatre un un\texemple quatre un un\n"], ["restent"])


@scenario("liste_apres_sans_lot")
def _liste_apres_sans_lot(fixture):
    """`--apres` sans `--lot` est refusé : il ne veut rien dire."""
    return attendu(fixture.lancer("liste", "--apres", "4.1.1"), 1,
                   ["« --apres » ne se dit que avec « --lot »"])


@scenario("liste_lot_inconnu")
def _liste_lot_inconnu(fixture):
    """Un lot sous un chemin qui n'est pas dans le CSV est refusé."""
    return attendu(fixture.lancer("liste", "--lot", "9.9"), 1,
                   ["« 9.9 » n'est pas un chemin de fiche dans le CSV"])


@scenario("liste_csv")
def _liste_csv(fixture):
    """La liste en CSV : une rangée par fiche à illustrer, la colonne « carte » brute."""
    fixture.ecrire_les_deux_images()
    sortie = os.path.join(fixture.dossier, "liste.csv")
    resultat = fixture.lancer("liste", "--format", "csv", "--out", sortie)
    condition = None
    if resultat.returncode == 0 and os.path.isfile(sortie):
        with open(sortie, "rb") as f:
            brut = f.read()
        lignes = _lignes_csv(brut)
        if not brut.startswith(b"\xef\xbb\xbf"):
            condition = "le CSV de la liste n'a pas de BOM"
        elif lignes[0][:4] != ["chemin", "clé", "profondeur", "carte"]:
            condition = "en-tête : %r" % lignes[0]
        elif [l[0] for l in lignes[1:]] != SANS_IMAGE:
            condition = "rangées %r" % [l[0] for l in lignes[1:]]
        elif [l[3] for l in lignes[1:]] != ["", "", "", "", "2"] or lignes[1][1] != "411":
            condition = "colonne « carte » ou clé : %r" % [l[1:4] for l in lignes[1:]]
        elif lignes[5][6] != "exemple quatre un deux" or brut.count(b"\r\n") != 6:
            condition = "exemple ou fins de ligne : %r" % lignes[5]
    else:
        condition = "pas de fichier de liste (code %d)" % resultat.returncode
    return attendu(resultat, 0, [], [], [condition])


def recompte():
    """Le RECOMPTAGE INDÉPENDANT de la liste du dépôt réel : le CSV et le dossier des
    illustrations relus ici, par un autre chemin que celui de l'outil (aucune de ses
    fonctions n'est importée)."""
    with open(os.path.join(RACINE, *CSV_FICHES.split("/")), "rb") as f:
        brut = f.read()
    rangées = [r for r in csv.DictReader(io.StringIO(brut.decode("utf-8-sig"), newline=""))
               if r.get("path")]
    dossier = os.path.join(RACINE, *DOSSIER_IMAGES.split("/"))
    fichiers = sorted(n for n in os.listdir(dossier) if n.lower().endswith(".png"))
    tiges = set(n[:-4] for n in fichiers)
    chemins = set(r["path"] for r in rangées)
    hors_racine = [r for r in rangées if r["path"] != "0"]
    avec = [r["path"] for r in hors_racine if r["path"] in tiges]
    sans = [r["path"] for r in hors_racine if r["path"] not in tiges]
    par_somme = {}
    for nom in fichiers:
        with open(os.path.join(dossier, nom), "rb") as f:
            par_somme.setdefault(hashlib.sha256(f.read()).hexdigest(), set()).add(nom)
    paires = set(frozenset((a, b)) for noms in par_somme.values() for a in noms for b in noms
                 if a < b)
    table = {}
    for r in hors_racine:
        niveau = r["path"].count(".") + 1
        palier = [nom for bas, haut, nom in PALIERS if bas <= niveau <= haut][-1]
        sur, sans_image = table.get(palier, (0, 0))
        table[palier] = (sur + 1, sans_image + (0 if r["path"] in tiges else 1))
    return {"fiches": len(rangées), "avec": len(avec), "sans": sans,
            "orphelines": set(n for n in fichiers if n[:-4] not in chemins),
            "paires": paires, "table": table, "images": len(fichiers)}


@scenario("forme_reelle")
def _forme_reelle(fixture):
    """La liste sur le dépôt réel, ligne par ligne contre le recomptage indépendant."""
    recompté = recompte()
    sans = len(recompté["sans"])
    resultat = run_outil("--depot", RACINE, "liste", outil=fixture.outil)
    contient = ["FICHES : %d · AVEC LEUR IMAGE : %d · SANS IMAGE : %d · À ILLUSTRER : %d\n"
                % (recompté["fiches"], recompté["avec"], sans + 1, sans)]
    for _, _, nom in PALIERS:
        sur, sans_image = recompté["table"].get(nom, (0, 0))
        contient.append("\n%s | %d | %d\n" % (nom, sans_image, sur))
    conditions = []
    lignes = resultat.stdout.split("\n")
    try:
        sans_fiche = [l for l in lignes if l.startswith("IMAGES SANS FICHE : ")][0]
        lues = set(sans_fiche.split(" — ", 1)[1].split(", ")) if " — " in sans_fiche else set()
        nombre = int(sans_fiche.split(" : ")[1].split(" ")[0])
        if lues != recompté["orphelines"] or nombre != len(lues):
            conditions.append("images sans fiche : l'outil dit %d %r, le recomptage %d %r"
                              % (nombre, sorted(lues), len(recompté["orphelines"]),
                                 sorted(recompté["orphelines"])))
        identiques = [l for l in lignes
                      if l.startswith("IMAGES IDENTIQUES OCTET POUR OCTET : ")]
        if recompté["paires"]:
            lues = set(frozenset(p.split(" = "))
                       for p in identiques[0].split(" — ", 1)[1].split(" ; "))
        else:
            lues = set()
        if lues != recompté["paires"] or len(identiques) != (1 if recompté["paires"] else 0):
            conditions.append("images identiques : l'outil dit %d paire(s), le recomptage %d"
                              % (len(lues), len(recompté["paires"])))
        tsv = [l for l in lignes[lignes.index("chemin\tclé\tcarte\tnom\texemple") + 1:] if l]
        if [l.split("\t")[0] for l in tsv] != recompté["sans"]:
            conditions.append("la liste TSV n'est pas celle du recomptage (%d contre %d)"
                              % (len(tsv), sans))
    except (IndexError, ValueError) as exc:
        conditions.append("sortie inattendue : %s" % exc)
    return attendu(resultat, 0, contient, [], conditions)


# ---- le manifeste -------------------------------------------------------------------


@scenario("manifeste_sain")
def _manifeste_sain(fixture):
    """Un manifeste cohérent et complet : aucune faute, rien à compléter."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", champs=COMPLETE)])
    return attendu(fixture.verifier(), 0,
                   ["MANIFESTE : manifeste.csv — 1 ligne, 0 fautes, 0 à compléter\n"], ["COMPLÉTER"])


@scenario("manifeste_modele")
def _manifeste_modele(fixture):
    """Une image de modèle dit lequel, la licence, la consigne, la date et le choix."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="modèle", champs=dict(
        COMPLETE, **{"modèle ou œuvre": "un modèle", "licence": "Apache-2.0"}))])
    return attendu(fixture.verifier(), 0, ["1 ligne, 0 fautes, 0 à compléter"], ["FAUTE"])


@scenario("manifeste_en_tete")
def _manifeste_en_tete(fixture):
    """Un en-tête faux est nommé."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1")], en_tete=[
        "fichier", "cle", "origine", "oeuvre", "licence", "consigne", "date", "choix"])
    return attendu(fixture.verifier(), 1, ["FAUTE en-tête "])


@scenario("manifeste_fichier_manquant")
def _manifeste_fichier_manquant(fixture):
    """Une ligne qui cite une image partie du dossier est fautive."""
    fixture.ecrire_manifeste([ligne_manifeste("9.9.png", "99")])
    return attendu(fixture.verifier(), 1, [
        "FAUTE ligne 2 (9.9.png) : l'image n'est plus dans le dossier "
        "Cards/Fallacies/Assets/Fallacy-front\n"])


@scenario("manifeste_image_sans_ligne")
def _manifeste_image_sans_ligne(fixture):
    """Une image du dossier sans ligne au manifeste est fautive."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([])
    return attendu(fixture.verifier(), 1, [
        "FAUTE Cards/Fallacies/Assets/Fallacy-front/1.png : image du dossier sans ligne au "
        "manifeste\n"])


@scenario("manifeste_origine")
def _manifeste_origine(fixture):
    """Une origine hors vocabulaire est fautive, et le vocabulaire est nommé."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="peinture")])
    return attendu(fixture.verifier(), 1, [
        "l'origine « peinture » n'est pas du vocabulaire (modèle, gravure, paquet imprimé, "
        "inconnue)\n"])


@scenario("manifeste_sans_origine")
def _manifeste_sans_origine(fixture):
    """Une image dont l'origine n'est pas écrite est fautive : rien ne passe pour inconnu."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="")])
    return attendu(fixture.verifier(), 1, ["l'origine n'est pas renseignée\n"])


@scenario("manifeste_champ_obligatoire")
def _manifeste_champ_obligatoire(fixture):
    """Une gravure sans œuvre ni licence est fautive, et les champs vides sont nommés."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="gravure", champs={
        "consigne": "la scène", "date": "2027-01-02"})])
    return attendu(fixture.verifier(), 1, [
        "« modèle ou œuvre », « licence » vide(s) pour une origine « gravure »\n"])


@scenario("manifeste_choix")
def _manifeste_choix(fixture):
    """Un choix qui n'est pas « retenu » est fautif : l'écartée reste hors du dépôt."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", champs={"choix": "écarté"})])
    return attendu(fixture.verifier(), 1, [
        "le choix « écarté » n'est pas « retenu » : une proposition écartée reste hors du "
        "dépôt\n"])


@scenario("manifeste_date_future")
def _manifeste_date_future(fixture):
    """Une date dans le futur est fautive."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", champs={"date": "2207-01-02"})])
    return attendu(fixture.verifier(), 1, ["la date « 2207-01-02 » est dans le futur\n"])


@scenario("manifeste_date_impossible")
def _manifeste_date_impossible(fixture):
    """Une date illisible est fautive."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", champs={"date": "2 janvier"})])
    return attendu(fixture.verifier(), 1,
                   ["la date « 2 janvier » n'est pas une date ISO (AAAA-MM-JJ)\n"])


@scenario("manifeste_doublon")
def _manifeste_doublon(fixture):
    """Deux lignes pour la même image sont fautives."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1"), ligne_manifeste("1.png", "1")])
    return attendu(fixture.verifier(), 1, ["deux lignes pour la même image\n", "1 ligne, 1 faute"])


@scenario("manifeste_cle")
def _manifeste_cle(fixture):
    """Une clé qui n'est pas celle de la fiche est fautive."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "99")])
    return attendu(fixture.verifier(), 1, ["la clé est « 99 » au lieu de « 1 »\n"])


@scenario("manifeste_chemin_faux")
def _manifeste_chemin_faux(fixture):
    """Un fichier écrit sous un autre dossier que celui des illustrations est fautif."""
    fixture.ecrire_image("1.png", plaque_saine())
    ligne = ligne_manifeste("1.png", "1")
    ligne[0] = "Cards/Fallacies/Assets/Fallacy-back/1.png"
    fixture.ecrire_manifeste([ligne])
    return attendu(fixture.verifier(), 1, [
        "le fichier est écrit « Cards/Fallacies/Assets/Fallacy-back/1.png » au lieu de "
        "« Cards/Fallacies/Assets/Fallacy-front/1.png »\n"])


@scenario("manifeste_a_completer")
def _manifeste_a_completer(fixture):
    """Une origine « inconnue » n'est pas une faute : elle est comptée à compléter, une fois."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="inconnue")])
    return attendu(fixture.verifier(), 0, [
        "À COMPLÉTER ligne 2 (1.png) : « modèle ou œuvre », « licence », « consigne », "
        "« date » vide(s) — origine « inconnue »\n",
        "MANIFESTE : manifeste.csv — 1 ligne, 0 fautes, 1 à compléter\n"], ["FAUTE"])


@scenario("manifeste_orpheline")
def _manifeste_orpheline(fixture):
    """Une image sans fiche : une seule ligne à compléter, et fautive sous --strict."""
    fixture.ecrire_image("7.7.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("7.7.png", "", champs={"choix": ""})])
    normal = fixture.verifier()
    strict = fixture.verifier("--strict")
    ligne = ("ligne 2 (7.7.png) : image sans fiche (A01-32 doit la rattacher) ; "
             "« modèle ou œuvre », « licence », « consigne », « date », « choix » vide(s)\n")
    condition = None
    if "FAUTE " + ligne not in strict.stdout or strict.returncode != 1:
        condition = "sous --strict (code %d) : %r" % (strict.returncode, strict.stdout)
    return attendu(normal, 0, ["À COMPLÉTER " + ligne,
                               "MANIFESTE : manifeste.csv — 1 ligne, 0 fautes, 1 à compléter\n"],
                   [], [condition])


@scenario("manifeste_paquet")
def _manifeste_paquet(fixture):
    """Des lignes du paquet imprimé incomplètes : comptées dans UN résumé, champ par champ."""
    fixture.ecrire_les_deux_images()
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1"),
                              ligne_manifeste("4.1.png", "41", champs={"choix": ""})])
    return attendu(fixture.verifier(), 0, [
        "À COMPLÉTER paquet imprimé, 2 lignes : 2 sans modèle ou œuvre, 2 sans licence, "
        "2 sans consigne, 2 sans date, 1 sans choix\n",
        "MANIFESTE : manifeste.csv — 2 lignes, 0 fautes, 1 à compléter\n"], ["FAUTE"])


@scenario("manifeste_strict")
def _manifeste_strict(fixture):
    """Sous --strict, ce qui reste à compléter devient fautif."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", origine="inconnue")])
    normal = fixture.verifier()
    strict = fixture.verifier("--strict")
    condition = None if normal.returncode == 0 else (
        "sans --strict, le manifeste est fautif (code %d)" % normal.returncode)
    return attendu(strict, 1, [
        "FAUTE ligne 2 (1.png) : « modèle ou œuvre », « licence », « consigne », "
        "« date » vide(s) — origine « inconnue »\n",
        "MANIFESTE : manifeste.csv — 1 ligne, 1 faute, 0 à compléter\n"], [], [condition])


@scenario("manifeste_ecrire")
def _manifeste_ecrire(fixture):
    """`--ecrire` garde les champs écrits, ajoute une ligne vide par image nouvelle, et
    écrit le BOM et des fins de ligne CRLF."""
    fixture.ecrire_les_deux_images()
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1", champs={
        "licence": "domaine public", "consigne": "deux virgules, un point ; \"gui\""})])
    resultat = fixture.lancer("manifeste", "--ecrire", "--manifeste", fixture.manifeste)
    brut = fixture.lire_manifeste()
    lignes = _lignes_csv(brut)
    condition = None
    if not brut.startswith(b"\xef\xbb\xbf"):
        condition = "le manifeste écrit n'a pas de BOM"
    elif len(lignes) != 3:
        condition = "%d lignes au lieu de 3" % len(lignes)
    elif lignes[1][4] != "domaine public" or lignes[1][5] != "deux virgules, un point ; \"gui\"":
        condition = "les champs écrits ont changé : %r" % lignes[1]
    elif lignes[2] != ["%s/4.1.png" % DOSSIER_IMAGES, "41", "", "", "", "", "", ""]:
        condition = "la ligne nouvelle n'est pas celle attendue : %r" % lignes[2]
    elif brut.count(b"\r\n") != 3 or brut.count(b"\n") != 3:
        condition = "le manifeste n'est pas écrit en CRLF"
    return attendu(resultat, 0, [
        "MANIFESTE ÉCRIT : manifeste.csv — 2 lignes, dont 1 nouvelle vide\n",
        "  à COMPLÉTER : Cards/Fallacies/Assets/Fallacy-front/4.1.png (origine, licence, "
        "consigne, date, choix)\n"], [], [condition])


@scenario("manifeste_ecrire_refuse")
def _manifeste_ecrire_refuse(fixture):
    """`--ecrire` refuse quand une ligne cite une image partie : rien n'est écrit."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([ligne_manifeste("1.png", "1"), ligne_manifeste("9.9.png", "99")])
    avant = fixture.lire_manifeste()
    resultat = fixture.lancer("manifeste", "--ecrire", "--manifeste", fixture.manifeste)
    condition = None if fixture.lire_manifeste() == avant else "le manifeste a été réécrit"
    return attendu(resultat, 1, [
        "ERREUR : le manifeste cite 1 image absente du dossier "
        "(Cards/Fallacies/Assets/Fallacy-front/9.9.png)"], [], [condition])


@scenario("manifeste_ecrire_en_tete")
def _manifeste_ecrire_en_tete(fixture):
    """`--ecrire` ne réécrit pas un fichier qui a un autre en-tête."""
    fixture.ecrire_image("1.png", plaque_saine())
    fixture.ecrire_manifeste([], en_tete=["a", "b"])
    avant = fixture.lire_manifeste()
    resultat = fixture.lancer("manifeste", "--ecrire", "--manifeste", fixture.manifeste)
    condition = None if fixture.lire_manifeste() == avant else "le fichier a été réécrit"
    return attendu(resultat, 1, ["ERREUR : le manifeste a un autre en-tête (['a', 'b'])"],
                   [], [condition])


@scenario("manifeste_reel")
def _manifeste_reel(fixture):
    """Le manifeste COMMITTÉ du dépôt réel : aucune faute ; ce qui reste à compléter est
    compté juste (autant de lignes que le bilan le dit), et devient fautif sous --strict."""
    normal = run_outil("--depot", RACINE, "manifeste", "--verifier", outil=fixture.outil)
    strict = run_outil("--depot", RACINE, "manifeste", "--verifier", "--strict",
                       outil=fixture.outil)
    conditions = []
    bilan = BILAN.search(normal.stdout)
    if not bilan:
        conditions.append("pas de bilan en sortie normale : %r" % normal.stdout[-400:])
    else:
        chemin, lignes, fautes, a_completer = bilan.groups()
        lus = normal.stdout.count("\nÀ COMPLÉTER ") + normal.stdout.startswith("À COMPLÉTER ")
        if chemin != "tools/2864-p24-216-manifeste.csv":
            conditions.append("l'outil lit %s" % chemin)
        if (fautes, normal.returncode) != ("0", 0):
            conditions.append("fautes %s (code %d) : %s"
                              % (fautes, normal.returncode, normal.stdout[:600]))
        if int(lignes) != recompte()["images"]:
            conditions.append("%s lignes au manifeste pour %d images"
                              % (lignes, recompte()["images"]))
        if lus != int(a_completer):
            conditions.append("%d lignes à compléter lues, le bilan en dit %s"
                              % (lus, a_completer))
    bilan_strict = BILAN.search(strict.stdout)
    if not bilan_strict:
        conditions.append("pas de bilan sous --strict : %r" % strict.stdout[-400:])
    elif bilan:
        fautes = bilan_strict.group(3)
        lues = strict.stdout.count("\nFAUTE ") + strict.stdout.startswith("FAUTE ")
        if (fautes, bilan_strict.group(4), strict.returncode) != (bilan.group(4), "0", 1):
            conditions.append("sous --strict : %s fautes, %s à compléter, code %d"
                              % (fautes, bilan_strict.group(4), strict.returncode))
        if lues != int(fautes):
            conditions.append("%d fautes lues sous --strict, le bilan en dit %s" % (lues, fautes))
    return attendu(normal, 0, [], [], conditions)


# ---- le tri -------------------------------------------------------------------------


@scenario("tri_sain")
def _tri_sain(fixture):
    """Une plaque qui répond aux règles est acceptée, avec ses mesures."""
    toile = toile_saine()
    fixture.ecrire_image("proposition.png", toile.png(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 %% hors teinte), "
        "fond transparent %.1f %%\n" % (100 * toile.part_transparente()),
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_texte")
def _tri_texte(fixture):
    """Une plaque qui porte du texte est refusée, avec la preuve : les signes, leur base,
    leurs trous et l'écart de leurs largeurs."""
    fixture.ecrire_image("proposition.png", plaque_texte(), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : texte — 1 ligne de texte ; la première : 8 signes de 15 px "
        "alignés sur la base y=165, de x=50 à x=230, 8 au trou, de 12 à 23 px de large\n",
        "TRI : 1 fichier, 0 acceptés, 1 refusé " + BILAN_TRI + "\n"],
        ["REFUS proposition.png : encre"])


@scenario("tri_teintes")
def _tri_teintes(fixture):
    """Deux encres qui se voient sont refusées : la part hors teinte est mesurée, la couleur
    hors teinte nommée jusqu'au pixel."""
    fixture.ecrire_image("proposition.png", plaque_deux_teintes(), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : encre — 4.5 % de l'encre posée hors de la teinte dominante "
        "#811da3 (au plus 1 % admis, écart toléré 15 degrés de teinte) ; les couleurs hors teinte "
        "les plus posées : #000000 10000 px : l'encre doit être d'une seule teinte\n"],
        ["REFUS proposition.png : texte"])


@scenario("tri_bruit")
def _tri_bruit(fixture):
    """Un pixel d'une autre couleur dans l'encre est un bruit, pas une seconde teinte : la
    plaque est acceptée."""
    fixture.ecrire_image("proposition.png", plaque_bruit(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 %% hors teinte), "
        "fond transparent %.1f %%\n" % (100 * toile_saine().part_transparente()),
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_presque")
def _tri_presque(fixture):
    """Une encre dont un vingtième est bruité de onze unités reste une seule teinte : la plaque
    est acceptée."""
    toile = toile_saine()
    toile.rectangle(250, 380, 550, 420, PRESQUE)
    fixture.ecrire_image("proposition.png", toile.png(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 %% hors teinte), "
        "fond transparent %.1f %%\n" % (100 * toile.part_transparente()),
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_halo")
def _tri_halo(fixture):
    """Un halo clair de la MÊME TEINTE que le trait est la même encre : la plaque est acceptée
    (119 unités RGB plus clair, la distance RGB le refusait)."""
    fixture.ecrire_image("proposition.png", plaque_bandeau(HALO), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 65.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_teinte_juste_au_dessous")
def _tri_teinte_juste_au_dessous(fixture):
    """Une couleur à 13,9 degrés de la teinte de l'encre est la même encre (le seuil est 15) :
    la plaque est acceptée."""
    fixture.ecrire_image("proposition.png", plaque_bandeau(TEINTE_PROCHE), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 65.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_teinte_juste_au_dessus")
def _tri_teinte_juste_au_dessus(fixture):
    """Une couleur à 16,0 degrés de la teinte de l'encre est une autre encre : refus, la part
    hors teinte mesurée et la couleur nommée."""
    fixture.ecrire_image("proposition.png", plaque_bandeau(TEINTE_ECARTEE), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : encre — 5.4 % de l'encre posée hors de la teinte dominante "
        "#811da3 (au plus 1 % admis, écart toléré 15 degrés de teinte) ; les couleurs hors teinte "
        "les plus posées : #611dab 12000 px : l'encre doit être d'une seule teinte\n",
        "TRI : 1 fichier, 0 acceptés, 1 refusé " + BILAN_TRI + "\n"], ["ACCEPTE"])


@scenario("tri_encre_juste_au_dessous")
def _tri_encre_juste_au_dessous(fixture):
    """Une autre encre à 0,990 % de l'encre posée (1 600 px sur 161 600) : sous le plafond de
    1 %, la plaque est acceptée."""
    fixture.ecrire_image("proposition.png", plaque_part_hors_teinte(40, 40), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (1.0 % hors teinte), "
        "fond transparent 74.8 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_encre_juste_au_dessus")
def _tri_encre_juste_au_dessus(fixture):
    """Une autre encre à 1,002 % de l'encre posée (1 620 px sur 161 620) : au-dessus du plafond
    de 1 %, la plaque est refusée."""
    fixture.ecrire_image("proposition.png", plaque_part_hors_teinte(36, 45), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : encre — 1.0 % de l'encre posée hors de la teinte dominante "
        "#811da3 (au plus 1 % admis, écart toléré 15 degrés de teinte) ; les couleurs hors teinte "
        "les plus posées : #000000 1620 px : l'encre doit être d'une seule teinte\n",
        "TRI : 1 fichier, 0 acceptés, 1 refusé " + BILAN_TRI + "\n"], ["ACCEPTE"])


@scenario("tri_demi_couvert")
def _tri_demi_couvert(fixture):
    """Un bandeau à moitié transparent (alpha 128) porte de l'encre : 12 000 px de noir hors
    de la teinte, la plaque est refusée."""
    toile = toile_saine()
    toile.rectangle(250, 380, 550, 420, DEMI)
    fixture.ecrire_image("proposition.png", toile.png(), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : encre — 5.4 % de l'encre posée hors de la teinte dominante "
        "#811da3 (au plus 1 % admis, écart toléré 15 degrés de teinte) ; les couleurs hors teinte "
        "les plus posées : #000000 12000 px : l'encre doit être d'une seule teinte\n",
        "TRI : 1 fichier, 0 acceptés, 1 refusé " + BILAN_TRI + "\n"], ["ACCEPTE"])


@scenario("tri_meme_juste_au_dessus")
def _tri_meme_juste_au_dessus(fixture):
    """Deux plaques dont les empreintes diffèrent de 8 bits sur 64 (le seuil) : la seconde est
    le doublon de la première, refusée."""
    fixture.ecrire_image("a.png", plaque_bandes([60, 70, 50, 80, 40, 75, 55, 85, 45]),
                         fixture.propositions)
    fixture.ecrire_image("b.png", plaque_bandes([75, 70, 50, 80, 40, 75, 55, 85, 45]),
                         fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "ACCEPTE a.png — 800 × 800, encre #811da3 (0.0 % hors teinte), fond transparent 30.0 %\n",
        "REFUS b.png : doublon — même image que a.png (distance 8 sur 64, au plus 8)\n",
        "TRI : 2 fichiers, 1 accepté, 1 refusé " + BILAN_TRI + "\n"])


@scenario("tri_meme_juste_au_dessous")
def _tri_meme_juste_au_dessous(fixture):
    """Deux plaques dont les empreintes diffèrent de 9 bits sur 64 (un de plus que le seuil) :
    deux images, toutes deux acceptées."""
    fixture.ecrire_image("a.png", plaque_bandes([60, 70, 50, 80, 40, 75, 55, 85, 45]),
                         fixture.propositions)
    fixture.ecrire_image("b.png", plaque_bandes([75, 70, 50, 80, 40, 75, 55, 85, 45],
                                                retouche=(8, 89)), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE a.png — 800 × 800, encre #811da3 (0.0 % hors teinte), fond transparent 30.0 %\n",
        "ACCEPTE b.png — 800 × 800, encre #811da3 (0.0 % hors teinte), fond transparent 27.4 %\n",
        "TRI : 2 fichiers, 2 acceptés, 0 refusés " + BILAN_TRI + "\n"], ["REFUS", "doublon"])


@scenario("tri_hachures")
def _tri_hachures(fixture):
    """Une rangée de traits sans trou, étroits et larges, sur le coin bas gauche : le fond
    extérieur n'est pas un trou, la rangée n'est pas une ligne de texte."""
    fixture.ecrire_image("proposition.png", plaque_hachures(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 99.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_uniformes")
def _tri_uniformes(fixture):
    """Huit signes troués de même largeur sur une même base : sans variation de largeur, ce
    n'est pas une ligne de texte."""
    fixture.ecrire_image("proposition.png", plaque_uniformes(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 99.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_fond")
def _tri_fond(fixture):
    """Pas de fond transparent : refus, avec la part mesurée ; le papier blanc n'est pas
    compté comme une seconde teinte d'encre."""
    fixture.ecrire_image("proposition.png", plaque_opaque(), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : encre — fond transparent : 0.0 % de pixels transparents, "
        "en dessous de 5 %\n"], ["hors de la teinte dominante"])


@scenario("tri_dimensions")
def _tri_dimensions(fixture):
    """Une image trop petite est refusée, avec la mesure."""
    fixture.ecrire_image("proposition.png", plaque_saine(320, 320), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : dimensions — 320 × 320 px : grand côté 320, en dessous de "
        "640 (deux fois le côté affiché sur le site)\n"], [": encre"])


@scenario("tri_poids")
def _tri_poids(fixture):
    """Une image de plus de 2 MiB est refusée : un blob plus gros casse la CI."""
    octets = plaque_lourde()
    if len(octets) <= POIDS_MAX:
        return attendu(fixture.trier(), 0, ["PLAQUE PAS ASSEZ LOURDE : %d octets" % len(octets)])
    fixture.ecrire_image("proposition.png", octets, fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : dimensions — %d octets, au-dessus de %d (un blob plus gros "
        "casse la CI)\n" % (len(octets), POIDS_MAX)])


@scenario("tri_illisible")
def _tri_illisible(fixture):
    """Un fichier illisible est refusé, et dit pourquoi."""
    fixture.ecrire_image("proposition.png", SIGNATURE + b"pas une image", fixture.propositions)
    return attendu(fixture.trier(), 2, ["REFUS proposition.png : illisible —"], ["ACCEPTE"])


@scenario("tri_png_crc")
def _tri_png_crc(fixture):
    """Un PNG dont un octet du contenu de IDAT est abîmé : le contrôle CRC le refuse et nomme
    le bloc."""
    octets = bytearray(plaque_saine())
    octets[octets.index(b"IDAT") + 6] ^= 0xFF
    fixture.ecrire_image("proposition.png", bytes(octets), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "REFUS proposition.png : illisible — contrôle CRC en échec sur le bloc 'IDAT'\n",
        "TRI : 1 fichier, 0 acceptés, 1 refusé " + BILAN_TRI + "\n"], ["ACCEPTE"])


@scenario("tri_png_palette")
def _tri_png_palette(fixture):
    """Le disque sain en PNG à palette (type 3) : la transparence du bloc tRNS est lue, la
    plaque est acceptée avec ses mesures."""
    fixture.ecrire_image("proposition.png", plaque_palette(), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 65.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_png_filtre4")
def _tri_png_filtre4(fixture):
    """Le disque sain dont toutes les rangées portent le filtre Paeth (4) : les pixels se
    relisent, la plaque est acceptée."""
    fixture.ecrire_image("proposition.png", plaque_filtree((4,)), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 65.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_png_filtres")
def _tri_png_filtres(fixture):
    """Le disque sain dont les rangées portent tour à tour les filtres Sub (1), Up (2) et
    Average (3) : les pixels se relisent, la plaque est acceptée."""
    fixture.ecrire_image("proposition.png", plaque_filtree((1, 2, 3)), fixture.propositions)
    return attendu(fixture.trier(), 0, [
        "ACCEPTE proposition.png — 800 × 800, encre #811da3 (0.0 % hors teinte), "
        "fond transparent 65.3 %\n",
        "TRI : 1 fichier, 1 accepté, 0 refusés " + BILAN_TRI + "\n"], ["REFUS"])


@scenario("tri_copie")
def _tri_copie(fixture):
    """La copie d'une référence est refusée, et la référence nommée."""
    fixture.ecrire_image("proposition.png", plaque_saine(), fixture.propositions)
    fixture.ecrire_image("reference.png", plaque_saine(), fixture.references)
    return attendu(fixture.lancer("tri", fixture.propositions, "--references",
                                  fixture.references), 2, [
        "REFUS proposition.png : copie — même image que la référence reference.png " + MEME + "\n"])


@scenario("tri_copie_defaut")
def _tri_copie_defaut(fixture):
    """Sans `--references`, les références sont les illustrations du dépôt."""
    fixture.ecrire_image("proposition.png", plaque_saine(), fixture.propositions)
    fixture.ecrire_image("1.png", plaque_saine())
    return attendu(fixture.lancer("tri", fixture.propositions), 2, [
        "REFUS proposition.png : copie — même image que la référence 1.png " + MEME + "\n"])


@scenario("tri_doublon")
def _tri_doublon(fixture):
    """Deux fois la même image dans le dossier : la seconde est refusée, la première acceptée."""
    fixture.ecrire_image("a.png", plaque_saine(), fixture.propositions)
    fixture.ecrire_image("b.png", plaque_saine(), fixture.propositions)
    return attendu(fixture.trier(), 2, [
        "ACCEPTE a.png —", "REFUS b.png : doublon — même image que a.png " + MEME + "\n",
        "TRI : 2 fichiers, 1 accepté, 1 refusé " + BILAN_TRI + "\n"])


@scenario("tri_rapport")
def _tri_rapport(fixture):
    """Le rapport JSON dit, par fichier, ses mesures, ses refus et le seuil appliqué."""
    fixture.ecrire_image("proposition.png", plaque_texte(), fixture.propositions)
    rapport = os.path.join(fixture.dossier, "rapport.json")
    resultat = fixture.trier("--rapport", rapport)
    condition = None
    try:
        with open(rapport, encoding="utf-8") as f:
            lu = json.load(f)
        fichier = lu["fichiers"][0]
        if (fichier["fichier"], fichier["largeur"], fichier["hauteur"], fichier["teinte"],
                fichier["part_hors_teinte"]) != ("proposition.png", 800, 800, "#811da3", 0.0):
            condition = "mesures du rapport : %r" % fichier
        elif [r["defaut"] for r in fichier["refus"]] != ["texte"]:
            condition = "refus du rapport : %r" % fichier["refus"]
        elif ("8 signes de 15 px alignés sur la base y=165, de x=50 à x=230, 8 au trou"
                not in fichier["refus"][0]["preuve"]):
            condition = "preuve du rapport : %r" % fichier["refus"][0]["preuve"]
        elif lu["seuil_meme"] != SEUIL_MEME:
            condition = "seuil du rapport : %r" % lu["seuil_meme"]
    except (OSError, ValueError, KeyError, IndexError) as exc:
        condition = "rapport illisible : %s" % exc
    return attendu(resultat, 2, [], [], [condition])


def juger(attendu_):
    """Rend (verdict, détail) : TUÉ quand l'attendu n'est plus rendu ; un plantage n'est
    pas une mise à mort (« casse »)."""
    resultat = attendu_["resultat"]
    if "Traceback" in (resultat.stderr or ""):
        return "casse", (resultat.stderr or "").strip().splitlines()[-1]
    if resultat.returncode != attendu_["code"]:
        return "tue", "code %d au lieu de %d" % (resultat.returncode, attendu_["code"])
    sortie = (resultat.stdout or "") + (resultat.stderr or "")
    for motif in attendu_["contient"]:
        if motif not in sortie:
            return "tue", "« %s » n'est plus dans la sortie" % motif
    for motif in attendu_["absent"]:
        if motif in sortie:
            return "tue", "« %s » est dans la sortie" % motif
    for condition in attendu_["conditions"]:
        return "tue", condition
    return "non_vu", "le comportement attendu est rendu"


def jouer(temoin, chemin_outil=None):
    """Joue un témoin contre l'outil (sain, ou celui de `chemin_outil`)."""
    with dans_un_dossier(outil=chemin_outil) as fixture:
        return juger(SCENARIOS[temoin](fixture))


# --------------------------------------------------------------------------------------
# La mutation
# --------------------------------------------------------------------------------------

MUTANTS = [
    # ---- la liste
    ("la racine n'est plus hors liste",
     'if f["path"] != RACINE_ARBRE and f["path"] not in self.tiges]',
     'if f["path"] not in self.tiges]', "liste"),
    ("la liste cherche l'image par la clé du site, pas par le chemin",
     'f["path"] not in self.tiges', 'f["PK"] not in self.tiges', "liste"),
    ("le niveau six compte avec le niveau cinq",
     '(5, 5, "5"), (6, 6, "6")', '(5, 6, "5"), (7, 6, "6")', "liste"),
    ("la valeur de la colonne « carte » est transformée en « oui »",
     'fiche["carte"].strip() or "non",',
     '"oui" if fiche["carte"].strip() else "non",', "liste"),
    ("le lot ne s'arrête plus à la taille demandée",
     "lot = candidates[:args.taille]", "lot = candidates", "liste_lot"),
    ("la fiche qui donne son nom au lot n'en fait plus partie",
     'if f["path"] == racine or f["path"].startswith(prefixe)]',
     'if f["path"].startswith(prefixe)]', "liste_lot_racine"),
    ("la reprise ne reprend plus après la dernière fiche sortie",
     'candidates = [f for f in candidates\n'
     '                          if ordre_chemin(f["path"]) > ordre_chemin(args.apres)]',
     "candidates = list(candidates)", "liste_apres"),
    ("« --apres » sans « --lot » passe",
     'raise Erreur("« --apres » ne se dit que avec « --lot »")', "pass", "liste_apres_sans_lot"),
    ("un lot sous un chemin inconnu passe pour vide",
     'raise Erreur("« %s » n\'est pas un chemin de fiche dans le CSV" % racine)',
     "pass", "liste_lot_inconnu"),
    ("les images identiques ne sont plus cherchées",
     "if len(noms) > 1:", "if False:", "liste_identiques"),
    ("une image sans fiche n'est plus nommée",
     "return [n for n in self.images if n[:-4] not in self.par_chemin]",
     "return []", "liste_sans_fiche"),
    ("le BOM du CSV n'est plus lu",
     'lecteur = csv.reader(io.StringIO(brut.decode("utf-8-sig"), newline=""))',
     'lecteur = csv.reader(io.StringIO(brut.decode("utf-8"), newline=""))', "liste"),
    # ---- le manifeste
    ("l'outil ne lit plus le manifeste commité",
     'MANIFESTE = "tools/2864-p24-216-manifeste.csv"',
     'MANIFESTE = "tools/2864-p24-216-manifeste-absent.csv"', "manifeste_reel"),
    ("l'en-tête du manifeste n'est plus vérifié",
     "elif en_tete != COLONNES:", "elif False:", "manifeste_en_tete"),
    ("une image absente du dossier n'est plus signalée",
     "if nom not in depot.images:", "if False:", "manifeste_fichier_manquant"),
    ("une image sans ligne n'est plus signalée",
     "if nom not in vues:", "if False:", "manifeste_image_sans_ligne"),
    ("une origine hors vocabulaire passe",
     "elif origine not in ORIGINES:", "elif False:", "manifeste_origine"),
    ("une origine non écrite passe pour inconnue",
     "if not origine:", "if False:", "manifeste_sans_origine"),
    ("un champ obligatoire vide passe",
     'if vides:\n            fautes.append("%s : %s vide(s) pour une origine « %s »"',
     'if False:\n            fautes.append("%s : %s vide(s) pour une origine « %s »"',
     "manifeste_champ_obligatoire"),
    ("un choix qui n'est pas « retenu » passe",
     "if choix and choix.split()[0] != CHOIX_RETENU:", "if False:", "manifeste_choix"),
    ("une date dans le futur passe",
     "if d > aujourdhui:", "if False:", "manifeste_date_future"),
    ("une date illisible passe",
     "if date:", "if False:", "manifeste_date_impossible"),
    ("deux lignes pour la même image ne sont plus signalées",
     'doublons.append("ligne %d (%s) : deux lignes pour la même image" % (numero, nom))',
     "pass", "manifeste_doublon"),
    ("la clé n'est plus vérifiée",
     'if fiche["clé"] != fiches[0]["PK"]:', "if False:", "manifeste_cle"),
    ("le dossier du fichier n'est plus vérifié",
     'if fiche["fichier"] != attendu:', "if False:", "manifeste_chemin_faux"),
    ("ce qui reste à compléter ne devient plus fautif sous --strict",
     "fautes.extend(a_completer)", "pass", "manifeste_strict"),
    ("une origine « inconnue » incomplète n'est plus comptée",
     'a_completer.append("%s : %s vide(s) — origine « inconnue »"', "pass",
     "manifeste_a_completer"),
    ("une image sans fiche n'est plus comptée à compléter",
     'a_completer.append("%s : image sans fiche (A01-32 doit la rattacher)%s"', "pass",
     "manifeste_orpheline"),
    ("le résumé du paquet imprimé s'écrit même quand rien ne manque",
     "manques = [(c, n) for c, n in vides_paquet.items() if n]",
     "manques = list(vides_paquet.items())", "manifeste_orpheline"),
    ("une ligne du paquet imprimé incomplète n'est plus comptée",
     "vides_paquet[c] += 1", "pass", "manifeste_paquet"),
    ("--ecrire n'écrit plus le BOM du manifeste",
     'f.write(b"\\xef\\xbb\\xbf")', "pass", "manifeste_ecrire"),
    ("--ecrire écrase un manifeste qui cite une image partie",
     "absentes = [lignes[nom][1][0] for nom in lignes if nom not in depot.images]",
     "absentes = []", "manifeste_ecrire_refuse"),
    ("--ecrire réécrit un fichier qui a un autre en-tête",
     "if en_tete is not None and en_tete != COLONNES:\n        raise Erreur(",
     "if False:\n        raise Erreur(", "manifeste_ecrire_en_tete"),
    # ---- le tri
    ("une image trop petite passe",
     "if cote < COTE_AFFICHE:", "if False:", "tri_dimensions"),
    ("une image trop lourde passe",
     "if poids > POIDS_MAX:", "if False:", "tri_poids"),
    ("le papier blanc d'un dessin opaque compte comme une teinte d'encre",
     "if a >= SEUIL_ENCRE and 299 * r + 587 * g + 114 * b < 1000 * BLANC:",
     "if a >= SEUIL_ENCRE:", "tri_fond"),
    ("une seconde encre passe, quelle que soit sa part",
     "if dominante is not None and part_hors > PART_HORS_TEINTE:", "if False:", "tri_teintes"),
    ("aucune couleur n'est comptée hors de la teinte dominante",
     "if not meme_teinte(c, couleur):", "if False:", "tri_teintes"),
    ("deux teintes à un degré près font deux encres : l'encre bruitée est refusée",
     "ECART_TEINTE = 15  #", "ECART_TEINTE = 0  #", "tri_presque"),
    ("l'écart de teinte toléré passe à vingt degrés : le juste-au-dessus est accepté",
     "ECART_TEINTE = 15  #", "ECART_TEINTE = 20  #", "tri_teinte_juste_au_dessus"),
    ("l'écart de teinte toléré tombe à dix degrés : le juste-au-dessous est refusé",
     "ECART_TEINTE = 15  #", "ECART_TEINTE = 10  #", "tri_teinte_juste_au_dessous"),
    ("la distance RGB de seize unités remplace la teinte",
     "    ecart = abs(ha - hb)\n    return min(ecart, 360 - ecart) <= ECART_TEINTE",
     "    dr = (a >> 16) - (b >> 16)\n    dg = ((a >> 8) & 255) - ((b >> 8) & 255)\n"
     "    db = (a & 255) - (b & 255)\n    return dr * dr + dg * dg + db * db <= 16 * 16",
     "tri_halo"),
    ("un gris est de la même encre que n'importe quelle couleur",
     "if ha is None or hb is None:\n        return ha is None and hb is None",
     "if ha is None or hb is None:\n        return True", "tri_teintes"),
    ("l'écart de teinte ne compte plus : toute couleur fait une encre",
     "return min(ecart, 360 - ecart) <= ECART_TEINTE", "return True",
     "tri_teinte_juste_au_dessus"),
    ("une seconde encre passe tant qu'elle pèse la moitié de l'encre",
     "PART_HORS_TEINTE = 0.01  #", "PART_HORS_TEINTE = 0.5  #", "tri_teintes"),
    ("le moindre pixel d'une autre couleur fait une seconde encre",
     "PART_HORS_TEINTE = 0.01  #", "PART_HORS_TEINTE = 0.0  #", "tri_bruit"),
    ("le plafond de l'encre hors teinte passe à 2 % : le juste-au-dessus est accepté",
     "PART_HORS_TEINTE = 0.01  #", "PART_HORS_TEINTE = 0.02  #", "tri_encre_juste_au_dessus"),
    ("le plafond de l'encre hors teinte tombe à 0,5 % : le juste-au-dessous est refusé",
     "PART_HORS_TEINTE = 0.01  #", "PART_HORS_TEINTE = 0.005  #", "tri_encre_juste_au_dessous"),
    ("un pixel couvert à moitié ne porte pas d'encre",
     "if a >= SEUIL_ENCRE and 299 * r + 587 * g + 114 * b < 1000 * BLANC:",
     "if a > SEUIL_ENCRE and 299 * r + 587 * g + 114 * b < 1000 * BLANC:", "tri_demi_couvert"),
    ("le seuil « même image » passe de 8 à 12 : le juste-au-dessous passe pour un doublon",
     "SEUIL_MEME = 8  #", "SEUIL_MEME = 12  #", "tri_meme_juste_au_dessous"),
    ("le seuil « même image » tombe à 4 : le juste-au-dessus passe pour une autre image",
     "SEUIL_MEME = 8  #", "SEUIL_MEME = 4  #", "tri_meme_juste_au_dessus"),
    ("le contrôle CRC d'un bloc n'est plus vérifié",
     "if (zlib.crc32(marque + corps) & 0xFFFFFFFF) != crc:", "if False:", "tri_png_crc"),
    ("la transparence d'une palette (tRNS) n'est plus lue",
     "alphas[:len(transp)] = transp[:n]", "pass", "tri_png_palette"),
    ("filtre 1 (Sub) : n'accumule plus le voisin de gauche",
     "acc = (ligne[i] + acc) & 255", "acc = ligne[i]", "tri_png_filtres"),
    ("filtre 2 (Up) : soustrait le pixel d'au-dessus au lieu de l'ajouter",
     "ligne = bytearray((a + b) & 255 for a, b in zip(ligne, precedent))",
     "ligne = bytearray((a - b) & 255 for a, b in zip(ligne, precedent))", "tri_png_filtres"),
    ("filtre 3 (Average) : n'ajoute plus le pixel d'au-dessus à la moyenne",
     "((ligne[i - bpp] + precedent[i]) >> 1)", "(ligne[i - bpp] >> 1)", "tri_png_filtres"),
    ("filtre 4 (Paeth) : prend le haut quand le gauche est le plus proche",
     "                if pa <= pb and pa <= pc:\n                    pred = a",
     "                if pa <= pb and pa <= pc:\n                    pred = b", "tri_png_filtre4"),
    ("les images identiques octet pour octet sont repérées par leur seule taille",
     "somme = hashlib.sha256(f.read()).hexdigest()", "somme = len(f.read())",
     "liste_identiques_meme_taille"),
    ("une image sans fond transparent passe",
     "if part_vide < PART_VIDE_MIN:", "if False:", "tri_fond"),
    ("le texte n'est plus cherché",
     "refus.extend(_refus_texte(alphas, lum, largeur, hauteur))", "pass", "tri_texte"),
    ("une ligne de texte a au moins un signe",
     "SIGNES_MIN = 8  #", "SIGNES_MIN = 99  #", "tri_texte"),
    ("un trou n'est plus compté pour le signe qui le ferme",
     "trous[racine] = trous.get(racine, 0) + 1", "pass", "tri_texte"),
    ("le fond extérieur de l'image compte pour un trou",
     "if b[0] == 0 or b[1] == 0 or b[2] >= largeur or b[3] >= hauteur:", "if False:",
     "tri_hachures"),
    ("une ligne de signes sans trou passe pour du texte",
     "if trous < 1 or largeurs[-1] < VARIETE * largeurs[0]:",
     "if largeurs[-1] < VARIETE * largeurs[0]:", "tri_hachures"),
    ("une ligne de signes tous de même largeur passe pour du texte",
     "if trous < 1 or largeurs[-1] < VARIETE * largeurs[0]:", "if trous < 1:", "tri_uniformes"),
    ("la moindre variation de largeur fait une ligne de texte",
     "VARIETE = 1.25  #", "VARIETE = 1.0  #", "tri_uniformes"),
    ("les largeurs doivent varier du triple pour faire une ligne de texte",
     "VARIETE = 1.25  #", "VARIETE = 3.0  #", "tri_texte"),
    ("la copie d'une référence passe",
     'if d <= SEUIL_MEME:\n                rapport["refus"].append(\n'
     '                    {"defaut": "copie",',
     'if False:\n                rapport["refus"].append(\n'
     '                    {"defaut": "copie",', "tri_copie"),
    ("sans --references, les illustrations du dépôt ne sont plus des références",
     "if not args.pas_de_references:", "if args.references:", "tri_copie_defaut"),
    ("le doublon dans le dossier passe",
     'if d <= SEUIL_MEME:\n                par_rapport[nom]["refus"].append(',
     'if False:\n                par_rapport[nom]["refus"].append(', "tri_doublon"),
    ("un fichier illisible n'est plus refusé",
     'rapport["refus"] = [{"defaut": "illisible", "preuve": exc.motif}]',
     'rapport["refus"] = []', "tri_illisible"),
    ("un refus ne sort plus avec le code 2",
     "return 2 if refuses else 0", "return 0", "tri_texte"),
    ("le rapport JSON ne dit plus les fichiers",
     '"seuil_meme": SEUIL_MEME, "fichiers": rapports}',
     '"seuil_meme": SEUIL_MEME, "fichiers": []}', "tri_rapport"),
]


def play(mutant, dossier):
    """Joue un mutant : écrit l'outil muté hors du dépôt, joue son témoin, rend le verdict.

    « tue » quand le mutant ne respecte PLUS le comportement attendu du témoin ;
    « non_vu » quand il le respecte encore (la garde n'était pas ce qui le produisait) ;
    « casse » quand il plante ; « leve » quand l'ancre n'est pas unique.
    """
    nom, ancre, remplacement, temoin = mutant
    with open(OUTIL, encoding="utf-8") as f:
        source = f.read()
    if source.count(ancre) != 1:
        return "leve", "l'ancre n'apparait pas une seule fois (%d)" % source.count(ancre)
    chemin_outil = os.path.join(dossier, "mutant.py")
    with open(chemin_outil, "w", encoding="utf-8", newline="\n") as f:
        f.write(source.replace(ancre, remplacement, 1))
    return jouer(temoin, chemin_outil)


# --------------------------------------------------------------------------------------
# Les cas
# --------------------------------------------------------------------------------------

class Temoins(unittest.TestCase):
    """Chaque témoin, joué contre l'outil sain : il doit y être rendu."""

    def test_les_temoins_sont_rendus_par_l_outil_sain(self):
        noms = sorted(SCENARIOS)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executeur:
            resultats = list(executeur.map(jouer, noms))
        for nom, (verdict, detail) in zip(noms, resultats):
            if verdict != "non_vu":
                print("TEMOIN %s : l'outil sain ne le rend pas (%s : %s)" % (nom, verdict, detail))
        rendus = sum(1 for verdict, _ in resultats if verdict == "non_vu")
        # Lignes de verdict LUES PAR LA CI (regex du job) : sans accent, comme `BATTERIE`.
        print("TEMOINS : %d temoins joues, %d rendus par l'outil sain" % (len(resultats), rendus))
        self.assertTrue(all(verdict == "non_vu" for verdict, _ in resultats))


class Batterie(unittest.TestCase):
    """Chaque mutant neutralise UNE garde ; le témoin doit le rendre visible."""

    def jouer(self, mutant):
        dossier = tempfile.mkdtemp(prefix="2864-216-mut-")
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
            # Chaque tueur est NOMMÉ : la table de la fiche se copie de cette sortie.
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
        # Le CONTRÔLE INVERSE : la suite est jouée contre une autre version de l'outil.
        index = argv.index("--outil")
        globals()["OUTIL"] = argv[index + 1]
        argv = argv[:index] + argv[index + 2:]
    if "--contrat" in argv:
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
        print(json.dumps({"cas": compter(suite), "mutants": len(MUTANTS),
                          "temoins": len(SCENARIOS)}, ensure_ascii=False))
        return 0
    if "--mutants" in argv:
        suite = unittest.TestLoader().loadTestsFromTestCase(Batterie)
    elif "--temoins" in argv:
        suite = unittest.TestLoader().loadTestsFromTestCase(Temoins)
    else:
        suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    resultat = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if resultat.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
