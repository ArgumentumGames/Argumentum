#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Liens servis vers un préfixe `/fr/` (#2173, P24-75) — LECTURE SEULE, GET uniquement.

Aucune écriture, aucun formulaire, aucun login, aucun cookie. Le français du site est
servi SANS préfixe (`/actus`) ; une adresse en `/fr/…` ne répond pas (404, mesuré le
29/11 par la recette P23-50). Ce n'est un défaut que si une page SERVIE porte un lien
vers une telle adresse : le visiteur qui le suit prend le 404. L'inventaire répond à
cette question.

PERIMETRE (construit comme `tools/131-p23-66-origines-csp.py`) :
  routes    — les 8 langues × 5 routes du bilan P23-54 (`/`, `/Argumentation`,
              `/Règles`, `/Téléchargements`, `/Amis`) : 40 pages ;
  article   — un article d'Actus par langue : le premier lien de détail que sert la
              liste de cette langue. Si la liste n'en sert aucun (cas de `fa` relevé le
              04/12, P23-78), l'article 7 est reconstruit depuis son slug et la mesure
              est marquée `dérivée` : ce n'est pas la liste qui l'a fournie ;
  liste     — les 8 pages `/Actus` elles-mêmes : hors grain, elles servent le même
              bandeau ; comptées à part.
  erreur    — HORS périmètre du grain, lues en plus : la page que sert le site pour une
              adresse inexistante (celle que voit le visiteur qui a suivi un mauvais
              lien), puis pour chacun des 7 jumeaux `/fr/…` et pour chaque adresse visée
              par un lien `/fr/` servi. Redirections NON suivies : leur statut est lu.
              Un lien `/fr/` porté par une page d'erreur compte dans la mesure.

CE QUE CHAQUE CONSTAT MESURE (marqueurs STRUCTURELS, jamais un libellé traduit) :
  page      — statut 200, `<html lang>` = culture attendue de la langue.
  href      — TOUS les attributs `href` de la page (`<a>`, `<link>`, `<area>`…),
              lus par un parseur HTML, résolus contre l'URL de la page — et contre
              `<base href>` s'il y en a un.
  lien-fr   — un `href` du site dont le chemin commence par `/fr` : `/fr`, `/fr/…`.
              Insensible à la casse (`/FR/Actus` compte, la forme servie est gardée).
              C'EST LA MESURE DU GRAIN. Un `/fr-FR/…` (forme culture) et un `/en/fr/…`
              (segment intérieur) ne comptent pas : ils sont rangés à part.
  sélecteur — les liens du sélecteur de langue. Trois détecteurs indépendants : un
              ancêtre dont la classe ou l'id contient « language » ; un attribut
              `hreflang` ; un parent `<li class="nav-xx-yy">`. TEMOIN : pour chacune
              des 7 langues à préfixe, le sélecteur a une entrée vers CE préfixe —
              sinon le sélecteur n'a pas été vu, et le 0 ne vaut rien.
  alternates— chaque `<link rel="alternate" hreflang=…>` et sa cible. TEMOIN : pour
              chacune des 7 langues à préfixe, un alternate de cette langue vise CE
              préfixe.
  brut      — chaque occurrence de `/fr` dans les octets servis, scripts et styles
              compris, rangée par emplacement par un SECOND lecteur (regex, indépendant
              du parseur). Un `/fr` qu'aucun `href` ne porte (script, autre attribut)
              est NOMMÉ, jamais noyé dans un total. Un `/fr` dans l'adresse lue d'un
              lien qui n'est PAS un lien vers `/fr/…` du site — un lien extérieur
              (`https://fr.…`), un segment intérieur (`/en/fr/…`) — est nommé de même :
              chaque occurrence que le second lecteur voit dans un `href` est soit un
              lien servi (listé avec sa page), soit un lien nommé.

