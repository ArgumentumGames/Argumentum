#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du releve CSP Report-Only (#2607, grain P23-84) - std-lib, hors ligne.

    python -I tools/test_2607-p23-84-releve-csp.py

POURQUOI CE FICHIER EXISTE. Le palier 2 de #131 pose une politique
`Content-Security-Policy-Report-Only` : elle ne bloque rien, et la seule trace
d'une ressource que la version BLOQUANTE refuserait est une ligne de console. Le
releve `tools/2607-p23-84-releve-csp.py` lit cette console. Sa faiblesse n'est pas
de se tromper : c'est de rendre un zero tres propre -- un filtre sur le type de
message, une page servie sans en-tete, une navigation echouee, chacun se lit
« 0 violation ». Ce contrat epingle chaque garde, avec le mutant qui la fait voir.

Ce test charge le module SANS navigateur et SANS reseau (Playwright n'est importe
que par `releve`, jamais au chargement) et eprouve :

  1. l'auto-test de l'instrument passe, et ses 14 mutants sont tues par LEUR
     controle ;
  2. sur un temoin rouge, aucun mutant n'est juge : un « tue » par des controles
     deja rouges ne mesure rien ;
  3. l'analyse des messages MESURES de Chromium 136 : mode, nature, directive,
     ressource, origine -- et l'apostrophe de « document's », qui ouvre une fausse
     citation ;
  4. un `eval` et un script en ligne n'ont pas de ressource : lire `'unsafe-eval'`
     comme une origine inventerait une source a ajouter a la politique ;
  5. un motif inconnu n'est jamais jete ;
  6. l'en-tete absent et la navigation echouee ne sont JAMAIS des pages a 0 violation ;
  7. une violation d'un document TIERS n'est pas attribuee au site ;
  8. le verdict ne dit « 0 violation » que sur un releve complet ;
  9. le perimetre est celui de P23-66 : 120 URL, une seule source ;
  10. le temoin de lecture n'utilise que des noms qui ne resolvent pas (`.invalid`).
 11. une route qui ne commence pas par `/` est refusee, en la nommant, avant toute
     visite (sous Git Bash, un argument qui commence par `/` arrive transforme en
     chemin Windows).

CE QUE CE TEST NE FAIT PAS. Il ne lance aucun navigateur : le canal de lecture
(savoir si la console de Playwright porte les violations Report-Only) est prouve
par `--self-test-navigateur`, sans reseau, et rejoue AVANT et APRES chaque releve
reel. Ce test eprouve l'ANALYSE, pas la lecture.
"""
import ast
import contextlib
import importlib.util
import io
import inspect
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "2607-p23-84-releve-csp.py"

_spec = importlib.util.spec_from_file_location("p23_84_releve", TOOL)
releve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(releve)

ORIGINE = "https://site"


def message(nature, cible, directive="script-src"):
    """Une violation deja analysee, telle que `construit_page` la range."""
    return {"mode": releve.MODE_RO, "nature": nature, "motif_inconnu": False,
            "directive": directive, "directive_non_explicite": None, "cible": cible,
            "origine": releve.origin_of(cible) if cible else None, "texte": "x",
            "type_console": "info", "document": ORIGINE + "/page",
            "attribution": releve.ATTRIBUTEE, "occurrences": 1}


def page(url=ORIGINE + "/page", violations=(), **kwargs):
    """Une page MESUREE (statut 200, en-tete servi) portant `violations`."""
    base = {"url": url, "passe": 1, "statut": 200, "url_finale": url, "erreur": None,
            "en_tete_ro": "aa:10", "en_tete_csp": None, "sous_documents": [],
            "sous_documents_sans_en_tete": 0, "requete_n": 10,
            "famille": releve.famille_de(url), "origine_page": ORIGINE,
            "violations_brutes": len(violations), "violations": list(violations),
            "echec": False, "zero_structurel": False, "saine": True}
    base.update(kwargs)
    return base


def jouer(capture=None):
    """L'auto-test, sa sortie capturee, son code de retour."""
    releve.FAILURES.clear()
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        code = releve.self_test()
    sortie = tampon.getvalue()
    if capture is not None:
        capture.append(sortie)
    return code, sortie


