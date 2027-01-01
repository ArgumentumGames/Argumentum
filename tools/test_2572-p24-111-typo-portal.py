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
  3. La date : « 30/01/2005 » devient « 12/12/2026 », UNE fois par langue, dans /privacy
     seulement (decision de l owner, Q-2026-12-09-2 -> reco (a)) ; le libelle TRONQUE du fr
     est repare (« Date de dernière mise à jour »), les 7 autres libelles, le « : » pleine
     chasse du zh et l espace insecable du fr ne bougent pas.
  4. Le texte AFFICHE : retirer la balise Word <st1:personname> doit garder son texte
     interieur ; inserer un </li> doit refermer le bon item. La suite relit le texte
     decode (balises retirees) et le compare octet a octet.

LE REJEU, BLOB A BLOB (defaut releve par ai-01 sur #2572 : 23 cas verts, 1 rouge — et un
cas qui ne rejouait plus rien)
  Sur un poste `core.autocrlf=true`, l arbre de travail porte des CRLF la ou les blobs
  portent des LF : comparer un blob a un fichier de l arbre de travail y rougit toujours.
  Et une fois la correction commitee, `HEAD:` ne porte plus les octets d avant ; une fois le
  TEXTE remplace (A01-25, #2829 : /privacy recrite le 31/12), il ne porte plus non plus les
  octets deposes. Aucun des deux cotes ne se lit donc plus dans HEAD. Le cas de
  reproductibilite rejoue donc l outil — par import, `corrige_fichier`, le chemin de
  `run()` sans les E/S — sur les octets d AVANT, et compare le resultat aux octets DEPOSES :
    - les octets d avant : les 8 blobs de master 159410de, EMBARQUES dans l archive
      `tools/2572-p24-111-avant.tar.gz` (un `git archive` de ce commit) et epingles ICI par
      leur identite (oid du blob, sha256 des octets) — ecrits deux fois : les donnees dans
      l archive, les empreintes dans ce fichier ;
    - les octets deposes : les 8 blobs que le correctif a livres (bd332158), epingles ICI
      par leur identite (oid du blob, sha256 des octets) : l oid et l empreinte de ce que
      l outil rend sont recalcules et compares.
  Ni les uns ni les autres ne sont lus dans l arbre de travail. L archive rend le rejeu
  jouable partout, y compris sur un clone `fetch-depth: 1` (la CI) et hors depot (la
  batterie de mutants). Quand un objet git manque, le cas qui le lit le DIT (saut nomme) :
  la CI exige la ligne « REJEU : JOUE, 8/8 fichiers ». Le controle inverse est dans la
  suite : chaque ecart qu on introduit dans les octets deposes (un </li> defait, une fin
  de ligne reecrite, l ancienne date revenue, le libelle du fr non repare, un octet hors
  <value>) est nomme par la comparaison.

LA BATTERIE NOMME LE CAS QUI TUE (revision du 18/12, ordre ai-01 #458)
  `--mutants` disait « TUE (exit 1) » sans dire PAR QUEL CAS : `FAIL:` part sur STDERR, et
  l ancien filtre lisait STDOUT. Desormais chaque mutant declare, dans TUEURS, le cas de
  CETTE suite qui doit le tuer ; la batterie lit les cas rouges dans le rapport unittest
  (en-tetes « FAIL: <cas> » / « ERROR: <cas> » sur STDERR) et ne compte un mutant TUE que
  si le cas nomme est rouge. Un mutant dont le cas nomme reste vert est un trou du banc
  (sortie 1), meme si d autres cas rougissent. Un temoin — la copie NON mutee, jouee hors
  depot — doit etre vert avant tout classement : un banc rouge ne classe rien.
"""

import hashlib
import html
import importlib.util
import io
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tarfile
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
NOUVELLE_DATE = "12/12/2026"
LIBELLE_FR_AVANT = "Date de dernière mise"            # libellé TRONQUÉ
LIBELLE_FR_APRES = "Date de dernière mise à jour"
INSECABLE = " "                                  # devant les deux-points de la date, dans le fr
CURLY = "’"

# Le texte intérieur du marqueur Word, langue par langue (mesure sur master 159410de).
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

# La ligne de la date, langue par langue : (libellé entre <b> et </b>, séparateur entre
# </a> et la date) — mesure sur les BLOBS de master 159410de, texte affiché. Le libellé du
# fr est tronqué ; le zh porte un « : » pleine chasse (U+FF1A) ; le fa un ZWNJ (U+200C).
LIBELLE_DATE = {
    "GlobalResources.resx": ("Date of last update", ": "),
    "GlobalResources.fr-FR.resx": (LIBELLE_FR_AVANT, INSECABLE + ": le "),
    "GlobalResources.es-ES.resx": ("Fecha de última actualización", ": "),
    "GlobalResources.pt-BR.resx": ("Data da última atualização", ": "),
    "GlobalResources.ru-RU.resx": ("Дата последнего обновления", ": "),
    "GlobalResources.zh-CN.resx": ("最后更新日期", "："),
    "GlobalResources.ar-SA.resx": ("تاريخ آخر تحديث", ": "),
    "GlobalResources.fa-IR.resx": ("تاریخ آخرین به‌روزرسانی", ": "),
}

# --- les octets d'AVANT : embarqués, et épinglés par leur identité ----------------------
# ARCHIVE est la sortie, telle quelle, de :
#   git archive --format=tar.gz 159410de -- DNNPlatform/App_GlobalResources/GlobalResources.resx
#       (… les 8 chemins de FILES)            # 171 265 octets, mesure du 10/12/2026
# Son en-tête pax global porte l'identité du commit ; chaque membre régulier s'appelle par
# son chemin dans le dépôt. L'archive porte les DONNÉES, AVANT porte les EMPREINTES :
# fichier -> (oid du blob à AVANT_COMMIT, sha256 de ses octets), mesurés par
#   git rev-parse 159410de:DNNPlatform/App_GlobalResources/<fichier>
#   git cat-file blob <oid> | sha256sum
# Les deux se vérifient l'un l'autre, et — quand git a les objets — contre git.
ARCHIVE = os.path.join(ICI, "2572-p24-111-avant.tar.gz")
ARCHIVE_SHA256 = "73f1d55fad021c6dffa2e32accea4d8b8f5a31f0253febcd46a7a907af1da738"
AVANT_COMMIT = "159410de17bcc394276153b42be0a5bba903cff1"
AVANT = {
    "GlobalResources.resx": (
        "e1f7e65c3fcf8e70007ceb283796a590fdb05407",
        "80d064cf5d2e3e7bd182b2eb304d2a07811b2dd472039ae2024fb05dbddda5af"),
    "GlobalResources.fr-FR.resx": (
        "51f988d45153b307d91758bdfb767ad0ca158597",
        "810be67b6189922cf21e95707fd32f8542515320d1f2fe0b85db33791b884577"),
    "GlobalResources.es-ES.resx": (
        "80f638313a787871871d25afba684b633b174de7",
        "87ccfb260aeba8685f7e1f1eebc7fe177e214034e5dedaaa61b1bca159d290f4"),
    "GlobalResources.pt-BR.resx": (
        "2b77e222a2fa6008180e555f03beda124cbc106d",
        "6514f9fa486ce17f18b546b1eead375102722da9913e986afc1ae5109d21ef05"),
    "GlobalResources.ru-RU.resx": (
        "1ed1a0ebd900b8b744abc47c90aab3d2e1450e28",
        "2fa4a32187e8cc3bbd55a302e0fce2e2c7494c6087731fe3e881004f7339f810"),
    "GlobalResources.zh-CN.resx": (
        "2678cbf584ded488d61b7d6f7ccaf950d3dd067f",
        "6f6ba66b49577b7fda688c64ce72f14881fafc79c92e942e36f916d5c8b21eea"),
    "GlobalResources.ar-SA.resx": (
        "75c3b623a2f0feb3a27aa129551c33d8af59e7f8",
        "6d4054c9d1738c5dc34573c13cf4fe226ecaf4ffbaae76979bd910c7395d5d11"),
    "GlobalResources.fa-IR.resx": (
        "0f6f8ceb5a0a2e72b410118d2b00d0e42067b056",
        "253359db4a3682e194c87efb799b46e41ddbb07741c57422cf02208474fd6483"),
}

# --- les octets DÉPOSÉS : épinglés par leur identité --------------------------------------
# Ce que le correctif a livré (DEPOSE_COMMIT), fichier -> (oid du blob, sha256), mesurés le
# 31/12/2026, avant que le grain A01-25 (#2829) ne remplace le texte de /privacy, par
#   git rev-parse bd332158:DNNPlatform/App_GlobalResources/<fichier>
#   git cat-file blob <oid> | sha256sum
DEPOSE_COMMIT = "bd33215870b4da5449a417d606cf99cf60166cbe"
DEPOSE = {
    "GlobalResources.resx": (
        "0aea10a3fad23e7df2ee272b495a700082f9918f",
        "a3d46d38266a08db466e938cd8b20792e6ff04683d95f9cfba1a759c290a8f0d"),
    "GlobalResources.fr-FR.resx": (
        "b56b3cd2abc09eb7b0ac9e0638f9c9c408f203db",
        "fc2380923958aec2bf44a77773faa984dbcff442a562666dd38dc8c9a783f1e3"),
    "GlobalResources.es-ES.resx": (
        "0011bfbfa9c7b45960f6c367c464c40dab6adb72",
        "ec17af18c673528685220d19ed8c252dd2703d2f861f875ac7d479fc206edb6f"),
    "GlobalResources.pt-BR.resx": (
        "313a39e3ce39cbb902da5a766f2c4482ac70b6e1",
        "8df36f8ce4a0289b45499db09ae8f63e7b3ff8340baa9024b1608718bcf74464"),
    "GlobalResources.ru-RU.resx": (
        "75acda915decd3b578dbf97736368e0e6ef64b64",
        "9e3aa6f98e76234ffeb191bcbed13489c214783087a323a38e80f02eb1737cf3"),
    "GlobalResources.zh-CN.resx": (
        "b334e1cfe967c8c4308a9935987eed21ed41fbf6",
        "6b2a4a96af3e708ef82fcffe39fbcc6a33b777b71871f7fc5333caf1f76fc16a"),
    "GlobalResources.ar-SA.resx": (
        "f7a8892f9480a67ffc42285c83de0e9e13eed196",
        "50ba2ac1d61e1b8bfe36d3a2d460e8d63bde8bb9771992f476bad0d3815e26e3"),
    "GlobalResources.fa-IR.resx": (
        "d6ffd1361bb2b20b351fb4b10d1df47053052a31",
        "cc62a5867e0830bd6fd894eda3703da1f83a7b63245086bb85becbc8374d0795"),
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


def _privacy(f):
    """La valeur /privacy : la table des matieres + la ligne de la date + le texte.
    La ligne de la date a la forme mesuree sur master 159410de, langue par langue
    (LIBELLE_DATE) : dans le fr, le libelle est TRONQUE et l'espace insecable precede les
    deux-points ; le zh porte un « : » pleine chasse.
    fr : 57 apostrophes droites, 8 apostrophes deja typographiques, 1 date. Les autres
    langues : ni apostrophe droite ni apostrophe typographique."""
    fr = (f == FR)
    quote = "&quot;" if fr else '"'
    libelle, sep = LIBELLE_DATE[f]
    tete = "&lt;p align={q}left{q}&gt;&lt;b&gt;{l}&lt;/b&gt;&lt;/a&gt;{s}{d}&lt;/p&gt;".format(
        q=quote, l=libelle, s=sep, d=DATE)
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
    return _fichier(_terms(f == FR, ST1_INTERIEUR[f]), _privacy(f), eol)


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


def _apres_date(blob, n):
    """Les n octets qui suivent la date (l'ancienne ou la nouvelle : même longueur)."""
    i = max(blob.find(DATE.encode()), blob.find(NOUVELLE_DATE.encode()))
    assert i > 0, "date absente"
    return blob[i + 10:i + 10 + n]


def _avant_date(blob, n):
    """Les n octets qui precedent la date — le libelle et son separateur compris."""
    i = max(blob.find(DATE.encode()), blob.find(NOUVELLE_DATE.encode()))
    assert i > 0, "date absente"
    return blob[i - n:i]


def _ecarts_rejeu(f, rejoue, depose):
    """Les ecarts entre les octets REJOUES et les octets DEPOSES (liste vide = identiques).

    Comparaison OCTET a octet : aucune normalisation — ni fin de ligne, ni blanc, ni
    codage. C'est la comparaison d'un poste `autocrlf=false` qui rougit sur le defaut
    releve par ai-01, et elle doit rougir aussi.
    """
    if rejoue == depose:
        return []
    n = min(len(rejoue), len(depose))
    i = 0
    while i < n and rejoue[i] == depose[i]:
        i += 1
    return ["%s : %d octets rejoues, %d deposes ; premier octet different en position %d "
            "(rejoue %r, depose %r)" % (f, len(rejoue), len(depose), i,
                                        rejoue[i:i + 10], depose[i:i + 10])]


def _git(*args):
    """La sortie d'une commande `git` lancee a la racine du depot, ou None si elle echoue
    (git absent, pas de depot, objet absent). Aucun reseau : un clone partiel n'ira pas
    chercher un objet manquant (GIT_NO_LAZY_FETCH)."""
    try:
        r = subprocess.run(["git"] + list(args), capture_output=True, cwd=REPO, timeout=120,
                           env=dict(os.environ, GIT_NO_LAZY_FETCH="1"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def _identite(octets):
    """(oid du blob git, sha256) de ces octets, recalcules ici, sans git."""
    entete = ("blob %d" % len(octets)).encode() + bytes(1)
    return hashlib.sha1(entete + octets).hexdigest(), hashlib.sha256(octets).hexdigest()


def _octets_avant():
    """Les octets d'AVANT, lus dans l'archive embarquee : {fichier: octets}.

    L'identite est verifiee avant tout rejeu : l'archive elle-meme (son empreinte), le
    commit qu'elle declare, ses membres (les 8 fichiers du depot, et rien d'autre) et
    l'empreinte de chacun. Un ecart leve AssertionError : on ne rejoue pas sur des octets
    dont l'identite n'est pas etablie.
    """
    with open(ARCHIVE, "rb") as fh:
        brut = fh.read()
    assert hashlib.sha256(brut).hexdigest() == ARCHIVE_SHA256, (
        "l'archive embarquee lue n'est pas celle commitee (%d octets lus) : fins de ligne "
        "converties a l'extraction ?" % len(brut))
    membres = {}
    with tarfile.open(fileobj=io.BytesIO(brut), mode="r:gz") as t:
        assert t.pax_headers.get("comment") == AVANT_COMMIT, dict(t.pax_headers)
        for m in t.getmembers():
            if m.isreg():
                membres[m.name] = t.extractfile(m).read()
    assert sorted(membres) == sorted(DIR + "/" + f for f in FILES), sorted(membres)
    for f in FILES:
        assert hashlib.sha256(membres[DIR + "/" + f]).hexdigest() == AVANT[f][1], f
    return {f: membres[DIR + "/" + f] for f in FILES}


def _est_corrigee(f, blob):
    """La mesure de la suite : le fichier porte-t-il les corrections ? (compte independant
    de l'outil, ecrit ici.)"""
    termes = _valeur(blob, TERMS)
    priv = _valeur(blob, PRIVACY)
    if "st1:personname" in termes or DEFECT_LI in priv:
        return False
    if priv.count(FIXED_LI) != 8:
        return False
    if DATE in priv or priv.count(NOUVELLE_DATE) != 1:
        return False
    if f == FR:
        if "&apos;" in termes or "quand à" in termes:
            return False
        if termes.count("quant à") != 2 or termes.count("d’œuvre dérivée") != 1:
            return False
        if "'" in _texte_affiche(priv):
            return False
        if LIBELLE_FR_APRES + INSECABLE not in _texte_affiche(priv):
            return False
    return True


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
        return subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--repo", self.dir] + args,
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

    def test_la_date_change_une_fois_et_rien_autour(self):
        """« 30/01/2005 » devient « 12/12/2026 » : UNE fois par langue, dans /privacy
        seulement. Ce qui suit la date est identique, et ce qui la précède aussi hors du fr :
        le libellé et son séparateur (le « : » pleine chasse du zh, l'insécable du fr)
        ne bougent pas. L'instrument voit la date d'avant (compte 1) avant de conclure 0."""
        avant = {f: self.lire(f) for f in FILES}
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        for f in FILES:
            a, b = avant[f], self.lire(f)
            self.assertEqual(a.count(DATE.encode()), 1, "%s : la date d'avant, compte" % f)
            self.assertEqual(a.count(NOUVELLE_DATE.encode()), 0, f)
            self.assertEqual(b.count(DATE.encode()), 0, "%s : l'ancienne date reste" % f)
            self.assertEqual(b.count(NOUVELLE_DATE.encode()), 1, "%s : la nouvelle date, compte" % f)
            self.assertEqual(_valeur(b, TERMS).count(NOUVELLE_DATE), 0, "%s : /terms touché" % f)
            self.assertEqual(_apres_date(b, 8), _apres_date(a, 8), "%s : après la date" % f)
            if f != FR:
                self.assertEqual(_avant_date(b, 80), _avant_date(a, 80), "%s : libellé bougé" % f)
                self.assertNotIn("à jour", _valeur(b, PRIVACY), f)

    def test_le_libelle_tronque_du_fr_est_repare(self):
        """fr : « Date de dernière mise » (libellé tronqué) devient « Date de dernière mise
        à jour » — dans les octets bruts comme dans le texte affiché — et l'espace insécable
        qui précède les deux-points est gardé."""
        avant = self.lire(FR)
        self.assertEqual(avant.count((LIBELLE_FR_AVANT + "&lt;/b&gt;").encode()), 1)
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        apres = self.lire(FR)
        self.assertNotIn((LIBELLE_FR_AVANT + "&lt;/b&gt;").encode(), apres)
        self.assertEqual(apres.count((LIBELLE_FR_APRES + "&lt;/b&gt;").encode()), 1)
        texte = _texte_affiche(_valeur(apres, PRIVACY))
        self.assertIn(LIBELLE_FR_APRES + INSECABLE + ": le " + NOUVELLE_DATE, texte)
        self.assertNotIn(LIBELLE_FR_AVANT + INSECABLE, texte)   # la forme tronquée, seule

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
        annoncees — 59 apostrophes, « quand »->« quant », « d'ouvre »->« d'oeuvre », la
        date dans les 8 langues, le libelle du fr."""
        attendu_terms = (_texte_affiche(_valeur(self.lire(FR), TERMS))
                          .replace("'", CURLY)
                          .replace("quand à", "quant à")
                          .replace("d’ouvre dérivée", "d’œuvre dérivée"))
        attendu_priv = (_texte_affiche(_valeur(self.lire(FR), PRIVACY)).replace("'", CURLY)
                        .replace(LIBELLE_FR_AVANT + INSECABLE, LIBELLE_FR_APRES + INSECABLE)
                        .replace(DATE, NOUVELLE_DATE))
        autres = {f: (_texte_affiche(_valeur(self.lire(f), TERMS)),
                      _texte_affiche(_valeur(self.lire(f), PRIVACY)).replace(DATE, NOUVELLE_DATE))
                  for f in FILES if f != FR}
        self.assertEqual(self.outil(["--apply"]).returncode, 0)
        self.assertEqual(_texte_affiche(_valeur(self.lire(FR), TERMS)), attendu_terms)
        self.assertEqual(_texte_affiche(_valeur(self.lire(FR), PRIVACY)), attendu_priv)
        # les autres langues : le texte affiché ne diffère QUE par la date (seules les
        # balises changent ailleurs)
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
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", TOOL, "--self-test"],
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
    """Le depot reel : les corrections de /terms y sont toujours.

    /privacy n est plus lu ici : son texte a ete reecrit le 31/12 (A01-25, #2829), les
    comptes de l outil (7 transitions, la date du 12/12, 65 apostrophes) decrivent l ancien.
    Sur le depot d aujourd hui, l outil REFUSE donc d ecrire, et c est voulu. /terms, lui,
    n a pas change : ses corrections restent gardees. (Ce cas lit l arbre de travail : les
    comptes portent sur les valeurs, pas sur les fins de ligne du poste.)"""

    def setUp(self):
        if not os.path.isdir(os.path.join(REPO, DIR)):
            self.skipTest("depot absent : %s" % os.path.join(REPO, DIR))
        self.avant = {}
        for f in FILES:
            with open(os.path.join(REPO, DIR, f), "rb") as fh:
                self.avant[f] = fh.read()

    def test_terms_du_depot_porte_toujours_les_corrections(self):
        """L outil voit l etat « apres » dans les 8 fichiers, et la mesure ecrite ici aussi ;
        une correction defaite dans le fr rougit (controle inverse, sur une copie)."""
        outil = _outil()
        for f in FILES:
            self.assertEqual(outil.etat_fichier(self.avant[f], TERMS, f == FR), "post", f)
            self.assertNotIn("st1:personname", _valeur(self.avant[f], TERMS), f)
        termes = _valeur(self.avant[FR], TERMS)
        self.assertEqual((termes.count("quant à"), termes.count("quand à")), (2, 0))
        s, e = _span(self.avant[FR], TERMS)
        defait = (self.avant[FR][:s]
                  + self.avant[FR][s:e].replace("quant à".encode(), "quand à".encode(), 1)
                  + self.avant[FR][e:])
        self.assertNotEqual(outil.etat_fichier(defait, TERMS, True), "post")


class Rejeu(unittest.TestCase):
    """Le correctif depose est REPRODUCTIBLE, et le rejeu VOIT un ecart.

    Les octets d avant viennent de l archive embarquee (identite verifiee par ses
    empreintes), les octets deposes de leurs empreintes (DEPOSE) — jamais de l arbre de travail,
    qui porte les fins de ligne du poste (le defaut releve par ai-01 : 1 cas rouge sur 24
    sur un poste `core.autocrlf=true`).
    """

    def setUp(self):
        if not os.path.isfile(ARCHIVE):
            self.skipTest("archive embarquee absente : %s" % os.path.basename(ARCHIVE))
        self.avant = _octets_avant()      # identité vérifiée, sinon AssertionError

    def test_l_archive_embarquee_porte_les_huit_blobs_epingles(self):
        """L archive est un `git archive` d AVANT_COMMIT : elle porte les 8 fichiers du
        depot, et rien d autre, et chaque membre vaut l empreinte ecrite ICI (c est
        `_octets_avant`, en amont de chaque cas de cette classe : un ecart serait une
        AssertionError, pas un saut). Ici on nomme ce que cet identite garantit."""
        self.assertEqual(sorted(self.avant), sorted(FILES))
        self.assertEqual(len(set(self.avant.values())), len(FILES))     # 8 fichiers distincts
        for f in FILES:
            self.assertTrue(self.avant[f].startswith(BOM), "%s : BOM absent des octets d'avant" % f)
            self.assertIn(b"30/01/2005", self.avant[f], f)

    def test_les_blobs_d_avant_sont_ceux_de_git(self):
        """Provenance : chaque membre de l archive est OCTET POUR OCTET le blob d
        AVANT_COMMIT dans git (oid epingle). Objets absents — clone superficiel
        (`fetch-depth: 1`, la CI), suite jouee hors depot — : saut NOMME."""
        lus = {f: _git("cat-file", "blob", AVANT[f][0]) for f in FILES}
        manquants = [f for f in FILES if lus[f] is None]
        if manquants:
            self.skipTest("%d objet(s) d'avant absent(s) du dépôt local (%s…) : clone superficiel "
                          "(fetch-depth: 1) ou suite hors dépôt — l'identité des octets d'avant "
                          "est alors portée par les empreintes de l'archive embarquée"
                          % (len(manquants), manquants[0]))
        for f in FILES:
            self.assertEqual(lus[f], self.avant[f], "%s : l'archive n'est pas le blob de git" % f)

    def test_les_octets_d_avant_reels_passent_les_deux_routes(self):
        """Sur les VRAIS octets d avant (pas la fixture) : l outil ne refuse rien, voit
        l etat « avant » en entrée et « après » en sortie pour les deux clés, et la mesure
        independante de la suite voit la correction."""
        outil = _outil()
        for f in FILES:
            for key in KEYS:
                self.assertEqual(outil.etat_fichier(self.avant[f], key, f == FR), "pre", (f, key))
            rejoue = outil.corrige_fichier(self.avant[f], f == FR)
            self.assertNotEqual(rejoue, self.avant[f], f)
            for key in KEYS:
                self.assertEqual(outil.etat_fichier(rejoue, key, f == FR), "post", (f, key))
            self.assertTrue(_est_corrigee(f, rejoue), f)
            self.assertEqual(_ecarts_rejeu(f, rejoue, rejoue), [])

    def test_le_correctif_depose_est_reproductible(self):
        """Rejouer l outil sur les octets d AVANT (les 8 blobs de 159410de, embarques) redonne,
        octet pour octet, les octets DEPOSES par le correctif : l oid git et le sha256 de la
        sortie sont ceux epingles dans DEPOSE. La correction publiee n est pas un coup de
        main. La CI exige la ligne « REJEU : JOUE, 8/8 fichiers »."""
        outil = _outil()
        self.assertEqual(sorted(DEPOSE), sorted(FILES))
        for f in FILES:
            rejoue = outil.corrige_fichier(self.avant[f], f == FR)
            self.assertTrue(_est_corrigee(f, rejoue), "%s : non corrigé (mesure de la suite)" % f)
            self.assertEqual(_identite(rejoue), DEPOSE[f],
                             "%s : l'outil ne redonne pas le blob déposé" % f)
            self.assertNotEqual(_identite(rejoue + b" "), DEPOSE[f], f)      # l'empreinte voit un octet
        print("\nREJEU : JOUE, %d/%d fichiers - l'outil rejoue sur les blobs d'avant (%s) redonne "
              "les blobs deposes (%s), octet pour octet"
              % (len(FILES), len(FILES), AVANT_COMMIT[:8], DEPOSE_COMMIT[:8]))

    def test_les_blobs_deposes_sont_ceux_de_git(self):
        """Provenance des empreintes : les blobs epingles sont ceux de DEPOSE_COMMIT dans git.
        Objets absents (clone superficiel, suite hors depot) : saut NOMME."""
        lus = {f: _git("cat-file", "blob", "%s:%s/%s" % (DEPOSE_COMMIT, DIR, f)) for f in FILES}
        manquants = [f for f in FILES if lus[f] is None]
        if manquants:
            self.skipTest("%d blob(s) déposé(s) absent(s) du dépôt local (%s…) : clone superficiel "
                          "ou suite hors dépôt" % (len(manquants), manquants[0]))
        for f in FILES:
            self.assertEqual(_identite(lus[f]), DEPOSE[f], f)

    def test_un_ecart_des_octets_deposes_est_vu(self):
        """Contrôle inverse : la comparaison du rejeu rougit sur CHAQUE écart entre les
        octets rejoués et les octets déposés — un </li> défait, une fin de ligne réécrite,
        l'ancienne date revenue, un octet hors <value> changé, et dans le fr une apostrophe
        droite revenue ou le libellé non réparé. L'écart est NOMMÉ (fichier, position)."""
        outil = _outil()
        vus = 0
        for f in FILES:
            depose = outil.corrige_fichier(self.avant[f], f == FR)       # témoin : la sortie exacte
            self.assertEqual(_ecarts_rejeu(f, depose, depose), [], "%s : témoin" % f)
            s, e = _span(depose, PRIVACY)
            cas = {
                "un </li> défait": (depose[:s]
                                    + depose[s:e].replace(FIXED_LI.encode(), DEFECT_LI.encode(), 1)
                                    + depose[e:]),
                "l'ancienne date revenue": depose.replace(NOUVELLE_DATE.encode(), DATE.encode()),
                "une fin de ligne réécrite": (depose.replace(b"\r\n", b"\n", 1) if b"\r\n" in depose
                                              else depose.replace(b"\n", b"\r\n", 1)),
                "un octet hors <value> changé": depose.replace(b"</root>", b"< /root>", 1),
                "un octet de plus": depose + b" ",
                "un octet de moins": depose[:-1],
            }
            if f == FR:
                i = depose.find(CURLY.encode(), s)
                self.assertTrue(s < i < e, "pas d'apostrophe typographique dans /privacy du fr")
                cas["une apostrophe droite revenue"] = depose[:i] + b"'" + depose[i + 3:]
                cas["le libellé non réparé"] = depose.replace(LIBELLE_FR_APRES.encode(),
                                                              LIBELLE_FR_AVANT.encode(), 1)
            for nom, alt in sorted(cas.items()):
                self.assertNotEqual(alt, depose, (f, nom, "l'aiguille n'existe pas dans ces octets"))
                ecarts = _ecarts_rejeu(f, depose, alt)
                self.assertEqual(len(ecarts), 1, (f, nom, ecarts))
                self.assertTrue(ecarts[0].startswith(f + " : "), (f, nom, ecarts))
                vus += 1
        self.assertEqual(vus, 6 * len(FILES) + 2)

    def test_corrige_fichier_passe_par_la_seconde_route(self):
        """`corrige_fichier` — la porte du rejeu — vérifie sa sortie : une seconde route qui
        parle doit le faire refuser. La garde est essayée là où la première est muette (des
        octets d'avant CONFORMES : l'écriture ne refuse rien)."""
        outil = _outil()
        garde = outil.verifie
        self.addCleanup(setattr, outil, "verifie", garde)
        outil.verifie = lambda *a, **k: ["écart factice"]
        with self.assertRaises(outil.Refus, msg="un écart de la seconde route a été accepté"):
            outil.corrige_fichier(self.avant["GlobalResources.resx"], False)

    def test_le_rapport_de_la_date_porte_la_nouvelle_date(self):
        """La ligne de RAPPORT de la date est lue depuis la constante : elle dit
        « date 30/01/2005 -> 12/12/2026 ». Aucun autre cas de cette suite ne la
        voyait (le rapport est rendu par `transforme`, jamais relu) : une regression
        sur cette ligne laisserait la suite verte. Le mutant m29 la casse, et c'est
        ce cas qui le tue."""
        outil = _outil()
        blob = self.avant["GlobalResources.resx"]
        s, e = _span(blob, outil.PRIVACY)
        _apres, rapport = outil.transforme(blob[s:e], outil.PRIVACY, False)
        lignes = [l for l in rapport if l.startswith("date ")]
        self.assertEqual(lignes, ["date 30/01/2005 -> 12/12/2026"],
                         "le rapport de la date : %r" % (lignes,))
        self.assertNotIn("-> 30/01/2005", lignes[0], "le rapport garde l'ancienne date")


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
    # --- la date, le libellé du fr, et le rejeu (delta du 10/12, ordre ai-01 #2572) ---------
    ("m20-date-non-remplacee",
     "        apres, hors, dans = remplace_hors_balises(apres, DATE_ANCIENNE, DATE_NOUVELLE)",
     "        apres, hors, dans = remplace_hors_balises(apres, DATE_ANCIENNE, DATE_ANCIENNE)"),
    ("m21-libelle-tronque-du-fr-non-repare",
     "            apres, hors, dans = remplace_hors_balises(apres, TEXTE_FR_AVANT, TEXTE_FR_APRES)",
     "            apres, hors, dans = remplace_hors_balises(apres, TEXTE_FR_AVANT, TEXTE_FR_AVANT)"),
    ("m22-date-absente-de-la-seconde-route",
     "        texte = texte.replace(DATE_ANCIENNE.decode(), DATE_NOUVELLE.decode())",
     "        texte = texte.replace(DATE_ANCIENNE.decode(), DATE_ANCIENNE.decode())"),
    ("m23-libelle-absent-de-la-seconde-route",
     "            texte = texte.replace(TEXTE_FR_AVANT.decode() + INSECABLE,\n"
     "                                  TEXTE_FR_APRES.decode() + INSECABLE)",
     "            texte = texte"),
    ("m24-epingle-de-date-apres-deplacee",
     '              "li_corriges": 8, "date_ancienne": 0, "date_nouvelle": 1},',
     '              "li_corriges": 8, "date_ancienne": 0, "date_nouvelle": 0},'),
    ("m25-epingle-de-date-avant-deplacee",
     '              "li_corriges": 1, "date_ancienne": 1, "date_nouvelle": 0},',
     '              "li_corriges": 1, "date_ancienne": 0, "date_nouvelle": 0},'),
    ("m26-rejeu-une-seule-cle",
     "    for key in cles:\n        s, e = value_span(courant, key)",
     "    for key in cles[:1]:\n        s, e = value_span(courant, key)"),
    ("m27-rejeu-sans-seconde-route",
     "    manques = verifie_fichier(raw, courant, est_fr, cles)\n    if manques:",
     "    manques = []\n    if manques:"),
    ("m28-epingle-du-libelle-apres-deplacee",
     '"curly": 65,\n              "libelle_tronque": 0, "libelle_repare": 1},',
     '"curly": 65,\n              "libelle_tronque": 0, "libelle_repare": 0},'),
    ("m29-ligne-de-rapport-de-la-date-cassee",
     '        rapport.append("date 30/01/2005 -> %s" % DATE_NOUVELLE.decode())',
     '        rapport.append("date 30/01/2005 -> %s" % DATE_ANCIENNE.decode())'),
]

# LE CAS QUI TUE, mutant par mutant : le nom d'un `test_*` de CETTE suite, mesure le 18/12
# sur la copie mutee (le rapport unittest nomme tous les cas rouges ; l'un d'eux est nomme
# ici comme LE tueur attendu). La batterie ne compte un mutant TUE que si ce cas-la est
# rouge.
TUEURS = {
    "m1-cle-ambigue-ignoree": "test_une_cle_ambigue_est_refusee_nommee",
    "m2-octets-hors-valeur-non-verifies": "test_les_octets_hors_valeur_sont_vus",
    "m3-texte-affiche-non-verifie": "test_le_texte_affiche_est_vu",
    "m4-sequence-de-balises-non-verifiee": "test_la_sequence_de_balises_est_vue",
    "m5-bom-non-verifie": "test_le_bom_est_vu",
    "m6-fins-de-ligne-non-verifiees": "test_les_fins_de_ligne_sont_vues",
    "m7-xml-mal-forme-non-verifie": "test_un_xml_mal_forme_est_vu",
    "m8-texte-interieur-st1-jete": "test_le_texte_interieur_du_marqueur_word_est_conserve",
    "m9-fermetures-li-non-poses": "test_les_balises_ajoutees_sont_les_sept_transitions",
    "m10-apostrophes-terms-non-converties": "test_le_texte_affiche_ne_difie_que_par_les_corrections",
    "m11-quand-a-non-corrige": "test_le_texte_affiche_ne_difie_que_par_les_corrections",
    "m12-ouvre-non-corrige": "test_le_texte_affiche_ne_difie_que_par_les_corrections",
    "m13-apostrophe-dans-balise-ignoree": "test_une_apostrophe_dans_une_balise_est_refusee",
    "m14-etat-avant-toujours-vrai": "test_apres_le_correctif_le_controle_est_vert",
    "m15-etat-apres-toujours-vrai": "test_le_controle_rougit_si_la_correction_n_est_plus_la",
    "m16-ecarts-de-comptes-ignores": "test_un_compte_inattendu_est_refuse_nomme",
    "m17-un-seul-fichier-ecrit": "test_le_texte_interieur_du_marqueur_word_est_conserve",
    "m18-epingle-des-transitions-deplacee": "test_avant_le_correctif_le_controle_est_rouge",
    "m19-apostrophes-droites-privees-non-converties": "test_le_texte_affiche_ne_difie_que_par_les_corrections",
    "m20-date-non-remplacee": "test_la_date_change_une_fois_et_rien_autour",
    "m21-libelle-tronque-du-fr-non-repare": "test_le_libelle_tronque_du_fr_est_repare",
    "m22-date-absente-de-la-seconde-route": "test_la_date_change_une_fois_et_rien_autour",
    "m23-libelle-absent-de-la-seconde-route": "test_le_libelle_tronque_du_fr_est_repare",
    "m24-epingle-de-date-apres-deplacee": "test_apres_le_correctif_le_controle_est_vert",
    "m25-epingle-de-date-avant-deplacee": "test_avant_le_correctif_le_controle_est_rouge",
    "m26-rejeu-une-seule-cle": "test_les_octets_d_avant_reels_passent_les_deux_routes",
    "m27-rejeu-sans-seconde-route": "test_corrige_fichier_passe_par_la_seconde_route",
    "m28-epingle-du-libelle-apres-deplacee": "test_apres_le_correctif_le_controle_est_vert",
    "m29-ligne-de-rapport-de-la-date-cassee": "test_le_rapport_de_la_date_porte_la_nouvelle_date",
}

SELF = os.path.abspath(__file__)


def rouges(stderr: str) -> list:
    """Les cas rouges lus dans le rapport unittest (STDERR), dans l'ordre du rapport.

    unittest ecrit ses en-tetes `FAIL: <cas> (module.Classe.<cas>)` et `ERROR: <cas> (...)`
    sur STDERR ; STDOUT ne porte que `... FAIL` en fin de ligne, la ou l'ancien filtre
    `l.startswith(("FAIL:", "ERROR:"))` ne voyait jamais rien."""
    vus = []
    for m in re.finditer(r"^(?:FAIL|ERROR): (\S+) \(", stderr, re.M):
        if m.group(1) not in vus:
            vus.append(m.group(1))
    return vus


def temoin() -> tuple:
    """Joue la suite sur une copie NON mutee, hors de tout depot. Rend (ok, detail).

    Un banc rouge ne classe rien : chaque mutant serait « tue » par un cas deja rouge.
    """
    tmp = tempfile.mkdtemp(prefix="mut2572-temoin-")
    try:
        tool = os.path.join(tmp, os.path.basename(TOOL))
        test = os.path.join(tmp, os.path.basename(SELF))
        shutil.copy(TOOL, tool)
        shutil.copy(SELF, test)
        shutil.copy(ARCHIVE, os.path.join(tmp, os.path.basename(ARCHIVE)))
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", test], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=tmp)
        if r.returncode != 0:
            return False, "exit %s ; rouges : %s" % (
                r.returncode, ", ".join(rouges(r.stderr or "")) or "aucun")
        return True, "exit 0"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mutants() -> int:
    """Batterie de mutants : chacun doit ALLUMER cette suite, PAR LE CAS QU'IL NOMME.

    L'outil, la suite et l'archive des octets d'avant sont copiés HORS de tout dépôt. Un
    témoin — la copie NON mutée — doit être vert avant tout classement. La mutation est
    ensuite appliquée à la copie de l'outil, la copie de la suite est jouée, et les cas
    rouges sont lus dans le rapport unittest (STDERR). Un mutant n'est compté TUE que si le
    cas que TUEURS lui donne est rouge ; un mutant qui survit (exit 0) ou que seul un autre
    cas tue sort en 1 : c'est un trou du banc, pas un détail.
    """
    noms = [m[0] for m in MUTANTS]
    if set(TUEURS) != set(noms):
        print("TUEURS ne nomme pas exactement les mutants (%d noms, %d mutants) : %s"
              % (len(TUEURS), len(noms), sorted(set(noms) ^ set(TUEURS))))
        return 1
    avec_cas = set(re.findall(r"^    def (test_\w+)\(self\):",
                              open(SELF, encoding="utf-8").read(), re.M))
    inconnus = sorted(set(TUEURS.values()) - avec_cas)
    if inconnus:
        print("TUEURS nomme %d cas absents de cette suite : %s" % (len(inconnus), inconnus))
        return 1
    ok, detail = temoin()
    if not ok:
        print("TEMOIN ROUGE (copie non mutee, hors depot) : %s -- aucun mutant n'est joue" % detail)
        return 1
    print("TEMOIN : la copie non mutee est verte hors depot (%s)" % detail)
    survivants = []
    for name, old, new in MUTANTS:
        tueur = TUEURS[name]
        tmp = tempfile.mkdtemp(prefix="mut2572-")
        try:
            tool = os.path.join(tmp, os.path.basename(TOOL))
            test = os.path.join(tmp, os.path.basename(SELF))
            shutil.copy(TOOL, tool)
            shutil.copy(SELF, test)
            shutil.copy(ARCHIVE, os.path.join(tmp, os.path.basename(ARCHIVE)))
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
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", test], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", cwd=tmp)
            fails = rouges(r.stderr or "")
            if r.returncode == 0:
                print("%s : SURVIVANT (exit 0)" % name)
                survivants.append(name)
            elif tueur in fails:
                autres = [c for c in fails if c != tueur]
                print("%s : TUE par %s (exit %s ; %d cas rouge(s))"
                      % (name, tueur, r.returncode, len(fails)))
                if autres:
                    print("  autres rouges : %s" % ", ".join(autres[:4]))
            else:
                print("%s : NON TUE PAR LE CAS NOMME %s (exit %s ; rouges lus : %s)"
                      % (name, tueur, r.returncode, ", ".join(fails) or "aucun"))
                survivants.append(name)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print()
    if survivants:
        print("MUTANTS SURVIVANTS : %d / %d -> %s" % (len(survivants), len(MUTANTS), survivants))
        return 1
    print("BATTERIE : %d mutants joues, %d tues — chacun par le cas nomme"
          % (len(MUTANTS), len(MUTANTS)))
    return 0


if __name__ == "__main__":
    if "--mutants" in sys.argv[1:]:
        sys.exit(mutants())
    unittest.main(verbosity=2)
