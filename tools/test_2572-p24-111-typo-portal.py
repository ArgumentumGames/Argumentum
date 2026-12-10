#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suite de l'outil « typo/orthographe du portail » (#2572, grain P24-111) — std-lib, hors ligne.

    python tools/test_2572-p24-111-typo-portal.py
    python tools/test_2572-p24-111-typo-portal.py --mutants

CE QUE CETTE SUITE GARDE, ET POURQUOI ELLE EST SEPAREE DE L'AUTO-TEST
`tools/2572-p24-111-typo-portal.py --self-test` verifie ses fonctions internes sur une
fixture qu'il construit lui-meme. Cette suite-ci prend l'outil par la LIGNE DE COMMANDE
(et, pour la seule verification, par un import direct) et ne lit que ce qu'un utilisateur
lirait : le code de sortie, les octets des fichiers, la sortie standard. Un outil qui se
tromperait dans les deux sens (mauvaise ecriture ET mauvaise verification) passerait son
auto-test ; il ne passe pas celui-ci, qui compare aux octets d'une fixture ecrite ici.

LES COMPTES SONT ECRITS DEUX FOIS
Les epingles de l'outil (7 transitions, 57 apostrophes droites, 2 « &apos; »,
1 « quand à », 8 apostrophes deja typographiques dans /privacy, 129 dans /terms) sont
reproduites ICI, a la main, dans les fixtures. Une suite qui recopierait les compteurs
de l'outil ne garderait rien : elle doit pouvoir dire « 7 » quand l'outil dit « 8 ».

LES QUATRE CHOSES QUI ONT COUTE DES DEFAUTS DANS CE DEPOT, ET QU'ELLE MESURE
  1. Le fichier HORS des deux <value> : une reecriture naive re-serialise le XML et
     reformate tout le fichier — un diff enorme qui masque la correction.
  2. Les fins de ligne : le depot est melange (CRLF dans le neutre, LF ailleurs) et un
     octet de fin de ligne reecrit passe inapercu dans un diff de valeurs HTML.
  3. La date « 30/01/2005 » : elle est sous la question ouverte de l'owner, elle ne bouge
     pas, et personne ne doit la corriger « en passant ».
  4. Le texte AFFICHE : retirer la balise Word <st1:personname> doit garder son texte
     interieur ; inserer un </li> doit refermer le bon item. La suite relit le texte
     decode (balises retirees) et le compare octet a octet.