class SelfTestContract(unittest.TestCase):
    """L'auto-test de l'instrument doit passer, mutants compris."""

    def test_self_test_is_green(self):
        code, sortie = jouer()
        self.assertEqual(code, 0, "auto-test de l'instrument : %r" % releve.FAILURES)
        self.assertEqual(releve.FAILURES, [])
        self.assertIn("CONTROLES|27 joues|0 rouges", sortie)
        self.assertIn("SELF-TEST|VERT", sortie)

    def test_every_mutant_is_killed_by_its_own_control(self):
        """Chaque mutant a UN controle nomme qui doit le voir.

        Le total seul ne suffirait pas : un mutant tue par un autre controle que
        le sien est un « tue par accident », et l'auto-test le compte a part.
        """
        code, sortie = jouer()
        self.assertEqual(code, 0)
        attendu = "MUTANTS|%d joues|%d tues par leur controle|0 vivants|0 par accident" % (
            len(releve.MUTANTS), len(releve.MUTANTS))
        self.assertIn(attendu, sortie)
        self.assertEqual(len(releve.MUTANTS), 32)

    def test_mutant_kills_are_named(self):
        """La ligne de chaque mutant nomme le(s) controle(s) qui l'a vu rouge."""
        _, sortie = jouer()
        lignes = [l for l in sortie.splitlines() if l.startswith("MUTANT TUE|")]
        self.assertEqual(len(lignes), len(releve.MUTANTS))
        for nom, _, _, controle in releve.MUTANTS:
            ligne = [l for l in lignes if l.startswith("MUTANT TUE|%s|" % nom)]
            self.assertEqual(len(ligne), 1, "mutant sans ligne de mise a mort : %s" % nom)
            self.assertIn(controle, ligne[0])

    def test_no_mutant_is_judged_on_a_red_baseline(self):
        """Temoin rouge => « MUTANTS|NON JUGES », jamais un bilan de mutants tues.

        Mesure du 2026-12-14 : la premiere version de l'auto-test comptait
        « 10 tues » alors que 4 controles etaient rouges -- chaque mutant paraissait
        tue par les controles deja rouges.
        """
        releve._ACTIF.clear()
        original = releve.parse_message
        releve.parse_message = lambda texte: None  # temoin rouge : plus rien n'est lu
        try:
            code, sortie = jouer()
        finally:
            releve.parse_message = original
            releve._ACTIF.clear()
        self.assertEqual(code, 2)
        self.assertIn("MUTANTS|NON JUGES|baseline rouge", sortie)
        self.assertNotIn("MUTANT TUE|", sortie)
        self.assertIn("SELF-TEST|ROUGE", sortie)

    def test_a_surviving_mutant_is_signalled(self):
        """Un mutant que rien ne voit est SIGNALE, pas passe sous silence."""
        original = releve.MUTANTS
        survivant = ("mutant sans effet", "filtre_console", lambda messages: list(messages),
                     "un message info compte autant qu'un error")
        releve.MUTANTS = (survivant,)
        try:
            code, sortie = jouer()
        finally:
            releve.MUTANTS = original
        self.assertEqual(code, 2)
        self.assertIn("ECHEC|MUTANT SURVIVANT|mutant sans effet", sortie)

    def test_playwright_is_never_imported_by_the_offline_path(self):
        jouer()
        self.assertNotIn("playwright", sys.modules,
                         "l'auto-test hors reseau a importe Playwright")


