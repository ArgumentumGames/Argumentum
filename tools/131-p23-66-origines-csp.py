#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inventaire des origines reellement chargees en production (#131, grain P23-66).

    python tools/131-p23-66-origines-csp.py --self-test
    python tools/131-p23-66-origines-csp.py --json .tmp/p23-66-origins.json

POURQUOI. Le palier 2 de W2-31 (une `Content-Security-Policy-Report-Only` sur le site
servi) attend une valeur. On ne peut pas la deviner : les origines reellement
chargees ne sont pas celles que le HTML annonce. Tag Manager (`gtag/js`, `gtm.js`)
n'est injecte qu'a l'execution, les pages statiques (`/fallacies_<lang>.html`,
`/Virtues_<lang>.html`) portent leurs propres scripts en ligne, et un formulaire
Sibforms charge un cadre depuis `d426a943.sibforms.com`. Un inventaire fait au
`GET` HTTP ne voit rien de cela : il faut un vrai navigateur.

CE QUE CELA FAIT (et ne fait pas)
    - Interroge le site public, en LECTURE SEULE : un vrai navigateur (Chromium de
      Playwright) charge chaque URL du perimetre et l'ECOUTE. Aucune ecriture, aucun
      envoi de donnee, aucun cookie pose, aucun secret, aucune base.
    - Pour chaque URL, enregistre les REQUETES reellement emises (url, type de
      ressource) et l'etat de la page (scripts en ligne, styles en ligne, URI `data:`),
      puis classe chaque origine par type :
        script | cadre | style | image | police | connexion
      (`document` = la page elle-meme ; `autre` = ce qui ne tombe dans aucune case).
    - Agrege les origines sur tout le perimetre et en derive une valeur
      `Content-Security-Policy-Report-Only` proposee, directive par directive.
    - N'ecrit rien dans le depot : stdout, ou le fichier `--json`.

PERIMETRE (celui du grain P23-66)
    - 8 langues x 9 routes : les 5 du bilan P23-54, plus `/Sophismes` et
      `/Vertus` (ouvertes aux visiteurs le 2027-01-01, grain W2-121), plus les
      deux fiches de detail `/Sophismes/pk/813` et `/Vertus/pk/1` (choisies par
      la coordination le 2027-01-02, grain W2-127) ;
    - un article d'Actus par langue ;
    - `/fallacies_<lang>.html` et `/Virtues_<lang>.html` (les fichiers STATIQUES sont
      a la racine du site, sans prefixe de langue — `/en/fallacies_en.html` est un 404
      mesure) ;
    - la page de connexion, par langue.

CE QUE CELA NE FAIT PAS
    - Aucune authentification : l'ADMINISTRATION CONNECTEE n'est pas visitee, donc
      les origines qu'elle charge restent inconnues. La valeur proposee le dit.
    - Aucun appel a l'API Google Analytics : le trafic de mesure (`/g/collect`) est
      observe comme requete, pas declenche.

CONDITION D'EXECUTION
    - `--self-test` : hors reseau, std-lib seul, sur des cas SYNTHETIQUES.
    - Sinon : reseau vers le site public + un navigateur Chromium installe
      (Playwright). `playwright install chromium` si le navigateur manque.

SORTIE
    `0` : tout a ete mesure. `2` : au moins une ligne `ECHEC|...`. `1` : erreur
    d'argument ou dependance absente.
