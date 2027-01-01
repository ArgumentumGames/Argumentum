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
# Une balise de mesure ecrite a la main, sans balise `src` : seule la lecture du corps du rappel la voit.
HORS_RAPPEL = ("var _s=document.createElement('script');_s.async=true;"
               "_s.src='%s';document.head.appendChild(_s);")
GTAG = HORS_RAPPEL % "https://www.googletagmanager.com/gtm.js?id=[GTM_ID]"
GA_SCRIPT = HORS_RAPPEL % "https://www.google-analytics.com/analytics.js"
# Des endroits uniques du fichier de modele.
FERMETURE_GTM = "'[GTM_ID]');\n          });\n"
AVANT_GTM = "          // Google Tag Manager\n"
NOTE_GTM = ("          <!-- Mesure d'audience : rien ne part avant l'accord du visiteur (#2829). "
            "Controle : tools/2829-accord-audience.py -->")
STYLE_GTM = "<style>.cc-window .cc-btn{"
INSCRIPTION_GTM = "\n          window.mesureAudience.inscrire(function(){\n"
INSCRIPTION_GA = "if(window.mesureAudience) window.mesureAudience.inscrire(function(){\n"
FERMETURE_GA = "\t\t\t\t\t});\n\t\t\t\t</script>"
RETRAIT_GA = "}, function(){\n"
HOTES_ATTENDUS = ("googletagmanager.com", "google-analytics.com", "analytics.google.com", "doubleclick.net")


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

    def consentement(self, texte):
        """Les manquements qui parlent de la mesure, d'une inscription ou d'une course non fermee."""
        return [p for p in accord.problemes_du_modele(texte)
                if "l'accord --" in p or "inscription" in p or "ne se ferme pas" in p]

    def test_une_adresse_hors_du_premier_rappel_est_vue(self):
        """Ce que la regle d'avant laissait passer : apres la premiere inscription, ou sur un autre hote."""
        self.voit(abimer(FERMETURE_GTM, FERMETURE_GTM + GTAG + "\n"),
                  "adresse googletagmanager.com hors de tout rappel inscrit")
        self.voit(abimer(AVANT_GTM, AVANT_GTM + GA_SCRIPT + "\n"),
                  "adresse google-analytics.com hors de tout rappel inscrit")
        self.voit(abimer(FERMETURE_GA, FERMETURE_GA.replace("</script>", GA_SCRIPT + "\n\t\t\t\t</script>")),
                  "GoogleAnalyticsEngine : la mesure n'attend pas l'accord -- adresse google-analytics.com "
                  "hors de tout rappel inscrit")

    def test_chaque_hote_de_mesure_est_vu(self):
        """Un hote de la liste, une adresse : chaque hote a son temoin."""
        for hote in HOTES_ATTENDUS:
            with self.subTest(hote):
                self.voit(abimer(FERMETURE_GTM, FERMETURE_GTM + HORS_RAPPEL % ("https://www.%s/collect" % hote) + "\n"),
                          "adresse %s hors de tout rappel inscrit" % hote)

    def test_une_adresse_dans_le_rappel_de_retrait_est_vue(self):
        """Le deuxieme rappel part au retrait : une adresse y partirait sans accord."""
        self.voit(abimer(RETRAIT_GA, RETRAIT_GA + GTAG + "\n"), "dans le rappel de retrait")

    def test_une_inscription_que_la_garde_ne_sait_pas_lire_est_vue(self):
        for nom, avant, apres in (
                ("un rappel nomme ailleurs", INSCRIPTION_GA,
                 "if(window.mesureAudience) window.mesureAudience.inscrire(partir);\nfunction partir(){\n"),
                ("la fermeture du rappel retiree", FERMETURE_GTM, "'[GTM_ID]');\n          );\n"),
                ("une fleche sans corps entre accolades", INSCRIPTION_GA, INSCRIPTION_GA.replace("function(){", "()=>")),
                ("un appel a trois arguments", RETRAIT_GA, "}, function(){}, function(){\n")):
            with self.subTest(nom):
                self.voit(abimer(avant, apres), "inscription illisible")
        # Ni `leurre.inscrire(` ni `autre.mesureAudience.inscrire(` ne sont le bandeau.
        for nomme in ("leurre.inscrire(", "autre.mesureAudience.inscrire("):
            with self.subTest(nomme):
                self.voit(abimer(INSCRIPTION_GTM, INSCRIPTION_GTM.replace("window.mesureAudience.inscrire(", nomme)),
                          "hors de tout rappel inscrit")

    def test_une_accolade_dans_une_chaine_ne_compte_pas(self):
        for gabarit in ("'}'", "'{'"):
            with self.subTest(gabarit):
                self.assertEqual(self.consentement(abimer(INSCRIPTION_GTM, INSCRIPTION_GTM + "var gabarit=%s;\n" % gabarit)), [])

    def test_une_accolade_imbriquee_ne_ferme_pas_le_rappel(self):
        """Un bloc imbrique dans le rappel : la mesure qui le suit est encore dans le rappel."""
        self.assertEqual(self.consentement(abimer(INSCRIPTION_GTM, INSCRIPTION_GTM + "if(true){ var x=1; }\n" + GTAG + "\n")), [])

    def test_un_modele_sans_adresse_de_mesure_est_vu(self):
        """Une adresse construite sans son hote n'est pas vue : la garde le dit au lieu de tenir le modele pour mesure."""
        self.voit(abimer("'https://www.googletagmanager.com/gtm.js?id='+i", "'https://www.'+h+'/gtm.js?id='+i"),
                  "aucune adresse de mesure dans ce modele")

    def test_une_adresse_cachee_par_un_commentaire_est_refusee(self):
        """Cinq modeles abimes : la garde cache l'adresse, le navigateur, lui, la voit.

        Un `//`, un `/*` ou une note HTML suffisent a cacher une adresse de mesure de la lecture
        hors ligne ; ils ne suffisent pas a l'empecher de partir. Elle est donc refusee, comme
        toute adresse qui n'est pas dans le corps d'un rappel inscrit aupres du bandeau."""
        for nom, avant, apres in (
                ("une note HTML sur une seule ligne", NOTE_GTM,
                 "          <!-- Google tag --><script>" + GTAG + "</script>"),
                ("une adresse CSS sans guillemets", STYLE_GTM,
                 "<style>body{background:url(https://www.googletagmanager.com/gtm.js)}.cc-window .cc-btn{"),
                ("un object sans guillemets", STYLE_GTM,
                 "<object data=https://www.googletagmanager.com/gtm.js><style>.cc-window .cc-btn{"),
                ("une expression reguliere terminee par deux barres", AVANT_GTM,
                 "          location.href.replace(/^https?:\\/\\//,'');" + GTAG + "\n"),
                ("une expression reguliere qui contient une etoile", AVANT_GTM,
                 "          location.href.replace(/[/*]/g,'');" + GTAG + "\n")):
            with self.subTest(nom):
                self.voit(abimer(avant, apres), "hors de tout rappel inscrit")

    def test_une_note_html_ne_cache_que_sa_ligne(self):
        """Dans un script, un navigateur ne lit que la fin de la ligne : la suite est du code."""
        self.voit(abimer(AVANT_GTM, "<!-- ancienne balise\n" + GTAG + "\n-->\n" + AVANT_GTM),
                  "hors de tout rappel inscrit")

    def test_une_adresse_en_majuscules_est_vue(self):
        self.voit(abimer(FERMETURE_GTM, FERMETURE_GTM + HORS_RAPPEL % "https://WWW.GOOGLETAGMANAGER.COM/gtm.js?id=X" + "\n"),
                  "adresse GOOGLETAGMANAGER.COM hors de tout rappel inscrit")
        self.assertEqual(self.consentement(abimer("googletagmanager.com/gtm.js?id=", "GOOGLETAGMANAGER.COM/gtm.js?id=")), [])

    def test_une_chaine_ou_un_commentaire_non_ferme_est_nomme(self):
        """La garde ne lit plus ce qui suit : elle le dit, elle ne le tient pas pour lu."""
        self.voit(abimer(FERMETURE_GTM, FERMETURE_GTM + "var note='non fermee;\n"), "une chaine ne se ferme pas")
        self.voit(abimer(FERMETURE_GTM, FERMETURE_GTM + "/* non ferme\n"), "un commentaire de bloc ne se ferme pas")

    def test_une_fleche_a_corps_entre_accolades_est_un_rappel(self):
        self.assertEqual(self.consentement(abimer(INSCRIPTION_GA, INSCRIPTION_GA.replace("function(){", "()=>{"))), [])

    def test_le_navigateur_et_la_lecture_cherchent_les_memes_hotes(self):
        """Une seule liste : ce que le navigateur arrete, la lecture hors ligne le cherche."""
        for hote in HOTES_ATTENDUS:
            with self.subTest(hote):
                for url in ("https://www.%s/g/collect" % hote, "https://region1.%s/g/collect" % hote):
                    self.assertRegex(url, accord.APPEL_MESURE)
                    self.assertEqual(accord.HOTE_MESURE.findall("j.src='%s';" % url), [hote])
        for url in ("https://example.org/g/collect", "https://googletagmanager.com.example.org/g/collect"):
            with self.subTest(url):
                self.assertIsNone(accord.APPEL_MESURE.match(url))

    def test_la_ligne_dite_est_celle_de_l_adresse(self):
        texte = abimer(AVANT_GTM, AVANT_GTM + GA_SCRIPT + "\n")
        script = [m[3] for m in accord.lire_modeles(texte) if m[0] == "GoogleTagManagerEngine"][0]
        ligne = script.count("\n", 0, script.index("google-analytics.com")) + 1
        self.voit(texte, "adresse google-analytics.com hors de tout rappel inscrit (ligne %d du modele)" % ligne)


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
