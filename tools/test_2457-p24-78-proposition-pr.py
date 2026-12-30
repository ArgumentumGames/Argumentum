#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suite de l'outil « proposition -> PR » (#2457, grain P24-78) — std-lib, hors ligne.

    python tools/test_2457-p24-78-proposition-pr.py

CE QUE CETTE SUITE GARDE, ET POURQUOI ELLE EST SEPAREE DE L'AUTO-TEST.
`tools/2457-p24-78-proposition-pr.py --self-test` verifie ses fonctions internes sur une
fixture qu'il construit lui-meme. Cette suite-ci prend l'outil par la LIGNE DE COMMANDE et
ne lit que ce qu'un utilisateur lirait : le code de sortie, les octets des fichiers, la
sortie standard. Un outil qui se tromperait dans les deux sens (mauvaise ecriture ET
mauvaise verification) passerait son auto-test ; il ne passe pas celui-ci, qui compare aux
octets d'une fixture ecrite a la main.

LES TROIS CHOSES QUI ONT COUTE DES DEFAUTS DANS CE DEPOT, ET QU'ELLE MESURE
  1. Les fins de ligne : un CSV du corpus porte un BOM, des CRLF d'enregistrement et des LF
     NUS dans les cellules entre guillemets. Une reecriture naive de tout le fichier les
     ecrase sans rien signaler — le diff devient enorme et illisible.
  2. La valeur actuelle : ecrire par-dessus une valeur qui a bouge efface la correction de
     quelqu'un d'autre. Le refus doit etre nomme et le fichier intact.
  3. Le compte de lignes : `git diff --numstat` rend les lignes physiques CHANGEES, pas le
     nombre d'enregistrements ni toutes les lignes d'un enregistrement touche — un
     enregistrement a LF interne en occupe plusieurs, et une seule compte quand une seule
     change (#2578). git dit ce compte : il est lu sur une copie versionnee.

LE REJEU SUR LE CORPUS REEL (`--corpus`, #2578) est un opt-in, hors batterie de mutants :
    python tools/test_2457-p24-78-proposition-pr.py --corpus
Tout enregistrement de plusieurs lignes physiques de CHACUN des quatre jeux du modele
(`Rules`, `Fallacies`, `Virtues`, `Scenarii` — `JEUX_REJEU`) accepte une proposition sur COPIE,
et le compte annonce est celui de `git diff --numstat` de la copie versionnee — chacun seul,
puis tous ensemble en un seul lot par jeu. Les CSV de l'arbre sont LUS, jamais ecrits. La
population est mesuree par le module `csv` de la bibliotheque, qui n'est pas le lecteur de
l'outil. Un jeu dont la colonne de cle n'est pas dans l'en-tete est nomme NON REJOUABLE :
l'outil n'y adresse aucun enregistrement, il n'y a rien a rejouer. `Scenarii` se cle sur
`guid`, sa derniere colonne (P24-122, #2581) : depuis P24-139 le jeu est addressable, et aucun
des quatre jeux n'est nomme NON REJOUABLE sur le corpus reel. Le rejeu n'y propose rien : ce
jeu n'a aucun enregistrement de plusieurs lignes physiques (0 proposition). La cle `guid` sur
du reel est tenue par l'enregistrement epingle de `CleScenarii`. La population a ses temoins
dans la suite (`RejeuQuatreJeux` : un jeu fictif par jeu que le corpus reel n'a pas, et le
retrait d'un jeu).
"""

import concurrent.futures
import contextlib
import csv
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "2457-p24-78-proposition-pr.py")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOM = b"\xef\xbb\xbf"

FALLACIES = (
    BOM
    + "PK,path,text_fr,text_en,nom_vulgarisé\r\n".encode()
    + '1,/a,"Titre un, avec virgule","title one",Le chien\r\n'.encode()
    + '2,/b,"Deux\r\nlignes","two",Le chat\r\n'.encode()
    + '3,/c,"","",\r\n'.encode()
)
RULES = (
    BOM
    + "pk,Text,Text_en,Text_fr\r\n".encode()
    + 'r1,"Règle un","rule one","règle un"\r\n'.encode()
    + 'r2,"Règle deux","rule two","règle deux"\r\n'.encode()
)
# Deux enregistrements portent la meme cle : la cle visee est ambigue.
FALLACIES_CLE_DOUBLE = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + '1,/a,"Titre un, avec virgule","title one"\r\n'.encode()
    + '2,/b,"Deux\r\nlignes","two"\r\n'.encode()
    + '2,/b2,"Deux aussi","two too"\r\n'.encode()
    + '3,/c,"",""\r\n'.encode()
)
# L'en-tete porte deux fois `text_fr` : la cellule visee est ambigue.
FALLACIES_COLONNE_DOUBLE = (
    BOM
    + "PK,path,text_fr,text_fr\r\n".encode()
    + '1,/a,"Titre un, avec virgule","titre bis"\r\n'.encode()
    + '2,/b,"Deux lignes","deux bis"\r\n'.encode()
)
# L'en-tete porte deux fois la colonne de cle : la jointure est ambigue.
FALLACIES_CLE_EN_TETE_DOUBLE = (
    BOM
    + "PK,path,PK,text_fr\r\n".encode()
    + '1,/a,1,"Titre un, avec virgule"\r\n'.encode()
    + '2,/b,2,"Deux lignes"\r\n'.encode()
)
# Un enregistrement n'a PAS de cle, et porte du texte : une proposition a cle vide ne doit
# pas pouvoir l'ecrire. Sans la garde, elle le trouve par accident et ecrit dedans (constat
# 8.2 de la contre-revue po-2023 du 2026-12-09, c.7549338376).
FALLACIES_CLE_VIDE = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + '1,/a,"Titre un, avec virgule","title one"\r\n'.encode()
    + ',/b,"Sans cle","no key"\r\n'.encode()
)
# Un enregistrement porte une cle faite d'ESPACES (deux), et du texte. L'appariement des cles
# est exact : une proposition dont la cle est faite des MEMES espaces trouve cet enregistrement.
# Sans le `.strip()` de la garde, elle y ecrit (lecture du merger de #2575, c.7575111767 : le
# mutant « .strip() retire » survivait -- aucune cle d'espaces n'avait de temoin).
FALLACIES_CLE_ESPACES = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + '1,/a,"Titre un, avec virgule","title one"\r\n'.encode()
    + '  ,/b,"Sans cle, espaces","no key"\r\n'.encode()
)
# Cinq enregistrements, trois formes (#2578) : une ligne physique (cles 1 et 5), deux (cles 2
# et 4), trois (cle 3). Le saut de ligne DANS la cellule est un CRLF chez la cle 2 et un LF nu
# chez les cles 3 et 4 — la forme du corpus (LF nus dans les cellules entre guillemets). Chez
# la cle 4, la cellule qui change (`text_fr`) tient sur une ligne et l'enregistrement sur deux.
_MULTI_QUATRE = (
    BOM
    + "PK,path,text_fr,text_en,nom_vulgarisé\r\n".encode()
    + '1,/a,"Titre un, avec virgule","title one",Le chien\r\n'.encode()
    + '2,/b,"Deux\r\nlignes","two lines",Le chat\r\n'.encode()
    + '3,/c,"Trois\nlignes\nphysiques","three",Le cheval\r\n'.encode()
    + '4,/d,"Quatre","four\nlines",La souris\r\n'.encode()
)
FALLACIES_MULTI = _MULTI_QUATRE + '5,/e,"Cinq","five",Le hibou\r\n'.encode()
# Le dernier enregistrement n'a pas de terminateur, et occupe deux lignes physiques.
FALLACIES_MULTI_SANS_TERMINATEUR = _MULTI_QUATRE + '5,/e,"Cinq\nlignes","five",Le hibou'.encode()
# Une ligne se repete DANS l'enregistrement touche et des deux cotes : `7,/g,chat,chien` est
# toute la ligne des deux enregistrements voisins, et trois fragments de la cellule. Sur ces
# octets, la diff de `difflib` lue sur `.splitlines()` — la MESURE de l'outil avant #2578 —
# n'est pas minimale : 2 ajoutees, 3 retirees. git, l'outil et le compte exact disent 1 / 2
# (mesure du 2026-12-19, git 2.51). Un balayage exhaustif de 47 424 fichiers dont la cellule
# tient en au plus trois lignes n'en trouve aucun : celui-ci en occupe quatre.
_LIGNE_REPETEE = "7,/g,chat,chien"
FALLACIES_LIGNES_REPETEES = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + (_LIGNE_REPETEE + "\r\n").encode()
    + ('2,/b,"' + _LIGNE_REPETEE + "\r\n" + _LIGNE_REPETEE + "\r\n8,/h,loup,souris\r\n"
       + _LIGNE_REPETEE + '",x,y\r\n').encode()
    + (_LIGNE_REPETEE + "\r\n").encode()
)
# Deux enregistrements ADJACENTS dont les lignes se repondent d'un enregistrement a l'autre :
# la cle 1 gagne les lignes internes `a`, la cle 2 perd les siennes. Lues enregistrement par
# enregistrement, 4 lignes changent ; sur le fichier entier, l'alignement minimal reutilise la
# ligne `a` de l'un pour celle de l'autre : 3 (mesure du 2026-12-19, git 2.51). Les deux comptes
# de l'outil divergent, le lot est refuse et rien n'est ecrit. Un balayage exhaustif de 165 620
# lots a deux enregistrements touches (cellules de 1 a 3 lignes, cinq formes de voisin) trouve
# 2 176 de ces lots, tous sans enregistrement invariant entre les deux ; un enregistrement seul
# n'en a jamais.
FALLACIES_ADJACENTS = (
    BOM
    + "PK,path,text_fr,text_en\r\n".encode()
    + '1,/a,"a",x\r\n'.encode()
    + '2,/b,"a\na\na",y\r\n'.encode()
    + '3,/c,"c",z\r\n'.encode()
)
PATHS = {
    "Fallacies": "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv",
    "Virtues": "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv",
    "Scenarii": "Cards/Scenarii/Argumentum Scenarii - Cards.csv",
    "Rules": "Cards/Rules/Argumentum Rules - Cards.csv",
}
# La population du rejeu sur le corpus reel (#2578, P24-133) : les quatre jeux du modele. Elle
# etait ecrite en dur dans `rejeu_corpus()` — `Rules` et `Fallacies` seulement — et un
# enregistrement multi-lignes qui serait apparu dans `Virtues` ou `Scenarii` n'aurait rien
# rougi (revue de #2647, P3-1). Cette ligne est l'ancre des temoins de `RejeuQuatreJeux`.
JEUX_REJEU = ("Rules", "Fallacies", "Virtues", "Scenarii")
# Jeux FICTIFS du rejeu : UN enregistrement de plusieurs lignes physiques dans chacun des deux
# jeux ou le corpus reel n'en compte aucun (mesure du 2026-12-20 : 0 sur 223 dans Virtues,
# 0 sur 167 dans Scenarii). Le saut de ligne DANS la cellule est un LF nu chez Virtues et un
# CRLF chez Scenarii — les deux formes du corpus ; Scenarii sans BOM, comme le fichier reel.
VIRTUES_FICTIF = (
    BOM
    + "pk,title_fr,description_fr,remark_fr\r\n".encode()
    + '1,"Sagesse","Une ligne",""\r\n'.encode()
    + '2,"Prudence","Deux\nlignes","remarque"\r\n'.encode()
)
# La cle de Scenarii est `guid`, DERNIERE colonne du corpus reel (P24-122, #2581 : 71 colonnes,
# `guid` en position 70) — pas `ScenarioGuid`, le nom de la cle du modele et de l'export.
# L'outil attendait `ScenarioGuid` jusqu'a P24-139 : le jeu fictif porte donc la forme reelle.
SCENARII_FICTIF = (
    "titre,contexte,title,context,guid\r\n".encode()
    + 'Un,"Une ligne",One,"one line",g1\r\n'.encode()
    + 'Deux,"Deux\r\nlignes",Two,"two lines",g2\r\n'.encode()
)
# Scenarii SANS sa colonne de cle (`guid`) : la branche « cle absente » de `_rejeu_jeu` —
# NON REJOUABLE, comptee sur la ligne du verdict (revue NanoClaw 6432634278, P3-1). Un
# enregistrement multi-lignes y figure : sans la garde, il serait rejoue a tort.
SCENARII_SANS_CLE = (
    "titre,contexte,title,context\r\n".encode()
    + 'Un,"Une ligne",One,"one line"\r\n'.encode()
    + 'Deux,"Deux\r\nlignes",Two,"two lines"\r\n'.encode()
)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="t2478-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("Fallacies", FALLACIES)
        self.write("Rules", RULES)

    def write(self, dataset, blob):
        path = os.path.join(self.dir, PATHS[dataset])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(blob)
        return path

    def read(self, dataset):
        with open(os.path.join(self.dir, PATHS[dataset]), "rb") as fh:
            return fh.read()

    def run_tool(self, props, extra=()):
        pf = os.path.join(self.dir, "p.jsonl")
        with open(pf, "w", encoding="utf-8") as fh:
            for p in props:
                fh.write(json.dumps(p, ensure_ascii=False) + "\n")
        cmd = [sys.executable, "-I", "-X", "utf8", TOOL, "--proposals", pf, "--repo", self.dir] + list(extra)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    @staticmethod
    def prop(dataset="Fallacies", pk="1", column="text_fr", current="", proposed="x",
             reason="r", votes=6, **kw):
        p = {"dataset": dataset, "pk": pk, "column": column, "current_value": current,
             "proposed_value": proposed, "reason": reason, "votes": votes}
        p.update(kw)
        return p


class LectureEtEcriture(Base):
    def test_une_cellule_et_rien_d_autre(self):
        before = self.read("Fallacies")
        r = self.run_tool([self.prop(current="Titre un, avec virgule",
                                     proposed="Nouveau, texte")], ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        after = self.read("Fallacies")
        self.assertTrue(after.startswith(BOM))
        self.assertEqual(before.count(b"\r\n"), after.count(b"\r\n"))
        self.assertEqual(before.count(b"\n"), after.count(b"\n"))
        old = "Titre un, avec virgule".encode()
        new = b'"Nouveau, texte"'
        s = before.index(old) - 1          # le guillemet ouvrant
        e = s + 1 + len(old) + 1           # + le guillemet fermant
        self.assertEqual(after, before[:s] + new + before[e:])

    def test_valeur_a_guillemets_virgule_et_saut_de_ligne(self):
        before = self.read("Fallacies")
        value = 'Essai, avec "guillemets"\net un saut'
        r = self.run_tool([self.prop(column="nom_vulgarisé", current="Le chien",
                                     proposed=value)], ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        after = self.read("Fallacies")
        row = after.split(b"\r\n")[1]
        self.assertIn(b'"Essai, avec ""guillemets""', row)
        # la valeur se relit telle quelle
        r2 = self.run_tool([self.prop(column="nom_vulgarisé", current=value,
                                      proposed="Retour")], ["--apply"])
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn(b"Retour", self.read("Fallacies"))

    def test_deux_cellules_du_meme_enregistrement(self):
        r = self.run_tool([
            self.prop(column="text_fr", current="Titre un, avec virgule", proposed="T1"),
            self.prop(column="text_en", current="title one", proposed="t1"),
        ], ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("enregistrement(s) touche(s) 1, numstat attendu 1/1", r.stdout)
        after = self.read("Fallacies")
        self.assertIn(b"T1", after)
        self.assertIn(b"t1", after)

    def test_enregistrement_a_lf_interne_compte_deux_lignes(self):
        r = self.run_tool([self.prop(pk="2", current="Deux\r\nlignes", proposed="Une ligne")],
                          ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("numstat attendu 1/2", r.stdout)

    def test_deux_jeux_de_donnees_groupes(self):
        r = self.run_tool([
            self.prop(current="Titre un, avec virgule", proposed="T"),
            self.prop(dataset="Rules", pk="r1", column="Text", current="Règle un",
                      proposed="Règle 1"),
        ], ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b"T", self.read("Fallacies"))
        self.assertIn("Règle 1".encode(), self.read("Rules"))


class Refus(Base):
    def assert_refus(self, props, extra=(), needle=None):
        before = {ds: self.read(ds) for ds in ("Fallacies", "Rules")}
        r = self.run_tool(props, list(extra) + ["--apply"])
        self.assertEqual(r.returncode, 2, (r.returncode, r.stdout, r.stderr))
        for ds, blob in before.items():
            self.assertEqual(self.read(ds), blob, f"{ds} a ete modifie malgre le refus")
        self.assertIn("rien n'a ete ecrit", r.stderr)
        if needle:
            self.assertIn(needle, r.stderr)
        return r

    def test_valeur_actuelle_perimee(self):
        self.assert_refus([self.prop(current="une autre valeur", proposed="x")],
                          needle="la valeur actuelle n'est plus celle de la proposition")

    def test_cle_absente(self):
        self.assert_refus([self.prop(pk="zzz", current="Titre un, avec virgule")],
                          needle="cle absente du CSV")

    def test_colonne_inconnue(self):
        self.assert_refus([self.prop(column="nawak")], needle="colonne inconnue")

    def test_colonne_structurelle(self):
        self.assert_refus([self.prop(column="path", current="/a", proposed="/z")],
                          needle="colonne hors perimetre")

    def test_famille_structurelle(self):
        self.assert_refus([self.prop(column="Famille", current="", proposed="x")],
                          needle="structure de famille")

    def test_lien_transverse_structurel(self):
        self.assert_refus([self.prop(column="crossLink_Leverages", current="", proposed="x")],
                          needle="lien transverse")

    def test_deux_propositions_sur_la_meme_cellule(self):
        self.assert_refus([
            self.prop(current="Titre un, avec virgule", proposed="a"),
            self.prop(current="Titre un, avec virgule", proposed="b"),
        ], needle="deux propositions sur la meme cellule")

    def test_seuil_non_franchi(self):
        self.assert_refus([self.prop(current="Titre un, avec virgule", proposed="x", votes=4)],
                          needle="seuil 5 non franchi")

    def test_valeur_proposee_identique(self):
        self.assert_refus([self.prop(current="Titre un, avec virgule",
                                     proposed="Titre un, avec virgule")],
                          needle="identique a l'actuelle")

    def test_jeu_inconnu(self):
        self.assert_refus([self.prop(dataset="Albums")], needle="jeu inconnu")

    def test_pr_deja_ouverte_sur_le_jeu(self):
        prs = os.path.join(self.dir, "open.json")
        with open(prs, "w", encoding="utf-8") as fh:
            json.dump({"open": ["Fallacies"]}, fh)
        self.assert_refus([self.prop(current="Titre un, avec virgule", proposed="x")],
                          extra=["--open-prs", prs], needle="PR CSV est deja ouverte")

    def test_scenarii_sans_colonne_de_cle(self):
        self.write("Scenarii", (BOM + "path,titre\r\n/s1,Un\r\n".encode()))
        self.assert_refus([self.prop(dataset="Scenarii", pk="x", column="titre",
                                     current="", proposed="y")],
                          needle="la cle « guid » n'est pas dans l'en-tete")

    def test_une_seule_refusee_bloque_tout(self):
        self.assert_refus([
            self.prop(current="Titre un, avec virgule", proposed="valide"),
            self.prop(pk="2", column="text_fr", current="perimee", proposed="x"),
        ])

    def test_famille_capitalisee_structurelle(self):
        """La casse REELLE des en-tetes : `Family_ru` est la meme structure que `family_ru`.

        Sans la regle lue sans sa casse, une colonne de famille tombe dans « colonne inconnue »,
        le message que le dictionnaire des raisons existe pour eviter.
        """
        for col in ("Family_ru", "Subfamily_pt", "Subsubfamily_fa"):
            r = self.assert_refus([self.prop(column=col)], needle="structure de famille")
            self.assertNotIn("colonne inconnue", r.stderr)

    def test_categorie_traduite_structurelle(self):
        """`category_ru` est une structure de famille ; le refus tombe avant toute lecture du CSV."""
        for col in ("category_ru", "subcategory_fa"):
            r = self.assert_refus([self.prop(dataset="Scenarii", column=col)],
                                  needle="structure de famille")
            self.assertNotIn("colonne inconnue", r.stderr)

    def test_colonne_de_travail_refusee_avec_sa_raison(self):
        for col in ("Remarques", "latin1", "niveau"):
            r = self.assert_refus([self.prop(column=col)], needle="colonne de travail")
            self.assertNotIn("colonne inconnue", r.stderr)

    def test_compteur_de_longueur_refuse_avec_sa_raison(self):
        for col in ("LTfr", "Lfr115", "Lxfr145", "LTen", "Len115", "Lxen145"):
            r = self.assert_refus([self.prop(column=col)], needle="compteur de longueur")
            self.assertNotIn("colonne inconnue", r.stderr)

    def test_votes_booleen_refuse(self):
        """`True` est un `int` en Python : sans la garde, `"votes": true` vaut 1 vote.

        Le seuil est pose a 1 pour que la garde CHANGE le comportement, pas seulement le
        message : sans elle, `true` franchit le seuil et le fichier est ecrit.
        """
        for votes in (True, False):
            self.assert_refus([self.prop(current="Titre un, avec virgule", proposed="x",
                                         votes=votes)],
                              extra=["--min-votes", "1"], needle="« votes » doit etre un entier")

    def test_cle_portee_par_deux_enregistrements(self):
        """Un doublon de cle ne va pas en silence au premier enregistrement."""
        self.write("Fallacies", FALLACIES_CLE_DOUBLE)
        r = self.assert_refus([self.prop(pk="2", current="Deux\r\nlignes", proposed="Une")],
                              needle="cle dupliquee dans le CSV")
        self.assertIn("2 enregistrements", r.stderr)
        self.assertNotIn("absente", r.stderr)

    def test_doublon_de_cle_non_vise_ne_bloque_pas(self):
        """Le refus porte sur la cle VISEE : un doublon ailleurs ne rend pas sa cellule ambigue.

        Ce cas epingle une limite CHOISIE, dit dans la fiche : il doit rougir si un jour le
        refus s'elargit a tout doublon du fichier.
        """
        self.write("Fallacies", FALLACIES_CLE_DOUBLE)
        r = self.run_tool([self.prop(pk="1", current="Titre un, avec virgule", proposed="T")],
                          ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        # Octet pour octet : la seule difference est la cellule visee (`T` s'ecrit nu).
        want = FALLACIES_CLE_DOUBLE.replace(
            b'1,/a,"Titre un, avec virgule","title one"\r\n', b'1,/a,T,"title one"\r\n')
        self.assertNotEqual(want, FALLACIES_CLE_DOUBLE)  # le temoin est bien present
        self.assertEqual(self.read("Fallacies"), want)

    def test_colonne_deux_fois_dans_l_en_tete(self):
        self.write("Fallacies", FALLACIES_COLONNE_DOUBLE)
        r = self.assert_refus([self.prop(current="Titre un, avec virgule", proposed="x")],
                              needle="colonne dupliquee dans l'en-tete")
        self.assertIn("2 occurrences", r.stderr)

    def test_colonne_de_cle_deux_fois_dans_l_en_tete(self):
        self.write("Fallacies", FALLACIES_CLE_EN_TETE_DOUBLE)
        self.assert_refus([self.prop(column="text_fr", current="Titre un, avec virgule",
                                     proposed="x")],
                          needle="la colonne de cle")

    def test_etat_non_proposable_refuse(self):
        """La garde d'etat avait un defaut sans temoin : neutralisee, la suite restait verte.

        Lecture du merger du 2026-12-09 (#2570 c.7550928226) : des quatre gardes neutralisees
        une a une, trois allumaient chacune un cas, celle-ci aucun. Une proposition close, ou
        dont la PR est deja ouverte, n'a plus a etre ecrite ; `pr-open` et `closed` sont des
        etats prevus par le modele, pas des valeurs absurdes. Le controle positif est dans le
        meme cas : sans lui, une garde qui refuserait TOUT passerait pour un temoin.
        """
        for etat in ("rejected", "closed", "pr-open"):
            r = self.assert_refus([self.prop(current="Titre un, avec virgule", proposed="x",
                                             state=etat)])
            # Le libelle dit « non proposable » (P24-115) : ce sont des etats prevus par le
            # modele ; « inattendu » laissait croire a une valeur hors modele.
            self.assertIn(f"etat « {etat} » non proposable", r.stderr)
            self.assertNotIn("inattendu", r.stderr)
        for etat in ("open", "threshold-reached"):
            self.write("Fallacies", FALLACIES)
            r = self.run_tool([self.prop(current="Titre un, avec virgule", proposed="T",
                                         state=etat)], ["--apply"])
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(b'T,"title one"', self.read("Fallacies"))

    def test_cle_vide_refusee(self):
        """Une proposition sans cle n'ecrit pas dans l'enregistrement qui n'en a pas.

        Constat 8.2 de la contre-revue po-2023 (#2570 c.7549338376) : sur un fichier dont un
        enregistrement a la cle vide, « pk: "" » ecrivait sa cellule et sortait 0. Le corpus
        reel porte 0 cle vide (mesure du 2026-12-10) : le defaut etait prevenu par accident,
        pas par une garde. Le controle positif est dans le meme cas : sur le MEME fichier,
        une cle qui designe quelqu'un ecrit — sans quoi un refus de tout passerait pour un
        temoin.
        """
        self.write("Fallacies", FALLACIES_CLE_VIDE)
        self.assert_refus([self.prop(pk="", current="Sans cle", proposed="ecrit quand meme")],
                          needle="cle vide")
        r = self.run_tool([self.prop(pk="1", current="Titre un, avec virgule", proposed="T")],
                          ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b'1,/a,T,"title one"', self.read("Fallacies"))

    def test_cle_faite_d_espaces_refusee(self):
        """Une cle faite d'espaces n'ecrit pas dans l'enregistrement a la cle faite d'espaces.

        Lecture du merger de #2575 (2026-12-10, c.7575111767) : le `.strip()` retire de la
        garde de cle vide SURVIVAIT -- une cle faite seulement d'espaces n'avait aucun temoin.
        L'appariement des cles est exact : une telle cle ne trouve qu'un enregistrement dont
        la cellule de cle est faite des MEMES espaces. Le cas a donc besoin de cet
        enregistrement : sans lui, le refus viendrait d'ailleurs (« cle absente du CSV ») et
        le defaut resterait invisible. Defaut rejoue avant le temoin : sortie 0, la cellule
        ecrite. Controle positif dans le meme cas, sur le MEME fichier.
        """
        self.write("Fallacies", FALLACIES_CLE_ESPACES)
        self.assert_refus([self.prop(pk="  ", current="Sans cle, espaces",
                                     proposed="ecrit quand meme")], needle="cle vide")
        r = self.run_tool([self.prop(pk="1", current="Titre un, avec virgule", proposed="T")],
                          ["--apply"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b'1,/a,T,"title one"', self.read("Fallacies"))
        self.assertIn(b'  ,/b,"Sans cle, espaces","no key"', self.read("Fallacies"))


class Formes(Base):
    def test_essai_a_blanc_n_ecrit_rien(self):
        before = self.read("Fallacies")
        r = self.run_tool([self.prop(current="Titre un, avec virgule", proposed="x")])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read("Fallacies"), before)
        self.assertIn("essai a blanc", r.stdout)

    def test_corps_de_pr(self):
        out = os.path.join(self.dir, "body.md")
        r = self.run_tool([self.prop(current="Titre un, avec virgule", proposed="x",
                                     reason="parce que | la raison")],
                          ["--apply", "--body-out", out])
        self.assertEqual(r.returncode, 0, r.stderr)
        body = open(out, encoding="utf-8").read()
        self.assertIn(PATHS["Fallacies"], body)
        self.assertIn("`git diff --numstat` attendu", body)
        self.assertIn("Ce qui n'est pas verifie", body)
        self.assertIn("parce que / la raison", body)   # le `|` ne casse pas le tableau
        self.assertNotIn("\r", body)

    def test_auto_test_de_l_outil_est_vert(self):
        """L'auto-test de l'outil est un contrat visible : la suite l'exige vert.

        Sans ce cas, une garde interne (le verificateur independant) peut etre neutralisee
        sans qu'aucun test ne rougisse : la suite, elle, compare aux octets et voit la meme
        chose. L'auto-test porte les cas qui n'existent QUE la (mutation hors plan vue,
        encodage, spans) : le laisser muet, c'est perdre ce filet sans le dire.
        """
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--self-test"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("auto-test : VERT", r.stdout)

    def test_liste_fermee(self):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--list-columns"], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        for col in ("text_fr", "desc_zh", "example_fa", "nom_vulgarisé"):
            self.assertIn(col, r.stdout)
        for col in ("path", "crossLink_Leverages", "print_and_play", "svg_color"):
            self.assertNotIn(col, r.stdout)

    def test_liste_avec_raisons(self):
        """`--list-columns --reasons` rend le compte d'un en-tete REEL : par statut, puis par raison.

        C'est l'instrument du compte « refusées avec leur raison / sans raison » que publie la
        fiche ; un compte qui ne saurait pas voir un 1 ne vaut rien.
        """
        cmd = [sys.executable, "-I", "-X", "utf8", TOOL, "--list-columns", "Fallacies", "--reasons",
               "--repo", self.dir]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("en-tete : 5 colonnes | ecrivables 3 | refusees avec leur raison 2 | "
                      "sans raison 0", r.stdout)
        self.assertIn("cle de jointure", r.stdout)
        self.assertNotIn("SANS RAISON", r.stdout)
        # une colonne que rien ne nomme est comptee ET nommee : le trou ne peut pas etre muet
        self.write("Fallacies", BOM + "PK,path,text_fr,text_en,colonne_sans_raison\r\n".encode()
                   + '1,/a,"T","t",x\r\n'.encode())
        r2 = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn("ecrivables 2 | refusees avec leur raison 2 | sans raison 1", r2.stdout)
        self.assertIn("SANS RAISON (1) : colonne_sans_raison", r2.stdout)

    def test_liste_avec_raisons_scenarii_et_cle_guid(self):
        """Scenarii se cle sur `guid`, sa derniere colonne (P24-122, #2581 ; P24-139).

        Deux mutants voisins : la cle remise a `ScenarioGuid` (l'outil ne trouve plus la
        colonne du CSV) et la raison de `guid` retiree de STRUCTURAL (l'en-tete reel a alors
        une colonne SANS RAISON). Le cas lit les deux sur un en-tete de forme reelle : `guid`
        en derniere colonne, quatre colonnes ecrivables, une refusee avec sa raison.
        """
        self.write("Scenarii", SCENARII_FICTIF)
        cmd = [sys.executable, "-I", "-X", "utf8", TOOL, "--list-columns", "Scenarii", "--reasons",
               "--repo", self.dir]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("== Scenarii (cle : guid)", r.stdout)
        self.assertIn("en-tete : 5 colonnes | ecrivables 4 | refusees avec leur raison 1 | "
                      "sans raison 0", r.stdout)
        self.assertIn("refusees x1 (cle de jointure) : guid", r.stdout)
        self.assertNotIn("SANS RAISON", r.stdout)

    def test_aucune_proposition_lue(self):
        r = self.run_tool([])
        self.assertEqual(r.returncode, 1)
        self.assertIn("aucune proposition", r.stderr)

    def test_json_invalide(self):
        pf = os.path.join(self.dir, "bad.jsonl")
        with open(pf, "w", encoding="utf-8") as fh:
            fh.write("{pas du json}\n")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--proposals", pf, "--repo", self.dir],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("JSON invalide", r.stderr)

    def test_champ_manquant(self):
        pf = os.path.join(self.dir, "bad.jsonl")
        open(pf, "w", encoding="utf-8").write('{"dataset": "Fallacies"}\n')
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--proposals", pf, "--repo", self.dir],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("champs manquants", r.stderr)


class Verificateur(unittest.TestCase):
    """Les trois refus de FORME du verificateur independant, un cas par garde.

    La suite prend l'outil par la ligne de commande : elle ne peut pas tendre a `verify` un
    fichier qu'un outil sain n'ecrit jamais (BOM change, un enregistrement de plus, un
    terminateur change). C'est l'auto-test de l'outil qui les lui tend (son etape 7b a 7d) ;
    chaque cas exige LA ligne de sa garde. Le code de sortie de `--self-test` est l'affaire de
    `Formes.test_auto_test_de_l_outil_est_vert` : ici seule la ligne compte, pour que la garde
    retiree rougisse SON cas et celui-la seul. Relecture d'ai-01 de #2679 (23/12,
    c.7974166550) : chacune des trois gardes, retiree, laissait la suite entiere verte.
    """

    def _lignes_auto_test(self):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--self-test"], capture_output=True,
                           text=True, encoding="utf-8")
        return r.stdout + r.stderr

    def test_le_verificateur_refuse_un_bom_change(self):
        self.assertIn("7b verificateur : BOM change vu : OK", self._lignes_auto_test())

    def test_le_verificateur_refuse_un_enregistrement_de_plus(self):
        self.assertIn("7c verificateur : nombre d'enregistrements vu : OK",
                      self._lignes_auto_test())

    def test_le_verificateur_refuse_un_terminateur_change(self):
        self.assertIn("7d verificateur : terminateur vu : OK", self._lignes_auto_test())


GIT = shutil.which("git")


def _retirer(chemin):
    """`rmtree` qui leve le bit de lecture seule avant de reessayer.

    Sous Windows, les objets d'un depot git en port un : un `rmtree` a l'aveugle les laisse
    la, et chaque cas qui versionne une copie fuirait son repertoire temporaire.
    """
    def lever(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)

    if sys.version_info >= (3, 12):
        shutil.rmtree(chemin, onexc=lever)
    else:
        shutil.rmtree(chemin, onerror=lever)


class Depot(Base):
    """Les copies dans un depot git jetable : `git diff --numstat` s'y lit.

    git est l'instrument qui dit ce que git compte. Le compte que l'outil annonce est compare
    au sien : les CSV du repertoire jetable sont poses dans l'index (`git add`), l'outil ecrit
    sa copie, et `git diff --numstat` lit ce qui a change. git absent du chemin de recherche,
    le cas ROUGIT en le nommant : un compte non compare n'est pas un compte verifie.
    """

    def setUp(self):
        super().setUp()
        self.addCleanup(_retirer, self.dir)

    def versionner(self):
        """Pose les CSV du repertoire jetable dans l'index d'un depot git neuf."""
        if not GIT:
            self.fail("git absent du chemin de recherche : le compte annonce n'a pas ete "
                      "compare au numstat d'une copie versionnee (NON MESURE)")
        self.git("init", "-q")
        self.git("add", "-f", "--", "Cards")

    def git(self, *args):
        cmd = [GIT, "-c", "core.autocrlf=false", *args]
        r = subprocess.run(cmd, cwd=self.dir, capture_output=True, text=True,
                           encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def numstat(self, dataset):
        """(ajoutees, retirees) que git compte entre son index et la copie ecrite."""
        sortie = self.git("diff", "--numstat", "--", PATHS[dataset])
        if not sortie.strip():
            return (0, 0)
        ajoutees, retirees, _chemin = sortie.split("\t", 2)
        return int(ajoutees), int(retirees)

    @staticmethod
    def annonce(r):
        """(ajoutees, retirees) que l'outil annonce sur sa sortie standard."""
        m = re.search(r"numstat attendu (\d+)/(\d+)", r.stdout)
        if not m:
            raise AssertionError("pas de compte annonce sur la sortie standard :\n"
                                 + r.stdout + r.stderr)
        return int(m.group(1)), int(m.group(2))

    def ecrire(self, props, extra=()):
        r = self.run_tool(props, ["--apply", *extra])
        if r.returncode != 0:
            raise AssertionError(f"sortie {r.returncode} :\n{r.stdout}{r.stderr}")
        return r


class EnregistrementsMultilignes(Depot):
    """#2578 : l'outil n'ecrivait dans un enregistrement que s'il tenait sur UNE ligne physique.

    Tout autre — les 15 regles du corpus, et tout sophisme dont une cellule porte un saut de
    ligne — etait refuse : sortie 1, 0 octet ecrit, et un seul refusait tout le lot. La garde
    predisait « toutes les lignes de l'enregistrement touche » et mesurait les lignes
    changees : les deux ne pouvaient pas etre egales des qu'une ligne ne changeait pas.

    Chaque cas lit quatre choses : le code de sortie, les octets de la copie (attendus ecrits
    a la main), le compte ANNONCE par l'outil et celui de `git diff --numstat` sur la copie
    versionnee. Un compte est un couple (ajoutees, retirees).
    """

    def setUp(self):
        super().setUp()
        self.write("Fallacies", FALLACIES_MULTI)
        self.versionner()

    def test_une_cellule_changee_et_une_ligne_de_l_enregistrement_inchangee(self):
        """Le temoin du defaut : trois lignes physiques, la derniere change, les deux autres non."""
        prop = self.prop(pk="3", column="text_en", current="three", proposed="three (proposé)")
        r = self.run_tool([prop])                      # essai a blanc
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("essai a blanc", r.stdout)
        self.assertEqual(self.annonce(r), (1, 1))
        self.assertEqual(self.read("Fallacies"), FALLACIES_MULTI)
        r = self.ecrire([prop])
        self.assertEqual(self.annonce(r), (1, 1))
        self.assertIn("enregistrement(s) touche(s) 1, numstat attendu 1/1", r.stdout)
        want = FALLACIES_MULTI.replace(b'"three"', "three (proposé)".encode())
        self.assertNotEqual(want, FALLACIES_MULTI)    # le temoin est bien present
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 1))

    def test_valeur_qui_ajoute_une_fin_de_ligne(self):
        prop = self.prop(pk="2", column="text_en", current="two lines", proposed="two\r\nlines")
        r = self.ecrire([prop])
        self.assertEqual(self.annonce(r), (2, 1))     # la ligne changee, et une de plus
        want = FALLACIES_MULTI.replace(b'"two lines"', b'"two\r\nlines"')
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (2, 1))

    def test_valeur_qui_retire_une_fin_de_ligne(self):
        prop = self.prop(pk="3", column="text_fr", current="Trois\nlignes\nphysiques",
                         proposed="Trois\nphysiques")
        r = self.ecrire([prop])
        self.assertEqual(self.annonce(r), (0, 1))     # une ligne retiree, aucune ajoutee
        want = FALLACIES_MULTI.replace(b'"Trois\nlignes\nphysiques"', b'"Trois\nphysiques"')
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (0, 1))

    def test_une_ligne_ajoutee_aucune_retiree(self):
        prop = self.prop(pk="3", column="text_fr", current="Trois\nlignes\nphysiques",
                         proposed="Trois\nlignes\nautant\nphysiques")
        r = self.ecrire([prop])
        self.assertEqual(self.annonce(r), (1, 0))
        want = FALLACIES_MULTI.replace(b'"Trois\nlignes\nphysiques"',
                                       b'"Trois\nlignes\nautant\nphysiques"')
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 0))

    def test_cellule_d_une_ligne_dans_un_enregistrement_de_deux(self):
        """La cellule tient sur une ligne physique, l'enregistrement sur deux."""
        prop = self.prop(pk="4", column="text_fr", current="Quatre", proposed="Quatre (proposé)")
        r = self.ecrire([prop])
        self.assertEqual(self.annonce(r), (1, 1))
        want = FALLACIES_MULTI.replace(b'"Quatre"', "Quatre (proposé)".encode())
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 1))

    def test_lot_mixte_une_ligne_et_plusieurs_lignes(self):
        """Un enregistrement d'une ligne et un de trois : deux lignes changees, pas quatre."""
        r = self.ecrire([
            self.prop(pk="1", column="text_en", current="title one",
                      proposed="title one (proposé)"),
            self.prop(pk="3", column="text_en", current="three", proposed="three (proposé)"),
        ])
        self.assertEqual(self.annonce(r), (2, 2))
        self.assertIn("enregistrement(s) touche(s) 2, numstat attendu 2/2", r.stdout)
        want = (FALLACIES_MULTI.replace(b'"title one"', "title one (proposé)".encode())
                .replace(b'"three"', "three (proposé)".encode()))
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (2, 2))

    def test_lot_mixte_trois_formes_de_compte(self):
        """1/1, 2/1 et 0/1 : le compte du lot est la somme des trois, 3/3."""
        r = self.ecrire([
            self.prop(pk="1", column="text_en", current="title one",
                      proposed="title one (proposé)"),
            self.prop(pk="2", column="text_en", current="two lines", proposed="two\r\nlines"),
            self.prop(pk="3", column="text_fr", current="Trois\nlignes\nphysiques",
                      proposed="Trois\nphysiques"),
        ])
        self.assertEqual(self.annonce(r), (3, 3))
        want = (FALLACIES_MULTI.replace(b'"title one"', "title one (proposé)".encode())
                .replace(b'"two lines"', b'"two\r\nlines"')
                .replace(b'"Trois\nlignes\nphysiques"', b'"Trois\nphysiques"'))
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (3, 3))

    def test_deux_cellules_de_la_meme_ligne_physique_comptent_pour_une(self):
        r = self.ecrire([
            self.prop(pk="3", column="text_en", current="three", proposed="three (proposé)"),
            self.prop(pk="3", column="nom_vulgarisé", current="Le cheval", proposed="Le loup"),
        ])
        self.assertEqual(self.annonce(r), (1, 1))
        self.assertIn("2 cellule(s), enregistrement(s) touche(s) 1, numstat attendu 1/1",
                      r.stdout)
        want = (FALLACIES_MULTI.replace(b'"three"', "three (proposé)".encode())
                .replace(b"Le cheval", b"Le loup"))
        self.assertNotEqual(want, FALLACIES_MULTI)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 1))

    def test_lignes_repetees_le_compte_est_celui_de_git_pas_celui_de_difflib(self):
        """La mesure du compte doit etre minimale : celle de `difflib` ne l'est pas.

        L'outil avant #2578 mesurait par la diff de `difflib`. Remplacee par elle, une mesure
        exacte coute ici deux lignes de trop (2 ajoutees, 3 retirees pour 1 et 2) : la garde
        croit a une ecriture hors plan et refuse — sortie 1, rien d'ecrit, sur un enregistrement
        en regle. git, lui, compte 1 / 2. Le cas epingle les trois comptes.
        """
        self.write("Fallacies", FALLACIES_LIGNES_REPETEES)
        self.versionner()
        cellule = "\r\n".join([_LIGNE_REPETEE, _LIGNE_REPETEE, "8,/h,loup,souris", _LIGNE_REPETEE])
        propose = "\r\n".join([_LIGNE_REPETEE, "8,/h,loup,souris", "8,/h,loup,souris"])
        r = self.ecrire([self.prop(pk="2", current=cellule, proposed=propose)])
        self.assertEqual(self.annonce(r), (1, 2))
        want = FALLACIES_LIGNES_REPETEES.replace(('"' + cellule + '"').encode(),
                                                 ('"' + propose + '"').encode())
        self.assertNotEqual(want, FALLACIES_LIGNES_REPETEES)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 2))
        # Le temoin voit un 1 : sur ces memes octets, la diff de `difflib` compte autre chose.
        ops = difflib.SequenceMatcher(None, FALLACIES_LIGNES_REPETEES.splitlines(),
                                      want.splitlines(), autojunk=False).get_opcodes()
        self.assertEqual((sum(j2 - j1 for t, _i1, _i2, j1, j2 in ops if t != "equal"),
                          sum(i2 - i1 for t, i1, i2, _j1, _j2 in ops if t != "equal")),
                         (2, 3))

    def test_dernier_enregistrement_multi_lignes_sans_terminateur(self):
        self.write("Fallacies", FALLACIES_MULTI_SANS_TERMINATEUR)
        self.versionner()
        r = self.ecrire([self.prop(pk="5", column="text_en", current="five",
                                   proposed="five (proposé)")])
        self.assertEqual(self.annonce(r), (1, 1))
        want = FALLACIES_MULTI_SANS_TERMINATEUR.replace(b'"five"', "five (proposé)".encode())
        self.assertNotEqual(want, FALLACIES_MULTI_SANS_TERMINATEUR)
        self.assertEqual(self.read("Fallacies"), want)
        self.assertEqual(self.numstat("Fallacies"), (1, 1))

    def test_corps_de_pr_le_compte_d_un_enregistrement_multi_lignes(self):
        out = os.path.join(self.dir, "body.md")
        self.ecrire([self.prop(pk="2", column="text_en", current="two lines",
                               proposed="two\r\nlines")], ["--body-out", out])
        with open(out, encoding="utf-8") as fh:
            body = fh.read()
        self.assertIn("`git diff --numstat` attendu : `2 1` (1 enregistrement(s) touche(s)).",
                      body)
        self.assertEqual(self.numstat("Fallacies"), (2, 1))

    def test_deux_enregistrements_adjacents_qui_se_repondent_lot_refuse_puis_un_par_un(self):
        """La limite choisie : quand les deux comptes divergent, rien n'est ecrit.

        Dans un lot de plusieurs enregistrements, une ligne interne de la cellule de l'un peut
        egaler une ligne d'un autre : l'alignement du fichier entier la reutilise, et git compte
        moins que la somme des comptes par enregistrement. Annoncer cette somme serait un faux
        compte. L'outil refuse, nomme la cause et la sortie ; les memes propositions une par une
        passent, et donnent les octets que le lot aurait donne.
        """
        self.write("Fallacies", FALLACIES_ADJACENTS)
        self.versionner()
        un = self.prop(pk="1", current="a", proposed="a\na\na")
        deux = self.prop(pk="2", current="a\na\na", proposed="a")
        r = self.run_tool([un, deux], ["--apply"])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("ERREUR verification interne, rien n'a ete ecrit : compte de lignes : spans "
                      "4/4, diff du fichier 3/3", r.stderr)
        self.assertIn("proposez-les un par un", r.stderr)
        self.assertNotIn("numstat attendu", r.stdout)
        self.assertEqual(self.read("Fallacies"), FALLACIES_ADJACENTS)
        self.assertEqual(self.numstat("Fallacies"), (0, 0))
        # Le temoin voit un 3 : ecrit, ce lot vaut 3 / 3 pour git, et non les 4 / 4 de la somme.
        # (`a` s'ecrit sans guillemets : l'outil n'en met que s'il faut.)
        lot = (FALLACIES_ADJACENTS.replace(b'1,/a,"a",x', b'1,/a,"a\na\na",x')
               .replace(b'2,/b,"a\na\na",y', b"2,/b,a,y"))
        self.assertNotEqual(lot, FALLACIES_ADJACENTS)
        self.write("Fallacies", lot)
        self.assertEqual(self.numstat("Fallacies"), (3, 3))
        # La sortie : une proposition a la fois. Chacune annonce ce que git compte sur sa copie.
        self.write("Fallacies", FALLACIES_ADJACENTS)
        r = self.ecrire([un])
        self.assertEqual((self.annonce(r), self.numstat("Fallacies")), ((3, 1), (3, 1)))
        self.git("add", "-f", "--", "Cards")            # la copie devient la reference
        r = self.ecrire([deux])
        self.assertEqual((self.annonce(r), self.numstat("Fallacies")), ((1, 3), (1, 3)))
        self.assertEqual(self.read("Fallacies"), lot)


