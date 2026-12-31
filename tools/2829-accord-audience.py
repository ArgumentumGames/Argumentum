#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Le bandeau d'accord du site : la mesure d'audience attend-elle le « oui » ? (#2829)

    python -I tools/2829-accord-audience.py --modele                       # hors ligne, std-lib
    python tools/2829-accord-audience.py --essai-local                     # vrai navigateur, aucun reseau
    python tools/2829-accord-audience.py --avant https://site/ [...]       # AVANT la pose : la page servie,
                                                                           # rejouee avec le modele du depot
    python tools/2829-accord-audience.py https://site/ [...]               # APRES la pose : la page servie

POURQUOI CE FICHIER EXISTE. `DNNPlatform/SiteAnalytics.config` porte les modeles des balises de
mesure que DNN ecrit dans chaque page. Le bandeau y tient a un seul fichier : si une montee de DNN
ou l'ecran d'un connecteur y remet une balise d'origine, Google repart sans accord, et RIEN ne le
montre — la page est normale et les courbes montent. Ce controle joue le visiteur.

CE QUE LE NAVIGATEUR JOUE, dans une visite neuve a chaque fois :
  arrivee     rien n'est appele, aucun cookie de mesure, le bandeau est la dans la bonne langue, et
              ses deux boutons ont la meme taille et les memes couleurs ;
  ancien      un cookie `_ga` laisse par une visite d'avant le bandeau est efface ;
  refus       rien n'est appele, ni sur la page suivante ; la languette rouvre le bandeau ;
  accord      la mesure part, et repart a la page suivante. C'est le TEMOIN : sans lui, les zeros
              ci-dessus pourraient etre ceux d'un instrument qui ne voit rien ;
  retrait     un visiteur d'accord qui refuse ensuite : cookies effaces, plus aucun appel ;
  clavier     le bouton « Accepter » s'atteint et se presse au clavier ;
  sans script rien n'est appele quand JavaScript est coupe.

Les envois a Google Analytics sont comptes puis ARRETES dans le navigateur : le controle ne gonfle
pas les chiffres du site. Rien n'est ecrit sur le serveur.

CE QUE CE CONTROLE NE DIT PAS. Il ne regarde que la mesure d'audience : reCAPTCHA et Brevo appellent
aussi leurs serveurs. Il ne dit rien de la loi.