class ParseContract(unittest.TestCase):
    """Les messages MESURES de Chromium 136 (2026-12-14)."""

    def test_external_script(self):
        v = releve.parse_message(releve.T_SCRIPT)
        self.assertEqual(v["mode"], "report-only")
        self.assertEqual(v["nature"], "script")
        self.assertEqual(v["directive"], "script-src")
        self.assertEqual(v["directive_non_explicite"], "script-src-elem")
        self.assertEqual(v["cible"], "https://tiers.invalid/x.js")
        self.assertEqual(v["origine"], "https://tiers.invalid")
        self.assertFalse(v["motif_inconnu"])

    def test_inline_script_has_no_resource(self):
        v = releve.parse_message(releve.T_INLINE)
        self.assertEqual(v["nature"], "script-en-ligne")
        self.assertIsNone(v["cible"])
        self.assertIsNone(v["origine"])

    def test_eval_has_no_resource(self):
        """La premiere chaine entre apostrophes d'un eval est `'unsafe-eval'`."""
        v = releve.parse_message(releve.T_EVAL)
        self.assertEqual(v["nature"], "eval")
        self.assertEqual(v["directive"], "script-src")
        self.assertIsNone(v["cible"], "'unsafe-eval' lu comme une ressource")

    def test_connect(self):
        v = releve.parse_message(releve.T_CONNECT)
        self.assertEqual((v["nature"], v["directive"], v["origine"]),
                         ("connexion", "connect-src", "https://tiers.invalid"))

    def test_frame_reports_the_fallback_directive(self):
        v = releve.parse_message(releve.T_CADRE)
        self.assertEqual((v["nature"], v["directive"], v["directive_non_explicite"]),
                         ("cadre", "default-src", "frame-src"))

    def test_base_uri_despite_the_apostrophe_of_documents(self):
        """« the document's base URI to '…' » : l'apostrophe de document's.

        Prise par le temoin navigateur le 2026-12-14 : la premiere version de
        l'analyseur lisait « s base URI to » comme la ressource refusee.
        """
        v = releve.parse_message(releve.T_BASE)
        self.assertEqual((v["nature"], v["directive"]), ("base-uri", "base-uri"))
        self.assertEqual(v["cible"], "https://tiers.invalid/")

    def test_data_url_is_a_resource(self):
        """Les vignettes de carte mentale sont des images `data:` en ligne."""
        v = releve.parse_message("[Report Only] Refused to load the image "
                                 "'data:image/png;base64,iVBORw0KGgo=' because it violates the "
                                 "following Content Security Policy directive: \"img-src 'self'\".")
        self.assertEqual(v["nature"], "image")
        self.assertEqual(v["cible"], "data:image/png;base64,iVBORw0KGgo=")
        # Elle n'a pas d'hote, mais une politique l'autorise par son schema :
        # « (sans ressource) » dans le rapport ne disait pas quoi autoriser.
        self.assertEqual(v["origine"], "data:")

    def test_message_without_marker_is_blocking(self):
        v = releve.parse_message(releve.T_SCRIPT[len(releve.MARQUEUR_RO) + 1:])
        self.assertEqual(v["mode"], "bloquant")

    def test_non_csp_line_is_not_a_violation(self):
        for texte in ("Failed to load resource: the server responded with a status of 404",
                      "$2sxc 22.01.00 with insights-logging", "", None):
            self.assertIsNone(releve.parse_message(texte), texte)

    def test_unknown_motif_is_kept_and_flagged(self):
        v = releve.parse_message("[Report Only] Refused to teleport to 'https://x.invalid/a' "
                                 "because it violates the following Content Security Policy "
                                 "directive: \"default-src 'self'\".")
        self.assertIsNotNone(v, "un motif inconnu a ete JETE")
        self.assertEqual(v["nature"], "autre")
        self.assertTrue(v["motif_inconnu"])
        self.assertEqual(v["cible"], "https://x.invalid/a")

    def test_console_type_is_never_a_filter(self):
        """Les violations Report-Only arrivent surtout avec le type `info`."""
        messages = [("info", releve.T_SCRIPT, ORIGINE + "/page"),
                    ("error", releve.T_CADRE, ORIGINE + "/page"),
                    ("log", "bonjour", "")]
        self.assertEqual(releve.filtre_console(messages), messages)
        source = inspect.getsource(releve.visiter)
        self.assertIn('page.on("console"', source)
        for filtre in ("message.type ==", "m.type ==", "type in (", "type not in ("):
            self.assertNotIn(filtre, source, "filtre sur le type de message dans visiter")


class DedupeContract(unittest.TestCase):
    def test_one_line_per_distinct_violation_with_its_occurrences(self):
        """Chromium logue deux fois la meme connexion refusee, quatre fois un cadre."""
        v = [dict(message("connexion", "https://tiers.invalid/api", "connect-src"))
             for _ in range(2)]
        v.append(message("script", "https://tiers.invalid/x.js"))
        distinctes = releve.dedupe(v)
        self.assertEqual(len(distinctes), 2)
        occurrences = {d["cible"]: d["occurrences"] for d in distinctes}
        self.assertEqual(occurrences, {"https://tiers.invalid/api": 2,
                                       "https://tiers.invalid/x.js": 1})

    def test_two_origins_of_one_directive_survive(self):
        v = [message("script", "https://cdn.a/x.js"), message("script", "https://cdn.b/x.js")]
        self.assertEqual(len(releve.dedupe(v)), 2)