GARDES (un OK n'est rendu que si le constat a pu être fait) : une page non lue rend
ERREUR ; un écart entre le nombre de `href=` du texte et le nombre de `href` lus par
le parseur rend la page ERREUR — le 0 serait alors celui d'un instrument aveugle. Le
second lecteur ne retient que le balisage servi : un `href=` commenté ou écrit dans un
script ou un style n'est pas un lien et ne fait aucun écart. Une page d'erreur est
conclue par son seul statut quand il n'est ni 200 ni 404, et un 404 sans corps est
concluant : il n'y a rien à lire.

CONTROLE INVERSE, JOUE A CHAQUE PASSAGE : dans la première page lue, un lien
`/fr/Actus` est fabriqué, la page est relue par le même parseur, et le lien doit être
vu — un de plus, pas zéro. Sinon la sortie est 2, sans conclusion.

PLAN DU SITE (hors périmètre du grain, INFORMATION : il ne change pas le code de
sortie) : `/sitemap.aspx`, ses adresses `<loc>`, et celles d'entre elles qui sont en
`/fr/`. Non lu (statut autre que 200, zéro adresse) : dit « NON LU », jamais « 0 ».

Verdicts : OK — aucun lien `/fr/` servi / AU MOINS UN LIEN `/fr/` SERVI — le bloc des
adresses sondées dit alors, pour chacune, si elle répond 200 (information) ou 404
(défaut) / ERREUR — l'inventaire ne conclut pas.
Code de sortie : 0 = inventaire fait, aucun lien `/fr/` servi (ni par une page du
périmètre, ni par une page d'erreur) ; 1 = au moins un lien `/fr/` servi ; 2 = erreur
d'instrument (dont contrôle inverse non vu).

Usage :
    python -I tools/2173-fr-prefix-links.py --env prod
    python -I tools/2173-fr-prefix-links.py --env prod --out constats.json --save-dir <dossier neuf>
    python -I tools/2173-fr-prefix-links.py --self-test
    python tools/test_2173-fr-prefix-links.py        (le contrat : défauts fabriqués, source muté)
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from html import unescape
from html.parser import HTMLParser
import urllib.error
import urllib.parse
import urllib.request

ENVS = {
    "prod": "https://www.argumentum.games",
    "preprod": "https://dnn.argumentum.myia.io",
}

# Les 8 langues, dans l'ordre du bilan P23-54. Le français est servi SANS préfixe.
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR", "es": "es-ES",
            "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
PREFIXED = [lang for lang in LANGS if lang != "fr"]
# Les 5 routes du bilan P23-54 (tools/131-p23-54-sondes.py, ROUTES).
ROUTES = ["/", "/Argumentation", "/Règles", "/Téléchargements", "/Amis"]
# L'article 7 (#2180) : secours quand la liste d'une langue ne sert aucun lien de détail.
FALLBACK_SLUG = "le-site-argumentum-en-huit-langues"
# Hors périmètre du grain, mesurés en plus. Une adresse inexistante : la page que le site
# sert alors est une page servie, elle aussi. Le plan du site : ce qu'un moteur de
# recherche lit.
ERROR_PROBE = "/p24-75-page-inexistante"
SITEMAP_PATH = "/sitemap.aspx"

# Le premier segment du chemin qui désigne le français sous préfixe.
FR_SEGMENT = "fr"
SITE_SUFFIXES = ("argumentum.games", "argumentum.myia.io", "argumentum.myia.org")
NON_WEB = ("javascript:", "mailto:", "tel:", "sms:", "data:", "about:", "vbscript:", "blob:")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}

LANG_CONTAINER = re.compile(r"language", re.I)
NAV_LI = re.compile(r"^nav-[a-z]{2}-[a-z]{2}(?:\s|$)", re.I)
FR_RAW = re.compile(r"/fr(?![A-Za-z0-9_])", re.I)
TAG = re.compile(r"<[a-zA-Z](?:[^>\"']|\"[^\"]*\"|'[^']*')*>")
ATTR = re.compile(r"([A-Za-z_:@][-A-Za-z0-9_:.@]*)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)")
BLOCK = re.compile(r"(?is)<(script|style)\b[^>]*>.*?</\1\s*>")
COMMENT = re.compile(r"(?s)<!--.*?-->")

# Le lien fabriqué pour le contrôle inverse.
INJECTED = '<a id="controle-inverse-p24-75" href="/fr/Actus">contrôle</a>'
UA = "argumentum-liens-prefixe-fr/1.0"
TIMEOUT = 45
PAUSE = 0.3          # seconde entre deux GET : un seul fil, une seule station


def utf8_stdout():
    """Une sortie toujours UTF-8 : les contextes servis peuvent être en cyrillique ou en arabe."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


# --- chemins et classes : fonctions pures, éprouvées hors ligne par le self-test

def page_path(lang, route):
    """Chemin d'une page dans une langue. Le français est servi SANS préfixe."""
    return route if lang == "fr" else "/" + lang + route


def page_url(base, lang, route):
    """URL d'une page ; les routes accentuées sont codées (`/Règles` -> `/R%C3%A8gles`)."""
    return base + urllib.parse.quote(page_path(lang, route), safe="/")


def resolve(root, raw):
    """URL absolue d'une valeur d'attribut, ou (None, la raison de l'absence de cible)."""
    value = (raw or "").strip()
    if value == "":
        return None, "vide"
    lowered = value.lower()
    for scheme in NON_WEB:
        if lowered.startswith(scheme):
            return None, scheme[:-1]
    if value.startswith("#"):
        return None, "ancre"
    return urllib.parse.urljoin(root, value), None


def target_class(url):
    """('interne' | 'externe', premier segment du chemin en minuscules, chemin)."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    internal = any(host == suffix or host.endswith("." + suffix) for suffix in SITE_SUFFIXES)
    segments = parts.path.split("/")
    first = segments[1].lower() if len(segments) > 1 else ""
    return ("interne" if internal else "externe"), first, parts.path


def segment_class(first):
    """La classe du premier segment du chemin : `fr` est la seule qui compte."""
    if first == FR_SEGMENT:
        return FR_SEGMENT
    if first in PREFIXED:
        return "prefixe " + first
    if first == "":
        return "racine"
    if first.startswith("fr-"):
        return "culture " + first
    return "sans prefixe"


# --- premier lecteur : le parseur HTML

class PageParser(HTMLParser):
    """Tous les attributs `href`, et les autres attributs dont la valeur porte `/fr`."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []       # [tag, classes, in_lang] des éléments ouverts
        self.base = None
        self.html_lang = None
        self.hrefs = []       # un dict par attribut `href`
        self.others = []      # un dict par AUTRE attribut portant `/fr`
        self._anchor = None

    def handle_starttag(self, tag, attrs):
        values = {}
        for name, value in attrs:          # attribut répété : le premier gagne (comme un navigateur)
            if name.lower() not in values:
                values[name.lower()] = value
        classes = (values.get("class") or "").split()
        in_lang = (any(LANG_CONTAINER.search(token) for token in classes)
                   or bool(LANG_CONTAINER.search(values.get("id") or ""))
                   or any(frame[2] for frame in self.stack))
        li_classes = next((frame[1] for frame in reversed(self.stack) if frame[0] == "li"), [])
        if tag == "html":
            self.html_lang = values.get("lang")
        if tag == "base" and self.base is None and values.get("href"):
            self.base = values["href"]
        rel = values.get("rel") or ""
        for name, value in values.items():
            if value is None:
                continue
            if name.rsplit(":", 1)[-1] == "href":
                detectors = []
                if in_lang:
                    detectors.append("conteneur")
                if values.get("hreflang"):
                    detectors.append("hreflang")
                if any(NAV_LI.match(token) for token in li_classes):
                    detectors.append("li nav-xx-yy")
                self.hrefs.append({
                    "tag": tag, "raw": value, "rel": rel.lower().split(),
                    "hreflang": values.get("hreflang"), "li_class": " ".join(li_classes),
                    "detectors": detectors})
                if tag == "a" and self._anchor is None:
                    self._anchor = [len(self.hrefs) - 1, []]
            elif FR_RAW.search(value):
                self.others.append({"tag": tag, "attr": name, "raw": value[:120]})
        if tag not in VOID:
            self.stack.append([tag, classes, in_lang])

    def handle_endtag(self, tag):
        if tag == "a" and self._anchor is not None:
            self.hrefs[self._anchor[0]]["text"] = " ".join("".join(self._anchor[1]).split())[:40]
            self._anchor = None
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self._anchor is not None:
            self._anchor[1].append(data)


def raw_accounting(text):
    """Second lecteur (regex), indépendant du parseur : où se trouve chaque `/fr` servi.

    Rend (comptes par emplacement, nombre de `href=` lus, contextes hors `href`).
    Emplacements : `href` (valeur d'un attribut href), `attribut:<nom>`, `balise`
    (dans une balise, hors valeur), `script_style`, `commentaire`, `texte`.
    """
    hidden = [(match.start(), match.end(), kind)
              for kind, pattern in (("script_style", BLOCK), ("commentaire", COMMENT))
              for match in pattern.finditer(text)]
    spans = list(hidden)
    tag_hrefs = 0
    for match in TAG.finditer(text):
        if any(start <= match.start() < end for start, end, _kind in hidden):
            continue      # un commentaire, un script, un style : rien n'y est servi comme balise
        seen = set()
        for attr in ATTR.finditer(match.group(0)):
            name = attr.group(1).lower()
            if name in seen:
                continue
            seen.add(name)
            start, end = match.start() + attr.start(2), match.start() + attr.end(2)
            if name.rsplit(":", 1)[-1] == "href":
                tag_hrefs += 1
                spans.append((start, end, "href"))
            else:
                spans.append((start, end, "attribut:" + name))
        spans.append((match.start(), match.end(), "balise"))
    counts, details = {}, []
    for match in FR_RAW.finditer(text):
        position = match.start()
        kind = "texte"
        for start, end, candidate in spans:
            if start <= position < end:
                kind = candidate
                break
        counts[kind] = counts.get(kind, 0) + 1
        if kind != "href":
            details.append({"kind": kind, "context": text[max(0, position - 50):position + 50].replace("\n", " ")})
    return counts, tag_hrefs, details


def analyse_page(url, text):
    """La mesure d'une page servie (texte UTF-8). Ne parle pas au réseau."""
    parser = PageParser()
    parser.feed(text)
    parser.close()
    root = urllib.parse.urljoin(url, parser.base) if parser.base else url
    counts, tag_hrefs, details = raw_accounting(text)
    links = []
    for item in parser.hrefs:
        row = dict(item)
        row["resolved"], row["reason"] = resolve(root, item["raw"])
        if row["resolved"] is None:
            row["site"], row["class"] = "sans_cible", "sans cible"
        else:
            row["site"], first, _path = target_class(row["resolved"])
            row["class"] = segment_class(first) if row["site"] == "interne" else "externe"
        links.append(row)
    classes = {}
    for row in links:
        if row["site"] == "interne":
            classes[row["class"]] = classes.get(row["class"], 0) + 1
    alternates = [row for row in links
                  if row["tag"] == "link" and "alternate" in row["rel"] and row["hreflang"]]
    selector = [row for row in links if row["tag"] == "a" and row["detectors"]]

    def is_fr_link(row):
        return row["site"] == "interne" and row["class"] == FR_SEGMENT

    # Un `/fr` dans l'adresse LUE d'un lien qui n'est pas un lien vers `/fr/…` du site :
    # nommé — un lien extérieur (`https://fr.…`), un segment intérieur (`/en/fr/…`) —
    # pour que rien de ce que le second lecteur voit ne reste sans nom dans le rapport.
    # Valeur : nombre de ces `/fr`.
    named = {}
    for row in links:
        tokens = len(FR_RAW.findall(row["raw"]))
        if tokens and not is_fr_link(row):
            where = {"externe": "extérieur", "sans_cible": "sans cible"}.get(
                row["site"], "du site, %s" % row["class"])
            key = "%s : %s" % (where, row["raw"][:160])
            named[key] = named.get(key, 0) + tokens
    # Rapprochement des deux lecteurs, sur ce qui compte : chaque `/fr` que le second
    # lecteur voit dans la VALEUR d'un `href`, le parseur l'a aussi lu — soit comme lien
    # vers `/fr/…` du site, soit nommé ci-dessus.
    raw_href = counts.get("href", 0)
    parsed_tokens = sum(len(FR_RAW.findall(row["raw"])) for row in links)
    return {
        "html_lang": parser.html_lang, "base": parser.base,
        "hrefs": len(links), "hrefs_raw": tag_hrefs, "href_gap": tag_hrefs - len(links),
        "internal": sum(1 for row in links if row["site"] == "interne"),
        "external": sum(1 for row in links if row["site"] == "externe"),
        "sans_cible": sum(1 for row in links if row["site"] == "sans_cible"),
        "classes": classes,
        "selector": selector,
        "selector_detectors": sorted({name for row in selector for name in row["detectors"]}),
        "alternates": alternates,
        "canonical": next((row["resolved"] for row in links
                           if row["tag"] == "link" and "canonical" in row["rel"]), None),
        "fr_links": [row for row in links if is_fr_link(row)],
        "other_fr_hrefs": dict(sorted(named.items())),
        "raw_fr": sum(counts.values()), "raw_kinds": counts, "raw_details": details[:40],
        "raw_href": raw_href, "raw_href_parsed": parsed_tokens,
        "href_unexplained": raw_href - parsed_tokens,
        "others_fr": parser.others,
        "links": links,
    }


def page_error(page):
    """Pourquoi la page ne peut pas être conclue, ou None. Un écart de parse est une erreur.

    Une page d'erreur (`kind` = `erreur`) est conclue par son seul statut quand il n'est
    ni 200 ni 404 (redirection non suivie, erreur du serveur) et par un 404 sans corps :
    il n'y a pas de page à lire.
    """
    status = page["status"]
    if page.get("kind") == "erreur" and status is not None and status != 200:
        if status != 404 or page.get("hrefs", 0) == 0:
            return None
    elif status != 200:
        return "non lue : statut %s" % status
    if page["href_gap"] != 0:
        return ("écart de lecture : %d `href=` dans le texte, %d lus par le parseur"
                % (page["hrefs_raw"], page["hrefs"]))
    if page["href_unexplained"] != 0:
        return ("écart de lecture : %d `/fr` dans des `href=` du texte, %d lus par le parseur"
                % (page["raw_href"], page["raw_href_parsed"]))
    if page["hrefs"] == 0:
        return "aucun `href` lu dans une page servie"
    return None


def first_detail(page):
    """Premier lien de détail (`/details/<slug>`) que sert une page de liste, ou None."""
    for row in page["links"]:
        if row["site"] == "interne" and (row["class"] == "sans prefixe"
                                         or row["class"].startswith("prefixe ")):
            found = re.search(r"/details/([^/?#]+)", urllib.parse.urlsplit(row["resolved"]).path)
            if found:
                return row["resolved"]
    return None


def inject(text):
    """Le lien de contrôle inverse, avant `</body>` — ou à la fin si la balise manque."""
    if re.search(r"(?is)</body\s*>", text):
        return re.sub(r"(?is)</body\s*>", lambda match: INJECTED + match.group(0), text, count=1)
    return text + INJECTED


# --- accès réseau : la SEULE fonction qui parle au site ; remplacée par un faux dans le test

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_fetch(timeout=TIMEOUT):
    """GET seul. Rend (statut, URL finale, en-têtes, octets). Redirections suivies si `follow`."""
    following = urllib.request.build_opener()
    stubborn = urllib.request.build_opener(NoRedirect)

    def fetch(url, follow=True):
        request = urllib.request.Request(url, headers={
            "User-Agent": UA, "Accept-Encoding": "identity", "Cache-Control": "no-cache"})
        try:
            with (following if follow else stubborn).open(request, timeout=timeout) as response:
                return response.status, response.geturl(), dict(response.headers), response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.geturl(), dict(exc.headers or {}), exc.read()
    return fetch


def run(base, fetch=None, pause=PAUSE, save_dir=None):
    """L'inventaire entier sur un environnement. Rend (résultat, code de sortie)."""
    fetch = fetch or make_fetch()
    if save_dir:
        os.makedirs(save_dir, exist_ok=False)     # dossier NEUF : jamais mélanger deux relevés
    result = {"base": base,
              "measured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "articles": {}, "pages": [], "sitemap": None, "inverse_control": None}
    calls = [0]
    texts = {}

    def get(url, follow=True):
        if calls[0]:
            time.sleep(pause)
        calls[0] += 1
        try:
            return fetch(url, follow)
        except Exception as exc:  # noqa: BLE001 - une erreur réseau est un constat, pas un plantage
            return None, "%s (%s)" % (url, exc.__class__.__name__), {}, b""

    def read(kind, lang, label, url, follow=True, lien_servi=False):
        """Lit une page. Une page d'erreur en 404 est lue comme une page : elle est servie."""
        status, final, headers, body = get(url, follow=follow)
        text = body.decode("utf-8", errors="replace")
        page = {"kind": kind, "lang": lang, "label": label, "url": url, "status": status,
                "final": final, "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "location": headers.get("Location") or headers.get("location"),
                "lien_servi": lien_servi}
        if status == 200 or (kind == "erreur" and status == 404 and body):
            page.update(analyse_page(final, text))
            texts[(kind, lang, label)] = text
            if save_dir:
                # numérotée : deux adresses qui ne diffèrent que par la casse ne s'écrasent pas
                name = "%03d_%s_%s_%s.html" % (
                    len(result["pages"]), kind, lang,
                    re.sub(r"[^A-Za-z0-9]+", "-", label).strip("-") or "racine")
                with open(os.path.join(save_dir, name), "wb") as handle:
                    handle.write(body)
        result["pages"].append(page)
        return page

    # 1. les 8 listes : elles disent quel article lire dans chaque langue
    for lang in LANGS:
        listing = read("liste", lang, "/Actus", page_url(base, lang, "/Actus"))
        link = first_detail(listing) if listing["status"] == 200 else None
        if link:
            result["articles"][lang] = {"url": link, "source": "liste"}
        else:
            result["articles"][lang] = {"url": page_url(base, lang, "/Actus/details/" + FALLBACK_SLUG),
                                        "source": "slug (dérivée)"}

    # 2. le périmètre du grain : 40 routes, 8 articles
    for lang in LANGS:
        for route in ROUTES:
            read("route", lang, route, page_url(base, lang, route))
        article = result["articles"][lang]
        read("article", lang, article["url"], article["url"])

    pages = result["pages"]
    # 3. contrôle inverse : le détecteur voit-il un lien `/fr/` fabriqué ?
    host = next((page for page in pages if page_error(page) is None), None)
    if host is None:
        result["inverse_control"] = {"vu": False, "page": None, "why": "aucune page lue"}
    else:
        mutated = analyse_page(host["final"], inject(texts[(host["kind"], host["lang"], host["label"])]))
        seen = (len(mutated["fr_links"]) == len(host["fr_links"]) + 1
                and any(row["raw"] == "/fr/Actus" and row["tag"] == "a" for row in mutated["fr_links"]))
        result["inverse_control"] = {
            "vu": bool(seen), "page": "%s %s %s" % (host["kind"], host["lang"], host["label"]),
            "attendu": len(host["fr_links"]) + 1, "vu_n": len(mutated["fr_links"])}

    # 4. hors périmètre du grain, en plus : la page d'erreur du site, puis ce que répondent
    #    les jumeaux `/fr/…` (les mêmes pages sous le préfixe absent) et chaque adresse visée
    #    par un lien `/fr/` servi. Redirections NON suivies : une redirection vers la page
    #    sans préfixe n'est pas une page servie en `/fr/`.
    fr_slug = urllib.parse.urlsplit(result["articles"]["fr"]["url"]).path.rsplit("/", 1)[-1]
    twins = ["/fr" + route for route in ROUTES] + ["/fr/Actus", "/fr/Actus/details/" + fr_slug]
    read("erreur", "site", ERROR_PROBE, base + ERROR_PROBE)
    targets = sorted({row["resolved"] for page in pages for row in page.get("fr_links", [])})
    for twin in twins:
        read("erreur", "site", twin, base + urllib.parse.quote(twin, safe="/"), follow=False)
    for target in targets:
        read("erreur", "site", target, target, follow=False, lien_servi=True)

    # 5. le plan du site : information, hors périmètre du grain (ne change pas le code)
    sitemap_url = base + SITEMAP_PATH
    status, _final, _headers, body = get(sitemap_url)
    text = body.decode("utf-8", errors="replace")
    locations = [unescape(loc) for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)]
    fr_entries = []
    for loc in locations:
        site, first, _path = target_class(loc)
        if site == "interne" and first == FR_SEGMENT:
            fr_entries.append(loc)
    result["sitemap"] = {
        "url": sitemap_url, "status": status, "entries": len(locations), "fr_entries": fr_entries,
        "locations": locations,
        "kind": ("sitemapindex" if "<sitemapindex" in text
                 else "urlset" if "<urlset" in text else "inconnu")}
    if save_dir and body:
        with open(os.path.join(save_dir, "sitemap.xml"), "wb") as handle:
            handle.write(body)

    # 6. verdict
    unreadable = [page for page in pages if page_error(page) is not None]
    for page in pages:
        page["error"] = page_error(page)
        page.pop("links", None)
    served = sum(len(page.get("fr_links", [])) for page in pages)
    if unreadable or not result["inverse_control"]["vu"]:
        code = 2
    elif served:
        code = 1
    else:
        code = 0
    result.update({"code": code, "served": served,
                   "measured_end_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "unreadable": ["%s %s %s : %s" % (p["kind"], p["lang"], p["label"], p["error"])
                                  for p in unreadable]})
    return result, code


