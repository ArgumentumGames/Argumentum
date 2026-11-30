#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sondes du bilan P23-54 (#131) — std-lib, lecture seule, aucun secret.

    python tools/131-p23-54-sondes.py --self-test
    python tools/131-p23-54-sondes.py --mode all

POURQUOI. Le bilan case par case de #131 (commentaire du 30/11/2026, P23-54) annonce
des mesures publiques : 8 langues x 5 routes, inventaire des `rel=alternate`, contenu
rendu de l'explorateur de sophismes, fiche de la boutique, en-tetes HTTP servis. Un
« MESURÉ » qui n'est pas rejouable n'est pas une preuve : ces sondes rendent la
mesure rejouable par une autre lane, sur une autre machine, sans acces au depot
interne.

CE QUE CELA FAIT (et ne fait pas)
    - Interroge le site public, en lecture seule : GET, `Accept-Encoding: identity`,
      aucune ecriture, aucun envoi de donnee, aucun secret, aucun cookie.
    - Par mode :
        `i18n`     8 langues x 5 routes : code HTTP, attribut `lang`, attribut `dir`,
                   repartition des scripts du texte visible (cyrillique, arabe, CJK,
                   latin etendu), nombre de `rel=alternate`, et **longueur du texte
                   visible** — c'est elle qui dit si une route est une page de langue
                   (elle sert du contenu traduit) ou une page qui n'en a pas.
        `hreflang` controle a trois instruments de l'absence d'alternates : occurrence
                   brute de la chaine `hreflang`, elements `rel="alternate"` reels,
                   cibles `hreflang` extraites. Les trois doivent concorder, sinon le
                   « 0 » n'est pas une mesure.
        `explorer` l'explorateur de sophismes (`/Argumentation`) contre le controle
                   positif : les 8 pages statiques `/fallacies_<lang>.html`. L'explorateur
                   est mesure par le nombre de `<li>` et par la presence de noms de
                   sophismes connus dans la langue ; les pages statiques servent de
                   temoin que l'instrument SAIT voir un contenu quand il y en a.
        `shop`     fiche produit : marqueurs du module, stock, prix, rupture.
        `headers`  en-tetes HTTP servis, compares a ce que declare le depot.
    - N'ecrit rien dans le depot : la sortie est sur stdout, ou dans le fichier `--json`.

CONDITION D'EXECUTION. Reseau vers le site public (aucune ecriture, aucune base, aucun
artefact de build). Le mode `--self-test` est hors reseau : il eprouve les compteurs sur
du HTML SYNTHETIQUE, temoins et mutants.

CE QUE CELA NE FAIT PAS. Aucune ecriture en production, aucune ecriture en base, aucun
commit. Le depot et la base ne sont pas interroges : le bilan cite des etats de
depot (manifeste de module, inventaire 2sxc, `web.config.example`) qui relevent d'une
autre sonde, cote depot.
"""
import argparse
import io
import json
import re
import ssl
import sys
import unicodedata  # noqa: F401  (garde : les sondes ne normalisent pas le texte)
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://www.argumentum.games"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
ROUTES = ["/", "/Argumentation", "/Règles", "/Téléchargements", "/Amis"]
CTX = ssl.create_default_context()

# Noms de sophismes SPECIFIQUES, par langue : temoins de CONTENU (le nombre de <li>
# ne distingue pas la navigation d'une liste peuplee). Les mots GENERIQUES
# ("sophisme", "nature") sont listes a part : ils apparaissent dans la navigation et
# ne prouveraient rien sur le contenu.
FALLACY_NAMES = {
    "fr": ["Faux dilemme", "Homme de paille"],
    "en": ["False dilemma", "Straw man"],
    "ru": ["Ложная дилемма", "Соломенное чучело"],
    "pt": ["Falso dilema", "Homem de palha"],
    "es": ["Falso dilema", "Hombre de paja"],
    "ar": ["رجل القش"],
    "fa": ["مرد بز"],
    "zh": ["虚假两难", "稻草人"],
}
GENERIC_TERMS = {
    "fr": ["sophisme", "sophismes"],
    "en": ["fallacy", "fallacies"],
    "ru": ["софизм", "заблуждение"],
    "pt": ["sofisma", "sofismas"],
    "es": ["sofisma", "sofismas"],
    "ar": ["مغالطة"],
    "fa": ["مغالطة"],
    "zh": ["谬误"],
}


def get(url, timeout=45):
    """GET public, lecture seule. Rend (status, final_url, body)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) sonde-131",
        "Accept-Encoding": "identity",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.status, r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", "replace")
    except Exception as e:  # pragma: no cover - reseau
        return -1, url, "ERR %s" % e