class StructuralZeroContract(unittest.TestCase):
    def test_header_absent_is_not_a_zero_violation_page(self):
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro=None)
        self.assertTrue(p["zero_structurel"])
        self.assertFalse(p["saine"])

    def test_navigation_failure_is_not_a_zero_violation_page(self):
        p = releve.construit_page(ORIGINE + "/a", erreur="Page.goto: Timeout 45000ms exceeded.")
        self.assertTrue(p["echec"])
        self.assertFalse(p["saine"])

    def test_http_error_is_not_a_zero_violation_page(self):
        p = releve.construit_page(ORIGINE + "/a", statut=503, en_tete_ro="aa:10")
        self.assertTrue(p["echec"])
        self.assertFalse(p["saine"])

    def test_same_origin_sub_document_without_header_is_counted(self):
        """Les gabarits `_ext` chargent leur SVG par `<object>` : sans en-tete sur
        le SVG, ses violations ne seraient pas rapportees -- un zero sur la page
        ne couvrirait pas son contenu."""
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="aa:10", sous_documents=[
            {"url": ORIGINE + "/Fallacies_fr.content.svg", "statut": 200,
             "origine": ORIGINE, "en_tete_ro": None, "en_tete_csp": None}])
        self.assertEqual(p["sous_documents_sans_en_tete"], 1)

    def test_third_party_sub_document_is_not_ours(self):
        """Le cadre sibforms porte sa propre politique : son en-tete absent n'est
        pas un zero structurel du site."""
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="aa:10", sous_documents=[
            {"url": "https://d426a943.sibforms.com/serve/X", "statut": 200,
             "origine": "https://d426a943.sibforms.com", "en_tete_ro": None, "en_tete_csp": None}])
        self.assertEqual(p["sous_documents_sans_en_tete"], 0)
        self.assertTrue(p["saine"])

    def test_served_header_makes_the_page_a_measurement(self):
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="dca32648bd81:539")
        self.assertTrue(p["saine"])
        self.assertFalse(p["zero_structurel"])


class AttributionContract(unittest.TestCase):
    def test_same_origin_document_is_attributed(self):
        v = message("image", "https://autre.invalid/a.png", "img-src")
        v["document"] = ORIGINE + "/Fallacies_fr.content.svg"
        self.assertEqual(releve.attribution(v, ORIGINE), releve.ATTRIBUTEE)

    def test_third_party_document_is_counted_apart(self):
        v = message("image", "https://autre.invalid/a.png", "img-src")
        v["document"] = "https://tiers.invalid/f.html"
        self.assertEqual(releve.attribution(v, ORIGINE), releve.DOCUMENT_TIERS)

    def test_third_party_script_under_our_policy_is_ours(self):
        """La source d'un message console est l'URL du SCRIPT qui appelle, pas
        du document qui porte la politique : gtm.js / gtag/js refusant
        googletagmanager.com/td citent NOTRE connect-src (mesure 14/12)."""
        texte = ("[Report Only] Refused to connect to 'https://www.googletagmanager.com/td?id=GTM-1' "
                 "because it violates the following Content Security Policy directive: "
                 "\"connect-src 'self' https://region1.google-analytics.com\".")
        v = releve.parse_message(texte)
        self.assertEqual(v["politique_citee"], "connect-src 'self' https://region1.google-analytics.com")
        v["document"] = "https://www.googletagmanager.com/gtm.js?id=GTM-1"
        politique = releve.directives_politique(
            "connect-src 'self' https://region1.google-analytics.com; frame-src 'self'")
        self.assertEqual(releve.attribution(v, ORIGINE, politique), releve.ATTRIBUTEE)
        # meme message, politique citee etrangere : ce n'est pas la notre
        self.assertEqual(releve.attribution(v, ORIGINE, ("default-src 'self'",)),
                         releve.DOCUMENT_TIERS)
        # sans politique connue, la regle d'origine s'applique (document tiers)
        self.assertEqual(releve.attribution(v, ORIGINE), releve.DOCUMENT_TIERS)

    def test_policy_quoted_extraction_wants_a_directive_name(self):
        self.assertIsNone(releve.politique_citee("Refused to load 'https://ex.invalid/x.js'"))
        self.assertEqual(releve.politique_citee('"img-src  \'self\'  https://a.b" long'),
                         "img-src 'self' https://a.b")
        self.assertEqual(releve.directives_politique(" a 'self' ; b c "), ("a 'self'", "b c"))
        self.assertEqual(releve.directives_politique(None), ())

    def test_third_party_script_under_our_policy_enters_the_verdict(self):
        texte = ("[Report Only] Refused to connect to 'https://www.googletagmanager.com/td' "
                 "because it violates the following Content Security Policy directive: "
                 "\"connect-src 'self'\".")
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="aa:10",
                                  politique_ro="connect-src 'self'",
                                  messages=[("info", texte, "https://www.googletagmanager.com/gtag/js?id=G-1")])
        r = releve.verdict([p])
        self.assertEqual(r["etat"], "VIOLATIONS")
        self.assertEqual(r["violations_attribuees"], 1)
        self.assertEqual(r["violations_document_tiers"], 0)

    def test_document_without_location_is_unknown_never_ours(self):
        v = message("image", "https://autre.invalid/a.png", "img-src")
        v["document"] = ""
        self.assertEqual(releve.attribution(v, ORIGINE), releve.ATTRIBUTION_INCONNUE)

    def test_third_party_violation_is_listed_but_not_in_the_site_table(self):
        v = message("image", "https://autre.invalid/a.png", "img-src")
        v["document"] = "https://tiers.invalid/f.html"
        v["attribution"] = releve.DOCUMENT_TIERS
        pages = [page(violations=[v])]
        r = releve.verdict(pages)
        self.assertEqual(r["violations_document_tiers"], 1)
        self.assertEqual(r["violations_attribuees"], 0)
        self.assertEqual(releve.agregere(pages), [])