"""

import html
import importlib.util
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(ICI, "2572-p24-111-typo-portal.py")
REPO = os.path.dirname(ICI)
DIR = "DNNPlatform/App_GlobalResources"
FILES = ["GlobalResources.resx", "GlobalResources.fr-FR.resx", "GlobalResources.es-ES.resx",
         "GlobalResources.pt-BR.resx", "GlobalResources.ru-RU.resx", "GlobalResources.zh-CN.resx",
         "GlobalResources.ar-SA.resx", "GlobalResources.fa-IR.resx"]
FR = "GlobalResources.fr-FR.resx"
KEYS = ("MESSAGE_PORTAL_TERMS.Text", "MESSAGE_PORTAL_PRIVACY.Text")
TERMS, PRIVACY = KEYS
BOM = b"\xef\xbb\xbf"
DEFECT_LI = "&lt;/a&gt;&lt;li&gt;"
FIXED_LI = "&lt;/a&gt;&lt;/li&gt;&lt;li&gt;"
DATE = "30/01/2005"
CURLY = "’"

# Le texte interieur du marqueur Word, langue par langue (mesure sur master 159410de).
ST1_INTERIEUR = {
    "GlobalResources.resx": "LOSS OF",
    "GlobalResources.fr-FR.resx": "LA PERTE DE",
    "GlobalResources.es-ES.resx": "LA PÉRDIDA",
    "GlobalResources.pt-BR.resx": "A PERDA DE",
    "GlobalResources.ru-RU.resx": "ПОТЕРЮ",
    "GlobalResources.zh-CN.resx": "丧失",
    "GlobalResources.ar-SA.resx": "خسارة",
    "GlobalResources.fa-IR.resx": "از دست رفتن",
}


# --- les fixtures : des OCTETS ecrits ici, aux comptes ecrits ici -----------------------
# La table des matieres de /privacy : 10 <li>, 2 </li> (l'item 1 ferme avec un blanc
# apres, l'item 9 ferme ET adjacent — la forme cible « </a></li><li> »), 7 transitions
# « </a><li> » (les items 2 a 8), l'item 10 ouvert devant </ul> (le cas douteux).
def _toc(quote):
    sep = {1: "&lt;/li&gt; ", 9: "&lt;/li&gt;", 10: "&lt;/ul&gt;"}
    out = "&lt;ul&gt;"
    for i in range(1, 11):
        out += ("&lt;li&gt; &lt;p align={q}left{q}&gt;&lt;a href={q}#A{i}{q}&gt;"
                "&lt;font size={q}2{q}&gt;item {i}&lt;/font&gt;&lt;/a&gt;"
                ).format(q=quote, i=i)
        out += sep.get(i, "")
    return out


def _terms(fr, interieur):
    """La valeur /terms : SA liste (8 <li>, 8 </li>, fermee) + un paragraphe.
    fr : 2 « &apos; », 1 « quand à », 1 « quant à » (legitime), 1 « d’ouvre dérivée »,
    129 apostrophes deja typographiques (127 + « l’utilisation » + « d’ouvre »),
    0 apostrophe droite, 1 paire st1 aux attributs &quot;. Les autres langues : 1 paire
    st1 aux attributs droits, aucun apostrophe."""
    quote = "&quot;" if fr else '"'
    liste = "&lt;ul&gt;" + "".join("&lt;li&gt;terme %d&lt;/li&gt;" % i for i in range(1, 9)) + "&lt;/ul&gt;"
    if fr:
        corps = (liste
                 + "&lt;p align={q}justify{q}&gt;Confiance dans l&apos;Economie Numérique. "
                   "L&apos;Éditeur du Site, garantie quant à leur contenu. "
                   "quand à l’utilisation, ni créer d’ouvre dérivée. "
                   "DE &lt;st1:personname productid={q}LA PERTE DE{q} w:st={q}on{q}&gt;"
                   "{t}&lt;/st1:personname&gt; BÉNÉFICE&lt;/p&gt;".format(q=quote, t=interieur)
                 + "l’information " * 127)
    else:
        corps = (liste
                 + '&lt;p align="justify"&gt;the Economy, guarantee as to their content, '
                   "for the use, nor a derived work. DE &lt;st1:personname "
                   'productid="LA PERTE DE" w:st="on"&gt;{t}&lt;/st1:personname&gt; '
                   "BENEFIT&lt;/p&gt;".format(t=interieur))
    return corps


def _privacy(fr):
    """La valeur /privacy : la table des matieres + la date + le texte.
    fr : 57 apostrophes droites, 8 apostrophes deja typographiques, 1 date. Les autres
    langues : ni apostrophe droite ni apostrophe typographique."""
    quote = "&quot;" if fr else '"'
    tete = ("&lt;p align={q}left{q}&gt;Date de dernière mise : le {d}&lt;/p&gt;"
            ).format(q=quote, d=DATE) if fr else (
        '&lt;p align="left"&gt;Date of last update: {d}&lt;/p&gt;'.format(d=DATE))
    if fr:
        return _toc(quote) + tete + "l'information " * 57 + "l’information " * 8
    return _toc(quote) + tete + "the personal data of a third party "


def _fichier(terms, privacy, eol="\r\n"):
    lignes = ['<root>',
              '  <data name="MESSAGE_PORTAL_TERMS.Text" xml:space="preserve">',
              '    <value xml:space="preserve">' + terms + "</value>",
              "  </data>",
              '  <data name="MESSAGE_PORTAL_PRIVACY.Text" xml:space="preserve">',
              '    <value xml:space="preserve">' + privacy + "</value>",
              "  </data>",
              "</root>",
              ""]
    return BOM + eol.join(lignes).encode("utf-8")


def _fixture(f, eol="\r\n"):
    fr = (f == FR)
    return _fichier(_terms(fr, ST1_INTERIEUR[f]), _privacy(fr), eol)


def _outil():
    """L'outil, importe (pour la seule verification : la route decodee)."""
    spec = importlib.util.spec_from_file_location("outil_p24111", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _span(blob, key):
    """(debut, fin) du CONTENU de la <value> de `key` — mesure de la suite, pas de l'outil."""
    needle = ('<data name="%s"' % key).encode()
    assert blob.count(needle) == 1, "cle absente ou ambigue : %s" % key
    m = re.search(re.escape(needle) + rb'[^>]*>\s*<value[^>]*>', blob)
    assert m is not None
    fin = blob.find(b"</value>", m.end())
    assert fin > 0
    return m.end(), fin


def _valeur(blob, key):
    s, e = _span(blob, key)
    return blob[s:e].decode("utf-8")


def _hors_valeurs(blob):
    """Les octets du fichier hors du contenu des deux <value>."""
    morceaux, curseur = [], 0
    for s, e in sorted(_span(blob, key) for key in KEYS):
        morceaux.append(blob[curseur:s])
        curseur = e
    morceaux.append(blob[curseur:])
    return b"".join(morceaux)


def _texte_affiche(valeur):
    """Le texte que voit l'internaute : entites decodees PUIS balises retirees (les
    balises sont stockees echappees — les retirer avant le decodage ne les voit pas)."""
    return re.sub(r"<[^>]+>", "", html.unescape(valeur))


def _contexte_date(blob):
    """Le contexte de la date : 40 octets avant et 12 apres, RELATIFS a la date (la
    position absolue de la date bouge : les corrections sont posees avant elle)."""
    i = blob.find(DATE.encode())
    assert i > 0, "date absente"
    return blob[i - 40:i + 12]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="t2572-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        for f in FILES:
            eol = "\n" if f == "GlobalResources.ru-RU.resx" else "\r\n"
            self.ecrire(f, _fixture(f, eol))

    def ecrire(self, f, blob):
        path = os.path.join(self.dir, DIR, f)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(blob)
        return path

    def lire(self, f):
        with open(os.path.join(self.dir, DIR, f), "rb") as fh:
            return fh.read()

    def outil(self, args):
        return subprocess.run([sys.executable, "-I", TOOL, "--repo", self.dir] + args,
                              capture_output=True, text=True, encoding="utf-8")


class Refus(Base):
    """Ce que l'outil REFUSE, et qu'il ne doit jamais ecrire."""

    def test_une_cle_ambigue_est_refusee_nommee(self):
        """Deux <data> pour la meme cle : le fichier est refuse, pas corrige au hasard."""
        blob = self.lire(FR)
        boite = ('  <data name="MESSAGE_PORTAL_TERMS.Text" xml:space="preserve">\r\n'
                 '    <value xml:space="preserve">X</value>\r\n  </data>\r\n')
        cas = blob.replace(b"<root>\r\n", b"<root>\r\n" + boite.encode(), 1)
        self.assertNotEqual(cas, blob)
        self.ecrire(FR, cas)
        r = self.outil(["--apply"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("2 élément <data>", r.stdout)
        self.assertEqual(self.lire(FR), cas, "fichier ecrit malgre le refus")

    def test_un_compte_inattendu_est_refuse_nomme(self):
        """Un <li> de plus : l'ecart est nomme (la valeur mesuree, l'attendue)."""
        blob = self.lire(FR)
        cas = blob.replace(b"item 2&lt;/font&gt;&lt;/a&gt;&lt;li&gt;",
                           b"item 2&lt;/font&gt;&lt;/a&gt;&lt;li&gt;&lt;li&gt;", 1)
        self.assertNotEqual(cas, blob)
        self.ecrire(FR, cas)
        r = self.outil(["--apply"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("li_ouvrants=11", r.stdout)   # l'ecart nomme la VALEUR mesuree
        self.assertEqual(self.lire(FR), cas, "fichier ecrit malgre le refus")

    def test_une_apostrophe_dans_une_balise_est_refusee(self):
        """Une apostrophe droite DANS une balise : hors perimetre, refusee, et le refus
        dit QUELLE ligne de garde l'a refusee (pas « un compte ne colle pas »).
        Le compte TOTAL d'apostrophes reste 57 (2 quittent le texte pour la balise) :
        c'est la garde « dans une balise » qui parle, pas l'epingle d'etat."""
        blob = self.lire(FR)
        cas = (blob.replace(b"href=&quot;#A1&quot;", b"href='#A1'", 1)
                    .replace(b"l'information ", b"linformation ", 2))
        self.assertNotEqual(cas, blob)
        self.assertIn(cas.count(b"'"), (57,))   # le total n'a pas bouge
        self.ecrire(FR, cas)
        r = self.outil(["--apply"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("DANS une balise", r.stdout)
        self.assertEqual(self.lire(FR), cas, "fichier ecrit malgre le refus")

    def test_une_valeur_qui_bouge_est_refusee(self):
        """Une valeur deja corrigee a moitie (une transition de moins) : l'etat n'est
        plus « avant », il n'est plus « apres » non plus : refus, pas reecriture."""
        blob = self.lire(FR)
        cas = blob.replace(b"item 3&lt;/font&gt;&lt;/a&gt;&lt;li&gt;",
                           b"item 3&lt;/font&gt;&lt;/a&gt;&lt;/li&gt;&lt;li&gt;", 1)
        self.assertNotEqual(cas, blob)
        self.ecrire(FR, cas)
        r = self.outil(["--apply"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("li_corriges", r.stdout)
        self.assertEqual(self.lire(FR), cas, "fichier ecrit malgre le refus")


class Formes(Base):
    """Ce que l'ecriture doit laisser intact autour de la correction."""

    def test_le_bom_et_les_fins_de_ligne_sont_preserves(self):
        avant = {f: self.lire(f) for f in FILES}
        r = self.outil(["--apply"])
        self.assertEqual(r.returncode, 0, r.stdout)
        for f in FILES:
            apres = self.lire(f)
            self.assertTrue(apres.startswith(BOM), "%s : BOM perdu" % f)
            self.assertEqual(avant[f].count(b"\r\n"), apres.count(b"\r\n"), "%s : CRLF reecrit" % f)
            self.assertEqual(avant[f].count(b"\n"), apres.count(b"\n"), "%s : LF reecrit" % f)
        # le fichier en LF (ru-RU) n'a pas gagne de CRLF
        self.assertEqual(self.lire("GlobalResources.ru-RU.resx").count(b"\r\n"), 0)

    def test_hors_des_deux_valeurs_rien_ne_bouge(self):
        avant = {f: self.lire(f) for f in FILES}
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        for f in FILES:
            self.assertEqual(_hors_valeurs(avant[f]), _hors_valeurs(self.lire(f)),
                             "%s : des octets hors <value> ont bouge" % f)

    def test_la_date_ne_bouge_pas(self):
        """La date est sous la question ouverte de l'owner : elle ne bouge pas, et le
        contexte qui l'entoure non plus (compare RELATIF a la date)."""
        avant = {f: self.lire(f) for f in FILES}
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        for f in FILES:
            self.assertEqual(_contexte_date(avant[f]), _contexte_date(self.lire(f)),
                             "%s : la ligne de date a bouge" % f)

    def test_le_texte_interieur_du_marqueur_word_est_conserve(self):
        """<st1:personname> disparait, son texte reste — dans CHAQUE langue."""
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        for f in FILES:
            valeur = _valeur(self.lire(f), TERMS)
            self.assertNotIn("st1:personname", valeur, "%s : marqueur Word reste" % f)
            self.assertIn(ST1_INTERIEUR[f], valeur, "%s : texte interieur perdu" % f)

    def test_les_balises_ajoutees_sont_les_sept_transitions(self):
        """7 « </li> » poses, a la forme exacte de la 8e transition deja correcte."""
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        for f in FILES:
            valeur = _valeur(self.lire(f), PRIVACY)
            self.assertEqual(valeur.count(DEFECT_LI), 0, "%s : transition defectueuse restante" % f)
            self.assertEqual(valeur.count(FIXED_LI), 8, "%s : 7 fermetures posees" % f)
            self.assertEqual(valeur.count("&lt;li&gt;"), 10, "%s : <li> ouverts" % f)
            self.assertEqual(valeur.count("&lt;/li&gt;"), 9, "%s : </li> fermes" % f)

    def test_la_liste_de_terms_ne_bouge_pas(self):
        """La liste de /terms est deja fermee : 8 <li>, 8 </li>, elle ne bouge pas."""
        avant = _valeur(self.lire(FR), TERMS)
        self.assertEqual(avant.count("&lt;li&gt;"), 8)
        self.assertEqual(avant.count("&lt;/li&gt;"), 8)
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        apres = _valeur(self.lire(FR), TERMS)
        self.assertEqual(apres.count("&lt;li&gt;"), 8)
        self.assertEqual(apres.count("&lt;/li&gt;"), 8)

    def test_le_texte_affiche_ne_difie_que_par_les_corrections(self):
        """La route decodee : le texte affiche ne change que par les corrections
        annoncees — 59 apostrophes, « quand »->« quant », « d'ouvre »->« d'oeuvre »."""
        attendu_terms = (_texte_affiche(_valeur(self.lire(FR), TERMS))
                          .replace("'", CURLY)
                          .replace("quand à", "quant à")
                          .replace("d’ouvre dérivée", "d’œuvre dérivée"))
        attendu_priv = _texte_affiche(_valeur(self.lire(FR), PRIVACY)).replace("'", CURLY)
        autres = {f: (_texte_affiche(_valeur(self.lire(f), TERMS)),
                       _texte_affiche(_valeur(self.lire(f), PRIVACY))) for f in FILES if f != FR}
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        self.assertEqual(_texte_affiche(_valeur(self.lire(FR), TERMS)), attendu_terms)
        self.assertEqual(_texte_affiche(_valeur(self.lire(FR), PRIVACY)), attendu_priv)
        # les autres langues : le texte affiche est IDENTIQUE (seules les balises changent)
        for f, (t, p) in autres.items():
            self.assertEqual(_texte_affiche(_valeur(self.lire(f), TERMS)), t, f)
            self.assertEqual(_texte_affiche(_valeur(self.lire(f), PRIVACY)), p, f)

    def test_le_plan_annonce_le_compte_de_lignes_touchees(self):
        """Le chiffre « lignes physiques touchees » du plan est le vrai : il se
        recalcule ici, fichier par fichier, sur les octets."""
        avant = {f: self.lire(f) for f in FILES}
        r = self.outil(["--plan"])
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("numstat attendu", r.stdout)
        trouve = re.findall(r"numstat attendu (\d+)/(\d+)", r.stdout)
        self.assertEqual(len(trouve), len(FILES))
        self.outil(["--apply"])
        for f, (ajoute, retire) in zip(sorted(FILES), sorted(trouve)):
            a = avant[f].split(b"\n")
            b = self.lire(f).split(b"\n")
            self.assertEqual(len(a), len(b), "%s : nombre de lignes change" % f)
            reel = sum(1 for x, y in zip(a, b) if x != y)
            self.assertEqual(int(ajoute), reel, "%s : compte de lignes annonce faux" % f)
            self.assertEqual(int(retire), reel, "%s : compte de lignes annonce faux" % f)


class Etats(Base):
    """Les trois etats que l'outil distingue : avant, apres, inconnu."""

    def test_avant_le_correctif_le_controle_est_rouge(self):
        r = self.outil([])
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("À CORRIGER", r.stdout)

    def test_apres_le_correctif_le_controle_est_vert(self):
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        r = self.outil([])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("DÉJÀ CORRIGÉ", r.stdout)

    def test_le_controle_rougit_si_la_correction_n_est_plus_la(self):
        """Le controle doit rougir SANS la correction : on defait une transition et le
        controle doit le voir (un controle qui reste vert apres une regression ne
        controle rien). Le depot n'est plus dans un etat connu : refus nomme."""
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        blob = self.lire(FR)
        defait = blob.replace(b"item 4&lt;/font&gt;&lt;/a&gt;&lt;/li&gt;&lt;li&gt;",
                              b"item 4&lt;/font&gt;&lt;/a&gt;&lt;li&gt;", 1)
        self.assertNotEqual(defait, blob)
        self.ecrire(FR, defait)
        r = self.outil([])
        self.assertNotEqual(r.returncode, 0, "le controle est reste vert :\n" + r.stdout)
        self.assertIn("li_corriges", r.stdout)

    def test_auto_test_de_l_outil_est_vert(self):
        r = subprocess.run([sys.executable, "-I", TOOL, "--self-test"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("auto-test : VERT", r.stdout)


class Verification(Base):
    """La seconde route : le verificateur doit VOIR ce qu'il ne doit pas laisser passer.

    Ces cas appellent le verificateur directement : c'est la seule porte par laquelle on
    peut lui presenter un « apres » qui n'a pas pu etre produit par l'ecriture (une
    re-serialisation XML, une fin de ligne reecrite, un texte change)."""

    def setUp(self):
        super().setUp()
        self.outil_mod = _outil()

    def _couples(self):
        avant = self.lire(FR)
        s, e = _span(avant, PRIVACY)
        return avant, (s, e)

    def test_les_octets_hors_valeur_sont_vus(self):
        avant, _ = self._couples()
        apres = avant.replace(b"<root>", b"<racine>", 1)
        self.assertNotEqual(avant, apres)
        manques = self.outil_mod.verifie(avant, apres, PRIVACY, True)
        self.assertTrue(any("hors <value>" in m for m in manques), manques)

    def test_le_texte_affiche_est_vu(self):
        avant, (s, e) = self._couples()
        apres = avant[:s] + avant[s:e].replace(b"l'information", b"l'informationX", 1) + avant[e:]
        manques = self.outil_mod.verifie(avant, apres, PRIVACY, True)
        self.assertTrue(any("texte affiché" in m for m in manques), manques)

    def test_la_sequence_de_balises_est_vue(self):
        avant, (s, e) = self._couples()
        apres = avant[:s] + avant[s:e].replace(b"le 30/01/2005", b"&lt;b&gt;x&lt;/b&gt; 30/01/2005", 1) \
            + avant[e:]
        manques = self.outil_mod.verifie(avant, apres, PRIVACY, True)
        self.assertTrue(any("séquence de balises" in m for m in manques), manques)

    def test_le_bom_est_vu(self):
        avant, _ = self._couples()
        manques = self.outil_mod.verifie(avant, avant[3:], PRIVACY, True)
        self.assertTrue(any("BOM" in m for m in manques), manques)

    def test_les_fins_de_ligne_sont_vues(self):
        avant, _ = self._couples()
        apres = avant.replace(b"\r\n", b"\n")
        manques = self.outil_mod.verifie(avant, apres, PRIVACY, True)
        self.assertTrue(any("fins de ligne" in m for m in manques), manques)

    def test_un_xml_mal_forme_est_vu(self):
        avant, _ = self._couples()
        apres = avant.replace(b"</data>", b"</dat>", 1)
        manques = self.outil_mod.verifie(avant, apres, PRIVACY, True)
        self.assertTrue(any("XML mal formé" in m for m in manques), manques)


class Depot(unittest.TestCase):
    """Le depot reel : l'outil doit le voir juste, et la correction doit etre
    reproductible a partir des octets d'avant."""

    def setUp(self):
        if not os.path.isdir(os.path.join(REPO, DIR)):
            self.skipTest("depot absent : %s" % os.path.join(REPO, DIR))
        self.avant = {}
        for f in FILES:
            with open(os.path.join(REPO, DIR, f), "rb") as fh:
                self.avant[f] = fh.read()

    def _corrige(self, f, blob):
        """La mesure de la suite : le fichier porte-t-il les corrections ? (compte
        independant de l'outil)"""
        termes = _valeur(blob, TERMS)
        priv = _valeur(blob, PRIVACY)
        if "st1:personname" in termes or DEFECT_LI in priv:
            return False
        if priv.count(FIXED_LI) != 8:
            return False
        if f == FR:
            if "&apos;" in termes or "quand à" in termes:
                return False
            if termes.count("quant à") != 2 or termes.count("d’œuvre dérivée") != 1:
                return False
            if "'" in _texte_affiche(priv):
                return False
        return True

    def test_le_depot_est_dans_un_etat_connu(self):
        """Le code de sortie dit « avant » ou « apres », jamais « refuse » : un depot
        dans un etat inconnu (un compte qui ne colle plus) doit le dire."""
        r = subprocess.run([sys.executable, "-I", TOOL, "--repo", REPO],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertIn(r.returncode, (0, 1), "depot dans un etat inconnu :\n" + r.stdout)
        corrige = all(self._corrige(f, self.avant[f]) for f in FILES)
        if corrige:
            self.assertEqual(r.returncode, 0, "depot corrige mais loutil ne le voit pas :\n" + r.stdout)
        else:
            self.assertEqual(r.returncode, 1, "depot non corrige mais loutil le croit corrige :\n"
                             + r.stdout)

    def test_le_correctif_depose_est_reproductible(self):
        """Rejouer l'outil sur les octets d'AVANT la correction redonne exactement les
        octets deposes : la correction publiee n'est pas un coup de main."""
        r = subprocess.run([sys.executable, "-I", TOOL, "--repo", REPO],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            self.skipTest("depot non corrige : la reproductibilite ne se mesure pas")
        for f in FILES:
            rel = (DIR + "/" + f).replace("\\", "/")
            avant = subprocess.run(["git", "show", "HEAD:" + rel],
                                   capture_output=True, cwd=REPO).stdout
            if not avant:
                self.skipTest("pas de version d'avant dans HEAD (le depot est-il committe ?)")
            tmp = tempfile.mkdtemp(prefix="repro2572-")
            try:
                shutil.copytree(os.path.join(REPO, DIR), os.path.join(tmp, DIR))
                with open(os.path.join(tmp, DIR, f), "wb") as fh:
                    fh.write(avant)
                rr = subprocess.run([sys.executable, "-I", TOOL, "--repo", tmp, "--apply"],
                                    capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(rr.returncode, 0, rr.stdout)
                with open(os.path.join(tmp, DIR, f), "rb") as fh:
                    rejoue = fh.read()
                self.assertEqual(rejoue, self.avant[f], "%s : octets non reproductibles" % f)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)


MUTANTS = [
    # (nom, ancre, remplacement) — l'ancre doit etre unique, sinon la batterie avorte.
    ("m1-cle-ambigue-ignoree",
     "    if n != 1:", "    if False:"),
    ("m2-octets-hors-valeur-non-verifies",
     "    if hors_spans(before_raw) != hors_spans(after_raw):", "    if False:"),
    ("m3-texte-affiche-non-verifie",
     "    if texte_apres != fixe_texte(texte_avant, key, est_fr):", "    if False:"),
    ("m4-sequence-de-balises-non-verifiee",
     "    if tags_apres != balises_attendues(tags_avant, key):", "    if False:"),
    ("m5-bom-non-verifie",
     "    if before_raw[:3] != after_raw[:3]:", "    if False:"),
    ("m6-fins-de-ligne-non-verifiees",
     "    if (before_raw.count(b\"\\r\\n\") != after_raw.count(b\"\\r\\n\")\n"
     "            or before_raw.count(b\"\\n\") != after_raw.count(b\"\\n\")):",
     "    if False:"),
    ("m7-xml-mal-forme-non-verifie",
     "    except ET.ParseError as err:", "    except ValueError as err:"),
    ("m8-texte-interieur-st1-jete",
     "    return span[:a] + interne + span[f + len(ST1_CLOSE):], interne",
     "    return span[:a] + span[f + len(ST1_CLOSE):], interne"),
    ("m9-fermetures-li-non-poses",
     "        apres = apres.replace(DEFECT_LI, FIXED_LI)", "        apres = apres"),
    ("m10-apostrophes-terms-non-converties",
     '        apres, hors, dans = remplace_hors_balises(apres, b"&apos;", CURLY.encode())',
     '        apres, hors, dans = remplace_hors_balises(apres, b"&apos;", b"&apos;")'),
    ("m11-quand-a-non-corrige",
     '            apres, hors, dans = remplace_hors_balises(apres, "quand à".encode(), "quant à".encode())',
     '            apres, hors, dans = remplace_hors_balises(apres, "quand à".encode(), "quand à".encode())'),
    ("m12-ouvre-non-corrige",
     '            apres, hors, dans = remplace_hors_balises(apres, "ouvre dérivée".encode(),\n'
     '                                                      "œuvre dérivée".encode())',
     '            apres, hors, dans = remplace_hors_balises(apres, "ouvre dérivée".encode(),\n'
     '                                                      "ouvre dérivée".encode())'),
    ("m13-apostrophe-dans-balise-ignoree",
     '            if dans:\n'
     '                raise EtatInattendu("%d apostrophe(s) droite(s) DANS une balise : hors périmètre"',
     '            if False:\n'
     '                raise EtatInattendu("%d apostrophe(s) droite(s) DANS une balise : hors périmètre"'),
    ("m14-etat-avant-toujours-vrai",
     '    if not ecarts_pre:\n        return "pre"', '    if True:\n        return "pre"'),
    ("m15-etat-apres-toujours-vrai",
     '    if not ecarts_post:\n        return "post"', '    if True:\n        return "post"'),
    ("m16-ecarts-de-comptes-ignores",
     '                problemes.append("%s %s : %s" % (f, key, " ; ".join(st[key])))',
     "                pass"),
    ("m17-un-seul-fichier-ecrit",
     "    for f, apres, raw, cles in a_ecrire:\n        path = os.path.join(repo, DIR, f)",
     "    for f, apres, raw, cles in a_ecrire[:1]:\n        path = os.path.join(repo, DIR, f)"),
    ("m18-epingle-des-transitions-deplacee",
     '    PRIVACY: {"st1_paires": 0, "li_adjacents": 7, "li_ouvrants": 10, "li_fermants": 2,',
     '    PRIVACY: {"st1_paires": 0, "li_adjacents": 8, "li_ouvrants": 10, "li_fermants": 2,'),
    ("m19-apostrophes-droites-privees-non-converties",
     '            apres, hors, dans = remplace_hors_balises(apres, b"\'", CURLY.encode())',
     '            apres, hors, dans = remplace_hors_balises(apres, b"\'", b"\'")'),
]

SELF = os.path.abspath(__file__)


def mutants() -> int:
    """Batterie de mutants : chacun doit ALLUMER cette suite, sur une copie jetable.

    L'outil et la suite sont copies HORS de tout depot ; la mutation est appliquee a la
    copie de l'outil, puis la copie de la suite est jouee. Un mutant qui survit (exit 0)
    sort en 1 : c'est un trou du banc, pas un detail.
    """
    survivants = []
    for name, old, new in MUTANTS:
        tmp = tempfile.mkdtemp(prefix="mut2572-")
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
                print("%s : ANCRE LUE %d FOIS (attendu 1, attendu unique) "
                      "-- MUTANT NON JOUE (%r)" % (name, n, old[:60]))
                survivants.append(name)
                continue
            with open(tool, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(mutated)
            # un mutant qui ne compile pas ne prouve rien : il ne doit pas compter comme tue
            try:
                py_compile.compile(tool, doraise=True)
            except py_compile.PyCompileError as err:
                print("%s : MUTANT NON JOUE (syntaxe invalide : %s)" % (name, err))
                survivants.append(name)
                continue
            r = subprocess.run([sys.executable, "-I", test], capture_output=True, text=True,
                               encoding="utf-8", cwd=tmp)
            fails = [l for l in r.stdout.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
            verdict = "TUE" if r.returncode != 0 else "SURVIVANT"
            print("%s : %s (exit %s)" % (name, verdict, r.returncode))
            if fails:
                print("  " + "\n  ".join(fails[:4]))
            if r.returncode == 0:
                survivants.append(name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print()
    if survivants:
        print("MUTANTS SURVIVANTS : %d / %d -> %s" % (len(survivants), len(MUTANTS), survivants))
        return 1
    print("BATTERIE : %d mutants joues, %d tues" % (len(MUTANTS), len(MUTANTS)))
    return 0


if __name__ == "__main__":
    if "--mutants" in sys.argv[1:]:
        sys.exit(mutants())
    unittest.main(verbosity=2)