Codes : 0 tout est tenu ; 2 au moins un manquement ; 1 l'instrument n'a pas pu mesurer.
"""
import argparse
import http.server
import pathlib
import re
import sys
import threading
import urllib.parse
import xml.etree.ElementTree as ET

RACINE = pathlib.Path(__file__).resolve().parent.parent / "DNNPlatform"
MODELE = RACINE / "SiteAnalytics.config"
BIBLIOTHEQUE = ("Resources/Shared/components/CookieConsent/cookieconsent.min.css",
                "Resources/Shared/components/CookieConsent/cookieconsent.min.js",
                "js/dnn.cookieconsent.js")
LANGUES = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CHAMPS = ("m", "oui", "non", "plus", "titre")
JETONS = {"[GTM_ID]": "GTM-ESSAI", "[TRACKING_ID]": "G-ESSAI"}
COOKIE_MESURE = re.compile(r"^_(ga|gid|gat|gcl)")
APPEL_MESURE = re.compile(r"^https?://[^/]*(googletagmanager\.com|google-analytics\.com|analytics\.google\.com"
                          r"|doubleclick\.net)/")
ENVOI = re.compile(r"/(g/)?collect\b")

# L'expression de `BaseTokenReplace.ExpressionDefault` (DNN), en syntaxe Python. Le moteur
# GoogleAnalytics fait passer son modele dedans : ce qu'elle ne reconnait pas est PERDU sans erreur.
JETON_DNN = re.compile(r"(?:(?P<vide>\[\])|\[(?:(?P<objet>[^{}\]\[:]+):(?P<propriete>[^\]\[|]+))"
                       r"(?:\|(?:[^\]\[]+\|[^\]\[]+)|\|(?:[^|\]\[]+))?\])|(?P<crochets>\[[^\]\[]+\])|(?P<texte>[^\]\[]+)")


def rendu_dnn(modele):
    """Le modele tel que DNN le rend : un `[objet:propriete]` inconnu devient vide,
    un crochet isole ou imbrique disparait."""
    return "".join("" if m.group("objet") else m.group(0) for m in JETON_DNN.finditer(modele))


def lire_modeles(texte):
    """Les modeles du fichier : [(moteur, element, en_tete_de_page, script)]."""
    lus = []
    for n in ET.fromstring(texte).findall("Engines/AnalyticsEngine"):
        lus.append((n.findtext("EngineType").split(",")[0].split(".")[-1], n.findtext("ElementId"),
                    n.findtext("InjectTop").strip().lower() == "true", n.findtext("ScriptTemplate")))
    return lus


def poser_jetons(script, jetons):
    for jeton, valeur in jetons.items():
        script = script.replace(jeton, valeur)
    return script


def problemes_du_modele(texte):
    """Les manquements du fichier, lisibles sans navigateur."""
    problemes, modeles = [], lire_modeles(texte)
    if [m[0] for m in modeles if m[2]] != ["GoogleTagManagerEngine"] or len(modeles) < 2:
        problemes.append("le bandeau doit etre pose en tete de page par le modele de GoogleTagManagerEngine")
    bandeau = "".join(m[3] for m in modeles if m[2])
    for moteur, element, _, script in modeles:
        if element != "Head":
            problemes.append("%s : un modele hors de l'en-tete (%s)" % (moteur, element))
        if re.search(r"<(noscript|iframe|img|link)\b|<script[^>]*\ssrc\s*=", script, re.I):
            problemes.append("%s : une balise charge quelque chose sans passer par l'accord" % moteur)
        # Chaque adresse de mesure doit etre DANS une fonction inscrite aupres du bandeau.
        dehors = re.split(r"mesureAudience\.inscrire\(function\(\)\{", script)[0]
        if "googletagmanager.com" in dehors or "googletagmanager.com" not in script:
            problemes.append("%s : la mesure n'attend pas l'accord" % moteur)
        rempli = poser_jetons(script, JETONS)
        if rendu_dnn(rempli) != rempli and moteur != "GoogleTagManagerEngine":
            problemes.append("%s : DNN abimerait ce modele (crochets imbriques, ou deux-points entre crochets)" % moteur)
    if not re.search(r"\btype:'opt-in'", bandeau):
        problemes.append("le bandeau n'est pas en mode « accepter / refuser »")
    for langue in LANGUES:
        ligne = re.search(r"^\s*%s:\{(.*)\},?\s*$" % langue, bandeau, re.M)
        lus = dict(re.findall(r"(\w+):'([^']+)'", ligne.group(1))) if ligne else {}
        if tuple(lus) != CHAMPS:
            problemes.append("langue %s : phrases lues %s" % (langue, sorted(lus)))
        elif "Google Analytics" not in lus["m"]:
            problemes.append("langue %s : la phrase ne nomme pas Google Analytics" % langue)
    return problemes


def phrases(texte):
    """{langue: {champ: phrase}}, lues dans le modele."""
    bandeau = "".join(m[3] for m in lire_modeles(texte) if m[2])
    return dict((l, dict(re.findall(r"(\w+):'([^']+)'",
                                    re.search(r"^\s*%s:\{(.*)\},?\s*$" % l, bandeau, re.M).group(1))))
                for l in LANGUES)


# --------------------------------------------------------------------------- la page

BANDEAU_DNN = """<script>window.dnn=window.dnn||{};(function(){var v={cc_message:"PHRASE DE DNN",cc_dismiss:"OK",
cc_link:"LIEN DE DNN",cc_morelink:"/privacy"},o=window.dnn.getVar;
window.dnn.getVar=function(k,d){return k in v?v[k]:(o?o.call(window.dnn,k,d):d);};})();</script>
<script src="/%s"></script><script src="/%s"></script>""" % BIBLIOTHEQUE[1:]


def habiller(html, modeles, jetons, bandeau=True):
    """La page telle que DNN la rendrait avec les modeles du depot et son reglage « cookies »."""
    haut = "".join(rendu(m, jetons) for m in modeles if m[2])
    bas = "".join(rendu(m, jetons) for m in modeles if not m[2])
    if bandeau:
        bas += '<link rel="stylesheet" href="/%s">' % BIBLIOTHEQUE[0]
    html = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + haut, html, count=1, flags=re.I)
    html = re.sub(r"</head>", lambda m: bas + "</head>", html, count=1, flags=re.I)
    if not bandeau:
        return html
    i = html.lower().rfind("</body>")
    return html[:i] + BANDEAU_DNN + html[i:]


def rendu(modele, jetons):
    script = poser_jetons(modele[3], jetons)
    return script if modele[0] == "GoogleTagManagerEngine" else rendu_dnn(script)


def deshabiller(html):
    """La page servie sans ses balises de mesure ; rend aussi les identifiants qu'elles portaient."""
    gtm = re.search(r"GTM-[A-Z0-9]+", html)
    ga = re.search(r"\bG-[A-Z0-9]{6,}", html)
    if not gtm or not ga:
        raise ValueError("identifiants de mesure introuvables dans la page servie")
    for motif in (r"<!-- Google Tag Manager -->.*?<!-- End Google Tag Manager -->",
                  r"<!-- Google Tag Manager \(noscript\) -->.*?<!-- End Google Tag Manager \(noscript\) -->",
                  r"<!-- Google tag \(gtag\.js\) -->\s*<script[^>]*></script>\s*<script>.*?</script>"):
        html = re.sub(motif, "", html, flags=re.S)
    if "googletagmanager.com" in html:
        raise ValueError("la page servie porte une balise de mesure que ce controle ne connait pas")
    return html, {"[GTM_ID]": gtm.group(0), "[TRACKING_ID]": ga.group(0)}


