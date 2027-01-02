#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Les illustrations d'un lot : la liste, le manifeste, le tri (#2864, P24-216).

    python tools/2864-p24-216-illustrations.py liste [--format texte|csv] [--lot CHEMIN]
           [--apres CHEMIN] [--taille 30] [--out FICHIER]
    python tools/2864-p24-216-illustrations.py manifeste --ecrire
    python tools/2864-p24-216-illustrations.py manifeste --verifier [--strict]
    python tools/2864-p24-216-illustrations.py tri DOSSIER [--references DOSSIER] [--rapport FICHIER]

Bibliothèque standard seulement, hors ligne. `--depot RACINE` désigne le dépôt (par défaut :
le dossier qui porte `tools/`).

LA LISTE. Une illustration du dépôt porte le chemin de sa fiche dans l'arbre (`1.2.3.png`,
colonne `path` du CSV des sophismes) ; sur le site, l'image est nommée par la clé (`PK`).
La liste se refait en comparant les deux : fiches sans image (hors la racine, qui montre les
oiseaux du dos des cartes, #2863), images sans fiche, images identiques octet pour octet.
`--lot CHEMIN` prend une trentaine de fiches voisines (sous un même chemin), avec l'exemple
d'où la phrase de la scène se tire ; `--apres CHEMIN` reprend après la dernière sortie.

LE MANIFESTE. Huit colonnes, dans cet ordre : fichier, clé, origine, modèle ou œuvre,
licence, consigne, date, choix. L'origine vient d'un vocabulaire fermé ; une image faite par
un modèle dit lequel, sous quelle licence, avec quelle consigne (c'est ainsi qu'elle est
signalée) ; une gravure dit l'œuvre. Le dépôt ne reçoit que les images retenues : une ligne
dont le choix n'est pas « retenu » est fautive. `--ecrire` garde les champs écrits et ajoute
une ligne vide par image nouvelle ; `--verifier` nomme chaque ligne fautive (code 1) et
compte ce qui reste à compléter — fautif, sous `--strict`.

LE TRI (l'étape 3 de l'Epic). Pour chaque image du dossier, six défauts, chacun refusé avec
sa preuve, et code 2 dès qu'un fichier est refusé :
  illisible    pas un PNG 8 bits non entrelacé, ou un bloc abîmé ;
  dimensions   grand côté en dessous de 640 px (deux fois le côté affiché sur le site,
               `tools/2812-a01-26-illustrations.py`), ou poids au-dessus de 2 MiB (un blob
               plus gros casse la CI, `.github/workflows/large-blob-guard.yml`) ;
  encre        plus de 1 % de l'encre posée hors de la teinte dominante — deux couleurs dont
               la teinte (l'angle, en degrés) s'écarte de 15 degrés au plus font une seule
               encre, quelle que soit leur clarté : un halo clair le long des traits est de
               la même encre, le bruit d'encodage n'en fait pas une seconde ; les gris, qui
               n'ont pas de teinte, se comparent entre eux, à part ; un pixel plus clair que
               le blanc de la chaîne d'encre n'en porte pas, le papier blanc d'un dessin
               opaque n'est pas une teinte —, ou part de fond transparent en dessous de 5 % ;
  texte        une ligne d'au moins huit signes de même hauteur, alignés sur une même base,
               dont un au moins porte un trou (le contre d'un « a ») et dont les largeurs
               varient d'un quart ;
  copie        la même image qu'une référence (`--references`, par défaut les illustrations
               du dépôt) : empreinte de l'encre à distance inférieure ou égale au seuil ;
  doublon      la même image qu'une proposition déjà triée du même dossier.

CE QUE LE TRI NE VOIT PAS : une ligne de moins de huit signes, sans signe troué, ou de signes
tous de même largeur ; une seconde encre de moins de 1 % de l'encre posée. Il prépare la
planche : une image refusée pour « texte » est à regarder avant d'être écartée.
"""

import argparse
import bisect
import csv
import datetime
import hashlib
import io
import json
import os
import struct
import sys
import zlib

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)

CSV_FICHES = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"
DOSSIER_IMAGES = "Cards/Fallacies/Assets/Fallacy-front"
MANIFESTE = "tools/2864-p24-216-manifeste.csv"
COLONNES_LUES = ("PK", "path", "carte", "text_fr", "nom_vulgarisé", "example_fr")
RACINE_ARBRE = "0"  # la racine montre les oiseaux du dos des cartes (#2863) : hors liste
PALIERS = ((1, 3, "1 à 3"), (4, 4, "4"), (5, 5, "5"), (6, 6, "6"), (7, 7, "7"), (8, 99, "8 et plus"))

COLONNES = ["fichier", "clé", "origine", "modèle ou œuvre", "licence", "consigne", "date", "choix"]
ORIGINES = ("modèle", "gravure", "paquet imprimé", "inconnue")
# Ce qu'exige chaque origine. Le paquet imprimé précède le manifeste et l'origine inconnue
# dit son ignorance : leurs champs se complètent peu à peu, et `--strict` les exige.
EXIGES = {
    "modèle": ("modèle ou œuvre", "licence", "consigne", "date", "choix"),
    "gravure": ("modèle ou œuvre", "licence", "consigne", "date", "choix"),
    "paquet imprimé": (),
    "inconnue": (),
}
CHOIX_RETENU = "retenu"
CHAMPS = COLONNES[2:]  # ce qu'une ligne dit d'une image, l'origine comprise

# Le tri, règle par règle.
COTE_AFFICHE = 640  # deux fois le côté affiché sur le site
POIDS_MAX = 2 * 1024 * 1024  # un blob plus gros casse la CI
SEUIL_ENCRE = 128  # un pixel est de l'encre posée à moitié couvert ou plus
BLANC = 235  # plus clair, un pixel ne porte pas d'encre (le « white » de la chaîne d'encre)
PART_VIDE_MIN = 0.05  # part minimale de pixels tout à fait transparents
ECART_TEINTE = 15  # deux couleurs dont la teinte s'écarte de 15 degrés au plus font une encre ; les gris, sans teinte, se comparent entre eux
PART_HORS_TEINTE = 0.01  # part maximale de l'encre posée hors de la teinte dominante
SEUIL_MEME = 8  # distance maximale (sur 64) de deux images dites « la même »

# La détection du texte : des lignes de signes.
COTE_MASQUE = 640  # le masque de l'encre a ce côté au plus
HAUTEUR_MIN = 2  # hauteur d'un signe : de 2 % du côté long de l'image (en centièmes)…
HAUTEUR_MIN_PX = 6  # …et de 6 px du masque en plus
HAUTEUR_MAX = 15  # jusqu'à 15 % du côté long (en centièmes)
LARGEUR_SIGNE = 8  # un signe est au plus large que haut de ce facteur
ECART = 0.6  # deux signes voisins sont à moins de 0,6 hauteur l'un de l'autre
CHEVAUCHEMENT = 0.3  # et se chevauchent verticalement d'un tiers de la plus petite hauteur
SIGNES_MIN = 8  # une ligne de texte a au moins huit signes sur une même base
UNIFORMITE = 0.5  # la moitié des signes de la ligne ont la même hauteur
VARIETE = 1.25  # …et le plus large d'entre eux est plus large que le plus étroit d'un quart


class Erreur(Exception):
    """Une erreur d'usage ou un manifeste fautif : nommée sur la sortie d'erreur, code 1."""


class PngNonLu(Exception):
    """Une image que le lecteur ne lit pas : `motif` dit pourquoi."""

    def __init__(self, motif):
        Exception.__init__(self, motif)
        self.motif = motif


# --------------------------------------------------------------------------------------
# Lire le PNG
# --------------------------------------------------------------------------------------

SIGNATURE = b"\x89PNG\r\n\x1a\n"
CANAUX = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def _depfiltrer(brut, hauteur, pas, bpp):
    """Défiltre les rangées d'un PNG (filtres 0 à 4)."""
    sortie = bytearray(hauteur * pas)
    precedent = bytes(pas)
    pos = 0
    for y in range(hauteur):
        filtre = brut[pos]
        pos += 1
        ligne = bytearray(brut[pos:pos + pas])
        pos += pas
        if filtre == 0:
            pass
        elif filtre == 2:
            ligne = bytearray((a + b) & 255 for a, b in zip(ligne, precedent))
        elif filtre == 1:
            for k in range(bpp):
                acc = 0
                for i in range(k, pas, bpp):
                    acc = (ligne[i] + acc) & 255
                    ligne[i] = acc
        elif filtre == 3:
            for i in range(bpp):
                ligne[i] = (ligne[i] + (precedent[i] >> 1)) & 255
            for i in range(bpp, pas):
                ligne[i] = (ligne[i] + ((ligne[i - bpp] + precedent[i]) >> 1)) & 255
        elif filtre == 4:
            for i in range(bpp):
                ligne[i] = (ligne[i] + precedent[i]) & 255
            for i in range(bpp, pas):
                a = ligne[i - bpp]
                b = precedent[i]
                c = precedent[i - bpp]
                p = a + b - c
                pa = p - a if p >= a else a - p
                pb = p - b if p >= b else b - p
                pc = p - c if p >= c else c - p
                if pa <= pb and pa <= pc:
                    pred = a
                elif pb <= pc:
                    pred = b
                else:
                    pred = c
                ligne[i] = (ligne[i] + pred) & 255
        else:
            raise PngNonLu("filtre de rangée inconnu (%d, rangée %d)" % (filtre, y))
        sortie[y * pas:(y + 1) * pas] = ligne
        precedent = ligne
    return bytes(sortie)


def lire_png(octets):
    """Rend (largeur, hauteur, octets RGBA). Lève PngNonLu(motif) sinon."""
    if octets[:8] != SIGNATURE:
        raise PngNonLu("pas une signature PNG")
    pos = 8
    tete = None
    palette = None
    transp = None
    idat = []
    fin = False
    while pos < len(octets):
        if pos + 8 > len(octets):
            raise PngNonLu("bloc tronqué")
        longueur, marque = struct.unpack(">I4s", octets[pos:pos + 8])
        corps = octets[pos + 8:pos + 8 + longueur]
        if len(corps) != longueur or pos + 12 + longueur > len(octets):
            raise PngNonLu("bloc %r tronqué" % marque.decode("latin-1"))
        crc = struct.unpack(">I", octets[pos + 8 + longueur:pos + 12 + longueur])[0]
        if (zlib.crc32(marque + corps) & 0xFFFFFFFF) != crc:
            raise PngNonLu("contrôle CRC en échec sur le bloc %r" % marque.decode("latin-1"))
        pos += 12 + longueur
        if marque == b"IHDR":
            tete = struct.unpack(">IIBBBBB", corps)
        elif marque == b"PLTE":
            palette = corps
        elif marque == b"tRNS":
            if transp is None:
                transp = corps
        elif marque == b"IDAT":
            idat.append(corps)
        elif marque == b"IEND":
            fin = True
            break
    if tete is None:
        raise PngNonLu("pas de bloc IHDR")
    if not fin:
        raise PngNonLu("pas de bloc IEND")
    largeur, hauteur, profondeur, couleur, comp, filtr, entrelace = tete
    if largeur == 0 or hauteur == 0:
        raise PngNonLu("dimensions nulles")
    if profondeur != 8:
        raise PngNonLu("profondeur %d bits (lu : 8 bits)" % profondeur)
    if couleur not in CANAUX:
        raise PngNonLu("type de couleur %d (lus : 0, 2, 3, 4, 6)" % couleur)
    if comp != 0 or filtr != 0:
        raise PngNonLu("compression %d, filtre %d (lus : 0, 0)" % (comp, filtr))
    if entrelace != 0:
        raise PngNonLu("entrelacé Adam7 (lu : non entrelacé)")
    if couleur == 3 and not palette:
        raise PngNonLu("palette absente")
    try:
        brut = zlib.decompress(b"".join(idat))
    except zlib.error as exc:
        raise PngNonLu("données zlib illisibles : %s" % exc)
    bpp = CANAUX[couleur]
    pas = largeur * bpp
    attendu = hauteur * (pas + 1)
    if len(brut) != attendu:
        raise PngNonLu("données décompressées %d octets, attendu %d" % (len(brut), attendu))
    pixels = _depfiltrer(brut, hauteur, pas, bpp)
    total = largeur * hauteur
    if couleur == 6:
        return largeur, hauteur, pixels
    rgba = bytearray(total * 4)
    if couleur == 2:
        rgba[0::4] = pixels[0::3]
        rgba[1::4] = pixels[1::3]
        rgba[2::4] = pixels[2::3]
        rgba[3::4] = b"\xff" * total
    elif couleur == 0:
        rgba[0::4] = pixels
        rgba[1::4] = pixels
        rgba[2::4] = pixels
        rgba[3::4] = b"\xff" * total
    elif couleur == 4:
        rgba[0::4] = pixels[0::2]
        rgba[1::4] = pixels[0::2]
        rgba[2::4] = pixels[0::2]
        rgba[3::4] = pixels[1::2]
    else:
        n = len(palette) // 3
        alphas = bytearray(b"\xff" * n)
        if transp:
            alphas[:len(transp)] = transp[:n]
        if max(pixels) >= n:
            raise PngNonLu("index de palette hors de la palette")
        table = [bytes((palette[i * 3], palette[i * 3 + 1], palette[i * 3 + 2], alphas[i]))
                 for i in range(n)]
        rgba = bytearray(b"".join(table[i] for i in pixels))
    return largeur, hauteur, bytes(rgba)


# --------------------------------------------------------------------------------------
# Mesurer l'image
# --------------------------------------------------------------------------------------

def luminance(rgba):
    """La luminance de chaque pixel (0 noir, 255 blanc), un octet par pixel."""
    return bytes((299 * r + 587 * g + 114 * b) // 1000
                 for r, g, b in zip(rgba[0::4], rgba[1::4], rgba[2::4]))


def teintes_encre(rgba):
    """Rend (total, transparents, teintes) : teintes = {rgb sur 24 bits : pixels d'encre posée}.

    N'est pas de l'encre : un pixel couvert à moitié ou moins, ou plus clair que le blanc de
    la chaîne d'encre (`tools/1472-cover-chain/postprocess-ink.py`, `--white 235`). Le papier
    blanc d'un dessin opaque n'est ainsi pas compté comme une seconde teinte : son défaut est
    l'absence de fond transparent, et c'est lui qui est nommé.
    """
    alphas = rgba[3::4]
    teintes = {}
    for r, g, b, a in zip(rgba[0::4], rgba[1::4], rgba[2::4], alphas):
        if a >= SEUIL_ENCRE and 299 * r + 587 * g + 114 * b < 1000 * BLANC:
            cle = (r << 16) | (g << 8) | b
            teintes[cle] = teintes.get(cle, 0) + 1
    return len(alphas), alphas.count(0), teintes


def angle_de_teinte(couleur):
    """La teinte d'une couleur sur 24 bits : l'angle en degrés (0 à 360), ou None pour un gris.

    La teinte est l'angle du cercle chromatique ; elle ne dit rien de la clarté. Un gris —
    trois composantes égales — n'a pas de teinte : il se compare à part.
    """
    r, g, b = couleur >> 16, (couleur >> 8) & 255, couleur & 255
    maxi, mini = max(r, g, b), min(r, g, b)
    if maxi == mini:
        return None
    ecart = maxi - mini
    if maxi == r:
        return (60.0 * (g - b) / ecart) % 360
    if maxi == g:
        return 60.0 * (b - r) / ecart + 120
    return 60.0 * (r - g) / ecart + 240


def meme_teinte(a, b):
    """Deux couleurs sur 24 bits font-elles une seule encre ?

    Leur teinte s'écarte de `ECART_TEINTE` degrés au plus sur le cercle (360 degrés), quelle que
    soit leur clarté : un trait et son halo clair sont une même encre, le bruit d'encodage non
    plus d'une seconde. Deux gris en font toujours une ; un gris et une couleur, jamais : un
    gris n'a pas de teinte, il se compare à part.
    """
    ha, hb = angle_de_teinte(a), angle_de_teinte(b)
    if ha is None or hb is None:
        return ha is None and hb is None
    ecart = abs(ha - hb)
    return min(ecart, 360 - ecart) <= ECART_TEINTE


def teinte_dominante(teintes):
    """Rend (couleur sur 24 bits, part hors teinte, [(couleur, pixels)]) : la teinte la plus posée.

    Sont de cette teinte les couleurs dont la teinte (l'angle, en degrés) s'écarte de celle de la
    dominante de `ECART_TEINTE` degrés au plus, quelle que soit leur clarté : le halo clair le
    long des traits est de la même encre, et le bruit d'encodage ne fait pas une seconde teinte.
    Les gris, qui n'ont pas de teinte, se comparent entre eux, à part : un gris est de la même
    encre qu'un gris, jamais d'une couleur. La chaîne d'encre pose UNE couleur, exacte ; une
    plaque passée par un encodeur qui l'altère n'a pas pour autant deux encres. `part hors
    teinte` est la part de l'encre posée qui s'écarte de la dominante ; la liste nomme les trois
    principales couleurs écartées.
    """
    total = sum(teintes.values())
    if not total:
        return None, 0.0, []
    couleur = max(teintes, key=teintes.get)
    hors = {}
    for c, n in teintes.items():
        if not meme_teinte(c, couleur):
            hors[c] = n
    principales = sorted(hors.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return couleur, sum(hors.values()) / total, principales


def empreinte_de(encre, largeur, hauteur):
    """L'empreinte de l'encre, 64 bits (dHash 8 x 8) : deux cellules voisines se comparent."""
    bits = 0
    for r in range(8):
        y0, y1 = r * hauteur // 8, (r + 1) * hauteur // 8
        cellules = []
        for c in range(9):
            x0, x1 = c * largeur // 9, (c + 1) * largeur // 9
            s = 0
            for y in range(y0, y1):
                s += sum(encre[y * largeur + x0:y * largeur + x1])
            cellules.append(s)
        for c in range(8):
            bits = (bits << 1) | (cellules[c] > cellules[c + 1])
    return bits


def distance(a, b):
    """La distance de deux empreintes : le nombre de bits qui diffèrent."""
    return bin(a ^ b).count("1")


# --------------------------------------------------------------------------------------
# Voir le texte
# --------------------------------------------------------------------------------------

def _reduire(valeurs, largeur, hauteur, largeur_m, hauteur_m, k, seuil, encre_claire):
    """Réduit les valeurs par blocs de k x k : le masque de l'encre."""
    masque = bytearray(largeur_m * hauteur_m)
    pos = 0
    for ym in range(hauteur_m):
        somme = None
        for d in range(k):
            base = (ym * k + d) * largeur
            rang = [sum(valeurs[base + x * k:base + (x + 1) * k]) for x in range(largeur_m)]
            somme = rang if somme is None else [a + b for a, b in zip(somme, rang)]
        for s in somme:
            masque[pos] = 1 if ((s >= seuil) == encre_claire) else 0
            pos += 1
    return masque


def masque_encre(alphas, luminances, largeur, hauteur):
    """Rend (masque, largeur_m, hauteur_m) : octets 0/1, 1 là où il y a de l'encre.

    Un pixel est de l'encre quand il est couvert (`SEUIL_ENCRE`) et plus sombre que le blanc
    (`BLANC`) : le papier blanc d'un dessin opaque n'en est pas, ni le trait tout à fait
    transparent. Le côté long est réduit à `COTE_MASQUE` au plus ; un bloc compte comme de
    l'encre dès la moitié de ses pixels. Si rien n'est ainsi de l'encre, le trait est clair sur
    fond sombre : l'encre est alors ce qui est couvert et clair.
    """
    couverture = alphas.translate(bytes(1 if a >= SEUIL_ENCRE else 0 for a in range(256)))
    sombre = bytes(1 if l < BLANC else 0 for l in luminances)
    valeurs = bytes(c & s for c, s in zip(couverture, sombre))
    k = max(1, -(-max(largeur, hauteur) // COTE_MASQUE))
    largeur_m, hauteur_m = largeur // k, hauteur // k
    if k == 1:
        masque = bytearray(valeurs)
    else:
        masque = _reduire(valeurs, largeur, hauteur, largeur_m, hauteur_m, k,
                          (k * k + 1) // 2, True)
    if not any(masque):
        clair = bytes(c & (1 - s) for c, s in zip(couverture, sombre))
        if k == 1:
            masque = bytearray(clair)
        else:
            masque = _reduire(clair, largeur, hauteur, largeur_m, hauteur_m, k,
                              (k * k + 1) // 2, True)
    return bytes(masque), largeur_m, hauteur_m


def _racine(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def _etiquettes(masque, largeur, hauteur, valeur, stricte):
    """Les runs d'une valeur du masque, étiquetés par composante connexe.

    Rend (runs, parent, boites) : `runs` = [(x0, fin, y, étiquette)] dans l'ordre de lecture,
    `parent` = les liens d'union, `boites` = {racine : [x0, y0, x1, y1, aire]}. `stricte` :
    deux runs qui ne se touchent que par un coin restent séparés (reconnexion 4) ; sinon ils
    sont unis (reconnexion 8).
    """
    parent = []
    runs = []
    precedent = []
    cherche = bytes((valeur,))
    autre = bytes((1 - valeur,))
    for y in range(hauteur):
        ligne = masque[y * largeur:(y + 1) * largeur]
        courant = []
        j = 0
        x = ligne.find(cherche)
        while x >= 0:
            fin = ligne.find(autre, x)
            if fin < 0:
                fin = largeur
            while j < len(precedent) and precedent[j][1] < x:
                j += 1
            racines = []
            jj = j
            while jj < len(precedent) and precedent[jj][0] < fin:
                if not stricte or precedent[jj][1] > x:
                    racines.append(_racine(parent, precedent[jj][2]))
                jj += 1
            if racines:
                etiquette = min(racines)
                for r in racines:
                    if r != etiquette:
                        parent[r] = etiquette
            else:
                etiquette = len(parent)
                parent.append(etiquette)
            courant.append((x, fin, etiquette))
            x = ligne.find(cherche, fin)
        for run in courant:
            runs.append((run[0], run[1], y, run[2]))
        precedent = courant
    boites = {}
    for x0, x1, y, e in runs:
        r = _racine(parent, e)
        b = boites.get(r)
        if b is None:
            boites[r] = [x0, y, x1, y + 1, x1 - x0]
        else:
            if x0 < b[0]:
                b[0] = x0
            if x1 > b[2]:
                b[2] = x1
            if y + 1 > b[3]:
                b[3] = y + 1
            b[4] += x1 - x0
    return runs, parent, boites


def signes(masque, largeur, hauteur):
    """Rend [(x0, y0, x1, y1, aire, trous)] : les composantes de l'encre, avec leurs trous.

    Un trou est une composante du fond (reconnexion 4 : une diagonale d'encre ne ferme pas le
    fond) qui ne touche aucun bord du masque. Il est compté pour le signe qui passe juste
    au-dessus de son coin haut gauche : un « a », un « e », un « o » en porte, une hachure,
    un trait ou une figure pleine non.
    """
    runs_encre, parent_encre, boites_encre = _etiquettes(masque, largeur, hauteur, 1, False)
    runs_fond, parent_fond, boites_fond = _etiquettes(masque, largeur, hauteur, 0, True)
    encre_par_ligne = [[] for _ in range(hauteur)]
    for x0, fin, y, e in runs_encre:
        encre_par_ligne[y].append((x0, fin, e))
    premier = {}
    for x0, fin, y, e in runs_fond:
        r = _racine(parent_fond, e)
        if r not in premier:
            premier[r] = (x0, y)
    trous = {}
    for r, (x, y) in premier.items():
        b = boites_fond[r]
        if b[0] == 0 or b[1] == 0 or b[2] >= largeur or b[3] >= hauteur:
            continue  # ce fond touche le bord du masque : ce n'est pas un trou
        rangee = encre_par_ligne[y - 1]
        i = bisect.bisect_right(rangee, (x, largeur + 1, 0)) - 1
        if i >= 0 and rangee[i][0] <= x < rangee[i][1]:
            racine = _racine(parent_encre, rangee[i][2])
            trous[racine] = trous.get(racine, 0) + 1
    return [(b[0], b[1], b[2], b[3], b[4], trous.get(r, 0))
            for r, b in boites_encre.items()]


def _groupe_de_base(chaine):
    """Le plus grand groupe de signes alignés sur une même base : (n, base, hauteur, x0, x1)."""
    hauteurs = sorted(s[4] for s in chaine)
    h_med = hauteurs[len(hauteurs) // 2]
    tol = max(1, h_med // 8)
    bases = sorted(s[3] for s in chaine)
    meilleur = None
    for b in bases:
        groupe = [s for s in chaine if b <= s[3] <= b + 2 * tol]
        if meilleur is None or len(groupe) > len(meilleur):
            meilleur = groupe
    if not meilleur:
        return None
    groupe = meilleur
    hauteurs = sorted(s[4] for s in groupe)
    h_med = hauteurs[len(hauteurs) // 2]
    bases = sorted(s[3] for s in groupe)
    base = bases[len(bases) // 2]
    x0 = min(s[0] for s in groupe)
    x1 = max(s[2] for s in groupe)
    return len(groupe), base, h_med, x0, x1, groupe


def lignes_de_texte(boites, cote):
    """Rend les lignes de texte vues parmi les signes (les composantes de l'encre).

    Une ligne : des signes de même hauteur, voisins, alignés sur une même base, au moins
    `SIGNES_MIN`. Pour n'être ni une rangée de traits ni une rangée de figures, elle porte au
    moins un trou (le contre d'un « a », d'un « e », d'un « o ») et son signe le plus large
    dépasse d'un quart (`VARIETE`) son signe le plus étroit.
    """
    h_min = max(HAUTEUR_MIN_PX, HAUTEUR_MIN * cote // 100)
    h_max = max(h_min + 1, HAUTEUR_MAX * cote // 100)
    candidats = []
    for x0, y0, x1, y1, aire, trous in boites:
        h = y1 - y0
        l = x1 - x0
        if h_min <= h <= h_max and l <= LARGEUR_SIGNE * h:
            candidats.append((x0, y0, x1, y1, h, trous))
    candidats.sort()
    ouvertes = []
    fermees = []
    for signe in candidats:
        x0, y0, x1, y1, h, _ = signe
        portee = ECART * max(h, h_max)
        encore = []
        for chaine in ouvertes:
            dx1 = chaine[-1][2]
            if dx1 + portee < x0:
                fermees.append(chaine)
                continue
            encore.append(chaine)
        ouvertes = encore
        meilleure = None
        ecart_min = None
        for chaine in ouvertes:
            dx0, dy0, dx1, dy1, dh, _ = chaine[-1]
            ecart = max(0, x0 - dx1)
            if ecart > ECART * max(h, dh):
                continue
            if min(y1, dy1) - max(y0, dy0) < CHEVAUCHEMENT * min(h, dh):
                continue
            if meilleure is None or ecart < ecart_min:
                meilleure, ecart_min = chaine, ecart
        if meilleure is None:
            ouvertes.append([signe])
        else:
            meilleure.append(signe)
    lignes = []
    for chaine in fermees + ouvertes:
        groupe = _groupe_de_base(chaine)
        if groupe is None:
            continue
        n_base, base, h_med, x0, x1, membres = groupe
        if n_base < SIGNES_MIN:
            continue
        hauteurs = sorted(s[4] for s in membres)
        h_groupe = hauteurs[len(hauteurs) // 2]
        toler = max(1, h_groupe // 5)
        semblables = sum(1 for s in membres if abs(s[4] - h_groupe) <= toler)
        if semblables < UNIFORMITE * n_base:
            continue
        trous = sum(1 for s in membres if s[5] > 0)
        largeurs = sorted(s[2] - s[0] for s in membres)
        if trous < 1 or largeurs[-1] < VARIETE * largeurs[0]:
            continue
        lignes.append({"signes": n_base, "hauteur": h_groupe, "base": base,
                       "x0": x0, "x1": x1, "trous": trous,
                       "largeurs": (largeurs[0], largeurs[-1])})
    lignes.sort(key=lambda l: (l["base"], l["x0"]))
    return lignes


# --------------------------------------------------------------------------------------
# Le dépôt : les fiches et les images
# --------------------------------------------------------------------------------------

def ordre_chemin(chemin):
    """La clé de tri d'un chemin de l'arbre : 2 avant 10, `x.alt` après `x`."""
    return tuple((0, int(m), "") if m.isdigit() else (1, 0, m) for m in chemin.split("."))


def lire_fiches(depot):
    """Les fiches du CSV des sophismes, dans l'ordre du fichier."""
    chemin = os.path.join(depot, *CSV_FICHES.split("/"))
    if not os.path.isfile(chemin):
        raise Erreur("le CSV des sophismes est absent : %s" % CSV_FICHES)
    with open(chemin, "rb") as f:
        brut = f.read()
    lecteur = csv.reader(io.StringIO(brut.decode("utf-8-sig"), newline=""))
    try:
        en_tete = next(lecteur)
    except StopIteration:
        raise Erreur("le CSV des sophismes est vide : %s" % CSV_FICHES)
    index = {nom: i for i, nom in enumerate(en_tete)}
    manquantes = [nom for nom in COLONNES_LUES if nom not in index]
    if manquantes:
        raise Erreur("le CSV des sophismes n'a pas les colonnes %s"
                     % ", ".join("« %s »" % m for m in manquantes))
    fiches = []
    for rang in lecteur:
        if not rang:
            continue
        fiche = {}
        for nom in COLONNES_LUES:
            i = index[nom]
            fiche[nom] = rang[i] if i < len(rang) else ""
        fiche["profondeur"] = fiche["path"].count(".") + 1 if fiche["path"] else 0
        fiches.append(fiche)
    return fiches


class Depot(object):
    """Les fiches du CSV et les images du dossier, lues au moment de l'appel."""

    def __init__(self, depot, dossier=DOSSIER_IMAGES):
        self.racine = depot
        self.dossier_relatif = dossier
        self.dossier = os.path.join(depot, *dossier.split("/"))
        self.fiches = lire_fiches(depot)
        self.par_chemin = {}
        for fiche in self.fiches:
            self.par_chemin.setdefault(fiche["path"], []).append(fiche)
        if not os.path.isdir(self.dossier):
            raise Erreur("le dossier des illustrations est absent : %s" % dossier)
        self.images = sorted((n for n in os.listdir(self.dossier)
                              if n.lower().endswith(".png")),
                             key=lambda n: ordre_chemin(n[:-4]))
        self.tiges = set(n[:-4] for n in self.images)

    def sans_image(self):
        """Les fiches sans illustration, la racine exceptée."""
        return [f for f in self.fiches
                if f["path"] != RACINE_ARBRE and f["path"] not in self.tiges]

    def images_sans_fiche(self):
        """Les images dont aucun chemin du CSV ne porte le nom."""
        return [n for n in self.images if n[:-4] not in self.par_chemin]

    def identiques(self):
        """Les paires d'images identiques octet pour octet : (nom, nom)."""
        par_somme = {}
        for nom in self.images:
            with open(os.path.join(self.dossier, nom), "rb") as f:
                somme = hashlib.sha256(f.read()).hexdigest()
            par_somme.setdefault(somme, []).append(nom)
        paires = []
        for noms in par_somme.values():
            if len(noms) > 1:
                for i in range(len(noms)):
                    for j in range(i + 1, len(noms)):
                        paires.append((noms[i], noms[j]))
        return sorted(paires)

    def rel(self, nom):
        """Le chemin du fichier dans le dépôt, en `/`."""
        return "%s/%s" % (self.dossier_relatif, nom)


def _ecrire_sortie(lignes, chemin):
    """Écrit des lignes de texte (une chaîne par ligne) dans un fichier ou sur la sortie."""
    if chemin:
        with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
            f.write("\r\n".join(lignes) + "\r\n")
    else:
        for ligne in lignes:
            sys.stdout.write(ligne + "\n")


def _s(n, singulier, pluriel=None):
    """Le mot accordé à son nombre : « 1 paire », « 2 paires »."""
    return singulier if n == 1 else (pluriel or singulier + "s")


# --------------------------------------------------------------------------------------
# La commande « liste »
# --------------------------------------------------------------------------------------

def _palier(profondeur):
    for bas, haut, nom in PALIERS:
        if bas <= profondeur <= haut:
            return nom
    return PALIERS[-1][2]


def commande_liste(args):
    depot = Depot(args.depot)
    sans = depot.sans_image()
    avec = [f for f in depot.fiches if f["path"] in depot.tiges]
    orphelines = depot.images_sans_fiche()
    paires = depot.identiques()

    if args.lot:
        racine = args.lot
        if racine not in depot.par_chemin:
            raise Erreur("« %s » n'est pas un chemin de fiche dans le CSV" % racine)
        prefixe = racine + "."
        candidates = [f for f in sans
                      if f["path"] == racine or f["path"].startswith(prefixe)]
        if args.apres:
            if args.apres not in [f["path"] for f in candidates]:
                raise Erreur("« %s » n'est pas une fiche sans image sous « %s »"
                             % (args.apres, racine))
            candidates = [f for f in candidates
                          if ordre_chemin(f["path"]) > ordre_chemin(args.apres)]
        lot = candidates[:args.taille]
        selection = lot
    else:
        if args.apres:
            raise Erreur("« --apres » ne se dit que avec « --lot »")
        selection = sans

    if args.format == "texte":
        lignes = []
        lignes.append("FICHES : %d · AVEC LEUR IMAGE : %d · SANS IMAGE : %d · À ILLUSTRER : %d"
                      % (len(depot.fiches), len(avec), len(sans) + 1, len(sans)))
        lignes.append("LA RACINE « %s » EST HORS LISTE (les oiseaux du dos des cartes, #2863)"
                      % RACINE_ARBRE)
        lignes.append("IMAGES SANS FICHE : %d%s"
                      % (len(orphelines),
                         (" — " + ", ".join(orphelines)) if orphelines else ""))
        if paires:
            lignes.append("IMAGES IDENTIQUES OCTET POUR OCTET : %d %s%s"
                          % (len(paires), _s(len(paires), "paire"),
                             (" — " + " ; ".join("%s = %s" % p for p in paires)) if paires else ""))
        lignes.append("NIVEAU DANS L'ARBRE | SANS IMAGE | SUR")
        table = {}
        for fiche in depot.fiches:
            if fiche["path"] == RACINE_ARBRE:
                continue
            nom = _palier(fiche["profondeur"])
            sur, sans_image = table.get(nom, (0, 0))
            table[nom] = (sur + 1, sans_image + (0 if fiche["path"] in depot.tiges else 1))
        for _, _, nom in PALIERS:
            sur, sans_image = table.get(nom, (0, 0))
            lignes.append("%s | %d | %d" % (nom, sans_image, sur))
        if args.lot:
            restants = len(candidates) - len(lot)
            if not lot:
                lignes.append("LOT SOUS « %s » : aucune fiche sans image%s"
                              % (args.lot, (" après « %s »" % args.apres) if args.apres else ""))
            else:
                lignes.append("LOT SOUS « %s » : %d %s, de %s à %s%s"
                              % (args.lot, len(lot), _s(len(lot), "fiche"), lot[0]["path"],
                                 lot[-1]["path"],
                                 (" — %d %s, reprendre avec --apres %s"
                                  % (restants, _s(restants, "reste", "restent"),
                                     lot[-1]["path"])) if restants else ""))
        lignes.append("chemin\tclé\tcarte\tnom\texemple")
        for fiche in selection:
            lignes.append("\t".join([
                fiche["path"], fiche["PK"], fiche["carte"].strip() or "non",
                fiche["text_fr"], fiche["example_fr"] if args.lot else ""]))
        _ecrire_sortie(lignes, args.out)
    else:
        sortie = io.StringIO()
        redacteur = csv.writer(sortie, lineterminator="\r\n")
        redacteur.writerow(["chemin", "clé", "profondeur", "carte", "nom", "nom_vulgarisé",
                            "exemple"])
        for fiche in selection:
            # La colonne « carte » dit sa valeur au CSV (1, 2, ou vide : la fiche n'est pas
            # une carte du deck) : elle n'est jamais transformée.
            redacteur.writerow([fiche["path"], fiche["PK"], fiche["profondeur"],
                                fiche["carte"].strip(),
                                fiche["text_fr"], fiche["nom_vulgarisé"], fiche["example_fr"]])
        if args.out:
            with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
                f.write(sortie.getvalue())
        else:
            sys.stdout.write(sortie.getvalue())
    return 0


# --------------------------------------------------------------------------------------
# La commande « manifeste »
# --------------------------------------------------------------------------------------

def lire_manifeste(chemin):
    """Rend (en_tete, rangées). Lève Erreur si le manifeste n'est pas lisible."""
    if not os.path.isfile(chemin):
        return None, []
    with open(chemin, "rb") as f:
        brut = f.read()
    try:
        texte = brut.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise Erreur("le manifeste n'est pas de l'UTF-8 : %s" % exc)
    rangées = [r for r in csv.reader(io.StringIO(texte, newline="")) if r]
    if not rangées:
        return None, []
    return rangées[0], rangées[1:]


def _nom_du_fichier(cellule):
    """Le nom d'un fichier dans une cellule « fichier » : le dernier membre du chemin."""
    return cellule.strip().replace("\\", "/").rsplit("/", 1)[-1]


def _lignes_du_manifeste(rangées):
    """Les lignes du manifeste, indexées par nom de fichier ; les doublons sont nommés."""
    lignes = {}
    doublons = []
    for numero, rang in enumerate(rangées, 2):
        nom = _nom_du_fichier(rang[0]) if rang else ""
        if nom in lignes:
            doublons.append("ligne %d (%s) : deux lignes pour la même image" % (numero, nom))
            continue
        lignes[nom] = (numero, rang)
    return lignes, doublons


def commande_manifeste(args):
    depot = Depot(args.depot)
    chemin = args.manifeste or os.path.join(args.depot, *MANIFESTE.split("/"))
    en_tete, rangées = lire_manifeste(chemin)
    if args.ecrire:
        return _manifeste_ecrire(depot, chemin, en_tete, rangées)
    return _manifeste_verifier(depot, chemin, en_tete, rangées, args.strict)


def _manifeste_ecrire(depot, chemin, en_tete, rangées):
    if en_tete is not None and en_tete != COLONNES:
        raise Erreur("le manifeste a un autre en-tête (%r) : ne pas le réécrire, le corriger"
                     % (en_tete,))
    lignes, doublons = _lignes_du_manifeste(rangées)
    if doublons:
        raise Erreur("le manifeste cite deux fois une image (%s) : corriger d'abord"
                     % " ; ".join(doublons))
    absentes = [lignes[nom][1][0] for nom in lignes if nom not in depot.images]
    if absentes:
        raise Erreur("le manifeste cite %d %s du dossier (%s) : retirer la "
                     "ligne à la main, elle dit pourquoi l'image est partie"
                     % (len(absentes), _s(len(absentes), "image absente", "images absentes"),
                        ", ".join(absentes[:5])))
    nouvelles = []
    contenu = []
    for nom in depot.images:
        if nom in lignes:
            numero, rang = lignes[nom]
            rang = list(rang) + [""] * (len(COLONNES) - len(rang))
            rang[0] = depot.rel(nom)
            contenu.append(rang[:len(COLONNES)])
        else:
            cle = depot.par_chemin[nom[:-4]][0]["PK"] if nom[:-4] in depot.par_chemin else ""
            contenu.append([depot.rel(nom), cle, "", "", "", "", "", ""])
            nouvelles.append(nom)
    sortie = io.StringIO()
    redacteur = csv.writer(sortie, lineterminator="\r\n")
    redacteur.writerow(COLONNES)
    for rang in contenu:
        redacteur.writerow(rang)
    dossier = os.path.dirname(chemin)
    if dossier and not os.path.isdir(dossier):
        os.makedirs(dossier)
    temporaire = chemin + ".tmp"
    with open(temporaire, "wb") as f:
        f.write(b"\xef\xbb\xbf")
        f.write(sortie.getvalue().encode("utf-8"))
    os.replace(temporaire, chemin)
    sys.stdout.write("MANIFESTE ÉCRIT : %s — %d %s, dont %d %s\n"
                     % (os.path.relpath(chemin, depot.racine).replace("\\", "/"),
                        len(contenu), _s(len(contenu), "ligne"),
                        len(nouvelles), _s(len(nouvelles), "nouvelle vide", "nouvelles vides")))
    for nom in nouvelles:
        sys.stdout.write("  à COMPLÉTER : %s (origine, licence, consigne, date, choix)\n"
                         % depot.rel(nom))
    return 0


def _manifeste_verifier(depot, chemin, en_tete, rangées, strict):
    fautes = []
    a_completer = []
    if en_tete is None:
        fautes.append("le manifeste est absent ou vide : %s"
                      % os.path.relpath(chemin, depot.racine).replace("\\", "/"))
    elif en_tete != COLONNES:
        fautes.append("en-tête %r au lieu de %r" % (en_tete, COLONNES))
    lignes, doublons = _lignes_du_manifeste(rangées)
    vues = set()
    aujourdhui = datetime.date.today()
    vides_paquet = dict((c, 0) for c in CHAMPS)
    sans_paquet = 0
    for nom in sorted(lignes, key=lambda n: ordre_chemin(n[:-4] if n.endswith(".png") else n)):
        numero, rang = lignes[nom]
        where = "ligne %d (%s)" % (numero, nom or "sans nom de fichier")
        if len(rang) != len(COLONNES):
            fautes.append("%s : %d cellules au lieu de %d" % (where, len(rang), len(COLONNES)))
            continue
        fiche = dict(zip(COLONNES, rang))
        if not nom:
            fautes.append("%s : le fichier n'est pas nommé" % where)
            continue
        vues.add(nom)
        if not nom.endswith(".png"):
            fautes.append("%s : le fichier ne porte pas l'extension .png" % where)
            continue
        if nom not in depot.images:
            fautes.append("%s : l'image n'est plus dans le dossier %s"
                          % (where, depot.dossier_relatif))
            continue
        attendu = depot.rel(nom)
        if fiche["fichier"] != attendu:
            fautes.append("%s : le fichier est écrit « %s » au lieu de « %s »"
                          % (where, fiche["fichier"], attendu))
        chemin_fiche = nom[:-4]
        fiches = depot.par_chemin.get(chemin_fiche, [])
        if len(fiches) > 1:
            fautes.append("%s : le chemin « %s » est porté par %d fiches du CSV"
                          % (where, chemin_fiche, len(fiches)))
        elif not fiches:
            if fiche["clé"]:
                fautes.append("%s : la clé « %s » ne porte aucune fiche du CSV"
                              % (where, fiche["clé"]))
        else:
            if fiche["clé"] != fiches[0]["PK"]:
                fautes.append("%s : la clé est « %s » au lieu de « %s »"
                              % (where, fiche["clé"], fiches[0]["PK"]))
        origine = fiche["origine"]
        if not origine:
            fautes.append("%s : l'origine n'est pas renseignée" % where)
        elif origine not in ORIGINES:
            fautes.append("%s : l'origine « %s » n'est pas du vocabulaire (%s)"
                          % (where, origine, ", ".join(ORIGINES)))
        choix = fiche["choix"].strip()
        if choix and choix.split()[0] != CHOIX_RETENU:
            fautes.append("%s : le choix « %s » n'est pas « %s » : une proposition écartée "
                          "reste hors du dépôt" % (where, choix, CHOIX_RETENU))
        date = fiche["date"].strip()
        if date:
            try:
                d = datetime.date.fromisoformat(date)
            except ValueError:
                fautes.append("%s : la date « %s » n'est pas une date ISO (AAAA-MM-JJ)"
                              % (where, date))
            else:
                if d > aujourdhui:
                    fautes.append("%s : la date « %s » est dans le futur" % (where, date))
        vides = [c for c in EXIGES.get(origine, ()) if not fiche[c].strip()]
        if vides:
            fautes.append("%s : %s vide(s) pour une origine « %s »"
                          % (where, ", ".join("« %s »" % v for v in vides), origine))
        elif not fiches:
            # Une image sans fiche : A01-32 la rattache ; ses champs se complètent ensuite.
            vides = [c for c in CHAMPS if not fiche[c].strip()]
            a_completer.append("%s : image sans fiche (A01-32 doit la rattacher)%s"
                               % (where, (" ; %s vide(s)"
                                          % ", ".join("« %s »" % v for v in vides))
                                  if vides else ""))
        elif origine == "inconnue":
            vides = [c for c in CHAMPS if not fiche[c].strip()]
            if vides:
                a_completer.append("%s : %s vide(s) — origine « inconnue »"
                                   % (where, ", ".join("« %s »" % v for v in vides)))
        elif origine == "paquet imprimé":
            sans_paquet += 1
            for c in CHAMPS:
                if not fiche[c].strip():
                    vides_paquet[c] += 1
    manques = [(c, n) for c, n in vides_paquet.items() if n]
    if manques:
        a_completer.append("paquet imprimé, %d %s : %s"
                           % (sans_paquet, _s(sans_paquet, "ligne"),
                              ", ".join("%d sans %s" % (n, c) for c, n in manques)))
    for nom in depot.images:
        if nom not in vues:
            fautes.append("%s : image du dossier sans ligne au manifeste" % depot.rel(nom))
    fautes.extend(doublons)
    if strict:
        fautes.extend(a_completer)
        a_completer = []
    for faute in fautes:
        sys.stdout.write("FAUTE %s\n" % faute)
    for ligne in a_completer:
        sys.stdout.write("À COMPLÉTER %s\n" % ligne)
    sys.stdout.write("MANIFESTE : %s — %d %s, %d %s, %d à compléter\n"
                     % (os.path.relpath(chemin, depot.racine).replace("\\", "/"),
                        len(lignes), _s(len(lignes), "ligne"),
                        len(fautes), _s(len(fautes), "faute"), len(a_completer)))
    return 1 if fautes else 0


# --------------------------------------------------------------------------------------
# La commande « tri »
# --------------------------------------------------------------------------------------

def _refus_dimensions(largeur, hauteur, poids):
    refus = []
    cote = max(largeur, hauteur)
    if cote < COTE_AFFICHE:
        refus.append({"defaut": "dimensions",
                      "preuve": "%d × %d px : grand côté %d, en dessous de %d "
                                "(deux fois le côté affiché sur le site)"
                                % (largeur, hauteur, cote, COTE_AFFICHE)})
    if poids > POIDS_MAX:
        refus.append({"defaut": "dimensions",
                      "preuve": "%d octets, au-dessus de %d (un blob plus gros casse la CI)"
                                % (poids, POIDS_MAX)})
    return refus


def _refus_encre(total, transparents, teintes):
    refus = []
    part_vide = transparents / total if total else 0.0
    dominante, part_hors, autres = teinte_dominante(teintes)
    if dominante is not None and part_hors > PART_HORS_TEINTE:
        detail = ", ".join("#%06x %d px" % (rgb, n) for rgb, n in autres)
        refus.append({"defaut": "encre",
                      "preuve": "%.1f %% de l'encre posée hors de la teinte dominante #%06x "
                                "(au plus %.0f %% admis, écart toléré %d degrés de teinte) ; "
                                "les couleurs hors teinte les plus posées : %s : "
                                "l'encre doit être d'une seule teinte"
                                % (100 * part_hors, dominante, 100 * PART_HORS_TEINTE,
                                   ECART_TEINTE, detail)})
    if part_vide < PART_VIDE_MIN:
        refus.append({"defaut": "encre",
                      "preuve": "fond transparent : %.1f %% de pixels transparents, en dessous "
                                "de %.0f %%" % (100 * part_vide, 100 * PART_VIDE_MIN)})
    return refus


def _refus_texte(alphas, luminances, largeur, hauteur):
    masque, lm, hm = masque_encre(alphas, luminances, largeur, hauteur)
    lignes = lignes_de_texte(signes(masque, lm, hm), max(lm, hm))
    if not lignes:
        return []
    ligne = lignes[0]
    return [{"defaut": "texte",
             "preuve": "%d %s de texte ; la première : %d %s de %d px alignés sur la base y=%d, "
                       "de x=%d à x=%d, %d au trou, de %d à %d px de large"
                       % (len(lignes), _s(len(lignes), "ligne"), ligne["signes"],
                          _s(ligne["signes"], "signe"), ligne["hauteur"], ligne["base"],
                          ligne["x0"], ligne["x1"], ligne["trous"],
                          ligne["largeurs"][0], ligne["largeurs"][1])}]


def _empreinte_fichier(chemin):
    """L'empreinte de l'encre d'un fichier PNG, ou None s'il n'est pas lisible."""
    with open(chemin, "rb") as f:
        octets = f.read()
    largeur, hauteur, rgba = lire_png(octets)
    lum = luminance(rgba)
    encre = [a * (255 - l) for a, l in zip(rgba[3::4], lum)]
    return empreinte_de(encre, largeur, hauteur)


def commande_tri(args):
    dossier = args.dossier
    if not os.path.isdir(dossier):
        raise Erreur("le dossier à trier n'existe pas : %s" % dossier)
    noms = sorted((n for n in os.listdir(dossier) if n.lower().endswith(".png")),
                  key=lambda n: ordre_chemin(n[:-4]))
    if not noms:
        raise Erreur("le dossier à trier ne contient aucune image : %s" % dossier)
    rapports = []
    empreintes = {}
    for nom in noms:
        chemin = os.path.join(dossier, nom)
        with open(chemin, "rb") as f:
            octets = f.read()
        rapport = {"fichier": nom, "octets": len(octets)}
        try:
            largeur, hauteur, rgba = lire_png(octets)
        except PngNonLu as exc:
            rapport["refus"] = [{"defaut": "illisible", "preuve": exc.motif}]
            rapports.append(rapport)
            continue
        rapport["largeur"] = largeur
        rapport["hauteur"] = hauteur
        lum = luminance(rgba)
        alphas = rgba[3::4]
        total, transparents, teintes = teintes_encre(rgba)
        dominante, part_hors, _ = teinte_dominante(teintes)
        rapport["teinte"] = None if dominante is None else "#%06x" % dominante
        rapport["part_hors_teinte"] = round(part_hors, 4)
        rapport["part_transparente"] = round(transparents / total, 4) if total else 0.0
        refus = []
        refus.extend(_refus_dimensions(largeur, hauteur, len(octets)))
        refus.extend(_refus_encre(total, transparents, teintes))
        refus.extend(_refus_texte(alphas, lum, largeur, hauteur))
        rapport["refus"] = refus
        encre = [a * (255 - l) for a, l in zip(alphas, lum)]
        empreintes[nom] = empreinte_de(encre, largeur, hauteur)
        rapports.append(rapport)

    # La copie d'une référence, puis le doublon dans le dossier lui-même.
    references = []
    if not args.pas_de_references:
        dossier_ref = args.references or os.path.join(args.depot, *DOSSIER_IMAGES.split("/"))
        if not os.path.isdir(dossier_ref):
            raise Erreur("le dossier des références n'existe pas : %s" % dossier_ref)
        for nom in sorted(os.listdir(dossier_ref)):
            if not nom.lower().endswith(".png"):
                continue
            chemin = os.path.join(dossier_ref, nom)
            try:
                references.append((nom, _empreinte_fichier(chemin)))
            except PngNonLu as exc:
                raise Erreur("une référence n'est pas lisible : %s (%s)" % (nom, exc.motif))
    par_rapport = dict((r["fichier"], r) for r in rapports)
    for nom, empreinte in sorted(empreintes.items()):
        rapport = par_rapport[nom]
        for nom_ref, empreinte_ref in references:
            d = distance(empreinte, empreinte_ref)
            if d <= SEUIL_MEME:
                rapport["refus"].append(
                    {"defaut": "copie",
                     "preuve": "même image que la référence %s (distance %d sur 64, "
                               "au plus %d)" % (nom_ref, d, SEUIL_MEME)})
                break
    deja = []
    for nom in sorted(empreintes, key=lambda n: ordre_chemin(n[:-4])):
        empreinte = empreintes[nom]
        for nom_deja, empreinte_deja in deja:
            d = distance(empreinte, empreinte_deja)
            if d <= SEUIL_MEME:
                par_rapport[nom]["refus"].append(
                    {"defaut": "doublon",
                     "preuve": "même image que %s (distance %d sur 64, au plus %d)"
                               % (nom_deja, d, SEUIL_MEME)})
                break
        deja.append((nom, empreinte))

    refuses = 0
    for rapport in rapports:
        if rapport["refus"]:
            refuses += 1
            for refus in rapport["refus"]:
                sys.stdout.write("REFUS %s : %s — %s\n"
                                 % (rapport["fichier"], refus["defaut"], refus["preuve"]))
        else:
            sys.stdout.write("ACCEPTE %s — %d × %d, encre %s (%.1f %% hors teinte), "
                             "fond transparent %.1f %%\n"
                             % (rapport["fichier"], rapport.get("largeur", 0),
                                rapport.get("hauteur", 0), rapport.get("teinte"),
                                100 * rapport.get("part_hors_teinte", 0.0),
                                100 * rapport.get("part_transparente", 0.0)))
    acceptes = len(rapports) - refuses
    sys.stdout.write("TRI : %d %s, %d %s, %d %s (seuil « même image » : %d sur 64)\n"
                     % (len(rapports), _s(len(rapports), "fichier"), acceptes,
                        _s(acceptes, "accepté"), refuses, _s(refuses, "refusé"), SEUIL_MEME))
    if args.rapport:
        with open(args.rapport, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"seuil_meme": SEUIL_MEME, "fichiers": rapports}, f,
                      ensure_ascii=False, indent=1)
    return 2 if refuses else 0


# --------------------------------------------------------------------------------------

class Analyseur(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        raise Erreur(message)


def main(argv=None):
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    analyseur = Analyseur(description="La liste, le manifeste et le tri des illustrations (#2864).")
    analyseur.add_argument("--depot", default=RACINE,
                           help="racine du dépôt (défaut : le dossier qui porte tools/)")
    sous = analyseur.add_subparsers(dest="commande")
    sous.required = True

    p_liste = sous.add_parser("liste", help="les fiches sans illustration, et les lots")
    p_liste.add_argument("--format", choices=("texte", "csv"), default="texte")
    p_liste.add_argument("--lot", help="un chemin de l'arbre : une trentaine de fiches voisines")
    p_liste.add_argument("--apres", help="reprendre après ce chemin")
    p_liste.add_argument("--taille", type=int, default=30, help="taille d'un lot (défaut : 30)")
    p_liste.add_argument("--out", help="écrire dans ce fichier au lieu de la sortie standard")

    p_manifeste = sous.add_parser("manifeste", help="le manifeste des illustrations")
    p_manifeste.add_argument("--ecrire", action="store_true", help="écrire le manifeste")
    p_manifeste.add_argument("--verifier", action="store_true", help="vérifier le manifeste")
    p_manifeste.add_argument("--strict", action="store_true",
                             help="ce qui reste à compléter devient fautif")
    p_manifeste.add_argument("--manifeste", help="chemin du manifeste")

    p_tri = sous.add_parser("tri", help="trier un dossier de propositions")
    p_tri.add_argument("dossier", help="le dossier des propositions")
    p_tri.add_argument("--references", help="le dossier des images de référence")
    p_tri.add_argument("--pas-de-references", action="store_true",
                       help="ne pas chercher de copie parmi les références")
    p_tri.add_argument("--rapport", help="écrire le rapport JSON dans ce fichier")

    args = analyseur.parse_args(argv)
    try:
        if args.commande == "liste":
            return commande_liste(args)
        if args.commande == "manifeste":
            if args.ecrire == args.verifier:
                raise Erreur("« manifeste » demande --ecrire ou --verifier")
            return commande_manifeste(args)
        if args.commande == "tri":
            return commande_tri(args)
    except Erreur as exc:
        sys.stderr.write("ERREUR : %s\n" % exc)
        return 1
    return 1


if __name__ == "__main__":
    sys.exit(main())
