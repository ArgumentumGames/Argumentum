#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sondes SEO P23-94 (#2586) — lecture seule : `meta description` + `hreflang`.

Re-mesure du reste de #457 (case N12 descriptions, case N20 alternates). Le bilan de
clôture du 01/12 (RAPPORTÉ, non re-mesuré) relevait deux écarts : sur les sous-pages
sondées, les langues non françaises reprenaient la `meta description` de leur accueil
(pas de description propre à la page), et le parseur ne trouvait aucun `rel="alternate"`
sur les pages d'articles. Cette sonde re-mesure les deux, route par route et langue par
langue, pour qu'une autre lane, sur une autre machine, rejoue la mesure avec le seul
corpus public — aucun état interne (dashboard, base, artefact de build).

    python tools/2586-seo-sondes.py --self-test
    python tools/2586-seo-sondes.py --routes / /Règles /Téléchargements
    python tools/2586-seo-sondes.py --routes /Actus/Detail/... --json out.json

POURQUOI. Un « MESURÉ » qui n'est pas rejouable n'est pas une preuve. Les sondes #131
(`131-p23-54-sondes.py`) mesurent les `hreflang` des routes principales et servent de
contrôle inverse (elles voient les 9 alternates des accueils) ; elles ne relèvent ni la
`meta description`, ni les pages d'articles. Cette sonde complète ce périmètre : pour
chaque route donnée et chaque langue, elle relève la `meta description` (TOUTES les
balises `name="description"`, dans l'ordre du document), le nombre d'alternates de
LANGUE (`hreflang`) et le nombre de `rel="alternate"` tous genres (flux compris).

CE QUE CELA FAIT (et ne fait pas)
    - Interroge le site public, en lecture seule : GET, `Accept-Encoding: identity`,
      aucune écriture, aucun envoi de donnée, aucun secret, aucun cookie.
    - Par route et par langue : code HTTP, URL finale, nombre de redirections SUIVIES
      et la chaîne des sauts, `meta description` (une ou plusieurs), nombre
      d'alternates de LANGUE (`hreflang`), nombre de `rel="alternate"` tous genres.
    - N'écrit rien dans le dépôt : la sortie est sur stdout, ou dans le fichier `--json`.

CONDITION D'EXECUTION. Réseau vers le site public. `--self-test` n'a besoin d'aucun
réseau PUBLIC : il ouvre un serveur de boucle sur `127.0.0.1` (port éphémère, aucun
paquet ne sort de la machine) pour éprouver le suivi de redirection, et éprouve
l'extraction sur du HTML synthétique (description, descriptions multiples, alternates de
langue, flux RSS qui ne compte pas, repli og, et le piège « la chaîne `description`
dans un <script> ne compte pas »), les attributs `data-*` qui ne comptent pas
(`data-name`, `data-content`, `data-hreflang`) et la casse des attributs lue (`NAME`,
`REL`, `HREFLANG`), puis le verdict de la passe. La boucle locale ne passe
par AUCUN proxy : le self-test retire de l'environnement les variables `*_proxy` de la
machine le temps de sa durée (puis les rend) et en pose une qui ne répond pas, pour
prouver que rien n'y passe (mesuré le 13/12 : un `http_proxy` muet rendait `status -1`
sur `127.0.0.1`). Le JSON des passes de boucle est écrit dans le dossier temporaire du
système, puis retiré.

SORTIE. `0` : tout ce qui a été demandé l'a été, et chaque ligne porte une mesure
fiable (2xx, sans caractère de remplacement).
`1` : une route a été refusée (chemin de fichiers) ou une ligne n'a pas de mesure
fiable (transport en échec `status -1`, code HTTP hors 2xx, décodage douteux) : la
passe n'a PAS mesuré, et elle le dit (`RESULT|ERREUR`).
`2` : erreur d'argument (argparse : `--routes` absent, option inconnue).

DEUX FAUTES DE MESURE CORRIGÉES (contre-revue po-2024 du 13/12, tête `00edab22`)
    - `sauts` valait TOUJOURS 0 : `redirect_dict` est un attribut des `Request` que se
      passent les sauts, jamais de la `HTTPResponse` que lisait l'outil. Les sauts sont
      maintenant le nombre de requêtes RÉELLEMENT émises par l'opener, moins la
      première (chaque redirection suivie passe par `open()`) ; une redirection qui
      finit en erreur est comptée, un saut refusé par la détection de boucle non.
    - une page peut porter PLUSIEURS `meta name="description"` (mesuré : les 16 corps
      d'articles en portent deux — la balise générique du thème et celle de l'article).
      L'outil rend la liste des descriptions dans l'ordre du document et signale
      `description_multiple` ; il ne masque pas la concurrence.

