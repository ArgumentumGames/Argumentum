#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat hors ligne de `tools/2173-fr-prefix-links.py` (#2173, P24-75) — std-lib, sans réseau.

    python tools/test_2173-fr-prefix-links.py
    python tools/test_2173-fr-prefix-links.py --self-test

POURQUOI CE FICHIER EXISTE. L'instrument dit « 0 lien servi vers `/fr/…` ». Un 0 n'est
une absence que si l'instrument pouvait voir un 1. Rejouer les commandes de l'auteur ne
montre que ce que l'auteur a vu. Ce contrat, lui :

  1. fabrique chaque défaut sur le site synthétique de l'instrument et exige qu'il soit
     VU, à sa place, par SON détecteur, dans sa forme servie ;
  2. éprouve les règles une à une sur des littéraux écrits ICI (un lien, une page), et
     sur UN FAUX SITE écrit ICI aussi : rien de ce qui est exigé ne vient de l'instrument ;
  3. MUTE LE SOURCE de l'instrument — une règle à la fois, le fichier est rechargé depuis
     le texte muté — et exige que le contrat tombe. Un mutant qui survit = une réserve
     non close. Un mutant qui plante au CHARGEMENT ne prouve rien : il est refusé.

CE QUE CE TEST NE FAIT PAS. Il ne parle pas au site : le chiffre publié sur #2173 vient
d'un passage sur la production, daté, pas d'ici. Il ne vérifie pas que la page d'erreur
ou le plan du site VÉRITABLES ressemblent au site synthétique.

