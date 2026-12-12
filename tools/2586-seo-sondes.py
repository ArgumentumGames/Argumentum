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
chaque route donnée et chaque langue, elle relève la `meta description` (attribut
`name="description"`, repli sur `og:description`) et le nombre de `<link rel="alternate">`.

CE QUE CELA FAIT (et ne fait pas)
    - Interroge le site public, en lecture seule : GET, `Accept-Encoding: identity`,
      aucune écriture, aucun envoi de donnée, aucun secret, aucun cookie.
    - Par route et par langue : code HTTP, `meta description`, nombre d'alternates.
    - N'écrit rien dans le dépôt : la sortie est sur stdout, ou dans le fichier `--json`.

CONDITION D'EXECUTION. Réseau vers le site public. `--self-test` est hors réseau : il
éprouve l'extraction sur du HTML synthétique (description, alternates, repli og, et le
piège « la chaîne `description` dans un <script> ne compte pas »).

SORTIE. `0` : tout ce qui a été demandé l'a été. `1` : erreur d'argument.
"""
import argparse
import io
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from html import unescape

DEFAULT_BASE = "https://www.argumentum.games"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
CTX = ssl.create_default_context()


def get(url, timeout=45):
    """GET public, lecture seule. Rend (status, final_url, body)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) sonde-2586",
        "Accept-Encoding": "identity",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", "replace")
    except Exception as e:  # pragma: no cover - reseau
        return -1, url, "ERR %s" % e


def meta_description(body):
    """La `meta description` : `name="description"`, repli sur `og:description`.

    Ne lit que l'attribut `content` d'une VRAIE balise `<meta ...>` : la chaîne
    `description` apparue dans un `<script>` ou un attribut étranger ne compte pas.
    Rend None si aucune balise ne porte la description.
    """
    for attr in ('name="description"', "name='description'",
                 'property="og:description"', "property='og:description'"):
        m = re.search(r"<meta[^>]*\b%s[^>]*>" % re.escape(attr), body, re.I)
        if not m:
            continue
        c = re.search(r'content=["\']([^"\']*)["\']', m.group(0), re.I)
        if c:
            return unescape(c.group(1)).strip()
    return None


def hreflang_count(body):
    """Nombre de `<link ... rel="alternate" ...>` réels (pas la chaîne `hreflang`)."""
    return len(re.findall(r"<link[^>]*\brel=[\"']?alternate", body, re.I))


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
                "route %r ressemble à un chemin de fichiers Windows, pas à une route du "
                "site -- sous MSYS/Git Bash, lancer avec MSYS_NO_PATHCONV=1" % r)


def self_test():
    """Hors réseau : l'extraction voit ce qui est présent et refuse le piège."""
    page = ('<html><head>'
            '<meta name="description" content="La page de règle : 42 mots.">'
            '<link rel="alternate" hreflang="fr" href="/fr/">'
            '<link rel="alternate" hreflang="en" href="/en/">'
            '<script>var d = "description";</script>'
            '</head><body>corps</body></html>')
    assert meta_description(page) == "La page de règle : 42 mots.", "description extraite"
    assert hreflang_count(page) == 2, "2 alternates attendus"

    # le piège : la chaîne `description` dans un <script>, sans balise <meta>
    trap = "<html><head><script>document.title='description'</script></head><body></body></html>"
    assert meta_description(trap) is None, "description dans un <script> : pas vue"
    assert hreflang_count(trap) == 0, "0 alternate attendu sur le piège"

    # la chaîne `hreflang` hors <link rel=alternate> ne compte pas
    trap2 = "<html><head><script>var h='hreflang';</script></head></html>"
    assert hreflang_count(trap2) == 0, "hreflang hors <link rel=alternate> : pas compté"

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

    # garde MSYS : une route / passe, un chemin Windows est refusé nommée
    assert_site_routes(["/", "/Règles", "/actus/details/x"])
    try:
        assert_site_routes(["C:/Program Files/Git/"])
        raise AssertionError("un chemin Windows doit etre refuse")
    except SystemExit:
        pass

    print("self-test : OK")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sondes SEO P23-94 (#2586) — lecture seule.")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base du site public")
    ap.add_argument("--routes", nargs="+", default=[], help="routes à sonder (relatives)")
    ap.add_argument("--json", dest="json_path", default="", help="fichier de sortie JSON")
    ap.add_argument("--self-test", action="store_true",
                    help="éprouve l'extraction hors réseau")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.routes:
        ap.error("--routes est requis (ou --self-test)")
    assert_site_routes(args.routes)

    rows = []
    for route in args.routes:
        for lang in LANGS:
            prefix = "" if lang == "fr" else "/" + lang
            url = args.base + prefix + urllib.parse.quote(route, safe="/")
            st, final, body = get(url)
            desc = meta_description(body)
            alt = hreflang_count(body)
            rows.append({"route": route, "lang": lang, "status": st,
                         "hreflang": alt, "description": desc})
            dshow = desc if desc is None else (desc[:60] + ("…" if len(desc) > 60 else ""))
            print("%-3s %-30s %4s  alt=%-2d  desc=%s"
                  % (lang, route, st, alt, dshow))
    if args.json_path:
        with io.open(args.json_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"mesures": rows}, fh, ensure_ascii=False, indent=1)
        print("écrit : %s" % args.json_path)
    print("RESULT|OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