class VerdictContract(unittest.TestCase):
    def test_zero_violation_only_on_a_complete_survey(self):
        r = releve.verdict([page(ORIGINE + "/a"), page(ORIGINE + "/b")])
        self.assertEqual(r["etat"], "ZERO_VIOLATION")
        self.assertTrue(r["texte"].startswith("0 violation sur 2 page(s) mesurees"))

    def test_one_violation_is_named(self):
        r = releve.verdict([page(violations=[message("script", "https://cdn.a/x.js")])])
        self.assertEqual(r["etat"], "VIOLATIONS")
        self.assertEqual((r["violations_attribuees"], r["pages_a_violation"]), (1, 1))
        self.assertNotIn(releve.PREFIXE_ZERO, r["texte"])

    def test_incomplete_survey_never_says_zero_violation(self):
        cas = {
            "echec": releve.construit_page(ORIGINE + "/a", erreur="x"),
            "sans en-tete": releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro=None),
            "sous-document sans en-tete": page(ORIGINE + "/a", sous_documents=[
                {"url": ORIGINE + "/s.svg", "origine": ORIGINE, "en_tete_ro": None}],
                sous_documents_sans_en_tete=1),
            "motif inconnu": page(ORIGINE + "/a", violations=[
                dict(message("autre", "https://x.invalid/a", "default-src"), motif_inconnu=True)]),
            "sans document": page(ORIGINE + "/a", violations=[
                dict(message("script", "https://cdn.a/x.js"), document="",
                     attribution=releve.ATTRIBUTION_INCONNUE)]),
        }
        for nom, p in cas.items():
            r = releve.verdict([page(ORIGINE + "/b"), p])
            self.assertEqual(r["etat"], "INCOMPLET", nom)
            self.assertNotIn(releve.PREFIXE_ZERO, r["texte"], nom)

    def test_empty_survey_is_not_a_zero_violation_survey(self):
        r = releve.verdict([])
        self.assertEqual(r["etat"], "INCOMPLET")


