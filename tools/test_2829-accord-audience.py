#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du bandeau d'accord (#2829) : le modele du depot tient, et chaque defaut remis se voit.

    python -I tools/test_2829-accord-audience.py     # ce que joue la CI : le fichier, hors ligne
    python tools/test_2829-accord-audience.py        # avec Playwright : les defauts de comportement aussi

La CI n'a pas de navigateur : la classe `Comportement` y est SAUTEE, et la sortie le dit.
"""
import importlib.util
import pathlib
import unittest

ICI = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("accord", ICI / "2829-accord-audience.py")
accord = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(accord)
MODELE = accord.MODELE.read_text(encoding="utf-8-sig")
PLAYWRIGHT = importlib.util.find_spec("playwright") is not None

# La balise que DNN livre, telle qu'elle etait dans le fichier jusqu'au 31/12/2026.
BALISE_D_ORIGINE = """<script async src="https://www.googletagmanager.com/gtag/js?id=[TRACKING_ID]"></script>
<script>window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);} gtag('js', new Date()); gtag('config', '[TRACKING_ID]');</script>"""
CADRE_SANS_SCRIPT = """<AnalyticsEngine><EngineType>DotNetNuke.Services.Analytics.GoogleTagManagerEngine, X</EngineType>
<ElementId>Body</ElementId><InjectTop>True</InjectTop><ScriptTemplate><![CDATA[<noscript><iframe
src="https://www.googletagmanager.com/ns.html?id=[GTM_ID]"></iframe></noscript>]]></ScriptTemplate></AnalyticsEngine>"""


def abimer(avant, apres):
    if MODELE.count(avant) != 1:
        raise AssertionError("%d occurrence(s) de %r : le mutant est mal forme" % (MODELE.count(avant), avant))
    return MODELE.replace(avant, apres)


class Fichier(unittest.TestCase):
    def voit(self, texte, attendu):
        problemes = accord.problemes_du_modele(texte)
        self.assertTrue(any(attendu in p for p in problemes), "%r absent de %r" % (attendu, problemes))

    def test_le_modele_du_depot_tient(self):
        self.assertEqual(accord.problemes_du_modele(MODELE), [])

    def test_la_balise_d_origine_est_vue(self):
        """Ce qu'une montee de DNN ou l'ecran d'un connecteur pourrait remettre."""
        ga = [m for m in accord.lire_modeles(MODELE) if not m[2]][0][3]
        self.voit(abimer(ga, BALISE_D_ORIGINE), "la mesure n'attend pas l'accord")
        self.voit(abimer(ga, ga + BALISE_D_ORIGINE), "sans passer par l'accord")

    def test_le_cadre_sans_javascript_est_vu(self):
        self.voit(abimer("</Engines>", CADRE_SANS_SCRIPT + "</Engines>"), "sans passer par l'accord")

    def test_un_crochet_que_dnn_abimerait_est_vu(self):
        for abime in ("var x=['a:b'];", "var x=a[b[0]];"):
            self.voit(abimer("j.async=true;\n\t\t\t\t\t\tj.src", abime + "j.async=true;\n\t\t\t\t\t\tj.src"),
                      "DNN abimerait")

    def test_le_rendu_de_dnn(self):
        for entree, sortie in (("a[0]=b[]", "a[0]=b[]"), ("x=[Portal:Nom]", "x="), ("a[b[0]]", "ab[0]"),
                               ("[{a:1}]", "[{a:1}]")):
            self.assertEqual(accord.rendu_dnn(entree), sortie)

    def test_une_langue_perdue_ou_incomplete_est_vue(self):
        self.voit(abimer("              fa:{", "              xx:{"), "langue fa")
        self.voit(abimer("non:'拒绝',", ""), "langue zh")

    def test_le_mode_information_est_vu(self):
        """Le bandeau de DNN tel quel : un seul bouton, et la mesure deja partie."""
        self.voit(abimer("type:'opt-in'", "type:'info'"), "accepter / refuser")


@unittest.skipUnless(PLAYWRIGHT, "Playwright absent (ou cache par -I) : les defauts de comportement ne sont pas joues")
class Comportement(unittest.TestCase):
    """Chaque defaut remis dans le modele est vu par le visiteur, en francais."""

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.pw = sync_playwright().start()
        cls.navigateur = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.navigateur.close()
        cls.pw.stop()

    def manques(self, texte):
        return accord.essai_local(texte, self.navigateur, ("fr",), accord.phrases(MODELE))["fr"][0]

    def test_le_modele_du_depot_tient(self):
        self.assertEqual(self.manques(MODELE), [])

    def test_chaque_defaut_est_vu(self):
        depart = "if(choix()==='allow') demarrer(); else effacer();"
        for nom, avant, apres, attendu in (
                ("la mesure part sans attendre", depart, "demarrer();", "arrivee : la mesure est partie"),
                ("les cookies d'avant restent", depart, "if(choix()==='allow') demarrer();", "ancien cookie : cookies"),
                ("l'accord n'est pas retenu", depart, "effacer();", "ne repart pas a la page suivante"),
                ("« Accepter » ne lance rien", "if(!parti) demarrer(); return;", "return;", "les zeros ne prouvent rien"),
                ("le retrait n'arrete rien", "w.location.reload();", "", "retrait : la mesure est encore chargee"),
                ("« Refuser » est efface du regard", "highlight:{background:'#fff',text:'#111'}",
                 "highlight:{background:'#222',text:'#888'}", "different"),
                ("un bouton hors clavier", "'<button type=\"button\" class=\"cc-btn cc-allow\">'+t.oui+'</button>'",
                 "'<a tabindex=\"0\" class=\"cc-btn cc-allow\">'+t.oui+'</a>'", "touche Entree"),
                ("une phrase d'une autre langue", "textes[lg]) lg='fr'", "textes[lg]||lg) lg='en'", "le bandeau dit")):
            with self.subTest(nom):
                manques = self.manques(abimer(avant, apres))
                self.assertTrue(any(attendu in m for m in manques), "%r absent de %r" % (attendu, manques))


if __name__ == "__main__":
    unittest.main()