# --- site synthétique : le bandeau de production, avec ou sans défauts fabriqués

def synthetic_page(base, url, defect=None):
    """Une page du site synthétique du self-test. `defect` fabrique UN défaut :
    `selecteur` (l'entrée FR du sélecteur vise `/fr/…`), `alternate` (l'alternate
    `fr-FR` vise `/fr/…`), `majuscule` (un lien `/FR/…` dans le contenu)."""
    parts = urllib.parse.urlsplit(url)
    segments = [segment for segment in parts.path.split("/") if segment]
    if segments and segments[0] in PREFIXED:
        lang, rest = segments[0], segments[1:]
    else:
        lang, rest = "fr", segments
    route = "/" + "/".join(rest)
    origin = "%s://%s" % (parts.scheme, parts.netloc)

    def target(code):
        return origin + page_path(code, route)

    entries, alternates = [], []
    for code in LANGS:
        href = target(code)
        if defect == "selecteur" and code == "fr":
            href = origin + "/fr" + route
        entries.append('<li class="nav-%s"><a href="%s">%s</a></li>'
                       % (CULTURES[code].lower(), href, code.upper()))
        href = target(code)
        if defect == "alternate" and code == "fr":
            href = origin + "/fr" + route.lower()
        alternates.append('<link rel="alternate" hreflang="%s" href="%s" />' % (CULTURES[code], href))
    alternates.append('<link rel="alternate" hreflang="x-default" href="%s" />' % target("fr"))
    body = ['<a href="%s/fallacies_%s.html">carte</a>' % (origin, lang),
            '<a href="%s/argumentum_fallacies.owl">ontologie</a>' % origin,
            '<a href="https://example.org/fr/externe">externe</a>',
            '<a href="/en/fr/imbrication">imbrique</a>',
            '<a href="/french">pas-fr</a>', '<a href="#">ancre</a>']
    if defect == "majuscule":
        body.append('<a href="%s/FR/Actus">FR</a>' % origin)
    if rest == ["Actus"] and lang != "fa":
        body.append('<a href="%s">detail</a>' % page_url(origin, lang, "/Actus/details/slug-un"))
    return "\n".join(
        ["<!DOCTYPE html>", '<html lang="%s" dir="ltr">' % CULTURES[lang], "<head>",
         '<link rel="canonical" href="%s" />' % url] + alternates + ["</head>",
         '<body id="Body" class="page-148 lang-%s lang-root-%s lang-neutral-%s site-1">' % (lang, lang, lang),
         '<ul class="to-shine-page-language">'] + entries + ["</ul>"] + body +
        ["</body>", "</html>"])


