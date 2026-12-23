#!/usr/bin/env python3
"""Mesure les faces Scénario dans le CardPen du dépôt (#2634, P23-107).

Rend les 167 cartes dans chaque langue avec le gabarit, le CSV et le `frame.js`
de l'arbre donné, applique les ajustements que `generateImages()` applique avant
la capture, puis lit la géométrie de chaque carte dans le navigateur.

Une carte est en défaut si :
  - la première ligne du texte commence au-dessus du bas du bandeau (recouverte) ;
  - une ligne du titre sort du bandeau en hauteur ;
  - un nom de rôle sort du cadre, à droite ou à gauche ;
  - le dernier bloc descend dans la marge basse du corps.

Usage :
    python tools/2634-sonde-cartes-scenario.py [--racine DIR] [--langues fr,ru] [--json FICHIER]

Sortie : une ligne par langue. Code 0 = aucun défaut, 3 = au moins un, 1 = la
mesure n'a pas pu se faire. Pour l'état d'avant, donner à `--racine` un arbre de
travail sur l'ancien commit : la sonde n'appelle que les ajustements qui y existent.

Demande Playwright et son Chromium, et le réseau (polices du gabarit). Hors CI.
"""
import argparse
import csv
import functools
import io
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

LANGUES = ["fr", "en", "es", "pt", "ru", "ar", "fa", "zh"]
GABARIT = "Cards/Scenarii/Argumentum_Scenarii_Face_fr.json"
DONNEES = "Cards/Scenarii/Argumentum Scenarii - Cards.csv"

# Même remplacement que ApplyFieldConversions : le jeton `<nom>}}`, jamais un attribut.
CHAMPS = {
    "catégorie": "category", "titre": "title", "contexte": "context", "enjeu": "issue",
    "piocheur": "drawer", "baratineur": "smoothTalker", "suggestion": "suggestion",
}

AJUSTER_ET_LIRE = r"""() => [...document.getElementsByTagName('card')].map(card => {
    for (const nom of ['autoFitCardTitles', 'autoFitScenarioCard', 'autoFitBodyText', 'autoFitFamilyGrid'])
        if (typeof window[nom] === 'function') window[nom](card);
    const un = s => card.querySelector(s);
    const boite = e => e.getBoundingClientRect();
    const texte = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
    const police = e => parseFloat(getComputedStyle(e).fontSize);
    const corps = un('.body'), titre = un('.title'), roles = un('.roles');
    const c = boite(corps), t = boite(titre), tt = texte(titre), s = getComputedStyle(corps);
    const premier = texte(un('.contexte').textContent.trim() ? un('.contexte') : un('.enjeu'));
    const noms = [...roles.querySelectorAll(':scope > div > div')].map(texte);
    return {
        policeCorps: police(corps), policeTitre: police(titre), policeRoles: police(roles),
        texteSousBandeau: t.bottom - premier.top,
        titreHorsBandeau: Math.max(t.top - tt.top, tt.bottom - t.bottom),
        roleHorsCadre: Math.max(...noms.map(r => Math.max(r.right - c.right, c.left - r.left))),
        dansMargeBasse: boite(corps.lastElementChild).bottom
            - (c.bottom - parseFloat(s.paddingBottom) - parseFloat(s.borderBottomWidth)),
    };
})"""

# (clé, seuil en px, libellé). Le titre a 3 px de jeu : la boîte de ligne d'une
# capitale dépasse sa hauteur visible sans que rien ne sorte à l'œil.
DEFAUTS = [
    ("texteSousBandeau", 0.0, "texte sous le bandeau"),
    ("titreHorsBandeau", 3.0, "titre hors du bandeau"),
    ("roleHorsCadre", 0.0, "nom de rôle hors du cadre"),
    ("dansMargeBasse", 1.0, "bas dans la marge"),
]


class Silencieux(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def gabarit_pour(base, langue):
    """Le gabarit français, réécrit pour `langue` comme le fait la configuration du convertisseur."""
    g = dict(base)
    if langue == "fr":
        return g
    m = g["mustache"]
    for fr, en in CHAMPS.items():
        colonne = en if langue == "en" and en != "suggestion" else f"{en}_{langue}"
        if fr + "}}" not in m:
            raise SystemExit(f"gabarit : jeton « {fr}}}}} » introuvable")
        m = m.replace(fr + "}}", colonne + "}}")
    g["mustache"] = m.replace("argu-lang-fr", "argu-lang-" + langue).replace('lang="fr"', f'lang="{langue}"')
    return g


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--racine", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--langues", default=",".join(LANGUES))
    ap.add_argument("--json", help="écrire toutes les mesures dans ce fichier")
    a = ap.parse_args()
    langues = a.langues.split(",")
    if set(langues) - set(LANGUES):
        ap.error("langue inconnue : " + ", ".join(sorted(set(langues) - set(LANGUES))))

    from playwright.sync_api import sync_playwright

    racine = pathlib.Path(a.racine)
    base = json.loads((racine / GABARIT).read_text(encoding="utf-8-sig"))
    with open(racine / DONNEES, encoding="utf-8-sig", newline="") as f:
        base["csv"] = f.read()
    lignes = list(csv.DictReader(io.StringIO(base["csv"])))

    serveur = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencieux, directory=str(racine)))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    mesures, total = {}, 0
    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        page = navigateur.new_page()
        for langue in langues:
            page.goto(f"http://127.0.0.1:{serveur.server_port}/Generation/CardPen/index.html")
            page.wait_for_function("() => typeof cardpen !== 'undefined' && cardpen.form && cardpen.write")
            page.evaluate("s => cardpen.form.set(JSON.parse(s))", json.dumps(gabarit_pour(base, langue)))
            page.evaluate("cardpen.write.generate(cardpen.form.get(), 'image')")
            page.wait_for_timeout(6000)
            cadre = [f for f in page.frames if f != page.main_frame][-1]
            cadre.wait_for_function(
                "() => typeof generateImages === 'function' && document.fonts.status === 'loaded'"
                " && [...document.images].every(i => i.complete)", timeout=120000)
            page.wait_for_timeout(1500)
            cartes = cadre.evaluate(AJUSTER_ET_LIRE)
            if len(cartes) != len(lignes):
                raise SystemExit(f"{langue} : {len(cartes)} cartes rendues pour {len(lignes)} lignes du CSV")
            for carte, ligne in zip(cartes, lignes):
                carte["path"] = ligne["path"]
            mesures[langue] = cartes
            morceaux = []
            for cle, seuil, libelle in DEFAUTS:
                touchees = [c["path"] for c in cartes if c[cle] > seuil]
                total += len(touchees)
                morceaux.append(f"{libelle} {len(touchees)}" + (f" ({', '.join(touchees[:6])}{'…' if len(touchees) > 6 else ''})" if touchees else ""))
            print(f"{langue} : {len(cartes)} cartes ; " + " ; ".join(morceaux)
                  + f" ; police du corps, minimum {min(c['policeCorps'] for c in cartes):.1f} px", flush=True)
        navigateur.close()
    serveur.shutdown()
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(mesures, ensure_ascii=False, indent=1), encoding="utf-8")
    return 3 if total else 0


if __name__ == "__main__":
    sys.exit(main())