"""
import argparse
import functools
import json
import os
import re
import sys
import urllib.parse

DEFAULT_BASE = "https://www.argumentum.games"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
# Les 5 routes du bilan P23-54 (tools/131-p23-54-sondes.py, ROUTES), plus les deux
# pages ouvertes aux visiteurs le 2027-01-01 (grain W2-121) : `/Sophismes` et
# `/Vertus`, plus les deux fiches de detail choisies par la coordination le
# 2027-01-02 (grain W2-127) : `/Sophismes/pk/813` (elle a son propre dessin) et
# `/Vertus/pk/1`. Le releve de P23-84 lit cette liste : le perimetre n'a qu'UNE source.
ROUTES = ["/", "/Argumentation", "/Règles", "/Téléchargements", "/Amis",
          "/Sophismes", "/Vertus", "/Sophismes/pk/813", "/Vertus/pk/1"]
# Les fichiers statiques sont a la racine du site, SANS prefixe de langue.
# Les quatre gabarits : le principal, qui INLINE son SVG, et son jumeau `_ext`, qui
# charge le meme SVG par un `<object data="...">` — mesure du 2026-12-04 sur
# `/fallacies_fr_ext.html` : 200, un objet reel, `data="Fallacies_fr.content.svg"`.
# Les deux sont servis : une politique qui ne couvre que le principal rapporte le
# jumeau a chaque visite.
STATIC_ROOTS = ["fallacies_%s.html", "Virtues_%s.html",
                "fallacies_%s_ext.html", "Virtues_%s_ext.html"]
LOGIN_ROUTE = "/Login"

# Les types CSP que le grain demande de distinguer.
TYPES = ["script", "cadre", "style", "image", "police", "connexion"]
# Une requete qui n'est pas une de ces six adresses est comptee a part : elle ne doit
# pas disparaitre du rapport (une origine oubliee dans une categorie fausse reste
# une origine oubliee).
TYPE_AUTRE = "autre"
# Les `<object>` : CSP les gouverne par `object-src`, PAS par `frame-src`. Chromium
# les annonce pourtant comme un `document` en sous-cadre, indiscernable d'une
# `<iframe>` cote requete ; l'origine est donc lue dans le DOM (`o.data`, resolu en
# absolu), pas dans le flux de requetes.
TYPE_OBJET = "objet"

# Correspondance type de ressource Playwright -> type CSP.
RESOURCE_TO_TYPE = {
    "script": "script",
    "stylesheet": "style",
    "image": "image",
    "font": "police",
    "iframe": "cadre",
    "xhr": "connexion",
    "fetch": "connexion",
    "websocket": "connexion",
    "eventsource": "connexion",
    "ping": "connexion",
    "beacon": "connexion",
    "document": "document",
    "manifest": "autre",
    "media": "autre",
    "other": "autre",
}


def origin_of(url):
    """`scheme://host[:port]` d'une URL, ou None si l'URL n'a pas d'origine.

    Le PORT est conserve : `https://a.example` et `https://a.example:8443` sont deux
    origines CSP differentes. Une URL sans scheme (relative, `data:`, `blob:`) n'a
    pas d'origine reseau : elle est rendue telle quelle par l'appelant.
    """
    parts = urllib.parse.urlsplit(url)
    if not parts.scheme or not parts.netloc:
        return None
    host = parts.hostname or ""
    if ":" in host and not host.startswith("["):
        host = "[%s]" % host  # IPv6
    port = parts.port
    if port:
        return "%s://%s:%d" % (parts.scheme.lower(), host, port)
    return "%s://%s" % (parts.scheme.lower(), host)


def classify(resource_type):
    """Type de ressource Playwright -> type CSP (script|cadre|style|image|police|connexion).

    Un type inconnu ne tombe pas dans `connexion` par defaut : il va dans `autre`,
    qui est signale dans le rapport. Un `xhr` range a tort en `script` ferait passer
    une origine de connexion pour une origine de script -- et la directive proposee
    serait fausse.
    """
    return RESOURCE_TO_TYPE.get(resource_type, TYPE_AUTRE)


def merge_measurements(measurements):
    """Union des origines par type sur plusieurs mesures.

    Chaque mesure est `{url:..., types: {type: [origines]}, inline: {...}}`. Le resultat
    est `{type: {origine: [urls ou ou la mesure]}}` — l'UNION, pas la derniere mesure :
    une origine chargee par une seule page fait partie de la politique.
    """
    merged = {t: {} for t in TYPES + [TYPE_AUTRE, TYPE_OBJET, "document"]}
    for m in measurements:
        url = m.get("url") or "?"
        for t, origins in (m.get("types") or {}).items():
            bucket = merged.setdefault(t, {})
            for o in origins:
                bucket.setdefault(o, []).append(url)
    return merged


def build_csp(merged, inline=None, base_origins=None, schemes=None):
    """Valeur `Content-Security-Policy-Report-Only` derivee de l'inventaire.

    `merged` : sortie de `merge_measurements`.
    `inline` : compteurs agreges `{scripts_inline, styles_inline, style_attrs,
    data_images}` — sans eux, la valeur serait fausse des l'execution (DNN et 2sxc
    ecrivent des scripts et des styles en ligne).
    `base_origins` : origines du site lui-meme ; l'origine du site est `'self'` dans
    la valeur.
    `schemes` : schemas sans origine (data:, blob:) par type, agreges.

    Regles :
      - `'self'` couvre les origines du site ; les autres sont listees a part.
      - `script-src` porte `'unsafe-inline'` s'il y a des scripts en ligne.
        `'unsafe-eval'` n'est JAMAIS mis : le grain demande une valeur proposee, pas
        une valeur qui accepte tout. Ce qui reste a durcir est dit dans le rapport
        (le rapport est en mode Report-Only : il REPORTE, il ne bloque pas).
      - `style-src` porte `'unsafe-inline'` s'il y a des styles en ligne **ou** des
        attributs `style=` (les deux sont Inline Style, au sens CSP).
      - `img-src` / `font-src` portent `data:` si des URI `data:` sont employees.
      - `connect-src` couvre les origines de connexion mesurees.
      - `frame-src` porte `'self'` puis les origines de cadre mesurees : une
        directive ne doit pas etre PLUS STRICTE que le `default-src 'self'` qu'elle
        remplace, sauf si la mesure a etabli l'absence. Aucune mesure n'etablit
        qu'aucun cadre same-origin n'existe ; `'none'` rapporterait un cadre
        legitime a chaque visite et noierait les vrais rapports.
      - `object-src` : `'self'` + les origines d'`<object>` lues dans le DOM ;
        `'none'` seulement si aucun `<object>` n'a ete mesure (`objet` vide).
    """
    inline = inline or {}
    base = set(base_origins or [])
    schemes = schemes or {}
    out = {}

    def sources(t):
        origins = sorted(set(merged.get(t, {})) - base)
        return ["'self'"] + origins

    def with_schemes(items, t):
        if "data:" in schemes.get(t, []):
            items = items + ["data:"]
        return items

    script = sources("script")
    if inline.get("scripts_inline"):
        script.append("'unsafe-inline'")
    out["script-src"] = script

    style = sources("style")
    if inline.get("styles_inline") or inline.get("style_attrs"):
        style.append("'unsafe-inline'")
    out["style-src"] = style

    out["img-src"] = with_schemes(sources("image"), "image")
    out["font-src"] = with_schemes(sources("police"), "police")
    out["connect-src"] = sources("connexion")
    out["frame-src"] = ["'self'"] + sorted(set(merged.get("cadre", {})) - base)
    # Un `<object>` est gouverne par `object-src`, pas par `frame-src` : Chromium
    # l'annonce comme un document en sous-cadre, indiscernable d'une `<iframe>` cote
    # requete. Le bucket `objet` vient donc du DOM (`o.data`), pas du flux.
    objet = merged.get(TYPE_OBJET) or {}
    out["object-src"] = (["'self'"] + sorted(set(objet) - base)) if objet else ["'none'"]
    out["default-src"] = ["'self'"]
    out["base-uri"] = ["'self'"]

    return "; ".join("%s %s" % (k, " ".join(v)) for k, v in out.items())


def build_urls(base, langs, routes, articles, static_roots, login_route):
    """Perimetre : la liste des URL a visiter, dans un ordre stable et lisible.

    Les routes accentuees sont mises telles quelles : le navigateur les encode
    lui-meme (`/Règles` -> `/R%C3%A8gles`), et c'est le serveur qui les decode — cf.
    P23-56, ou le chemin arrive decode cote serveur.
    """
    urls = []
    for lang in langs:
        prefix = "" if lang == "fr" else "/" + lang
        for route in routes:
            urls.append("%s%s%s" % (base, prefix, route))
        art = (articles or {}).get(lang)
        if art:
            urls.append(art["url"] if isinstance(art, dict) else art)
        for tmpl in static_roots:
            urls.append("%s/%s" % (base, tmpl % lang))
        urls.append("%s%s%s" % (base, prefix, login_route))
    return urls


def list_articles(base, langs):
    """Un article d'Actus par langue, pris dans la liste servie.

    Le lien est lu dans la page `/Actus` de la langue : un slug ecrit a la main
    derive du corpus sans le dire. Si la liste est vide (le cas de `fa`, cf. P23-78 :
    la liste d'articles `fa` est vide en production), l'URL est RECONSTITUEE depuis le
    slug d'une autre langue, et la mesure est marquee `derivee` : ce n'est pas la
    liste qui l'a fournie, et le rapport le dit.
    """
    found = {}
    for lang in langs:
        prefix = "" if lang == "fr" else "/" + lang
        url = "%s%s/Actus" % (base, prefix)
        try:
            import urllib.request
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=45) as r:
                html = r.read().decode("utf-8", "replace")
        except Exception as e:
            print("ECHEC|liste d'articles %s illisible : %s" % (lang, e))
            continue
        hrefs = re.findall(r'href="([^"]+)"', html)
        for h in hrefs:
            if re.search(r"/[Aa]ctus/details/[^/?#]+", h):
                found[lang] = {"url": h, "source": "liste"}
                break
    # Reconstruction pour les langues dont la liste est vide : le slug vient d'une
    # autre langue, l'URL est donc DERIVEE, pas lue.
    reference = None
    for lang in langs:
        if lang in found:
            m = re.search(r"/[Aa]ctus/details/([^/?#]+)", found[lang]["url"])
            if m:
                reference = m.group(1)
                break
    for lang in langs:
        if lang in found or not reference:
            continue
        prefix = "" if lang == "fr" else "/" + lang
        found[lang] = {"url": "%s%s/Actus/details/%s" % (base, prefix, reference),
                       "source": "derivee (liste %s vide, cf. P23-78)" % lang}
        print("AVERTISSEMENT|liste d'articles %s vide : URL d'article RECONSTITUEE "
              "depuis le slug d'une autre langue -- mesure derivee, pas lue" % lang)
    return found


# ---------------------------------------------------------------------------
# Partie navigateur (Playwright) — chargee a la demande, pour que le module
# reste importable sans Playwright (le contrat CI importe le module).
# ---------------------------------------------------------------------------

INLINE_SCRIPT = "() => { const s = document.querySelectorAll('script'); let n = 0; for (const e of s) { if (!e.src) n++; } return n; }"
INLINE_STYLE_BLOCK = "() => document.querySelectorAll('style').length"
STYLE_ATTR = "() => document.querySelectorAll('[style]').length"
DATA_IMAGE = "() => document.querySelectorAll('img[src^=\"data:\"]').length"
# `o.data` est l'URL RESOLUE (absolue) de la ressource de l'objet : c'est elle que
# `object-src` doit autoriser. Lire le flux de requetes ne suffit pas — Chromium y
# annonce l'objet comme un document en sous-cadre, sans dire que c'est un objet.
OBJECTS = "() => Array.from(document.querySelectorAll('object')).map(o => o.data || '')"


def scheme_of(url):
    """Le schema d'une URL, ou None. `data:` et `blob:` n'ont pas d'origine reseau.

    Une police ou une image servie en `data:` n'a pas d'origine : elle est autorisee
    par le mot-cle `data:` de la directive, pas par un nom de domaine. Les confondre
    mettrait `data:` dans la liste des origines — une politique fausse.

    Le schema est rendu avec son deux-points (`data:`), tel qu'il s'ecrit dans une
    directive CSP. `urlsplit` rend `data` sans les deux-points.
    """
    parts = urllib.parse.urlsplit(url)
    if not parts.scheme:
        return None
    return parts.scheme.lower() + ":"


def measure_with_browser(urls, settle_ms=3500, timeout_ms=45000, verbose=True):
    """Mesure les requetes reellement emises par chaque URL, avec un vrai navigateur.

    Rend la liste des mesures : `{url, status, types: {type: [origines]}, inline: {...},
    schemes: {type: [schemes]}, error}`.

    Pourquoi un navigateur et pas un `GET` : Tag Manager injecte ses scripts a
    l'execution, et le cadre Sibforms n'existe qu'apres rendu. Un inventaire fait au
    `GET` HTTP rendrait une liste d'origines FAUSSE, qui servirait de politique.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ECHEC|Playwright absent : `pip install playwright` puis "
              "`playwright install chromium`")
        return None

    measurements = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 sondes-131"),
            locale="fr-FR",
        )
        for url in urls:
            page = context.new_page()
            seen = {}
            schemes = {}
            status = None
            err = None

            def on_request(request):
                t = classify(request.resource_type)
                # Le document d'un CADRE arrive lui aussi en `document` : sans cette
                # distinction, l'origine du cadre Sibforms serait comptee comme une
                # origine du site, `base_origins` l'absorberait, et la politique
                # proposee ne la mentionnerait pas — le cadre serait bloque.
                if t == "document":
                    frame = request.frame
                    # Le cadre principal n'a pas de parent ; un cadre tiers en a un.
                    # Comparer les objets `Frame` ne suffit pas : Playwright renvoie
                    # un nouvel objet Python a chaque appel.
                    if frame is not None and frame.parent_frame is not None:
                        t = "cadre"
                o = origin_of(request.url)
                if o:
                    seen.setdefault(t, set()).add(o)
                else:
                    sch = scheme_of(request.url)
                    if sch:
                        schemes.setdefault(t, set()).add(sch)

            page.on("request", on_request)
            try:
                resp = page.goto(url, wait_until="load", timeout=timeout_ms)
                status = resp.status if resp else None
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:
                    pass
                page.wait_for_timeout(settle_ms)
                inline = {
                    "scripts_inline": page.evaluate(INLINE_SCRIPT),
                    "styles_inline": page.evaluate(INLINE_STYLE_BLOCK),
                    "style_attrs": page.evaluate(STYLE_ATTR),
                    "data_images": page.evaluate(DATA_IMAGE),
                    "objects": page.evaluate(OBJECTS),
                }
            except Exception as e:
                err = str(e)[:200]
                inline = {"scripts_inline": 0, "styles_inline": 0,
                          "style_attrs": 0, "data_images": 0, "objects": []}
            finally:
                page.close()

            # Les `<object>` lus dans le DOM : leur origine alimente `object-src`.
            for obj_url in (inline.get("objects") or []):
                o = origin_of(obj_url)
                if o:
                    seen.setdefault(TYPE_OBJET, set()).add(o)
                else:
                    sch = scheme_of(obj_url)
                    if sch:
                        schemes.setdefault(TYPE_OBJET, set()).add(sch)

            types = {t: sorted(v) for t, v in seen.items()}
            measurements.append({"url": url, "status": status, "types": types,
                                 "schemes": {t: sorted(v) for t, v in schemes.items()},
                                 "inline": inline, "error": err})
            if verbose:
                n = sum(len(v) for v in types.values())
                flag = "OK " if err is None else "ERR"
                print("%s|%s|%s|origines=%d|script=%d|cadre=%d|objet=%d|style=%d|"
                      "image=%d|police=%d|connexion=%d"
                      % (flag, status, url, n,
                         len(types.get("script", [])), len(types.get("cadre", [])),
                         len(types.get(TYPE_OBJET, [])),
                         len(types.get("style", [])), len(types.get("image", [])),
                         len(types.get("police", [])), len(types.get("connexion", []))))
                if err:
                    print("ECHEC|%s : %s" % (url, err))
        browser.close()
    return measurements