Code de sortie : 0 = contrat tenu, tous les mutants tués ; 1 = sinon.
"""
import importlib.util
import io
import os
import pathlib
import shutil
import socket
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "2173-fr-prefix-links.py"
SOURCE = TOOL.read_text(encoding="utf-8")
# Un hôte DU SITE : sur un hôte étranger, aucun lien n'est « interne » et rien ne serait vu.
BASE = "https://contract.argumentum.games"
TWINS = ["/fr/", "/fr/Argumentation", "/fr/Règles", "/fr/Téléchargements", "/fr/Amis",
         "/fr/Actus", "/fr/Actus/details/slug-un"]
FILES_MUTANT = "un dossier de relevé qui existe déjà est réutilisé"

# Chaque mutant : (nom, texte à remplacer, texte de remplacement). L'ancre doit se trouver
# une fois et une seule dans le source : perdue ou ambiguë, le mutant n'a rien éprouvé.
MUTANTS = [
    ("le contrôle inverse fabrique un lien inoffensif",
     'href="/fr/Actus">contrôle</a>\'', 'href="/controle-inoffensif">contrôle</a>\''),
    ("le contrôle inverse est déclaré vu sans être joué",
     '"vu": bool(seen), "page"', '"vu": True, "page"'),
    ("le segment « fr » ne désigne plus le français",
     'FR_SEGMENT = "fr"', 'FR_SEGMENT = "\\x00aveugle"'),
    ("tout segment qui commence par « fr » compte : /french devient un lien /fr/",
     'if first == FR_SEGMENT:', 'if first.startswith(FR_SEGMENT):'),
    ("la casse du premier segment n'est plus ignorée : /FR/Actus n'est plus vu",
     'first = segments[1].lower() if len(segments) > 1 else ""',
     'first = segments[1] if len(segments) > 1 else ""'),
    ("le conteneur « language » n'est plus reconnu",
     'LANG_CONTAINER = re.compile(r"language", re.I)',
     'LANG_CONTAINER = re.compile(r"\\x00jamais", re.I)'),
    ("le conteneur « language » devient « lang » : la classe du body piège le sélecteur",
     'LANG_CONTAINER = re.compile(r"language", re.I)',
     'LANG_CONTAINER = re.compile(r"lang", re.I)'),
    ("le parent <li class=\"nav-xx-yy\"> n'est plus reconnu",
     'NAV_LI = re.compile(r"^nav-[a-z]{2}-[a-z]{2}(?:\\s|$)", re.I)',
     'NAV_LI = re.compile(r"\\x00jamais", re.I)'),
    ("l'attribut hreflang n'est plus un détecteur",
     'detectors.append("hreflang")', 'pass'),
    ("un attribut href répété : le dernier gagne",
     'if name.lower() not in values:', 'if True:'),
    ("<base href> est ignoré",
     'root = urllib.parse.urljoin(url, parser.base) if parser.base else url', 'root = url'),
    ("tout hôte est du site : un lien extérieur en /fr/ devient un lien du site",
     'internal = any(host == suffix or host.endswith("." + suffix) for suffix in SITE_SUFFIXES)',
     'internal = True'),
    ("aucun hôte n'est du site",
     'internal = any(host == suffix or host.endswith("." + suffix) for suffix in SITE_SUFFIXES)',
     'internal = False'),
    ("un href commenté ou écrit dans un script compte comme servi",
     '_kind in hidden):', '_kind in []):'),
    ("un écart de nombre de href n'est plus une erreur",
     'if page["href_gap"] != 0:', 'if False:'),
    ("un `/fr` que le texte porte dans un href et que le parseur ne rend pas n'est plus une erreur",
     'if page["href_unexplained"] != 0:', 'if False:'),
    ("une page servie sans aucun href n'est plus une erreur",
     'if page["hrefs"] == 0:', 'if False:'),
    ("une page d'erreur n'est plus conclue par son statut : un 404 devient une erreur",
     'if page.get("kind") == "erreur" and status is not None and status != 200:', 'if False:'),
    ("la page d'erreur du site n'est plus lue",
     'read("erreur", "site", ERROR_PROBE, base + ERROR_PROBE)', 'pass'),
    ("une page d'erreur en 404 n'est plus analysée",
     'if status == 200 or (kind == "erreur" and status == 404 and body):', 'if status == 200:'),
    ("les jumeaux /fr/… ne sont plus sondés",
     'read("erreur", "site", twin, base + urllib.parse.quote(twin, safe="/"), follow=False)',
     'pass'),
    ("les redirections des jumeaux sont suivies",
     'quote(twin, safe="/"), follow=False)', 'quote(twin, safe="/"), follow=True)'),
    ("les adresses visées par un lien /fr/ servi ne sont plus sondées",
     'read("erreur", "site", target, target, follow=False, lien_servi=True)', 'pass'),
    ("l'article n'est plus cherché dans les listes des langues à préfixe",
     'or row["class"].startswith("prefixe ")):', 'or False):'),
    ("les liens /fr/ servis ne sont plus comptés",
     'served = sum(len(page.get("fr_links", [])) for page in pages)', 'served = 0'),
    ("les liens /fr/ d'une page d'erreur ne comptent pas",
     'served = sum(len(page.get("fr_links", [])) for page in pages)',
     'served = sum(len(page.get("fr_links", [])) for page in pages if page["kind"] != "erreur")'),
    ("le sélecteur compte les balises <link> en plus des ancres",
     'selector = [row for row in links if row["tag"] == "a" and row["detectors"]]',
     'selector = [row for row in links if row["detectors"]]'),
    ("une adresse /fr/ du plan du site change le code de sortie",
     'elif served:', 'elif served or result["sitemap"]["fr_entries"]:'),
    ("le plan du site ne rend plus ses adresses /fr/",
     'fr_entries.append(loc)', 'pass'),
    ("un plan du site illisible est dit « 0 » au lieu de « NON LU »",
     'if sitemap["status"] == 200 and sitemap["entries"]:', 'if True:'),
    (FILES_MUTANT,
     'os.makedirs(save_dir, exist_ok=False)', 'os.makedirs(save_dir, exist_ok=True)'),
    ("plus de pause entre deux GET",
     'PAUSE = 0.3 ', 'PAUSE = 0.0 '),
    ("un `/fr` que porte l'adresse lue d'un lien hors /fr/ du site n'est plus nommé",
     'if tokens and not is_fr_link(row):', 'if False:'),
    ("un lien vers /fr/… du site est aussi nommé « hors /fr/ du site »",
     'if tokens and not is_fr_link(row):', 'if tokens:'),
    ("les `/fr` nommés sont comptés zéro",
     'named[key] = named.get(key, 0) + tokens', 'named[key] = 0'),
    ("un lien extérieur qui porte `/fr` est nommé comme un lien du site",
     'where = {"externe": "extérieur", "sans_cible": "sans cible"}.get(',
     'where = {"sans_cible": "sans cible"}.get('),
    ("le rapport ne dit plus les liens hors /fr/ du site dont l'adresse porte `/fr`",
     '    if named:\n        lines.append("  dont dans', '    if False:\n        lines.append("  dont dans'),
    ("le rapport dit zéro pour les `/fr` des liens nommés",
     '            sum(named.values()),', '            0,'),
    ("« hors href » range de nouveau un `/fr` que porte un href",
     'if kind != "href"}', 'if True}'),
    ("le rapport ne nomme plus le `/fr` de l'adresse lue sur une page d'erreur",
     '        if page["kind"] == "erreur" and page.get("other_fr_hrefs"):', '        if False:'),
    ("une page du périmètre est répétée ligne à ligne pour un lien hors /fr/ du site",
     '        if page["kind"] == "erreur" and page.get("other_fr_hrefs"):', '        if page.get("other_fr_hrefs"):'),
]


def load(source):
    """Le module de l'instrument, depuis son fichier — ou depuis un texte muté."""
    spec = importlib.util.spec_from_loader("links_2173", loader=None, origin=str(TOOL))
    module = importlib.util.module_from_spec(spec)
    exec(compile(source, str(TOOL), "exec"), module.__dict__)
    return module