# ---------------------------------------------------------------- rejeu sur le corpus reel
def _cellules(chemin):
    """Les enregistrements d'un CSV, lus par le module `csv` : l'instrument INDEPENDANT de
    l'outil, qui a son propre lecteur, en octets."""
    with open(chemin, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh))


def _lignes_physiques(row):
    """Lignes physiques d'un enregistrement lu par `csv` : une, plus une par saut de ligne
    porte par une de ses cellules."""
    return 1 + sum(cell.count("\n") for cell in row)


def _colonnes_et_cle(dataset):
    """Les colonnes ecrivables et la colonne de cle, lues sur la sortie de l'outil — ce
    qu'un utilisateur lirait (`--list-columns`)."""
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--list-columns", dataset],
                       capture_output=True, text=True, encoding="utf-8")
    lignes = r.stdout.splitlines()
    cle = re.search(r"\(cle : (\S+)\)", lignes[0]) if lignes else None
    if r.returncode != 0 or not cle:
        raise SystemExit(f"--list-columns {dataset} : sortie {r.returncode}, pas de colonne "
                         f"de cle lue :\n{r.stdout}{r.stderr}")
    return [l.strip() for l in lignes[1:]], cle.group(1)


def _proposer(td, rel, src_bytes, props):
    """Des propositions sur COPIE, en un seul lot. Rend (sortie, annonce, numstat de git, octets
    apres, journal)."""
    dst = os.path.join(td, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as fh:
        fh.write(src_bytes)

    def git(*args):
        r = subprocess.run([GIT, "-c", "core.autocrlf=false", *args], cwd=td,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} : sortie {r.returncode}\n{r.stderr}")
        return r.stdout

    git("init", "-q")
    git("add", "-f", "--", "Cards")
    pj = os.path.join(td, "p.jsonl")
    with open(pj, "w", encoding="utf-8", newline="\n") as fh:
        for prop in props:
            fh.write(json.dumps(prop, ensure_ascii=False) + "\n")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--proposals", pj,
                        "--repo", td, "--apply"], capture_output=True, text=True,
                       encoding="utf-8")
    m = re.search(r"numstat attendu (\d+)/(\d+)", r.stdout)
    annonce = (int(m.group(1)), int(m.group(2))) if m else None
    champs = git("diff", "--numstat", "--", rel).split("\t")
    numstat = (int(champs[0]), int(champs[1])) if len(champs) >= 3 else (0, 0)
    with open(dst, "rb") as fh:
        apres = fh.read()
    return r.returncode, annonce, numstat, apres, r.stdout + r.stderr


