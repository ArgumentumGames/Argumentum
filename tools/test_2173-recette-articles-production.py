#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la recette des 7 articles d'Actus (#2173) — hors ligne, std-lib seulement.

    python tools/test_2173-recette-articles-production.py

CONDITION D'EXECUTION : OFFLINE. `run()` de la recette est executee EN ENTIER, `fetch`
remplacee par un faux qui sert un site SYNTHETIQUE dans la forme mesuree sur la
production (29/11/2026 et 03/12/2026 : bloc `app-news5-detail`, listes `/actus` sans prefixe pour le
francais et `/<lang>/Actus` ailleurs, 12 articles dont 7 nouveaux, illustration sur
raw.githubusercontent.com, ligne Sources par un lien `github.com/<depot>/blob/<commit ou branche>/`).
Aucun DNS, aucun reseau. Le site reel n'est JAMAIS demande par ce fichier.

La coupe des pages est DELIBEREMENT differente de la production : un des 7
articles nouveaux est pose en page 2. Sans cela, un mutant "page 1 seulement"
verrait les 7 articles et passerait -- la traversee des pages doit porter du
poids, et pas seulement le nombre de requetes.

CE QUI EST EPINGLE (22 cas) :
  1. Site sain (cas 1) : 344 constats OK (56 pages x 6 + 8 listes), 0 ECHEC, 0 ERREUR,
     1 ECART (`/fr/Actus` a 404, le francais etant servi sans prefixe), code 0 — en 81
     requetes : 1 controle inverse, 56 details, 7 illustrations (une par article,
     partagee par les 8 langues : un meme octet n'est pas redemande), 16 pages de
     liste, 1 sonde de prefixe.
  2. Defaut de production (cas 2) : la liste `fa` omet les 7 articles -> UN ECHEC,
     qui nomme les 7 slugs ; les 42 constats de detail `fa` restent OK ; code 1.
  3. Repli francais (cas 3) : le corps francais servi sous `en` -> ECHEC « identique au
     francais », sur CETTE page seulement (l'ecriture est latine des deux cotes : seul
     la comparaison au corps francais voit le repli).
  4. Ecriture (cas 4 a 6) : un corps latin sous `ru`, un corps arabe sans lettre persane
     sous `fa`, un corps persan sous `ar` -> ECHEC nomme. Un corps persan sous `fa` et un
     corps arabe sous `ar` restent OK.
  5. Sources (cas 7, 8, 19, 20, 21, 22) : ligne absente -> 8 ECHEC (un par langue) ; un
     article citant UN AUTRE depot (jsboige/CoursIA) reste OK — le depot n'est pas
     presuppose ; un lien de sources present dans UNE langue seulement -> ECHEC « liens
     differents du francais » ; un lien `blob/main/` (convention #2402) EST une source ;
     un lien `tree/` n'en est pas une ; la branche PARTICIPE a la comparaison entre
     langues (`main` en francais, `master` en anglais -> 7 ECHEC).
  6. Illustration (cas 9) : une image differente de celle du francais, une image en 404.
  7. Residu markdown (cas 10) : nomme les residus vus.
  8. Culture (cas 11) : une page pt servie en-US -> ECHEC « servi, attendu ».
  9. Aucune ligne ne saute (cas 12, 13) : 404, redirection, erreur reseau, bloc absent
     -> un constat ECHEC ou ERREUR pour la page, jamais un OK ni une ligne absente.
 10. Onglet colle (cas 14) : un ECART, code 0 sans `--strict`, code 1 avec.
 11. Controle inverse (cas 15) : un slug inexistant qui repond 200 -> code 2, UN seul
     constat ERREUR : l'instrument ne voit pas un echec, la recette ne conclut pas.
 12. Formes epinglees en LITTERAUX (cas 16 a 18) : cultures et prefixes, deux
     environnements, les 7 slugs, les chemins de liste et de detail.

FORME DES LISTES (cas 16). Le montage d'origine de ce fichier servait une liste en
`app-news5-item`, de href RELATIF : ce n'est pas la forme servie (reserve 1 de la
contre-revue de #2432). Mesure du 03/12/2026, en lecture seule, sur les 8 pages de
liste de production : `app-news5-item` 0 fois ; le servi est un conteneur
`app-news5-details-link` portant en premier enfant une ancre `link-overlay` SANS
TEXTE, de href ABSOLU. Le site synthetique sert desormais cette forme
(FORME_SERVIE_ITEM) ; la forme d'origine reste epinglee en litteral
(FORME_RELATIVE_ITEM) et le motif des liens doit voir les deux.
"""
import contextlib
import importlib.util
import io
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "docs", "dnn-localization", "2173-recette-articles-production.py")

BASE = "https://recette.invalid"
OLD = ["vieux-1", "vieux-2", "vieux-3", "vieux-4", "vieux-5"]
BODY = {
    "fr": " ".join(["mot"] * 200),
    "en": " ".join(["word"] * 200),
    "es": " ".join(["palabra"] * 200),
    "pt": " ".join(["palavra"] * 200),
    "ru": " ".join([u"слово"] * 200),
    "ar": " ".join([u"العربية"] * 200),
    "fa": " ".join([u"پاکگژچی"] * 200),
    "zh": " ".join([u"谟误"] * 300),
}
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR", "es": "es-ES",
            "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
SLUGS = [
    "argumentum-du-jeu-de-cartes-au-depot-reproductible",
    "chaque-sophisme-a-sa-place-l-ontologie-d-argumentum-et-le-format-aif",
    "la-descente-guidee-dans-l-arbre-le-plugin-argumentum-du-projet-epita",
    "des-carnets-de-cours-lisent-le-jeu-argumentum-dans-coursia",
    "sophismes-x-scenarios-le-jeu-comme-jeu-de-donnees",
    "la-dette-d-irreversibilite-du-discours-une-prediction-posee-sur-le-corpus-d-argumentum",
    "le-site-argumentum-en-huit-langues",
]

# --- Forme SERVIE d'un item de liste d'Actus.
# Mesure du 03/12/2026, en lecture seule (GET sans login ni cookie) sur les 8 pages
# de liste de production (/actus et /<lang>/Actus pour en, ru, pt, es, ar, fa, zh) :
# les 8 portent la meme forme -- `app-news5-item` 0 fois, `app-news5-details-link` et
# `link-overlay` 10 fois chacune, 10 liens de detail de href ABSOLU. Balises et
# attributs retranscrits tels que servis ; textes (titre, date, teaser, libelles)
# raccourcis, dans la langue de la page en. Les %s sont, dans l'ordre : href de
# l'ancre, illustration, alternative, titre, lien de categorie, teaser.
SERVEUR_SERVI = "https://www.argumentum.games"
FORME_SERVIE_ITEM = (
    u'<div class="app-news5-details-link">\n'
    u'          <a class="link-overlay" href="%s"></a>\n'
    u'          <div class="row">\n'
    u'            <div class="mb-3 mb-md-0 col-12 col-md-6 col-lg-4">\n'
    u'<div class="app-news5-img">\n'
    u'  <span class="overlay"></span>\n'
    u'  <img loading="lazy" class="img-fluid"\n'
    u"    src='%s'\n"
    u'    alt="%s" />\n'
    u'</div>\n'
    u'            </div>\n'
    u'            <div class="col-12 col-md-6 col-lg-8">\n'
    u'<div class="app-text">\n'
    u'  <div></div>\n'
    u"  <h2 class='app-news5-list'>%s</h2>\n"
    u"  <span class='app-news5-date app-date-border'>11/9/2026</span>\n"
    u'    <span class="app-news5-categories">\n'
    u"        <a href='%s'>Releases</a>\n"
    u'    </span>\n'
    u'  <p>%s</p>\n'
    u'</div>\n'
    u'<span class="app-news5-readmore">read more \u203a</span>\n'
    u'            </div>\n'
    u'          </div>\n'
    u'        </div>')

# Forme du montage d'origine (PR #2432) : classe `app-news5-item`, href RELATIF,
# guillemets simples, texte = slug. Elle n'est PAS servie (mesure ci-dessus). Elle
# reste epinglee : le motif des liens ne doit dependre ni d'une classe ni de
# l'origine de l'URL, et un href entre guillemets simples doit rester vu.
FORME_RELATIVE_ITEM = u'<div class="app-news5-item"><a href=\'/en/Actus/details/%s\'>%s</a></div>'


def served_item(lang, slug):
    """Un item de liste dans la forme SERVIE : ancre sans texte, href ABSOLU sur le
    domaine servi, chemin de detail de la langue (FR sans prefixe)."""
    listing = "/actus" if lang == "fr" else "/%s/Actus" % lang
    return FORME_SERVIE_ITEM % (
        SERVEUR_SERVI + mod_detail_path(lang, slug), image_url("A7"), slug, slug,
        SERVEUR_SERVI + listing + "?category=sorties", "accroche")


def load():
    """Module frais a chaque chargement : un cas peut remplacer `fetch` sans fuiter."""
    spec = importlib.util.spec_from_file_location("recette_2173", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def detail_url(lang, slug):
    return BASE + mod_detail_path(lang, slug)


def mod_detail_path(lang, slug):
    return "/actus/details/%s" % slug if lang == "fr" else "/%s/Actus/details/%s" % (lang, slug)


def image_url(code):
    return ("https://raw.githubusercontent.com/ArgumentumGames/Argumentum/981e5233/"
            "docs/publication/articles/illustrations/%s.png" % code)


def sources_html(code):
    if code == "A4":
        return ("<p><em>Sources</em> : <a href='https://github.com/jsboige/CoursIA/blob/"
                "7eea21ebefe/README.md'>lire</a></p>")
    return ("<p><em>Sources</em> : <a href=\"https://github.com/ArgumentumGames/Argumentum/blob/"
            "33f25e82/Cards/Fallacies/x.csv\">lire</a></p>")


class FakeSite(object):
    """Site synthetique. `mutations` : (lang, code) -> dict de surcharges, appliquees a
    la page de detail ; `listing_omits` : langues dont la liste omet les 7 articles ;
    `inverse_status` : statut servi pour un slug inconnu (404 sur un site sain)."""

    def __init__(self, mutations=None, listing_omits=(), inverse_status=404, image_down=()):
        self.mutations = mutations or {}
        self.listing_omits = set(listing_omits)
        self.inverse_status = inverse_status
        self.image_down = set(image_down)
        self.requests = []

    def detail(self, lang, code):
        slug = SLUGS[int(code[1:]) - 1]
        change = dict(self.mutations.get((lang, code), {}))
        status = change.pop("status", 200)
        final = change.pop("final", None)
        culture = change.pop("culture", CULTURES[lang])
        body = change.pop("body", BODY[lang])
        block = change.pop("block", None)
        sources = "" if change.pop("no_sources", False) else sources_html(code)
        sources += change.pop("extra_sources", "")
        image = change.pop("image", image_url(code))
        title = "Titre-%s-%s" % (lang, code)
        glue = change.pop("glue", False)
        if change:
            raise AssertionError("surcharges inconnues : %s" % sorted(change))
        if block is None:
            block = ("<div class='app-news5 app-news5-detail'><div class='app-news5-content'>"
                     "<h2>%s</h2><p>%s</p>%s%s</div></div>" % (
                         title, body, sources,
                         "<img src='%s?w=800&amp;quality=80'>" % image))
        listing_label = "Actualités" if lang == "fr" else "News"
        tab = "03/11/2026 - %s%s%s | Argumentum" % (
            title, "" if glue else " — ", listing_label)
        page = ("<html lang='%s' dir='%s'><head><title>%s</title></head><body>"
                "<div id='dnn_ContentPane'><div class='DnnModule'>%s<!-- End_Module[588] -->"
                "</div></div></body></html>" % (culture, "rtl" if lang in ("ar", "fa") else "ltr",
                                               tab, block))
        return status, final or detail_url(lang, slug), {}, page.encode("utf-8")

    def listing(self, lang, page_no):
        new = [] if lang in self.listing_omits else SLUGS
        # 12 articles, 10 par page. La coupe est DELIBEREMENT differente de la
        # production : un des 7 nouveaux est pose en page 2 (la production sert
        # les 7 nouveaux en page 1). Sans cela, un mutant "page 1 seulement"
        # verrait les 7 articles et passerait : la traversee des pages doit
        # porter du poids.
        items = new[:6] + OLD[:4] + new[6:] + OLD[4:]
        window = items[(page_no - 1) * 10: page_no * 10]
        links = "".join(served_item(lang, slug) for slug in window)   # la forme servie
        path = "/actus" if lang == "fr" else "/%s/Actus" % lang
        final = BASE + path + ("" if page_no == 1 else "?page=%d" % page_no)
        page = ("<html lang='%s'><head><title>liste</title></head><body>%s</body></html>" % (
            CULTURES[lang], links)).encode("utf-8")
        return 200, final, {}, page

    def fetch(self, url, timeout):
        self.requests.append(url)
        if url == BASE + mod_detail_path("en", "controle-inverse-slug-inexistant"):
            return self.inverse_status, url, {}, b"<html><body>rien</body></html>"
        if url.startswith("https://raw.githubusercontent.com/"):
            status = 404 if url.split("?")[0] in self.image_down else 200
            return status, url, {"Content-Type": "image/png"}, b"\x89PNG" * 100
        if url == BASE + "/fr/Actus":
            return 404, url, {}, b"<html><body>404</body></html>"
        for lang in CULTURES:
            for page_no in (1, 2):
                path = "/actus" if lang == "fr" else "/%s/Actus" % lang
                wanted = BASE + path + ("" if page_no == 1 else "/page/%d" % page_no)
                if lang == "fr" and page_no == 2:
                    wanted = BASE + "/Actus/page/2"
                if url == wanted:
                    return self.listing(lang, page_no)
            if url == BASE + mod_detail_path(lang, "controle-inverse-slug-inexistant"):
                return self.inverse_status, url, {}, b"<html><body>rien</body></html>"
            for index, slug in enumerate(SLUGS):
                if url == detail_url(lang, slug):
                    change = self.mutations.get((lang, "A%d" % (index + 1)), {})
                    if change.get("raise"):
                        raise IOError("reseau")
                    return self.detail(lang, "A%d" % (index + 1))
        return 404, url, {}, b"<html><body>404</body></html>"


def run_on(site, strict=False):
    mod = load()
    mod.fetch = site.fetch
    rows, code = mod.run(BASE, 5, strict=strict)
    return mod, rows, code


def of(rows, lang, code, constat):
    return [r for r in rows if r["lang"] == lang and r["article"] == code and r["constat"] == constat]


def tally(rows):
    out = {}
    for row in rows:
        out[row["verdict"]] = out.get(row["verdict"], 0) + 1
    return out


class RecetteContract(unittest.TestCase):

    def test_01_site_sain(self):
        site = FakeSite()
        mod, rows, code = run_on(site)
        self.assertEqual(tally(rows), {"OK": 344, "ECART": 1})
        self.assertEqual(code, 0)
        self.assertEqual(len(site.requests), 81)
        self.assertEqual(len(of(rows, "fr", "-", "prefixe-fr")), 1)
        self.assertEqual(of(rows, "fr", "-", "prefixe-fr")[0]["verdict"], "ECART")
        for lang in CULTURES:
            self.assertEqual(of(rows, lang, "-", "liste")[0]["verdict"], "OK", lang)
            for index in range(1, 8):
                code_a = "A%d" % index
                for constat in ("culture", "bloc", "langue-corps", "image", "sources", "marqueur"):
                    self.assertEqual(len(of(rows, lang, code_a, constat)), 1, (lang, code_a, constat))
                    self.assertEqual(of(rows, lang, code_a, constat)[0]["verdict"], "OK", (lang, code_a, constat))

    def test_02_liste_fa_omet_les_7_articles_defaut_de_production(self):
        site = FakeSite(listing_omits=["fa"])
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertEqual((echecs[0]["lang"], echecs[0]["constat"]), ("fa", "liste"))
        for slug in SLUGS:
            self.assertIn(slug, echecs[0]["detail"])
        self.assertEqual(code, 1)
        self.assertEqual(sum(1 for r in rows if r["lang"] == "fa" and r["verdict"] == "OK"), 42)

    def test_03_repli_francais_sous_en(self):
        site = FakeSite(mutations={("en", "A1"): {"body": BODY["fr"]}})
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] != "OK" and r["constat"] != "prefixe-fr"]
        self.assertEqual(len(echecs), 1)
        self.assertEqual((echecs[0]["lang"], echecs[0]["article"], echecs[0]["constat"]),
                         ("en", "A1", "langue-corps"))
        self.assertIn("identique au francais", echecs[0]["detail"])
        self.assertEqual(code, 1)

    def test_04_ecriture_dominante_fausse(self):
        site = FakeSite(mutations={("ru", "A2"): {"body": " ".join(["texte"] * 200)}})
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertIn("ecriture dominante", echecs[0]["detail"])

    def test_05_fa_sans_lettre_persane(self):
        site = FakeSite(mutations={("fa", "A3"): {"body": BODY["ar"]}})
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertIn("aucune lettre persane", echecs[0]["detail"])

    def test_06_ar_avec_lettres_persiennes(self):
        site = FakeSite(mutations={("ar", "A3"): {"body": BODY["fa"]}})
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertIn("corps fa sous une page ar", echecs[0]["detail"])

    def test_07_sources_absentes(self):
        site = FakeSite(mutations={(lang, "A3"): {"no_sources": True} for lang in CULTURES})
        mod, rows, code = run_on(site)
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 8)
        self.assertTrue(all(r["constat"] == "sources" for r in echecs))

    def test_08_sources_autre_depot_reste_ok(self):
        site = FakeSite()
        mod, rows, code = run_on(site)
        for lang in CULTURES:
            row = of(rows, lang, "A4", "sources")[0]
            self.assertEqual(row["verdict"], "OK")
            self.assertIn("jsboige/CoursIA", row["detail"])

    def test_09_illustration(self):
        other = image_url("A9")
        mod, rows, code = run_on(FakeSite(mutations={("en", "A2"): {"image": other}}))
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertIn("image differente du francais", echecs[0]["detail"])
        mod2, rows2, code2 = run_on(FakeSite(image_down={image_url("A5")}))
        echecs2 = [r for r in rows2 if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs2), 8)
        self.assertTrue(all(r["constat"] == "image" and r["article"] == "A5" for r in echecs2))
        self.assertIn("statut 404", echecs2[0]["detail"])
        self.assertEqual(code2, 1)

    def test_10_residu_markdown_nomme(self):
        site = FakeSite(mutations={("pt", "A4"): {"body": BODY["pt"] + " du **gras** et `code`"}})
        mod, rows, code = run_on(site)
        row = of(rows, "pt", "A4", "marqueur")[0]
        self.assertEqual(row["verdict"], "ECHEC")
        self.assertEqual(row["detail"], "**, `")

    def test_11_culture_servie_fausse(self):
        site = FakeSite(mutations={("pt", "A6"): {"culture": "en-US"}})
        mod, rows, code = run_on(site)
        row = of(rows, "pt", "A6", "culture")[0]
        self.assertEqual(row["verdict"], "ECHEC")
        self.assertIn("servi 'en-US', attendu 'pt-BR'", row["detail"])

    def test_12_page_non_lue_rend_toujours_un_constat(self):
        mutations = {
            ("zh", "A7"): {"status": 404},
            ("ar", "A7"): {"final": BASE + "/ar/Actus"},
            ("es", "A7"): {"raise": True},
        }
        site = FakeSite(mutations=mutations)
        mod, rows, code = run_on(site)
        self.assertIn("404", of(rows, "zh", "A7", "statut")[0]["detail"])
        self.assertIn("redirige", of(rows, "ar", "A7", "statut")[0]["detail"])
        self.assertEqual(of(rows, "es", "A7", "statut")[0]["verdict"], "ERREUR")
        self.assertEqual([r["constat"] for r in rows if r["lang"] == "es" and r["article"] == "A7"],
                         ["statut"])
        self.assertEqual(code, 1)

    def test_13_bloc_absent(self):
        site = FakeSite(mutations={("en", "A3"): {"block": "<div class='app-news5-content'></div>"}})
        mod, rows, code = run_on(site)
        consts = [(r["constat"], r["verdict"]) for r in rows if r["lang"] == "en" and r["article"] == "A3"]
        self.assertEqual(consts, [("culture", "OK"), ("bloc", "ERREUR")])

    def test_14_onglet_colle_est_un_ecart(self):
        site = FakeSite(mutations={("en", "A1"): {"glue": True}})
        mod, rows, code = run_on(site)
        self.assertEqual(of(rows, "en", "A1", "onglet-colle")[0]["verdict"], "ECART")
        self.assertEqual(code, 0)
        mod_s, rows_s, code_s = run_on(FakeSite(mutations={("en", "A1"): {"glue": True}}), strict=True)
        self.assertEqual(code_s, 1)
        self.assertEqual(of(rows_s, "en", "A1", "onglet-colle")[0]["verdict"], "ECHEC")

    def test_15_controle_inverse_non_vu(self):
        site = FakeSite(inverse_status=200)
        mod, rows, code = run_on(site)
        self.assertEqual(code, 2)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["verdict"], "ERREUR")
        self.assertEqual(rows[0]["constat"], "controle inverse (slug inexistant doit rendre 404)")
        self.assertEqual(len(site.requests), 1)

    def test_16_formes_epinglees(self):
        mod = load()
        self.assertEqual([l[0] for l in mod.LANGS], ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"])
        self.assertEqual([l[2] for l in mod.LANGS],
                         ["fr-FR", "en-US", "ru-RU", "pt-BR", "es-ES", "ar-SA", "fa-IR", "zh-CN"])
        self.assertEqual([a[2] for a in mod.ARTICLES], SLUGS)
        self.assertEqual([a[1] for a in mod.ARTICLES],
                         ["#2174", "#2175", "#2176", "#2177", "#2178", "#2179", "#2180"])
        self.assertEqual(mod.ENVS, {"prod": "https://www.argumentum.games",
                                    "preprod": "https://dnn.argumentum.myia.io"})
        # Formes de LISTE. La forme servie, en litteral : conteneur, ancre SANS texte
        # en premier enfant, titre dans un h2 (guillemets simples).
        self.assertEqual(FORME_SERVIE_ITEM.count("%s"), 6)
        self.assertTrue(FORME_SERVIE_ITEM.startswith(
            u'<div class="app-news5-details-link">\n'
            u'          <a class="link-overlay" href="'), FORME_SERVIE_ITEM[:120])
        self.assertIn(u'"></a>\n', FORME_SERVIE_ITEM)
        self.assertIn(u"<h2 class='app-news5-list'>%s</h2>", FORME_SERVIE_ITEM)
        self.assertNotIn("app-news5-item", FORME_SERVIE_ITEM)
        for lang, chemin in (("fr", "/actus/details/s"), ("en", "/en/Actus/details/s"),
                             ("zh", "/zh/Actus/details/s")):
            self.assertIn(u'<a class="link-overlay" href="%s%s"></a>' % (SERVEUR_SERVI, chemin),
                          served_item(lang, "s"), lang)
        self.assertEqual(FORME_RELATIVE_ITEM, u'<div class="app-news5-item">'
                         u"<a href='/en/Actus/details/%s'>%s</a></div>")
        # Le motif des liens voit les deux formes : 10 items servis, dont un lien de
        # categorie qui n'est pas un lien de detail.
        servie = "".join(served_item("en", slug) for slug in SLUGS + OLD)
        self.assertEqual(mod.listed_slugs([servie]), SLUGS + OLD)
        relative = FORME_RELATIVE_ITEM % ("a-one", "x") + FORME_RELATIVE_ITEM % ("b-two", "y")
        self.assertEqual(mod.listed_slugs([relative]), ["a-one", "b-two"])
        # Le site synthetique sert la forme servie, dans les 8 langues.
        for lang in CULTURES:
            page = FakeSite().listing(lang, 1)[3].decode("utf-8")
            self.assertEqual(page.count('class="app-news5-details-link"'), 10, lang)
            self.assertEqual(page.count('class="link-overlay"'), 10, lang)
            self.assertEqual(page.count("app-news5-item"), 0, lang)
            self.assertNotIn(u'href="/', page, lang)
            self.assertEqual(mod.listed_slugs([page]), SLUGS[:6] + OLD[:4], lang)
        page2 = FakeSite().listing("en", 2)[3].decode("utf-8")
        self.assertEqual((page2.count('class="link-overlay"'), mod.listed_slugs([page2])),
                         (2, [SLUGS[6]] + OLD[4:]))

    def test_17_chemins(self):
        mod = load()
        self.assertEqual(mod.listing_path("", 1), "/actus")
        self.assertEqual(mod.listing_path("", 2), "/Actus/page/2")
        self.assertEqual(mod.listing_path("fa", 1), "/fa/Actus")
        self.assertEqual(mod.listing_path("fa", 2), "/fa/Actus/page/2")
        self.assertEqual(mod.detail_path("", "s"), "/actus/details/s")
        self.assertEqual(mod.detail_path("zh", "s"), "/zh/Actus/details/s")

    def test_19_liens_de_sources_differents_du_francais(self):
        extra = "<p><a href='https://github.com/ArgumentumGames/Argumentum/blob/abcdef123/y'>y</a></p>"
        mod, rows, code = run_on(FakeSite(mutations={("en", "A2"): {"extra_sources": extra}}))
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 1)
        self.assertEqual((echecs[0]["lang"], echecs[0]["article"], echecs[0]["constat"]),
                         ("en", "A2", "sources"))
        self.assertIn("liens differents du francais", echecs[0]["detail"])
        self.assertIn("abcdef123", echecs[0]["detail"])
        self.assertEqual(code, 1)

    def test_20_sources_sur_branche_sont_vues(self):
        """Un lien `blob/main/` est une source (convention #2402 : liens sur main)."""
        main_link = ("<p><a href='https://github.com/ArgumentumGames/Argumentum/blob/main/"
                     "Cards/Fallacies/x.csv'>lire</a></p>")
        mutations = {(lang, "A2"): {"no_sources": True, "extra_sources": main_link} for lang in CULTURES}
        mod, rows, code = run_on(FakeSite(mutations=mutations))
        self.assertEqual([r for r in rows if r["verdict"] == "ECHEC" and r["constat"] == "sources"], [])
        for lang in CULTURES:
            row = of(rows, lang, "A2", "sources")[0]
            self.assertEqual((row["verdict"], row["detail"]), ("OK", "ArgumentumGames/Argumentum @ main"))
        self.assertEqual(code, 0)

    def test_21_lien_tree_n_est_pas_une_source(self):
        """Un lien `tree/` n'est pas une source : seules les formes `blob/` comptent."""
        tree_link = ("<p><a href='https://github.com/ArgumentumGames/Argumentum/tree/main/"
                     "docs/ontology/aif-export'>dossier</a></p>")
        mutations = {(lang, "A3"): {"no_sources": True, "extra_sources": tree_link} for lang in CULTURES}
        mod, rows, code = run_on(FakeSite(mutations=mutations))
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 8)
        self.assertTrue(all(r["constat"] == "sources" for r in echecs))
        self.assertIn("aucun lien", echecs[0]["detail"])
        self.assertEqual(code, 1)

    def test_22_branche_differente_du_francais(self):
        """La branche PARTICIPE a la comparaison entre langues : `main` en fr, `master` ailleurs."""
        def lien(branche):
            return ("<p><a href='https://github.com/ArgumentumGames/Argumentum/blob/%s/"
                    "Cards/Fallacies/x.csv'>lire</a></p>" % branche)
        mutations = {(lang, "A2"): {"no_sources": True, "extra_sources": lien("main" if lang == "fr" else "master")}
                     for lang in CULTURES}
        mod, rows, code = run_on(FakeSite(mutations=mutations))
        echecs = [r for r in rows if r["verdict"] == "ECHEC"]
        self.assertEqual(len(echecs), 7)
        self.assertTrue(all(r["constat"] == "sources" and r["lang"] != "fr" for r in echecs))
        self.assertIn("liens differents du francais", echecs[0]["detail"])
        self.assertIn("ArgumentumGames/Argumentum @ master", echecs[0]["detail"])
        self.assertEqual(of(rows, "fr", "A2", "sources")[0]["verdict"], "OK")
        self.assertEqual(code, 1)

    def test_18_controle_inverse_embarque_voit_tout(self):
        mod = load()
        with contextlib.redirect_stdout(io.StringIO()) as buffer:
            code = mod.self_test()
        self.assertEqual(code, 0)
        self.assertIn("self-test : 25/25 vus", buffer.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