def independent_fetch(url, follow=True):
    """UN FAUX SITE ÉCRIT ICI. Rien ne vient de l'instrument : ni sa page, ni ses défauts.

    Des pages minimales — huit listes sans aucun lien de détail (l'article est donc
    dérivé du slug) — et UNE page, `/ru/Amis`, dont le sélecteur sert un lien
    `/fr/Actus`. Chaque autre page porte, en pied, un lien EXTÉRIEUR dont l'adresse
    contient `/fr` (celui que la préprod sert dans le pied de sa lettre d'information) :
    ce n'est pas un lien vers `/fr/…` du site, et le rapport doit le nommer.
    Les adresses en `/fr` répondent 404, sans corps.
    """
    if url == BASE + "/fr/Actus" or url.lower().startswith(BASE.lower() + "/fr"):
        return 404, url, {}, b""
    if url == BASE + "/ru/Amis":
        body = ('<html lang="ru-RU"><head></head><body><ul class="language-selector">'
                '<li class="nav-fr-fr"><a href="/fr/Actus">FR</a></li></ul>'
                '<a href="/">x</a></body></html>')
    else:
        body = ('<html lang="en-US"><head><link rel="alternate" hreflang="x-default" href="/">'
                '</head><body><a href="/">x</a>'
                '<a href="https://fr.sendinblue.com/legal/termsofuse/">cgu</a></body></html>')
    return 200, url, {}, body.encode("utf-8")


# Le pied de page du faux site : 56 pages du périmètre, moins `/ru/Amis` qui a le sien.
FOOTER = "extérieur : https://fr.sendinblue.com/legal/termsofuse/"
FOOTER_LINE = ("  dont dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : 55 — "
               + FOOTER + " (55)")


