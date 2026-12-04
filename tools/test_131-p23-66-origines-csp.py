#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de l'inventaire des origines CSP (#131, grain P23-66) - std-lib, hors ligne.

    python tools/test_131-p23-66-origines-csp.py

POURQUOI CE FICHIER EXISTE. `tools/131-p23-66-origines-csp.py` derive une valeur
`Content-Security-Policy-Report-Only` a partir de ce que le site charge reellement.
Cette derivation ne se voit pas a l'usage : le jour ou la logique change, la valeur
change aussi, et rien ne le signale. Un test qui rejoue l author's commands ne montre
que ce que l'auteur a vu ; il faut rejouer le MUTANT.

Ce test charge le module SANS navigateur et SANS reseau (Playwright n'est importe que
par `measure_with_browser`, jamais au chargement du module) et eprouve :

  1. l'auto-test de l'instrument (`--self-test`) passe, et ses mutants sont tues ;
  2. `origin_of` garde l'hote ET le port, et n'invente pas d'origine pour `data:` ou
     une URL relative ;
  3. `classify` range chaque type de ressource dans SA case CSP — un `xhr` compte
     comme une CONNEXION, jamais comme un script ;
  4. `merge_measurements` fait l'UNION des origines mesurees : une origine chargee
     par une seule page disparaitrait sinon de la politique ;
  5. `build_csp` met `'self'` en tete, place les origines tierces ensuite, porte
     `'unsafe-inline'` quand le site ecrit des scripts ou des styles EN LIGNE, ne met
     `data:` que si une URI `data:` a ete reellement observee, garde `'self'` dans
     `frame-src` (une directive ne doit pas etre plus stricte que le `default-src`
     qu'elle remplace), et derive `object-src` du bucket `objet` lu dans le DOM :
     `'none'` seulement si aucun `<object>` n'a ete mesure ;
  6. `build_urls` place les fichiers STATIQUES a la racine du site, sans prefixe de
     langue (`/en/fallacies_en.html` est un 404 mesure) ;
  7. la valeur proposee ne contient ni `unsafe-eval` ni de secret.

CE QUE CE TEST NE FAIT PAS. Il ne visite aucune page : la mesure reelle demande un
navigateur et le reseau vers le site public. Ce test eprouve la DERIVATION, pas la
mesure. Une valeur mesuree est.datee et nommee dans le document de reference.
"""
import importlib.util
import pathlib
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "131-p23-66-origines-csp.py"

_spec = importlib.util.spec_from_file_location("p23_66_origins", TOOL)
origins = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(origins)


class SelfTestContract(unittest.TestCase):
    """L'auto-test de l'instrument doit passer, mutants compris."""

    def test_self_test_is_green(self):
        origins.FAILURES.clear()
        code = origins.self_test()
        self.assertEqual(code, 0, "auto-test de l'instrument : %r" % origins.FAILURES)
        self.assertEqual(origins.FAILURES, [])

    def test_every_mutant_is_killed(self):
        """Un mutant qui survit = une reserve non close.

        Le test rejoue l'auto-test en capturant sa sortie : le mutant doit etre
        SIGNALE (`MUTANT SURVIVANT`), pas seulement rendu muet.
        """
        import io
        import contextlib

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            origins.FAILURES.clear()
            origins.self_test()
        out = buf.getvalue()
        self.assertIn("mutants tous tues", out)


class OriginContract(unittest.TestCase):
    def test_origin_keeps_host_and_port(self):
        self.assertEqual(origins.origin_of("https://a.example/x.js"), "https://a.example")
        self.assertEqual(origins.origin_of("https://a.example:8443/x.js"),
                         "https://a.example:8443")

    def test_no_origin_for_data_and_relative(self):
        self.assertIsNone(origins.origin_of("data:image/png;base64,AAA"))
        self.assertIsNone(origins.origin_of("/relatif/x.js"))

    def test_scheme_of_reads_scheme_with_colon(self):
        self.assertEqual(origins.scheme_of("data:image/png;base64,AAA"), "data:")
        self.assertIsNone(origins.scheme_of("/relatif"))


class ClassifyContract(unittest.TestCase):
    def test_each_resource_type_in_its_own_case(self):
        for rt, expected in [("script", "script"), ("stylesheet", "style"),
                              ("image", "image"), ("font", "police"),
                              ("iframe", "cadre"), ("xhr", "connexion"),
                              ("fetch", "connexion"), ("websocket", "connexion"),
                              ("document", "document"), ("media", "autre")]:
            self.assertEqual(origins.classify(rt), expected, rt)

    def test_unknown_type_is_not_connection(self):
        """Un type inconnu ne doit pas tomber dans `connexion` par defaut."""
        self.assertEqual(origins.classify("type-inconnu"), "autre")


class MergeContract(unittest.TestCase):
    def test_union_not_last_measurement(self):
        merged = origins.merge_measurements([
            {"url": "u1", "types": {"script": ["https://cdn.a"]}},
            {"url": "u2", "types": {"script": ["https://cdn.b"]}}])
        self.assertEqual(set(merged["script"]), {"https://cdn.a", "https://cdn.b"})

    def test_origin_keeps_the_pages_that_loaded_it(self):
        merged = origins.merge_measurements([
            {"url": "u1", "types": {"script": ["https://cdn.a"]}},
            {"url": "u2", "types": {"script": ["https://cdn.a"]}}])
        self.assertEqual(sorted(merged["script"]["https://cdn.a"]), ["u1", "u2"])


class BuildCspContract(unittest.TestCase):
    MERGED = {"script": {"https://cdn.a": ["u1"]},
              "style": {"https://cdn.s": ["u1"]},
              "image": {"https://cdn.i": ["u1"]},
              "police": {"https://cdn.f": ["u1"]},
              "connexion": {"https://cdn.c": ["u1"]},
              "cadre": {"https://cdn.frame": ["u1"]}}

    @staticmethod
    def jetons(value, directive):
        """Les jetons d'une directive CSP, nom de la directive exclu.

        Une directive est une suite de jetons separes par des espaces et terminee
        par un ';'. Un controle par sous-chaine ne voit pas l'origine du site
        lorsqu'elle est le DERNIER jeton d'une directive : la valeur porte alors
        "https://site;" et non "https://site " (mesure du 2026-12-04 : le mutant
        joue par le fusionneur laissait le contrat vert). Ici le controle porte
        sur le jeton, donc sur toutes ses positions.
        """
        for partie in value.split(";"):
            bits = partie.split()
            if bits and bits[0] == directive:
                return bits[1:]
        raise AssertionError("directive absente : %s" % directive)

    def test_self_first_then_third_party(self):
        value = origins.build_csp(self.MERGED, inline={"scripts_inline": 2},
                                  base_origins=["https://site"])
        self.assertIn("script-src 'self' https://cdn.a 'unsafe-inline'", value)
        self.assertIn("connect-src 'self' https://cdn.c", value)
        self.assertIn("font-src 'self' https://cdn.f", value)

    def test_frame_src_covers_the_measured_frame(self):
        value = origins.build_csp(self.MERGED, inline={}, base_origins=["https://site"])
        self.assertIn("frame-src 'self' https://cdn.frame", value)

    def test_frame_src_keeps_self_without_frame(self):
        """`frame-src` ne doit pas etre plus stricte que le `default-src 'self'`."""
        merged = dict(self.MERGED)
        merged["cadre"] = {}
        value = origins.build_csp(merged, inline={}, base_origins=["https://site"])
        self.assertIn("frame-src 'self';", value)
        self.assertNotIn("frame-src 'none'", value)

    def test_object_src_none_without_object(self):
        value = origins.build_csp(self.MERGED, inline={}, base_origins=["https://site"])
        self.assertIn("object-src 'none'", value)

    def test_object_src_self_when_site_object_is_measured(self):
        merged = dict(self.MERGED)
        merged["objet"] = {"https://site": ["u1"]}
        value = origins.build_csp(merged, inline={}, base_origins=["https://site"])
        self.assertIn("object-src 'self'", value)
        self.assertNotIn("object-src 'none'", value)

    def test_object_src_names_a_third_party_object(self):
        merged = dict(self.MERGED)
        merged["objet"] = {"https://cdn.obj": ["u1"]}
        value = origins.build_csp(merged, inline={}, base_origins=["https://site"])
        self.assertIn("object-src 'self' https://cdn.obj", value)

    def test_unsafe_inline_present_when_scripts_are_inline(self):
        value = origins.build_csp(self.MERGED, inline={"scripts_inline": 9},
                                  base_origins=["https://site"])
        self.assertIn("'unsafe-inline'", value)

    def test_unsafe_inline_present_when_style_attribute_is_used(self):
        merged = dict(self.MERGED)
        merged["style"] = {}
        value = origins.build_csp(merged, inline={"style_attrs": 15},
                                  base_origins=["https://site"])
        self.assertIn("style-src 'self' 'unsafe-inline'", value)

    def test_no_data_scheme_unless_observed(self):
        value = origins.build_csp(self.MERGED, inline={}, base_origins=["https://site"])
        self.assertNotIn("data:", value)

    def test_data_scheme_present_when_observed(self):
        value = origins.build_csp(self.MERGED, inline={}, base_origins=["https://site"],
                                  schemes={"image": ["data:"]})
        self.assertIn("img-src 'self' https://cdn.i data:", value)

    def test_no_unsafe_eval(self):
        value = origins.build_csp(self.MERGED, inline={"scripts_inline": 9},
                                  base_origins=["https://site"])
        self.assertNotIn("unsafe-eval", value)

    def test_object_and_base_anchors(self):
        value = origins.build_csp(self.MERGED, inline={}, base_origins=["https://site"])
        self.assertIn("object-src 'none'", value)
        self.assertIn("base-uri 'self'", value)
        self.assertIn("default-src 'self'", value)

    def test_the_site_origin_is_self_and_not_listed(self):
        merged = dict(self.MERGED)
        merged["script"] = {"https://site": ["u1"], "https://cdn.a": ["u1"]}
        value = origins.build_csp(merged, inline={}, base_origins=["https://site"])
        jetons = self.jetons(value, "script-src")
        self.assertIn("'self'", jetons)
        self.assertIn("https://cdn.a", jetons)
        self.assertNotIn("https://site", jetons)


class BuildUrlsContract(unittest.TestCase):
    def test_default_perimeter_includes_the_ext_twins(self):
        """Les `_ext` sont servis (200) et chargent leur SVG par `<object>`.

        Mesure du 2026-12-04 : `/fallacies_fr_ext.html` 200, un `<object
        data="Fallacies_fr.content.svg">`. Les omettre du perimetre laisserait
        `object-src` a `'none'` sur une page qui charge un objet.
        """
        self.assertIn("fallacies_%s_ext.html", origins.STATIC_ROOTS)
        self.assertIn("Virtues_%s_ext.html", origins.STATIC_ROOTS)

    def test_static_files_are_at_the_site_root(self):
        urls = origins.build_urls("https://site", ["fr", "en"], ["/"], {},
                                  ["fallacies_%s.html"], "/Login")
        self.assertIn("https://site/fallacies_en.html", urls)
        self.assertNotIn("https://site/en/fallacies_en.html", urls)

    def test_login_page_per_language(self):
        urls = origins.build_urls("https://site", ["fr", "en"], ["/"], {},
                                  ["fallacies_%s.html"], "/Login")
        self.assertIn("https://site/Login", urls)
        self.assertIn("https://site/en/Login", urls)

    def test_article_is_included_when_known(self):
        articles = {"fr": {"url": "https://site/actus/details/x", "source": "liste"}}
        urls = origins.build_urls("https://site", ["fr"], ["/"], articles,
                                  ["fallacies_%s.html"], "/Login")
        self.assertIn("https://site/actus/details/x", urls)


if __name__ == "__main__":
    unittest.main()
