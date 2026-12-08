#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sondes du bilan P23-54 (#131) — std-lib, lecture seule, aucun secret.

    python tools/131-p23-54-sondes.py --self-test
    python tools/131-p23-54-sondes.py --mode all

POURQUOI. Le bilan case par case de #131 (commentaire du 30/11/2026, P23-54) annonce
des mesures publiques : 8 langues x 5 routes, inventaire des `rel=alternate`, contenu
rendu de l'explorateur de sophismes, fiche de la boutique, en-tetes HTTP servis. Un
« MESURÉ » qui n'est pas rejouable n'est pas une preuve : ces sondes rendent la
mesure rejouable par une autre lane, sur une autre machine, avec le seul corpus du
depot public pour les noms temoins — aucun etat interne (dashboard, base, artefact
de build).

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
                   « 0 » n'est pas une mesure : la non-concordance est signalee par une
                   ligne nommee et la sonde rend 2.
        `explorer` l'explorateur de sophismes (`/Argumentation`) contre le controle
                   positif : les 8 pages statiques `/fallacies_<lang>.html`. L'explorateur
                   est mesure par le nombre de `<li>` et par la presence de noms de
                   sophismes dans la langue ; les pages statiques servent de temoin que
                   l'instrument SAIT voir un contenu quand il y en a.
                   Les noms temoins sont LUS DANS LE CORPUS, colonnes `text_<lang>` des
                   chemins `1.3.3.2.1` (Homme de paille) et `5.1.2.2.4` (Faux dilemme) de
                   `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` (`--csv` pour un
                   autre chemin). Une liste ecrite a la main derive du corpus en silence :
                   le `fa` portait `مرد بز` la ou le CSV dit `آدم پوشالی`, et le `ru`
                   `Соломенное чучело` la ou il dit `Соломенный человечек`, si bien que
                   le temoin rendait 0 sans que rien ne le signale. Un temoin positif qui
                   rend 0 fait ECHOUER la sonde, avec une ligne nommee.
        `shop`     fiche produit : marqueurs du module, stock, prix, rupture.
        `headers`  en-tetes HTTP servis, compares a ce que declare le depot.
    - N'ecrit rien dans le depot : la sortie est sur stdout, ou dans le fichier `--json`.

CONDITION D'EXECUTION. Reseau vers le site public (aucune ecriture, aucune base, aucun
artefact de build). Le mode `--self-test` est hors reseau : il eprouve les compteurs sur
du HTML SYNTHETIQUE, des CSV jetables, temoins et mutants.

SORTIE. `0` : tout ce qui a ete mesure l'a ete avec ses temoins. `2` : au moins une
ligne `ECHEC|...` (temoin aveugle, temoin indisponible, instruments non concordants,
corpus illisible) — une mesure sans temoin n'est pas rendue. `1` : erreur d'argument.

CE QUE CELA NE FAIT PAS. Aucune ecriture en production, aucune ecriture en base, aucun
commit, aucune ecriture dans le depot. Le seul fichier du depot LU est le corpus des
noms temoins (`Cards/Fallacies/…Taxonomy.csv`, ou `--csv`) ; les autres etats de depot
cites par le bilan (manifeste de module, inventaire 2sxc, `web.config.example`)
relevent d'une autre sonde, cote depot.
"""
import argparse
import csv
import inspect
import io
import json
import os
import re
import shutil
import ssl
import sys
import tempfile
import unicodedata  # noqa: F401  (garde : les sondes ne normalisent pas le texte)
import urllib.error
import urllib.parse
import urllib.request
from html import unescape

DEFAULT_BASE = "https://www.argumentum.games"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
ROUTES = ["/", "/Argumentation", "/Règles", "/Téléchargements", "/Amis"]
CTX = ssl.create_default_context()

# Noms de sophismes TEMOINS DE CONTENU (le nombre de <li> ne distingue pas la
# navigation d'une liste peuplee). Ils ne sont PAS ecrits ici : ils se lisent dans le
# corpus, colonne `text_<lang>` des deux chemins ci-dessous. Une liste manuelle derive
# du corpus sans le dire — mesure du 30/11 : `fa` et `ru` rendaient 0 sur la page qui
# contient la liste, donc « 0 nom » n'y etait pas une mesure.
CSV_RELATIVE = os.path.join("Cards", "Fallacies", "Argumentum Fallacies - Taxonomy.csv")
WITNESS_PATHS = ("1.3.3.2.1", "5.1.2.2.4")   # Homme de paille, Faux dilemme
# Mots GENERIQUES, a part : ils apparaissent dans la navigation et ne prouveraient
# rien sur le contenu. `fa` ecrit `مغالطه` (le `مغالطة` arabe est garde en alias).
GENERIC_TERMS = {
    "fr": ["sophisme", "sophismes"],
    "en": ["fallacy", "fallacies"],
    "ru": ["софизм", "заблуждение"],
    "pt": ["sofisma", "sofismas"],
    "es": ["sofisma", "sofismas"],
    "ar": ["مغالطة"],
    "fa": ["مغالطه", "مغالطة"],
    "zh": ["谬误"],
}


def default_csv_path():
    """Le corpus du depot, a cote de `tools/`."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(here), CSV_RELATIVE)