def contract(module, files=True):
    """Les vérifications, sur UN module chargé. Rend la liste des échecs (vide = contrat tenu).

    `files` : jouer aussi les vérifications qui écrivent sur disque (un dossier temporaire
    que le contrat crée et retire).
    """
    failures = []

    def expect(name, seen, detail=""):
        if not seen:
            failures.append("%s%s" % (name, " — %s" % detail if detail else ""))

    def site(**options):
        return module.run(BASE, module.synthetic_fetch(BASE, **options), pause=0)

    def page(markup, url=BASE + "/en/Actus"):
        return module.analyse_page(url, markup)

    # --- 1. le site sain : le 0 est-il celui d'un instrument qui voit ?
    good, code = site()
    core = [item for item in good["pages"] if item["kind"] != "erreur"]
    errors = [item for item in good["pages"] if item["kind"] == "erreur"]
    expect("site sain : code 0", code == 0, "code %r" % code)
    expect("site sain : 56 pages du périmètre, toutes en 200, sans erreur de lecture",
           len(core) == 56 and all(item["status"] == 200 and item["error"] is None for item in core))
    expect("site sain : aucun lien /fr/ servi", good["served"] == 0)
    expect("site sain : le contrôle inverse est joué et vu (1 lien fabriqué, 1 vu)",
           good["inverse_control"]["vu"] is True and good["inverse_control"]["attendu"] == 1
           and good["inverse_control"]["vu_n"] == 1, repr(good["inverse_control"]))
    expect("site sain : le plan du site est lu (40 adresses, aucune en /fr/)",
           good["sitemap"]["status"] == 200 and good["sitemap"]["entries"] == 40
           and good["sitemap"]["fr_entries"] == [])
    for item in core:
        own = urllib.parse.urlsplit(item["url"]).path
        if item["lang"] != "fr":
            if not own.startswith("/" + item["lang"]):
                expect("la page %s est servie sous son préfixe" % item["url"], False)
                continue
            own = own[len(item["lang"]) + 1:]
        where = "%s %s %s" % (item["kind"], item["lang"], own)
        expect("sélecteur de %s : vu par le conteneur ET par le parent li" % where,
               item["selector_detectors"] == ["conteneur", "li nav-xx-yy"],
               repr(item["selector_detectors"]))
        expect("sélecteur de %s : 8 ancres, pas les alternates" % where, len(item["selector"]) == 8)
        for lang in module.PREFIXED:
            expect("sélecteur de %s : une entrée vers /%s%s" % (where, lang, own),
                   [row["resolved"] for row in item["selector"] if row["class"] == "prefixe " + lang]
                   == [BASE + "/" + lang + own])
            expect("alternate %s de %s : vers /%s%s" % (module.CULTURES[lang], where, lang, own),
                   [row["resolved"] for row in item["alternates"]
                    if (row["hreflang"] or "").lower() == module.CULTURES[lang].lower()]
                   == [BASE + "/" + lang + own])
        expect("entrée FR du sélecteur de %s : sans préfixe" % where,
               [row["resolved"] for row in item["selector"]
                if row["li_class"].lower().startswith("nav-fr")] == [BASE + own])
        expect("alternates fr-FR et x-default de %s : sans préfixe" % where,
               [row["resolved"] for row in item["alternates"] if row["hreflang"] in ("fr-FR", "x-default")]
               == [BASE + own, BASE + own])
    expect("site sain : 8 pages d'erreur lues en 404 (1 adresse inexistante, 7 jumeaux), sans lien /fr/",
           len(errors) == 8 and all(item["status"] == 404 and item.get("hrefs", 0) > 0
                                    and item["fr_links"] == [] and item["error"] is None
                                    for item in errors),
           repr([(item["label"], item["status"]) for item in errors]))
    expect("site sain : les 7 jumeaux /fr/… sont les 5 routes, /Actus et l'article",
           sorted(item["label"] for item in errors) == sorted([module.ERROR_PROBE] + TWINS))
    expect("site sain : l'article de chaque liste est le premier lien de détail qu'elle sert, sauf `fa`",
           good["articles"]["fa"]["source"] == "slug (dérivée)"
           and all(good["articles"][lang]
                   == {"url": BASE + "/" + lang + "/Actus/details/slug-un", "source": "liste"}
                   for lang in module.PREFIXED if lang != "fa")
           and good["articles"]["fr"] == {"url": BASE + "/Actus/details/slug-un", "source": "liste"})
    text = module.report(good, 0, "synthétique")
    expect("rapport du site sain : la ligne du grain dit 0, le code dit 0, le plan du site est nommé",
           "LIENS SERVIS VERS /fr/… : 0 " in text and "code de sortie : 0" in text
           and "0 en /fr/" in text, text)
    # une page d'erreur qui porte, dans un `href`, un `/fr` qui n'est pas un lien vers
    # `/fr/…` du site : « hors href » ne doit pas l'engloutir, il doit être nommé à part
    shadow = dict(good, pages=[dict(item) for item in good["pages"]])
    probe = next((item for item in shadow["pages"] if item["label"] == module.ERROR_PROBE), None)
    if probe is None or "raw_kinds" not in probe:
        expect("la page d'erreur du site est lue ET analysée : son rapport peut être éprouvé", False)
    else:
        probe["raw_kinds"] = {"attribut:action": 1, "href": 1}
        probe["other_fr_hrefs"] = {FOOTER: 1}
        lines = module.report(shadow, 0, "x").splitlines()
        head = "  erreur site %s : hors href {'attribut:action': 1} — " % module.ERROR_PROBE
        named = ("  erreur site %s : `/fr` dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : "
                 "{'%s': 1}") % (module.ERROR_PROBE, FOOTER)
        expect("rapport d'une page d'erreur : un `/fr` que porte un href n'est pas « hors href », il est nommé",
               any(line.startswith(head) and "'href'" not in line for line in lines) and named in lines,
               "\n".join(line for line in lines if "hors href" in line or "adresse lue" in line))

    # --- 2. le site défectueux : chaque défaut est vu, à sa place, par son détecteur
    bad, code = site(defect=True)
    found = {}
    for item in bad["pages"]:
        if item.get("fr_links"):
            found[(item["kind"], item["lang"], item["label"])] = [
                (row["tag"], row["raw"], tuple(row["detectors"])) for row in item["fr_links"]]
    expect("site défectueux : code 1", code == 1, "code %r" % code)
    expect("4 défauts fabriqués : exactement 4 liens /fr/, sur 4 pages",
           bad["served"] == 4 and len(found) == 4 and sum(len(rows) for rows in found.values()) == 4)
    expect("défauts : chacun vu à sa place, par SON détecteur, dans sa forme servie",
           found == {
               ("route", "ar", "/"): [("a", BASE + "/fr/", ("conteneur", "li nav-xx-yy"))],
               ("route", "en", "/Amis"): [("a", BASE + "/FR/Actus", ())],
               ("article", "zh", BASE + "/zh/Actus/details/slug-un"):
                   [("link", BASE + "/fr/actus/details/slug-un", ("hreflang",))],
               ("erreur", "site", module.ERROR_PROBE):
                   [("a", BASE + "/fr/404-Error-Page", ("conteneur", "li nav-xx-yy"))]},
           repr(found))
    probed = [item for item in bad["pages"] if item["kind"] == "erreur"]
    expect("12 adresses sondées (1 inexistante, 7 jumeaux, 4 cibles de liens), toutes en 404",
           len(probed) == 12 and all(item["status"] == 404 for item in probed))
    expect("les 4 cibles de liens /fr/ servis sont sondées et marquées « lien servi »",
           sorted(item["url"] for item in probed if item["lien_servi"])
           == sorted([BASE + "/fr/", BASE + "/FR/Actus", BASE + "/fr/actus/details/slug-un",
                      BASE + "/fr/404-Error-Page"]))
    expect("défauts : le plan du site dit son adresse /fr/, sans la compter",
           bad["sitemap"]["fr_entries"] == [BASE + "/fr/Actus"] and bad["sitemap"]["entries"] == 41)
    text = module.report(bad, 1, "synthétique")
    listed = [line for line in text.splitlines() if line.startswith("  - ")]
    expect("rapport du site défectueux : la ligne du grain dit 4 ; 4 lignes nomment chaque lien et sa page",
           "LIENS SERVIS VERS /fr/… : 4 " in text and "code de sortie : 1" in text and len(listed) == 4
           and all(any(url in line for line in listed) for url in
                   [BASE + "/fr/", BASE + "/FR/Actus", BASE + "/fr/actus/details/slug-un",
                    BASE + "/fr/404-Error-Page"])
           and all(any(carrier in line for line in listed) for carrier in
                   [BASE + "/ar/", BASE + "/en/Amis", BASE + "/zh/Actus/details/slug-un",
                    BASE + module.ERROR_PROBE]), text)

    # --- 3. ce qui doit rendre 2 : l'inventaire ne conclut pas
    for name, options in (("une page non lue (500)", {"broken": BASE + "/en/R%C3%A8gles"}),
                          ("une page servie vide (200, aucun href)", {"empty": BASE + "/en/Amis"}),
                          ("une page d'erreur refusée par le réseau", {"down": BASE + module.ERROR_PROBE})):
        result, code = site(**options)
        expect("%s : code 2, une page nommée" % name,
               code == 2 and len(result["unreadable"]) == 1, "code %r, %r" % (code, result["unreadable"]))
    saved, module.FR_SEGMENT = module.FR_SEGMENT, "\x00aveugle"
    try:
        _, code = site(defect=True)
    finally:
        module.FR_SEGMENT = saved
    expect("détecteur aveugle : code 2, jamais 0 ni 1", code == 2, "code %r" % code)

    # --- 4. ce qui doit rendre 0 : une réponse concluante n'est pas une erreur d'instrument
    for name, options in (("des 404 sans corps", {"bare": True}),
                          ("un jumeau qui répond 500", {"failing": BASE + "/fr/Actus"}),
                          ("un plan du site illisible", {"broken": BASE + module.SITEMAP_PATH})):
        result, code = site(**options)
        expect("%s : code 0, rien à lire n'est pas une erreur" % name,
               code == 0 and result["unreadable"] == [], "code %r, %r" % (code, result["unreadable"]))
    alone, code = site(sitemap_defect=True)
    expect("une adresse /fr/ du plan du site, seule : information (code 0), dite dans le rapport",
           code == 0 and alone["served"] == 0
           and "1 en /fr/ : " + BASE + "/fr/Actus" in module.report(alone, 0, "synthétique"))
    unreadable = site(broken=BASE + module.SITEMAP_PATH)[0]
    line = next((item for item in module.report(unreadable, 0, "x").splitlines()
                 if item.startswith("plan du site")), "")
    expect("un plan du site non lu est dit « NON LU », jamais « 0 »",
           "NON LU" in line and "/fr/" not in line, line)
    twin = next((item for item in site(defect=True, redirect=BASE + "/fr/Actus")[0]["pages"]
                 if item["label"] == "/fr/Actus"), None)
    expect("un jumeau qui redirige (301) : la redirection est lue, pas suivie",
           twin is not None and twin["status"] == 301 and twin["location"] == BASE + "/actus"
           and "fr_links" not in twin, repr(twin))

    # --- 5. les règles, sur des littéraux écrits ici
    expect("un lien /fr/Actus est vu",
           [row["resolved"] for row in page('<a href="/fr/Actus">x</a>')["fr_links"]] == [BASE + "/fr/Actus"])
    built = page('<base href="%s/fr/"><a href="Actus">x</a>' % BASE)
    expect("<base href> + lien relatif : la cible de l'ancre est résolue contre la base",
           [row["resolved"] for row in built["fr_links"] if row["tag"] == "a"] == [BASE + "/fr/Actus"])
    expect("un lien /FR/Actus est vu, dans sa forme servie",
           [row["raw"] for row in page('<a href="/FR/Actus">x</a>')["fr_links"]] == ["/FR/Actus"])
    apart = page('<a href="/fr-FR/Actus">a</a><a href="/en/fr/x">b</a><a href="/french">c</a>'
                 '<a href="https://example.org/fr/x">d</a>')
    expect("forme culture, segment intérieur, /french, hôte extérieur : aucun n'est un lien /fr/",
           apart["fr_links"] == [] and apart["href_unexplained"] == 0 and apart["hrefs"] == 4)
    # attendus écrits ici, depuis les quatre littéraux ci-dessus (`/french` ne porte pas `/fr`)
    expect("les trois `/fr` que portent ces href sont nommés, avec l'adresse lue et leur rang",
           apart["other_fr_hrefs"] == {"du site, culture fr-fr : /fr-FR/Actus": 1,
                                       "du site, prefixe en : /en/fr/x": 1,
                                       "extérieur : https://example.org/fr/x": 1},
           repr(apart["other_fr_hrefs"]))
    expect("un lien vers /fr/Actus : un lien servi, jamais nommé « hors /fr/ du site »",
           len(page('<a href="/fr/Actus">x</a>')["fr_links"]) == 1
           and page('<a href="/fr/Actus">x</a>')["other_fr_hrefs"] == {})
    twice = page('<a href="/en/fr/x/fr/">x</a>')
    expect("un lien dont l'adresse porte deux `/fr` : les deux sont comptés et nommés, pas comptés comme lien /fr/",
           twice["fr_links"] == [] and twice["raw_kinds"] == {"href": 2}
           and twice["other_fr_hrefs"] == {"du site, prefixe en : /en/fr/x/fr/": 2},
           repr((twice["raw_kinds"], twice["other_fr_hrefs"])))
    quiet = page('<script>var u="/fr/Actus";</script>'
                 '<a onclick="location.href=\'/fr/Actus\'">c</a><!-- <a href="/fr/Actus">x</a> -->')
    expect("un /fr porté par un script, un autre attribut, un commentaire : nommé, jamais compté comme un lien",
           quiet["fr_links"] == [] and quiet["hrefs"] == 0 and quiet["href_gap"] == 0
           and quiet["raw_kinds"] == {"script_style": 1, "attribut:onclick": 1, "commentaire": 1},
           repr((quiet["fr_links"], quiet["href_gap"], quiet["raw_kinds"])))
    expect("un lien écrit dans un script n'est pas non plus un écart de lecture",
           page('<a href="/x">a</a><script>var t=\'<a href="/y">\';</script>')["href_gap"] == 0)
    cdata = page('<a href="/x">a</a><![CDATA[<a href="/y">]]>')
    expect("une construction que le parseur ne lit pas : un écart de lecture, jamais un 0",
           cdata["href_gap"] == 1 and module.page_error(dict(cdata, status=200)) is not None)
    coded = page('<a href="/fr&#65;x">a</a><a href="/x">b</a>')
    expect("un `/fr` que le texte porte dans un href et que le parseur ne rend pas : un écart, jamais un 0",
           coded["href_unexplained"] == 1 and module.page_error(dict(coded, status=200)) is not None)
    expect("une page servie sans aucun href est une erreur d'instrument",
           module.page_error(dict(page('<html lang="en-US"><body>rien</body></html>'), status=200))
           is not None)
    expect("une page saine n'a pas d'erreur", module.page_error(dict(apart, status=200)) is None)
    expect("ancre hreflang hors conteneur : vue comme sélecteur, par ce détecteur seul",
           [row["detectors"] for row in page('<a hreflang="fr-FR" href="/fr/Actus">x</a>')["selector"]]
           == [["hreflang"]])
    expect("la classe `lang-en` du body ne fait pas de la page un sélecteur",
           page('<html lang="en-US"><body class="lang-en lang-root-en"><a href="/x">a</a></body></html>')
           ["selector"] == [])
    error_page = page(module.synthetic_error_page(BASE, BASE + "/fr/Actus"), BASE + "/fr/Actus")
    expect("page d'erreur : le `action` du formulaire et le drapeau fr-FR.gif sont nommés, pas comptés",
           error_page["fr_links"] == []
           and error_page["raw_kinds"] == {"attribut:action": 1, "attribut:src": 1})
    expect("un attribut href répété : le premier gagne, comme dans un navigateur",
           [row["raw"] for row in page('<a href="/fr/Actus" href="/x">a</a>'
                                       '<a href="/x" href="/fr/Actus">b</a>')["links"]]
           == ["/fr/Actus", "/x"])

    # --- 6. un faux site écrit ici : rien de ce qui est exigé ne vient de l'instrument
    real_socket, socket.socket = socket.socket, None
    try:
        outside, code = module.run(BASE, independent_fetch, pause=0)
    finally:
        socket.socket = real_socket
    carrier = next((item for item in outside["pages"] if item.get("fr_links")), None)
    expect("faux site indépendant : code 1, UN lien /fr/, porté par /ru/Amis, forme servie /fr/Actus",
           code == 1 and outside["served"] == 1 and carrier is not None
           and carrier["url"] == BASE + "/ru/Amis"
           and [row["raw"] for row in carrier["fr_links"]] == ["/fr/Actus"]
           and [row["resolved"] for row in carrier["fr_links"]] == [BASE + "/fr/Actus"],
           "code %r, servi %r" % (code, outside["served"]))
    expect("faux site indépendant : le lien est rangé parmi les entrées du sélecteur",
           carrier is not None
           and [row["detectors"] for row in carrier["fr_links"]] == [["conteneur", "li nav-xx-yy"]])
    expect("faux site indépendant : les 8 listes sans lien de détail donnent 8 articles dérivés du slug",
           all(item["source"] == "slug (dérivée)" for item in outside["articles"].values()))
    aimed = [item for item in outside["pages"] if item["lien_servi"]]
    expect("faux site indépendant : l'adresse visée est sondée, en 404, marquée « lien servi »",
           len(aimed) == 1 and aimed[0]["url"] == BASE + "/fr/Actus" and aimed[0]["status"] == 404)
    expect("faux site indépendant : le rapport rendu dit 1 lien et le code 1",
           "LIENS SERVIS VERS /fr/… : 1 " in module.report(outside, 1, "x")
           and "code de sortie : 1" in module.report(outside, 1, "x"))
    outside_text = module.report(outside, 1, "x")
    # 56 pages du périmètre, moins `/ru/Amis` : 55 pieds de page portent le lien extérieur
    expect("faux site indépendant : le lien extérieur `https://fr.…` est nommé 55 fois, comme hors /fr/ du site",
           FOOTER_LINE in outside_text.splitlines()
           and all(item["other_fr_hrefs"] == {FOOTER: 1} for item in outside["pages"]
                   if item["kind"] != "erreur" and item["url"] != BASE + "/ru/Amis"),
           "\n".join(line for line in outside_text.splitlines() if "dont dans" in line))
    # l'adresse inexistante est ici servie en 200 avec le pied de page : c'est la seule page
    # d'erreur lue — un total, une ligne pour elle, rien pour les 55 pages du périmètre
    footer_lines = [line for line in outside_text.splitlines() if FOOTER in line]
    expect("faux site indépendant : le pied de page est nommé par un total et UNE fois pour la page "
           "d'erreur lue, pas une ligne par page du périmètre",
           footer_lines == [FOOTER_LINE,
                            "  erreur site %s : `/fr` dans l'adresse lue d'un lien qui n'est PAS vers /fr/… du site : "
                            "{'%s': 1}" % (module.ERROR_PROBE, FOOTER)],
           "\n".join(footer_lines))
    expect("un relevé dit son heure de début et son heure de fin",
           good["measured_end_utc"] >= good["measured_utc"]
           and "(mesuré de %s à %s)" % (good["measured_utc"], good["measured_end_utc"])
           in module.report(good, 0, "x").splitlines()[0])

    # --- 7. l'accès véritable : GET seul, sans corps
    seen = []

    class Opener:
        def open(self, request, timeout=None):
            seen.append(request)
            raise urllib.error.HTTPError(request.full_url, 404, "Introuvable", {}, io.BytesIO(b"page"))

    real_build = urllib.request.build_opener
    urllib.request.build_opener = lambda *_handlers: Opener()
    try:
        status, _final, _headers, body = module.make_fetch(5)(BASE + "/fr/Actus", follow=False)
    finally:
        urllib.request.build_opener = real_build
    expect("le véritable accès n'envoie qu'un GET, sans corps, sous un User-Agent nommé, sans cache",
           len(seen) == 1 and seen[0].get_method() == "GET" and seen[0].data is None
           and seen[0].get_header("User-agent") == module.UA
           and seen[0].get_header("Cache-control") == "no-cache"
           and status == 404 and body == b"page", repr(seen))
    expect("une pause d'au moins 300 ms entre deux GET par défaut", module.PAUSE >= 0.3)

    # --- 8. jamais deux relevés mélangés ; rien d'écrit sans `--save-dir`
    if files:
        workdir = tempfile.mkdtemp(prefix="p24-75-contrat-")
        here = os.getcwd()
        try:
            target = os.path.join(workdir, "releve-1")
            result, _code = module.run(BASE, module.synthetic_fetch(BASE), pause=0, save_dir=target)
            names = sorted(os.listdir(target))
            expect("les pages servies sont écrites dans le dossier neuf : 64 pages et le plan du site",
                   result["code"] == 0 and len(names) == 65 and names[-1] == "sitemap.xml"
                   and sum(1 for name in names if "_erreur_" in name) == 8,
                   "%d fichiers" % len(names))
            try:
                module.run(BASE, module.synthetic_fetch(BASE), pause=0, save_dir=target)
            except FileExistsError:
                pass
            else:
                expect("un dossier de relevé qui existe déjà est refusé", False)
            expect("un dossier refusé n'a rien reçu de plus", sorted(os.listdir(target)) == names)
            os.chdir(workdir)
            try:
                code = module.run(BASE, module.synthetic_fetch(BASE), pause=0)[1]
            finally:
                os.chdir(here)
            expect("sans `save_dir` : code 0 et rien d'écrit dans le dossier courant",
                   code == 0 and os.listdir(workdir) == ["releve-1"], repr(os.listdir(workdir)))
        finally:
            os.chdir(here)
            shutil.rmtree(workdir, ignore_errors=True)
    return failures