def _rejeu_jeu(dataset, racine=None):
    """Joue une proposition par enregistrement de plusieurs lignes physiques du jeu, chacune sur
    sa copie, puis toutes celles qui ajoutent des fins de ligne en un seul lot. Rend
    (propositions, rouges, lot — True, False ou None s'il n'y en a pas —, enregistrements du
    lot), la chaîne « cle-absente » si la colonne de cle n'est pas dans l'en-tete (le jeu n'est
    pas rejouable : l'outil n'y adresse aucun enregistrement), ou None si le rejeu n'a rien pu
    jouer. `racine` : la racine du depot, ou un dossier de jeux fictifs (la suite)."""
    src = os.path.join(racine or REPO, PATHS[dataset])
    if not os.path.isfile(src):
        print(f"REJEU CORPUS : ABSENT — {PATHS[dataset]} introuvable depuis la suite "
              f"(NON MESURE)")
        return None
    with open(src, "rb") as fh:
        src_bytes = fh.read()
    rows = _cellules(src)
    entete, cles = rows[0], rows[1:]
    editables, cle = _colonnes_et_cle(dataset)
    editables = [c for c in editables if c in entete]
    multi = [i for i, row in enumerate(cles) if _lignes_physiques(row) > 1]
    print(f"== {dataset} : {len(cles)} enregistrements, {len(multi)} de plusieurs lignes "
          f"physiques (lus par le module csv), {len(editables)} colonnes ecrivables dans "
          f"l'en-tete, cle « {cle} »", flush=True)
    if cle not in entete:
        print(f"{dataset} : NON REJOUABLE — la colonne de cle « {cle} » n'est pas dans "
              f"l'en-tete : l'outil ne peut adresser aucun enregistrement de ce jeu (mesure, "
              f"pas un defaut du rejeu)")
        return "cle-absente"
    if not editables:
        print(f"{dataset} : aucune colonne ecrivable dans l'en-tete (NON MESURE)")
        return None
    taches = []
    for i in multi:
        row = cles[i]
        # Deux propositions par enregistrement, chacune sur sa copie. (a) la premiere colonne
        # ecrivable : la valeur proposee AJOUTE des fins de ligne. (b) la premiere colonne
        # ecrivable dont la cellule porte un saut de ligne DANS CET enregistrement : la valeur
        # proposee les retire toutes — la forme la plus lourde du corpus (une regle de 265
        # lignes, un sophisme de 17).
        porteuses = [c for c in editables if "\n" in row[entete.index(c)]]
        choix = [("ajoute", editables[0])] + ([("retire", porteuses[0])] if porteuses else [])
        for forme, col in choix:
            cellule = row[entete.index(col)]
            if forme == "retire":
                propose = cellule.replace("\r\n", " ").replace("\n", " ")
            else:
                propose = cellule + "\n\nLigne ajoutee par le rejeu (#2578)."
            taches.append((i, entete.index(col), forme, propose, {
                "dataset": dataset, "pk": row[entete.index(cle)], "column": col,
                "current_value": cellule, "proposed_value": propose,
                "reason": "rejeu du corpus reel (#2578), sur copie", "votes": 6}))
    base = tempfile.mkdtemp(prefix="c2478-")
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            resultats = list(ex.map(
                lambda t: _proposer(tempfile.mkdtemp(prefix="copie-", dir=base),
                                    PATHS[dataset], src_bytes, [t[4]]),
                taches))
        # Puis toutes les propositions (a) EN UN SEUL LOT : les enregistrements multi-lignes
        # d'un jeu y sont tous touches a la fois — les 15 regles y sont voisines, la forme ou
        # l'alignement du fichier entier peut reutiliser une ligne d'un enregistrement pour un
        # autre. Le compte du lot doit etre celui de git ET la somme des comptes par enregistrement.
        lot_brut = None
        if multi:
            lot_brut = _proposer(tempfile.mkdtemp(prefix="lot-", dir=base), PATHS[dataset],
                                 src_bytes, [t[4] for t in taches if t[2] == "ajoute"])
    finally:
        _retirer(base)
    rouges = []
    formes = {"ajoute": 0, "retire": 0}
    une_ligne = sum(1 for t in taches if "\n" not in t[4]["current_value"])
    sommes = [0, 0]                      # la somme des comptes annonces des propositions (a)
    for (i, ci, forme, propose, p), (sortie, annonce, numstat, apres, journal) in zip(
            taches, resultats):
        formes[forme] += 1
        if forme == "ajoute" and annonce is not None:
            sommes[0] += annonce[0]
            sommes[1] += annonce[1]
        problemes = []
        if sortie != 0:
            problemes.append(f"sortie {sortie}")
        if annonce is None:
            problemes.append("aucun compte annonce")
        elif annonce != numstat:
            problemes.append(f"compte annonce {annonce[0]}/{annonce[1]}, numstat de git "
                             f"{numstat[0]} {numstat[1]}")
        try:
            avec = list(csv.reader(io.StringIO(apres.decode("utf-8-sig"), newline="")))
        except (UnicodeDecodeError, csv.Error) as exc:
            avec = None
            problemes.append(f"copie illisible par le module csv : {exc}")
        if avec is not None:
            if len(avec) != len(rows):
                problemes.append(f"{len(avec)} enregistrements apres, {len(rows)} avant")
            else:
                changes = [k for k in range(len(rows)) if avec[k] != rows[k]]
                colonnes = [j for j in range(len(rows[i + 1])) if avec[i + 1][j] != rows[i + 1][j]]
                if changes != [i + 1] or colonnes != [ci] or avec[i + 1][ci] != propose:
                    problemes.append(f"enregistrements changes {changes}, colonnes changees "
                                     f"{colonnes} (attendu [{i + 1}] et [{ci}])")
        if problemes:
            rouges.append((p["pk"], problemes, journal.strip().splitlines()[-2:]))
    print(f"{dataset} : {len(taches)} propositions, {len(taches) - len(rouges)} ecrites (sortie "
          f"0, UNE cellule, compte egal au numstat de git) ; {formes['ajoute']} ajoutent des "
          f"fins de ligne, {formes['retire']} en retirent ; {une_ligne} sur une cellule d'une "
          f"ligne physique, {len(taches) - une_ligne} sur une cellule multi-lignes")
    for pk, problemes, fin in rouges:
        print(f"  ROUGE pk={pk} : {' ; '.join(problemes)} | {' / '.join(fin)}")
    lot = None                           # None : aucun enregistrement multi-lignes, pas de lot
    if lot_brut is not None:
        sortie, annonce, numstat, apres, journal = lot_brut
        attendus = {i + 1: (t[1], t[3]) for i, t in zip(multi, [x for x in taches if x[2] == "ajoute"])}
        problemes = []
        if sortie != 0:
            problemes.append(f"sortie {sortie}")
        if annonce is None:
            problemes.append("aucun compte annonce")
        elif annonce != numstat:
            problemes.append(f"compte annonce {annonce[0]}/{annonce[1]}, numstat de git "
                             f"{numstat[0]} {numstat[1]}")
        elif annonce != tuple(sommes):
            problemes.append(f"compte annonce {annonce[0]}/{annonce[1]}, somme des comptes par "
                             f"enregistrement {sommes[0]}/{sommes[1]}")
        try:
            avec = list(csv.reader(io.StringIO(apres.decode("utf-8-sig"), newline="")))
        except (UnicodeDecodeError, csv.Error) as exc:
            avec = None
            problemes.append(f"copie illisible par le module csv : {exc}")
        if avec is not None:
            if len(avec) != len(rows):
                problemes.append(f"{len(avec)} enregistrements apres, {len(rows)} avant")
            else:
                changes = [k for k in range(len(rows)) if avec[k] != rows[k]]
                if changes != sorted(attendus):
                    problemes.append(f"enregistrements changes {changes}, attendus "
                                     f"{sorted(attendus)}")
                else:
                    for k, (ci, propose) in attendus.items():
                        colonnes = [j for j in range(len(avec[k])) if avec[k][j] != rows[k][j]]
                        if colonnes != [ci] or avec[k][ci] != propose:
                            problemes.append(f"enregistrement {k} : colonnes changees {colonnes}"
                                             f" (attendu [{ci}])")
        annonce_txt = (f"{annonce[0]}/{annonce[1]}" if annonce else "aucun")
        if problemes:
            print(f"  ROUGE lot unique ({len(multi)} enregistrements) : {' ; '.join(problemes)} | "
                  f"{' / '.join(journal.strip().splitlines()[-2:])}")
            lot = False
        else:
            print(f"{dataset} : lot unique — les {formes['ajoute']} propositions qui ajoutent des "
                  f"fins de ligne en UN lot de {len(multi)} enregistrements : sortie 0, compte "
                  f"annonce {annonce_txt}, egal au numstat de git et a la somme des comptes par "
                  f"enregistrement")
            lot = True
    return len(taches), len(rouges), lot, len(multi)


