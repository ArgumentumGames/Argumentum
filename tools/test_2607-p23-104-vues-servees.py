#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de tools/2607-p23-104-vues-servees.py (W2-115, #2607) : les statuts de l'arbre servi, et des mutants.

POURQUOI CE FICHIER EXISTE. L'outil de P23-104 compare les octets servis aux blobs epingles. Sa
premiere version lisait les dossiers du chemin pour ne pas suivre une jonction ; sur une erreur de
lecture elle rendait une CHAINE, et l'appelant lisait « jonction » dans toute chaine. Un dossier qui
n'existe pas etait donc annonce `JONCTION` : un `--racine` pris sur un arbre d'une autre forme se
lisait « 120 vues sous jonction » (mesure du 30/12 -- l'outil de `master`, la liste de po-2023, un
arbre qui porte `Portals` a sa racine), la ou il fallait lire « rien n'est servi la, et voici le
premier dossier qui manque ».

Ce banc regarde, sur des arbres synthetiques -- un dossier jetable, jamais l'arbre servi ; le depot
du checkout ne fournit qu'UN blob reel, et ses octets :
1. ABSENT, dossier : un dossier du chemin n'existe pas -- le statut est ABSENT, la note nomme le
   dossier (le premier segment, l'application, ou un sous-dossier de l'application).
2. ABSENT, fichier : les dossiers existent, le fichier seul manque -- ABSENT, sans note de dossier.
3. ABSENT, racine : la racine n'existe pas, ou est un fichier -- ABSENT sur chaque ligne, note
   « racine absente », et un AVERTISSEMENT AVANT le resume.
4. JONCTION : un dossier du chemin -- ou la racine -- est une jonction dont la cible porte les
   octets epingles : rien n'est lu a travers, la note nomme la jonction, la cible reste intacte.
   Variante : le FICHIER de la vue est lui-meme un point d'analyse. Son attribut est simule sur
   le `lstat` de la vue -- ce cas joue sur tout poste Windows -- et un lien symbolique REEL en
   est le temoin, la ou le poste a le droit d'en creer un : les deux doivent dire la meme chose.
5. NON_ACCESSIBLE : un dossier du chemin ne peut pas etre lu -- ni ABSENT ni JONCTION, la note
   nomme l'element et la cause.
6. Temoins de non-regression : fichier identique => IDENTIQUE, fichier different => DIFFERE.
7. LES MUTANTS : une ligne de l'outil est remplacee une fois dans une copie en memoire, et le
   controle nomme doit la voir. Un mutant que rien ne voit est signale ; un mutant tue par un
   plantement n'est pas compte ; un mutant dont le texte ne figure plus dans l'outil n'a pas ete
   joue -- il met le banc en rouge, il ne compte pas pour une mise a mort.

Un temoin rouge => les mutants ne sont pas juges : un « tue » par des controles rouges ne prouve
rien. Std-lib seule, hors ligne, aucun reseau, aucun arbre servi. Sortie : 0 si tout est vert.

CONDITION D'EXECUTION : Windows seulement (attributs Win32 `st_file_attributes`, jonctions NTFS) et
un depot git dont HEAD porte une vue `.cshtml` sous un sous-dossier de
`DNNPlatform/Portals/1/2sxc`. Ailleurs, chaque cas qui lit un arbre est SAUTE, avec sa raison --
il n'est pas vert ; le banc verifie qu'il joue bien sous Windows. Le temoin du lien symbolique
reel exige en plus le droit d'en creer un (compte eleve ou mode Developpeur) : sans lui, ses deux
cas sont SAUTES, avec leur raison, et le cas simule tient seul la branche.
"""

import contextlib
import hashlib
import io
import os
import re
import stat
import subprocess
import tempfile
import unittest
from unittest import mock

OUTIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "2607-p23-104-vues-servees.py")
DEPOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PREFIX = "DNNPlatform/Portals/1/2sxc/"
ENTETE = ("application\tchemin\tblob_epingle\ttaille_epinglee\tstatut\ttaille_servie\t"
          "blob_servi\tfins_de_ligne_servi\tnote")
COLONNES = ENTETE.split("\t")

if os.name == "nt":
    try:
        import _winapi
    except ImportError:                                    # pragma: no cover - defaut de la machine
        _winapi = None
else:                                                      # pragma: no cover - hors Windows
    _winapi = None

SOUS_WINDOWS = os.name == "nt" and _winapi is not None
RAISON = "outil Windows : attributs Win32 et jonctions NTFS"
RAISON_LIEN = ("ce poste n'a pas le droit de creer un lien symbolique (compte eleve ou mode "
               "Developpeur) : le cas simule a joue, le temoin du lien reel n'a pas ete joue")


class MutationNonPortee(Exception):
    """La mutation ne porte sur aucun texte de l'outil : elle n'a pas ete jouee.

    Elle ne doit JAMAIS etre comptee comme une mise a mort : un mutant jamais joue ne prouve
    rien, et une `AssertionError` de chargement se confondait avec l'echec du controle.
    """


def charger(mutations=()):
    """Charge l'outil, au besoin mute : chaque mutation doit porter sur un texte unique."""
    with io.open(OUTIL, encoding="utf-8") as f:
        source = f.read()
    for ancien, nouveau in mutations:
        if source.count(ancien) != 1:
            raise MutationNonPortee("mutation portee par %d occurrences, une attendue : %r" % (
                source.count(ancien), ancien[:60]))
        source = source.replace(ancien, nouveau)
    espace = {"__name__": "outil_p23_104", "__file__": OUTIL}
    exec(compile(source, OUTIL, "exec"), espace)
    return espace