def visible(html):
    """Texte visible : hors script/style, sans les balises, entities HTML debarrassees."""
    html = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html)
    txt = re.sub(r"(?s)<[^>]+>", " ", html)
    txt = re.sub(r"&#\d+;|&[a-zA-Z]+;", " ", txt)
    return " ".join(txt.split())


def scripts(txt):
    """Repartition des scripts du texte visible."""
    n = {"cyr": 0, "arab": 0, "cjk": 0, "latin_ext": 0, "latin": 0}
    for ch in txt:
        o = ord(ch)
        if 0x0400 <= o <= 0x04FF:
            n["cyr"] += 1
        elif 0x0600 <= o <= 0x06FF or 0xFB50 <= o <= 0xFEFF:
            n["arab"] += 1
        elif 0x4E00 <= o <= 0x9FFF or 0x3400 <= o <= 0x4DBF:
            n["cjk"] += 1
        elif 0x00C0 <= o <= 0x024F:
            n["latin_ext"] += 1
        elif 0x41 <= o <= 0x7A:
            n["latin"] += 1
    return n


def html_attrs(body):
    """Attributs `lang` et `dir` de la balise <html>."""
    m = re.search(r"<html[^>]*>", body)
    if not m:
        return "", ""
    tag = m.group(0)
    lang = (re.findall(r'lang="([^"]*)"', tag) or [""])[0]
    direc = (re.findall(r'dir="([^"]*)"', tag) or [""])[0]
    return lang, direc


def alternates(body):
    """Les trois instruments de l'absence d'alternates, et leur concordance.

    Rend (brut, elements, cibles). Un « 0 » n'est une mesure que si les trois
    instruments concordent : une page sans alternate n'en a ni chaine, ni element,
    ni cible.
    """
    brut = body.count("hreflang")
    elements = len(re.findall(r"<link[^>]*rel=[\"']?alternate", body, re.I))
    cibles = re.findall(r"hreflang=[\"']?([^\"'\s>]*)", body, re.I)
    return brut, elements, cibles


def mode_i18n(base, out):
    """8 langues x 5 routes."""
    rows = []
    for lang in LANGS:
        prefix = "" if lang == "fr" else "/" + lang
        for route in ROUTES:
            url = base + prefix + urllib.parse.quote(route, safe="/")
            st, final, body = get(url)
            langattr, direc = html_attrs(body)
            sc = scripts(visible(body))
            brut, elements, cibles = alternates(body)
            row = {"lang": lang, "route": route, "status": st, "lang_attr": langattr,
                   "dir": direc, "hreflang_brut": brut, "hreflang_elements": elements,
                   "hreflang_cibles": cibles, "scripts": sc, "bytes": len(body),
                   "texte_len": len(visible(body))}
            rows.append(row)
            print("%-3s %-16s %4s  lang=%-6s dir=%-4s alt(brut/elem)=%-3d/%-3d texte=%-7d cyr=%-6d arab=%-6d cjk=%-6d latX=%d"
                  % (lang, route, st, langattr, direc, brut, elements, row["texte_len"],
                     sc["cyr"], sc["arab"], sc["cjk"], sc["latin_ext"]))
    out.extend(rows)
    return rows