def synthetic_error_page(base, url, defect=None):
    """La page d'erreur du site synthétique, calquée sur celle de production (mesurée le
    06/12) : toujours `en-US`, sans alternate ni canonical ; le formulaire reprend
    l'adresse demandée dans son `action` ; le drapeau français est une image. Aucun des
    deux n'est un `href`. `defect` = `selecteur` : l'entrée FR du sélecteur vise `/fr/…`."""
    requested = urllib.parse.urlsplit(url).path or "/"
    entries = []
    for code in ("ar", "es", "fa", "fr", "pt", "ru", "zh"):
        href = base + "/404-Error-Page"
        if defect == "selecteur" and code == "fr":
            href = base + "/fr/404-Error-Page"
        entries.append('<li class="nav-%s"><a href="%s">%s</a></li>'
                       % (CULTURES[code].lower(), href, code.upper()))
    return "\n".join(
        ["<!DOCTYPE html>", '<html lang="en-US">', "<head>", '<meta charset="utf-8">', "</head>",
         '<body id="Body" class="page-0 lang-en lang-root-en">',
         '<form method="post" action="%s" id="Form">' % requested,
         '<ul class="to-shine-page-language">'] + entries + ["</ul>",
         '<img src="/images/Flags/fr-FR.gif" alt="fr-FR">',
         '<a href="%s">accueil</a>' % base, "</form>", "</body>", "</html>"])