class TableContract(unittest.TestCase):
    def test_table_is_the_union_of_pages_and_passes(self):
        a = message("script", "https://cdn.a/x.js")
        b = message("script", "https://cdn.b/x.js")
        tableau = releve.agregere([
            page(ORIGINE + "/u1", [a]), page(ORIGINE + "/u2", [b]),
            page(ORIGINE + "/u2", [a], passe=2), page(ORIGINE + "/u3", [])])
        cles = sorted((l["page"], l["origine"], tuple(sorted(l["passes"]))) for l in tableau)
        self.assertEqual(cles, [(ORIGINE + "/u1", "https://cdn.a", (1,)),
                                (ORIGINE + "/u2", "https://cdn.a", (2,)),
                                (ORIGINE + "/u2", "https://cdn.b", (1,))])
        par_origine = dict((l["origine"], l["pages"]) for l in releve.par_directive(tableau))
        self.assertEqual(par_origine["https://cdn.a"], {ORIGINE + "/u1", ORIGINE + "/u2"})
        self.assertEqual(par_origine["https://cdn.b"], {ORIGINE + "/u2"})

    def test_an_unmeasured_page_never_enters_the_table(self):
        sans = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro=None)
        sans["violations"] = [message("script", "https://cdn.a/x.js")]
        self.assertEqual(releve.agregere([sans]), [])

    def test_markdown_names_the_unmeasured_pages_and_the_violations(self):
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="aa:10",
                                  messages=[("info", releve.T_SCRIPT, ORIGINE + "/a")] * 3)
        sans = releve.construit_page(ORIGINE + "/b", statut=200, en_tete_ro=None)
        texte = releve.markdown([p, sans], {"date_utc": "X", "passes": [1],
                                            "temoin_avant": {"ok": True},
                                            "temoin_apres": {"ok": True}}, ORIGINE)
        self.assertIn("| `/a` | 1 | report-only | `script-src` | script | `https://tiers.invalid` |", texte)
        self.assertIn("| `/b` | 1 | 200 | absent | en-tete non servi |", texte)
        self.assertIn("INCOMPLET", texte)
        self.assertNotIn(releve.PREFIXE_ZERO, texte)

    def test_markdown_states_page_passes_and_the_two_verdicts(self):
        """« 320 URL » etait faux pour 160 URL x 2 passes : le rapport dit
        page-passes, et donne le verdict de chaque volet (perimetre, complement)."""
        p = releve.construit_page(ORIGINE + "/a", statut=200, en_tete_ro="aa:10")
        meta = {"date_utc": "X", "passes": [1, 2],
                "perimetre": {"url_n": 1, "complement_n": 0},
                "verdicts": {"perimetre": releve.verdict([p])},
                "temoin_avant": {"ok": True}, "temoin_apres": {"ok": True}}
        texte = releve.markdown([p], meta, ORIGINE)
        self.assertIn("1 page-passes mesurees (1 URL du perimetre P23-66 + 0 hors perimetre)", texte)
        self.assertNotIn("perimetre : 1 URL", texte)
        self.assertIn("### Verdict par volet", texte)
        self.assertIn("| perimetre P23-66 | 1 | ZERO_VIOLATION | 0 violation sur 1 page(s) mesurees |", texte)
        # sans verdicts (meta d'un ancien JSON), la section n'apparait pas : pas d'invention
        meta.pop("verdicts")
        self.assertNotIn("### Verdict par volet", releve.markdown([p], meta, ORIGINE))


class MemePageContract(unittest.TestCase):
    def test_encoded_route_is_not_a_redirect(self):
        self.assertTrue(releve.meme_page("https://site/Règles", "https://site/R%C3%A8gles"))

    def test_trailing_slash_is_not_a_redirect(self):
        self.assertTrue(releve.meme_page("https://site/Argumentation", "https://site/Argumentation/"))

    def test_another_page_is_a_redirect(self):
        self.assertFalse(releve.meme_page("https://site/fa/Actus/details/x", "https://site/fr"))
        self.assertFalse(releve.meme_page("https://site/en", "https://site/fa/en"))