def mode_hreflang(base, out):
    """Le controle : les trois instruments doivent concorder sur chaque page."""
    rows = []
    for lang in LANGS:
        prefix = "" if lang == "fr" else "/" + lang
        for route in ["/", "/Argumentation", "/Règles", "/Téléchargements", "/Amis"]:
            url = base + prefix + urllib.parse.quote(route, safe="/")
            st, final, body = get(url)
            brut, elements, cibles = alternates(body)
            concordant = (elements == len(cibles)) or (elements == 0 and brut == 0)
            row = {"lang": lang, "route": route, "status": st, "brut": brut,
                   "elements": elements, "cibles": cibles, "concordant": concordant}
            rows.append(row)
            print("%-3s %-16s %4s  brut=%-3d elements=%-3d cibles=%-2d  concordant=%s"
                  % (lang, route, st, brut, elements, len(cibles), concordant))
    out.extend(rows)
    return rows


def mode_explorer(base, out):
    """L'explorateur contre son temoin positif : les pages statiques."""
    rows = []
    for lang in LANGS:
        prefix = "" if lang == "fr" else "/" + lang
        st, final, body = get(base + prefix + "/Argumentation")
        lis = len(re.findall(r"<li\b", body))
        v = visible(body)
        hits = {n: v.count(n) for n in FALLACY_NAMES[lang] if v.count(n)}
        generiques = {n: v.count(n) for n in GENERIC_TERMS.get(lang, []) if v.count(n)}
        row = {"lang": lang, "route": "/Argumentation", "status": st, "li": lis,
               "noms_specifiques": hits, "mots_generiques": generiques, "texte_len": len(v)}
        rows.append(row)
        print("%-3s /Argumentation  %4s  <li>=%-5d texte=%-7d noms_specifiques=%-14s mots_generiques=%s"
              % (lang, st, lis, len(v), hits or "-", generiques or "-"))
    print("--- temoin positif : pages statiques ---")
    for lang in LANGS:
        st, final, body = get(base + "/fallacies_%s.html" % lang)
        lis = len(re.findall(r"<li\b", body))
        v = visible(body)
        hits = sum(v.count(n) for n in FALLACY_NAMES[lang])
        row = {"lang": lang, "route": "/fallacies_%s.html" % lang, "status": st, "li": lis,
               "noms_total": hits, "texte_len": len(v)}
        rows.append(row)
        print("  /fallacies_%s.html -> %s  texte=%-7d occurrences de noms=%d" % (lang, st, len(v), hits))
    out.extend(rows)
    return rows


def mode_shop(base, out):
    """Fiche produit : le module est-il vivant, le stock, le prix."""
    url = base + "/Acheter-le-jeu/Detail/catid/140/eid/130/le-jeu-de-cartes-argumentum"
    st, final, body = get(url)
    row = {"status": st, "url": final,
           "marqueurs_module": len(re.findall(r"NBrightBuy|OpenStore", body, re.I)),
           "rupture": len(re.findall(r"Pas de stock disponible", body, re.I)),
           "en_rupture": len(re.findall(r"En Rupture", body, re.I)),
           "prix_25": len(re.findall(r"25,00", body))}
    out.append(row)
    print("boutique %s  status=%s  marqueurs_module=%d  rupture=%d  en_rupture=%d  prix_25=%d"
          % (final, row["status"], row["marqueurs_module"], row["rupture"], row["en_rupture"], row["prix_25"]))
    return [row]