def synthetic_fetch(base, defect=False, broken=None, redirect=None, bare=False, failing=None,
                    soft=False, down=None, empty=None, sitemap_defect=False):
    """Un faux `fetch` : le site synthétique, entier, sans réseau. `broken` : une URL non
    lue (500 sans corps). `redirect` : un jumeau qui redirige (301). `bare` : des 404 sans
    corps — un site qui ne sert aucune page d'erreur. `failing` : une adresse qui répond
    500. `soft` : l'adresse inexistante servie en 200 (page d'accueil). `down` : une
    adresse que le réseau refuse (aucun statut). `empty` : une page servie en 200, vide.
    `sitemap_defect` : une adresse `/fr/` dans le plan du site, et rien d'autre."""
    def fetch(url, follow=True):
        if url == down:
            raise OSError("connexion refusée")
        if url == empty:
            return 200, url, {}, b""
        if url == broken:
            return 500, url, {}, b""
        if url == base + SITEMAP_PATH:
            locations = [page_url(base, lang, route) for lang in LANGS for route in ROUTES]
            if defect or sitemap_defect:
                locations.append(base + "/fr/Actus")
            body = "<urlset>%s</urlset>" % "".join("<loc>%s</loc>" % loc for loc in locations)
            return 200, url, {}, body.encode("utf-8")
        if url == failing:
            return 500, url, {}, b""
        if soft and url == base + ERROR_PROBE:
            return 200, base + "/", {}, synthetic_page(base, base + "/").encode("utf-8")
        if url == base + ERROR_PROBE or url.split("#")[0].lower().startswith(base.lower() + "/fr"):
            if redirect and url == redirect:
                if follow:
                    return 200, base + "/actus", {}, synthetic_page(base, base + "/actus").encode("utf-8")
                return 301, url, {"Location": base + "/actus"}, b""
            if bare:
                return 404, url, {}, b""
            kind = "selecteur" if defect and url == base + ERROR_PROBE else None
            return 404, url, {}, synthetic_error_page(base, url, kind).encode("utf-8")
        kind = None
        if defect:
            if url == base + "/ar/":
                kind = "selecteur"
            elif url == base + "/en/Amis":
                kind = "majuscule"
            elif url.startswith(base + "/zh/Actus/details/"):
                kind = "alternate"
        return 200, url, {}, synthetic_page(base, url, kind).encode("utf-8")
    return fetch