def git(*args):
    return subprocess.run(["git", "-C", DEPOT] + list(args), capture_output=True, check=True).stdout


_ENTREE = []


def entree():
    """Une vraie vue du depot : (oid, taille, chemin, octets).

    Le banc epingle ce que git epingle -- un blob reel, lu dans HEAD -- pour que les temoins
    IDENTIQUE / DIFFERE et la cible de la jonction portent les vrais octets. La vue est prise
    SOUS un sous-dossier de son application : le cas « le sous-dossier manque » a besoin d'elle.
    """
    if not _ENTREE:
        for ligne in git("ls-tree", "-r", "-l", "HEAD", "--", APP_PREFIX).decode("utf-8").splitlines():
            meta, chemin = ligne.split("\t", 1)
            _mode, nature, oid, taille = meta.split()
            if nature == "blob" and chemin.lower().endswith(".cshtml") and len(chemin.split("/")) >= 7:
                _ENTREE.append((oid, int(taille), chemin, git("cat-file", "blob", oid)))
                break
        if not _ENTREE:
            raise RuntimeError("aucune vue .cshtml sous un sous-dossier de %s dans HEAD : le banc n'a pas "
                               "de temoin" % APP_PREFIX)
    return _ENTREE[0]


def segments(chemin):
    """(dossiers jusqu'a 2sxc, application, segments sous l'application) du chemin d'une vue."""
    if not chemin.startswith(APP_PREFIX):
        raise RuntimeError("chemin hors du perimetre : %s" % chemin)
    parties = chemin.split("/")
    return parties[:4], parties[4], parties[5:]