class PerimeterContract(unittest.TestCase):
    def test_perimeter_is_the_one_of_p23_66(self):
        m = releve.perimetre()
        urls = m.build_urls(m.DEFAULT_BASE, m.LANGS, m.ROUTES,
                            dict((l, "https://site/%s/Actus/details/a" % l) for l in m.LANGS),
                            m.STATIC_ROOTS, m.LOGIN_ROUTE)
        self.assertEqual(len(urls), 120)
        self.assertEqual(len(set(urls)), 120)
        familles = {}
        for u in urls:
            familles[releve.famille_de(u)] = familles.get(releve.famille_de(u), 0) + 1
        self.assertEqual(familles, {"route": 72, "article": 8, "statique": 32, "connexion": 8})

    def test_the_two_detail_sheets_are_in_the_single_source(self):
        """W2-127 : la coordination a choisi les deux fiches de detail qui entrent
        dans le perimetre (2027-01-02). Elles sont dans la source unique, donc
        mesurees par le releve complet et non par une sonde a part.
        """
        m = releve.perimetre()
        urls = m.build_urls(m.DEFAULT_BASE, m.LANGS, m.ROUTES,
                            dict((l, "https://site/%s/Actus/details/a" % l) for l in m.LANGS),
                            m.STATIC_ROOTS, m.LOGIN_ROUTE)
        for route in ("/Sophismes/pk/813", "/Vertus/pk/1"):
            self.assertIn(route, m.ROUTES)
            for lang in m.LANGS:
                prefix = "" if lang == "fr" else "/" + lang
                url = "%s%s%s" % (m.DEFAULT_BASE, prefix, route)
                self.assertIn(url, urls)
                self.assertEqual(releve.famille_de(url), "route")

    def test_a_route_that_is_not_a_route_is_refused_before_any_visit(self):
        """Sous Git Bash, un argument qui commence par '/' arrive transforme en
        chemin Windows. Le releve doit le dire et ne visiter aucune adresse.

        Mesure du 2027-01-01 (W2-124) : sans ce refus, la sonde des pages de
        fiche visitait `https://www.argumentum.gamesC:/Program Files/Git/…` —
        16 pages en echec sur 64, en 400 ou en `ERR_NAME_NOT_RESOLVED`.
        """
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            code = releve.main(["--base", "https://site.invalid", "--routes",
                                "C:/Program Files/Git/Sophismes/pk/175"])
        self.assertEqual(code, 1)
        self.assertIn("ECHEC|route invalide", sortie.getvalue())
        self.assertNotIn("DEBUT|", sortie.getvalue())

    def test_the_same_agent_and_locale_as_p23_66(self):
        """Sans cela, deux releves ne se comparent pas.

        Les VALEURS sont comparees, pas le texte : P23-66 coupe son agent en
        deux chaines adjacentes, un releve qui le recopierait autrement sans
        changer la valeur n'a pas a rougir.
        """
        arbre = ast.parse(inspect.getsource(releve.perimetre().measure_with_browser))
        contextes = []
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Call) and getattr(noeud.func, "attr", "") == "new_context":
                contextes.append(dict((k.arg, k.value.value) for k in noeud.keywords
                                      if isinstance(k.value, ast.Constant)))
        self.assertEqual(len(contextes), 1)
        self.assertEqual(contextes[0]["user_agent"], releve.AGENT)
        self.assertEqual(contextes[0]["locale"], releve.LOCALE)

    def test_the_sweep_creates_its_context_with_that_agent_and_locale(self):
        """Le cablage : `releve` ouvre son contexte par `contexte`, avec la
        largeur demandee, et `contexte` y met l'agent et la langue de P23-66."""
        source = inspect.getsource(releve.releve)
        self.assertNotIn("new_context", source)
        self.assertEqual(source.count("context = contexte(navigateur, largeur)"), 1)
        self.assertIn("largeur=args.largeur", inspect.getsource(releve.main))

        class Navigateur:
            def new_context(self, **options):
                return options

        commun = {"user_agent": releve.AGENT, "locale": releve.LOCALE}
        self.assertEqual(releve.contexte(Navigateur()),
                         dict(commun, viewport={"width": 1280, "height": 720}))
        self.assertEqual(releve.contexte(Navigateur(), 375),
                         dict(commun, viewport={"width": 375, "height": 720}))


class WitnessContract(unittest.TestCase):
    """Le temoin de lecture, que joue aussi chaque releve reel."""

    def test_the_witness_requires_eleven_classes_of_refusal(self):
        attendues = releve.attendues_temoins()
        self.assertEqual(len(attendues), 11)
        natures = set(e[0] for e in attendues)
        self.assertEqual(natures, {"eval", "script-en-ligne", "style-en-ligne", "connexion",
                                   "image", "police", "cadre", "objet", "base-uri", "script"})
        self.assertIn(("connexion", "connect-src", "https://tiers.invalid/api2"), attendues)
        self.assertNotIn("unsafe-eval", releve.POLITIQUE_TEMOIN)

    def test_the_witness_never_needs_the_network(self):
        """Tout ce que le temoin charge est sous `.invalid` : un nom qui ne
        resout jamais. Servi par routage, il ne peut pas atteindre le site."""
        for url in releve.REPERTOIRE:
            self.assertIn(".invalid/", url, url)
        self.assertIn('context.route("**/*"', inspect.getsource(releve.temoin_lecture))

    def test_the_blocking_page_really_carries_an_enforcing_header(self):
        contenu, en_tetes, corps = releve.REPERTOIRE["https://fictif.invalid/bloquante.html"]
        self.assertIn(releve.ENTETE_CSP, en_tetes)
        self.assertNotIn(releve.ENTETE_RO, en_tetes)
        self.assertIn("https://tiers.invalid/x.js", corps)

    def test_the_report_only_page_carries_the_report_only_header(self):
        contenu, en_tetes, corps = releve.REPERTOIRE["https://fictif.invalid/page.html"]
        self.assertIn(releve.ENTETE_RO, en_tetes)
        self.assertNotIn(releve.ENTETE_CSP, en_tetes)
        self.assertIn("eval(", corps, "le temoin doit bien tenter un eval")

    def test_the_svg_sub_document_mirrors_the_ext_templates(self):
        """Les gabarits `_ext` chargent `<object data="…content.svg">`."""
        self.assertIn("https://fictif.invalid/sous.svg", releve.PAGE_CADRES)
        self.assertIn("<object", releve.PAGE_CADRES)
        self.assertIn("<image", releve.PAGE_SOUS_SVG)