def self_test():
    """Contrôle inverse des détecteurs hors ligne : chaque défaut est fabriqué, puis exigé comme vu."""
    cases = []

    def case(name, seen):
        cases.append((name, bool(seen)))

    # Un hôte DU SITE : sur un hôte étranger, aucun lien n'est « interne » et le site
    # synthétique ne prouverait rien.
    base = "https://synthetic.argumentum.games"
    url = base + "/en/Actus"

    def go(*args, **kwargs):
        # site synthétique : pas de pause entre deux lectures, il n'y a pas de réseau
        return run(*args, pause=0, **kwargs)

    def measure(extra, page_url=url):
        return analyse_page(page_url, synthetic_page(base, page_url) + extra)

    # Les deux `/fr` que la page synthétique porte dans des `href` sans être des liens
    # vers `/fr/…` (voir `synthetic_page`) : attendus ici, écrits à la main.
    NAMED = {"extérieur : https://example.org/fr/externe": 1,
             "du site, prefixe en : /en/fr/imbrication": 1}
    NAMED_LINE = "dont dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : %d — %s" % (
        sum(NAMED.values()) * 56,
        " ; ".join("%s (%d)" % (key, count * 56) for key, count in sorted(NAMED.items())))

    hit = measure('<a href="/fr/Actus">x</a>')
    case("lien /fr/Actus vu", len(hit["fr_links"]) == 1 and hit["fr_links"][0]["resolved"] == base + "/fr/Actus")
    case("lien absolu, guillemets simples, vu",
          len(measure("<a href='%s/fr/Actus'>x</a>" % base)["fr_links"]) == 1)
    case("lien relatif ../fr/Actus vu",
          measure('<a href="../fr/Actus">x</a>')["fr_links"][0]["resolved"] == base + "/fr/Actus")
    case("imbrication /en/fr/x non comptée", measure('<a href="/en/fr/x">x</a>')["fr_links"] == [])
    case("/fr seul vu", len(measure('<a href="/fr">x</a>')["fr_links"]) == 1)
    upper = measure('<a href="/FR/Actus">x</a>')
    case("/FR/Actus vu, forme servie gardée",
          len(upper["fr_links"]) == 1 and upper["fr_links"][0]["raw"] == "/FR/Actus")
    culture = measure('<a href="/fr-FR/Actus">x</a>')
    case("forme culture /fr-FR/Actus rangée à part",
          culture["fr_links"] == [] and culture["classes"].get("culture fr-fr") == 1)
    with_base = measure('<base href="%s/fr/"><a href="Actus">x</a>' % base)
    case("<base href> + lien relatif vu",
          any(row["resolved"] == base + "/fr/Actus" and row["tag"] == "a" for row in with_base["fr_links"]))
    alternate = measure('<link rel="alternate" hreflang="fr-FR" href="%s/fr/actus">' % base)
    case("alternate /fr/… vu, rangé parmi les alternates",
          len(alternate["fr_links"]) == 1 and alternate["fr_links"][0] in alternate["alternates"])
    quiet = measure('<a href="/french">a</a><a href="/frx">b</a>'
                    '<a href="https://example.org/fr/x">c</a><a href="?language=fr-FR">d</a>')
    case("/french, /frx, externe, ?language= : non vus", quiet["fr_links"] == [])
    case("ces quatre liens rangés chacun dans SA case",
          {row["raw"]: row["class"] for row in quiet["links"]
           if row["raw"] in ("/french", "/frx", "https://example.org/fr/x", "?language=fr-FR")}
          == {"/french": "sans prefixe", "/frx": "sans prefixe",
              "https://example.org/fr/x": "externe", "?language=fr-FR": "prefixe en"})
    script = measure('<script>var u="/fr/Actus";</script><a onclick="location.href=\'/fr/Actus\'">c</a>')
    case("/fr porté par un script ou un autre attribut : nommé, pas compté",
          script["fr_links"] == [] and script["raw_kinds"].get("script_style") == 1
          and script["raw_kinds"].get("attribut:onclick") == 1 and len(script["others_fr"]) == 1)
    case("lien commenté non lu, occurrence nommée",
          measure("<!-- <a href=\"/fr/Actus\">x</a> -->")["raw_kinds"].get("commentaire") == 1
          and measure("<!-- <a href=\"/fr/Actus\">x</a> -->")["fr_links"] == [])
    hidden = measure('<!-- <a href="/fr/Actus">x</a> --><script>var t=\'<a href="/fr/Actus">\';</script>')
    case("`href=` commenté ou écrit dans un script : aucun écart de lecture, occurrences nommées",
          hidden["href_gap"] == 0 and hidden["href_unexplained"] == 0
          and hidden["raw_kinds"] == {"href": 2, "commentaire": 1, "script_style": 1}
          and page_error(dict(hidden, status=200)) is None)
    flagged = measure('<a hreflang="fr-FR" href="/fr/Actus">x</a>')
    case("ancre `hreflang` hors conteneur : sélecteur vu par ce seul détecteur",
          len(flagged["fr_links"]) == 1 and flagged["fr_links"][0]["detectors"] == ["hreflang"]
          and flagged["fr_links"][0] in flagged["selector"])

    healthy = analyse_page(url, synthetic_page(base, url))
    # La page synthétique porte DÉJÀ deux `/fr` dans des `href` qui ne sont pas des
    # liens vers `/fr/…` : un lien externe et un segment intérieur. Ils ne comptent
    # pas, et ils sont tous deux expliqués.
    case("sain : 0 lien /fr/, les 2 `/fr` bruts des href expliqués",
          healthy["fr_links"] == [] and healthy["raw_kinds"] == {"href": 2}
          and healthy["href_unexplained"] == 0)
    case("sain : les 2 `/fr` des href sont nommés, avec l'adresse lue", healthy["other_fr_hrefs"] == NAMED)
    mixed = measure('<a href="/fr/Actus">x</a>')
    case("un lien vers /fr/… du site est listé, jamais nommé « hors /fr/ du site »",
          len(mixed["fr_links"]) == 1 and mixed["other_fr_hrefs"] == NAMED)
    footer = '<a href="https://fr.sendinblue.com/legal/termsofuse/">cgu</a></form>'
    foreign = analyse_page(url, synthetic_error_page(base, base + "/fr/Actus").replace("</form>", footer))
    case("un lien extérieur `https://fr.…` sur une page d'erreur : nommé, pas compté",
          foreign["fr_links"] == []
          and foreign["raw_kinds"] == {"attribut:action": 1, "attribut:src": 1, "href": 1}
          and foreign["href_unexplained"] == 0
          and foreign["other_fr_hrefs"] == {"extérieur : https://fr.sendinblue.com/legal/termsofuse/": 1})
    case("sélecteur : 8 entrées, dont FR sans préfixe",
          len(healthy["selector"]) == 8
          and all(any(row["class"] == "prefixe " + lang for row in healthy["selector"]) for lang in PREFIXED)
          and any(row["class"] == "sans prefixe" and row["li_class"] == "nav-fr-fr" for row in healthy["selector"]))
    case("sélecteur : vu par le conteneur ET par le parent li",
          healthy["selector_detectors"] == ["conteneur", "li nav-xx-yy"])
    case("alternates : 9, les 7 préfixes vus, fr-FR et x-default sans préfixe",
          len(healthy["alternates"]) == 9
          and all(any((row["hreflang"] or "").lower().startswith(lang + "-")
                      and row["class"] == "prefixe " + lang for row in healthy["alternates"])
                  for lang in PREFIXED)
          and all(row["class"] == "sans prefixe" for row in healthy["alternates"]
                  if row["hreflang"] in ("fr-FR", "x-default")))
    case("classe de body « lang-en » ne fait pas de la page un sélecteur",
          analyse_page(url, '<html lang="en-US"><body class="lang-en lang-root-en">'
                      '<a href="/x">a</a></body></html>')["selector"] == [])
    case("garde : écart de lecture rendu", page_error({"status": 200, "hrefs": 3, "hrefs_raw": 5, "href_gap": 2}) is not None)
    case("garde : page saine sans erreur", page_error(dict(healthy, status=200)) is None)
    case("garde : page sans href rendue",
          page_error({"status": 200, "hrefs": 0, "hrefs_raw": 0, "href_gap": 0, "href_unexplained": 0}) is not None)
    case("garde : `/fr` d'un href non lu par le parseur rendu",
          page_error(dict(healthy, status=200, href_unexplained=1)) is not None)
    error_ok = dict(healthy, kind="erreur", lang="site", status=404)
    case("garde : page d'erreur en 404, lue, sans erreur", page_error(error_ok) is None)
    case("garde : page d'erreur en 404 avec écart de lecture rendue",
          page_error(dict(error_ok, href_gap=1)) is not None)
    bare = {"kind": "erreur", "hrefs": 0, "hrefs_raw": 0, "href_gap": 0, "href_unexplained": 0}
    case("garde : page d'erreur sans corps (404, 500, 403, redirection) conclue sans erreur",
          all(page_error(dict(bare, status=status)) is None for status in (404, 500, 403, 301)))
    case("garde : page d'erreur non lue (erreur réseau) rendue",
          page_error({"kind": "erreur", "status": None, "hrefs": 0}) is not None)
    case("garde : un 404 hors page d'erreur reste une erreur",
          page_error(dict(error_ok, kind="route")) is not None)

    good, code = go(base, synthetic_fetch(base))
    core = [page for page in good["pages"] if page["kind"] != "erreur"]
    errors = [page for page in good["pages"] if page["kind"] == "erreur"]
    case("site sain : code 0, 56 pages du périmètre, 8 pages d'erreur, 0 lien /fr/",
          code == 0 and len(core) == 56 and len(errors) == 8 and good["served"] == 0)
    case("site sain : contrôle inverse vu", good["inverse_control"]["vu"] is True)
    case("site sain : sélecteur vu sur chaque page du périmètre, 7/7 langues",
          all(len(page["selector"]) == 8 for page in core))
    twins = [page for page in errors if page["label"] != ERROR_PROBE]
    case("site sain : 7 jumeaux /fr/… sondés en 404, leur page d'erreur lue, sans lien /fr/",
          len(twins) == 7 and all(page["status"] == 404 and page["hrefs"] > 0
                                  and page["fr_links"] == [] and page_error(page) is None
                                  for page in twins))
    probe_page = next(page for page in errors if page["label"] == ERROR_PROBE)
    twin_fr = next(page for page in errors if page["label"] == "/fr/Actus")
    case("page d'erreur : le `action` du formulaire et le drapeau fr-FR nommés, non comptés",
          probe_page["status"] == 404 and probe_page["raw_kinds"] == {"attribut:src": 1}
          and twin_fr["raw_kinds"] == {"attribut:action": 1, "attribut:src": 1}
          and twin_fr["fr_links"] == [])
    case("plan du site : 40 adresses, 0 en /fr/",
          good["sitemap"]["status"] == 200 and good["sitemap"]["entries"] == 40
          and good["sitemap"]["fr_entries"] == [])
    text = report(good, 0, "synthétique")
    case("rapport du site sain : la ligne du grain dit 0",
          "LIENS SERVIS VERS /fr/… : 0 " in text and "code de sortie : 0" in text)
    case("rapport du site sain : les 112 `/fr` que les href portent sont nommés, avec l'adresse lue",
          text.count(NAMED_LINE) == 1 and "par emplacement : {'href': 112}" in text
          and sum(1 for line in text.splitlines() if "https://example.org/fr/externe" in line) == 1)
    # une page d'erreur qui porte, elle aussi, un lien extérieur `https://fr.…` (cas mesuré
    # sur la préprod le 06/12) : son rapport ne le range pas sous « hors href »
    shadow = dict(good, pages=[dict(page) for page in good["pages"]])
    page = next(item for item in shadow["pages"] if item["label"] == ERROR_PROBE)
    page["raw_kinds"] = {"attribut:action": 1, "href": 1}
    page["other_fr_hrefs"] = {"extérieur : https://fr.sendinblue.com/legal/termsofuse/": 1}
    shadow_text = report(shadow, 0, "synthétique")
    head = "  erreur site %s : hors href {'attribut:action': 1} — " % ERROR_PROBE
    case("rapport d'une page d'erreur : un `/fr` porté par un href n'est pas « hors href », il est nommé",
          any(line.startswith(head) and "'href'" not in line for line in shadow_text.splitlines())
          and ("  erreur site %s : `/fr` dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : "
               "{'extérieur : https://fr.sendinblue.com/legal/termsofuse/': 1}") % ERROR_PROBE in shadow_text)
    case("rapport du site sain : le plan du site et les 8 pages d'erreur y sont, sans objet Counter",
          "plan du site (/sitemap.aspx, urlset) : 200 ; 40 adresses ; 0 en /fr/" in text
          and sum(1 for line in text.splitlines() if "page d'erreur : " in line) == 8
          and "Counter" not in text)
    case("liste fa sans lien : article dérivé du slug, les 7 autres lus dans la liste",
          good["articles"]["fa"]["source"] == "slug (dérivée)"
          and all(good["articles"][lang]["source"] == "liste" for lang in LANGS if lang != "fa"))

    bad, code = go(base, synthetic_fetch(base, defect=True))
    carriers = sorted("%s %s" % (page["kind"], page["lang"]) for page in bad["pages"] if page.get("fr_links"))
    case("4 défauts fabriqués : code 1, exactement 4 liens sur 4 pages",
          code == 1 and bad["served"] == 4
          and carriers == ["article zh", "erreur site", "route ar", "route en"])
    how = {"alternate" if row["tag"] == "link" else ("selecteur" if row["detectors"] else "majuscule")
           for page in bad["pages"] for row in page.get("fr_links", [])}
    case("défauts : le sélecteur, l'alternate et la casse sont chacun vus",
          how == {"selecteur", "alternate", "majuscule"})
    probed = [page for page in bad["pages"] if page["kind"] == "erreur"]
    case("défauts : chaque adresse visée est sondée (7 jumeaux + 4 cibles), toutes en 404",
          len(probed) == 12 and sum(1 for page in probed if page["lien_servi"]) == 4
          and all(page["status"] == 404 for page in probed))
    text = report(bad, 1, "synthétique")
    case("rapport du site défectueux : 4 liens, 4 pages porteuses nommées",
          "LIENS SERVIS VERS /fr/… : 4 " in text
          and sum(1 for line in text.splitlines() if line.startswith("  - ")) == 4
          and "code de sortie : 1" in text)
    case("rapport du site défectueux : un lien servi n'est jamais nommé « hors /fr/ du site »",
          NAMED_LINE in text and "du site, fr" not in text)
    case("défauts : une entrée /fr/ du plan du site est dite, sans changer le code",
          bad["sitemap"]["fr_entries"] == [base + "/fr/Actus"]
          and "1 en /fr/ : " + base + "/fr/Actus" in text and code == 1)
    _, code = go(base, synthetic_fetch(base, broken=base + "/en/R%C3%A8gles"))
    case("page non lue : code 2", code == 2)
    refused, code = go(base, synthetic_fetch(base, down=base + ERROR_PROBE))
    case("page d'erreur non lue (réseau) : code 2", code == 2 and len(refused["unreadable"]) == 1)
    redirect = go(base, synthetic_fetch(base, defect=True, redirect=base + "/fr/Actus"))
    case("jumeau /fr/Actus en 301 : la redirection est lue, pas suivie",
          redirect[0]["code"] == 1
          and any(page["status"] == 301 and page["location"] == base + "/actus"
                  for page in redirect[0]["pages"] if page["label"] == "/fr/Actus"))
    without, code = go(base, synthetic_fetch(base, bare=True))
    case("site sans page d'erreur (404 sans corps) : code 0, rien à lire",
          code == 0 and without["served"] == 0
          and all("fr_links" not in page for page in without["pages"] if page["kind"] == "erreur")
          and sum(1 for line in report(without, 0, "synthétique").splitlines()
                  if "corps non lu" in line) == 8)
    failing, code = go(base, synthetic_fetch(base, failing=base + "/fr/Actus"))
    case("jumeau qui répond 500 : dit (corps non lu), sans erreur d'instrument",
          code == 0 and next(page for page in failing["pages"]
                             if page["label"] == "/fr/Actus")["status"] == 500
          and failing["unreadable"] == [])
    soft, code = go(base, synthetic_fetch(base, soft=True))
    case("adresse inexistante servie en 200 : lue comme une page, rapport rendu",
          code == 0 and soft["served"] == 0
          and next(page for page in soft["pages"] if page["label"] == ERROR_PROBE)["status"] == 200
          and "page servie : " in report(soft, 0, "synthétique"))
    nositemap, code = go(base, synthetic_fetch(base, broken=base + SITEMAP_PATH))
    line = next(item for item in report(nositemap, 0, "synthétique").splitlines()
                if item.startswith("plan du site"))
    case("plan du site non lu : dit « NON LU », jamais « 0 », sans changer le code",
          code == 0 and "NON LU (statut 500, 0 adresse)" in line and "/fr/" not in line)
    _, code = go(base, synthetic_fetch(base, empty=base + "/en/Amis"))
    case("page servie vide (200, aucun href) : code 2", code == 2)
    alone, code = go(base, synthetic_fetch(base, sitemap_defect=True))
    case("une adresse /fr/ du plan du site, seule : information — code 0, elle est dite",
          code == 0 and alone["served"] == 0
          and "1 en /fr/ : " + base + "/fr/Actus" in report(alone, 0, "synthétique"))
    global FR_SEGMENT
    saved, FR_SEGMENT = FR_SEGMENT, "\x00aveugle"
    try:
        _, code = go(base, synthetic_fetch(base, defect=True))
    finally:
        FR_SEGMENT = saved
    case("détecteur aveugle : code 2, jamais 0", code == 2)

    unseen = [name for name, seen in cases if not seen]
    for name, seen in cases:
        print("  %-66s %s" % (name, "vu" if seen else "NON VU"))
    print("self-test : %d controles joues, %d echecs" % (len(cases), len(unseen)))
    return 0 if not unseen else 2


