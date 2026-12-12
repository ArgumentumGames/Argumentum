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
  3. Le compte de lignes : `git diff --numstat` doit rendre les lignes physiques touchees,
     pas le nombre d'enregistrements — un enregistrement a LF interne en occupe deux.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "2457-p24-78-proposition-pr.py")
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
PATHS = {
    "Fallacies": "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv",
    "Virtues": "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv",
    "Scenarii": "Cards/Scenarii/Argumentum Scenarii - Cards.csv",
    "Rules": "Cards/Rules/Argumentum Rules - Cards.csv",
}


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
        cmd = [sys.executable, "-I", TOOL, "--proposals", pf, "--repo", self.dir] + list(extra)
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
                          needle="ScenarioGuid")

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
        r = subprocess.run([sys.executable, "-I", TOOL, "--self-test"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("auto-test : VERT", r.stdout)

    def test_liste_fermee(self):
        r = subprocess.run([sys.executable, "-I", TOOL, "--list-columns"], capture_output=True,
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
        cmd = [sys.executable, "-I", TOOL, "--list-columns", "Fallacies", "--reasons",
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

    def test_aucune_proposition_lue(self):
        r = self.run_tool([])
        self.assertEqual(r.returncode, 1)
        self.assertIn("aucune proposition", r.stderr)

    def test_json_invalide(self):
        pf = os.path.join(self.dir, "bad.jsonl")
        with open(pf, "w", encoding="utf-8") as fh:
            fh.write("{pas du json}\n")
        r = subprocess.run([sys.executable, "-I", TOOL, "--proposals", pf, "--repo", self.dir],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("JSON invalide", r.stderr)

    def test_champ_manquant(self):
        pf = os.path.join(self.dir, "bad.jsonl")
        open(pf, "w", encoding="utf-8").write('{"dataset": "Fallacies"}\n')
        r = subprocess.run([sys.executable, "-I", TOOL, "--proposals", pf, "--repo", self.dir],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("champs manquants", r.stderr)


MUTANTS = [
    # (nom, ancre, remplacement) — l'ancre doit etre unique, sinon la batterie avorte.
    ("m1-controle-de-la-valeur-actuelle-desactive",
     'if actual != p["current_value"]:', 'if False:'),
    ("m2-fin-de-lignes-reecrites",
     'after = (BOM if pl["bom"] else b"") + out',
     'after = (BOM if pl["bom"] else b"") + out.replace(b"\\r\\n", b"\\n")'),
    ("m3-numstat-compte-les-enregistrements",
     'return max(1, chunk.count(b"\\n"))', 'return 1'),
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
            r = subprocess.run([sys.executable, "-I", test], capture_output=True, text=True,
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
        r = subprocess.run([sys.executable, "-I", test, "--mutants", MUTANTS[0][0]],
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
    unittest.main(verbosity=2)