DURCISSEMENTS (même contre-revue)
    - Le verdict casse aussi sur un code HORS 2xx et sur un décodage douteux (U+FFFD) :
      il ne regardait que `status == -1`.
    - `9 alternates` se lit « 8 valeurs régionalisées + 1 `x-default` » (colonnes
      `hreflang_xdefault`, `hreflang_regionnees`) : « les 8 langues » pour 9 liens
      était un libellé faux.
    - La console tolère un jeu de caractères restreint (cp1252), et le JSON est écrit
      AVANT l'affichage.
    - `?` et `=` d'une route ne sont plus ré-encodés par `quote`.
    - Le self-test éprouve `get()` (redirection suivie, redirection qui finit en erreur,
      boucle), l'assemblage d'URL, le verdict, et quatre passes ENTIÈRES de `main()` sur
      la boucle (lignes affichées, JSON, compteurs de la ligne `LIGNES`, code de sortie).

LIMITES MESURÉES (contre-revue structurelle du 12/12 — ce que la sonde ne voit pas)
    - Le parseur est une REGEX, pas `html.parser` : un `content` contenant `>` fait
      écarter la balise (aucune description rendue, jamais une valeur tronquée) ; un
      `<meta>` commenté l'emporte sur l'`og:` en service ; `data-name=` et
      `data-content=` ne sont pas lus comme `name`/`content` (le regard arrière les
      écarte) ; un `<meta>` écrit dans un `<script>` est lu. Aucune de ces formes n'a
      été cherchée sur le site.
    - Le décodage est UTF-8 à remplacement fixe : le `charset` de la réponse n'est pas
      respecté ; le nombre de caractères de remplacement (U+FFFD) EST compté par ligne,
      et une ligne qui en porte casse le verdict (mesure douteuse).
    - Aucune pause ni réessai entre requêtes : la passe émet ses 64 requêtes d'affilée.
    - L'User-Agent maquille un navigateur ; ce que le site sert à un autre UA n'est pas
      mesuré.
    - Le suivi de redirection est celui de `urllib` : `url_finale` est l'URL d'arrivée
      (en cas d'erreur HTTP, l'URL qui a répondu) et `sauts` le nombre de redirections
      RÉELLEMENT suivies, avec la chaîne des sauts dans `sauts_urls`.
    - `quote(route, safe="/?=&")` n'encode ni `?` ni `=` : une route déjà encodée en
      pourcentage est ré-encodée.