def load_witnesses(csv_path=None):
    """{lang: [noms temoins]} lu dans le corpus, `text_<lang>` des chemins WITNESS_PATHS.

    Refuse (ValueError) un chemin absent ou une cellule vide : un temoin incomplet ne
    prouve rien, et le refus doit etre vu plutot que rendu comme un 0 silencieux.
    """
    path = csv_path or default_csv_path()
    found = {}
    with io.open(path, "r", encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            corpus_path = (row.get("path") or "").strip()
            if corpus_path in WITNESS_PATHS:
                found[corpus_path] = row
    missing = [p for p in WITNESS_PATHS if p not in found]
    if missing:
        raise ValueError("CSV %s : chemin(s) temoin introuvable(s) %s"
                         % (path, ", ".join(missing)))
    witnesses, empty = {}, []
    for lang in LANGS:
        names = []
        for p in WITNESS_PATHS:
            cell = (found[p].get("text_%s" % lang) or "").strip()
            if cell:
                names.append(cell)
            else:
                empty.append("%s:%s" % (p, lang))
        witnesses[lang] = names
    if empty:
        raise ValueError("CSV %s : cellule(s) text_<lang> vide(s) %s"
                         % (path, ", ".join(empty)))
    return witnesses


def witness_hits(txt, names):
    """Occurrences des noms temoins dans le texte visible (les noms absents sont omis)."""
    return {n: txt.count(n) for n in names if txt.count(n)}


def check_witness(lang, hits, names, status=200):
    """Ligne d'echec NOMMEE si le temoin positif ne voit rien, sinon None."""
    if status != 200:
        return ("temoin positif indisponible en %s : /fallacies_%s.html rend %s -- "
                "aucune mesure de contenu n'est possible" % (lang, lang, status))
    if not hits:
        return ("temoin aveugle en %s : 0 occurrence de %d nom(s) temoin(s) sur la page "
                "positive /fallacies_%s.html -- un 0 sur l'explorateur n'est pas une mesure"
                % (lang, len(names), lang))
    return None


def concordance(brut, elements, cibles):
    """Les TROIS instruments doivent concorder avant qu'un « 0 » soit une mesure.

    `brut` >= `elements` (chaque element porte sa chaine), autant de cibles que
    d'elements, et zero chaine quand il n'y a aucun element — sinon une page qui
    contient `hreflang` dans un script, sans aucun `<link rel=alternate>`, passerait
    pour concordante.
    """
    if brut < elements or elements != len(cibles):
        return False
    return brut == 0 if elements == 0 else True


FAILURES = []


def fail(message, echo=True):
    """Une mesure sans temoin ne se rend pas : ligne nommee, et code de sortie 2."""
    FAILURES.append(message)
    if echo:
        print("ECHEC|%s" % message)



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
    """Texte visible : hors script/style, sans les balises, entities HTML RESOLUES.

    Les entities sont decodees (unescape) et non effacees : un nom ecrit
    "Faux &eacute; dilemme" reste visible, la ou une suppression le rendait
    introuvable.
    """
    html = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", html)
    txt = re.sub(r"(?s)<[^>]+>", " ", html)
    txt = unescape(txt)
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


def mode_hreflang(base, out, fetch=None, quiet=False):
    """Le controle : les trois instruments doivent concorder sur chaque page.

    Une non-concordance est une MESURE SANS TEMOIN : la ligne est nommee et la sonde
    echoue (sortie 2). Sans cela, `RESULT|OK` ne prouverait rien sur les lignes
    qu'il affiche : il faudrait les lire une a une pour savoir qu'elles concordent.
    """
    fetch = fetch or get

    def say(fmt, *values):
        if not quiet:
            print(fmt % values)

    rows = []
    for lang in LANGS:
        prefix = "" if lang == "fr" else "/" + lang
        for route in ROUTES:
            url = base + prefix + urllib.parse.quote(route, safe="/")
            st, final, body = fetch(url)
            brut, elements, cibles = alternates(body)
            concordant = concordance(brut, elements, cibles)
            row = {"lang": lang, "route": route, "status": st, "brut": brut,
                   "elements": elements, "cibles": cibles, "concordant": concordant}
            rows.append(row)
            say("%-3s %-16s %4s  brut=%-3d elements=%-3d cibles=%-2d  concordant=%s",
                lang, route, st, brut, elements, len(cibles), concordant)
            if not concordant:
                fail("instruments non concordants en %s %s : brut=%d elements=%d cibles=%d"
                     % (lang, route, brut, elements, len(cibles)), echo=not quiet)
    out.extend(rows)
    return rows


def mode_explorer(base, out, witnesses, fetch=None, quiet=False):
    """L'explorateur contre son temoin positif : les pages statiques."""
    fetch = fetch or get

    def say(fmt, *values):
        if not quiet:
            print(fmt % values)

    rows = []
    for lang in LANGS:
        prefix = "" if lang == "fr" else "/" + lang
        st, final, body = fetch(base + prefix + "/Argumentation")
        lis = len(re.findall(r"<li\b", body))
        v = visible(body)
        hits = witness_hits(v, witnesses[lang])
        generiques = {n: v.count(n) for n in GENERIC_TERMS.get(lang, []) if v.count(n)}
        row = {"lang": lang, "route": "/Argumentation", "status": st, "li": lis,
               "noms_specifiques": hits, "mots_generiques": generiques, "texte_len": len(v)}
        rows.append(row)
        say("%-3s /Argumentation  %4s  <li>=%-5d texte=%-7d noms_specifiques=%-14s mots_generiques=%s",
            lang, st, lis, len(v), hits or "-", generiques or "-")
    say("--- temoin positif : pages statiques ---")
    for lang in LANGS:
        st, final, body = fetch(base + "/fallacies_%s.html" % lang)
        lis = len(re.findall(r"<li\b", body))
        v = visible(body)
        hits = witness_hits(v, witnesses[lang])
        total = sum(hits.values())
        row = {"lang": lang, "route": "/fallacies_%s.html" % lang, "status": st, "li": lis,
               "noms_total": total, "noms": hits, "texte_len": len(v)}
        rows.append(row)
        say("  /fallacies_%s.html -> %s  texte=%-7d occurrences de noms=%d %s",
            lang, st, len(v), total, hits or "")
        ligne = check_witness(lang, hits, witnesses[lang], st)
        if ligne:
            fail(ligne, echo=not quiet)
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
    """Hors reseau : les compteurs voient ce qui est present, et REFUSENT un temoin muet.

    Temoins : un HTML synthetique avec 3 alternates, du cyrillique, 2 `<li>` et un nom
    de sophisme ; le meme HTML sans ces contenus doit rendre 0. Quatre mutants doivent
    etre vus : le nom retire du visible, une page dont la chaine `hreflang` ne vient pas
    d'un `<link rel=alternate>` (regle de concordance d'avant), un CSV de temoins auquel
    il manque une cellule, un CSV auquel il manque un chemin.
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

    # concordance : les trois instruments, et le mutant « brut ignore »
    assert concordance(3, 3, ["fr", "en", "ru"]) is True, "trois instruments concordants"
    assert concordance(0, 0, []) is True, "page sans alternate : les trois a zero"
    assert concordance(2, 3, ["fr", "en", "ru"]) is False, "brut < elements doit echouer"
    assert concordance(3, 3, ["fr", "en"]) is False, "elements != cibles doit echouer"
    ancienne = (0 == len([])) or (0 == 0 and 1 == 0)
    assert ancienne is True, "la regle d'avant rendait True sur ce mutant"
    assert concordance(1, 0, []) is False, \
        "mutant brut ignore : la chaine hreflang hors <link rel=alternate>"

    assert scripts(visible(plein))["cyr"] > 0, "du cyrillique attendu"
    assert scripts(visible(vide))["cyr"] == 0, "0 cyrillique attendu sur la page vide"

    assert len(re.findall(r"<li\b", plein)) == 2, "2 <li> attendus"
    assert len(re.findall(r"<li\b", vide)) == 1, "1 <li> attendu"

    lang, direc = html_attrs(plein)
    assert (lang, direc) == ("ru", "ltr"), "attributs html attendus"
    assert html_attrs(vide)[1] == "ltr", "dir attendu"

    assert "Ложная дилемма" in visible(plein), "le texte visible doit contenir le nom"
    assert "Ложная дилемма" not in visible(vide), "la page vide ne contient pas de nom"

    # entities HTML : elles sont RESOLUES, pas effacees. Un nom ecrit avec une
    # entity doit rester visible (il disparaitait de la mesure avant).
    # Trois ecritures eprouvees, pour que le controle ne protege pas une seule
    # forme (reserve de #2496, c.7411849418, grain P23-79) : nommee (&eacute;),
    # numerique (&#233;) et nommee hors &eacute; (&rsquo;). Le mutant E1 (seule
    # &eacute; resolue) et le mutant E2 (numeriques effacees) rougissent ici.
    encode = plein.replace("\u041b\u043e\u0436\u043d\u0430\u044f \u0434\u0438\u043b\u0435\u043c\u043c\u0430",
                           "Faux &eacute; dilemme")
    assert "Faux \u00e9 dilemme" in visible(encode), "une entity doit etre resolue"
    assert "Faux &eacute; dilemme" not in visible(encode), "l'entity ne doit pas rester brute"

    numerique = plein.replace("\u041b\u043e\u0436\u043d\u0430\u044f \u0434\u0438\u043b\u0435\u043c\u043c\u0430",
                              "Faux &#233; dilemme")
    assert "Faux \u00e9 dilemme" in visible(numerique), \
        "une entity NUMERIQUE doit etre resolue : E1 la laisse brute, E2 l'efface"
    assert "Faux &#233; dilemme" not in visible(numerique), \
        "l'entity numerique ne doit pas rester brute (E1)"

    nommee = plein.replace("\u041b\u043e\u0436\u043d\u0430\u044f \u0434\u0438\u043b\u0435\u043c\u043c\u0430",
                           "Faux&rsquo;s dilemme")
    assert "Faux\u2019s dilemme" in visible(nommee), \
        "une entity nommee hors &eacute; doit etre resolue (E1)"
    assert "Faux&rsquo;s dilemme" not in visible(nommee), \
        "une entity nommee hors &eacute; ne doit pas rester brute"

    # mutant : le nom disparait du visible => le temoin de contenu doit tomber a 0
    mutant = plein.replace("Ложная дилемма", "XXXXX")
    assert "Ложная дилемма" not in visible(mutant), "le mutant doit etre vu"

    # temoin de contenu : ce qu'il voit, et ce qu'il refuse de laisser passer
    assert witness_hits(visible(plein), ["Ложная дилемма", "Нет такого"]) == \
        {"Ложная дилемма": 1}, "un seul nom present attendu"
    assert witness_hits(visible(mutant), ["Ложная дилемма"]) == {}, "aucun nom attendu"
    assert check_witness("fr", {"Faux dilemme": 1}, ["Faux dilemme", "Homme de paille"]) is None, \
        "un temoin qui voit ne doit rien signaler"
    ligne = check_witness("fa", {}, ["آدم پوشالی", "دوگانه کاذب"])
    assert ligne and "temoin aveugle en fa" in ligne, "temoin aveugle : ligne nommee attendue"
    ligne = check_witness("fa", {"آدم پوشالی": 1}, ["آدم پوشالی"], 404)
    assert ligne and "404" in ligne, "temoin indisponible : le statut doit etre nomme"

    # temoins du corpus : lus dans le CSV, un par chemin, aucun vide
    witness = load_witnesses()
    assert sorted(witness) == sorted(LANGS), "un jeu de temoins par langue"
    assert all(len(witness[l]) == len(WITNESS_PATHS) for l in LANGS), \
        "chaque langue doit rendre un nom par chemin temoin"
    assert all(name for names in witness.values() for name in names), "aucun nom vide"

    # mutants de corpus : cellule manquante, puis chemin manquant => refus nomme
    tmpdir = tempfile.mkdtemp(prefix="sondes-131-")
    chemin = os.path.join(tmpdir, "taxonomie.csv")
    entete = "path,text_fr,text_en,text_ru,text_pt,text_es,text_ar,text_fa,text_zh\n"
    try:
        with io.open(chemin, "w", encoding="utf-8", newline="") as fh:
            fh.write(entete)
            fh.write("%s,Faux dilemme,False dilemma,Ложная дилемма,Falso dilema,Falso dilema,"
                     "مغالطة ثنائية زائفة,دوگانه کاذب,错误二择一谬误\n" % WITNESS_PATHS[0])
            fh.write("%s,Homme de paille,Straw man,,,,,,\n" % WITNESS_PATHS[1])
        try:
            load_witnesses(chemin)
            raise AssertionError("un CSV aux cellules vides doit etre refuse")
        except ValueError as e:
            assert "text_<lang> vide" in str(e), "refus nominal attendu, vu : %s" % e

        with io.open(chemin, "w", encoding="utf-8", newline="") as fh:
            fh.write(entete)
            fh.write("%s,Faux dilemme,False dilemma,Ложная дилемма,Falso dilema,Falso dilema,"
                     "مغالطة ثنائية زائفة,دوگانه کاذب,错误二择一谬误\n" % WITNESS_PATHS[0])
        try:
            load_witnesses(chemin)
            raise AssertionError("un CSV auquel il manque un chemin doit etre refuse")
        except ValueError as e:
            assert "introuvable" in str(e), "refus nominal attendu, vu : %s" % e
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # chemin COMPLET : une page positive sans nom fait echouer la sonde, la meme page
    # avec le nom ne signale rien (mutant « temoin aveugle »).
    temoins = {lang: ["TEMOIN-%s" % lang] for lang in LANGS}

    def get_aveugle(url, timeout=45):
        return 200, url, "<html><body><ul><li>menu</li></ul></body></html>"

    def get_pleine(url, timeout=45):
        lang = url.rsplit("fallacies_", 1)[-1].split(".html")[0]
        return 200, url, "<html><body><p>TEMOIN-%s</p></body></html>" % lang

    del FAILURES[:]
    mode_explorer("https://exemple.test", [], temoins, fetch=get_aveugle, quiet=True)
    assert len(FAILURES) == len(LANGS), "un echec nomme par langue attendu"
    assert any("temoin aveugle en fa" in ligne for ligne in FAILURES), \
        "la ligne d'echec doit nommer la langue"
    del FAILURES[:]
    mode_explorer("https://exemple.test", [], temoins, fetch=get_pleine, quiet=True)
    assert FAILURES == [], "aucune defaillance quand le temoin voit son nom"

    # mutant : une page temoin en 404 doit produire la ligne « temoin positif
    # indisponible » PAR LE CHEMIN COMPLET (mode_explorer), pas seulement quand
    # check_witness est appele directement.
    def get_404(url, timeout=45):
        return 404, url, "<html><body>404</body></html>"

    del FAILURES[:]
    mode_explorer("https://exemple.test", [], temoins, fetch=get_404, quiet=True)
    assert len(FAILURES) == len(LANGS), \
        "un echec par langue attendu sur une page temoin en 404 (%d)" % len(FAILURES)
    assert all("temoin positif indisponible" in ligne for ligne in FAILURES), \
        "le statut 404 doit produire la ligne « temoin positif indisponible »"

    # mode hreflang : une page qui porte la chaine `hreflang` hors <link
    # rel=alternate> n'est PAS concordante : la ligne est nommee et la sonde echoue.
    def get_non_concordant(url, timeout=45):
        return 200, url, ('<html><head><script>var marqueur = "hreflang";</script>'
                          '</head><body>page</body></html>')

    del FAILURES[:]
    mode_hreflang("https://exemple.test", [], fetch=get_non_concordant, quiet=True)
    assert len(FAILURES) == len(LANGS) * len(ROUTES), \
        "une non-concordance par page doit etre signalee (%d)" % len(FAILURES)
    assert all("instruments non concordants en" in ligne for ligne in FAILURES), \
        "la ligne doit nommer l'instrument en echec"
    assert any("brut=1" in ligne and "elements=0" in ligne for ligne in FAILURES), \
        "la ligne doit porter les trois compteurs"

    # la ligne d'echec est RENDUE sur stdout (prefixe `ECHEC|`)
    tampon = io.StringIO()
    ancien_stdout = sys.stdout
    del FAILURES[:]
    try:
        sys.stdout = tampon
        mode_hreflang("https://exemple.test", [], fetch=get_non_concordant, quiet=False)
    finally:
        sys.stdout = ancien_stdout
    rendu = tampon.getvalue()
    assert "ECHEC|instruments non concordants en" in rendu, \
        "la ligne d'echec doit etre rendue sur stdout"
    assert FAILURES, "les echecs doivent rester consignes"

    # `main()` rend 2 quand une mesure n'est pas rendue, et 0 quand elle l'est.
    # C'est le SEUL endroit qui decide du code de sortie : sans ce cas, une
    # regression qui le rendsrait 0 passerait le self-test.
    tmpdir2 = tempfile.mkdtemp(prefix="sondes-131-main-")
    csv_main = os.path.join(tmpdir2, "temoins.csv")
    noms = {lang: ["NOM-%s-%d" % (lang, i) for i in range(len(WITNESS_PATHS))]
            for lang in LANGS}
    try:
        with io.open(csv_main, "w", encoding="utf-8", newline="") as fh:
            fh.write("path,text_fr,text_en,text_ru,text_pt,text_es,text_ar,text_fa,text_zh\n")
            for i, p in enumerate(WITNESS_PATHS):
                fh.write("%s,%s\n" % (p, ",".join(noms[lang][i] for lang in LANGS)))

        def get_sans_nom(url, timeout=45):
            return 200, url, "<html><body><ul><li>menu</li></ul></body></html>"

        def get_avec_nom(url, timeout=45):
            m = re.search(r"/fallacies_([a-z]{2})\.html", url)
            corps = " ".join(noms[m.group(1)]) if m else "menu"
            return 200, url, "<html><body><ul><li>%s</li></ul></body></html>" % corps

        global get
        sauvegarde = get
        ancien_stdout = sys.stdout
        try:
            # la sortie de main() est capturee : le self-test ne doit pas laisser
            # trainer des lignes `ECHEC|` qui ressembleraient a une panne reelle
            sys.stdout = io.StringIO()
            get = get_sans_nom
            del FAILURES[:]
            rc = main(["--mode", "explorer", "--base", "https://exemple.test",
                       "--csv", csv_main])
            assert rc == 2, "main() doit rendre 2 quand une mesure n'est pas rendue (%s)" % rc
            assert FAILURES, "des echecs doivent etre consignes"

            get = get_non_concordant
            del FAILURES[:]
            rc = main(["--mode", "hreflang", "--base", "https://exemple.test"])
            assert rc == 2, \
                "main() doit rendre 2 quand les instruments ne concordent pas (%s)" % rc

            get = get_avec_nom
            del FAILURES[:]
            rc = main(["--mode", "explorer", "--base", "https://exemple.test",
                       "--csv", csv_main])
            assert rc == 0, "main() doit rendre 0 quand tout est mesure avec temoin (%s)" % rc
            assert FAILURES == [], "aucune defaillance dans le cas nominal"
        finally:
            sys.stdout = ancien_stdout
            get = sauvegarde
    finally:
        shutil.rmtree(tmpdir2, ignore_errors=True)

    print("self-test : %d assertions, toutes vertes"
          % inspect.getsource(self_test).count("assert "))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sondes P23-54 (#131) — lecture seule.")
    ap.add_argument("--base", default=DEFAULT_BASE, help="base du site public")
    ap.add_argument("--mode", default="all",
                    choices=["all", "i18n", "hreflang", "explorer", "shop", "headers", "self-test"])
    ap.add_argument("--self-test", action="store_true",
                    help="equivalent a --mode self-test (hors reseau)")
    ap.add_argument("--json", dest="json_path", default="", help="fichier de sortie JSON")
    ap.add_argument("--csv", default="", help="corpus des noms temoins (defaut : celui du depot)")
    args = ap.parse_args(argv)

    if args.mode == "self-test" or args.self_test:
        return self_test()

    out = []
    del FAILURES[:]
    modes =["i18n", "hreflang", "explorer", "shop", "headers"] if args.mode == "all" else [args.mode]
    witnesses = {}
    if "explorer" in modes:
        try:
            witnesses = load_witnesses(args.csv or None)
        except (IOError, OSError, ValueError) as e:
            fail("temoins indisponibles : %s -- mode explorer non execute" % e)
            modes = [m for m in modes if m != "explorer"]
    for m in modes:
        print("=== mode %s ===" % m)
        if m == "explorer":
            mode_explorer(args.base, out, witnesses)
        else:
            {"i18n": mode_i18n, "hreflang": mode_hreflang,
             "shop": mode_shop, "headers": mode_headers}[m](args.base, out)
    if args.json_path:
        with io.open(args.json_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"mesures": out}, fh, ensure_ascii=False, indent=1)
        print("ecrit : %s" % args.json_path)
    if FAILURES:
        print("RESULT|%d echec(s) : mesure non rendue" % len(FAILURES))
        return 2
    print("RESULT|OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