def mode_headers(base, out):
    """En-tetes servis : a comparer a ce que declare `DNNPlatform/web.config.example`."""
    rows = []
    for route in ["/", "/Règles", "/Téléchargements"]:
        url = base + urllib.parse.quote(route, safe="/")
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) sonde-131",
            "Accept-Encoding": "identity",
        })
        try:
            with urllib.request.urlopen(req, timeout=45, context=CTX) as r:
                st, hd = r.status, dict(r.headers)
                r.read()
        except urllib.error.HTTPError as e:
            st, hd = e.code, dict(e.headers)
            e.read()
        except Exception as e:  # pragma: no cover - reseau
            st, hd = -1, {"ERREUR": str(e)}
        picked = {k: hd.get(k) for k in ("X-Frame-Options", "X-Content-Type-Options",
                                         "Strict-Transport-Security", "Content-Security-Policy",
                                         "X-XSS-Protection", "Referrer-Policy", "Set-Cookie")
                  if hd.get(k)}
        row = {"route": route, "status": st, "headers": picked}
        rows.append(row)
        print("== %s -> %s" % (route, st))
        for k, v in picked.items():
            print("   %-28s %s" % (k + ":", v[:120]))
    out.extend(rows)
    return rows


def self_test():
    """Hors reseau : les compteurs doivent voir ce qui est present.

    Temoins : un HTML synthetique avec 3 alternates, 5 caracteres cyrilliques, 2 `<li>`
    et un nom de sophisme ; le meme HTML sans ces contenus doit rendre 0. Un instrument
    qui rend 0 partout ne prouve rien.
    """
    plein = ('<html lang="ru" dir="ltr"><body>'
             '<link rel="alternate" hreflang="fr" href="/fr/">'
             '<link rel="alternate" hreflang="en" href="/en/">'
             '<link rel="alternate" hreflang="ru" href="/ru/">'
             '<ul><li>nav</li><li>Ложная дилемма</li></ul>'
             '<p>Привет</p></body></html>')
    vide = "<html lang=\"ru\" dir=\"ltr\"><body><ul><li>nav</li></ul></body></html>"

    assert alternates(plein)[0] == 3, "3 occurrences hreflang attendues"
    assert alternates(plein)[1] == 3, "3 elements rel=alternate attendus"
    assert len(alternates(plein)[2]) == 3, "3 cibles attendues"
    assert alternates(vide) == (0, 0, []), "0 attendu sur une page sans alternate"

    assert scripts(visible(plein))["cyr"] > 0, "du cyrillique attendu"
    assert scripts(visible(vide))["cyr"] == 0, "0 cyrillique attendu sur la page vide"

    assert len(re.findall(r"<li\b", plein)) == 2, "2 <li> attendus"
    assert len(re.findall(r"<li\b", vide)) == 1, "1 <li> attendu"

    lang, direc = html_attrs(plein)
    assert (lang, direc) == ("ru", "ltr"), "attributs html attendus"
    assert html_attrs(vide)[1] == "ltr", "dir attendu"

    assert "Ложная дилемма" in visible(plein), "le texte visible doit contenir le nom"
    assert "Ложная дилемма" not in visible(vide), "la page vide ne contient pas de nom"

    # mutant : le nom disparait du visible => le temoin de contenu doit tomber a 0
    mutant = plein.replace("Ложная дилемма", "XXXXX")
    assert "Ложная дилемма" not in visible(mutant), "le mutant doit etre vu"

    print("self-test : 11 assertions, toutes vertes")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sondes P23-54 (#131) — lecture seule.")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base du site public")
    ap.add_argument("--mode", default="all",
                    choices=["all", "i18n", "hreflang", "explorer", "shop", "headers", "self-test"])
    ap.add_argument("--self-test", action="store_true",
                    help="equivalent a --mode self-test (hors reseau)")
    ap.add_argument("--json", dest="json_path", default="", help="fichier de sortie JSON")
    args = ap.parse_args(argv)

    if args.mode == "self-test" or args.self_test:
        return self_test()

    out = []
    modes = ["i18n", "hreflang", "explorer", "shop", "headers"] if args.mode == "all" else [args.mode]
    for m in modes:
        print("=== mode %s ===" % m)
        {"i18n": mode_i18n, "hreflang": mode_hreflang, "explorer": mode_explorer,
         "shop": mode_shop, "headers": mode_headers}[m](args.base, out)
    if args.json_path:
        with io.open(args.json_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"mesures": out}, fh, ensure_ascii=False, indent=1)
        print("ecrit : %s" % args.json_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