# --------------------------------------------------------------------------- le visiteur

class Visite:
    """Une visite neuve : un contexte de navigateur, ses appels de mesure, ses cookies."""

    def __init__(self, navigateur, url, preparer, javascript=True):
        self.url = url
        self.contexte = navigateur.new_context(java_script_enabled=javascript,
                                               viewport={"width": 1280, "height": 800})
        self.contexte.route(APPEL_MESURE, self._mesure)
        if preparer:
            preparer(self.contexte)
        self.page = self.contexte.new_page()
        self.appels, self.erreurs = [], []
        self.page.on("request", lambda r: self.appels.append(r.url) if APPEL_MESURE.match(r.url) else None)
        self.page.on("pageerror", lambda e: self.erreurs.append(str(e)[:160]))

    @staticmethod
    def _mesure(route):
        """Les envois sont comptes, jamais transmis."""
        if ENVOI.search(route.request.url):
            route.abort()
        else:
            route.fallback()

    def charger(self, attente=2500):
        self.appels.clear()
        self.page.goto(self.url, wait_until="load", timeout=60000)
        self.page.wait_for_timeout(attente)

    def cliquer(self, selecteur, attente=2500):
        self.appels.clear()
        self.page.locator(selecteur).first.click()
        self.page.wait_for_timeout(attente)

    def cookies(self):
        return sorted(c["name"] for c in self.contexte.cookies() if COOKIE_MESURE.match(c["name"]))

    def visible(self, selecteur):
        lieu = self.page.locator(selecteur)
        return bool(lieu.count()) and lieu.first.is_visible()


APPARENCE = """() => ['.cc-deny', '.cc-allow'].map(s => { const e = document.querySelector('.cc-window ' + s),
 c = getComputedStyle(e), r = e.getBoundingClientRect();
 return [c.color, c.backgroundColor, c.fontSize, c.fontWeight, c.borderColor, Math.round(r.height), Math.round(r.width)]; })"""