def plain(counter):
    """Un compteur en dictionnaire trié, lisible dans un rapport."""
    return dict(sorted(counter.items()))


def report(result, code, name):
    """Le texte lisible : les chiffres du grain d'abord, les témoins qui les valident."""
    pages = result["pages"]
    core = [page for page in pages if page["kind"] != "erreur"]
    errors = [page for page in pages if page["kind"] == "erreur"]
    served_200 = [page for page in core if page["status"] == 200]
    kinds = Counter(page["kind"] for page in pages)
    by_kind = Counter(page["kind"] for page in pages for _row in page.get("fr_links", []))
    lines = ["===== %s — %s (mesuré de %s à %s) =====" % (
                 name.upper(), result["base"], result["measured_utc"], result["measured_end_utc"]),
             "pages lues : %d / %d (%s)" % (len(served_200), len(core),
                                           ", ".join("%d %ss" % (kinds[kind], kind) for kind in sorted(kinds)
                                                     if kind != "erreur")),
             "href lus : %d ; du site : %d ; extérieurs : %d ; sans cible : %d" % (
                 sum(page.get("hrefs", 0) for page in core),
                 sum(page.get("internal", 0) for page in core),
                 sum(page.get("external", 0) for page in core),
                 sum(page.get("sans_cible", 0) for page in core)),
             "LIENS SERVIS VERS /fr/… : %d   (%s)" % (result["served"], ", ".join(
                 "%s %d" % (kind, by_kind[kind]) for kind in sorted(kinds)))]
    for page in pages:
        for row in page.get("fr_links", []):
            lines.append("  - %s %s %s  <%s %s>  %s" % (
                page["kind"], page["lang"], page["url"], row["tag"], " ".join(row["detectors"]) or "contenu",
                row["resolved"]))
    total = Counter()
    named = Counter()
    selector_full = alternate_full = culture_ok = 0
    french_selector = Counter()
    for page in served_200:
        seen = {row["class"] for row in page["selector"]}
        if all("prefixe " + lang in seen for lang in PREFIXED):
            selector_full += 1
        seen = {(row["hreflang"] or "").lower()[:2] + "|" + row["class"] for row in page["alternates"]}
        if all(lang + "|prefixe " + lang in seen for lang in PREFIXED):
            alternate_full += 1
        if page["html_lang"] == CULTURES[page["lang"]]:
            culture_ok += 1
        for row in page["selector"]:
            if row["li_class"].lower().startswith("nav-fr") or (row["hreflang"] or "").lower().startswith("fr"):
                french_selector[row["class"]] += 1
        total.update(page["raw_kinds"])
        named.update(page.get("other_fr_hrefs", {}))
    read_ok = len(served_200)
    lines += [
        "témoins (sur %d pages du périmètre en 200) :" % read_ok,
        "  culture <html lang> attendue : %d/%d" % (culture_ok, read_ok),
        "  sélecteur vu : les 7 langues à préfixe y ont leur entrée sur %d/%d pages ; entrées par page : %s" % (
            selector_full, read_ok, plain(Counter(len(page["selector"]) for page in served_200))),
        "  entrée FR du sélecteur, cible : %s" % plain(french_selector),
        "  alternates : les 7 langues à préfixe vues sur %d/%d pages ; par page : %s ; fr-FR et x-default : %s" % (
            alternate_full, read_ok, plain(Counter(len(page["alternates"]) for page in served_200)),
            plain(Counter("%s=%s" % (row["hreflang"], row["class"]) for page in served_200
                          for row in page["alternates"] if row["hreflang"] in ("fr-FR", "x-default")))),
        "brut — occurrences de `/fr` dans les octets servis, par emplacement : %s" % plain(total)]
    if named:
        lines.append("  dont dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : %d — %s" % (
            sum(named.values()),
            " ; ".join("%s (%d)" % (key, count) for key, count in sorted(named.items()))))
    for page in pages:
        # « hors href » dit les occurrences qu'aucun `href` ne porte ; celles qu'un `href`
        # porte sont nommées à part, avec l'adresse lue — pour une page d'erreur seulement :
        # sur les pages du périmètre, elles sont totalisées par la ligne « dont ».
        outside = {kind: count for kind, count in page.get("raw_kinds", {}).items() if kind != "href"}
        if outside:
            lines.append("  %s %s %s : hors href %s — %s" % (
                page["kind"], page["lang"], page["label"], plain(outside),
                " ; ".join(re.sub(r"\s+", " ", item["context"].strip())
                           for item in page["raw_details"][:3])[:300]))
        if page["kind"] == "erreur" and page.get("other_fr_hrefs"):
            lines.append("  %s %s %s : `/fr` dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : %s" % (
                page["kind"], page["lang"], page["label"], plain(page["other_fr_hrefs"])))
    control = result["inverse_control"]
    lines.append("contrôle inverse : %s (%s%s)" % (
        "VU" if control["vu"] else "NON VU", control["page"],
        "" if control["vu"] else " — " + control.get("why", "")))
    lines.append("adresses sondées sans suivre les redirections — page d'erreur du site, "
                 "hors périmètre du grain, lue en plus :")
    for page in errors:
        where = page["label"] if page["label"].startswith("/") else page["url"]
        if "hrefs" in page:
            tail = "%s : %d hrefs, %d lien /fr/ ; <html lang> %s ; sélecteur %d ; alternates %d" % (
                "page servie" if page["status"] == 200 else "page d'erreur", page["hrefs"],
                len(page["fr_links"]), page["html_lang"] or "—", len(page["selector"]),
                len(page["alternates"]))
        else:
            tail = "corps non lu"
        lines.append("  %-4s %s%s   %s%s" % (
            page["status"], where, "   [lien servi]" if page["lien_servi"] else "", tail,
            "  -> %s" % page["location"] if page["location"] else ""))
    sitemap = result["sitemap"]
    if sitemap["status"] == 200 and sitemap["entries"]:
        lines.append("plan du site (%s, %s) : 200 ; %d adresses ; %d en /fr/%s — information, "
                     "hors périmètre du grain" % (
                         SITEMAP_PATH, sitemap["kind"], sitemap["entries"], len(sitemap["fr_entries"]),
                         " : " + ", ".join(sitemap["fr_entries"]) if sitemap["fr_entries"] else ""))
    else:
        lines.append("plan du site (%s) : NON LU (statut %s, %d adresse) — information, hors "
                     "périmètre du grain" % (SITEMAP_PATH, sitemap["status"], sitemap["entries"]))
    for line in result["unreadable"]:
        lines.append("ERREUR %s" % line)
    verdict = {0: "OK — aucun lien /fr/… servi", 1: "au moins un lien /fr/… servi",
               2: "ERREUR — l'inventaire ne conclut pas"}[code]
    lines += ["verdict : %s" % verdict, "code de sortie : %d" % code]
    return "\n".join(lines)


def main():
    utf8_stdout()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env", choices=["prod", "preprod"], default="prod")
    parser.add_argument("--timeout", type=int, default=TIMEOUT)
    parser.add_argument("--out", help="écrire le résultat en JSON dans ce fichier")
    parser.add_argument("--save-dir", help="écrire les pages servies (octets bruts) dans ce dossier NEUF")
    parser.add_argument("--self-test", action="store_true", help="contrôle inverse puis sortie")
    args = parser.parse_args()
    if args.self_test:
        sys.exit(self_test())
    result, code = run(ENVS[args.env], make_fetch(args.timeout), save_dir=args.save_dir)
    print(report(result, code, args.env))
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=1)
    sys.exit(code)


if __name__ == "__main__":
    main()