class ExitCodeContract(unittest.TestCase):
    def test_incomplete_survey_exits_2(self):
        source = inspect.getsource(releve.main)
        self.assertIn('return 3', source, "un temoin de lecture rouge doit rendre 3")
        self.assertIn('code = 0 if v["etat"] != "INCOMPLET" else 2', source)

    def test_from_json_is_executed_including_empty_and_incomplete_reports(self):
        """Le vrai point d'entree, pas seulement son texte source (#2612 revue).

        Un motif inconnu sans ressource rend INCOMPLET, code 2, et son rapport
        n'est ni vide ni interrompu par un dictionnaire non hachable.
        """
        inconnu = message("autre", None)
        inconnu.update(motif_inconnu=True)
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            entree = d / "releve.json"
            sortie = d / "rapport.md"
            entree.write_text(json.dumps({
                "pages": [page(violations=[inconnu])],
                "meta": {"base": ORIGINE, "date_utc": "X", "passes": [1],
                         "temoin_avant": {"ok": True}, "temoin_apres": {"ok": True}}
            }), encoding="utf-8")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(TOOL), "--depuis-json", str(entree),
                                "--markdown", str(sortie)], capture_output=True, text=True,
                               encoding="utf-8", timeout=30)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertNotEqual(sortie.stat().st_size, 0)
            rapport = sortie.read_text(encoding="utf-8")
            self.assertIn("INCOMPLET", rapport)
            self.assertIn("(sans ressource)", rapport)
            self.assertNotIn("Traceback", r.stdout + r.stderr)

    def test_from_json_replays_the_attribution_rule_and_the_part_verdicts(self):
        """Un fichier ecrit sous l'ancienne regle est reclasse, ses verdicts par
        volet avec lui ; sans la politique dans le fichier, rien n'est touche et
        la sortie le compte (#2826, relecture)."""
        politique = "default-src 'self'"
        refus = message("autre", None, directive="frame-ancestors")
        refus.update(document="", politique_citee="frame-ancestors 'self'",
                     attribution=releve.ATTRIBUTION_INCONNUE)
        tiers = {"url": "https://tiers/c", "statut": 200, "origine": "https://tiers",
                 "en_tete_ro": "bb:10", "en_tete_csp": None}
        perime = {"pages": 1, "etat": "INCOMPLET", "texte": "VERDICT PERIME"}
        for politique_ro, code, etat, ligne in (
                (politique, 0, "ZERO_VIOLATION", "RECLASSEMENT|1 ligne(s) changee(s) sur 1 page(s)|0 page(s)"),
                (None, 2, "INCOMPLET", "RECLASSEMENT|0 ligne(s) changee(s) sur 0 page(s)|1 page(s)")):
            p = page(violations=[dict(refus)], en_tete_ro=releve.empreinte(politique),
                     politique_ro=politique_ro, sous_documents=[tiers])
            with tempfile.TemporaryDirectory() as d:
                entree, rapport = pathlib.Path(d) / "releve.json", pathlib.Path(d) / "rapport.md"
                entree.write_text(json.dumps({"pages": [p], "meta": {
                    "base": ORIGINE, "perimetre": {"url_n": 1, "complement_n": 0},
                    "verdicts": {"perimetre": perime}}}), encoding="utf-8")
                r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(TOOL), "--depuis-json", str(entree),
                                    "--markdown", str(rapport)], capture_output=True, text=True,
                                   encoding="utf-8", timeout=30)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertIn(ligne, r.stdout)
                self.assertIn("VERDICT|%s|" % etat, r.stdout)
                texte = rapport.read_text(encoding="utf-8")
                self.assertNotIn("VERDICT PERIME", texte)
                self.assertIn("| perimetre P23-66 | 1 | %s |" % etat, texte)

    def test_sweep_refuses_to_conclude_when_the_witness_is_red(self):
        source = inspect.getsource(releve.releve)
        self.assertIn("if not resultat[\"ok\"]:", source)
        self.assertIn("if not meta[\"temoin_apres\"][\"ok\"]:", source)
        self.assertIn("VERDICT|AUCUN RELEVE", inspect.getsource(releve.main))


if __name__ == "__main__":
    unittest.main()