def aggregate_inline(measurements):
    """Compteurs « en ligne » agreges sur le perimetre."""
    total = {"scripts_inline": 0, "styles_inline": 0, "style_attrs": 0,
             "data_images": 0}
    for m in measurements:
        for k in total:
            total[k] += int((m.get("inline") or {}).get(k) or 0)
    return total


def aggregate_schemes(measurements):
    """Schemas sans origine (data:, blob:) par type, agreges sur le perimetre."""
    total = {}
    for m in measurements:
        for t, schemes in (m.get("schemes") or {}).items():
            for s in schemes:
                total.setdefault(t, set()).add(s)
    return {t: sorted(v) for t, v in total.items()}


# ---------------------------------------------------------------------------
# Auto-test (hors reseau, std-lib seul)
# ---------------------------------------------------------------------------

FAILURES = []


def fail(message):
    FAILURES.append(message)
    print("ECHEC|%s" % message)


def _checks():
    """Les controles du self-test : une liste de (nom, fonction de controle).

    Un controle rend None s'il passe, un message s'il echoue. Cette forme permet
    de rejouer TOUS les controles contre un MUTANT : un test qui passe ne prouve
    rien tant que le mutant qu'il doit attraper n'a pas ete observe mourir.
    """
    checks = []

    def check(name):
        def deco(fn):
            checks.append((name, fn))
            return fn
        return deco

    @check("origin_of garde l'hote et le port")
    def _c1():
        if origin_of("https://a.example/x.js") != "https://a.example":
            return "origin_of perd l'hote simple : %r" % origin_of("https://a.example/x.js")
        if origin_of("https://a.example:8443/x.js") != "https://a.example:8443":
            return ("origin_of perd le port : %r"
                    % origin_of("https://a.example:8443/x.js"))

    @check("origin_of n'invente pas d'origine pour data: ni relatif")
    def _c2():
        if origin_of("data:image/png;base64,AAA") is not None:
            return "origin_of invente une origine pour une URI data:"
        if origin_of("/relatif/x.js") is not None:
            return "origin_of invente une origine pour une URL relative"

    @check("classify range chaque type dans SA case")
    def _c3():
        for rt, expected in [("script", "script"), ("stylesheet", "style"),
                              ("image", "image"), ("font", "police"),
                              ("iframe", "cadre"), ("xhr", "connexion"),
                              ("fetch", "connexion"), ("websocket", "connexion"),
                              ("document", "document"), ("media", "autre")]:
            got = classify(rt)
            if got != expected:
                return "classify(%r) rend %r, attendu %r" % (rt, got, expected)

    @check("merge_measurements fait l'union")
    def _c4():
        merged = merge_measurements([
            {"url": "u1", "types": {"script": ["https://cdn.a"]}},
            {"url": "u2", "types": {"script": ["https://cdn.b"]}}])
        if set(merged["script"]) != {"https://cdn.a", "https://cdn.b"}:
            return "merge_measurements ne fait pas l'union : %r" % (merged["script"],)

    @check("build_csp : 'self' d'abord, origine tierce ensuite")
    def _c5():
        merged = {"script": {"https://cdn.a": ["u1"]},
                  "style": {"https://cdn.s": ["u1"]},
                  "image": {"https://cdn.i": ["u1"]},
                  "police": {}, "connexion": {"https://cdn.c": ["u1"]},
                  "cadre": {"https://cdn.f": ["u1"]}}
        value = build_csp(merged, inline={"scripts_inline": 2},
                          base_origins=["https://site"])
        for expected in ["script-src 'self' https://cdn.a 'unsafe-inline'",
                         "connect-src 'self' https://cdn.c",
                         "frame-src 'self' https://cdn.f",
                         "object-src 'none'"]:
            if expected not in value:
                return "build_csp : %r absent de %s" % (expected, value)

    @check("build_csp : pas de data: quand aucune URI data: n'est mesuree")
    def _c6():
        merged = {"script": {}, "style": {}, "image": {"https://cdn.i": ["u1"]},
                  "police": {}, "connexion": {}, "cadre": {}}
        value = build_csp(merged, inline={}, base_origins=["https://site"])
        if "data:" in value:
            return "build_csp : data: alors qu'aucune URI data: n'est mesuree : %s" % value

    @check("build_csp : data: quand le navigateur en a emis")
    def _c7():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {}}
        value = build_csp(merged, inline={}, base_origins=["https://site"],
                          schemes={"image": ["data:"]})
        if "img-src 'self' data:" not in value:
            return "build_csp : data: absent de img-src : %s" % value

    @check("build_csp : style-src porte unsafe-inline sur un attribut style=")
    def _c8():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {}}
        value = build_csp(merged, inline={"style_attrs": 4},
                          base_origins=["https://site"])
        if "style-src 'self' 'unsafe-inline'" not in value:
            return "build_csp : attribut style= non couvert : %s" % value

    @check("build_csp : frame-src garde 'self' sans cadre mesure")
    def _c9():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {}}
        value = build_csp(merged, inline={}, base_origins=["https://site"])
        if "frame-src 'self';" not in value:
            return ("build_csp : frame-src ne garde pas 'self' : %s" % value)

    @check("build_urls : les statiques sont a la racine, sans prefixe de langue")
    def _c10():
        urls = build_urls("https://site", ["fr", "en"], ["/"], {},
                          ["fallacies_%s.html"], "/Login")
        if "https://site/en/fallacies_en.html" in urls:
            return "build_urls met le statique sous le prefixe de langue : %r" % urls
        if "https://site/fallacies_en.html" not in urls:
            return "build_urls ne met pas le statique a la racine : %r" % urls
        if "https://site/en/Login" not in urls:
            return "build_urls ne met pas la page de connexion par langue : %r" % urls

    @check("aggregate_inline somme les compteurs")
    def _c11():
        agg = aggregate_inline([{"inline": {"scripts_inline": 3}},
                                {"inline": {"scripts_inline": 4}}])
        if agg["scripts_inline"] != 7:
            return "aggregate_inline ne somme pas : %r" % agg

    @check("aggregate_schemes garde les schemas sans origine")
    def _c12():
        agg = aggregate_schemes([{"schemes": {"image": ["data:"]}},
                                 {"schemes": {"image": ["data:", "blob:"]}}])
        if agg.get("image") != ["blob:", "data:"]:
            return "aggregate_schemes rend %r" % (agg,)

    @check("scheme_of lit le schema sans origine")
    def _c13():
        if scheme_of("data:image/png;base64,AAA") != "data:":
            return "scheme_of rend %r" % scheme_of("data:image/png;base64,AAA")
        if scheme_of("/relatif") is not None:
            return "scheme_of invente un schema pour une URL relative"

    @check("build_csp : object-src 'none' seulement sans objet mesure")
    def _c14():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {}, TYPE_OBJET: {}}
        value = build_csp(merged, inline={}, base_origins=["https://site"])
        if "object-src 'none'" not in value:
            return "build_csp : object-src n'est pas 'none' sans objet : %s" % value

    @check("build_csp : object-src 'self' quand un objet du site est mesure")
    def _c15():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {},
                  TYPE_OBJET: {"https://site": ["u1"]}}
        value = build_csp(merged, inline={}, base_origins=["https://site"])
        if "object-src 'self'" not in value:
            return "build_csp : object-src perd l'objet du site : %s" % value

    @check("build_csp : object-src nomme un objet tiers")
    def _c16():
        merged = {"script": {}, "style": {}, "image": {}, "police": {},
                  "connexion": {}, "cadre": {},
                  TYPE_OBJET: {"https://cdn.obj": ["u1"]}}
        value = build_csp(merged, inline={}, base_origins=["https://site"])
        if "object-src 'self' https://cdn.obj" not in value:
            return "build_csp : object-src ne nomme pas l'objet tiers : %s" % value

    return checks