def visiter(navigateur, url, attendues, preparer=None, attente=2500):
    """Joue toutes les visites d'une page. Rend (manquements, faits)."""
    manque, faits, erreurs = [], [], []

    def exiger(vrai, message):
        if not vrai:
            manque.append(message)

    def rien(visite, quand):
        faits.append("%s : %d appel(s), cookies %s" % (quand, len(visite.appels), visite.cookies() or "aucun"))
        exiger(not visite.appels, "%s : la mesure est partie (%s)" % (quand, (visite.appels or [""])[0][:80]))
        exiger(not visite.cookies(), "%s : cookies de mesure %s" % (quand, visite.cookies()))

    def neuve(**k):
        return Visite(navigateur, url, preparer, **k)

    v = neuve()
    v.charger(attente)
    rien(v, "arrivee")
    langue = (v.page.evaluate("document.documentElement.lang") or "fr")[:2].lower()
    exiger(v.visible(".cc-window"), "arrivee : aucun bandeau")
    if v.visible(".cc-window"):
        t = attendues[langue]
        lu = [v.page.locator(s).first.inner_text().strip() for s in (".cc-message", ".cc-allow", ".cc-deny")]
        exiger(lu == ["%s %s" % (t["m"], t["plus"]), t["oui"], t["non"]], "arrivee : le bandeau dit %r" % (lu,))
        refuser, accepter = v.page.evaluate(APPARENCE)
        exiger(refuser == accepter, "arrivee : « Refuser » %r et « Accepter » %r different" % (refuser, accepter))
        lien = v.page.locator(".cc-link").first.get_attribute("href")
        exiger(lien == ("" if langue == "fr" else "/" + langue) + "/privacy", "arrivee : le lien mene a %r" % lien)
        v.cliquer(".cc-deny", attente)
        rien(v, "refus")
        v.charger(attente)
        rien(v, "refus, page suivante")
        exiger(not v.visible(".cc-window"), "refus : le bandeau revient a la page suivante")
        exiger(v.visible(".cc-revoke"), "refus : aucune languette pour changer d'avis")
        if v.visible(".cc-revoke"):
            exiger(v.page.locator(".cc-revoke").first.inner_text().strip() == t["titre"], "languette : mauvais libelle")
            v.cliquer(".cc-revoke", 1500)
            exiger(v.visible(".cc-window"), "languette : le bandeau ne se rouvre pas")
            v.cliquer(".cc-allow", attente)
            faits.append("accord : %d appel(s), cookies %s" % (len(v.appels), v.cookies() or "aucun"))
            exiger(v.appels and v.cookies(), "accord : la mesure ne part pas -- les zeros ne prouvent rien")
            v.charger(attente)
            faits.append("accord, page suivante : %d appel(s)" % len(v.appels))
            exiger(v.appels, "accord : la mesure ne repart pas a la page suivante")
            v.cliquer(".cc-revoke", 1500)
            v.cliquer(".cc-deny", attente)
            rien(v, "retrait")
            exiger(not v.page.evaluate("[...document.scripts].some(s => s.src.includes('googletagmanager.com'))"),
                   "retrait : la mesure est encore chargee dans la page")
            v.charger(attente)
            rien(v, "retrait, page suivante")
    erreurs += v.erreurs
    v.contexte.close()

    v = neuve()
    # Pose comme Google le fait : chemin `/`, et le domaine le plus large que le navigateur accepte.
    hote = urllib.parse.urlsplit(url).hostname
    domaine = hote if re.match(r"[\d.]+$|localhost$", hote) else "." + ".".join(hote.split(".")[-2:])
    v.contexte.add_cookies([{"name": n, "value": "GA1.1.1.1", "domain": domaine, "path": "/"}
                            for n in ("_ga", "_ga_ESSAI")])
    exiger(len(v.cookies()) == 2, "ancien cookie : le temoin n'est pas pose")
    v.charger(attente)
    rien(v, "ancien cookie")
    v.contexte.close()

    v = neuve()
    v.charger(attente)
    if v.visible(".cc-allow"):
        v.page.locator(".cc-allow").first.focus()
        v.page.keyboard.press("Enter")
        v.page.wait_for_timeout(attente)
        exiger(v.appels, "clavier : « Accepter » ne repond pas a la touche Entree")
        faits.append("clavier : %d appel(s) apres Entree" % len(v.appels))
    v.contexte.close()

    v = neuve(javascript=False)
    v.charger(attente)
    rien(v, "sans JavaScript")
    v.contexte.close()
    if erreurs:
        faits.append("erreurs de script de la page : %s" % sorted(set(erreurs)))
    return manque, faits


# --------------------------------------------------------------------------- les modes

GTAG_ESSAI = "document.cookie='_ga=GA1.1.1.1; path=/';fetch('https://region1.google-analytics.com/g/collect?v=2',{mode:'no-cors'}).catch(function(){});"