def rejeu_corpus(jeux=None, racine=None):
    """Le rejeu sur le corpus reel : tout enregistrement de plusieurs lignes physiques de CHACUN
    des quatre jeux (`JEUX_REJEU`) accepte une proposition sur COPIE, et le compte annonce est
    celui de `git diff --numstat` de la copie versionnee — chacun seul, puis tous ensemble.
    `racine` : la racine du depot, ou un dossier de jeux fictifs (la suite)."""
    jeux = list(JEUX_REJEU if jeux is None else jeux)
    racine = REPO if racine is None else racine
    if not GIT:
        print("REJEU CORPUS : ROUGE — git absent du chemin de recherche : le compte annonce "
              "n'a pas ete compare au numstat d'une copie versionnee (NON MESURE)")
        return 1

    def empreinte(dataset):
        chemin = os.path.join(racine, PATHS[dataset])
        if not os.path.isfile(chemin):
            return None
        with open(chemin, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    avant = {ds: empreinte(ds) for ds in jeux}
    total = rouges = non_joues = lots_rouges = non_rejouables = 0
    lots_verts = []
    for dataset in jeux:
        r = _rejeu_jeu(dataset, racine)
        if r == "cle-absente":
            non_rejouables += 1
            continue
        if r is None:
            non_joues += 1
            continue
        total += r[0]
        rouges += r[1]
        if r[2] is True:
            lots_verts.append(r[3])
        elif r[2] is False:
            lots_rouges += 1
    inchanges = all(empreinte(ds) == h for ds, h in avant.items() if h is not None)
    if non_joues:
        print(f"REJEU CORPUS : ROUGE — {non_joues} jeu(x) non joue(s) sur {len(jeux)} (NON MESURE)")
        return 1
    if total == 0:
        print("REJEU CORPUS : ROUGE — aucun enregistrement de plusieurs lignes physiques dans "
              f"aucun des {len(jeux)} jeux rejoues ({', '.join(jeux)}) : le rejeu n'a rien joue "
              "(NON MESURE)")
        return 1
    verdict = "VERT" if (rouges == 0 and lots_rouges == 0 and inchanges) else "ROUGE"
    arbres = "inchanges" if inchanges else "MODIFIES"
    lots = ""
    if lots_verts:
        lots += (f" ; {len(lots_verts)} lot(s) unique(s) ({' + '.join(map(str, lots_verts))} "
                 f"enregistrements) ecrit(s), compte egal au numstat et a la somme des comptes")
    if lots_rouges:
        lots += f" ; {lots_rouges} lot(s) unique(s) ROUGE(s)"
    if non_rejouables:
        lots += f" ; {non_rejouables} jeu(x) non rejouable(s), nomme(s) ci-dessus"
    print(f"REJEU CORPUS : {verdict} — {total} propositions, {total - rouges} ecrites, "
          f"{total - rouges} comptes egaux au numstat de git{lots} ; CSV de l'arbre {arbres}")
    return 0 if verdict == "VERT" else 1


class RejeuQuatreJeux(Base):
    """La population du rejeu sur le corpus reel : les QUATRE jeux du modele (#2578, P24-133).

    `rejeu_corpus()` nommait `Rules` et `Fallacies` en dur : `Virtues` et `Scenarii` n'etaient
    jamais rejoues, et un enregistrement multi-lignes qui serait apparu dans l'un des deux
    n'aurait rien rougi (revue de #2647, P3-1). Le corpus reel n'en compte aucun dans ces deux
    jeux (mesure du 2026-12-20 : 0 sur 223, 0 sur 167) : le temoin est un jeu FICTIF par jeu.
    """

    # Les deux cas qu'un retrait de jeu de `JEUX_REJEU` doit allumer.
    LONGS = ("test_la_population_du_rejeu_est_les_quatre_jeux_du_modele",
             "test_jeu_fictif_virtues_et_scenarii_acceptent_une_proposition_multi_lignes")
    # Le message que chaque cas doit rendre quand un jeu manque (revue NanoClaw 6432634278,
    # P3-2) : `assertIn(saute, r.stderr)` etait satisfait par le traceback, la docstring ou le
    # « Lists differ » du diff, sans que le message nomme le jeu. On exige le message lui-meme.
    MESSAGES = {
        "test_la_population_du_rejeu_est_les_quatre_jeux_du_modele":
            "jeux jamais rejoues : ['{saute}']",
        "test_jeu_fictif_virtues_et_scenarii_acceptent_une_proposition_multi_lignes":
            "{saute} n'a pas ete rejoue",
    }

    def test_la_population_du_rejeu_est_les_quatre_jeux_du_modele(self):
        """Sans sous-processus : `rejeu_corpus()` rejoue, dans l'ordre, Rules, Fallacies, Virtues,
        Scenarii. Les quatre noms sont ecrits ICI, jamais lus de `JEUX_REJEU` : une population
        retrecie doit rougir, pas se suivre."""
        if not GIT:
            self.skipTest("git absent du chemin de recherche")
        rejoues = []
        reel = globals()["_rejeu_jeu"]

        def factice(dataset, racine=None):
            rejoues.append(dataset)
            return (0, 0, None, 0)

        globals()["_rejeu_jeu"] = factice
        tampon = io.StringIO()
        try:
            with contextlib.redirect_stdout(tampon):
                rc = rejeu_corpus(racine=self.dir)
        finally:
            globals()["_rejeu_jeu"] = reel
        manquants = [j for j in ("Rules", "Fallacies", "Virtues", "Scenarii") if j not in rejoues]
        self.assertEqual(manquants, [], f"jeux jamais rejoues : {manquants} ; rejoues : {rejoues}")
        self.assertEqual(rejoues, ["Rules", "Fallacies", "Virtues", "Scenarii"])
        # Quatre jeux sans enregistrement multi-lignes : rien n'a ete joue, et le rejeu le dit.
        self.assertEqual(rc, 1)
        self.assertIn("REJEU CORPUS : ROUGE — aucun enregistrement de plusieurs lignes "
                      "physiques dans aucun des 4 jeux rejoues (Rules, Fallacies, Virtues, "
                      "Scenarii)", tampon.getvalue())

    def test_jeu_fictif_virtues_et_scenarii_acceptent_une_proposition_multi_lignes(self):
        """Vraies propositions, vrai `git`, sur des jeux FICTIFS : un enregistrement de plusieurs
        lignes physiques dans Virtues (LF nu) et dans Scenarii (CRLF, sans BOM) accepte une
        proposition sur copie — deux par enregistrement, puis le lot unique — et le compte
        annonce est celui de `git diff --numstat`. Saute sous la batterie de mutants : environ
        cinq secondes, que rejouerait chacun des trente-deux mutants."""
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : cas rejoue hors batterie (cout)")
        if not GIT:
            self.skipTest("git absent du chemin de recherche")
        self.write("Virtues", VIRTUES_FICTIF)
        self.write("Scenarii", SCENARII_FICTIF)
        tampon = io.StringIO()
        with contextlib.redirect_stdout(tampon):
            rc = rejeu_corpus(racine=self.dir)
        out = tampon.getvalue()
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — ", out)
        for jeu in ("Virtues", "Scenarii"):
            self.assertIn(f"== {jeu} : 2 enregistrements, 1 de plusieurs lignes physiques", out,
                          f"{jeu} n'a pas ete rejoue")
            self.assertIn(f"{jeu} : 2 propositions, 2 ecrites", out, f"{jeu} n'a pas ete rejoue")
            self.assertIn(f"{jeu} : lot unique — les 1 propositions", out)
        self.assertNotIn("NON REJOUABLE", out)
        self.assertEqual(self.read("Virtues"), VIRTUES_FICTIF)      # lus, jamais ecrits
        self.assertEqual(self.read("Scenarii"), SCENARII_FICTIF)

    def test_jeu_sans_colonne_de_cle_est_nomme_non_rejouable(self):
        """La branche « cle absente » de `_rejeu_jeu` (#2578, P24-133) : un jeu dont l'en-tete n'a
        pas la colonne de cle n'est pas rejoue ; il est nomme NON REJOUABLE et compte sur la ligne
        du verdict. La retirer laissait la suite verte et le corpus reel VERT — Scenarii n'y
        compte aucun enregistrement multi-lignes (revue NanoClaw 6432634278, P3-1). Un jeu
        rejouable (Fallacies, la fixture de `Base`) accompagne Scenarii : seul, un jeu non
        rejouable ne rend que « aucun enregistrement ... (NON MESURE) », rc 1, sans verdict."""
        if not GIT:
            self.skipTest("git absent du chemin de recherche")
        self.write("Scenarii", SCENARII_SANS_CLE)
        tampon = io.StringIO()
        with contextlib.redirect_stdout(tampon):
            r = _rejeu_jeu("Scenarii", self.dir)
            rc = rejeu_corpus(jeux=["Fallacies", "Scenarii"], racine=self.dir)
        out = tampon.getvalue()
        self.assertEqual(r, "cle-absente")
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — ", out)
        self.assertIn("Scenarii : NON REJOUABLE — la colonne de cle « guid » n'est pas "
                      "dans l'en-tete", out)
        self.assertIn("1 jeu(x) non rejouable(s), nomme(s) ci-dessus", out)
        self.assertIn("Fallacies : 2 propositions, 2 ecrites", out)
        self.assertEqual(self.read("Scenarii"), SCENARII_SANS_CLE)   # lu, jamais ecrit

    def test_temoin_un_jeu_saute_par_la_population_rougit(self):
        """Le temoin inverse de la population : une copie de cette suite ou `JEUX_REJEU` perd UN
        jeu doit rougir, et nommer le jeu saute — une fois sans Virtues, une fois sans Scenarii.
        Saute sous la batterie (pas de recursion)."""
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : pas de recursion")
        with open(SELF, encoding="utf-8") as fh:
            source = fh.read()
        # En deux morceaux : entiere, l'ancre se trouverait aussi dans la ligne qui la definit,
        # et la garde d'unicite en lirait deux (mesure du 2026-12-20 : `2 != 1`).
        ancre = "JEUX_REJEU = " + '("Rules", "Fallacies", "Virtues", "Scenarii")'
        self.assertEqual(source.count(ancre), 1, "l'ancre de la population n'est pas unique")
        for saute in ("Virtues", "Scenarii"):
            reste = tuple(j for j in ("Rules", "Fallacies", "Virtues", "Scenarii") if j != saute)
            tmp = tempfile.mkdtemp(prefix="pop2478-")
            self.addCleanup(shutil.rmtree, tmp, True)
            shutil.copy(TOOL, os.path.join(tmp, os.path.basename(TOOL)))
            copie = os.path.join(tmp, "suite.py")
            with open(copie, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(source.replace(ancre, "JEUX_REJEU = " + repr(reste)))
            for cas in self.LONGS:
                r = subprocess.run([sys.executable, "-I", "-X", "utf8", copie, f"RejeuQuatreJeux.{cas}"],
                                   capture_output=True, text=True, encoding="utf-8")
                self.assertNotEqual(r.returncode, 0, f"{saute} saute : {cas} reste vert")
                self.assertIn("\nFAIL: " + cas, r.stderr)
                # Le cas a bien tourne (et non 0 cas sous un nom disparu), et son MESSAGE nomme
                # le jeu saute — pas seulement le traceback, la docstring ou le diff.
                self.assertIn("Ran 1 test", r.stderr, f"{saute} saute : {cas} n'a pas tourne")
                self.assertIn(self.MESSAGES[cas].format(saute=saute), r.stderr,
                              f"{saute} saute : le message de {cas} ne nomme pas le jeu saute")


class VerdictConditions(Base):
    """Les conditions du verdict final de `rejeu_corpus()` (#2651, P24-139).

    La ligne du verdict est `VERT` si `rouges == 0 and lots_rouges == 0 and inchanges` ; un
    jeu non joue (`None`) coupe plus haut, avant le verdict. Ces branches n'avaient aucun cas
    qui les allume SEULES : neutralisees une a une dans la suite, elles restaient VERTES
    (trois survivants mesures par la lecture du merger de #2651, 2026-12-22). `rouges` etait
    le quatrieme terme sans cas (revue NanoClaw de #2679, P3-1, 2026-12-22) : `rouges += 0`
    traversait la suite entiere, et tout le CI — la batterie mute l'outil, pas la suite, et le
    corpus reel ne produit aucun rouge. Un cas par condition, chacun avec son CONTROLE
    POSITIF : le meme appel, la condition eteinte, rend VERT et rc 0. Sans ce controle, un
    verdict qui rougirait toujours passerait pour temoin.
    """

    def setUp(self):
        super().setUp()
        if not GIT:
            self.skipTest("git absent du chemin de recherche")

    def _rejeu(self, factice, jeux):
        reel = globals()["_rejeu_jeu"]
        globals()["_rejeu_jeu"] = factice
        tampon = io.StringIO()
        try:
            with contextlib.redirect_stdout(tampon):
                rc = rejeu_corpus(jeux=jeux, racine=self.dir)
        finally:
            globals()["_rejeu_jeu"] = reel
        return rc, tampon.getvalue()

    def test_jeu_non_joue_rend_le_verdict_rouge(self):
        """`non_joues` seul : un jeu rend `None` (non joue), l'autre rend un rejeu vert."""
        def factice(dataset, racine=None):
            return None if dataset == "Virtues" else (2, 0, True, 1)

        rc, out = self._rejeu(factice, ["Virtues", "Fallacies"])
        self.assertEqual(rc, 1, out)
        self.assertIn("REJEU CORPUS : ROUGE — 1 jeu(x) non joue(s) sur 2 (NON MESURE)", out)
        self.assertNotIn("REJEU CORPUS : VERT", out)
        # Controle positif : les memes jeux, tous joues -> VERT, rc 0.
        rc, out = self._rejeu(lambda d, racine=None: (2, 0, True, 1),
                              ["Virtues", "Fallacies"])
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — ", out)

    def test_proposition_rouge_rend_le_verdict_rouge(self):
        """`rouges` seul : une proposition sur deux refusee, aucun lot rouge, CSV de l'arbre
        intact. Le corpus reel ne produit aucun rouge et la batterie mute l'outil, pas la
        suite : sans ce cas, `rouges += 0` traversait tout le CI (revue NanoClaw de #2679,
        P3-1)."""
        rc, out = self._rejeu(lambda d, racine=None: (2, 1, True, 1), ["Fallacies"])
        self.assertEqual(rc, 1, out)
        self.assertIn("REJEU CORPUS : ROUGE — 2 propositions, 1 ecrites, 1 comptes egaux au "
                      "numstat de git", out)
        self.assertIn("CSV de l'arbre inchanges", out)
        self.assertNotIn("ROUGE(s)", out)
        self.assertNotIn("REJEU CORPUS : VERT", out)
        # Controle positif : le meme jeu, les deux propositions ecrites -> VERT, rc 0.
        rc, out = self._rejeu(lambda d, racine=None: (2, 0, True, 1), ["Fallacies"])
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — 2 propositions, 2 ecrites, 2 comptes egaux au "
                      "numstat de git", out)

    def test_lot_rouge_rend_le_verdict_rouge(self):
        """`lots_rouges` seul : un lot rouge, aucun rouge unitaire, CSV de l'arbre intact."""
        rc, out = self._rejeu(lambda d, racine=None: (2, 0, False, 1), ["Fallacies"])
        self.assertEqual(rc, 1, out)
        self.assertIn("REJEU CORPUS : ROUGE — ", out)
        self.assertIn("1 lot(s) unique(s) ROUGE(s)", out)
        self.assertNotIn("REJEU CORPUS : VERT", out)
        # Controle positif : le meme jeu, lot vert -> VERT, rc 0.
        rc, out = self._rejeu(lambda d, racine=None: (2, 0, True, 1), ["Fallacies"])
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — ", out)

    def test_csv_de_l_arbre_modifie_rend_le_verdict_rouge(self):
        """`inchanges` seul : le rejeu ecrit dans le CSV de l'arbre, tout le reste est vert."""
        def factice(dataset, racine=None):
            chemin = os.path.join(racine, PATHS[dataset])
            with open(chemin, "ab") as fh:
                fh.write(b"\r\n")
            return (2, 0, True, 1)

        rc, out = self._rejeu(factice, ["Fallacies"])
        self.assertEqual(rc, 1, out)
        self.assertIn("REJEU CORPUS : ROUGE — ", out)
        self.assertIn("CSV de l'arbre MODIFIES", out)
        self.assertNotIn("REJEU CORPUS : VERT", out)
        # Controle positif : l'arbre revient a son etat, le meme rejeu sans ecriture -> VERT.
        self.write("Fallacies", FALLACIES)
        rc, out = self._rejeu(lambda d, racine=None: (2, 0, True, 1), ["Fallacies"])
        self.assertEqual(rc, 0, out)
        self.assertIn("REJEU CORPUS : VERT — ", out)
        self.assertIn("CSV de l'arbre inchanges", out)

    # Les mutations de la SUITE qui neutralisent une condition du verdict : une par condition,
    # deux pour `rouges` (la clause du verdict et le compteur qui l'alimente — ce dernier est
    # celui qui traversait tout le CI, revue NanoClaw de #2679, P3-1). Les ancres sont ecrites
    # en DEUX morceaux : entieres, elles se trouveraient aussi dans cette liste-ci, et la garde
    # d'unicite en lirait deux.
    MUTATIONS = [
        ("rouges retire du verdict",
         'verdict = "VERT" if (rouges == 0 and lots_rouges == 0' + ' and inchanges) else '
         '"ROUGE"',
         'verdict = "VERT" if (lots_rouges == 0 and inchanges) else "ROUGE"',
         "test_proposition_rouge_rend_le_verdict_rouge"),
        ("compteur de rouges muet",
         "rouges += " + "r[1]", "rouges += 0",
         "test_proposition_rouge_rend_le_verdict_rouge"),
        ("non_joues neutralise",
         "if non_joues" + ":", "if False:",
         "test_jeu_non_joue_rend_le_verdict_rouge"),
        ("lots_rouges retire du verdict",
         'verdict = "VERT" if (rouges == 0 and lots_rouges == 0' + ' and inchanges) else '
         '"ROUGE"',
         'verdict = "VERT" if (rouges == 0 and inchanges) else "ROUGE"',
         "test_lot_rouge_rend_le_verdict_rouge"),
        ("inchanges retire du verdict",
         'verdict = "VERT" if (rouges == 0 and lots_rouges == 0' + ' and inchanges) else '
         '"ROUGE"',
         'verdict = "VERT" if (rouges == 0 and lots_rouges == 0) else "ROUGE"',
         "test_csv_de_l_arbre_modifie_rend_le_verdict_rouge"),
    ]

    def test_temoin_chaque_condition_du_verdict_a_un_cas_qui_la_tue(self):
        """Le temoin inverse des quatre conditions : dans une copie de la suite ou UNE condition
        du verdict est neutralisee, le cas qui la garde doit rougir.

        Sans cette preuve, un cas qui ne distinguerait pas la condition de son controle positif
        resterait vert sous le mutant — les trois survivants de #2651. Chaque mutation est
        appliquee a une copie de cette suite ; le cas nomme est joue seul, et on exige
        `FAIL: <cas>` et `Ran 1 test` (un cas renomme ne tourne pas en silence). Saute sous la
        batterie (pas de recursion).
        """
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : pas de recursion")
        with open(SELF, encoding="utf-8") as fh:
            source = fh.read()
        for label, old, new, cas in self.MUTATIONS:
            self.assertEqual(source.count(old), 1, f"ancre non unique : {old!r}")
            tmp = tempfile.mkdtemp(prefix="verdict2478-")
            self.addCleanup(shutil.rmtree, tmp, True)
            shutil.copy(TOOL, os.path.join(tmp, os.path.basename(TOOL)))
            copie = os.path.join(tmp, "suite.py")
            with open(copie, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(source.replace(old, new))
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", copie, f"VerdictConditions.{cas}"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(r.returncode, 0, f"{label} : {cas} reste vert")
            self.assertIn("\nFAIL: " + cas, r.stderr, label)
            self.assertIn("Ran 1 test", r.stderr, f"{label} : {cas} n'a pas tourne")


class CleScenarii(Base):
    """P24-139 : la cle de `Scenarii` dans l'outil est `guid`, sa derniere colonne.

    L'outil attendait `ScenarioGuid` — le nom de la cle du MODELE et de l'export, pas celui de
    la colonne du CSV (P24-122, #2581 : `guid`, 71e colonne, 167 UUID v4) : il refusait donc
    le jeu par son nom. Ce cas ne joue pas une fixture : il lit l'enregistrement REEL `1.1.1`
    (temoin epingle par P24-122), copie les octets du CSV dans un depot jetable versionne,
    adresse la ligne par son `guid` et propose un `titre`.
    """

    GUID_TEMOIN = "e4d93cfd-9c3c-4beb-89cd-dd20d19c8d45"   # P24-122 : path 1.1.1

    def test_enregistrement_reel_scenarii_adresse_par_guid(self):
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : cas rejoue hors batterie (cout)")
        if not GIT:
            self.skipTest("git absent du chemin de recherche")
        reel = os.path.join(REPO, PATHS["Scenarii"])
        self.assertTrue(os.path.isfile(reel),
                        f"CSV Scenarii reel introuvable : {PATHS['Scenarii']} (NON MESURE)")
        with open(reel, "rb") as fh:
            src_bytes = fh.read()
        empreinte = hashlib.sha256(src_bytes).hexdigest()
        rows = _cellules(reel)
        entete = rows[0]
        self.assertIn("guid", entete)
        self.assertNotIn("ScenarioGuid", entete)
        gi = entete.index("guid")
        hits = [i for i, row in enumerate(rows[1:], 1)
                if len(row) > gi and row[gi] == self.GUID_TEMOIN]
        self.assertEqual(len(hits), 1, f"temoin {self.GUID_TEMOIN} : {len(hits)} ligne(s)")
        i = hits[0]
        ti = entete.index("titre")
        titre = rows[i][ti]
        propose = titre + " (relu P24-139)"
        prop = {"dataset": "Scenarii", "pk": self.GUID_TEMOIN, "column": "titre",
                "current_value": titre, "proposed_value": propose,
                "reason": "P24-139 : enregistrement reel adresse par son guid", "votes": 6}
        td = tempfile.mkdtemp(prefix="cle2478-")
        self.addCleanup(_retirer, td)
        sortie, annonce, numstat, apres, journal = _proposer(td, PATHS["Scenarii"],
                                                              src_bytes, [prop])
        self.assertEqual(sortie, 0, journal)
        self.assertEqual(annonce, (1, 1), journal)
        self.assertEqual(numstat, (1, 1), journal)
        # Octet pour octet : le seul changement est la cellule `titre` (nue, sans virgule).
        ancien = titre.encode("utf-8")
        self.assertEqual(src_bytes.count(ancien), 1)
        self.assertEqual(apres, src_bytes.replace(ancien, propose.encode("utf-8")))
        # Relu par le module csv : une seule ligne et une seule colonne changent.
        avec = _cellules(os.path.join(td, PATHS["Scenarii"]))
        self.assertEqual(len(avec), len(rows))
        self.assertEqual([k for k in range(len(rows)) if avec[k] != rows[k]], [i])
        self.assertEqual([j for j in range(len(rows[i])) if avec[i][j] != rows[i][j]], [ti])
        self.assertEqual(avec[i][ti], propose)
        # L'arbre n'a pas bouge.
        with open(reel, "rb") as fh:
            self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), empreinte)