def _mutant_merge_last_only(measurements):
    """MUTANT : seule la DERNIERE mesure est retenue (au lieu de l'union).

    Une origine chargee par une seule page disparait de la politique — c'est
    exactement le defaut que l'union evite.
    """
    merged = {t: {} for t in TYPES + [TYPE_AUTRE, TYPE_OBJET, "document"]}
    for m in measurements:
        url = m.get("url") or "?"
        merged = {t: {} for t in TYPES + [TYPE_AUTRE, TYPE_OBJET, "document"]}
        for t, origins in (m.get("types") or {}).items():
            for o in origins:
                merged.setdefault(t, {})[o] = [url]
    return merged


def _mutant_build_csp_no_inline(merged, inline=None, base_origins=None, schemes=None):
    """MUTANT : la valeur ignore les scripts/styles en ligne."""
    inline = inline or {}
    base = set(base_origins or [])
    out = {}

    def sources(t):
        return ["'self'"] + sorted(set(merged.get(t, {})) - base)

    out["script-src"] = sources("script")
    out["style-src"] = sources("style")
    out["img-src"] = sources("image")
    out["font-src"] = sources("police")
    out["connect-src"] = sources("connexion")
    out["frame-src"] = sorted(set(merged.get("cadre", {})) - base) or ["'none'"]
    out["default-src"] = ["'self'"]
    out["object-src"] = ["'none'"]
    out["base-uri"] = ["'self'"]
    return "; ".join("%s %s" % (k, " ".join(v)) for k, v in out.items())