def play(source, files=False):
    """Charge un texte source et joue le contrat. Rend (échecs ou None, plantage ou None)."""
    try:
        module = load(source)
    except BaseException as exc:  # noqa: BLE001 - un plantage au chargement est un constat
        return None, exc
    try:
        return contract(module, files=files), None
    except BaseException as exc:  # noqa: BLE001 - le contrat n'est pas tenu : il a planté
        return ["plantage pendant le contrat : %s: %s" % (exc.__class__.__name__, exc)], None


def self_test():
    """Le contrôle inverse du contrat lui-même.
    (a) un mutant NUL (un commentaire changé) le laisse vert : sinon chaque mutant
        mourrait pour une raison qui n'est pas la sienne ;
    (b) un mutant HORS batterie (une route retirée) le fait tomber : les vérifications ne
        sont pas taillées sur la liste ;
    (c) le contrat AVEUGLE (toute vérification rendue vraie) ne tue aucun mutant : les
        mises à mort viennent des vérifications, pas du mécanisme de chargement.
    """
    anchor = "# seconde entre deux GET : un seul fil, une seule station"
    null = play(SOURCE.replace(anchor, "# (commenté)")) if anchor in SOURCE else (None, None)
    off = play(SOURCE.replace('ROUTES = ["/", "/Argumentation"', 'ROUTES = ["/Argumentation"'))
    global contract
    real_contract, contract = contract, lambda module, files=True: []
    try:
        blind = [name for name, old, new in MUTANTS if play(SOURCE.replace(old, new)) != ([], None)]
    finally:
        contract = real_contract
    checks = [
        ("mutant nul : le contrat reste vert", null == ([], None)),
        ("mutant hors batterie (une route retirée) : le contrat tombe", bool(off[0])),
        ("contrat aveugle : aucun mutant n'est tué, ils survivent tous", not blind),
    ]
    unseen = [name for name, seen in checks if not seen]
    for name, seen in checks:
        print("  %-72s %s" % (name, "vu" if seen else "NON VU"))
    print("self-test du contrat : %d contrôles joués, %d échecs" % (len(checks), len(unseen)))
    return 0 if not unseen else 2


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if "--self-test" in sys.argv[1:]:
        return self_test()
    held, crash = play(SOURCE, files=True)
    if crash is not None or held is None:
        print("ERREUR : l'instrument ne se charge pas — %r" % crash)
        return 1
    if held:
        # Source non muté rouge : chaque mutant mourrait pour une raison qui n'est pas la
        # sienne. La batterie n'est pas jouée — le chiffre « tués » ne vaudrait rien.
        print("contrat : %d échecs sur le source NON muté — les mutants ne sont pas joués" % len(held))
        for line in held[:40]:
            print("  ÉCHEC %s" % line)
        return 1
    print("contrat : tenu sur le source non muté")
    killed, survivors, refused, anchors = 0, [], [], []
    for name, old, new in MUTANTS:
        if SOURCE.count(old) != 1:
            anchors.append(name)
            continue
        failures, crash = play(SOURCE.replace(old, new), files=(name == FILES_MUTANT))
        if crash is not None:
            refused.append((name, crash))
        elif failures:
            killed += 1
            print("  tué   %s — par : %s" % (name, failures[0][:120]))
        else:
            survivors.append(name)
    print("mutants : %d joués ; tués : %d ; survivants : %d ; plantages au chargement : %d ; "
          "ancres perdues ou ambiguës : %d"
          % (len(MUTANTS), killed, len(survivors), len(refused), len(anchors)))
    for name, exc in refused:
        print("  PLANTAGE AU CHARGEMENT %s — %r" % (name, exc))
    for name in anchors:
        print("  ANCRE PERDUE OU AMBIGUË %s" % name)
    for name in survivors:
        print("  SURVIVANT %s" % name)
    return 0 if not survivors and not refused and not anchors else 1


if __name__ == "__main__":
    sys.exit(main())
