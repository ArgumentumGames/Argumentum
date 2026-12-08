#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recette des 7 articles d'Actus (#2174-2180, epic #2173) — LECTURE SEULE, GET uniquement.

Aucune ecriture, aucun formulaire, aucun login, aucun cookie. Les sept articles sont
demandes dans les HUIT langues : 56 pages de detail, plus les 16 pages de liste
(pages 1 et 2 de chaque langue).

CE QUE CHAQUE CONSTAT MESURE (marqueurs STRUCTURELS, jamais un libelle traduit) :

  liste      — chaque langue liste les 7 articles (href `<liste>/details/<slug>` reellement
               servis sur les pages 1 et 2). Un article absent de la liste est nomme.
  statut     — la page de detail repond 200, sans redirection (URL finale == URL demandee).
  culture    — `<html lang>` est la culture attendue de la langue ; `dir` coherents.
  bloc       — le bloc article `app-news5-detail` existe, porte un titre (`h2`) et un
               corps d'au moins MIN_BODY_CHARS caracteres.
  langue-corps— le corps est dans la langue demandee : ecriture dominante attendue
               (cyrillique, arabe, ideogrammes) et, pour les langues latines, un corps
               DIFFERENT du corps francais du meme article (un corps identique = repli FR).
  image      — une URL `raw.githubusercontent.com/.../docs/publication/articles/illustrations/`
               est servie, identique a celle du francais pour le meme article, et
               repond 200 avec un type image/*.
  sources    — un lien `github.com/<proprietaire>/<depot>/blob/<commit ou branche>/` est
               present, et l'ENSEMBLE de ces liens est le meme dans les 8 langues d'un
               article. La reference est lue telle quelle (commit hexadecimal OU nom de
               branche ou d'etiquette) : la convention #2402 pointe sur `main`, un
               commit epingle n'est plus la regle. Seules les formes `blob/` comptent :
               un lien `tree/` n'est pas une source. La reference PARTICIPE a la
               comparaison entre langues (fr `main`, en `master` -> ECHEC).
               Le depot N'EST PAS presuppose : les articles 3, 4, 5 et 6 citent d'autres
               depots (jsboige/CoursIA, jsboigeEpita/2025-Epita-Intelligence-Symbolique).
  marqueur   — aucun residu markdown dans le texte du bloc ("](", "**", "##", backtick).

Deux ECARTS sont rapportes a part, sans faire echouer la recette (sauf `--strict`) :
  onglet-colle — `<title>` = « <date> - <titre> » suivi du libelle de la page SANS
               separateur (mesure en production le 29/11 : « …reproductibleActus | Argumentum »).
  prefixe-fr   — `/<fr>/Actus` ne repond pas 200 alors que le francais est servi sans
               prefixe (`/actus`). Information : ce n'est pas un chemin que le site
               annonce.

GARDES (un OK n'est rendu que si le constat a pu etre fait) : une page non lue, un
bloc absent ou une erreur reseau rend ERREUR, jamais OK. Un controle inverse est
embarque et JOUE a chaque passage : un slug inexistant doit rendre 404 — s'il rend
200, l'instrument ne voit pas un echec et la recette rend le code 2.

Verdicts : OK / ECHEC (defaut vu) / ERREUR (constat impossible) / ECART (cosmetique).
Code de sortie : 0 = aucun ECHEC ni ERREUR ; 1 = au moins un ECHEC ou ERREUR ;
2 = erreur d'instrument (dont controle inverse non vu).

Usage :
    python docs/dnn-localization/2173-recette-articles-production.py --env prod
    python docs/dnn-localization/2173-recette-articles-production.py --env preprod --strict
    python docs/dnn-localization/2173-recette-articles-production.py --self-test
"""

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request

ENVS = {
    "prod": "https://www.argumentum.games",
    "preprod": "https://dnn.argumentum.myia.io",
}

# Les 8 langues : prefixe du chemin, culture attendue, ecriture attendue du corps.
# Le francais est servi SANS prefixe, sur `/actus` (forme mesuree sur le servi).
LANGS = [
    ("fr", "", "fr-FR", "latin"),
    ("en", "en", "en-US", "latin"),
    ("ru", "ru", "ru-RU", "cyrillic"),
    ("pt", "pt", "pt-BR", "latin"),
    ("es", "es", "es-ES", "latin"),
    ("ar", "ar", "ar-SA", "arabic"),
    ("fa", "fa", "fa-IR", "arabic"),
    ("zh", "zh", "zh-CN", "cjk"),
]

# Les 7 articles (#2174-2180), par leur cle d'URL — slugs servis en production le 29/11.
ARTICLES = [
    ("A1", "#2174", "argumentum-du-jeu-de-cartes-au-depot-reproductible"),
    ("A2", "#2175", "chaque-sophisme-a-sa-place-l-ontologie-d-argumentum-et-le-format-aif"),
    ("A3", "#2176", "la-descente-guidee-dans-l-arbre-le-plugin-argumentum-du-projet-epita"),
    ("A4", "#2177", "des-carnets-de-cours-lisent-le-jeu-argumentum-dans-coursia"),
    ("A5", "#2178", "sophismes-x-scenarios-le-jeu-comme-jeu-de-donnees"),
    ("A6", "#2179", "la-dette-d-irreversibilite-du-discours-une-prediction-posee-sur-le-corpus-d-argumentum"),
    ("A7", "#2180", "le-site-argumentum-en-huit-langues"),
]

LISTING_PAGES = 2          # ItemsInPage = 10, 12 items : page 1 (10) + page 2 (2)
MIN_BODY_CHARS = 400
RESIDUE = ("](", "**", "##", "`")
ILL_RE = re.compile(r"https://raw\.githubusercontent\.com/[^\"'\s<>]*?/docs/publication/"
                    r"articles/illustrations/[^\"'\s<>]*")
# La reference est lue telle quelle : un commit hexadecimal OU un nom de branche ou
# d'etiquette (la convention #2402 pointe sur `main`). Un seul segment, pas de `/`.
SRC_RE = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/blob/"
                     r"([0-9a-f]{8,40}|[A-Za-z0-9][A-Za-z0-9._-]*)/")
# Guillemets doubles OU simples : la forme servee n'est pas presupposee.
DETAIL_RE = re.compile(r"href=([\"'])([^\"']*?/details/([^\"'/?#]+))\1", re.I)
FA_ONLY = "پچژگکی"   # پ چ ژ گ ک ی — formes persanes
UA = "argumentum-recette-readonly/1.0"


# --- fonctions pures : eprouvees hors ligne par tools/test_2173-recette-articles-production.py

def listing_path(prefix, page):
    """Chemin de la page de liste d'une langue. FR : `/actus` (page 1), `/Actus/page/2`."""
    if not prefix:
        return "/actus" if page == 1 else "/Actus/page/%d" % page
    return "/%s/Actus%s" % (prefix, "" if page == 1 else "/page/%d" % page)


def detail_path(prefix, slug):
    """Chemin de la page de detail, dans la forme que le site annonce pour la langue."""
    return "/actus/details/%s" % slug if not prefix else "/%s/Actus/details/%s" % (prefix, slug)


def clean(fragment):
    """Texte d'un fragment HTML : balises retirees, entites decodees, espaces reduits."""
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def prose_text(block):
    """Le texte PROSE du bloc : ce que `clean` rend, moins les elements de code
    (`<code>`, `<pre>`) — identifiants de commit et chemins, toujours latins."""
    return clean(re.sub(r"(?is)<(code|pre)[^>]*>.*?</\1>", " ", block))


def article_block(page_html):
    """Le bloc article, du marqueur `app-news5-detail` jusqu'a la fin du module.
    Aucun marqueur -> None : l'appelant rend ERREUR, jamais OK."""
    start = page_html.find("app-news5-detail")
    if start < 0:
        return None
    # Le marqueur est une VALEUR de classe : remonter a la balise qui la porte, sinon
    # le texte du bloc commence par « app-news5-detail » et le titre n'est plus en tete.
    start = page_html.rfind("<", 0, start)
    end = page_html.find("End_Module", start)
    if end < 0:
        end = page_html.find("DnnModule", start + 20)
    return page_html[start:end if end > 0 else len(page_html)]


def page_culture(page_html):
    """(lang, dir) de la balise <html>, guillemets doubles OU simples."""
    tag = re.search(r"<html[^>]*>", page_html, flags=re.I)
    if not tag:
        return None, None
    found = []
    for name in ("lang", "dir"):
        match = re.search(r"\b%s=([\"'])([^\"']*)\1" % name, tag.group(0), flags=re.I)
        found.append(match.group(2) if match else None)
    return tuple(found)


def script_counts(text):
    counts = {"latin": 0, "cyrillic": 0, "arabic": 0, "cjk": 0}
    for ch in text:
        code = ord(ch)
        if 0x0400 <= code <= 0x04FF:
            counts["cyrillic"] += 1
        elif 0x0600 <= code <= 0x06FF or 0x0750 <= code <= 0x077F:
            counts["arabic"] += 1
        elif 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF:
            counts["cjk"] += 1
        elif ch.isalpha() and code < 0x250:
            counts["latin"] += 1
    return counts


def body_language_verdict(body_text, expected_script, is_fa):
    """None si le corps est dans l'ecriture attendue, sinon la raison de l'ECHEC."""
    counts = script_counts(body_text)
    letters = sum(counts.values())
    if letters < MIN_BODY_CHARS:
        return "corps trop court pour juger l'ecriture (%d lettres)" % letters
    if counts[expected_script] * 100 < letters * 60:
        return "ecriture dominante %r, attendue %r (%s)" % (
            max(counts, key=counts.get), expected_script, counts)
    if expected_script == "arabic":
        persan = sum(1 for ch in body_text if ch in FA_ONLY)
        if is_fa and persan == 0:
            return "ecriture arabe sans aucune lettre persane (%s)" % counts
        if not is_fa and persan * 100 >= letters * 5:
            return "ecriture arabe a %d lettres persanes : corps fa sous une page ar" % persan
    return None


def title_tag_glued(page_html, article_title):
    """True si `<title>` porte le titre de l'article COLLE au libelle qui le suit
    (aucun separateur entre les deux). False s'il est absent ou correctement separe."""
    match = re.search(r"<title>(.*?)</title>", page_html, flags=re.I | re.S)
    title = clean(match.group(1)) if match else ""
    if not article_title or article_title not in title:
        return False
    after = title[title.index(article_title) + len(article_title):]
    return bool(after) and after[0] not in " –—-|·:"


def listed_slugs(listing_html_pages):
    """Slugs des liens de detail REELLEMENT servis par les pages de liste."""
    found = []
    for page in listing_html_pages:
        for match in DETAIL_RE.finditer(page or ""):
            slug = match.group(3)
            if slug not in found:
                found.append(slug)
    return found


# --- acces reseau : la SEULE fonction qui parle au site ; remplacee par un faux dans le test

def fetch(url, timeout):
    """GET seul. Rend (statut, url_finale, en-tetes, octets). Une erreur reseau leve."""
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.geturl(), dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.geturl(), dict(exc.headers or {}), exc.read()


def self_test():
    """Controle inverse des detecteurs : chaque defaut est fabrique, puis exige comme vu."""
    cases = []
    ok_page = ("<html lang='en-US'><head><title>11/3/2026 - Titre News | Argumentum</title></head><body>"
               "<div class='app-news5 app-news5-detail'><h2>Titre</h2><p>%s</p>"
               "<p><a href='https://github.com/jsboige/CoursIA/blob/7eea21ebefe/README.md'>src</a></p>"
               "<img src='https://raw.githubusercontent.com/o/r/abc/docs/publication/articles/illustrations/1a.png'>"
               "</div><!-- End_Module[588] --></body></html>")
    cases.append(("bloc present", article_block(ok_page) is not None))
    cases.append(("titre extrait", clean(re.search(r"<h2[^>]*>(.*?)</h2>", article_block(ok_page), re.S).group(1)) == "Titre"))
    cases.append(("sources : autre depot vu", SRC_RE.search(article_block(ok_page)) is not None))
    cases.append(("sources : commit lu tel quel", SRC_RE.findall(article_block(ok_page))
                  == [("jsboige", "CoursIA", "7eea21ebefe")]))
    cases.append(("sources : lien de branche vu", SRC_RE.findall(article_block(
        ok_page.replace("7eea21ebefe", "main"))) == [("jsboige", "CoursIA", "main")]))
    cases.append(("sources : lien tree/ non vu", SRC_RE.search(article_block(
        ok_page.replace("/blob/", "/tree/"))) is None))
    cases.append(("image : url extraite", ILL_RE.search(article_block(ok_page)) is not None))
    cases.append(("culture lue (guillemets simples)", page_culture(ok_page) == ("en-US", None)))
    cases.append(("culture lue (guillemets doubles)", page_culture(ok_page.replace("'", '"')) == ("en-US", None)))
    cases.append(("culture : balise absente", page_culture("<html><body>") == (None, None)))
    cases.append(("onglet separe : non colle", title_tag_glued(ok_page, "Titre") is False))
    glued = ok_page.replace("Titre News |", "TitreNews |")
    cases.append(("onglet colle : vu", title_tag_glued(glued, "Titre") is True))
    cases.append(("bloc absent", article_block("<html><body>x</body></html>") is None))
    latin = " ".join(["word"] * 200)
    cases.append(("corps latin attendu latin : OK", body_language_verdict(latin, "latin", False) is None))
    cases.append(("corps latin attendu cyrillique : vu", body_language_verdict(latin, "cyrillic", False) is not None))
    cyr = " ".join([u"слово"] * 200)
    cases.append(("corps cyrillique attendu cyrillique : OK", body_language_verdict(cyr, "cyrillic", False) is None))
    fa = " ".join([u"پاکگژچی"] * 100)
    ar = " ".join([u"العربية"] * 100)
    cases.append(("corps persan attendu fa : OK", body_language_verdict(fa, "arabic", True) is None))
    cases.append(("corps arabe attendu fa : vu", body_language_verdict(ar, "arabic", True) is not None))
    cases.append(("corps persan attendu ar : vu", body_language_verdict(fa, "arabic", False) is not None))
    cases.append(("corps trop court : non jugeable", body_language_verdict("court", "latin", False) is not None))
    cases.append(("residu markdown vu", [m for m in RESIDUE if m in clean("<p>du **gras** et `code`</p>")] == ["**", "`"]))
    cases.append(("prose sans elements de code", prose_text("<p>a</p><code>33f25e82 Cards/x.csv</code>") == "a"))
    listing = ("<div class=\"app-news5-item\"><a href=\"/en/Actus/details/a-one\">x</a></div>"
               "<div class=\"app-news5-item\"><a href=\"/en/Actus/details/b-two\">y</a></div>")
    cases.append(("slugs listes", listed_slugs([listing, None]) == ["a-one", "b-two"]))
    cases.append(("chemins FR sans prefixe", listing_path("", 1) == "/actus" and detail_path("", "s") == "/actus/details/s"))
    cases.append(("chemins EN", listing_path("en", 2) == "/en/Actus/page/2" and detail_path("en", "s") == "/en/Actus/details/s"))
    unseen = [name for name, seen in cases if not seen]
    for name, seen in cases:
        print("  %-42s %s" % (name, "vu" if seen else "NON VU"))
    print("self-test : %d/%d vus" % (len(cases) - len(unseen), len(cases)))
    return 0 if not unseen else 2


def run(base, timeout, strict=False, out=None):
    """La recette entiere sur un environnement. Rend (constats, code_de_sortie)."""
    rows = []          # dicts : lang, article, constat, verdict, detail
    image_cache = {}
    fr_bodies = {}
    fr_images = {}
    fr_sources = {}

    def note(lang, code, constat, verdict, detail=""):
        rows.append({"lang": lang, "article": code, "constat": constat,
                     "verdict": verdict, "detail": detail})

    def get(url):
        try:
            return fetch(url, timeout)
        except Exception as exc:  # noqa: BLE001 - une erreur reseau est un constat ERREUR
            return None, url, {}, b""

    # 1. controle inverse, avant tout verdict : l'instrument voit-il un echec ?
    probe = base + detail_path("en", "controle-inverse-slug-inexistant")
    status, final, _h, body = get(probe)
    inverse_ok = status == 404
    if not inverse_ok:
        note("instrument", "-", "controle inverse (slug inexistant doit rendre 404)", "ERREUR",
             "statut %s, %d octets" % (status, len(body)))
        return rows, 2

    # 2. pages de detail : les 56
    for prefix_lang, prefix, culture, script in LANGS:
        is_fa = prefix_lang == "fa"
        for code, _issue, slug in ARTICLES:
            url = base + detail_path(prefix, slug)
            status, final, _h, body = get(url)
            if status is None:
                note(prefix_lang, code, "statut", "ERREUR", "non lu (%s)" % url)
                continue
            if status != 200:
                note(prefix_lang, code, "statut", "ECHEC", "%s (URL demandee)" % status)
                continue
            if final != url:
                note(prefix_lang, code, "statut", "ECHEC", "redirige vers %s" % final)
            page = body.decode("utf-8", errors="replace")
            served_culture, direction = page_culture(page)
            if served_culture != culture:
                note(prefix_lang, code, "culture", "ECHEC", "servi %r, attendu %r" % (served_culture, culture))
            else:
                note(prefix_lang, code, "culture", "OK", "lang=%s dir=%s" % (served_culture, direction))
            block = article_block(page)
            if block is None:
                note(prefix_lang, code, "bloc", "ERREUR", "bloc article absent")
                continue
            head = re.search(r"<h2[^>]*>(.*?)</h2>", block, flags=re.S)
            title = clean(head.group(1)) if head else ""
            text = clean(block)
            if not title or len(text) < MIN_BODY_CHARS:
                note(prefix_lang, code, "bloc", "ECHEC", "titre=%r, corps=%d caracteres" % (title[:40], len(text)))
            else:
                note(prefix_lang, code, "bloc", "OK", "%d caracteres" % len(text))
            prose = prose_text(block)
            body = prose[len(title):].strip() if title and prose.startswith(title) else prose
            if prefix_lang == "fr":
                fr_bodies[code] = body
            reason = body_language_verdict(prose, script, is_fa)
            if reason:
                note(prefix_lang, code, "langue-corps", "ECHEC", reason)
            elif prefix_lang != "fr" and fr_bodies.get(code) == body:
                note(prefix_lang, code, "langue-corps", "ECHEC", "corps identique au francais (repli)")
            else:
                note(prefix_lang, code, "langue-corps", "OK")
            ill = ILL_RE.search(block)
            if not ill:
                note(prefix_lang, code, "image", "ECHEC", "aucune URL d'illustration dans le bloc")
            else:
                ill_url = html.unescape(ill.group(0))        # `&amp;` -> `&` dans la requete
                ill_key = ill_url.split("?")[0]              # l'image se juge sans sa requete
                if prefix_lang == "fr":
                    fr_images[code] = ill_key
                same = ill_key == fr_images.get(code, ill_key) if prefix_lang != "fr" else True
                if ill_url not in image_cache:
                    ist, _f, ih, ib = get(ill_url)
                    image_cache[ill_url] = (ist, ih.get("Content-Type"), len(ib))
                ist, ctype, nbytes = image_cache[ill_url]
                if ist == 200 and (ctype or "").startswith("image/") and same:
                    note(prefix_lang, code, "image", "OK", "%s, %d octets" % (ctype, nbytes))
                else:
                    note(prefix_lang, code, "image", "ECHEC", "statut %s, type %s, %d octets%s" % (
                        ist, ctype, nbytes, "" if same else ", image differente du francais"))
            srcs = sorted(set("%s/%s @ %s" % s for s in SRC_RE.findall(block)))
            if not srcs:
                note(prefix_lang, code, "sources", "ECHEC", "aucun lien github.com/<depot>/blob/<commit ou branche>/")
            else:
                if prefix_lang == "fr":
                    fr_sources[code] = srcs
                if prefix_lang != "fr" and srcs != fr_sources.get(code):
                    note(prefix_lang, code, "sources", "ECHEC", "liens differents du francais : %s" % "; ".join(srcs))
                else:
                    note(prefix_lang, code, "sources", "OK", "; ".join(srcs))
            residue = [m for m in RESIDUE if m in text]
            note(prefix_lang, code, "marqueur", "ECHEC" if residue else "OK", ", ".join(residue))
            if title_tag_glued(page, title):
                note(prefix_lang, code, "onglet-colle", "ECART", clean(re.search(
                    r"<title>(.*?)</title>", page, flags=re.S).group(1))[:90])

    # 3. listes : les 7 articles sont-ils listes dans chaque langue ?
    for prefix_lang, prefix, _culture, _script in LANGS:
        pages, statuses = [], []
        for page_no in range(1, LISTING_PAGES + 1):
            status, _final, _h, body = get(base + listing_path(prefix, page_no))
            statuses.append(status)
            pages.append(body.decode("utf-8", errors="replace") if status == 200 else None)
        if any(s != 200 for s in statuses):
            note(prefix_lang, "-", "liste", "ERREUR", "statuts %s" % statuses)
            continue
        served = listed_slugs(pages)
        missing = [slug for _c, _i, slug in ARTICLES if slug not in served]
        note(prefix_lang, "-", "liste", "ECHEC" if missing else "OK",
             "absent(s) : %s" % ", ".join(missing) if missing else "%d articles listes" % len(ARTICLES))

    # 4. information : le prefixe /fr/ n'est pas un chemin annonce par le site
    status, _f, _h, body = get(base + "/fr/Actus")
    if status == 200:
        note("fr", "-", "prefixe-fr", "OK", "/fr/Actus repond 200")
    else:
        note("fr", "-", "prefixe-fr", "ECART", "/fr/Actus repond %s ; le francais est servi sur /actus" % status)

    failed = [r for r in rows if r["verdict"] in ("ECHEC", "ERREUR")]
    gaps = [r for r in rows if r["verdict"] == "ECART"]
    if strict and gaps:
        for row in gaps:
            row["verdict"] = "ECHEC"
        failed = failed + gaps
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump({"base": base, "rows": rows}, handle, ensure_ascii=False, indent=1)
    return rows, (1 if failed else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env", choices=["prod", "preprod", "both"], default="prod")
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--strict", action="store_true",
                        help="les ecarts cosmetiques font echouer la recette (code 1)")
    parser.add_argument("--out", help="ecrire les constats en JSON dans ce fichier")
    parser.add_argument("--self-test", action="store_true", help="controle inverse puis sortie")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(self_test())
    names = ["prod", "preprod"] if args.env == "both" else [args.env]
    code = 0
    for name in names:
        print("===== %s — %s =====" % (name.upper(), ENVS[name]))
        rows, run_code = run(ENVS[name], args.timeout, strict=args.strict,
                             out=(args.out if args.env != "both" else None))
        for row in rows:
            if row["verdict"] != "OK":
                print("%-7s %-3s %-12s %-7s %s" % (row["lang"], row["article"], row["constat"],
                                                  row["verdict"], row["detail"]))
        tally = {}
        for row in rows:
            tally[row["verdict"]] = tally.get(row["verdict"], 0) + 1
        print("constats : %s" % ", ".join("%s=%d" % (k, tally[k]) for k in sorted(tally)))
        code = max(code, run_code)
        print("code de sortie : %d" % run_code)
    sys.exit(code)


if __name__ == "__main__":
    main()