def _mutant_build_csp_frame_self(merged, inline=None, base_origins=None, schemes=None,
                                _real=None):
    """MUTANT : le cadre tiers mesure est omis de `frame-src`."""
    real = _real or globals()["build_csp"]
    value = real(merged, inline=inline, base_origins=base_origins, schemes=schemes)
    return re.sub(r" https://cdn\.f(?=;|$)", "", value)


def _mutant_build_csp_object_none(merged, inline=None, base_origins=None, schemes=None,
                                  _real=None):
    """MUTANT : `object-src` reste `'none'` malgre un objet mesure.

    C'est exactement le defaut que la lecture du DOM corrige : une page qui charge
    son SVG par `<object>` verrait son objet rapporte a chaque visite.
    """
    real = _real or globals()["build_csp"]
    value = real(merged, inline=inline, base_origins=base_origins, schemes=schemes)
    return re.sub(r"object-src [^;]*", "object-src 'none'", value)


def _mutant_classify_xhr_as_script(resource_type):
    """MUTANT : une connexion est comptee comme un script."""
    if resource_type == "xhr":
        return "script"
    return RESOURCE_TO_TYPE.get(resource_type, TYPE_AUTRE)


def _run_checks(checks):
    """Rejoue les controles et rend la liste des messages d'echec."""
    messages = []
    for name, fn in checks:
        try:
            msg = fn()
        except Exception as e:
            msg = "exception : %s" % e
        if msg:
            messages.append("%s : %s" % (name, msg))
    return messages