"""
import argparse
import contextlib
import http.server
import io
import json
import os
import re
import ssl
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
from html import unescape

DEFAULT_BASE = "https://www.argumentum.games"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
CTX = ssl.create_default_context()


class _CompteurDeSauts(urllib.request.BaseHandler):
    """Compte les redirections RÉELLEMENT SUIVIES, sur un `opener` propre à l'appel.

    `redirect_dict` est un attribut des objets `Request` que se passent les sauts
    (`HTTPRedirectHandler.http_error_302`), jamais de la `HTTPResponse` que lisait
    l'outil : `getattr(r, "redirect_dict", {})` rendait donc `{}` à chaque appel, et
    `sauts` valait 0 même quand une redirection avait été suivie (contre-revue po-2024
    du 13/12).

    On ne compte pas dans `redirect_request` non plus : un saut DÉCIDÉ puis refusé par
    la détection de boucle de `urllib` y serait lu comme suivi. On journalise chaque
    requête que l'opener émet réellement — `http_request` / `https_request` sont
    appelés à chaque `open()`, et chaque redirection suivie passe par `open()`. Le
    nombre de sauts est donc « requêtes émises − 1 ».
    """

    handler_order = 100  # avant les processeurs de la bibliothèque (500) : pas d'égalité

    def __init__(self):
        self.emises = []

    def http_request(self, req):
        self.emises.append(req.full_url)
        return req

    https_request = http_request

    @property
    def sauts(self):
        return max(0, len(self.emises) - 1)

    @property
    def chaines(self):
        return self.emises[1:]


def get(url, timeout=45):
    """GET public, lecture seule. Rend un dictionnaire de mesure.

    Clés : `status` (int, -1 si la requête n'a pas abouti), `url_finale` (l'URL
    APRÈS redirection ; en cas d'erreur HTTP, l'URL qui a répondu), `sauts` (le
    nombre de redirections RÉELLEMENT suivies), `sauts_urls` (la chaîne des sauts) et
    `corps` (le texte décodé).
    """
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) sonde-2586",
        "Accept-Encoding": "identity",
    })
    compteur = _CompteurDeSauts()
    opener = urllib.request.build_opener(compteur,
                                         urllib.request.HTTPSHandler(context=CTX))
    try:
        with opener.open(req, timeout=timeout) as r:
            return {"status": r.status, "url_finale": r.geturl(),
                    "sauts": compteur.sauts, "sauts_urls": compteur.chaines,
                    "corps": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "url_finale": e.geturl(),
                "sauts": compteur.sauts, "sauts_urls": compteur.chaines,
                "corps": e.read().decode("utf-8", "replace")}
    except Exception as e:  # pragma: no cover - reseau
        return {"status": -1, "url_finale": url, "sauts": compteur.sauts,
                "sauts_urls": compteur.chaines, "corps": "ERR %s" % e}


def _attribut(tag, nom):
    """La valeur d'un attribut dans une balise, quel que soit l'ordre des attributs.

    Guillemets doubles, simples, ou valeur nue ; la première occurrence gagne.
    `data-name=` et `data-content=` ne sont PAS des attributs `name`/`content` : le
    regard arrière `(?<![\\w-])` les écarte.

    Une valeur nue qui COMMENCE par un guillemet est refusée (`(?![\\"'])`) : quand un
    `>` a coupé la balise au milieu d'un `content="…`, la valeur tronquée (`"a`) ne se
    lit pas comme une description — l'absence reste visible (contre-revue po-2024, R1).
    """
    m = re.search(r"(?<![\w-])%s\s*=\s*(\"[^\"]*\"|'[^']*'|(?![\"'])[^\s>]+)" % re.escape(nom),
                  tag, re.I)
    if not m:
        return None
    v = m.group(1)
    if len(v) >= 2 and v[0] in "\"'" and v[-1] == v[0]:
        v = v[1:-1]
    return v


def meta_descriptions(body):
    """TOUTES les balises `<meta name="description">`, dans l'ordre du document.

    Rend une liste de dictionnaires `{"content": …, "id": …}` — l'`id` quand la
    balise en porte un. Mesuré le 13/12 sur les 16 pages d'article : la première porte
    `id="MetaDescription"` (guillemets doubles, même texte que les sous-pages de la
    langue), la seconde n'en porte pas (guillemets simples, texte propre à l'article).
    Une page peut en porter PLUSIEURS : c'est mesuré et signalé (`description_multiple`),
    jamais masqué — l'outil n'en relevait qu'une (contre-revue po-2024 du 13/12).
    """
    trouvees = []
    for tag in re.findall(r"<meta\b[^>]*>", body, re.I):
        nom = _attribut(tag, "name")
        if nom is None or nom.strip().lower() != "description":
            continue
        contenu = _attribut(tag, "content")
        if contenu is None:
            continue
        trouvees.append({"content": unescape(contenu).strip(),
                         "id": _attribut(tag, "id")})
    return trouvees


def meta_description(body):
    """La description principale : la PREMIÈRE balise `name="description"` du document.

    L'ordre du document tranche (et non le style des guillemets) : sur une page
    d'article, la balise générique du thème vient en tête et la description propre à
    l'article vient ensuite — les DEUX sont relevées par `meta_descriptions`.
    Repli sur `og:description` quand aucune balise `name="description"` n'est là.
    """
    descriptions = meta_descriptions(body)
    if descriptions:
        return descriptions[0]["content"]
    for tag in re.findall(r"<meta\b[^>]*>", body, re.I):
        prop = _attribut(tag, "property")
        if prop and prop.strip().lower() == "og:description":
            contenu = _attribut(tag, "content")
            if contenu is not None:
                return unescape(contenu).strip()
    return None


def _link_tags(body):
    """Les balises `<link ...>` du document."""
    return re.findall(r"<link\b[^>]*>", body, re.I)


def _est_alternate(tag):
    """Vrai si la balise porte un VRAI attribut `rel="alternate"`.

    `data-rel="alternate"` et `rel="alternates"` ne sont pas un `rel="alternate"` : le
    trait d'union et le pluriel ne doivent pas passer (mesuré le 12/12).
    """
    return re.search(r"(?<![\w-])rel\s*=\s*[\"']?alternate[\"'\s/>]", tag, re.I) is not None


def _a_hreflang(tag):
    """Vrai si la balise porte un attribut `hreflang`."""
    return re.search(r"(?<![\w-])hreflang\s*=", tag, re.I) is not None


def _valeur_hreflang(tag):
    """La valeur de l'attribut `hreflang` (minuscule), ou None."""
    v = _attribut(tag, "hreflang")
    return v.strip().lower() if v else None


def alternate_count(body):
    """Nombre de `<link ... rel="alternate">` — TOUS genres, flux RSS compris.

    C'est le compte que la re-mesure publiée énonçait (« 9 sur un accueil ») ; il est
    gardé pour rester comparable avec les sondes #131.
    """
    return sum(1 for t in _link_tags(body) if _est_alternate(t))


def hreflang_count(body):
    """Nombre de `<link ... rel="alternate" ... hreflang=...>` : les alternates de LANGUE.

    Le lien doit PORTER `hreflang=` : un `rel="alternate"` qui ne le porte pas (un flux
    `application/rss+xml`, par exemple) n'est pas un alternate de langue — le compter
    ferait monter le total d'un point dès qu'un gabarit ajoute un flux. Mesuré le 13/12
    sur un accueil : 9 `rel="alternate"`, TOUS à `hreflang`, aucun flux.
    """
    return sum(1 for t in _link_tags(body) if _est_alternate(t) and _a_hreflang(t))


def hreflang_xdefault(body):
    """Nombre d'alternates de langue dont la valeur est `x-default`.

    Sur le site mesuré le 13/12 : les 9 alternates d'un accueil sont 8 valeurs
    régionalisées (`ar-SA`, `en-US`, `es-ES`, `fa-IR`, `fr-FR`, `pt-BR`, `ru-RU`,
    `zh-CN`) et 1 `x-default`. Le compte 9 est juste ; le libellé « les 8 langues »
    pour 9 liens ne l'est pas — d'où cette colonne.
    """
    return sum(1 for t in _link_tags(body)
               if _est_alternate(t) and _valeur_hreflang(t) == "x-default")


