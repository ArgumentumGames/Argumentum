#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de tools/2438-w289-pose-liste.py (W2-89) : UN MUTANT PAR GARDE.

Lancement (bibliotheque standard seule) :
    python -I tools/test_2438-w289-pose-liste.py [-v]
    python -I tools/test_2438-w289-pose-liste.py --reel-servi <racine servie> --reel-depot <depot git>
        (facultatif : repetage du geste complet sur COPIE des 44 fichiers servis ; sans ces deux
         options le repetage est saute et tout le reste du banc joue)

Ce que le banc prouve :
  1. chaque garde de l'outil (ligne portant « # GARDE <nom> ») a UN test nomme test_<nom>, qui met
     l'outil dans le cas ou elle sert et attend SON refus (code, raison, rien d'ecrit) ;
  2. la meme garde neutralisee (« if False: », tout le reste identique) fait ROUGIR ce test : un
     mutant qui survit accuse le banc, pas la garde ;
  3. aucun refus (die, raise Arret, raise Ecart, ecarts.append) ne vit hors d'une garde nommee,
     sauf la panne de l'instrument git ;
  4. le geste : originaux + manifeste relu + journal reserve AVANT la premiere ecriture, ecriture
     en place, relecture, HTTP = disque, retour par copie ;
  5. les mutations de COMPORTEMENT jouees par ai-01 sur #2704 (une source publiee au milieu d'une
     reponse ; lower() retire) font aussi ROUGIR le test qui les couvre (test_zz_mutants_comportement) ;
  6. W2-111 : le BRUT d'abord (un litteral ecrit dans la liste AVEC son entite n'est que dans le
     corps brut), un seul decodage (une page encodee deux fois reste un ecart), le libelle INCHANGE
     sur la ligne du fichier (journal et sortie), le compte des temoins differes et la reserve sur la
     ligne LOT, et la forme de chaque liste tools/*-lot-*.txt lue hors ligne.

Monde synthetique : depot git (commit « avant », commit « cible », ref origin/master), arbre servi,
dossier hors depot. Les instruments de l'outil (heure, siege, HTTP, droits, ecriture) sont remplaces
par des temoins mesurables ; git, le systeme de fichiers et la liste ne le sont pas.
"""
import contextlib
import gzip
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
import types
import unittest
import urllib.parse
import zlib
from datetime import datetime, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2438-w289-pose-liste.py")
NOM_OUTIL = os.path.basename(OUTIL)
OUTIL_BRUTS = open(OUTIL, "rb").read()
MOTIF_GARDE = re.compile(r"^(?P<indent>[ \t]*)(?:if|elif) (?P<cond>.+?):[ \t]{2,}# GARDE (?P<nom>[a-z0-9-]+)$", re.M)
MOTIF_REFUS = re.compile(r"^\s*(?:die\(|raise Arret\(|raise Ecart\(|ecarts\.append\(|\w+\[\"ecarts\"\]\.append\()")
INSTRUMENT = ("raise Arret(message, code)", 'raise Arret("git %s : %s"')
NOW = datetime(2026, 12, 24, 1, 30, 0, tzinfo=timezone.utc)
WEBCONFIG_O = 321
FEU_VERT = "https://github.com/ArgumentumGames/Argumentum/issues/2438#issuecomment-7972842220"
INJECTABLES = ("maintenant", "hote", "http", "acl", "sddl", "sommeil", "write_in_place", "ecrit_json",
               "imprime_etats", "shutil")


def options():
    """--reel-servi et --reel-depot (repetage sur copie, facultatif) ; retires de sys.argv."""
    args, reel = sys.argv[1:], {}
    for cle in ("--reel-servi", "--reel-depot"):
        if cle in args:
            i = args.index(cle)
            reel[cle] = args[i + 1]
            del args[i:i + 2]
    sys.argv = [sys.argv[0]] + args
    return reel


REEL = options()


def sha(donnees):
    return hashlib.sha256(donnees).hexdigest()


def oid(donnees):
    """Identifiant git d'un blob, calcule ici independamment de l'outil."""
    return hashlib.sha1(b"blob %d\0" % len(donnees) + donnees).hexdigest()


def source():
    with open(OUTIL, encoding="utf-8") as f:
        return f.read()


def compile_source(texte):
    module = types.ModuleType("w289_sous_test")
    module.__file__ = OUTIL
    exec(compile(texte, OUTIL, "exec"), module.__dict__)
    return module


def charge():
    return compile_source(source())


def gardes():
    """{nom : ligne « if … # GARDE nom »} lues dans la source de l'outil."""
    return {m.group("nom"): m.group(0) for m in MOTIF_GARDE.finditer(source())}


def mutant(nom):
    """L'outil avec UNE garde neutralisee (« if False: ») ; tout le reste identique."""
    texte, ligne = source(), gardes()[nom]
    neuve = re.sub(r"^([ \t]*)(?:if|elif) .+?:([ \t]{2,}# GARDE %s)$" % re.escape(nom), r"\1if False:\2", ligne)
    assert neuve != ligne and texte.count(ligne) == 1, nom
    return compile_source(texte.replace(ligne, neuve, 1))


# Mutations de COMPORTEMENT (une branche de l'outil, pas une garde neutralisee) : ce sont celles qu'ai-01
# a jouees sur #2704 et qui ont survécu au banc ; chacune doit rougir le test qui la couvre.
MUTATIONS_COMPORTEMENT = {
    "source-in-corps": ("source in corps retire",
                        "sha(corps) == sha(source) or source in corps",
                        "sha(corps) == sha(source)",
                        "test_non_rendu_source"),
    "lower": ("lower() retire",
              "return chemin.lower().endswith(NON_RENDUS)",
              "return chemin.endswith(NON_RENDUS)",
              "test_liste_temoin_casse"),
    "entites-html": ("rendu decode ignore",
                     "return litteral in texte or litteral in rendu",
                     "return litteral in texte",
                     "test_flux_reperage_entites_html"),
    # --- W2-111 (30/12) : sept mutations de plus, chacune rouge par le test qui la couvre.
    "brut-ignore": ("corps brut ignore",
                    "return litteral in texte or litteral in rendu",
                    "return litteral in rendu",
                    "test_flux_temoin_brut_dabord"),
    "double-decodage": ("double decodage",
                        "return html.unescape(texte)",
                        "return html.unescape(html.unescape(texte))",
                        "test_flux_page_doublement_encodee"),
    "differe-avant-neuf-admis": ("le texte APRES admis avant la pose sur une ligne DIFFERE",
                                  "if avant and present(autre, texte, rendu) and not e.statique:",
                                  "if avant and present(autre, texte, rendu) and not e.statique "
                                  "and not e.differe:",
                                  "test_temoin_avant_neuf"),
    "inchange-sans-libelle": ("le libelle INCHANGE retire",
                              "    if e.statique:\n        return INCHANGE\n",
                              "",
                              "test_flux_journal_libelle_inchange"),
    "lot-sans-compte": ("le compte des temoins differes retire",
                        '"verdict": verdict, "differe": differe, "inchange": inchange',
                        '"verdict": verdict, "inchange": inchange',
                        "test_flux_lot_compte_les_temoins_differes"),
    "lot-verdict-muet": ("le verdict LOT ne dit plus les temoins differes",
                         'verdict = "OK" if not differe else "OK, %d temoin(s) differe(s)" % differe',
                         'verdict = "OK"',
                         "test_flux_lot_compte_les_temoins_differes"),
    "lot-sans-reserve": ("la reserve de la derniere ligne retiree",
                         '    return "".join(" ; " + reserve for reserve in reserves)',
                         '    return ""',
                         "test_flux_lot_compte_les_temoins_differes"),
    "reserves-lot-elif": ("la reserve INCHANGE disparait quand le lot contient aussi un DIFFERE",
                          "    if any(e.statique for e in poses):",
                          "    elif any(e.statique for e in poses):",
                          "test_flux_reserves_du_lot_mixte"),
}


def mutant_comportement(nom):
    """L'outil avec UNE mutation de comportement ; tout le reste identique."""
    _, ancien, neuf, _ = MUTATIONS_COMPORTEMENT[nom]
    texte = source()
    assert texte.count(ancien) == 1, nom
    return compile_source(texte.replace(ancien, neuf, 1))


def COUVERTURE():
    return {nom: "test_" + nom.replace("-", "_") for nom in gardes()}


def _rmtree(chemin):
    for racine, _, fichiers in os.walk(chemin):
        for nom in fichiers:
            try:
                os.chmod(os.path.join(racine, nom), stat.S_IWRITE)
            except OSError:
                pass
    shutil.rmtree(chemin)


class Monde(object):
    """Depot git (avant -> cible -> origin/master), arbre servi, dossier hors depot ; injectables remplaces."""
    ANCIEN = {"a/cartes.html": b"<html>ancien cartes</html>\n",
              "a/donnees.svg": b"<svg>ancien</svg>\n",
              "a/trois.html": b"<html>ancien trois</html>\n",
              "a/web.config": b"<conf ancien />",
              "a/theme.ascx": b'<%@ Control %><a href="/terms" title="Imprint">mentions</a>'}
    CIBLE = {"a/cartes.html": b"<html>cible cartes, plus longue</html>\n",
             "a/donnees.svg": b"<svg>cible, plus longue</svg>\n",
             "a/trois.html": b"<html>cible trois, plus longue</html>\n",
             "a/web.config": b"<conf cible />",
             "a/theme.ascx": b'<%@ Control %><a href="/en/terms" title="Imprint">mentions</a>'}
    SERVIS = [("a/cartes.html", "cartes.html"), ("a/donnees.svg", "sous/donnees.svg")]
    # Litteraux du monde synthetique : ils ne valent que pour sa page. Sur le site reel, l'adresse du
    # lien « apres » du pied de page est ABSOLUE (mesure du 23/12 : le lien de marque, rendu par le
    # meme appel NavigateURL, vaut https://<site>/en/). La forme relative ci-dessous n'y serait jamais
    # lue apres une pose reussie : la liste reelle prend la fin de la balise. Voir la fiche W2-89, §10.
    TEMOIN_AVANT = 'href="/terms" title="Imprint"'
    TEMOIN_APRES = 'href="/en/terms" title="Imprint"'

    def __init__(self, test, m, hote="myia-web2", outil=None, apres=(), vide=False):
        self.test, self.m = test, m
        self.tmp = tempfile.mkdtemp(prefix="w289-")
        self.depot, self.servi, self.hors = [os.path.join(self.tmp, n) for n in ("depot", "servi", "hors")]
        self.hote_nom, self.now, self.numero_bacas = hote, NOW, 0
        self.ecritures, self.sommeils, self.appels_http, self.copies = [], [], [], []
        self.avant_ecriture = self.apres_ecriture = self.ecriture = self.apres_impression = None
        self.reponse, self.acl_fonction = None, None
        self.corrompt_copie = self.manifeste_tronque = self.cree_journal = False
        if vide:
            os.makedirs(self.servi)
            return
        os.makedirs(self.hors)
        os.makedirs(self.depot)
        self.git("init", "-q")
        for cle, valeur in (("core.autocrlf", "false"), ("user.email", "banc@example.invalid"),
                            ("user.name", "banc"), ("commit.gpgsign", "false"), ("gc.auto", "0")):
            self.git("config", cle, valeur)
        self.blob_outil = oid(OUTIL_BRUTS if outil in (None, "absent") else outil)
        for chemin, octets in sorted(self.ANCIEN.items()):
            self.pose_fichier(os.path.join(self.depot, *chemin.split("/")), octets)
        if outil != "absent":
            self.pose_fichier(os.path.join(self.depot, "tools", NOM_OUTIL), OUTIL_BRUTS if outil is None else outil)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "avant")
        self.avant = self.git("rev-parse", "HEAD")
        for chemin, octets in sorted(self.CIBLE.items()):
            self.pose_fichier(os.path.join(self.depot, *chemin.split("/")), octets)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "cible")
        self.commit = self.git("rev-parse", "HEAD")
        for chemin, octets in apres:
            self.pose_fichier(os.path.join(self.depot, *chemin.split("/")), octets)
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "apres")
        self.git("update-ref", "refs/remotes/origin/master", "HEAD")
        for chemin, servi in self.SERVIS:
            self.pose_fichier(os.path.join(self.servi, *servi.split("/")), self.ANCIEN[chemin])
        self.pose_fichier(os.path.join(self.servi, "web.config"), b"x" * WEBCONFIG_O)
        self.liste = os.path.join(self.tmp, "liste.txt")
        self.ecrit_liste(self.lignes())

    # ---- construction
    @staticmethod
    def pose_fichier(chemin, octets):
        dossier = os.path.dirname(chemin)
        if not os.path.isdir(dossier):
            os.makedirs(dossier)
        with open(chemin, "wb") as f:
            f.write(octets)

    def git(self, *args):
        p = subprocess.run(["git", "-C", self.depot] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode:
            raise RuntimeError("git %s : %s" % (args[:2], p.stderr.decode(errors="replace")[:300]))
        return p.stdout.decode("utf-8", errors="replace").strip()

    def lignes(self):
        return ["%s  %s  %s  %s" % (d, sha(self.ANCIEN[d]), sha(self.CIBLE[d]), s) for d, s in self.SERVIS]

    def ecrit_liste(self, lignes, fin=b"\n", bom=b""):
        with open(self.liste, "wb") as f:
            f.write(bom + fin.join(l.encode("utf-8") for l in lignes) + fin)

    def liste_lf(self):
        with open(self.liste, "rb") as f:
            return f.read().replace(b"\r\n", b"\n")

    def bacas(self):
        self.numero_bacas += 1
        return os.path.join(self.hors, "bacas-%d" % self.numero_bacas)

    def autorisation(self, **changements):
        doc = {"lane": "myia-web2", "par": "ai-01", "feu_vert": FEU_VERT, "liste": sha(self.liste_lf()),
               "commit": self.commit, "blob": self.blob_outil,
               "fenetre": {"debut": "2026-12-24T00:00:00Z", "fin": "2026-12-24T05:00:00Z"}}
        doc.update(changements)
        return doc

    def argv_pose(self, autorisation=None, bacas=None, taille=WEBCONFIG_O, commit=None):
        argv = ["pose", "--liste", self.liste, "--depot", self.depot, "--servi", self.servi,
                "--commit", commit or self.commit, "--bacas", bacas or self.bacas(),
                "--webconfig-size", str(taille), "--go", "--lane", "myia-web2"]
        return argv + self._autorisation(autorisation)

    def argv_verifier(self, autorisation=None, commit=None):
        return (["verifier", "--liste", self.liste, "--depot", self.depot, "--commit", commit or self.commit]
                + self._autorisation(autorisation))

    def argv_check(self, autorisation=None, commit=None):
        return (["check", "--liste", self.liste, "--depot", self.depot, "--servi", self.servi,
                 "--commit", commit or self.commit] + self._autorisation(autorisation))

    def argv_temoin(self, attendu="cible"):
        return ["temoin", "--liste", self.liste, "--servi", self.servi, "--attendu", attendu]

    def argv_retour(self, bacas=None):
        return ["retour", "--liste", self.liste, "--servi", self.servi, "--bacas", bacas or self.bacas(),
                "--go", "--lane", "myia-web2"]

    @staticmethod
    def _autorisation(valeur):
        if valeur is None:
            return []
        return ["--autorisation", valeur if isinstance(valeur, str) else json.dumps(valeur)]

    # ---- injectables de l'outil
    def __enter__(self):
        m = self.m
        self.vrai_write, self.vrai_ecrit_json, self.vrai_imprime = m.write_in_place, m.ecrit_json, m.imprime_etats
        m.maintenant = lambda: self.now
        m.hote = lambda: self.hote_nom
        m.http = self.http
        m.acl = lambda chemin: self.acl_fonction(chemin) if self.acl_fonction else "LISIBLE"
        m.sddl = lambda chemin: "SDDL"
        m.sommeil = self.sommeils.append
        m.write_in_place = self.write
        m.ecrit_json = self.ecrit_json
        m.imprime_etats = self.imprime
        m.shutil = types.SimpleNamespace(copy2=self.copie)
        return self

    def __exit__(self, *erreur):
        _rmtree(self.tmp)
        return False

    def depuis_disque(self, rel):
        chemin = os.path.join(self.servi, *rel.split("/"))
        if not os.path.isfile(chemin):
            return 404, {}, b""
        with open(chemin, "rb") as f:
            return 200, {}, f.read()

    def http(self, adresse):
        rel = urllib.parse.unquote(adresse[len(self.m.BASE):])
        self.appels_http.append(rel)
        return self.reponse(rel) if self.reponse else self.depuis_disque(rel)

    def write(self, dest, donnees):
        rang = len(self.ecritures) + 1
        self.ecritures.append((dest, len(donnees)))
        if self.avant_ecriture:
            self.avant_ecriture(rang, dest, donnees)
        self.vrai_write(dest, self.ecriture(dest, donnees) if self.ecriture else donnees)
        if self.apres_ecriture:
            self.apres_ecriture(rang, dest, donnees)

    def copie(self, src, dst):
        self.copies.append(dst)
        if self.corrompt_copie:
            Monde.pose_fichier(dst, b"corrompu")
        else:
            shutil.copy2(src, dst)

    def ecrit_json(self, chemin, objet):
        self.vrai_ecrit_json(chemin, {"fichiers": []} if self.manifeste_tronque else objet)
        if self.cree_journal:
            with open(os.path.join(os.path.dirname(chemin), "journal.jsonl"), "x"):
                pass

    def imprime(self, p):
        self.vrai_imprime(p)
        if self.apres_impression:
            self.apres_impression()

    # ---- measures
    def lance(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                code = self.m.main([str(x) for x in argv])
            except SystemExit as err:
                code = err.code
        return code, buf.getvalue()

    def photo(self):
        etat = {}
        for racine, _, fichiers in os.walk(self.servi):
            for nom in fichiers:
                with open(os.path.join(racine, nom), "rb") as f:
                    etat[os.path.relpath(os.path.join(racine, nom), self.servi)] = f.read()
        return etat

    def sert(self, servi, octets):
        self.pose_fichier(os.path.join(self.servi, *servi.split("/")), octets)

    def lu(self, servi):
        with open(os.path.join(self.servi, *servi.split("/")), "rb") as f:
            return f.read()

    def efface(self, servi):
        os.remove(os.path.join(self.servi, *servi.split("/")))

    @staticmethod
    def journal(bacas):
        chemin = os.path.join(bacas, "journal.jsonl")
        if not os.path.exists(chemin):
            return []
        with open(chemin, encoding="utf-8") as f:
            return [json.loads(ligne) for ligne in f if ligne.strip()]


class MondeNonRendu(Monde):
    """Un fichier non rendu servi : son adresse repond 404 ; la page /en/ repond 200, avec le texte
    avant, puis le texte apres une fois le disque a la cible. `reponse` ne concerne que la page ;
    `reponse_fichier`, que l'adresse du fichier."""
    ANCIEN = dict(Monde.ANCIEN)
    CIBLE = dict(Monde.CIBLE)
    SERVIS = [("a/theme.ascx", "controls/theme-body.ascx")]
    PAGE = "en/"
    reponse_fichier = None

    def lignes(self):
        return ["%s | /%s | %s | %s" % (super(MondeNonRendu, self).lignes()[0],
                                         self.PAGE, self.TEMOIN_AVANT, self.TEMOIN_APRES)]

    def page_en(self, _rel=None):
        source, servi = self.SERVIS[-1]
        texte = self.TEMOIN_APRES if self.lu(servi) == self.CIBLE[source] else self.TEMOIN_AVANT
        return 200, {}, ("<main><a %s>mentions</a></main>" % texte).encode()

    def http(self, adresse):
        rel = urllib.parse.unquote(adresse[len(self.m.BASE):])
        self.appels_http.append(rel)
        if rel == self.PAGE:
            return self.reponse(rel) if self.reponse else self.page_en()
        if rel.lower().endswith(self.m.NON_RENDUS):
            return self.reponse_fichier(rel) if self.reponse_fichier else (404, {}, b"")
        return super(MondeNonRendu, self).http(adresse)


class MondeCsInchange(MondeNonRendu):
    """W2-97 : un source .cs que rien ne rend ; sa page temoin porte un texte qui ne bouge pas.

    La liste porte la declaration INCHANGE : le texte avant et le texte apres sont le meme litteral."""
    ANCIEN = dict(Monde.ANCIEN)
    CIBLE = dict(Monde.CIBLE)
    ANCIEN["a/parts/SendMail.cs"] = b"class SendMail { int Journal = 0; }\n"
    CIBLE["a/parts/SendMail.cs"] = b"class SendMail { int Journal = 1; }\n"
    SERVIS = [("a/parts/SendMail.cs", "api/Parts/SendMail.cs")]
    PAGE = "en/"
    TEXTE = 'href="/terms" title="Imprint"'

    def lignes(self):
        return ["%s | /%s | %s | %s | INCHANGE" % (Monde.lignes(self)[0], self.PAGE, self.TEXTE, self.TEXTE)]

    def page_en(self, _rel=None):
        return 200, {}, ("<main><a %s>mentions</a></main>" % self.TEXTE).encode()


class MondeDiffere(MondeNonRendu):
    """W2-110 : un gabarit .cshtml dont NBrightBuy garde la sortie en cache. Tant que le cache n'est
    pas vide (`cache = True`), la page temoin rend le texte d'AVANT meme une fois le disque a la
    cible ; apres recyclage (`cache = False`), elle rend celui d'APRES.

    La liste porte la declaration DIFFERE, avec un texte avant et un texte apres differents."""
    ANCIEN = {"a/vue/Detail.cshtml": b'<div class="models"><select id="ddlmodelsel"></select></div>\n'}
    CIBLE = {"a/vue/Detail.cshtml": b'<div class="fiche sans liste"></div>\n'}
    SERVIS = [("a/vue/Detail.cshtml", "Portals/1/Themes/Bootstrap4/Default/Detail.cshtml")]
    PAGE = "Acheter-le-jeu/Detail/catid/140/eid/130/"
    TEMOIN_AVANT = 'id="ddlmodelsel"'
    TEMOIN_APRES = 'class="fiche sans liste"'
    cache = True

    def lignes(self):
        return ["%s | /%s | %s | %s | DIFFERE" % (Monde.lignes(self)[-1], self.PAGE,
                                                  self.TEMOIN_AVANT, self.TEMOIN_APRES)]

    def page_en(self, _rel=None):
        chemin, servi = self.SERVIS[-1]
        neuf = self.lu(servi) == self.CIBLE[chemin] and not self.cache
        texte = self.TEMOIN_APRES if neuf else self.TEMOIN_AVANT
        return 200, {}, ("<main><b %s>fiche</b></main>" % texte).encode()


class MondeMixteDiffere(MondeDiffere):
    """Un lot mixte : une feuille rendue (verdict OK) puis un gabarit DIFFERE (verdict TEMOIN DIFFERE)."""
    ANCIEN = dict(MondeDiffere.ANCIEN)
    ANCIEN["a/cartes.html"] = Monde.ANCIEN["a/cartes.html"]
    CIBLE = dict(MondeDiffere.CIBLE)
    CIBLE["a/cartes.html"] = Monde.CIBLE["a/cartes.html"]
    SERVIS = Monde.SERVIS[:1] + MondeDiffere.SERVIS

    def lignes(self):
        rendu = "%s  %s  %s  %s" % ("a/cartes.html", sha(self.ANCIEN["a/cartes.html"]),
                                    sha(self.CIBLE["a/cartes.html"]), "cartes.html")
        return [rendu, super(MondeMixteDiffere, self).lignes()[0]]


class MondeMixteDiffereInchange(MondeDiffere):
    """Un lot qui melange un gabarit DIFFERE et un source .cs INCHANGE (W2-111).

    Les deux pages temoin ne sont pas la meme : celle du gabarit garde le texte d'AVANT (le cache
    la rend), celle du source .cs porte toujours le meme texte. Les deux reserves doivent se lire."""
    ANCIEN = dict(MondeDiffere.ANCIEN)
    ANCIEN["a/parts/SendMail.cs"] = MondeCsInchange.ANCIEN["a/parts/SendMail.cs"]
    CIBLE = dict(MondeDiffere.CIBLE)
    CIBLE["a/parts/SendMail.cs"] = MondeCsInchange.CIBLE["a/parts/SendMail.cs"]
    SERVIS = MondeDiffere.SERVIS + MondeCsInchange.SERVIS
    PAGE_CS = MondeCsInchange.PAGE
    TEXTE_CS = MondeCsInchange.TEXTE

    def lignes(self):
        di, cs = self.SERVIS[0], self.SERVIS[1]
        return ["%s  %s  %s  %s | /%s | %s | %s | DIFFERE" % (
                    di[0], sha(self.ANCIEN[di[0]]), sha(self.CIBLE[di[0]]), di[1],
                    self.PAGE, self.TEMOIN_AVANT, self.TEMOIN_APRES),
                "%s  %s  %s  %s | /%s | %s | %s | INCHANGE" % (
                    cs[0], sha(self.ANCIEN[cs[0]]), sha(self.CIBLE[cs[0]]), cs[1],
                    self.PAGE_CS, self.TEXTE_CS, self.TEXTE_CS)]

    def http(self, adresse):
        rel = urllib.parse.unquote(adresse[len(self.m.BASE):])
        if rel == self.PAGE_CS:
            return 200, {}, ("<main><a %s>mentions</a></main>" % self.TEXTE_CS).encode()
        return super(MondeMixteDiffereInchange, self).http(adresse)


def monde_non_rendu(test, m, extension, nom="theme-body"):
    """Le meme monde, avec une vue .cshtml ou un source .cs a la place du .ascx ; `nom`, le nom du fichier."""
    source = "a/%s.%s" % (nom, extension)

    class MondeUneExtension(MondeNonRendu):
        ANCIEN = {source: Monde.ANCIEN["a/theme.ascx"]}
        CIBLE = {source: Monde.CIBLE["a/theme.ascx"]}
        SERVIS = [(source, "controls/%s.%s" % (nom, extension))]

    return MondeUneExtension(test, m)


class Banc(unittest.TestCase):
    garde_mutant = None
    comportement = None

    def setUp(self):
        if self.garde_mutant:
            self.m = mutant(self.garde_mutant)
        elif self.comportement:
            self.m = mutant_comportement(self.comportement)
        else:
            self.m = charge()

    # ---- temoins
    def arret(self, w, argv, raison, code=2):
        """L'outil refuse POUR CETTE RAISON, et l'arbre servi n'a pas bouge."""
        avant = w.photo()
        ecrites = len(w.ecritures)                 # les ecritures d'une pose de preparation ne sont pas celles du refus
        code_lu, sortie = w.lance(argv)
        self.assertEqual(code_lu, code, sortie)
        self.assertIn(raison, sortie)
        self.assertEqual(w.ecritures[ecrites:], [], sortie)
        self.assertEqual(w.photo(), avant, "arbre servi modifie alors que l'outil a refuse")
        return sortie

    def pose(self, w, **options):
        """Une pose qui reussit ; rend le dossier de sauvegarde."""
        bacas = w.bacas()
        options.setdefault("autorisation", w.autorisation())
        code, sortie = w.lance(w.argv_pose(bacas=bacas, **options))
        self.assertEqual(code, 0, sortie)
        self.assertIn("LOT OK", sortie)
        return bacas

    def pose_avec(self, w, **changements):
        return w.argv_pose(autorisation=w.autorisation(**changements))

    # ================================================================== la liste
    def test_liste_encodage(self):
        with Monde(self, self.m) as w:
            with open(w.liste, "wb") as f:
                f.write(b"a/cartes.html  \xff\xfe  x  cartes.html\n")
            self.arret(w, w.argv_verifier(), "pas de l'UTF-8")

    def test_liste_bom(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(w.lignes(), bom=b"\xef\xbb\xbf")
            self.arret(w, w.argv_verifier(), "BOM")

    def test_liste_forme(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(["a/cartes.html  %s  %s" % (sha(w.ANCIEN["a/cartes.html"]), sha(w.CIBLE["a/cartes.html"]))])
            self.arret(w, w.argv_verifier(), "3 champ(s), 4 attendus")

    def test_liste_sha256(self):
        with Monde(self, self.m) as w:
            champs = w.lignes()[0].split()
            champs[1] = champs[1][:63]
            w.ecrit_liste(["  ".join(champs)])
            self.arret(w, w.argv_verifier(), "sha256 mal forme")

    def test_liste_chemin_depot(self):
        with Monde(self, self.m) as w:
            champs = w.lignes()[0].split()
            champs[0] = "../a/cartes.html"
            w.ecrit_liste(["  ".join(champs)])
            self.arret(w, w.argv_verifier(), "chemin de depot invalide")

    def test_liste_chemin_servi(self):
        with Monde(self, self.m) as w:
            champs = w.lignes()[0].split()
            champs[3] = "/cartes.html"
            w.ecrit_liste(["  ".join(champs)])
            self.arret(w, w.argv_verifier(), "chemin servi invalide")

    def test_liste_chemin_interdit(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(["a/web.config  %s  %s  web.config" % (sha(w.ANCIEN["a/web.config"]),
                                                                sha(w.CIBLE["a/web.config"]))])
            self.arret(w, w.argv_verifier(), "chemin interdit")

    def test_liste_sans_effet(self):
        with Monde(self, self.m) as w:
            champs = w.lignes()[0].split()
            champs[1] = champs[2]
            w.ecrit_liste(["  ".join(champs)])
            self.arret(w, w.argv_verifier(), "ligne sans effet")

    def test_liste_vide(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(["# rien", ""])
            self.arret(w, w.argv_verifier(), "aucune ligne")

    def test_liste_doublon_servi(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste([w.lignes()[0], "a/trois.html  %s  %s  cartes.html" % (
                sha(w.ANCIEN["a/trois.html"]), sha(w.CIBLE["a/trois.html"]))])
            self.arret(w, w.argv_verifier(), "chemin servi en double")

    def test_liste_doublon_depot(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste([w.lignes()[0], "a/cartes.html  %s  %s  autre.html" % (
                sha(w.ANCIEN["a/cartes.html"]), sha(w.CIBLE["a/cartes.html"]))])
            self.arret(w, w.argv_verifier(), "chemin de depot en double")

    def test_liste_absente(self):
        with Monde(self, self.m) as w:
            argv = w.argv_verifier()
            argv[argv.index("--liste") + 1] = os.path.join(w.tmp, "absente.txt")
            self.arret(w, argv, "liste absente")

    # ================================================================== options et siege
    def test_option_depot(self):
        with Monde(self, self.m) as w:
            argv = w.argv_check()
            del argv[argv.index("--depot"):argv.index("--depot") + 2]
            self.arret(w, argv, "option requise : --depot")

    def test_option_servi(self):
        with Monde(self, self.m) as w:
            argv = w.argv_check()
            del argv[argv.index("--servi"):argv.index("--servi") + 2]
            self.arret(w, argv, "option requise : --servi")

    def test_option_autorisation(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_pose(autorisation=None), "option requise : --autorisation")

    def test_servi_racine_absente(self):
        with Monde(self, self.m) as w:
            argv = w.argv_check()
            argv[argv.index("--servi") + 1] = os.path.join(w.tmp, "absent")
            self.arret(w, argv, "arbre servi absent")

    def test_servi_depot_chevauchent(self):
        with Monde(self, self.m) as w:
            argv = w.argv_check()
            argv[argv.index("--servi") + 1] = os.path.join(w.depot, "a")
            self.arret(w, argv, "se chevauchent")

    def test_commit_forme(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_check(commit="abc"), "40 caracteres hexadecimaux")

    # ================================================================== autorisation
    def test_autorisation_illisible(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_pose(autorisation="{pas du json"), "objet JSON attendu")

    def test_autorisation_lane(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, lane="po-2024"), "autorisation.lane")

    def test_autorisation_par(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, par="po-2024"), "autorisation.par")

    def test_autorisation_feu_vert(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, feu_vert="https://example.com/ailleurs"), "autorisation.feu_vert")

    def test_autorisation_liste(self):
        with Monde(self, self.m) as w:
            doc = w.autorisation()                       # epinglee sur la liste d'alors
            w.ecrit_liste(["# une ligne de plus depuis"] + w.lignes())
            self.arret(w, w.argv_pose(autorisation=doc), "autorisation.liste")

    def test_autorisation_commit(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, commit=w.avant), "autorisation.commit")

    def test_autorisation_blob(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, blob="zz"), "autorisation.blob")

    def test_autorisation_fenetre(self):
        with Monde(self, self.m) as w:
            self.arret(w, self.pose_avec(w, fenetre={"debut": "2026-12-24"}), "autorisation.fenetre")

    def test_autorisation(self):
        self.test_autorisation_lane()

    # ================================================================== cibles git et outil
    def test_commit_hors_master(self):
        with Monde(self, self.m) as w:
            etranger = "1" * 40
            self.arret(w, w.argv_pose(commit=etranger, autorisation=w.autorisation(commit=etranger)),
                       "absent de origin/master")

    def test_cible_absente(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(["a/manquant.html  %s  %s  cartes.html" % (sha(w.ANCIEN["a/cartes.html"]),
                                                                    sha(w.CIBLE["a/cartes.html"]))])
            self.arret(w, w.argv_verifier(), "cible absente du commit")

    def test_cible_empreinte(self):
        with Monde(self, self.m) as w:
            champs = w.lignes()[0].split()
            champs[2] = sha(b"autre chose")
            w.ecrit_liste(["  ".join(champs)])
            self.arret(w, w.argv_verifier(), "sha256 different de la liste")

    def test_cible_perimee(self):
        with Monde(self, self.m, apres=[("a/cartes.html", b"<html>encore un autre</html>")]) as w:
            self.arret(w, w.argv_verifier(), "cible perimee")

    def test_outil_absent_master(self):
        with Monde(self, self.m, outil="absent") as w:
            self.arret(w, w.argv_verifier(autorisation=w.autorisation()), "absent de origin/master")

    def test_outil_blob_master(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_verifier(autorisation=w.autorisation(blob="a" * 40)),
                       "blob de l'outil sur origin/master")

    def test_outil_blob_execute(self):
        with Monde(self, self.m, outil=OUTIL_BRUTS + b"\n# variante\n") as w:
            self.arret(w, w.argv_verifier(autorisation=w.autorisation()), "blob de l'outil execute")

    # ================================================================== gardes d'une ecriture
    def test_go_absent(self):
        with Monde(self, self.m) as w:
            argv = self.pose_avec(w)
            argv.remove("--go")
            self.arret(w, argv, "--go absent")

    def test_lane(self):
        with Monde(self, self.m) as w:
            argv = self.pose_avec(w)
            argv[argv.index("--lane") + 1] = "po-2024"
            self.arret(w, argv, "--lane 'po-2024'")

    def test_siege(self):
        with Monde(self, self.m, hote="autre") as w:
            self.arret(w, w.argv_pose(autorisation=w.autorisation()), "siege 'autre'")

    def test_fenetre_utc(self):
        with Monde(self, self.m) as w:
            w.now = datetime(2026, 12, 24, 12, 0, 0, tzinfo=timezone.utc)
            fenetre = {"debut": "2026-12-24T11:00:00Z", "fin": "2026-12-24T13:00:00Z"}
            self.arret(w, self.pose_avec(w, fenetre=fenetre), "hors fenetre 00:00-05:00Z")

    def test_feu_vert_fenetre(self):
        with Monde(self, self.m) as w:
            fenetre = {"debut": "2026-12-25T00:00:00Z", "fin": "2026-12-25T05:00:00Z"}
            self.arret(w, self.pose_avec(w, fenetre=fenetre), "hors fenetre du feu vert")

    def test_ecriture(self):
        self.test_go_absent()

    def test_bacas_absent(self):
        with Monde(self, self.m) as w:
            argv = self.pose_avec(w)
            del argv[argv.index("--bacas"):argv.index("--bacas") + 2]
            self.arret(w, argv, "--bacas absent")

    def test_bacas_dossier(self):
        with Monde(self, self.m) as w:
            fichier = os.path.join(w.hors, "pas-un-dossier")
            with open(fichier, "w"):
                pass
            self.arret(w, w.argv_pose(autorisation=w.autorisation(), bacas=fichier), "n'est pas un dossier")

    def test_bacas_vide(self):
        with Monde(self, self.m) as w:
            bacas = w.bacas()
            Monde.pose_fichier(os.path.join(bacas, "deja.html"), b"<html>deja la</html>")
            self.arret(w, w.argv_pose(autorisation=w.autorisation(), bacas=bacas), "n'est pas vide")

    def test_bacas_depot(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_pose(autorisation=w.autorisation(), bacas=os.path.join(w.depot, "bacas")),
                       "dans un depot git")

    def test_bacas_servi(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_pose(autorisation=w.autorisation(), bacas=os.path.join(w.servi, "bacas")),
                       "sous l'arbre servi")

    def test_webconfig_epingle(self):
        with Monde(self, self.m) as w:
            argv = self.pose_avec(w)
            del argv[argv.index("--webconfig-size"):argv.index("--webconfig-size") + 2]
            self.arret(w, argv, "--webconfig-size <octets> requis")

    def test_webconfig_taille(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_pose(autorisation=w.autorisation(), taille=999), "web.config servi")

    # ================================================================== arbre servi
    def test_servi_absent(self):
        with Monde(self, self.m) as w:
            w.efface("cartes.html")
            self.arret(w, w.argv_check(), "fichier servi absent")

    def test_servi_lien(self):
        with Monde(self, self.m) as w:
            sous_dossier = os.path.normcase(os.path.join(w.servi, "sous"))
            self.m.attributs = lambda chemin: 0x400 if os.path.normcase(chemin) == sous_dossier else 0
            self.arret(w, w.argv_check(), "lien symbolique ou jonction")

    def test_servi_lecture_seule(self):
        with Monde(self, self.m) as w:
            dest = os.path.join(w.servi, "cartes.html")
            os.chmod(dest, stat.S_IREAD)
            try:
                self.arret(w, w.argv_check(), "attribut lecture seule")
            finally:
                os.chmod(dest, stat.S_IWRITE)

    def test_servi_autre(self):
        with Monde(self, self.m) as w:
            w.sert("cartes.html", b"<html>etranger</html>")
            self.arret(w, w.argv_check(), "empreinte du fichier servi differente")

    def test_droits_illisibles(self):
        with Monde(self, self.m) as w:
            w.acl_fonction = lambda chemin: None
            self.arret(w, w.argv_check(), "droits illisibles")

    def test_http_statut(self):
        # sans la garde, le statut passe et l'ecart devient « HTTP != disque » : seul l'ecart nomme discrimine
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (404, {}, b"")
            sortie = self.arret(w, w.argv_check(), "ECART (HTTP 404)")
            self.assertNotIn("HTTP != disque", sortie)

    def test_http_corps(self):
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (200, {}, b"<html>anciens octets en cache</html>")
            self.arret(w, w.argv_check(), "HTTP != disque")

    def test_http_encodage(self):
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (200, {"Content-Encoding": "gzip"}, w.lu(rel))
            self.arret(w, w.argv_check(), "corps HTTP encode gzip")

    def test_lot_ecart(self):
        with Monde(self, self.m) as w:
            w.efface("sous/donnees.svg")
            self.arret(w, w.argv_check(), "lot non posable")

    def test_etat_mixte(self):
        with Monde(self, self.m) as w:
            w.sert("cartes.html", w.CIBLE["a/cartes.html"])
            self.arret(w, w.argv_check(), "etat mixte")

    # ================================================================== pendant la pose
    def test_servi_modifie_avant_sauvegarde(self):
        with Monde(self, self.m) as w:
            w.apres_impression = lambda: w.sert("sous/donnees.svg", b"<svg>modifie entre-temps</svg>")
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation()))
            self.assertEqual(code, 2, sortie)
            self.assertIn("servi modifie pendant la sauvegarde : sous/donnees.svg", sortie)
            self.assertEqual(w.ecritures, [], sortie)
            self.assertEqual(w.lu("cartes.html"), w.ANCIEN["a/cartes.html"])
            # le fichier modifie l'a ete par un tiers : l'outil ne l'a pas ecrit, ni remis
            self.assertEqual(w.lu("sous/donnees.svg"), b"<svg>modifie entre-temps</svg>")

    def test_sauvegarde_relue(self):
        with Monde(self, self.m) as w:
            w.corrompt_copie = True
            self.arret(w, w.argv_pose(autorisation=w.autorisation()), "sauvegarde de cartes.html differente du servi")

    def test_manifeste_relu(self):
        with Monde(self, self.m) as w:
            w.manifeste_tronque = True
            self.arret(w, w.argv_pose(autorisation=w.autorisation()), "manifeste relu different")

    def test_journal_present(self):
        with Monde(self, self.m) as w:
            w.cree_journal = True
            self.arret(w, w.argv_pose(autorisation=w.autorisation()), "journal deja present")

    def test_servi_modifie_avant_ecriture(self):
        with Monde(self, self.m) as w:
            def apres_premiere(rang, dest, donnees):
                if rang == 1:
                    w.sert("sous/donnees.svg", b"<svg>modifie entre-temps</svg>")
            w.apres_ecriture = apres_premiere
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 3, sortie)
            self.assertIn("servi modifie entre le check et l'ecriture", sortie)
            self.assertEqual(w.lu("cartes.html"), w.ANCIEN["a/cartes.html"])           # remis
            self.assertEqual(w.lu("sous/donnees.svg"), b"<svg>modifie entre-temps</svg>")  # jamais ecrit
            self.assertEqual([(l["geste"], l.get("remis")) for l in w.journal(bacas)][-2:-1], [("RETOUR", True)])

    def test_ecriture_en_erreur(self):
        with Monde(self, self.m) as w:
            fautes = [0]

            def ecriture(dest, donnees):
                fautes[0] += 1
                if fautes[0] == 1:
                    raise PermissionError("acces refuse (banc)")
                return donnees
            w.ecriture = ecriture
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 3, sortie)
            self.assertIn("ecriture en erreur (PermissionError", sortie)
            for chemin, servi in w.SERVIS:
                self.assertEqual(w.lu(servi), w.ANCIEN[chemin])

    def test_relecture_apres_ecriture(self):
        with Monde(self, self.m) as w:
            fautes = [0]

            def ecriture(dest, donnees):
                fautes[0] += 1
                return b"autre chose" if fautes[0] == 1 else donnees
            w.ecriture = ecriture
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 3, sortie)
            self.assertIn("disque apres ecriture different de la cible", sortie)
            for chemin, servi in w.SERVIS:
                self.assertEqual(w.lu(servi), w.ANCIEN[chemin])

    def test_droits_changes(self):
        with Monde(self, self.m) as w:
            w.acl_fonction = lambda chemin: "AUTRE" if w.ecritures else "LISIBLE"
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation()))
            self.assertEqual(code, 4, sortie)
            self.assertIn("droits changes", sortie)
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])        # disque = cible, pas remis
            self.assertEqual(w.lu("sous/donnees.svg"), w.ANCIEN["a/donnees.svg"])  # jamais ecrit
            self.assertEqual(len(w.ecritures), 1)

    def test_http_apres_statut(self):
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (404, {}, b"") if w.ecritures else w.depuis_disque(rel)
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 3, sortie)
            self.assertIn("HTTP 404 apres la pose", sortie)
            for chemin, servi in w.SERVIS:
                self.assertEqual(w.lu(servi), w.ANCIEN[chemin])

    def test_http_apres_illisible(self):
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (0, {}, b"") if w.ecritures else w.depuis_disque(rel)
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation()))
            self.assertEqual(code, 4, sortie)
            self.assertIn("HTTP illisible", sortie)
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])
            self.assertEqual(len(w.sommeils), 5)

    def test_http_apres_corps(self):
        with Monde(self, self.m) as w:
            w.reponse = lambda rel: (200, {}, w.ANCIEN["a/cartes.html"]) if w.ecritures else w.depuis_disque(rel)
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation()))
            self.assertEqual(code, 4, sortie)
            self.assertIn("porte encore d'autres octets", sortie)
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])
            self.assertEqual(len(w.sommeils), 5)

    # ================================================================== W2-95 : fichiers non rendus
    def test_liste_temoin_sur_rendu(self):
        with Monde(self, self.m) as w:
            for ligne in (w.lignes()[0] + " | /en/ | ancien | nouveau", w.lignes()[0] + " champ_en_trop"):
                w.ecrit_liste([ligne])
                self.arret(w, w.argv_verifier(), "fichier rendu porte exactement 4 champs")

    def test_liste_temoin_obligatoire(self):
        with MondeNonRendu(self, self.m) as w:
            w.ecrit_liste(super(MondeNonRendu, w).lignes())
            self.arret(w, w.argv_verifier(), "page temoin | texte avant | texte apres obligatoires")

    def test_liste_temoin_forme(self):
        with MondeNonRendu(self, self.m) as w:
            for suffixe in (" | /en/ | seulement avant", " | /en/ | ancien | nouveau | INCHANGE | extra",
                            " | /en/ |  | nouveau"):
                w.ecrit_liste([super(MondeNonRendu, w).lignes()[0] + suffixe])
                self.arret(w, w.argv_verifier(), "separateurs")

    def test_liste_forme_non_rendu(self):
        with MondeNonRendu(self, self.m) as w:
            w.ecrit_liste(["a/theme.ascx | /en/ | ancien | nouveau"])
            self.arret(w, w.argv_verifier(), "1 champ(s) avant le premier |, 4 attendus")

    def test_liste_temoin_page(self):
        with MondeNonRendu(self, self.m) as w:
            for page in ("en/", "//example.invalid/x", "/../x", "/x?q=1", "/x#ancre", "https://x.invalid/"):
                w.ecrit_liste(["%s | %s | ancien | nouveau" % (super(MondeNonRendu, w).lignes()[0].split("|")[0].strip(), page)])
                self.arret(w, w.argv_verifier(), "page temoin : chemin absolu sur le site attendu")

    def test_liste_temoin_textes(self):
        with MondeNonRendu(self, self.m) as w:
            w.ecrit_liste([super(MondeNonRendu, w).lignes()[0].split("|")[0].strip() + " | /en/ | identique | identique"])
            self.arret(w, w.argv_verifier(), "ne discrimine pas")

    def test_liste_temoin_type(self):
        with MondeNonRendu(self, self.m) as w:
            w.ecrit_liste([w.lignes()[0].replace("controls/theme-body.ascx", "controls/theme-body.html")])
            self.arret(w, w.argv_verifier(), "types differents")

    def test_liste_temoin_casse(self):
        """Un fichier non rendu porte son extension en minuscules dans le chemin servi (#2715, P3-1).

        Refuser .CS comme .cs depend de l'hote, et l'outil ne parie pas. Ici l'hote repond 200 et
        le source a l'adresse en majuscules : sans la garde, les trois formes ci-dessous seraient
        acceptees — la premiere comme un fichier RENDU (200 = disque, lot juge posable, source publie)."""
        for extension in ("ASCX", "Ascx", "CSHTML", "cS"):
            with monde_non_rendu(self, self.m, extension) as w:
                servi = "controls/theme-body." + extension
                ligne = Monde.lignes(w)[0]
                self.assertTrue(ligne.endswith("  " + servi), ligne)       # la premise : l'extension est en majuscules
                w.reponse_fichier = lambda rel, servi=servi: (200, {}, w.lu(servi))
                for forme in (ligne, ligne + " | /en/ | ancien | nouveau",
                              ligne + " | /en/ | meme | meme | INCHANGE"):
                    w.ecrit_liste([forme])
                    self.arret(w, w.argv_check(),
                               "l'extension du chemin servi s'ecrit en minuscules (%s)" % servi.rsplit("/", 1)[-1])

    # ---- W2-97 : la declaration INCHANGE (page temoin qui ne change pas), sur un .cs seul
    def test_liste_temoin_declaration(self):
        """Une cinquieme part qui n'est pas INCHANGE n'est pas une declaration."""
        with MondeCsInchange(self, self.m) as w:
            w.ecrit_liste([w.lignes()[0].replace("| INCHANGE", "| AUTRE")])
            self.arret(w, w.argv_verifier(), "declaration inconnue")

    def test_liste_temoin_inchange(self):
        """La declaration INCHANGE est reservee aux .cs : une vue .ascx la refuse."""
        with MondeNonRendu(self, self.m) as w:
            w.ecrit_liste([w.lignes()[0] + " | INCHANGE"])
            self.arret(w, w.argv_verifier(), "n'est acceptee que pour un fichier .cs")

    def test_liste_temoin_inchange_textes(self):
        """Sous INCHANGE, le texte avant et le texte apres sont le meme litteral."""
        with MondeCsInchange(self, self.m) as w:
            w.ecrit_liste(["%s | /en/ | ancien | nouveau | INCHANGE" % Monde.lignes(w)[0]])
            self.arret(w, w.argv_verifier(), "doivent etre identiques")

    # ---- W2-110 : la declaration DIFFERE (sortie en cache chez NBrightBuy), sur un .cshtml seul
    def test_liste_temoin_differe(self):
        """La declaration DIFFERE est reservee aux .cshtml : une vue .ascx ou un source .cs la refuse."""
        for extension in ("ascx", "cs"):
            with monde_non_rendu(self, self.m, extension) as w:
                w.ecrit_liste([w.lignes()[0] + " | DIFFERE"])
                self.arret(w, w.argv_verifier(), "n'est acceptee que pour un fichier .cshtml")

    def test_non_rendu_statut(self):
        with MondeNonRendu(self, self.m) as w:
            w.reponse_fichier = lambda rel: (500, {}, b"fichier expose")
            self.arret(w, w.argv_check(), "HTTP 404 attendu")

    def test_non_rendu_source(self):
        """Une reponse 404 qui porterait un source — l'ancien ou le cible — est un ecart a elle seule.

        Le source peut etre seul dans le corps, ou entoure d'autre chose : les deux formes sont vues
        (mutation « source in corps » retiree, sur #2704 : elle surviviait a ce banc)."""
        with MondeNonRendu(self, self.m) as w:
            for source in (w.ANCIEN["a/theme.ascx"], w.CIBLE["a/theme.ascx"]):
                for corps in (source, b"<html>" + source + b"</html>"):
                    w.reponse_fichier = lambda rel, corps=corps: (404, {}, corps)
                    self.arret(w, w.argv_check(), "source du fichier non rendu publie par HTTP")

    def test_non_rendu_encodage(self):
        """Un corps encode a l'adresse d'un fichier non rendu est un ecart a lui seul (#2715, P3-2).

        Compresse, le source n'y est plus lisible par octets : sans la garde, 404 et source
        introuvable dans le corps liraient « rien publie ». Temoin positif : identity."""
        with MondeNonRendu(self, self.m) as w:
            for encodage, compresse in (("gzip", gzip.compress), ("deflate", zlib.compress)):
                corps = compresse(w.ANCIEN["a/theme.ascx"])
                self.assertNotIn(w.ANCIEN["a/theme.ascx"], corps)          # la premise : le controle par octets est muet
                w.reponse_fichier = lambda rel, encodage=encodage, corps=corps: (404, {"Content-Encoding": encodage}, corps)
                self.arret(w, w.argv_check(), "corps HTTP encode %s" % encodage)
            w.reponse_fichier = lambda rel: (404, {"Content-Encoding": "identity"}, b"")
            self.assertEqual(w.lance(w.argv_check())[0], 0)

    def test_temoin_avant_statut(self):
        with MondeNonRendu(self, self.m) as w:
            w.reponse = lambda rel: (500, {}, b"page en erreur")
            self.arret(w, w.argv_check(), "page temoin HTTP 500 avant la pose")

    def test_temoin_avant_encodage(self):
        with MondeNonRendu(self, self.m) as w:
            for reponse in ((200, {"Content-Encoding": "gzip"}, b"texte compresse"),
                            (200, {}, b"<main>\xff<pas de l'UTF-8</main>")):
                w.reponse = lambda rel, reponse=reponse: reponse
                self.arret(w, w.argv_check(), "page temoin : corps HTTP encode ou charset illisible")

    def test_temoin_avant_texte(self):
        with MondeNonRendu(self, self.m) as w:
            w.reponse = lambda rel: (200, {}, b"<main>page sans lien legal</main>")
            self.arret(w, w.argv_check(), "texte AVANT absent")

    def test_temoin_avant_neuf(self):
        with MondeNonRendu(self, self.m) as w:
            w.reponse = lambda rel: (200, {}, ("<main>%s puis %s</main>" % (
                w.TEMOIN_AVANT, w.TEMOIN_APRES)).encode())
            self.arret(w, w.argv_check(), "texte APRES deja present avant la pose")
        # W2-111 : le meme refus sur une ligne DIFFERE. Le retour anticipe ne concerne que l'APRES de
        # la pose ; avant elle, une page qui porte deja le texte d'apres est refusee comme les autres.
        # C'etait le test qui manquait au banc (relecture d'ai-01 du 27/12 sur #2760, c.8129927656).
        # Deux pages : le texte d'apres seul ; les deux textes (seule la garde temoin-avant-neuf la refuse).
        for page in (lambda w: "<main>%s</main>" % w.TEMOIN_APRES,
                     lambda w: "<main>%s puis %s</main>" % (w.TEMOIN_AVANT, w.TEMOIN_APRES)):
            with MondeDiffere(self, self.m) as w:
                w.reponse = lambda rel, page=page: (200, {}, page(w).encode())
                self.arret(w, w.argv_check(), "texte APRES deja present avant la pose")

    def test_non_rendu_apres_statut(self):
        with MondeNonRendu(self, self.m) as w:
            w.reponse_fichier = lambda rel: (200, {}, b"aucun source") if w.ecritures else (404, {}, b"")
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("HTTP 200 apres la pose", sortie)
            self.assertIn("RETOUR", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_non_rendu_apres_source(self):
        """Le source publie apres la pose est un ecart, seul dans le corps ou entoure d'autre chose.

        Un monde par forme : le compteur d'ecritures du monde conditionne la reponse, et il ne
        repart pas a zero entre deux poses."""
        for entoure in (False, True):
            with MondeNonRendu(self, self.m) as w:
                def reponse(rel, entoure=entoure):
                    if not w.ecritures:
                        return (404, {}, b"")
                    source = w.lu("controls/theme-body.ascx")
                    return (404, {}, b"<html>" + source + b"</html>" if entoure else source)
                w.reponse_fichier = reponse
                bacas = w.bacas()
                code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
                self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
                self.assertIn("publie par HTTP apres la pose", sortie)
                self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_temoin_apres_statut(self):
        with MondeNonRendu(self, self.m) as w:
            original = w.page_en
            def reponse(rel):
                return (500, {}, b"template ne compile pas") if w.ecritures else original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("page temoin HTTP 500 apres la pose", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])
        # W2-111 (P3-3 de la revue de #2760) : la meme page en erreur sur une ligne DIFFERE. Le retour
        # anticipe ne juge que le texte ; le statut reste une garde, et elle ne jouait que sur le
        # chemin strict. Sans elle, la pose reussirait (verdict TEMOIN DIFFERE) sur une page en erreur.
        with MondeDiffere(self, self.m) as w:
            servi = w.SERVIS[0][1]
            original = w.page_en
            def reponse(rel):
                return (500, {}, b"template ne compile pas") if w.ecritures else original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("page temoin HTTP 500 apres la pose", sortie)
            self.assertNotIn("LOT OK", sortie)
            self.assertEqual(w.lu(servi), w.ANCIEN[w.SERVIS[0][0]])

    def test_temoin_apres_encodage(self):
        with MondeNonRendu(self, self.m) as w:
            original = w.page_en
            def reponse(rel):
                if w.ecritures:
                    return 200, {"Content-Encoding": "gzip"}, b"page encodee"
                return original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("corps HTTP encode", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])
        # W2-111 (P3-3) : un corps encode apres la pose sur une ligne DIFFERE. Le corps compresse
        # n'est pas lisible : sans la garde, l'ecart dirait « texte attendu » et non « corps encode ».
        with MondeDiffere(self, self.m) as w:
            servi = w.SERVIS[0][1]
            original = w.page_en
            def reponse(rel):
                if w.ecritures:
                    statut, en_tetes, corps = original(rel)
                    return statut, {"Content-Encoding": "gzip"}, gzip.compress(corps)
                return original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("corps HTTP encode", sortie)
            self.assertNotIn("LOT OK", sortie)
            self.assertEqual(w.lu(servi), w.ANCIEN[w.SERVIS[0][0]])

    def test_temoin_apres_texte(self):
        with MondeNonRendu(self, self.m) as w:
            original = w.page_en
            def reponse(rel):
                if w.ecritures:
                    return 200, {}, b"<main>autre contenu</main>"
                return original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("texte APRES absent", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_temoin_apres_ancien(self):
        with MondeNonRendu(self, self.m) as w:
            original = w.page_en
            def reponse(rel):
                if w.ecritures:
                    return 200, {}, ("<main>%s puis %s</main>" % (w.TEMOIN_APRES, w.TEMOIN_AVANT)).encode()
                return original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("texte AVANT encore present apres la pose", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_temoin_differe_texte(self):
        """DIFFERE : apres la pose, une page a 200 sans le texte d'avant NI celui d'apres est un ecart,
        et le lot est remis par copie comme pour tout gabarit."""
        with MondeDiffere(self, self.m) as w:
            original = w.page_en
            def reponse(rel):
                if w.ecritures:
                    return 200, {}, b"<main><b>autre fiche</b></main>"
                return original(rel)
            w.reponse = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("texte AVANT ou APRES attendu (TEMOIN DIFFERE)", sortie)
            self.assertEqual(w.lu("Portals/1/Themes/Bootstrap4/Default/Detail.cshtml"),
                             w.ANCIEN["a/vue/Detail.cshtml"])

    def test_non_rendu_apres(self):
        """Page en erreur, source publie ou page stale : un seul ecrit, puis retour par copie, exit 3."""
        for reponse in ((500, {}, b"page en erreur"), (0, {}, b""), (200, {}, b"texte ancien")):
            with MondeNonRendu(self, self.m) as w:
                original = w.depuis_disque
                def fautive(rel, original=original, reponse=reponse):
                    if w.ecritures:
                        return reponse
                    if rel == "en/":
                        return 200, {}, ("<main><a %s>mentions</a></main>" % w.TEMOIN_AVANT).encode()
                    return original(rel)
                w.reponse = fautive
                bacas = w.bacas()
                code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
                self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
                self.assertIn("retour par copie", sortie)
                self.assertEqual(w.sommeils, [], sortie)
                self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    # ================================================================== retour
    def test_option_servi_retour(self):
        with Monde(self, self.m) as w:
            argv = w.argv_retour()
            del argv[argv.index("--servi"):argv.index("--servi") + 2]
            self.arret(w, argv, "option requise : --servi")

    def test_retour_go(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            argv = w.argv_retour(bacas=bacas)
            argv.remove("--go")
            self.arret(w, argv, "--go absent : aucun retour")

    def test_retour_lane(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            argv = w.argv_retour(bacas=bacas)
            argv[argv.index("--lane") + 1] = "po-2024"
            self.arret(w, argv, "seule la lane 'myia-web2' remet")

    def test_retour_siege(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)                     # la pose part bien de myia-web2…
            w.hote_nom = "autre"                     # …le retour est tente depuis un autre siege
            self.arret(w, w.argv_retour(bacas=bacas), "siege 'autre'")

    def test_retour(self):
        self.test_retour_go()

    def test_retour_manifeste(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            os.remove(os.path.join(bacas, "manifeste.json"))
            self.arret(w, w.argv_retour(bacas=bacas), "manifeste.json absent ou illisible")

    def test_retour_manifeste_liste(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            chemin = os.path.join(bacas, "manifeste.json")
            with open(chemin, encoding="utf-8") as f:
                manifeste = json.load(f)
            manifeste["fichiers"][0]["cible_sha256"] = sha(b"modifie")
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump(manifeste, f)
            self.arret(w, w.argv_retour(bacas=bacas), "manifeste different de la liste")

    def test_retour_servi(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            w.efface("sous/donnees.svg")
            self.arret(w, w.argv_retour(bacas=bacas), "fichier servi absent")

    def test_retour_servi_etranger(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            w.sert("cartes.html", b"<html>pose par un autre</html>")
            self.arret(w, w.argv_retour(bacas=bacas), "ni l'avant ni la cible posee")

    def test_retour_sauvegarde(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            Monde.pose_fichier(os.path.join(bacas, "cartes.html"), b"corrompu")
            self.arret(w, w.argv_retour(bacas=bacas), "sauvegarde de cartes.html absente ou differente")

    def test_retour_relire(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            w.ecritures.clear()
            fautes = [0]

            def ecriture(dest, donnees):
                fautes[0] += 1
                return b"autre chose" if fautes[0] == 1 else donnees
            w.ecriture = ecriture
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 3, sortie)
            self.assertIn("different du servi ; cible remise et relue", sortie)
            for chemin, servi in w.SERVIS:
                self.assertEqual(w.lu(servi), w.CIBLE[chemin])                       # etat d'avant le geste

    def test_retour_droits(self):
        with Monde(self, self.m) as w:
            bacas = self.pose(w)
            w.ecritures.clear()
            w.acl_fonction = lambda chemin: "AUTRE" if w.ecritures else "LISIBLE"
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 4, sortie)
            self.assertIn("droits changes apres le retour", sortie)
            self.assertEqual(w.lu("sous/donnees.svg"), w.ANCIEN["a/donnees.svg"])  # remis, disque = servi
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])         # jamais ecrit

    # ================================================================== temoin et verifier
    def test_option_servi_temoin(self):
        with Monde(self, self.m) as w:
            argv = w.argv_temoin()
            del argv[argv.index("--servi"):argv.index("--servi") + 2]
            self.arret(w, argv, "option requise : --servi")

    def test_webconfig_temoin(self):
        with Monde(self, self.m) as w:
            argv = w.argv_temoin() + ["--webconfig-size", "999"]
            self.arret(w, argv, "web.config servi")

    def test_option_depot_verifier(self):
        with Monde(self, self.m) as w:
            argv = w.argv_verifier()
            del argv[argv.index("--depot"):argv.index("--depot") + 2]
            self.arret(w, argv, "option requise : --depot")

    def test_commit_forme_verifier(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_verifier(commit="abc"), "40 caracteres hexadecimaux")

    def test_autorisation_verifier(self):
        with Monde(self, self.m) as w:
            self.arret(w, w.argv_verifier(autorisation=w.autorisation(lane="po-2024")), "autorisation.lane")

    # ================================================================== le geste, de bout en bout
    def test_flux_pose_complete(self):
        with Monde(self, self.m) as w:
            vus, bacas = {}, w.bacas()

            def a_la_premiere_ecriture(rang, dest, donnees):
                if rang != 1:
                    return
                for _, servi in w.SERVIS:
                    with open(os.path.join(bacas, *servi.split("/")), "rb") as f:
                        vus[servi] = f.read()
                with open(os.path.join(bacas, "manifeste.json"), encoding="utf-8") as f:
                    vus["manifeste"] = json.load(f)
                vus["journal"] = w.journal(bacas)
            w.avant_ecriture = a_la_premiere_ecriture
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("LOT OK : 2 fichier(s) poses", sortie)
            # ecrit EN PLACE : les deux fichiers servis, rien d'autre
            self.assertEqual(sorted(os.path.relpath(d, w.servi) for d, _ in w.ecritures),
                             ["cartes.html", os.path.join("sous", "donnees.svg")])
            for chemin, servi in w.SERVIS:
                self.assertEqual(w.lu(servi), w.CIBLE[chemin])
                self.assertEqual(vus[servi], w.ANCIEN[chemin])              # originaux la avant la 1re ecriture
            self.assertEqual(vus["manifeste"]["liste_sha256"], sha(w.liste_lf()))
            self.assertEqual([f["chemin_servi"] for f in vus["manifeste"]["fichiers"]], [s for _, s in w.SERVIS])
            self.assertEqual([l["geste"] for l in vus["journal"]], ["RESERVE"])   # journal reserve, rien joue
            journal = w.journal(bacas)
            self.assertEqual([l["geste"] for l in journal], ["RESERVE", "POSE", "POSE", "LOT"])
            self.assertEqual((journal[-1]["verdict"], journal[-1]["poses"]), ("OK", 2))
            # HTTP = disque : une lecture au check, une apres l'ecriture, par fichier
            self.assertEqual(sorted(w.appels_http), ["cartes.html"] * 2 + ["sous/donnees.svg"] * 2)

    def test_flux_pose_deja_posee(self):
        with Monde(self, self.m) as w:
            self.pose(w)
            avant, bacas = w.photo(), w.bacas()
            w.ecritures.clear()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("DEJA POSEE", sortie)
            self.assertEqual((w.ecritures, os.path.exists(bacas)), ([], False))
            self.assertEqual(w.photo(), avant)

    def test_flux_retour_apres_pose(self):
        with Monde(self, self.m) as w:
            avant = w.photo()
            bacas = self.pose(w)
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("RETOUR : 2 remis, 0 deja", sortie)
            self.assertEqual(w.photo(), avant)
            self.assertEqual([l["geste"] for l in w.journal(bacas)],
                             ["RESERVE", "POSE", "POSE", "LOT", "RETOUR", "RETOUR"])
            w.ecritures.clear()
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("RETOUR : 0 remis, 2 deja", sortie)
            self.assertEqual(w.ecritures, [])

    def test_flux_retour_apres_remise_non_verifiee(self):
        """Chaque ecriture est mauvaise : remise non verifiee (exit 5) ; le retour, atteste par le
        journal, reprend et rend l'arbre d'avant."""
        with Monde(self, self.m) as w:
            avant = w.photo()
            w.ecriture = lambda dest, donnees: b"autre chose"
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 5, sortie)
            self.assertIn("REMISE NON VERIFIEE", sortie)
            self.assertEqual(w.lu("cartes.html"), b"autre chose")     # ni l'avant ni la cible
            w.ecriture = None
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertEqual(w.photo(), avant)

    def test_flux_temoin_avant_apres(self):
        with Monde(self, self.m) as w:
            code, _ = w.lance(w.argv_temoin("servi"))
            self.assertEqual(code, 0)
            code, sortie = w.lance(w.argv_temoin("cible"))
            self.assertEqual((code, "TEMOIN (cible) : 0/2" in sortie), (2, True))
            self.pose(w)
            w.ecritures.clear()
            for attendu, code_attendu in (("cible", 0), ("servi", 2)):
                code, sortie = w.lance(w.argv_temoin(attendu))
                self.assertEqual(code, code_attendu, sortie)
            self.assertEqual(w.ecritures, [])                          # le temoin n'ecrit jamais

    def test_flux_non_rendu_pose_temoin_retour(self):
        """W2-91(b) : .ascx toujours 404, /en/ = texte avant, puis apres ; aucune page publique cassee."""
        with MondeNonRendu(self, self.m) as w:
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            bacas = self.pose(w)
            self.assertEqual(len(w.ecritures), 1)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.CIBLE["a/theme.ascx"])
            self.assertEqual(w.appels_http.count("en/"), 4)
            self.assertEqual(w.appels_http.count("controls/theme-body.ascx"), 4)
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            code, sortie = w.lance(w.argv_temoin("servi"))
            self.assertEqual((code, "texte AVANT absent" in sortie), (2, True))
            self.assertEqual(w.lance(w.argv_retour(bacas=bacas))[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_flux_extensions_non_rendues_cshtml_cs(self):
        """Le meme chemin protege les vues .cshtml et les sources .cs de W2-83."""
        for extension in ("cshtml", "cs"):
            with monde_non_rendu(self, self.m, extension) as w:
                servi = w.SERVIS[0][1]
                self.assertEqual(w.lance(w.argv_check())[0], 0)
                self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
                self.pose(w)
                self.assertEqual(w.lu(servi), w.CIBLE[w.SERVIS[0][0]])
                self.assertEqual(sorted(w.appels_http), sorted(["en/"] * 4 + [servi] * 4))
                self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)

    def test_flux_nom_majuscule_extension_minuscule_non_rendu(self):
        """La garde liste-temoin-casse ne porte que sur l'extension : un NOM en majuscules reste un
        fichier non rendu — 404 a son adresse, page temoin a part, pose et retour comme les autres."""
        with monde_non_rendu(self, self.m, "ascx", "Theme-Body") as w:
            servi = w.SERVIS[0][1]
            self.assertEqual(servi, "controls/Theme-Body.ascx")
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            bacas = self.pose(w)
            self.assertEqual(w.lu(servi), w.CIBLE[w.SERVIS[0][0]])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            self.assertEqual(w.lance(w.argv_retour(bacas=bacas))[0], 0)
            self.assertEqual(w.lu(servi), w.ANCIEN[w.SERVIS[0][0]])

    def test_flux_non_rendu_encodage_apres_pose(self):
        """Apres la pose, un corps encode a l'adresse du fichier non rendu remet le lot par copie :
        le source pose pourrait y etre, et le controle par octets ne le voit pas."""
        with MondeNonRendu(self, self.m) as w:
            def reponse(rel):
                if not w.ecritures:
                    return (404, {}, b"")
                return (404, {"Content-Encoding": "gzip"}, gzip.compress(w.lu("controls/theme-body.ascx")))
            w.reponse_fichier = reponse
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("corps HTTP encode gzip", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    def test_flux_temoin_inchange_cs(self):
        """W2-97 : un .cs pose sous une page temoin qui ne bouge pas — 200 et le meme texte avant et apres."""
        with MondeCsInchange(self, self.m) as w:
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            bacas = self.pose(w)
            self.assertEqual(len(w.ecritures), 1)
            self.assertEqual(w.lu("api/Parts/SendMail.cs"), w.CIBLE["a/parts/SendMail.cs"])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 2)      # le disque n'est plus celui d'avant
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertEqual(w.lu("api/Parts/SendMail.cs"), w.ANCIEN["a/parts/SendMail.cs"])

    def test_flux_temoin_inchange_cs_retour(self):
        """Le texte declare INCHANGE disparait, ou la page tombe : le lot est remis par copie."""
        for reponse, raison in (((200, {}, b"<main>page sans le texte</main>"), "texte INCHANGE absent apres la pose"),
                                ((500, {}, b"template ne compile pas"), "page temoin HTTP 500 apres la pose")):
            with MondeCsInchange(self, self.m) as w:
                original = w.page_en
                def fautive(rel, original=original, reponse=reponse):
                    return reponse if w.ecritures else original(rel)
                w.reponse = fautive
                bacas = w.bacas()
                code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
                self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
                self.assertIn(raison, sortie)
                self.assertEqual(w.lu("api/Parts/SendMail.cs"), w.ANCIEN["a/parts/SendMail.cs"])

    # ---- W2-110 : DIFFERE, la page temoin d'un gabarit en sortie cachee
    def test_flux_temoin_differe_cshtml(self):
        """La page temoin d'un .cshtml en sortie cachee porte encore le texte d'avant apres la pose :
        verdict TEMOIN DIFFERE, fichier pose non remis. temoin --attendu cible reste strict et ne
        juge qu'apres le recyclage (page rendue avec le texte d'apres)."""
        with MondeDiffere(self, self.m) as w:
            servi = w.SERVIS[0][1]
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("TEMOIN DIFFERE 1/1", sortie)
            self.assertEqual(w.lu(servi), w.CIBLE[w.SERVIS[0][0]])
            journal = w.journal(bacas)
            self.assertEqual([l["geste"] for l in journal], ["RESERVE", "POSE", "LOT"])
            self.assertEqual((journal[1]["verdict"], journal[1]["ecarts"]), ("TEMOIN DIFFERE", []))
            self.assertEqual((journal[-1]["verdict"], journal[-1]["poses"], journal[-1]["differe"]),
                             ("OK, 1 temoin(s) differe(s)", 1, 1))
            code, sortie = w.lance(w.argv_temoin("cible"))
            self.assertEqual(code, 2, sortie)                 # cache non vide : juge strict, rouge
            w.cache = False                                   # recyclage : la page rend le texte d'apres
            code, sortie = w.lance(w.argv_temoin("cible"))
            self.assertEqual(code, 0, sortie)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 2)
            code, sortie = w.lance(w.argv_retour(bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertEqual(w.lu(servi), w.ANCIEN["a/vue/Detail.cshtml"])

    def test_flux_temoin_differe_page_neuve(self):
        """DIFFERE accepte aussi une page a 200 qui porte deja le texte d'apres (cache expire pendant
        la pose) : verdict TEMOIN DIFFERE, fichier pose non remis."""
        with MondeDiffere(self, self.m) as w:
            w.avant_ecriture = lambda rang, dest, donnees: setattr(w, "cache", False)
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("TEMOIN DIFFERE 1/1", sortie)
            self.assertEqual(w.journal(bacas)[1]["verdict"], "TEMOIN DIFFERE")
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            self.assertEqual(w.lu(w.SERVIS[0][1]), w.CIBLE["a/vue/Detail.cshtml"])

    def test_flux_lot_mixte_rendu_et_differe(self):
        """Le lot de W2-110 : la feuille rendue d'abord (OK), puis le gabarit DIFFERE (TEMOIN DIFFERE)."""
        with MondeMixteDiffere(self, self.m) as w:
            avant = w.photo()
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            self.assertIn("OK 1/2 cartes.html", sortie)
            self.assertIn("TEMOIN DIFFERE 2/2", sortie)
            journal = w.journal(bacas)
            self.assertEqual([l["verdict"] for l in journal if l["geste"] == "POSE"], ["OK", "TEMOIN DIFFERE"])
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])
            self.assertEqual(w.lu("Portals/1/Themes/Bootstrap4/Default/Detail.cshtml"),
                             w.CIBLE["a/vue/Detail.cshtml"])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 2)
            w.cache = False
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            self.assertEqual(w.lance(w.argv_retour(bacas=bacas))[0], 0)
            self.assertEqual(w.photo(), avant)

    # ---- W2-111 (30/12) : la trace dit ce qu'elle n'etablit pas (P2-2 de la revue de #2760)
    def test_flux_lot_compte_les_temoins_differes(self):
        """La ligne LOT compte les temoins differes ; la derniere ligne de la sortie dit la reserve.

        Avant W2-111, la ligne LOT (« OK », N poses) et la derniere ligne de la sortie etaient
        identiques avec ou sans temoin differe : la reserve ne vivait que sur les lignes POSE du
        journal et au milieu de la sortie. Qui lisait la ligne LOT ne pouvait pas savoir qu'un
        temoin n'avait pas ete juge."""
        with MondeMixteDiffere(self, self.m) as w:
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            lot = w.journal(bacas)[-1]
            self.assertEqual(lot["geste"], "LOT")
            self.assertEqual((lot["poses"], lot["differe"], lot["inchange"], lot["verdict"]),
                             (2, 1, 0, "OK, 1 temoin(s) differe(s)"))
            derniere = sortie.splitlines()[-1]
            self.assertTrue(derniere.startswith("LOT OK, 1 temoin(s) differe(s) : 2 fichier(s) poses"), derniere)
            self.assertIn("RESERVE : temoin differe", derniere)
            self.assertIn("temoin --attendu cible", derniere)
            self.assertNotIn("INCHANGE", derniere)
        # Temoin : sans temoin differe, ni compte ni reserve — la ligne reste celle d'avant W2-111.
        with Monde(self, self.m) as w:
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            lot = w.journal(bacas)[-1]
            self.assertEqual((lot["poses"], lot["differe"], lot["inchange"], lot["verdict"]), (2, 0, 0, "OK"))
            derniere = sortie.splitlines()[-1]
            self.assertTrue(derniere.startswith("LOT OK : 2 fichier(s) poses"), derniere)
            self.assertNotIn("RESERVE", derniere)

    def test_flux_journal_libelle_inchange(self):
        """La ligne d'un fichier INCHANGE porte son libelle, au journal et sur la sortie (W2-111).

        Le mot n'apparaissait ni dans la ligne POSE du journal ni sur la ligne de pose : les deux
        lisaient « OK », comme pour un gabarit juge par sa page. Un lecteur ne pouvait pas
        distinguer « juge » de « page temoin inchangee »."""
        with MondeCsInchange(self, self.m) as w:
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            journal = w.journal(bacas)
            self.assertEqual([(l["geste"], l["verdict"]) for l in journal[1:]],
                             [("POSE", "INCHANGE"), ("LOT", "OK")])
            self.assertEqual((journal[-1]["poses"], journal[-1]["differe"], journal[-1]["inchange"]),
                             (1, 0, 1))
            lignes = [l for l in sortie.splitlines() if l.startswith("INCHANGE 1/1 ")]
            self.assertEqual(len(lignes), 1, sortie)
            self.assertIn(w.SERVIS[0][1], lignes[0])
            derniere = sortie.splitlines()[-1]
            self.assertIn("RESERVE : temoin INCHANGE", derniere)
            self.assertNotIn("temoin differe", derniere)

    def test_flux_reserves_du_lot_mixte(self):
        """Un lot qui melange un DIFFERE et un INCHANGE dit LES DEUX reserves (W2-111).

        `reserves_lot` lisait le lot deux fois : « si un temoin differe », puis « si un temoin
        inchange ». Un `elif` a la place du second `if` fait disparaitre la reserve INCHANGE des
        que le lot contient aussi un DIFFERE -- le lecteur n'apprendrait plus que la page INCHANGE
        n'a pas bouge. Aucun test ne jouait un tel lot : le mutant survivait a toute la suite."""
        with MondeMixteDiffereInchange(self, self.m) as w:
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual(code, 0, sortie)
            lot = w.journal(bacas)[-1]
            self.assertEqual(lot["geste"], "LOT")
            self.assertEqual((lot["poses"], lot["differe"], lot["inchange"], lot["verdict"]),
                             (2, 1, 1, "OK, 1 temoin(s) differe(s)"))
            derniere = sortie.splitlines()[-1]
            self.assertIn("RESERVE : temoin differe", derniere)
            self.assertIn("RESERVE : temoin INCHANGE", derniere)

    def test_flux_forme_de_chaque_liste(self):
        """Chaque liste de pose du depot est lue par parse_liste, hors ligne (W2-111, P3-2 de #2760).

        La forme seule (gardes liste-*) : ni les cibles, ni l'arbre servi, ni le reseau. Le
        repetage sur donnees reelles n'en lisait que deux, et seulement avec --reel-servi
        --reel-depot — un lecteur pouvait donc croire les listes illisibles sans jamais les lire."""
        listes = sorted(n for n in os.listdir(ICI) if n.endswith(".txt") and "-lot-" in n)
        self.assertTrue(listes, "aucune liste tools/*-lot-*.txt : l'instrument n'a rien a lire")
        vues = {}
        for nom in listes:
            with self.subTest(liste=nom):
                with open(os.path.join(ICI, nom), "rb") as f:
                    octets = f.read().replace(b"\r\n", b"\n")
                entrees = self.m.parse_liste(octets)          # Arret si une ligne est mal formee
                self.assertTrue(entrees, nom)
                vues[nom] = (len(entrees), sum(1 for e in entrees if e.differe),
                             sum(1 for e in entrees if e.statique))
        # Les neuf listes mesurees au 30/12 (outil de pose et suites P24-197) : toutes lues.
        for nom in ("2438-w289-lot-40.txt", "2438-w289-lot-41.txt", "2438-w289-lot-42.txt",
                    "2472-w289-lot-2.txt", "2472-w289-lot-3.txt", "2642-p24-197-lot-6.txt",
                    "2642-w289-lot-2.txt", "2642-w289-lot-4.txt", "2642-w289-lot-5.txt"):
            self.assertIn(nom, vues)
        self.assertEqual(vues["2472-w289-lot-3.txt"], (4, 2, 1))   # deux DIFFERE, un INCHANGE
        # Controle inverse : l'instrument VOIT une ligne mal formee (il ne passe pas en silence).
        with open(os.path.join(ICI, "2438-w289-lot-41.txt"), "rb") as f:
            octets = f.read().replace(b"\r\n", b"\n")
        lignes = [l for l in octets.split(b"\n") if l.strip() and not l.strip().startswith(b"#")]
        self.assertTrue(lignes)
        cassee = b" ".join(lignes[0].split()[:3])                # il ne reste que trois champs
        with self.assertRaises(self.m.Arret) as vu:
            self.m.parse_liste(octets.replace(lignes[0], cassee, 1))
        self.assertIn("4 attendus", vu.exception.message)

    def test_flux_lot_mixte_rendu_et_non_rendu(self):
        """Un lot peut melanger les deux contrats HTTP : 200 = disque pour le rendu, 404 + page temoin pour l'autre."""
        class MondeMixte(MondeNonRendu):
            SERVIS = Monde.SERVIS[:1] + MondeNonRendu.SERVIS

            def lignes(self):
                rendu, non_rendu = Monde.lignes(self)
                return [rendu, "%s | /%s | %s | %s" % (non_rendu, self.PAGE, self.TEMOIN_AVANT, self.TEMOIN_APRES)]

        with MondeMixte(self, self.m) as w:
            avant = w.photo()
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(w.lance(w.argv_temoin("servi"))[0], 0)
            bacas = self.pose(w)
            self.assertEqual(len(w.ecritures), 2)
            self.assertEqual(w.lu("cartes.html"), w.CIBLE["a/cartes.html"])
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.CIBLE["a/theme.ascx"])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)
            w.ecritures.clear()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=w.bacas()))
            self.assertEqual((code, "DEJA POSEE" in sortie, len(w.ecritures)), (0, True, 0), sortie)
            self.assertEqual(w.lance(w.argv_retour(bacas=bacas))[0], 0)
            self.assertEqual(w.photo(), avant)

    def test_flux_page_temoine_adresse_echappee(self):
        """La page temoin est demandee a l'adresse nommee, segment par segment : un espace devient %20."""
        with MondeNonRendu(self, self.m) as w:
            w.PAGE = "terms and conditions/"
            w.ecrit_liste(w.lignes())
            self.assertEqual(w.lance(w.argv_check())[0], 0)
            self.assertEqual(sorted(set(w.appels_http)), ["controls/theme-body.ascx", "terms and conditions/"])

    def test_flux_reperage_textes_utf8(self):
        """Les textes accentues de la liste sont recherches comme litteraux UTF-8, sans normalisation."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())
            self.pose(w)
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)

    # ---- page temoin : entites HTML (25/12)
    ENTITES = (("é", "&#233;"), ("à", "&#224;"))

    def encode(self, texte):
        """Le texte que la page servie enverrait : les accents encodes en entites HTML."""
        for lettre, entite in self.ENTITES:
            texte = texte.replace(lettre, entite)
        return texte.encode("utf-8")

    def test_flux_reperage_entites_html(self):
        """La page servie encode ses accents en entites : le litteral attendu est lu dans le RENDU DECODE.

        Mesure du 25/12 sur la production (/Acheterlejeu) : « boite » y est servi « bo&#238;te » — 4 fois,
        0 fois en litteral. Un temoin qui ne lit que le corps brut declare la page non conforme ; apres
        une pose, ce meme ecart fait retourner la pose correcte par copie."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())
            original = w.page_en

            def encodee(rel):
                statut, en_tetes, corps = original(rel)
                return statut, en_tetes, self.encode(corps.decode("utf-8"))

            w.reponse = encodee
            self.assertEqual(w.lance(w.argv_check())[0], 0)          # AVANT : litteral accentue, corps encode
            bacas = self.pose(w)                                       # APRES : pas de retour par copie
            self.assertEqual(len(w.ecritures), 1)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.CIBLE["a/theme.ascx"])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)

    def test_flux_reperage_entites_html_ecart_reel(self):
        """Le decode n'efface pas un ecart reel : un litteral absent du rendu decode reste absent."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())
            original = w.page_en

            def encodee(rel):
                statut, en_tetes, corps = original(rel)
                return statut, en_tetes, self.encode(corps.decode("utf-8").replace("anciens", "ancien"))

            w.reponse = encodee
            self.arret(w, w.argv_check(), "texte AVANT absent")

    def test_flux_reperage_entites_html_neuf(self):
        """Le texte APRES, encode, est deja porte par la page AVANT : la pose est refusee."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())
            w.reponse = lambda rel: (200, {}, self.encode("<main>%s</main>" % w.TEMOIN_APRES))
            self.arret(w, w.argv_check(), "texte APRES deja present avant la pose")

    def test_flux_reperage_entites_html_apres_ancien(self):
        """Le texte AVANT, encode, est encore porte apres la pose : la pose est retournee par copie."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())

            def encodee(rel):
                if w.ecritures:
                    corps = "<main>%s puis %s</main>" % (w.TEMOIN_APRES, w.TEMOIN_AVANT)
                else:
                    corps = "<main>%s</main>" % w.TEMOIN_AVANT
                return 200, {}, self.encode(corps)

            w.reponse = encodee
            bacas = w.bacas()
            code, sortie = w.lance(w.argv_pose(autorisation=w.autorisation(), bacas=bacas))
            self.assertEqual((code, len(w.ecritures)), (3, 2), sortie)
            self.assertIn("texte AVANT encore present apres la pose", sortie)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.ANCIEN["a/theme.ascx"])

    # ---- W2-111 (30/12) : le brut d'abord, et un seul decodage — deux mutants qui survivaient au banc de #2728
    def test_flux_temoin_brut_dabord(self):
        """Un litteral ecrit dans la liste AVEC son entite n'est trouve que dans le corps BRUT.

        La production sert « bo&#238;te » (mesure du 25/12) : une liste peut porter le litteral tel
        qu'il y est ecrit. Le rendu decode dit « boîte » et ne le porte pas. Si `present` ne lisait
        que le decode, la page conforme etait declaree en ecart et la pose refusee : le mutant
        « brut ignore » (test_zz_mutants_comportement) doit rougir ici."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="bo&#238;te ancienne"', 'title="bo&#238;te neuve"'
            w.ecrit_liste(w.lignes())
            page = "<main><a %s>mentions</a></main>" % w.TEMOIN_AVANT
            self.assertIn(w.TEMOIN_AVANT, page)                             # la premise : le brut le porte…
            self.assertNotIn(w.TEMOIN_AVANT, self.m.texte_decode(page))     # …pas le rendu decode
            self.assertEqual(w.lance(w.argv_check())[0], 0)                 # AVANT : lu dans le brut
            bacas = self.pose(w)                                            # APRES : lu dans le brut
            self.assertEqual(len(w.ecritures), 1)
            self.assertEqual(w.lu("controls/theme-body.ascx"), w.CIBLE["a/theme.ascx"])
            self.assertEqual(w.lance(w.argv_temoin("cible"))[0], 0)

    def test_flux_page_doublement_encodee(self):
        """Une page encodee DEUX fois reste un ecart.

        Source « title="Cr&amp;#233;dits anciens" » : le navigateur l'affiche « Cr&#233;dits » en toutes
        lettres, la page est fausse. Un decodage la lit « Cr&#233;dits anciens », qui n'est pas le
        litteral de la liste ; un second la ferait passer pour conforme. Le mutant « double
        decodage » (test_zz_mutants_comportement) doit rougir ici."""
        with MondeNonRendu(self, self.m) as w:
            w.TEMOIN_AVANT, w.TEMOIN_APRES = 'title="Crédits anciens"', 'title="Crédits à jour"'
            w.ecrit_liste(w.lignes())
            page = "<main><a %s>mentions</a></main>" % w.TEMOIN_AVANT.replace("é", "&amp;#233;")
            self.assertNotIn(w.TEMOIN_AVANT, page)                          # la premise : le brut ne le porte pas…
            self.assertNotIn(w.TEMOIN_AVANT, self.m.texte_decode(page))     # …ni un seul decodage
            w.reponse = lambda rel: (200, {}, page.encode("utf-8"))
            self.arret(w, w.argv_check(), "texte AVANT absent")

    def test_flux_reperage_entete_charset_http(self):
        import email.message
        with MondeNonRendu(self, self.m) as w:
            entetes = email.message.Message()
            entetes["Content-Type"] = "text/html; charset=utf-8"
            w.reponse = lambda rel: (200, entetes, ("<main>%s</main>" % w.TEMOIN_AVANT).encode())
            self.assertEqual(w.lance(w.argv_check())[0], 0)

    def test_flux_reperage_charset_inconnu(self):
        import email.message
        with MondeNonRendu(self, self.m) as w:
            entetes = email.message.Message()
            entetes["Content-Type"] = "text/html; charset=inconnu"
            w.reponse = lambda rel: (200, entetes, b"<main>x</main>")
            code, sortie = w.lance(w.argv_check())
            self.assertEqual((code, "charset illisible" in sortie), (2, True))

    def test_flux_modes_lecture_seule_n_ecrivent_rien(self):
        with Monde(self, self.m) as w:
            avant = w.photo()
            doc = w.autorisation()
            for argv in (w.argv_verifier(), w.argv_verifier(autorisation=doc), w.argv_check(),
                         w.argv_check(autorisation=doc), w.argv_temoin("servi")):
                code, sortie = w.lance(argv)
                self.assertEqual(code, 0, sortie)
            self.assertEqual((w.ecritures, os.listdir(w.hors)), ([], []))
            self.assertEqual(w.photo(), avant)

    def test_flux_liste_crlf_meme_empreinte_que_lf(self):
        """core.autocrlf=true livre des CRLF : l'epingle, celle du blob (LF), reste la bonne."""
        with Monde(self, self.m) as w:
            doc = w.autorisation()                    # epinglee sur les octets LF
            w.ecrit_liste(w.lignes(), fin=b"\r\n")    # la copie de travail passe en CRLF
            with open(w.liste, "rb") as f:
                bruts = f.read()
            self.assertNotEqual(sha(bruts), doc["liste"])
            self.assertEqual(sha(w.liste_lf()), doc["liste"])
            self.pose(w, autorisation=doc)

    def test_flux_autorisation_par_fichier(self):
        with Monde(self, self.m) as w:
            fichier = os.path.join(w.hors, "feu-vert.json")
            with open(fichier, "w", encoding="utf-8-sig") as f:
                json.dump(w.autorisation(), f)
            self.pose(w, autorisation="@" + fichier)

    def test_flux_commentaires_et_lignes_vides(self):
        with Monde(self, self.m) as w:
            w.ecrit_liste(["# un commentaire", ""] + w.lignes() + ["", "   # un autre"])
            self.pose(w)

    def test_flux_chemins_refuses(self):
        """La garde des chemins interdits, condition par condition."""
        with Monde(self, self.m) as w:
            for servi in ("a/x.dll", "bin/y.html", "App_Code/z.html", "App_GlobalResources/z.resx",
                          "App_Browsers/b.browser", "App_WebReferences/w.disco", "Global.asax", "outils.exe",
                          "a/outils.config"):
                w.ecrit_liste(["a/cartes.html  %s  %s  %s" % (sha(w.ANCIEN["a/cartes.html"]),
                                                             sha(w.CIBLE["a/cartes.html"]), servi)])
                self.arret(w, w.argv_verifier(), "chemin interdit")
            for servi in ("a//b.html", "a/./b.html", "a/../b.html", "a\\b.html", "C:/b.html", "a/b.html:flux",
                          "a/b.html?x", ".", ".."):
                w.ecrit_liste(["a/cartes.html  %s  %s  %s" % (sha(w.ANCIEN["a/cartes.html"]),
                                                             sha(w.CIBLE["a/cartes.html"]), servi)])
                self.arret(w, w.argv_verifier(), "chemin servi invalide")

    def test_flux_pose_lecture_seule_sans_go(self):
        """Sans --go ni autorisation, `check` dit POSABLE et n'ecrit rien ; la pose refuse."""
        with Monde(self, self.m) as w:
            code, sortie = w.lance(w.argv_check())
            self.assertEqual(code, 0, sortie)
            self.assertIn("LOT : POSABLE 2/2", sortie)
            self.assertEqual(w.ecritures, [])

    def test_flux_lien_reel(self):
        with Monde(self, self.m) as w:
            ailleurs = os.path.join(w.tmp, "ailleurs.html")
            Monde.pose_fichier(ailleurs, w.ANCIEN["a/cartes.html"])
            dest = os.path.join(w.servi, "cartes.html")
            os.remove(dest)
            try:
                os.symlink(ailleurs, dest)
            except (OSError, NotImplementedError) as err:
                self.skipTest("lien symbolique non creable sur ce siege : %s" % err)
            self.arret(w, w.argv_check(), "lien symbolique ou jonction")

    def test_flux_droits_reels(self):
        if os.name != "nt":
            self.skipTest("icacls et SDDL : Windows")
        dossier = tempfile.mkdtemp(prefix="w289-droits-")
        try:
            fichier = os.path.join(dossier, "f.html")
            Monde.pose_fichier(fichier, b"x")
            lecteurs = {"icacls": self.m.acl, "sddl": self.m.sddl}
            lus = {nom: fn(fichier) for nom, fn in lecteurs.items()}
            self.assertTrue(lus["icacls"] and "f.html" not in lus["icacls"], lus)
            self.assertTrue(lus["sddl"].startswith("O:"), lus)
            self.assertTrue(self.m.droits_lisibles(lus))
            self.assertFalse(self.m.droits_lisibles({"icacls": None, "sddl": None}))
            self.assertNotEqual({"icacls": None, "sddl": "O:1"}, {"icacls": "x", "sddl": "O:1"})
        finally:
            _rmtree(dossier)

    # ================================================================== completude et mutants
    def test_zz_chaque_refus_est_une_garde_nommee_et_couverte(self):
        lignes = source().split("\n")
        sans_garde = []
        for i, ligne in enumerate(lignes):
            if not MOTIF_REFUS.match(ligne) or any(x in ligne for x in INSTRUMENT):
                continue
            j = i - 1
            while j >= 0 and (not lignes[j].strip() or len(lignes[j]) - len(lignes[j].lstrip())
                              >= len(ligne) - len(ligne.lstrip())):
                j -= 1
            if j < 0 or not MOTIF_GARDE.match(lignes[j]):
                sans_garde.append(ligne.strip())
        self.assertEqual(sans_garde, [], "refus hors d'une garde nommee")
        presentes = gardes()
        for nom in presentes:
            self.assertTrue(hasattr(Banc, COUVERTURE()[nom]), "garde sans test : " + nom)
        for nom in sorted(COUVERTURE().values()):
            self.assertTrue(nom[5:].replace("_", "-") in presentes, "test d'une garde inexistante : " + nom)
        for attr in dir(Banc):
            if attr.startswith("test_") and not attr.startswith(("test_flux_", "test_zz_")):
                self.assertIn(attr, COUVERTURE().values(), "test sans garde : " + attr)

    def test_zz_mutants_comportement(self):
        """Les mutations de comportement d'ai-01 (#2704) doivent rougir le test qui les couvre."""
        survivants = []
        for nom, (libelle, _, _, test) in sorted(MUTATIONS_COMPORTEMENT.items()):
            cas = Banc(test)
            cas.comportement = nom
            resultat = unittest.TestResult()
            cas.run(resultat)
            if resultat.wasSuccessful():
                survivants.append(libelle)
        self.assertEqual(survivants, [], "MUTANTS DE COMPORTEMENT SURVIVANTS : %s" % survivants)

    def test_zz_mutants(self):
        survivants = []
        for nom in sorted(gardes()):
            cas = Banc(COUVERTURE()[nom])
            cas.garde_mutant = nom
            resultat = unittest.TestResult()
            cas.run(resultat)
            if resultat.wasSuccessful():
                survivants.append(nom)
        self.assertEqual(
            survivants, [],
            "MUTANTS SURVIVANTS — un survivant accuse le banc : le test qui couvre la garde ne voit "
            "pas son absence : %s" % survivants)

    def test_zz_repetage_donnees_reelles(self):
        servi_reel, depot_reel = REEL.get("--reel-servi"), REEL.get("--reel-depot")
        if not servi_reel or not depot_reel:
            self.skipTest("repetage sur copie : donner --reel-servi et --reel-depot")
        for liste, nb in (("2438-w289-lot-40.txt", 40), ("2642-w289-lot-4.txt", 4)):
            with Monde(self, self.m, vide=True) as w:
                with open(os.path.join(ICI, liste), encoding="utf-8") as f:
                    lignes = [l.split() for l in f.read().split("\n") if l.strip() and not l.startswith("#")]
                self.assertEqual(len(lignes), nb)
                for _, servi_sha, _, servi in lignes:
                    with open(os.path.join(servi_reel, *servi.split("/")), "rb") as f:
                        octets = f.read()
                    self.assertEqual(sha(octets), servi_sha, servi)      # le servi reel est celui de la liste
                    w.sert(servi, octets)
                w.pose_fichier(os.path.join(w.servi, "web.config"), b"x" * 76373)
                avant = w.photo()
                # depot de repetage : les objets du depot reel, sans checkout ; l'outil et la liste ajoutes
                # par plomberie git au-dessus de master (ce que la fusion de la PR produira)
                subprocess.run(["git", "clone", "--quiet", "--no-checkout", "--shared", depot_reel, w.depot],
                               check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                tete = w.git("rev-parse", "origin/master")
                for cle, valeur in (("user.email", "banc@example.invalid"), ("user.name", "banc"),
                                    ("commit.gpgsign", "false")):
                    w.git("config", cle, valeur)
                w.git("read-tree", tete)
                for chemin, cible in ((OUTIL, "tools/" + NOM_OUTIL), (os.path.join(ICI, liste), "tools/" + liste)):
                    blob = w.git("hash-object", "-w", "--no-filters", chemin)
                    w.git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, cible))
                arbre = w.git("write-tree")
                w.git("update-ref", "refs/remotes/origin/master",
                      w.git("commit-tree", arbre, "-p", tete, "-m", "repetage W2-89"))
                w.liste, w.commit, w.blob_outil = os.path.join(ICI, liste), tete, oid(OUTIL_BRUTS)
                doc = w.autorisation()
                code, sortie = w.lance(w.argv_temoin("servi"))
                self.assertEqual(code, 0, sortie[-600:])
                code, sortie = w.lance(w.argv_check(autorisation=doc))
                self.assertEqual(code, 0, sortie[-900:])
                self.assertIn("LOT : POSABLE %d/%d" % (nb, nb), sortie)
                bacas = w.bacas()
                code, sortie = w.lance(w.argv_pose(autorisation=doc, bacas=bacas, taille=76373))
                self.assertEqual(code, 0, sortie[-1500:])
                for _, _, cible_sha, servi in lignes:
                    self.assertEqual(sha(w.lu(servi)), cible_sha, servi)
                self.assertEqual(len(w.ecritures), nb)
                code, sortie = w.lance(w.argv_temoin("cible"))
                self.assertEqual(code, 0, sortie[-600:])
                code, sortie = w.lance(w.argv_retour(bacas=bacas))
                self.assertEqual(code, 0, sortie[-600:])
                self.assertEqual(w.photo(), avant)                     # retour : octet pour octet l'etat d'avant


if __name__ == "__main__":
    unittest.main()