def self_test():
    """Cas synthetiques + mutants. Aucune requete, aucun navigateur.

    Le mutant n'est pas « comment serait le code » : c'est une AUTRE
    implementation, reellement executee, contre laquelle les memes controles
    sont rejoues. Un controle qui passe sur le mutant ne prouve rien.
    """
    checks = _checks()
    for msg in _run_checks(checks):
        fail(msg)

    # --- MUTANTS : chaque mutant doit etre attrape par au moins un controle ---
    # Chaque mutant est installe, les controles sont rejoues LA, puis le mutant est
    # retire : le mutant doit mourir ICI, pas apres restauration.
    killed = []

    def run_mutant(label, install, restore, expect):
        """Instale le mutant, rejoue les controles, le retire.

        `expect` : le controle qui DOIT voir le mutant. Un mutant attrape par un
        autre controle est un mutant attrape par accident — ici cela signifierait
        qu'un controle casse, pas que le mutant est vu. Le mutant doit mourir
        POUR LA RAISON pour laquelle il a ete ecrit.
        """
        try:
            install()
            caught = None
            for name, fn in _checks():
                try:
                    msg = fn()
                except Exception as e:
                    msg = "exception : %s" % e
                if msg:
                    caught = (name, msg)
                    break
        finally:
            restore()
        if caught is None:
            fail("MUTANT SURVIVANT : %s — aucun controle ne le voit" % label)
        elif expect not in caught[0]:
            fail("MUTANT ATTRAPÉ PAR LE MAUVAIS CONTRÔLE : %s — vu par %r, attendu %r"
                 % (label, caught[0], expect))
        else:
            killed.append((label, caught[0], caught[1]))

    # M1 : `xhr` classe en `script`.
    saved_map = dict(RESOURCE_TO_TYPE)

    def install_m1():
        RESOURCE_TO_TYPE["xhr"] = "script"

    def restore_m1():
        RESOURCE_TO_TYPE.clear()
        RESOURCE_TO_TYPE.update(saved_map)

    run_mutant("classify : xhr en script", install_m1, restore_m1,
               "classify range chaque type dans SA case")

    # M2 : merge_measurements ne fait que la derniere mesure.
    saved_merge = globals()["merge_measurements"]

    def install_m2():
        globals()["merge_measurements"] = _mutant_merge_last_only

    def restore_m2():
        globals()["merge_measurements"] = saved_merge

    run_mutant("merge_measurements : derniere mesure seulement", install_m2, restore_m2,
               "merge_measurements fait l'union")

    # M3 : build_csp ignore l'en ligne.
    saved_csp = globals()["build_csp"]

    def install_m3():
        globals()["build_csp"] = _mutant_build_csp_no_inline

    def restore_m3():
        globals()["build_csp"] = saved_csp

    run_mutant("build_csp : ignore l'en ligne", install_m3, restore_m3,
               "build_csp : 'self' d'abord")

    # M4 : frame-src ne couvre pas le cadre tiers.
    def install_m4():
        globals()["build_csp"] = functools.partial(_mutant_build_csp_frame_self,
                                                   _real=saved_csp)

    run_mutant("build_csp : frame-src ne couvre pas le cadre tiers", install_m4,
               restore_m3, "build_csp : 'self' d'abord")

    # M5 : build_urls met le statique sous le prefixe de langue.
    saved_build_urls = globals()["build_urls"]

    def install_m5():
        def mutant(base, langs, routes, articles, static_roots, login_route):
            urls = []
            for lang in langs:
                prefix = "" if lang == "fr" else "/" + lang
                for route in routes:
                    urls.append("%s%s%s" % (base, prefix, route))
                art = (articles or {}).get(lang)
                if art:
                    urls.append(art["url"] if isinstance(art, dict) else art)
                for tmpl in static_roots:
                    urls.append("%s%s/%s" % (base, prefix, tmpl % lang))
                urls.append("%s%s%s" % (base, prefix, login_route))
            return urls
        globals()["build_urls"] = mutant

    def restore_m5():
        globals()["build_urls"] = saved_build_urls

    run_mutant("build_urls : statique sous le prefixe de langue", install_m5, restore_m5,
               "build_urls : les statiques sont a la racine")

    # M6 : object-src reste 'none' malgre un objet mesure.
    def install_m6():
        globals()["build_csp"] = functools.partial(_mutant_build_csp_object_none,
                                                   _real=saved_csp)

    run_mutant("build_csp : object-src 'none' malgre un objet", install_m6,
               restore_m3, "build_csp : object-src 'self' quand un objet")

    n_mutants = 6
    if FAILURES:
        print("AUTOTEST|ECHEC|%d|%d controles|%d mutants" %
              (len(FAILURES), len(checks), n_mutants))
        return 2
    print("AUTOTEST|OK|%d controles|%d mutants tous tues" % (len(checks), n_mutants))
    for label, control, why in killed:
        print("AUTOTEST|MUTANT TUE|%s|vu par %s|%s" % (label, control, why))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Inventaire des origines (#131, P23-66)")
    ap.add_argument("--self-test", action="store_true",
                    help="auto-test hors reseau sur cas synthetiques")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base du site public")
    ap.add_argument("--json", help="ecrire la mesure dans ce fichier")
    ap.add_argument("--langs", help="sous-liste de langues, separee par des virgules")
    ap.add_argument("--routes", help="sous-liste de routes, separee par des virgules")
    ap.add_argument("--no-articles", action="store_true",
                    help="ne pas chercher d'article d'Actus")
    ap.add_argument("--settle-ms", type=int, default=3500,
                    help="attente apres chargement (defaut 3500)")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    langs = [l.strip() for l in args.langs.split(",")] if args.langs else LANGS
    routes = [r.strip() for r in args.routes.split(",")] if args.routes else ROUTES
    base = args.base.rstrip("/")

    articles = {} if args.no_articles else list_articles(base, langs)
    if not args.no_articles:
        missing = [l for l in langs if l not in articles]
        if missing:
            print("ECHEC|aucun article d'Actus trouve pour : %s" % ", ".join(missing))

    urls = build_urls(base, langs, routes, articles, STATIC_ROOTS, LOGIN_ROUTE)
    print("PERIMETRE|%d URL|%d langues|%d routes" % (len(urls), len(langs), len(routes)))

    measurements = measure_with_browser(urls, settle_ms=args.settle_ms)
    if measurements is None:
        return 1

    merged = merge_measurements(measurements)
    inline = aggregate_inline(measurements)
    schemes = aggregate_schemes(measurements)
    base_origins = set()
    for m in measurements:
        for o in (m.get("types") or {}).get("document", []):
            base_origins.add(o)
    value = build_csp(merged, inline=inline, base_origins=base_origins,
                      schemes=schemes)

    print("")
    print("ORIGINES PAR TYPE")
    for t in TYPES + [TYPE_OBJET, TYPE_AUTRE, "document"]:
        origins = sorted(merged.get(t, {}))
        if not origins:
            print("  %-10s (aucune)" % t)
            continue
        for o in origins:
            print("  %-10s %-52s (%d page(s))" % (t, o, len(merged[t][o])))
    print("")
    print("SCHEMAS SANS ORIGINE %s" % json.dumps(schemes, sort_keys=True))
    print("EN LIGNE %s" % json.dumps(inline, sort_keys=True))
    print("")
    print("VALEUR PROPOSEE")
    print(value)
    print("")
    failures = [m for m in measurements if m.get("error")]
    print("MESURES|%d|%d en echec" % (len(measurements), len(failures)))

    if args.json:
        out = {
            "base": base,
            "langs": langs,
            "routes": routes,
            "measurements": measurements,
            "merged": merged,
            "inline": inline,
            "schemes": schemes,
            "csp_report_only": value,
        }
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=2, sort_keys=True, ensure_ascii=False)
        print("JSON|%s" % args.json)

    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