def hreflang_regionnees(body):
    """Nombre d'alternates de langue AUTRES que `x-default`."""
    return sum(1 for t in _link_tags(body)
               if _est_alternate(t)
               and _valeur_hreflang(t) is not None
               and _valeur_hreflang(t) != "x-default")


def _noms(rows):
    """Les identifiants des lignes citées dans un motif de verdict."""
    return ", ".join("%s%s=%s" % (r.get("lang", "?"), r.get("route", "?"),
                                  r.get("status"))
                     for r in rows[:4])


def verdict(rows):
    """(ok, motif) — le verdict de la passe : une ligne douteuse n'est pas une mesure.

    Une ligne n'est une mesure FIABLE que si son code est 2xx, qu'elle ne porte aucun
    caractère de remplacement (décodage douteux) et que le transport a abouti.
    `status == -1` veut dire « la requête n'a pas abouti » (réseau, TLS, délai). Les
    codes HORS 2xx (404, 500, 302 non suivi) cassent aussi le verdict : sur la tête
    `00edab22`, qui ne regardait que `status == -1`, une route inexistante × 8 langues
    (8 lignes en 404) se terminait par `RESULT|OK` et le code 0 (rejoué le 13/12) —
    une passe qui n'a rien mesuré ressemblait à une mesure réussie.
    """
    sans = [r for r in rows
            if not isinstance(r.get("status"), int) or r.get("status") == -1]
    hors = [r for r in rows
            if isinstance(r.get("status"), int) and r.get("status") != -1
            and not (200 <= r["status"] < 300)]
    douteux = [r for r in rows if r.get("u_fffd")]
    motifs = []
    if sans:
        motifs.append("%d ligne(s) sans mesure (status -1) : %s"
                      % (len(sans), _noms(sans)))
    if hors:
        motifs.append("%d ligne(s) hors 2xx : %s" % (len(hors), _noms(hors)))
    if douteux:
        motifs.append("%d ligne(s) au decodage douteux (U+FFFD) : %s"
                      % (len(douteux), _noms(douteux)))
    return (not motifs), " ; ".join(motifs)


def assert_site_routes(routes):
    """Refuse une route qui est en réalité un chemin de fichiers.

    Sous MSYS/Git Bash, un argument `--routes /` est réécrit en chemin Windows
    (`C:/Program Files/Git/`) par la conversion de chemins, et la mesure silencieusement
    part sur une URL absurde. Une telle « route » n'est pas une route du site : on la
    refuse nommée, au lieu de la mesurer.
    """
    for r in routes:
        if re.match(r"^[A-Za-z]:[\\/]", r):
            raise SystemExit(
                "route %r ressemble a un chemin de fichiers Windows, pas a une route du "
                "site -- sous MSYS/Git Bash, lancer avec MSYS_NO_PATHCONV=1" % r)


def _url(base, lang, route):
    """L'URL demandée : préfixe de langue, route encodée.

    `?` et `=` ne sont pas encodés : une route qui porte une chaîne de requête doit
    partir sur l'URL qu'elle désigne (mesuré le 13/12 : `quote(route, safe="/")`
    réécrivait `?` et `=` et partait sur une autre URL).
    """
    prefix = "" if lang == "fr" else "/" + lang
    return base + prefix + urllib.parse.quote(route, safe="/?=&")


class _HandlerDeBoucle(http.server.BaseHTTPRequestHandler):
    """Les pages du serveur de boucle du self-test."""

    protocol_version = "HTTP/1.0"

    def log_message(self, *args, **kwargs):  # pragma: no cover - silence
        pass

    def _repondre(self, code, corps=b"", entetes=()):
        self.send_response(code)
        for cle, val in entetes:
            self.send_header(cle, val)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        if corps:
            self.wfile.write(corps)

    def do_GET(self):  # pragma: no cover - exercé par le self-test
        chemin = urllib.parse.urlsplit(self.path).path
        for lang in LANGS[1:]:  # préfixe de langue posé par `_url()` hors `fr`
            if chemin.startswith("/%s/" % lang):
                chemin = chemin[len(lang) + 1:]
                break
        if chemin == "/boucle":
            self._repondre(302, b"", [("Location", "/boucle")])
        elif chemin == "/redir":
            self._repondre(302, b"", [("Location", "/ok")])
        elif chemin == "/redir404":
            self._repondre(302, b"", [("Location", "/manque")])
        elif chemin == "/manque":
            self._repondre(404, b"pas ici")
        elif chemin == "/boom":
            self._repondre(500, b"erreur")
        elif chemin == "/octet":
            # un octet invalide en UTF-8 (0xE9, le « é » du latin-1) : décodage douteux
            self._repondre(200, b'<html><head><meta name="description" content="caf\xe9">'
                                 b"</head><body>x</body></html>")
        else:
            corps = ('<html><head>'
                     '<meta id="MetaDescription" name="description" content="generique">'
                     "<meta name='description' content='propre'>"
                     '<link rel="alternate" hreflang="fr-FR" href="/fr/">'
                     '<link rel="alternate" hreflang="x-default" href="/">'
                     '</head><body>x</body></html>').encode("utf-8")
            self._repondre(200, corps, [("Content-Type", "text/html; charset=utf-8")])