MUTANTS = [
    # (nom, ancre, remplacement) — l'ancre doit etre unique, sinon la batterie avorte.
    ("m1-controle-de-la-valeur-actuelle-desactive",
     'if actual != p["current_value"]:', 'if False:'),
    ("m2-fin-de-lignes-reecrites",
     'after = (BOM if pl["bom"] else b"") + out',
     'after = (BOM if pl["bom"] else b"") + out.replace(b"\\r\\n", b"\\n")'),
    ("m3-numstat-compte-les-enregistrements",
     "return len(_record_lines(body, rec))", "return 1"),
    ("m4-liste-fermee-ignoree",
     'if p["column"] in EDITABLE[ds]:', 'if True:'),
    ("m5-bom-perdu",
     'after = (BOM if pl["bom"] else b"") + out', 'after = out'),
    ("m6-cellule-jamais-echappee",
     'if any(ch in b for ch in (b",", b\'"\', b"\\r", b"\\n")):', 'if False:'),
    ("m7-verificateur-muet",
     '    bb = before[len(BOM):] if bom_before else before',
     '    return\n    bb = before[len(BOM):] if bom_before else before'),
    # --- ajoutes le 2026-12-09 (points 2 et 3 de la lecture du merger) : une garde, un cas,
    # --- un mutant. Chaque ancre est une ligne de garde de l'outil, lue exactement une fois.
    ("m8-cle-dupliquee-premier-gagnant",
     "if len(hits) > 1:", "if False:"),
    ("m9-colonne-dupliquee-premier-gagnant",
     "if header.count(col) > 1:", "if False:"),
    ("m10-colonne-de-cle-dupliquee-premier-gagnant",
     "if header.count(key_col) > 1:", "if False:"),
    ("m11-votes-booleen-compte",
     "if isinstance(votes, bool) or not isinstance(votes, int):",
     "if not isinstance(votes, int):"),
    ("m12-famille-casse-sensitive",
     'column.lower().startswith(("family_", "subfamily_", "subsubfamily_",',
     'column.startswith(("family_", "subfamily_", "subsubfamily_",'),
    ("m13-colonnes-de-travail-sans-raison",
     "for c in WORK_COLUMNS})", "for c in ()})"),
    ("m14-compteurs-sans-raison",
     "for c in COUNTER_COLUMNS})", "for c in ()})"),
    ("m15-categorie-traduite-sans-raison",
     '"category_", "subcategory_")):', '"category_x", "subcategory_x")):'),
    ("m16-liste-sans-raison-muette",
     "unreasoned.append(col)", "pass"),
    # --- ajoutes le 2026-12-10 (grain P24-110) : la garde d'etat n'avait pas de temoin
    # --- (mutant 4 de la lecture du merger, c.7550928226) et la cle vide n'avait pas de garde
    # --- (constat 8.2, c.7549338376).
    ("m17-garde-d-etat-neutralisee",
     'if p.get("state") not in (None, "threshold-reached", "open"):', "if False:"),
    ("m18-garde-de-cle-vide-neutralisee",
     'if not str(p["pk"]).strip():', "if False:"),
    # --- ajoutes le 2026-12-10 (grain P24-115), deux restes de la lecture du merger de
    # --- #2575 (c.7575111767) : le `.strip()` de la garde de cle vide n'avait pas de temoin
    # --- (retire, il survivait), et le refus d'etat doit dire « non proposable ».
    ("m19-strip-retire-de-la-garde-de-cle-vide",
     'if not str(p["pk"]).strip():', 'if not str(p["pk"]):'),
    # » = le guillemet fermant du libelle de l'outil.
    ("m20-libelle-du-refus-d-etat-retabli-a-inattendu",
     '» non proposable "', '» inattendu ("'),
    # --- ajoutes le 2026-12-19 (#2578) : l'outil refusait tout enregistrement de plusieurs
    # --- lignes physiques. La prediction et la mesure du compte ont change d'algorithme, et le
    # --- compte annonce n'avait jamais eu de mutant : une garde, un cas, un mutant.
    # Le defaut de #2578 lui-meme : toutes les lignes d'un enregistrement touche sont comptees.
    ("m21-prediction-par-enregistrement-entier",
     "common = _common_lines(was, now)", "common = 0"),
    ("m22-mesure-du-fichier-entier-muette",
     "m_removed, m_added = _measure_lines(before, after)", "m_removed, m_added = 0, 0"),
    ("m23-numstat-annonce-retire",
     "numstat attendu {acct['added']}/{acct['removed']}\")", "numstat attendu 0/0\")"),
    ("m24-numstat-annonce-permute",
     "numstat attendu {acct['added']}/{acct['removed']}\")",
     "numstat attendu {acct['removed']}/{acct['added']}\")"),
    ("m25-corps-de-pr-permute",
     '% (acct["added"], acct["removed"], acct["records"]))',
     '% (acct["removed"], acct["added"], acct["records"]))'),
    ("m26-mesure-par-difflib-non-minimale",
     "m_removed, m_added = _measure_lines(before, after)",
     'm_removed, m_added = (lambda o: (sum(i2 - i1 for t, i1, i2, _x, _y in o if t != "equal"), '
     'sum(j2 - j1 for t, _w, _z, j1, j2 in o if t != "equal")))'
     '(__import__("difflib").SequenceMatcher(None, before.splitlines(), after.splitlines(), '
     'autojunk=False).get_opcodes())'),
    # La garde elle-meme : les deux comptes divergent, et l'outil ecrit quand meme en annoncant
    # la somme par enregistrement. Un seul cas le voit — celui ou ils divergent.
    ("m27-garde-egalite-des-deux-comptes-retiree",
     "raise AssertionError(msg)", "pass"),
    # --- ajoutes le 2026-12-22 (P24-139, #2578) : la cle de Scenarii dans l'outil etait
    # --- `ScenarioGuid` (nom de la cle du modele et de l'export) au lieu de `guid`, la
    # --- colonne du CSV (P24-122, #2581) : l'outil refusait le jeu par son nom. La cle et
    # --- sa raison ont chacune leur mutant ; m28 est tue par le cas --reasons et par les
    # --- cas « cle absente » (le message nomme la cle), m29 par --reasons (SANS RAISON).
    ("m28-cle-scenarii-remise-a-ScenarioGuid",
     '"key": "guid",', '"key": "ScenarioGuid",'),
    ("m29-raison-de-guid-retiree",
     '"guid": "cle de jointure",', '"guid": "sans raison",'),
    # --- ajoutes le 2026-12-23 (relecture d'ai-01 de #2679, c.7974166550) : les trois refus de
    # --- FORME du verificateur independant -- BOM, nombre d'enregistrements, terminateur --
    # --- avaient chacun leur garde et aucun cas : la garde retiree, la suite entiere restait
    # --- verte. Une garde, une sonde dans l'auto-test de l'outil (etape 7b a 7d), un cas dans
    # --- `Verificateur`, un mutant ; chacun est tue par SON cas et par le cas de l'auto-test.
    ("m30-garde-bom-du-verificateur-retiree",
     'raise AssertionError("le BOM a change")', "pass"),
    ("m31-garde-nombre-d-enregistrements-du-verificateur-retiree",
     'raise AssertionError(f"nombre d\'enregistrements : {len(rb)} -> {len(ra)}")', "pass"),
    ("m32-garde-terminateur-du-verificateur-retiree",
     'raise AssertionError(f"enregistrement {i} : terminateur {x.term_len} -> {y.term_len}")',
     "pass"),
]