def essai_local(texte, navigateur, langues=LANGUES, attendues=None, attente=350):
    """Un faux site de huit pages, le modele et la bibliotheque du depot, aucun reseau.
    `attendues` : les phrases exigees, quand le texte essaye est un modele abime expres."""
    modeles, attendues = lire_modeles(texte), attendues or phrases(texte)

    class Serveur(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - nom impose par http.server
            chemin = urllib.parse.urlsplit(self.path).path.lstrip("/")
            if chemin in BIBLIOTHEQUE:
                corps, genre = (RACINE / chemin).read_bytes(), "text/css" if chemin.endswith("css") else "text/javascript"
            else:
                langue = chemin.strip("/") or "fr"
                html = '<!DOCTYPE html><html lang="%s-XX" dir="%s"><head><meta charset="utf-8"><title>x</title></head>' \
                       '<body><p>x</p></body></html>' % (langue, "rtl" if langue in ("ar", "fa") else "ltr")
                html = habiller(html, modeles, JETONS)
                corps, genre = html.encode("utf-8"), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", genre)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *a):
            pass

    def preparer(contexte):
        def google(route):
            if ENVOI.search(route.request.url):
                route.abort()
            elif "/gtag/js" in route.request.url:
                route.fulfill(status=200, content_type="text/javascript", body=GTAG_ESSAI)
            else:
                route.fulfill(status=200, content_type="text/javascript", body="")
        contexte.route(APPEL_MESURE, google)

    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Serveur)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    try:
        base = "http://127.0.0.1:%d/" % serveur.server_address[1]
        return dict((l, visiter(navigateur, base + ("" if l == "fr" else l + "/"), attendues, preparer, attente))
                    for l in langues)
    finally:
        serveur.shutdown()
        serveur.server_close()


def avant_la_pose(texte, navigateur, url):
    """La page servie, rejouee dans le navigateur avec le modele du depot."""
    modeles = lire_modeles(texte)

    def preparer(contexte):
        origine = urllib.parse.urlsplit(url)[:2]

        def reecrire(route):
            if route.request.resource_type != "document" or urllib.parse.urlsplit(route.request.url)[:2] != origine:
                route.fallback()
                return
            reponse = route.fetch()
            html, jetons = deshabiller(reponse.text())
            route.fulfill(response=reponse, body=habiller(html, modeles, jetons,
                                                          bandeau="cookieconsent.min.js" not in html))
        contexte.route("**/*", reecrire)
    return visiter(navigateur, url, phrases(texte), preparer, 5000)


def main(argv=None):
    analyse = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analyse.add_argument("urls", nargs="*", metavar="URL")
    analyse.add_argument("--modele", action="store_true", help="lire le modele du depot, hors ligne")
    analyse.add_argument("--essai-local", action="store_true", help="vrai navigateur, faux site, aucun reseau")
    analyse.add_argument("--avant", action="store_true", help="rejouer la page servie avec le modele du depot")
    args = analyse.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    texte = MODELE.read_text(encoding="utf-8-sig")
    problemes = problemes_du_modele(texte)
    for p in problemes:
        print("MANQUE|modele|%s" % p)
    print("MODELE|%s" % ("TENU" if not problemes else "%d manquement(s)" % len(problemes)))
    if not (args.essai_local or args.urls):
        return 2 if problemes else 0
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("ECHEC|Playwright absent (`pip install playwright`, `playwright install chromium`, et sans `-I`)")
        return 1
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=True)
        try:
            resultats = {}
            if args.essai_local:
                resultats.update(essai_local(texte, navigateur))
            for url in map(urllib.parse.quote, args.urls, ["%/:?&=#"] * len(args.urls)):
                resultats[url] = avant_la_pose(texte, navigateur, url) if args.avant else \
                    visiter(navigateur, url, phrases(texte), None, 5000)
        except Exception as e:  # noqa: BLE001 - une mesure impossible n'est pas un manquement
            print("ECHEC|mesure impossible : %s" % str(e)[:300])
            return 1
        finally:
            navigateur.close()
    for nom, (manque, faits) in resultats.items():
        for f in faits:
            print("FAIT|%s|%s" % (nom, f))
        for m in manque:
            print("MANQUE|%s|%s" % (nom, m))
        print("PAGE|%s|%s" % (nom, "TENUE" if not manque else "%d manquement(s)" % len(manque)))
    manquements = len(problemes) + sum(len(m) for m, _ in resultats.values())
    print("VERDICT|%s" % ("TENU" if not manquements else "%d MANQUEMENT(S)" % manquements))
    return 2 if manquements else 0


if __name__ == "__main__":
    sys.exit(main())