class _ServeurDeBoucle(object):
    """Un serveur HTTP local (`127.0.0.1`, port éphémère), pour éprouver `get()`.

    Aucun paquet ne sort de la machine. C'est le seul moyen de voir un `sauts` non nul
    et une redirection qui finit en erreur — sans lui, la colonne `sauts` n'est
    jamais éprouvée.
    """

    def __init__(self):
        self._srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _HandlerDeBoucle)
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._thread.start()
        self.base = "http://127.0.0.1:%d" % self._srv.server_address[1]

    def close(self):
        self._srv.shutdown()
        self._srv.server_close()


def _sortie_tolerant():
    """La sortie standard peut être cp1252 : un caractère hors jeu y lève `UnicodeEncodeError`.

    On remplace alors les caractères non encodables : la console est un RÉSUMÉ, le
    fichier `--json` (UTF-8) fait foi. Le JSON est écrit AVANT l'affichage, pour
    qu'un affichage qui échoue ne fasse pas perdre la mesure (mesuré le 13/12 : sous
    cp1252, l'affichage de la 3ᵉ ligne — `ru` — levait l'exception AVANT l'écriture
    du JSON).
    """
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(errors="replace")
        except Exception:
            pass


def self_test():
    """Hors réseau public : l'extraction voit ce qui est présent et refuse le piège.

    Le serveur de boucle (`127.0.0.1`, port éphémère) éprouve aussi `get()` et
    `main()` de bout en bout ; aucun paquet ne sort de la machine.
    """
    _sortie_tolerant()
    page = ('<html><head>'
            '<meta name="description" content="La page de règle : 42 mots.">'
            '<link rel="alternate" hreflang="fr" href="/fr/">'
            '<link rel="alternate" hreflang="en" href="/en/">'
            '<script>var d = "description";</script>'
            '</head><body>corps</body></html>')
    assert meta_description(page) == "La page de règle : 42 mots.", "description extraite"
    assert hreflang_count(page) == 2, "2 alternates de langue attendus"
    assert alternate_count(page) == 2, "2 rel=alternate attendus"

    # le piège : la chaîne `description` dans un <script>, sans balise <meta>
    trap = "<html><head><script>document.title='description'</script></head><body></body></html>"
    assert meta_description(trap) is None, "description dans un <script> : pas vue"
    assert hreflang_count(trap) == 0, "0 alternate attendu sur le piège"

    # la chaîne `hreflang` hors <link rel=alternate> ne compte pas
    trap2 = "<html><head><script>var h='hreflang';</script></head></html>"
    assert hreflang_count(trap2) == 0, "hreflang hors <link rel=alternate> : pas compté"

    # un FLUX (rel=alternate sans hreflang) n'est pas un alternate de langue
    flux = ('<html><head>'
            '<link rel="alternate" hreflang="fr" href="/fr/">'
            '<link rel="alternate" type="application/rss+xml" href="/rss">'
            '</head></html>')
    assert hreflang_count(flux) == 1, "1 alternate de langue attendu"
    assert alternate_count(flux) == 2, "2 rel=alternate attendus"

    # `data-rel` et `rel="alternates"` ne sont pas un rel=alternate
    faux = ('<html><head><link data-rel="alternate" hreflang="fr" href="/fr/">'
            '<link rel="alternates" hreflang="en" href="/en/"></head></html>')
    assert alternate_count(faux) == 0, "data-rel / alternates : pas comptés"
    assert hreflang_count(faux) == 0, "data-rel / alternates : pas comptés"

    # un attribut `data-*` n'est ni `name`, ni `content`, ni `hreflang` : le regard arrière
    # `(?<![\w-])` de `_attribut` et `_a_hreflang` les écarte (docstrings ; mesures du 23/12 :
    # ces deux gardes survivaient à la batterie de mutants sans témoin)
    assert meta_description('<meta data-name="description" content="x">') is None, \
        "data-name n'est pas name"
    assert meta_description('<meta name="description" data-content="x">') is None, \
        "data-content n'est pas content"
    lien_data = '<link rel="alternate" data-hreflang="fr" href="/fr/">'
    assert hreflang_count(lien_data) == 0, "data-hreflang n'est pas hreflang"
    assert alternate_count(lien_data) == 1, "le lien reste un rel=alternate"

    # les attributs HTML ne sont pas sensibles à la casse : balise, nom, valeur
    assert meta_description('<META NAME="DESCRIPTION" CONTENT="casse">') == "casse", \
        "NAME=DESCRIPTION lu"
    lien_maj = '<LINK REL="Alternate" HREFLANG="fr-FR" href="/fr/">'
    assert alternate_count(lien_maj) == 1, "REL=Alternate compte"
    assert hreflang_count(lien_maj) == 1, "HREFLANG compte"

    # repli og:description quand name=description est absent
    og = '<html><head><meta property="og:description" content="OG desc"></head></html>'
    assert meta_description(og) == "OG desc", "repli og:description"

    # name=description prioritaire sur og:description
    both = ('<meta name="description" content="nomme">'
            '<meta property="og:description" content="og">')
    assert meta_description(both) == "nomme", "name=description prioritaire"

    # guillemets simples
    simple = "<meta name='description' content='desc simple'>"
    assert meta_description(simple) == "desc simple", "guillemets simples"

    # entities HTML résolues dans le content
    ent = '<meta name="description" content="Faux &eacute; dilemme">'
    assert meta_description(ent) == "Faux é dilemme", "entity résolue"

    # name=twitter:description ne doit PAS matcher name=description
    twitter = '<meta name="twitter:description" content="tweet">'
    assert meta_description(twitter) is None, "twitter:description : pas la description"

    # DEUX descriptions sur la même page : les DEUX sont relevées, dans l'ordre
    deux = ('<html><head>'
            '<meta id="MetaDescription" name="description" content="generique">'
            "<meta name='description' content='propre a l article'>"
            '</head></html>')
    liste = meta_descriptions(deux)
    assert len(liste) == 2, "2 descriptions attendues, %r" % (liste,)
    assert liste[0]["content"] == "generique", "ordre du document respecte"
    assert liste[0]["id"] == "MetaDescription", "id de la balise releve"
    assert liste[1]["content"] == "propre a l article", "2e description relevee"
    assert meta_description(deux) == "generique", "la 1re description est la principale"

    # un `>` dans un attribut coupe la balise : elle est ECARTEE (absence visible),
    # jamais rendue comme une valeur tronquee qui se lirait comme une description
    # (contre-revue po-2024, R1 ; les trois formes mesurees par la contre-revue)
    assert meta_descriptions('<meta name="description" content="a > b">') == [], \
        "content coupe par > : aucune description"
    assert meta_descriptions('<meta id="m" name="description" content="a > b">') == [], \
        "content coupe par > avec id : aucune description"
    assert meta_descriptions("<meta name='description' content='a > b'>") == [], \
        "content coupe par > en guillemets simples : aucune description"

    # x-default se compte à part des valeurs régionalisées : 9 liens = 8 + 1
    regionalisees = ("ar-SA", "en-US", "es-ES", "fa-IR", "fr-FR", "pt-BR", "ru-RU",
                     "zh-CN")
    neuf = "".join('<link rel="alternate" hreflang="%s" href="/%s/">' % (v, v.lower())
                   for v in regionalisees)
    neuf += '<link rel="alternate" hreflang="X-DEFAULT" href="/">'
    assert hreflang_count(neuf) == 9, "9 alternates de langue attendus"
    assert hreflang_xdefault(neuf) == 1, "1 x-default attendu"
    assert hreflang_regionnees(neuf) == 8, "8 valeurs regionalisees attendues"
    assert alternate_count(neuf) == 9, "9 rel=alternate attendus"
    assert hreflang_xdefault(page) == 0, "0 x-default attendu sur la page de test"
    assert hreflang_regionnees(page) == 2, "2 valeurs regionalisees attendues"
    assert hreflang_xdefault(deux) == 0

    # l'assemblage d'URL : préfixe de langue, accents encodés, chaîne de requête conservée
    assert _url("https://x", "fr", "/Règles") == "https://x/R%C3%A8gles", "url fr"
    assert _url("https://x", "en", "/Regles") == "https://x/en/Regles", "url en"
    assert _url("https://x", "zh", "/Actus?a=b") == "https://x/zh/Actus?a=b", \
        "chaine de requete conservee"

    # le verdict : une ligne sans mesure n'est pas une mesure
    assert verdict([{"status": 200, "lang": "fr", "route": "/", "u_fffd": 0}])[0] is True
    ok, motif = verdict([{"status": 200, "lang": "fr", "route": "/", "u_fffd": 0},
                          {"status": -1, "lang": "en", "route": "/", "u_fffd": 0}])
    assert ok is False and "sans mesure" in motif, \
        "une ligne status -1 doit casser le verdict"
    ok, motif = verdict([{"status": 404, "lang": "fr", "route": "/", "u_fffd": 0}])
    assert ok is False and "2xx" in motif, \
        "une ligne 404 doit casser le verdict"
    ok, motif = verdict([{"status": 500, "lang": "fr", "route": "/", "u_fffd": 0}])
    assert ok is False, "une ligne 500 doit casser le verdict"
    ok, motif = verdict([{"status": 200, "lang": "fr", "route": "/", "u_fffd": 4}])
    assert ok is False and "U+FFFD" in motif, \
        "un decodage douteux doit casser le verdict"

    # garde MSYS : une route / passe, un chemin Windows est refusé nommée
    assert_site_routes(["/", "/Règles", "/actus/details/x"])
    try:
        assert_site_routes(["C:/Program Files/Git/"])
        raise AssertionError("un chemin Windows doit etre refuse")
    except SystemExit:
        pass

    # Le suivi de redirection, éprouvé sur un serveur de boucle (127.0.0.1) — et hors
    # proxy : `urllib` relit les variables `*_proxy` de l'environnement à chaque
    # `open()`, un proxy de machine (même muet) faisait donc échouer la boucle pour une
    # raison étrangère à ce qu'on éprouve (mesuré le 13/12). On les retire, on pose
    # `no_proxy=127.0.0.1` ET un `http_proxy` qui ne répond pas : la boucle doit passer
    # sans lui. Tout est rendu en sortie de section.
    anciens = {k: os.environ[k] for k in list(os.environ)
               if k.lower().endswith("_proxy")}
    for k in anciens:
        os.environ.pop(k, None)
    os.environ["no_proxy"] = "127.0.0.1"
    os.environ["http_proxy"] = "http://127.0.0.1:9"
    serveur = _ServeurDeBoucle()
    try:
        m = get(serveur.base + "/ok")
        assert m["status"] == 200, "200 attendu : %r" % (m,)
        assert m["sauts"] == 0, "0 saut attendu : %r" % (m,)
        assert m["url_finale"].endswith("/ok"), "url_finale : %r" % (m["url_finale"],)
        assert len(meta_descriptions(m["corps"])) == 2, "2 descriptions attendues"

        m = get(serveur.base + "/redir")
        assert m["sauts"] == 1, "1 saut attendu : %r" % (m,)
        assert m["status"] == 200, "200 attendu apres le saut : %r" % (m,)
        assert m["url_finale"].endswith("/ok"), "url_finale : %r" % (m["url_finale"],)
        assert m["sauts_urls"] and m["sauts_urls"][-1].endswith("/ok"), \
            "chaine des sauts : %r" % (m["sauts_urls"],)

        m = get(serveur.base + "/redir404")
        assert m["sauts"] == 1, "le saut qui finit en erreur compte : %r" % (m,)
        assert m["status"] == 404, "404 attendu : %r" % (m,)
        assert m["url_finale"].endswith("/manque"), \
            "url_finale : %r" % (m["url_finale"],)

        m = get(serveur.base + "/boom")
        assert m["status"] == 500 and m["sauts"] == 0, "500 attendu : %r" % (m,)

        # une BOUCLE de redirection : `urllib` suit `max_repeats` fois puis rend le 302 ;
        # le saut refusé n'est pas un saut suivi
        m = get(serveur.base + "/boucle")
        attendus = urllib.request.HTTPRedirectHandler.max_repeats
        assert m["status"] == 302, "302 attendu sur la boucle : %r" % (m,)
        assert m["sauts"] == attendus, \
            "sauts sur la boucle : %r (attendu %d)" % (m, attendus)
        assert len(m["sauts_urls"]) == m["sauts"], "chaine des sauts : %r" % (m,)
        assert m["url_finale"].endswith("/boucle"), "url_finale : %r" % (m["url_finale"],)

        # quatre passes ENTIÈRES de `main()`, sur la boucle : lignes affichées, JSON,
        # compteurs de la ligne LIGNES et code de sortie. Sans elles, l'assemblage des
        # lignes, le JSON et les compteurs récapitulatifs restaient hors self-test.
        sortie = os.path.join(tempfile.gettempdir(),
                              "2586-seo-sondes-selftest-%d.json" % os.getpid())
        try:
            def passe(route):
                """Joue `main()` sur une route, rend (code, JSON, texte affiché)."""
                tampon = io.StringIO()
                with contextlib.redirect_stdout(tampon):
                    rc = main(["--base", serveur.base, "--routes", route,
                               "--json", sortie])
                with io.open(sortie, encoding="utf-8") as fh:
                    return rc, json.load(fh), tampon.getvalue()

            rc, passe_ok, texte = passe("/ok")
            assert rc == 0, "passe /ok : code 0 attendu, %r" % (rc,)
            assert [m["lang"] for m in passe_ok["mesures"]] == LANGS, "les 8 langues"
            assert passe_ok["verdict"] == "OK", passe_ok
            premiere = passe_ok["mesures"][0]
            assert premiere["route"] == "/ok" and premiere["status"] == 200, premiere
            assert premiere["sauts"] == 0 and premiere["u_fffd"] == 0, premiere
            assert premiere["description"] == "generique", premiere["description"]
            assert len(premiere["descriptions"]) == 2, premiere["descriptions"]
            assert premiere["description_multiple"] is True, "description_multiple"
            assert premiere["hreflang"] == 2 and premiere["hreflang_xdefault"] == 1, premiere
            assert premiere["hreflang_regionnees"] == 1, premiere
            assert "LIGNES|8|descriptions_multiples=8|redirections_suivies=0|hors_2xx=0" \
                in texte, texte[-300:]
            assert "ATTENTION|plusieurs meta description sur 8 ligne(s)" in texte, \
                texte[-300:]
            assert texte.rstrip().endswith("RESULT|OK"), texte[-300:]

            rc, passe_redir, texte = passe("/redir")
            assert rc == 0, "passe /redir : code 0 attendu, %r" % (rc,)
            assert [m["sauts"] for m in passe_redir["mesures"]] == [1] * 8, \
                "1 saut suivi par ligne attendu"
            assert "redirections_suivies=8|hors_2xx=0" in texte, texte[-300:]

            rc, passe_404, texte = passe("/redir404")
            assert rc == 1, "une redirection qui finit en 404 doit casser la passe : %r" % (rc,)
            assert passe_404["verdict"] == "ERREUR" and "hors 2xx" in passe_404["motif"], passe_404
            assert [m["sauts"] for m in passe_404["mesures"]] == [1] * 8, \
                "le saut suivi vers le 404 doit etre compte"
            assert "redirections_suivies=8|hors_2xx=8" in texte, texte[-300:]
            assert "RESULT|ERREUR : 8 ligne(s) hors 2xx" in texte, texte[-300:]

            rc, passe_octet, texte = passe("/octet")
            assert rc == 1, "un decodage douteux doit casser la passe : %r" % (rc,)
            assert passe_octet["verdict"] == "ERREUR" and "U+FFFD" in passe_octet["motif"], \
                passe_octet
            assert passe_octet["mesures"][0]["u_fffd"] == 1, passe_octet["mesures"][0]
            # la page /octet porte UNE description : elle ne doit pas etre dite multiple
            assert len(passe_octet["mesures"][0]["descriptions"]) == 1, \
                passe_octet["mesures"][0]["descriptions"]
            assert passe_octet["mesures"][0]["description_multiple"] is False, \
                "une seule description n'est pas multiple"
        finally:
            if os.path.exists(sortie):
                os.remove(sortie)
    finally:
        serveur.close()
        for k in list(os.environ):
            if k.lower().endswith("_proxy") and k not in anciens:
                os.environ.pop(k, None)
        for k, v in anciens.items():
            os.environ[k] = v
    assert {k for k in os.environ if k.lower().endswith("_proxy")} == set(anciens), \
        "l'environnement de proxy doit etre rendu tel qu'il a ete trouve"

    print("self-test : OK")
    print("self-test : serveur de boucle (127.0.0.1) — 6 cas get() : 200, 302→200, "
          "302→404, 500, boucle 302, page à deux descriptions ; 4 passes main() : "
          "OK, redirection suivie, 302→404, octet invalide ; hors proxy")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sondes SEO P23-94 (#2586) — lecture seule.")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base du site public")
    ap.add_argument("--routes", nargs="+", default=[], help="routes à sonder (relatives)")
    ap.add_argument("--json", dest="json_path", default="", help="fichier de sortie JSON")
    ap.add_argument("--self-test", action="store_true",
                    help="éprouve l'extraction hors réseau public")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.routes:
        ap.error("--routes est requis (ou --self-test)")
    assert_site_routes(args.routes)
    _sortie_tolerant()

    rows = []
    for route in args.routes:
        for lang in LANGS:
            url = _url(args.base, lang, route)
            mesure = get(url)
            body = mesure["corps"]
            descriptions = meta_descriptions(body)
            rows.append({
                "route": route, "lang": lang, "status": mesure["status"],
                "url_finale": mesure["url_finale"], "sauts": mesure["sauts"],
                "sauts_urls": mesure["sauts_urls"],
                "hreflang": hreflang_count(body),
                "hreflang_xdefault": hreflang_xdefault(body),
                "hreflang_regionnees": hreflang_regionnees(body),
                "alternates": alternate_count(body),
                "description": (descriptions[0]["content"] if descriptions
                                 else meta_description(body)),
                "descriptions": descriptions,
                "description_multiple": len(descriptions) > 1,
                "u_fffd": body.count(chr(0xFFFD)),
            })

    ok, motif = verdict(rows)

    # le JSON EST ÉCRIT AVANT l'affichage : un affichage qui échoue (console cp1252)
    # ne doit pas faire perdre la mesure.
    if args.json_path:
        with io.open(args.json_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"verdict": "OK" if ok else "ERREUR", "motif": motif,
                       "mesures": rows}, fh, ensure_ascii=False, indent=1)
        print("écrit : %s" % args.json_path)

    for r in rows:
        desc = r["description"]
        dshow = desc if desc is None else (desc[:60] + ("…" if len(desc) > 60 else ""))
        print("%-3s %-30s %4s  hreflang=%-2d (x-def=%-1d) alt=%-2d desc_n=%-2d "
              "sauts=%-2d  url_finale=%s  desc=%s"
              % (r["lang"], r["route"], r["status"], r["hreflang"],
                 r["hreflang_xdefault"], r["alternates"], len(r["descriptions"]),
                 r["sauts"], r["url_finale"], dshow))

    multiples = [r for r in rows if r["description_multiple"]]
    print("LIGNES|%d|descriptions_multiples=%d|redirections_suivies=%d|hors_2xx=%d"
          % (len(rows), len(multiples), sum(r["sauts"] for r in rows),
             sum(1 for r in rows if r["status"] != -1 and not (200 <= r["status"] < 300))))
    if multiples:
        print("ATTENTION|plusieurs meta description sur %d ligne(s) : %s"
              % (len(multiples),
                 ", ".join("%s%s(%d)" % (r["lang"], r["route"], len(r["descriptions"]))
                           for r in multiples[:8])))
    if not ok:
        print("RESULT|ERREUR : %s" % motif)
        return 1
    print("RESULT|OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