SELF = os.path.abspath(__file__)
# Posee dans l'environnement d'une suite rejouee par la batterie : le cas qui joue la
# batterie s'y saute lui-meme, sinon batterie -> suite -> batterie -> ... ne s'arrete pas.
ENFANT = "P2478_BATTERIE_ENFANT"


def lignes_rouges(resultat) -> list:
    """Les lignes `FAIL:` et `ERROR:` d'une suite rejouee, lues sur les DEUX flux.

    `unittest` ecrit ses verdicts sur l'erreur standard ; la sortie standard ne porte rien
    de lui. La batterie ne lisait que la sortie standard : le detail qu'elle promettait etait
    muet depuis son premier commit (constat 8.1 de la contre-revue po-2023 du 2026-12-09,
    c.7549338376) — le verdict (code de sortie) tenait, le nom du cas rouge manquait.
    """
    lignes = []
    for flux in (resultat.stdout, resultat.stderr):
        lignes += [l for l in flux.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
    return lignes


def mutants(noms=None) -> int:
    """Batterie de mutants : chacun doit ALLUMER cette suite, sur une copie jetable.

    L'outil et la suite sont copies HORS de tout depot ; la mutation est appliquee a la
    copie de l'outil, puis la copie de la suite est jouee. Un mutant qui survit (exit 0)
    sort en 1 : c'est un trou du banc, pas un detail.

    `noms` restreint la batterie aux mutants nommes — le cas de la suite qui joue un mutant
    reel par ce chemin s'en sert. Un nom inconnu sort en 1 : une batterie vide qui dirait
    « 0 joue, 0 tue » se lirait comme un succes.
    """
    connus = [m[0] for m in MUTANTS]
    inconnus = [n for n in (noms or ()) if n not in connus]
    if inconnus:
        print(f"MUTANT INCONNU : {inconnus} -- rien joue")
        return 1
    retenus = [m for m in MUTANTS if noms is None or m[0] in noms]
    survivants = []
    for name, old, new in retenus:
        tmp = tempfile.mkdtemp(prefix="mut2478-")
        try:
            tool = os.path.join(tmp, os.path.basename(TOOL))
            test = os.path.join(tmp, os.path.basename(SELF))
            shutil.copy(TOOL, tool)
            shutil.copy(SELF, test)
            src = open(tool, encoding="utf-8").read()
            # L'ancre doit etre lue EXACTEMENT une fois : introuvable, le mutant ne dit rien ;
            # presente deux fois, une mutation au seul premier exemplaire prouverait moins que
            # ce qu'il annonce. Dans les deux cas le mutant n'est pas joue, et la batterie le
            # compte comme un trou (sortie 1).
            mutated, n = re.subn(re.escape(old), lambda m: new, src)
            if n != 1:
                print(f"{name} : ANCRE LUE {n} FOIS (attendu 1, attendu unique) "
                      f"-- MUTANT NON JOUE ({old[:50]!r})")
                survivants.append(name)
                continue
            with open(tool, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(mutated)
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", test], capture_output=True, text=True,
                               encoding="utf-8", cwd=tmp, env=dict(os.environ, **{ENFANT: "1"}))
            fails = lignes_rouges(r)
            verdict = "TUE" if r.returncode != 0 else "SURVIVANT"
            print(f"{name} : {verdict} (exit {r.returncode})")
            if fails:
                print("  " + "\n  ".join(fails[:4]))
            if r.returncode == 0:
                survivants.append(name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print()
    if survivants:
        print(f"MUTANTS SURVIVANTS : {len(survivants)} / {len(retenus)} -> {survivants}")
        return 1
    print(f"BATTERIE : {len(retenus)} mutants joues, {len(retenus)} tues")
    return 0


class Batterie(unittest.TestCase):
    """La batterie de mutants est un harnais : ce qu'elle promet de montrer doit se voir."""

    def test_le_nom_du_cas_rouge_est_imprime(self):
        """Un mutant tue imprime le nom du cas qui l'a tue.

        Ce cas joue un mutant reel par le vrai chemin (batterie -> copie de la suite -> cas
        rouge). Sans la lecture des deux flux, la ligne `  FAIL:` manque : le cas rougit. Il
        ne fabrique pas un faux resultat pour interroger `lignes_rouges` — il regarde ce que
        la batterie imprime reellement (constat 8.1, c.7549338376).
        """
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : pas de recursion")
        tmp = tempfile.mkdtemp(prefix="e2478-")
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copy(TOOL, os.path.join(tmp, os.path.basename(TOOL)))
        test = os.path.join(tmp, os.path.basename(SELF))
        shutil.copy(SELF, test)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", test, "--mutants", MUTANTS[0][0]],
                           capture_output=True, text=True, encoding="utf-8", cwd=tmp,
                           env=dict(os.environ, **{ENFANT: "1"}))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BATTERIE : 1 mutants joues, 1 tues", r.stdout)
        self.assertIn("\n  FAIL: test_", r.stdout)


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--mutants" in argv:
        apres = argv[argv.index("--mutants") + 1:]
        sys.exit(mutants(apres or None))
    if "--corpus" in argv:
        sys.exit(rejeu_corpus())
    unittest.main(verbosity=2)