def est_jonction(chemin):
    return bool(os.lstat(chemin).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def enleve(dossier):
    """Retire un dossier jetable du banc, element par element : jamais de suppression recursive.

    On n'entre JAMAIS dans une jonction : `os.rmdir` la retire, elle seule -- sa cible n'est
    pas touchee.
    """
    for nom in sorted(os.listdir(dossier)):
        p = os.path.join(dossier, nom)
        if os.path.isdir(p) and not est_jonction(p):
            enleve(p)
        elif os.path.isdir(p):
            os.rmdir(p)
        else:
            os.remove(p)
    os.rmdir(dossier)


_LIEN_SYMBOLIQUE = []


def lien_symbolique_possible():
    """Ce poste sait-il creer un lien symbolique de FICHIER ? Mesure une seule fois.

    Sous Windows il faut un compte eleve ou le mode Developpeur : sinon `os.symlink` leve
    `OSError` (erreur 1314) et le temoin du lien reel ne peut pas etre construit.
    """
    if not _LIEN_SYMBOLIQUE:
        sonde = tempfile.mkdtemp(prefix="w2-115-sonde-")
        try:
            cible, lien = os.path.join(sonde, "cible"), os.path.join(sonde, "lien")
            with io.open(cible, "wb") as f:
                f.write(b"x")
            try:
                os.symlink(cible, lien)
            except OSError:                                     # pragma: no cover - depend du poste
                _LIEN_SYMBOLIQUE.append(False)
            else:
                _LIEN_SYMBOLIQUE.append(not SOUS_WINDOWS or est_jonction(lien))
        finally:
            enleve(sonde)
    return _LIEN_SYMBOLIQUE[0]


class _PointDanalyseSimule(object):
    """Un `lstat` dont SEUL l'attribut « point d'analyse » est force : tout le reste est vrai."""

    def __init__(self, reel):
        self._reel = reel
        self.st_file_attributes = reel.st_file_attributes | stat.FILE_ATTRIBUTE_REPARSE_POINT

    def __getattr__(self, nom):
        return getattr(self._reel, nom)


class Arbre(object):
    """Un dossier jetable : l'arbre servi synthetique, la liste epinglee, la sortie."""

    def __init__(self):
        self.racine = tempfile.mkdtemp(prefix="w2-115-")
        self.servi = os.path.join(self.racine, "servi")
        self.liste = os.path.join(self.racine, "liste.txt")
        self.sortie = os.path.join(self.racine, "sortie.tsv")

    def ferme(self):
        enleve(self.racine)


def ecrire(racine, chemin, octets):
    """Le fichier `chemin` (depuis `racine`) avec exactement ces octets, dossiers crees."""
    plein = os.path.join(racine, *chemin.split("/"))
    if not os.path.isdir(os.path.dirname(plein)):
        os.makedirs(os.path.dirname(plein))
    with io.open(plein, "wb") as f:
        f.write(octets)


def mesure(mod, arbre, oid, taille, chemin, racine=None):
    """L'outil sur un arbre a une vue : (code, sortie, rangees du tableau)."""
    with io.open(arbre.liste, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s %d %s\n" % (oid, taille, chemin))
    argv = ["--racine", racine or arbre.servi, "--liste", arbre.liste, "--depot", DEPOT, "--ref", "HEAD",
            "--sortie", arbre.sortie]
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        code = mod["main"](argv)
    with io.open(arbre.sortie, encoding="utf-8", newline="") as f:
        lignes = f.read().split("\n")
    if lignes[0] != ENTETE:
        raise RuntimeError("en-tete du tableau inattendu : %r" % lignes[0])
    rangees = [dict(zip(COLONNES, l.split("\t"))) for l in lignes[1:] if l]
    return code, tampon.getvalue(), rangees


def unique(rangees):
    assert len(rangees) == 1, "une vue dans la liste, une ligne attendue : %r" % rangees
    return rangees[0]


def avertissements(texte):
    return [l for l in texte.splitlines() if l.startswith("AVERTISSEMENT")]


# ------------------------------------------------------------------------------------ controles


def controle_dossier_absent(mod):
    """Un dossier du chemin n'existe pas : ABSENT, pas JONCTION, et la note dit lequel."""
    oid, taille, chemin, octets = entree()
    avant, app, apres = segments(chemin)
    arbre = Arbre()
    try:
        os.makedirs(os.path.join(arbre.servi, *avant))           # tout, sauf l'application
        code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "dossier absent : " + "/".join(avant + [app]), r
        assert r["blob_servi"] == "", r
        os.makedirs(os.path.join(arbre.servi, *(avant + [app])))   # l'application existe, un sous-dossier manque
        code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "dossier absent : " + "/".join(avant + [app] + apres[:-1]), r
        # l'arbre d'une autre forme : `Portals` a sa racine, sans `DNNPlatform` -- le precedent reel
        autre = os.path.join(arbre.racine, "autre-forme")
        ecrire(autre, chemin[len("DNNPlatform/"):], octets)
        code, _, rangees = mesure(mod, arbre, oid, taille, chemin, racine=autre)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "dossier absent : DNNPlatform", r
    finally:
        arbre.ferme()


def controle_fichier_absent_dossier_present(mod):
    """Les dossiers existent, le fichier seul manque : ABSENT, sans note de dossier."""
    oid, taille, chemin, _ = entree()
    avant, app, apres = segments(chemin)
    arbre = Arbre()
    try:
        os.makedirs(os.path.join(arbre.servi, *(avant + [app] + apres[:-1])))
        code, texte, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "", r
        assert r["blob_servi"] == "", r
        assert avertissements(texte) == [], texte                # la racine existe : rien a annoncer
    finally:
        arbre.ferme()


def controle_racine_absente_annoncee(mod):
    """La racine n'existe pas, ou est un fichier : ABSENT, dit AVANT le resume."""
    oid, taille, chemin, _ = entree()
    arbre = Arbre()
    try:
        racine = os.path.join(arbre.racine, "racine-inexistante")
        code, texte, rangees = mesure(mod, arbre, oid, taille, chemin, racine=racine)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "racine absente", r
        assert r["blob_servi"] == "", r
        assert len(avertissements(texte)) == 1, texte
        assert texte.index("AVERTISSEMENT") < texte.index("STATUTS :"), texte
        fichier = os.path.join(arbre.racine, "racine-fichier")    # la racine est un fichier
        with io.open(fichier, "wb") as f:
            f.write(b"pas un dossier")
        code, texte, rangees = mesure(mod, arbre, oid, taille, chemin, racine=fichier)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "ABSENT", r
        assert r["note"] == "dossier absent : " + chemin.split("/")[0], r
        assert len(avertissements(texte)) == 1, texte
    finally:
        arbre.ferme()


def controle_jonction_non_traversee(mod):
    """Un dossier du chemin, ou la racine, est une jonction : rien n'est lu a travers."""
    oid, taille, chemin, octets = entree()
    avant, app, apres = segments(chemin)
    arbre = Arbre()
    try:
        cible = os.path.join(arbre.racine, "cible-application")   # elle porte LES octets epingles
        ecrire(cible, "/".join(apres), octets)
        os.makedirs(os.path.join(arbre.servi, *avant))
        lien = os.path.join(arbre.servi, *(avant + [app]))
        _winapi.CreateJunction(cible, lien)
        code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "JONCTION", r
        assert r["blob_servi"] == "", r
        assert r["note"] == os.path.abspath(lien), r
        with io.open(os.path.join(cible, *apres), "rb") as f:
            assert f.read() == octets, "la cible de la jonction a ete lue ou modifiee"
        os.rmdir(lien)                                             # la jonction seule : la cible reste
        cible_racine = os.path.join(arbre.racine, "cible-racine")  # la racine elle-meme est une jonction
        ecrire(cible_racine, chemin, octets)
        racine_lien = os.path.join(arbre.racine, "servi-par-jonction")
        _winapi.CreateJunction(cible_racine, racine_lien)
        code, _, rangees = mesure(mod, arbre, oid, taille, chemin, racine=racine_lien)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "JONCTION", r
        assert r["blob_servi"] == "", r
        assert r["note"] == os.path.abspath(racine_lien), r
        os.rmdir(racine_lien)
    finally:
        arbre.ferme()


def vue_point_d_analyse(mod, lien_reel):
    """La ligne de l'outil pour une vue dont le FICHIER est un point d'analyse.

    La cible porte LES octets epingles : un outil qui lirait a travers repondrait IDENTIQUE.
    `lien_reel` : un lien symbolique occupe le chemin de la vue -- la ou le poste a le droit d'en
    creer un. Sinon : un fichier ordinaire, regarde a travers un `lstat` dont seul l'attribut
    « point d'analyse » est force -- le dossier du chemin, lui, est lu par le vrai `lstat`.
    """
    oid, taille, chemin, octets = entree()
    arbre = Arbre()
    try:
        cible = os.path.join(arbre.racine, "cible.cshtml")
        with io.open(cible, "wb") as f:
            f.write(octets)
        plein = os.path.join(arbre.servi, *chemin.split("/"))
        if not os.path.isdir(os.path.dirname(plein)):
            os.makedirs(os.path.dirname(plein))
        if lien_reel:
            os.symlink(cible, plein)                                # le fichier lui-meme : un point d'analyse
            assert est_jonction(plein), "temoin : le lien cree n'est pas un point d'analyse"
            code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        else:
            with io.open(plein, "wb") as f:
                f.write(octets)
            assert not est_jonction(plein), "temoin : la vue du banc doit etre un fichier ordinaire"
            vue = os.path.abspath(plein)
            simule = _PointDanalyseSimule(os.lstat(plein))
            vraie = os.lstat

            def lstat_simule(p, *a, **k):
                if os.path.abspath(os.fspath(p)) == vue:
                    return simule
                return vraie(p, *a, **k)

            with mock.patch.object(os, "lstat", lstat_simule):
                code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        assert code == 0, code
        with io.open(cible, "rb") as f:
            assert f.read() == octets, "la cible a ete modifiee"
        return unique(rangees)
    finally:
        arbre.ferme()


def controle_fichier_point_d_analyse(mod):
    """Le fichier de la vue est lui-meme un point d'analyse (attribut simule) : JONCTION, rien de lu."""
    r = vue_point_d_analyse(mod, lien_reel=False)
    assert r["statut"] == "JONCTION", r
    assert r["blob_servi"] == "", r
    assert r["note"] == "le fichier lui-meme", r


def controle_fichier_point_d_analyse_reel(mod):
    """Temoin reel : la vue est un lien symbolique. Meme ligne que le cas simule."""
    r = vue_point_d_analyse(mod, lien_reel=True)
    assert r["statut"] == "JONCTION", r
    assert r["blob_servi"] == "", r
    assert r["note"] == "le fichier lui-meme", r


def controle_element_non_lisible(mod):
    """Un dossier du chemin ne peut pas etre lu : NON_ACCESSIBLE, l'element et la cause nommes."""
    oid, taille, chemin, octets = entree()
    avant, app, _apres = segments(chemin)
    arbre = Arbre()
    try:
        ecrire(arbre.servi, chemin, octets)                       # l'arbre est sain : seul le regard est refuse
        dossier = os.path.abspath(os.path.join(arbre.servi, *(avant + [app])))
        vraie = os.lstat

        def lstat_refuse(p, *a, **k):
            if os.path.abspath(os.fspath(p)) == dossier:
                raise PermissionError(13, "Acces refuse (banc)", p, 5)
            return vraie(p, *a, **k)

        with mock.patch.object(os, "lstat", lstat_refuse):
            code, _, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "NON_ACCESSIBLE", r
        assert r["blob_servi"] == "", r
        assert r["note"] == "%s (PermissionError)" % dossier, r
    finally:
        arbre.ferme()


def controle_fichier_identique(mod):
    """Temoin : l'arbre porte les octets epingles."""
    oid, taille, chemin, octets = entree()
    arbre = Arbre()
    try:
        ecrire(arbre.servi, chemin, octets)
        code, texte, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "IDENTIQUE", r
        assert r["blob_servi"] == oid, r
        assert r["taille_servie"] == str(taille), r
        assert r["note"] == "", r
        assert "STATUTS : {'IDENTIQUE': 1}" in texte, texte
    finally:
        arbre.ferme()


def controle_fichier_different(mod):
    """Temoin : l'arbre porte d'autres octets que le blob epingle."""
    oid, taille, chemin, octets = entree()
    arbre = Arbre()
    try:
        ecrire(arbre.servi, chemin, octets + b"<!-- banc W2-115 -->\n")
        code, texte, rangees = mesure(mod, arbre, oid, taille, chemin)
        r = unique(rangees)
        assert code == 0, code
        assert r["statut"] == "DIFFERE", r
        assert r["blob_servi"] != oid, r
        assert "STATUTS : {'DIFFERE': 1}" in texte, texte
    finally:
        arbre.ferme()


CONTROLES = (controle_dossier_absent, controle_fichier_absent_dossier_present, controle_racine_absente_annoncee,
             controle_jonction_non_traversee, controle_fichier_point_d_analyse,
             controle_fichier_point_d_analyse_reel, controle_element_non_lisible,
             controle_fichier_identique, controle_fichier_different)


# (nom, ancien texte -- une seule occurrence dans l'outil --, nouveau texte, controle qui doit le voir)
MUTANTS = (
    # ---- l'appelant : la premiere version lisait « jonction » dans TOUTE valeur non nulle
    ("tout_triplet_est_jonction",
     '        if rp is not None and rp[0] == "JONCTION":', "        if rp is not None:",
     controle_dossier_absent),
    ("ilisible_lu_par_l_appelant",
     '        if rp is not None and rp[0] == "NON_ACCESSIBLE":', "        if False:",
     controle_element_non_lisible),
    # ---- ce que dit un dossier du chemin
    ("absence_dite_jonction",
     '        return ("ABSENT", cur, exc.__class__.__name__)',
     '        return ("JONCTION", cur, exc.__class__.__name__)',
     controle_dossier_absent),
    ("absence_dite_illisible",
     "    except FileNotFoundError as exc:\n"
     '        return ("ABSENT", cur, exc.__class__.__name__)\n'
     "    except OSError as exc:\n"
     '        return ("NON_ACCESSIBLE", cur, exc.__class__.__name__)',
     "    except OSError as exc:\n"
     '        return ("NON_ACCESSIBLE", cur, exc.__class__.__name__)',
     controle_dossier_absent),
    ("ilisible_dit_absent",
     '        return ("NON_ACCESSIBLE", cur, exc.__class__.__name__)',
     '        return ("ABSENT", cur, exc.__class__.__name__)',
     controle_element_non_lisible),
    ("ilisible_franchi",
     '        return ("NON_ACCESSIBLE", cur, exc.__class__.__name__)', "        return None",
     controle_element_non_lisible),
    ("jonction_traversee",
     '        return ("JONCTION", cur, "dossier du chemin")', "        return None",
     controle_jonction_non_traversee),
    ("racine_non_classee",
     "    r = _classer_element(root)\n    if r is not None:\n        return r\n", "",
     controle_racine_absente_annoncee),
    # ---- la note de chaque ligne : quel element, quelle cause
    ("niveau_d_absence_muet",
     '            note_absent = "racine absente" if rp[1] == root else "dossier absent : %s" '
     '% os.path.relpath(rp[1], root).replace(os.sep, "/")',
     '            note_absent = ""',
     controle_dossier_absent),
    ("racine_dite_dossier",
     '"racine absente" if rp[1] == root else "dossier absent : %s" % os.path.relpath(rp[1], root)',
     '"dossier absent : %s" % os.path.relpath(rp[1], root)',
     controle_racine_absente_annoncee),
    ("fichier_absent_dit_illisible",
     "        except FileNotFoundError:\n"
     '            rows.append([app, rel, oid, size, "ABSENT", "", "", "", note_absent])',
     "        except OSError as exc:\n"
     '            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", note_absent])',
     controle_fichier_absent_dossier_present),
    ("jonction_sans_note",
     '            rows.append([app, rel, oid, size, "JONCTION", "", "", "", rp[1]])',
     '            rows.append([app, rel, oid, size, "JONCTION", "", "", "", ""])',
     controle_jonction_non_traversee),
    ("jonction_dite_fichier",
     '            rows.append([app, rel, oid, size, "JONCTION", "", "", "", rp[1]])',
     '            rows.append([app, rel, oid, size, "JONCTION", "", "", "", "le fichier lui-meme"])',
     controle_jonction_non_traversee),
    # ---- le fichier lui-meme : un point d'analyse n'est pas lu (contre-revue de po-2024, #2820)
    ("fichier_point_d_analyse_traverse",
     "        if st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:", "        if False:",
     controle_fichier_point_d_analyse),
    ("fichier_point_d_analyse_sans_note",
     '"JONCTION", "", "", "", "le fichier lui-meme"])', '"JONCTION", "", "", "", ""])',
     controle_fichier_point_d_analyse),
    ("ilisible_sans_cause",
     '            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", "%s (%s)" % (rp[1], rp[2])])',
     '            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", ""])',
     controle_element_non_lisible),
    # ---- la racine absente : annoncee avant le resume
    ("racine_absente_muette",
     '        print("AVERTISSEMENT : la racine n\'existe pas ou n\'est pas un dossier -- tout ABSENT "\n'
     '              "vient de la racine, pas de l\'arbre servi : %s" % root)',
     "        pass",
     controle_racine_absente_annoncee),
    # ---- les deux temoins : un banc qui ne verrait ni l'identique ni le different ne prouve rien
    ("rien_n_est_identique", "        if served_oid == oid:", "        if False:",
     controle_fichier_identique),
    ("tout_est_identique", "        if served_oid == oid:", "        if True:",
     controle_fichier_different),
)

# Les mutants de la branche « le fichier lui-meme est un point d'analyse » : le temoin reel
# (un lien symbolique) doit dire la meme chose que le cas simule, mutant compris.
MUTANTS_POINT_D_ANALYSE = tuple(m for m in MUTANTS if m[3] is controle_fichier_point_d_analyse)

RE_CHEMIN_MACHINE = re.compile(r"(?<![\w/])[A-Za-z]:[\\/]")
RE_V4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


def cas(serie):
    """Les cas d'une serie, aplatis."""
    return cas_de(unittest.defaultTestLoader.loadTestsFromTestCase(serie))


def cas_de(suite):
    plats = []
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            plats.extend(cas_de(test))
        else:
            plats.append(test)
    return plats


@unittest.skipUnless(SOUS_WINDOWS, RAISON)
class StatutsContract(unittest.TestCase):
    """Chaque statut, avec la ligne de l'outil qui le porte."""

    def test_dossier_absent(self):
        controle_dossier_absent(charger())

    def test_fichier_absent_dossier_present(self):
        controle_fichier_absent_dossier_present(charger())

    def test_racine_absente_annoncee(self):
        controle_racine_absente_annoncee(charger())

    def test_jonction_non_traversee(self):
        controle_jonction_non_traversee(charger())

    def test_fichier_point_d_analyse(self):
        """Le fichier de la vue est un point d'analyse : JONCTION, et rien n'est lu a travers."""
        controle_fichier_point_d_analyse(charger())

    def test_fichier_point_d_analyse_reel(self):
        """Temoin reel : la vue est un lien symbolique -- la ou le poste a le droit d'en creer un."""
        if not lien_symbolique_possible():
            self.skipTest(RAISON_LIEN)
        controle_fichier_point_d_analyse_reel(charger())

    def test_element_non_lisible(self):
        controle_element_non_lisible(charger())

    def test_fichier_identique(self):
        controle_fichier_identique(charger())

    def test_fichier_different(self):
        controle_fichier_different(charger())

    def test_le_temoin_est_une_vue_reelle_du_depot(self):
        """Le banc epingle un blob que git epingle : sinon ses temoins ne compareraient rien."""
        oid, taille, chemin, octets = entree()
        h = hashlib.sha1()
        h.update(b"blob %d\0" % len(octets))
        h.update(octets)
        self.assertEqual(h.hexdigest(), oid)
        self.assertEqual(taille, len(octets))
        self.assertEqual(chemin.split("/")[:4], APP_PREFIX.rstrip("/").split("/"), chemin)
        self.assertGreaterEqual(len(chemin.split("/")), 7, chemin)


@unittest.skipUnless(SOUS_WINDOWS, RAISON)
class MutantsContract(unittest.TestCase):
    """Chaque mutant est vu par SON controle nomme, sur un temoin vert."""

    def test_tue_par_son_controle(self):
        """Un mutant tue par un plantement ne prouve qu'un plantement : il n'est pas compte."""
        temoin = charger()
        for _, _, _, controle in MUTANTS:
            controle(temoin)                                    # temoin vert : sinon rien n'est juge
        survives, plantements, non_portees = [], [], []
        for nom, ancien, nouveau, controle in MUTANTS:
            try:
                mod = charger(((ancien, nouveau),))
            except MutationNonPortee as e:
                non_portees.append("%s : %s" % (nom, e))         # jamais joue : ni tue, ni vivant
                continue
            try:
                controle(mod)
            except AssertionError:
                print("MUTANT|%s|vu par %s" % (nom, controle.__name__))
                continue
            except Exception as e:  # noqa: BLE001 - un plantement n'est pas une mise a mort
                plantements.append("%s (%s dans %s)" % (nom, type(e).__name__, controle.__name__))
                continue
            survives.append(nom)
        print("MUTANTS|%d joues|%d tues par leur controle|%d vivants|%d par plantement|%d jamais joues" % (
            len(MUTANTS), len(MUTANTS) - len(survives) - len(plantements) - len(non_portees),
            len(survives), len(plantements), len(non_portees)))
        self.assertEqual(non_portees, [], "mutant(s) sans cible dans l'outil : %s" % "; ".join(non_portees))
        self.assertEqual(survives, [], "mutant(s) vivant(s) : %s" % ", ".join(survives))
        self.assertEqual(plantements, [], "mutant(s) tue(s) par un plantement : %s" % ", ".join(plantements))

    def test_une_mutation_sans_cible_est_rouge(self):
        """Le banc se regarde : une mutation qui ne porte sur rien doit mettre le banc en rouge."""
        cible_fantome = ("ce texte ne figure dans aucun outil, par construction", "x")
        with self.assertRaises(MutationNonPortee):
            charger((cible_fantome,))
        # et cette exception n'est pas une AssertionError : le couloir des mutants ne la prend pas
        self.assertNotIsInstance(MutationNonPortee("x"), AssertionError)

    def test_le_simule_dit_ce_que_dit_le_vrai(self):
        """Le cas simule vaut ce que vaut son temoin reel : meme ligne, sain ou mute.

        L'attribut « point d'analyse » force sur un `lstat` n'est pas un point d'analyse : sans ce
        temoin, le cas simule prouverait seulement que l'outil lit un attribut. La ou le poste a le
        droit de creer un lien symbolique, le lien REEL doit rendre la meme ligne -- statut, note,
        empreinte et taille servies -- pour l'outil sain et pour chacun des mutants de la branche.
        Un banc qui ne trouverait plus aucun mutant ici ne comparerait que l'outil sain :
        `test_chaque_controle_a_un_mutant` epingle leur nombre.
        """
        if not lien_symbolique_possible():
            self.skipTest(RAISON_LIEN)
        sains_ou_mutes = [()] + [((ancien, nouveau),) for _, ancien, nouveau, _ in MUTANTS_POINT_D_ANALYSE]
        for mutations in sains_ou_mutes:
            try:
                mod = charger(mutations)
            except MutationNonPortee:
                # la branche n'est plus dans l'outil : le mutant n'est pas joue, et c'est le
                # couloir des mutants -- qui met le banc en rouge -- qui le dit.
                continue
            simule = vue_point_d_analyse(mod, lien_reel=False)
            reel = vue_point_d_analyse(mod, lien_reel=True)
            for cle in ("statut", "note", "blob_servi", "taille_servie"):
                self.assertEqual(simule[cle], reel[cle], (mutations[0][0] if mutations else "sain", cle))

    def test_chaque_controle_a_un_mutant(self):
        """Un controle sans mutant n'a jamais ete vu rouge : il ne prouve rien (AGENTS.md §6).

        Le temoin du lien reel est l'exception nommee : il ne tue personne, il juge le cas simule
        (`test_le_simule_dit_ce_que_dit_le_vrai`).
        """
        vus = [controle for _, _, _, controle in MUTANTS]
        temoins_reels = (controle_fichier_point_d_analyse_reel,)
        sans = sorted(f.__name__ for f in CONTROLES if f not in vus and f not in temoins_reels)
        self.assertEqual(sans, [])
        self.assertEqual(sorted(set(f.__name__ for f in vus if f not in CONTROLES)), [])
        self.assertEqual(len(MUTANTS_POINT_D_ANALYSE), 2, [m[0] for m in MUTANTS_POINT_D_ANALYSE])


class BancContract(unittest.TestCase):
    """Ce que le banc affirme de lui-meme vaut sur toutes les plateformes."""

    def test_le_banc_ne_porte_aucun_chemin_de_machine_ni_adresse(self):
        """AGENTS.md §6 : ni chemin de poste, ni adresse, dans un diff."""
        with io.open(os.path.abspath(__file__), encoding="utf-8") as f:
            source = f.read()
        lignes = source.splitlines()
        self.assertEqual([l for l in lignes if RE_CHEMIN_MACHINE.search(l)], [], "chemin de poste dans le banc")
        self.assertEqual([l for l in lignes if RE_V4.search(l)], [], "adresse IPv4 en clair dans le banc")

    def test_l_outil_ne_porte_aucun_chemin_de_machine(self):
        with io.open(OUTIL, encoding="utf-8") as f:
            source = f.read()
        self.assertEqual([l for l in source.splitlines() if RE_CHEMIN_MACHINE.search(l)], [],
                         "chemin de poste dans l'outil")

    def test_les_cas_jouent_sous_windows_et_saute_ailleurs(self):
        """Sous Windows les cas JOUENT ; ailleurs chacun saute, avec sa raison -- jamais passe.

        Une suite qui saute tout rend `OK (skipped=N)` : vert pour qui lit le verdict sans le
        detail. Sous Windows, un case saute serait un cas que personne n'a joue -- sauf les deux
        cas du lien symbolique REEL, et seulement si le poste n'a pas le droit d'en creer un :
        le banc le mesure, et les regarde sauter, avec cette raison-la et aucune autre.
        """
        arbres = cas(StatutsContract) + cas(MutantsContract)
        self.assertGreaterEqual(len(arbres), 11)
        du_lien_reel = ("test_fichier_point_d_analyse_reel", "test_le_simule_dit_ce_que_dit_le_vrai")
        for test in arbres:
            self.assertIs(getattr(test, "__unittest_skip__", False), not SOUS_WINDOWS, test.id())
            if not SOUS_WINDOWS:
                self.assertEqual(getattr(test, "__unittest_skip_why__", None), RAISON, test.id())
            elif not lien_symbolique_possible() and test.id().endswith(du_lien_reel):
                resultat = unittest.TestResult()
                test(resultat)                                  # il saute a l'execution : on le regarde faire
                sautes = [(t.id(), raison) for t, raison in resultat.skipped]
                self.assertEqual(sautes, [(test.id(), RAISON_LIEN)], test.id())
                self.assertEqual((resultat.failures, resultat.errors), ([], []), test.id())

    def test_l_instrument_ne_doit_pas_dependre_d_un_chemin_code_en_dur(self):
        """`--racine` est un argument : l'outil ne connait aucun arbre par avance."""
        with io.open(OUTIL, encoding="utf-8") as f:
            source = f.read()
        self.assertIn('ap.add_argument("--racine", required=True', source)


if __name__ == "__main__":
    unittest.main(verbosity=1)
