#!/usr/bin/env python3
"""#1502/G7 — Règles : site publié vs cartes du dépôt (instrument, lecture seule).

Télécharge les 6 pages publiées (landing + 5 détails de variantes) et une page
« Règles » par langue, en extrait les sections du volet de contenu DNN, les
apparie INTRA-variante aux sections markdown des 15 cartes de « Argumentum
Rules - Cards.csv » (colonne Text, fr), et MESURE la matrice de similarité + les
deltas de contenu nominatifs (compteurs joueurs par variante dans les 8 langues,
historique git -S). Chaque verdict est CALCULÉ — rien d'imprimé en chaîne fixe
(#1517 v1 : T4 avait traversé le rc=0 parce que sa conclusion était un print figé).

Référence de rédaction : docs/quality/1502-g7-regles-site-vs-cartes-2026-09-23.md.

Gardes :
- lecture seule stricte (GET sur les pages publiques, aucun POST/auth/écriture) ;
- aucune écriture CSV/gabarit — ceci est un instrument de dossier d'arbitrage.

Usage :
  python docs/corpus/rules-site-vs-cards.py [csv_path] [--base URL]
                                           [--langs fr,en,…] [--self-test]
    csv_path optionnel : copie du CSV pour le CONTRÔLE INVERSE par mutation
    (ex. compteur de Rules_09 changé ⇒ verdict « beau » doit basculer à ECART).
    --base : cible des pages (défaut = prod). La préprod se sonde par
      --base https://dnn.argumentum.myia.io/R%C3%A8gles
    — DoD du grain R-site (#1502) : rejeu sur la préprod après écriture.
    --langs : sous-ensemble de langues (défaut : les 8 — fr en ru pt es ar fa zh).
    --self-test : contrôle inverse HORS LIGNE (aucune requête, aucun dépôt git) :
      joue des mutants sur un jeu d'essai en mémoire et rend 2 si un défaut
      n'est pas vu. C'est lui qui prouve que l'instrument peut rougir.

Compteurs joueurs : une ligne par langue × variante (8 × 5 = 40), site publié
d'un côté, carte du dépôt de l'autre, appariés par TITRE (jamais par rang :
l'ordre des sections du site n'est pas celui des cartes). Le contrôle « par
rang » est calculé et affiché à côté.

Codes de sortie :
  0  extraction complète et structurelle cohérente (les écarts site↔cartes
     sont des RÉSULTATS, pas des erreurs) ;
  2  erreur structurelle : page (ou page de langue) inaccessible, appariement
     insuffisant (<30 paires), compteur introuvable sur une carte attendue,
     compteur carte divergeant de la valeur décidée par l'owner
     (EXPECTED_CARD_COUNTERS), une ligne de langue « NON APPARIE » ou
     « COMPTEUR CARTE ABSENT », ou git indisponible.
"""
import csv
import html
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
from difflib import SequenceMatcher

BASE = "https://www.argumentum.games/R%C3%A8gles"
VARIANTS = {
    "l-ecole-des-menteurs": ("ecole", ["Rules_01", "Rules_02", "Rules_03", "Rules_04", "Rules_05", "Rules_06"], "Rules_02"),
    "le-bingo-mixologie-argumentative": ("bingo", ["Rules_07", "Rules_08"], "Rules_07"),
    "le-dernier-beau-parleur": ("beau", ["Rules_09", "Rules_10"], "Rules_09"),
    "le-moulin-a-baratin": ("moulin", ["Rules_11", "Rules_12"], "Rules_11"),
    "la-parlote-coinchee": ("parlote", ["Rules_13", "Rules_14", "Rules_15"], "Rules_13"),
}
SITE_VARIANT_LABELS = [
    ("ecole", "L'école des menteurs"),
    ("bingo", "Le Bingo mixologie argumentative"),
    ("moulin", "Le moulin à baratin"),
    ("beau", "Le dernier beau parleur"),
    ("parlote", "La parlote coinchée"),
]
TIMEOUT = 30
# --- 8 langues (grain P23-63, #1502) ----------------------------------------------
# Une ligne par langue ET par variante. Deux lectures independantes :
#   - STRUCTURELLE : premiere ligne qui porte un nombre, dans la section (site)
#     ou dans la carte (depot) ; le mot de « joueurs » n'est pas requis pour
#     trouver le compteur ;
#   - LEXICALE : le mot de « joueurs » de la langue est recherche en plus ; un
#     compteur trouve sans ce mot est signale (croisement des deux lectures).
# L'appariement se fait par TITRE, jamais par rang : l'ordre des sections du site
# (ecole, bingo, moulin, beau, parlote) differe de l'ordre des cartes (ecole,
# bingo, beau, moulin, parlote) — un appariement par rang verrait deux faux
# ecarts dans chacune des huit langues. Le controle « par rang » est CALCULE et
# affiche : la difference est montree, pas affirmee.
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
COLONNES = {
    "fr": "Text", "en": "Text_en", "ru": "Text_ru", "pt": "Text_pt",
    "es": "Text_es", "ar": "Text_ar", "fa": "Text_fa", "zh": "Text_zh",
}
JOUEURS = {
    "fr": r"joueurs?|joueuses?", "en": r"players?", "ru": r"игрок\w*",
    "pt": r"jogador\w*", "es": r"jugador\w*", "ar": r"لاع\w*",
    "fa": r"بازیکن\w*", "zh": r"玩家",
}
# variante -> (cartes de la variante, carte qui porte le compteur)
VARIANTE_PK = {vk: (pks, cpt) for _s, (vk, pks, cpt) in VARIANTS.items()}
# ordre des CARTES (par pk de la carte « cover ») : sert au controle « par rang »
ORDRE_CARTES = [vk for _s, (vk, pks, _c) in
                sorted(VARIANTS.items(), key=lambda kv: kv[1][1][0])]
RE_COUNTER_CARD = re.compile(r"R[èe]gles du jeu\s*:\s*(de\s+(\d+)\s+[àa]\s+(\d+)|(\d+))\s*joueurs")
RE_COUNTER_SITE = re.compile(r"(de\s+(\d+)\s+[àa]\s+(\d+)|(?<!\d)(\d+))\s*joueurs")
# Décision owner 23/09 (#1502 c.5794914387, « monter à 10 joueurs, ça passe avec le
# nouveau deck ») : la carte École annonce « de 3 à 10 joueurs ». La
# re-synchronisation a eu lieu : le site publié sert « 3-10 », comme la carte
# (relevé du 03/12/2026, 8 langues, cf. matrice ci-dessous). Le commentaire
# d'avant — « le site reste à 4-10, l'écart est ATTENDU » — décrivait un état
# périmé : le garder aurait fait lire un écart inexistant.
EXPECTED_CARD_COUNTERS = {"ecole": (3, 10)}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "argumentum-diff/1502 (read-only)"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"ERREUR: page inaccessible {url} — {e}")
        return None


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("’", "'").replace(" ", " ")
    s = re.sub(r"[*_#>`]+", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def sim(a, b):
    # autojunk=False (mesuré 2026-10-09, phase écriture R-site) : l'heuristique par
    # défaut marque comme « junk » tout élément de b comptant PLUS de
    # len(b)//100 + 1 occurrences, et seulement si len(b) ≥ 200 (seuil exact de
    # difflib : len(idxs) > n//100 + 1 — pas « ≥ 1 % », qui confondrait >3 et ≥2 à
    # n=200). L'élément de difflib est générique ; sur nos chaînes c'est le
    # caractère — en pratique TOUTES les lettres fréquentes du français. Deux textes
    # à 94,9 % de contenu commun dont la divergence est en tête (les 2 items owner
    # de Variants École : « A 5 joueurs et plus… », « Autant de vainqueurs au nombre
    # de votes… ») rendaient 0.109 au lieu de 0.949 : les seeds détruites empêchent
    # la recherche de blocs de retrouver les items 2-4 identiques. Contrôle : une
    # paire quasi identique divergeant en queue (moulin) rend 0.994 dans les deux
    # modes — le défaut ne se voit QUE sur une divergence en tête, exactement la
    # configuration des exceptions nominatives du plan.
    return round(SequenceMatcher(None, a, b, autojunk=False).ratio(), 3) if a and b else 0.0


def text_of(fragment):
    f = re.sub(r"<script.*?</script>", "", fragment, flags=re.S | re.I)
    f = re.sub(r"<style.*?</style>", "", f, flags=re.S | re.I)
    f = re.sub(r"<br\s*/?>", "\n", f, flags=re.I)
    f = re.sub(r"</(p|li|h[1-6]|tr|div)>", "\n", f, flags=re.I)
    f = re.sub(r"<li[^>]*>", "- ", f, flags=re.I)
    f = re.sub(r"<[^>]+>", "", f)
    f = html.unescape(f)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in f.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def site_sections(raw):
    m = re.search(r'id="dnn_ContentPane"(.*?)(?:<footer|id="dnn_FooterPane")', raw, re.S)
    pane = m.group(1) if m else raw
    parts = re.split(r"(<h[23][^>]*>.*?</h[23]>)", pane, flags=re.S | re.I)
    doc, heading = [], None
    for p in parts:
        if re.match(r"<h[23]", p, re.I):
            heading = text_of(p)
            doc.append((heading, ""))
        elif heading is not None and doc:
            doc[-1] = (heading, doc[-1][1] + text_of(p) + "\n")
    return doc


def nkey(s):
    n = norm(s)
    n = re.sub(r"^(\d+\.\s*)", "", n)
    n = n.replace(":", "").replace("de la manche", "").strip()
    return n.replace("resume du jeu", "resume")


def card_sections(text):
    parts = re.split(r"(^#{1,3}\s+.*$)", text, flags=re.M)
    cur, out = None, {}
    for p in parts:
        if p and re.match(r"^#{1,3}\s", p) and "\n" not in p.strip():
            cur = re.sub(r"^#+\s*", "", p.strip())
            out[cur] = ""
        elif cur is not None:
            out[cur] += p + "\n"
    return out


def counter_card(text):
    """(min, max) du compteur d'une carte, None si absent."""
    m = RE_COUNTER_CARD.search(text)
    if not m:
        return None
    if m.group(2):
        return (int(m.group(2)), int(m.group(3)))
    return (int(m.group(4)), int(m.group(4)))


def counter_site(label, landing_text):
    """(min, max) du compteur annoncé sur la landing pour la variante, None si absent."""
    idx = landing_text.find(label)
    if idx < 0:
        return None
    m = RE_COUNTER_SITE.search(landing_text, idx + len(label))
    if not m:
        return None
    if m.group(2):
        return (int(m.group(2)), int(m.group(3)))
    return (int(m.group(4)), int(m.group(4)))


def git_s_count(needle):
    """Compte les commits touchant l'occurrence — EXÉCUTÉ, pas imprimé."""
    ref = "origin/master"
    try:
        r = subprocess.run(["git", "log", "--oneline", "-S", needle, ref, "--", "Cards/Rules/"],
                           capture_output=True, text=True, timeout=30)
        return len([l for l in r.stdout.splitlines() if l.strip()])
    except Exception:
        return None


def count_occurrences(needle, rows):
    """Occurrences du needle dans le CSV ACTUEL (colonne Text des 15 cartes)."""
    return sum((t or "").count(needle) for t in rows.values())


def git_s_verdict(n_commits, occurrences_now):
    """Verdict CALCULÉ d'un `git log -S`, sans légende accolée au compte.

    -S liste les commits où le NOMBRE d'occurrences a changé. « 1 commit » signifie
    donc UNE variation (entrée ou retrait unique) — il ne dit rien, seul, sur la
    présence actuelle : c'est le CSV lu qui la dit. Jusqu'au 29/11/2026 la ligne
    portait « (0 = jamais existé dans la lignée cartes) » quelle que soit la valeur,
    et cette légende a été lue comme un résultat deux fois sur #1502 (c.6858054471,
    c.7000640223 : « 1 commit (jamais dans la lignée cartes) » alors que la phrase
    est dans le CSV, entrée par 80dccece, #1862).
    """
    if n_commits is None:
        return "git indisponible"
    if n_commits == 0:
        return "0 commit — jamais existé dans la lignée cartes"
    presence = "PRESENT" if occurrences_now > 0 else "ABSENT"
    return (f"{n_commits} commit(s) — autant de variations du nombre d'occurrences ; "
            f"{presence} du CSV actuel ({occurrences_now} occurrence(s))")


# ---------------------------------------------------------------------------
# 8 langues : compteurs joueurs, site x cartes (grain P23-63, #1502)
# ---------------------------------------------------------------------------


def chiffres(ligne):
    """Nombres d'une ligne, chiffres UNICODE compris (۳ persan, ۱۰)."""
    return [int(n) for n in re.findall(r"\d+", ligne)]


def premiere_ligne_nombree(lignes):
    for ligne in lignes:
        if re.search(r"\d", ligne):
            return ligne
    return None


def titre_carte(rows, pk):
    """Premier titre de niveau 2 de la carte « cover » : le titre de la variante."""
    for ligne in (rows.get(pk) or "").split("\n"):
        ligne = ligne.strip()
        if ligne.startswith("##"):
            return re.sub(r"^#+\s*", "", ligne).strip()
    return None


def compteur_carte(rows, pk):
    """(ligne, nombres) de la carte : premiere ligne qui porte un nombre."""
    lignes = [x.strip() for x in (rows.get(pk) or "").split("\n") if x.strip()]
    ligne = premiere_ligne_nombree(lignes)
    if ligne is None:
        return None, []
    return ligne, chiffres(ligne)


def sections_numerotees(brut):
    """[(titre, ligne_avec_nombre, nombres)] : une section = un titre h2/h3."""
    out = []
    for titre, corps in site_sections(brut):
        lignes = [x.strip() for x in corps.split("\n") if x.strip()]
        ligne = premiere_ligne_nombree(lignes)
        if ligne is not None:
            out.append((titre, ligne, chiffres(ligne)))
    return out


def lignes_colonne(records, colonne):
    """{pk: texte} pour la colonne demandee du CSV des cartes."""
    return {r["pk"].strip(): (r.get(colonne) or "") for r in records}


def lignes_de_langue(brut, rows_langue, lang):
    """Une ligne par variante : ce que dit le SITE et ce que disent les CARTES.

    L'appariement est fait par TITRE normalise (jamais par rang).
    """
    sections = sections_numerotees(brut)
    mot = re.compile(JOUEURS[lang], re.I)
    lignes = []
    for vk in ORDRE_CARTES:
        pks, pk_cpt = VARIANTE_PK[vk]
        pk_cover = pks[0]
        titre = titre_carte(rows_langue, pk_cover)
        ligne_carte, nums_carte = compteur_carte(rows_langue, pk_cpt)
        site = None
        for t, l, n in sections:
            if norm(t) == norm(titre if titre is not None else "\x00absent"):
                site = (t, l, n)
                break
        lignes.append({
            "variante": vk,
            "titre_carte": titre,
            "pk_carte": pk_cpt,
            "ligne_carte": ligne_carte,
            "nums_carte": nums_carte,
            "site": site,
            "mot_site": bool(site and mot.search(site[1])),
            "mot_carte": bool(ligne_carte and mot.search(ligne_carte)),
        })
    return lignes, sections


def verdict(ligne):
    """Verdict CALCULE d'une ligne (langue, variante)."""
    site = ligne["site"]
    if site is None:
        return "NON APPARIE"
    if not ligne["nums_carte"]:
        return "COMPTEUR CARTE ABSENT"
    if ligne["nums_carte"] != site[2]:
        return "ECART"
    if not (ligne["mot_site"] and ligne["mot_carte"]):
        return "MOT ABSENT"
    return "CONCORDANT"


def controle_rang(lignes, sections):
    """Combien de faux ecarts produirait un appariement par RANG (CALCULE).

    L'ordre du site est celui de la page ; l'ordre des cartes est celui des
    couvertures. On compte les positions ou les deux ordres divergent.
    """
    ordre_site = []
    for t, _l, _n in sections:
        v = next((x["variante"] for x in lignes
                  if x["site"] and norm(x["site"][0]) == norm(t)), None)
        if v:
            ordre_site.append(v)
    faux = sum(1 for i, v in enumerate(ordre_site)
               if i < len(ORDRE_CARTES) and v != ORDRE_CARTES[i])
    return ordre_site, faux


def matrice_langues(base, records, langs):
    """Toutes les lignes (langue, variante), les problemes structurels et les
    resultats du controle « par rang » (une entree par langue)."""
    racine, page = base.rsplit("/", 1)
    toutes, problemes, controles = [], [], []
    for lang in langs:
        url = base if lang == "fr" else "%s/%s/%s" % (racine, lang, page)
        brut = fetch(url)
        if brut is None:
            problemes.append("langue %s : page inaccessible (%s)" % (lang, url))
            continue
        lignes, sections = lignes_de_langue(brut, lignes_colonne(records, COLONNES[lang]), lang)
        for x in lignes:
            x["langue"] = lang
        toutes.extend(lignes)
        ordre_site, faux = controle_rang(lignes, sections)
        controles.append((lang, faux, ordre_site, len(sections)))
    return toutes, problemes, controles


# ---------------------------------------------------------------------------
# Controle inverse HORS LIGNE : chaque detecteur doit voir son defaut fabrique
# ---------------------------------------------------------------------------


def _page_synth(titres, compteurs, mot="joueurs", supplementaires=None):
    """Page HTML d'essai : une section h2 par variante, avec son compteur.

    `supplementaires` : une ligne supplementaire par section (None si la
    section n'en porte pas). Une section qui porte UNE SECONDE ligne numerotee
    apres son compteur rend la lecture "premiere ligne numerotee" porteuse : un
    mutant "derniere ligne numerotee" y verrait d'autres nombres.
    """
    morceaux = []
    for index, (titre, cpt) in enumerate(zip(titres, compteurs)):
        if len(cpt) == 1:
            ligne = "%d %s" % (cpt[0], mot)
        else:
            ligne = "de %d à %d %s" % (cpt[0], cpt[1], mot)
        extra = ""
        if supplementaires and index < len(supplementaires) and supplementaires[index]:
            extra = "<p>%s</p>" % supplementaires[index]
        morceaux.append("<h2>%s</h2><p>%s</p>%s" % (titre, ligne, extra))
    return ('<html><body><div id="dnn_ContentPane">' + "".join(morceaux)
            + "</div><footer>x</footer></body></html>")


def _texte_compteur(cpt):
    if len(cpt) == 1:
        return "%d joueurs" % cpt[0]
    return "de %d à %d joueurs" % (cpt[0], cpt[1])


def _self_test():
    """Auto-test hors ligne : aucune requete, aucun depot git, aucun artefact.

    Un jeu d'essai est fabrique en memoire (des pages et 15 cartes) ; chaque
    detecteur doit d'abord passer sur le jeu sain, puis voir son defaut
    fabrique. Un defaut non vu est un echec (code de sortie 2). Le nombre de
    verifications jouees est COMPTE : un auto-test qui se vide doit rougir.
    """
    # Titres et compteurs sont attaches a la VARIANTE : la meme variante porte
    # le meme titre et le meme compteur des deux cotes. Les VALEURS sont celles
    # du releve du 03/12/2026 (site public, 8 langues).
    TITRE = {"ecole": "L'école des menteurs", "bingo": "Le Bingo mixologie argumentative",
             "moulin": "Le moulin à baratin", "beau": "Le dernier beau parleur",
             "parlote": "La parlote coinchée"}
    COMPTEUR = {"ecole": (3, 10), "bingo": (1, 20), "moulin": (2, 8),
                "beau": (1, 8), "parlote": (4,)}
    # Ordre du SITE (celui de la landing) et ordre des CARTES (celui des
    # couvertures) : beau et moulin y sont inverses.
    ordre_site = [v for v, _label in SITE_VARIANT_LABELS]
    # (variante, carte « cover », carte qui porte le compteur), dans l'ordre des
    # cartes — lu sur le depot : l'ecole porte son titre sur la cover et son
    # compteur sur la carte suivante, les quatre autres portent les deux sur la cover.
    disposition = [(vk, VARIANTE_PK[vk][0][0], VARIANTE_PK[vk][1]) for vk in ORDRE_CARTES]
    echecs = []
    joues = []

    def joue(nom, vu):
        """Une verification jouee : son defaut doit etre VU, sinon c'est un echec."""
        joues.append(nom)
        if not vu:
            echecs.append("%s : le defaut n'est pas vu" % nom)

    def cartes_synth():
        rows = {}
        for vk, pk_cover, pk_cpt in disposition:
            ligne = "*Règles du jeu : %s*" % _texte_compteur(COMPTEUR[vk])
            if pk_cover == pk_cpt:
                rows[pk_cover] = "## %s\n\n%s" % (TITRE[vk], ligne)
            else:
                rows[pk_cover] = "## %s" % TITRE[vk]
                rows[pk_cpt] = ligne
        return rows

    # La PREMIERE section du jeu d'essai porte UNE SECONDE ligne numerotee apres
    # son compteur. Sans elle, la lecture "premiere ligne numerotee" et la
    # lecture "derniere ligne numerotee" se confondraient, et un mutant
    # "derniere ligne" passerait sans etre vu.
    SUPPLEMENTAIRE = "Duree conseillee : 45 minutes"

    def page_synth(ordre, mot="joueurs"):
        supplementaires = [SUPPLEMENTAIRE if i == 0 else None
                           for i, _v in enumerate(ordre)]
        return _page_synth([TITRE[v] for v in ordre], [COMPTEUR[v] for v in ordre],
                           mot=mot, supplementaires=supplementaires)

    def positions_differentes(a, b):
        return sum(1 for x, y in zip(a, b) if x != y)

    cartes = cartes_synth()
    page = page_synth(ordre_site)
    lignes, sections = lignes_de_langue(page, cartes, "fr")

    # 1. jeu sain : les cinq variantes sont concordantes, compteur fixe compris
    joue("jeu sain (5 variantes concordantes)",
         len(lignes) == len(ORDRE_CARTES)
         and all(verdict(x) == "CONCORDANT" for x in lignes))
    joue("compteur fixe (un seul nombre) lu",
         bool(lignes) and lignes[-1]["nums_carte"] == [4])

    # 2. trois ordres du site (ordre reel, ordre des cartes, extremites permutees) :
    #    l'appariement par TITRE tient partout, et le controle « par rang » vaut
    #    exactement le nombre de positions differentes — 0 quand les ordres
    #    coincident (il n'invente rien), plus que 0 au moins une fois (il voit).
    permutes = [ordre_site, list(ORDRE_CARTES)]
    extremites = list(ordre_site)
    extremites[0], extremites[-1] = extremites[-1], extremites[0]
    permutes.append(extremites)
    titre_ok, rang_ok, rang_vu = True, True, False
    for p in permutes:
        lp, sp = lignes_de_langue(page_synth(p), cartes, "fr")
        titre_ok = titre_ok and all(verdict(x) == "CONCORDANT" for x in lp)
        ordre_lu, faux = controle_rang(lp, sp)
        rang_ok = rang_ok and ordre_lu == p and faux == positions_differentes(p, ORDRE_CARTES)
        rang_vu = rang_vu or faux > 0
    joue("appariement par titre sous 3 ordres du site", titre_ok)
    joue("controle par rang (0 si meme ordre, sinon les positions differentes)",
         rang_ok and rang_vu)

    # 3. mutant : le compteur du SITE change (ecole : 3-10 devient 3-12)
    cpts = [COMPTEUR[v] for v in ordre_site]
    cpts[0] = (3, 12)
    l2, _ = lignes_de_langue(_page_synth([TITRE[v] for v in ordre_site], cpts), cartes, "fr")
    joue("compteur du site change", verdict(l2[0]) != "CONCORDANT")

    # 4. mutant : le compteur de la CARTE change
    rows3 = cartes_synth()
    rows3[disposition[0][2]] = "*Règles du jeu : de 3 à 12 joueurs*"
    l3, _ = lignes_de_langue(page, rows3, "fr")
    joue("compteur de la carte change", verdict(l3[0]) != "CONCORDANT")

    # 5. chiffres persans : lus comme des nombres, et la forme ASCII seule est
    #    aveugle (controle inverse du choix)
    nums = chiffres("از ۳ تا ۱۰ بازیکن")
    joue("chiffres persans (lecture)", nums == [3, 10])
    joue("controle inverse : la forme ASCII seule est aveugle",
         not re.findall(r"[0-9]+", "از ۳ تا ۱۰ بازیکن"))

    # 6. mutant : un titre du site n'a pas de carte
    t3 = [TITRE[v] for v in ordre_site]
    t3[0] = "Titre inconnu"
    l6, _ = lignes_de_langue(_page_synth(t3, [COMPTEUR[v] for v in ordre_site]), cartes, "fr")
    joue("titre du site sans carte", verdict(l6[0]) == "NON APPARIE")

    # 7. mutant : le mot de « joueurs » disparait du cote site
    l7, _ = lignes_de_langue(page_synth(ordre_site, mot=""), cartes, "fr")
    joue("mot « joueurs » absent du site", verdict(l7[0]) == "MOT ABSENT")

    # 8. persan de bout en bout : titres, chiffres et mot persans des DEUX cotes
    #    doivent etre concordants ; le mot persan retire des cartes doit etre vu
    vers_fa = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    titres_fa = ["بازی یک", "بازی دو", "بازی سه", "بازی چهار", "بازی پنج"]
    couples_fa = [(pk_cover, pk_cpt, titre, COMPTEUR[vk])
                  for (vk, pk_cover, pk_cpt), titre in zip(disposition, titres_fa)]

    def nombre_fa(cpt):
        n = "از %d تا %d" % cpt if len(cpt) == 2 else "%d" % cpt[0]
        return n.translate(vers_fa)

    def page_fa(mot_):
        morceaux = ["<h2>%s</h2><p>%s %s</p>" % (titre, nombre_fa(cpt), mot_)
                    for _pc, _pt, titre, cpt in couples_fa]
        return ('<html><body><div id="dnn_ContentPane">' + "".join(morceaux)
                + "</div><footer>x</footer></body></html>")

    def cartes_fa(mot_):
        out = {}
        for pk_cover, pk_cpt, titre, cpt in couples_fa:
            ligne = "*%s %s*" % (nombre_fa(cpt), mot_)
            if pk_cover == pk_cpt:
                out[pk_cover] = "## %s\n\n%s" % (titre, ligne)
            else:
                out[pk_cover] = "## %s" % titre
                out[pk_cpt] = ligne
        return out

    l8, _ = lignes_de_langue(page_fa("بازیکن"), cartes_fa("بازیکن"), "fa")
    joue("persan de bout en bout (concordant)",
         bool(l8) and all(verdict(x) == "CONCORDANT" and x["nums_carte"] == x["site"][2]
                          for x in l8))
    l9, _ = lignes_de_langue(page_fa("بازیکن"), cartes_fa(""), "fa")
    joue("mot persan absent des cartes",
         bool(l9) and all(verdict(x) == "MOT ABSENT" for x in l9))

    # 9. mutant : la lecture "derniere ligne numerotee" (au lieu de la premiere).
    #    La section qui porte une seconde ligne numerotee rend les deux lectures
    #    DIFFERENTES : le mutant est vu, il ne passe pas.
    def derniere_ligne_nombree(lignes):
        for ligne in reversed(lignes):
            if re.search(r"\d", ligne):
                return ligne
        return None

    def sections_dernier(brut):
        out = []
        for titre, corps in site_sections(brut):
            lignes = [x.strip() for x in corps.split("\n") if x.strip()]
            ligne = derniere_ligne_nombree(lignes)
            if ligne is not None:
                out.append((titre, ligne, chiffres(ligne)))
        return out

    premiere = sections_numerotees(page)
    derniere = sections_dernier(page)
    joue("mutant \u00ab derniere ligne numerotee \u00bb (section a deux lignes numerotees)",
         bool(premiere) and bool(derniere)
         and premiere[0][2] != derniere[0][2]
         and premiere[0][2] == list(COMPTEUR[ordre_site[0]]))

    if len(joues) < 10:
        echecs.append("moins de 10 verifications jouees (%d) — l'auto-test s'est vide"
                      % len(joues))
    for e in echecs:
        print("  ECHEC :", e)
    print("  auto-test : %d verification(s) jouee(s), %d echec(s)" % (len(joues), len(echecs)))
    return 0 if not echecs else 2


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    args = list(argv[1:])
    if "--self-test" in args:
        args.remove("--self-test")
        print("=== Auto-test hors ligne (mutants, aucune requete, aucun artefact) ===")
        return _self_test()
    langs = list(LANGS)
    if "--langs" in args:
        i = args.index("--langs")
        if i + 1 >= len(args):
            print("ERREUR: --langs exige une liste (ex. --langs fr,en)")
            return 2
        langs = [x.strip() for x in args.pop(i + 1).split(",") if x.strip()]
        args.pop(i)
        inconnues = [x for x in langs if x not in LANGS]
        if inconnues:
            print("ERREUR: langues inconnues %s (connues : %s)" % (inconnues, ", ".join(LANGS)))
            return 2
    base = BASE
    if "--base" in args:
        i = args.index("--base")
        if i + 1 >= len(args):
            print("ERREUR: --base exige une URL (ex. https://dnn.argumentum.myia.io/R%C3%A8gles)")
            return 2
        base = args.pop(i + 1)
        args.pop(i)
    csv_path = args[0] if args else os.path.join("Cards", "Rules", "Argumentum Rules - Cards.csv")
    records = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    rows = {r["pk"].strip(): r.get("Text") or "" for r in records}
    if len(rows) != 15:
        print(f"ERREUR: 15 cartes attendues, {len(rows)} lues dans {csv_path}")
        return 2

    # ── Compteurs joueurs : MESURÉS des deux côtés, verdict CALCULÉ ──
    landing = fetch(base)
    if landing is None:
        return 2
    landing_txt = re.sub(r"\s+", " ", text_of(landing))
    print("=== Compteurs joueurs par variante — site (landing) vs carte (ligne « Règles du jeu ») ===")
    structural_fail = False
    for vk, label in SITE_VARIANT_LABELS:
        s = counter_site(label, landing_txt)
        card_pk = next(c for slug, (v, pks, c) in VARIANTS.items() if v == vk)
        c = counter_card(rows.get(card_pk, ""))
        if s is None or c is None:
            fmt = lambda t: "?" if t is None else f"{t[0]}-{t[1]}"
            print(f"  {vk:8s} site={fmt(s)} carte({card_pk})={fmt(c)}  [STRUCTURE: compteur introuvable]")
            structural_fail = True
            continue
        # nom local distinct : « verdict » est la FONCTION de la matrice 8 langues
        # (un homonyme local la masquerait — TypeError « 'str' object is not callable »)
        verdict_fr = "identique" if s == c else "ECART"
        expected = EXPECTED_CARD_COUNTERS.get(vk)
        if expected is not None:
            if c != expected:
                print(f"  {vk:8s} site={s[0]}-{s[1]}  carte({card_pk})={c[0]}-{c[1]}  "
                      f"[STRUCTURE: compteur carte != {expected[0]}-{expected[1]} attendu "
                      f"(décision owner #1502)]")
                structural_fail = True
                continue
            if s != c:
                verdict_fr = "ECART attendu (site à re-synchroniser)"
        print(f"  {vk:8s} site={s[0]}-{s[1]}  carte({card_pk})={c[0]}-{c[1]}  -> {verdict_fr}")

    # ── Compteurs joueurs : 8 langues × 5 variantes (grain P23-63, #1502) ──
    print("\n=== Compteurs joueurs — %d langue(s) × %d variante(s) (appariement par TITRE) ==="
          % (len(langs), len(ORDRE_CARTES)))
    toutes, problemes, controles = matrice_langues(base, records, langs)
    for x in toutes:
        site = x["site"]
        nums_site = "-".join(str(v) for v in site[2]) if site else "-"
        nums_carte = "-".join(str(v) for v in x["nums_carte"]) if x["nums_carte"] else "-"
        if x["mot_site"] and x["mot_carte"]:
            mots = "site+carte"
        elif x["mot_site"]:
            mots = "site"
        elif x["mot_carte"]:
            mots = "carte"
        else:
            mots = "aucun"
        print("  %-3s %-8s site %-6s cartes %-6s (%-9s) mot %-11s %s"
              % (x["langue"], x["variante"], nums_site, nums_carte, x["pk_carte"],
                 mots, verdict(x)))
    n_conc = sum(1 for x in toutes if verdict(x) == "CONCORDANT")
    print("  %d ligne(s) — %d langue(s) × %d variante(s) : %d concordante(s), %d autre(s)"
          % (len(toutes), len(langs), len(ORDRE_CARTES), n_conc, len(toutes) - n_conc))
    print("  controle « par rang » (ce qu'un appariement par position verrait) :")
    for lang, faux, ordre_site, n_sections in controles:
        print("    %-3s %d section(s) a nombre, %d faux ecart(s) — ordre du site : %s"
              % (lang, n_sections, faux, " > ".join(ordre_site)))
    print("    ordre des cartes : %s" % " > ".join(ORDRE_CARTES))
    for p in problemes:
        print("  PROBLEME STRUCTUREL :", p)
        structural_fail = True
    for x in toutes:
        v = verdict(x)
        if v in ("NON APPARIE", "COMPTEUR CARTE ABSENT"):
            print("  PROBLEME STRUCTUREL : %s %s — %s" % (x["langue"], x["variante"], v))
            structural_fail = True

    # ── Historique git -S : EXÉCUTÉ ──
    print("\n=== Historique git -S (exécuté, ref origin/master, chemin Cards/Rules/) ===")
    n3 = git_s_count("3 ou 4 joueurs")
    n5 = git_s_count("5 joueurs et plus")
    if n3 is None or n5 is None:
        print("  ERREUR: git indisponible")
        structural_fail = True
    else:
        print(f"  \"3 ou 4 joueurs\"  : {git_s_verdict(n3, count_occurrences('3 ou 4 joueurs', rows))}")
        print(f"  \"5 joueurs et plus\": {git_s_verdict(n5, count_occurrences('5 joueurs et plus', rows))}")

    # ── Matrice de similarité ──
    print("\n=== Matrice site↔cartes (appariement intra-variante, similarité SequenceMatcher sur texte normalisé) ===")
    paired = 0
    for slug, (vk, pks, _) in VARIANTS.items():
        raw = fetch(f"{base}/details/{slug}/mid/602")
        if raw is None:
            return 2
        secs = site_sections(raw)
        print(f"--- {vk} ({len(secs)} sections site) ---")
        card_pool = {}
        for pk in pks:
            card_pool.update(card_sections(rows[pk]))
        for name, text in secs:
            k = nkey(name)
            cands = [(ck, cv) for ck, cv in card_pool.items() if nkey(ck) == k]
            if not cands:
                print(f"  {name[:34]:36s} <-> (aucune carte)")
                continue
            paired += 1
            ns, nc = norm(text), norm(cands[0][1])
            s = sim(nc, ns)
            if len(ns) < 5 and len(nc) < 5:
                tag = "ancre"  # titre de niveau intermédiaire sans corps des deux côtés
            elif s >= 0.985:
                tag = "IDENT"
            elif s >= 0.85:
                tag = "proche"
            else:
                tag = "reecrit"
            print(f"  {name[:34]:36s} <-> {cands[0][0][:30]:32s} sim={s:5.3f}  {tag}")

    if paired < 30:
        print(f"\nERREUR: appariement structurel insuffisant ({paired} paires < 30)")
        structural_fail = True
    if structural_fail:
        return 2
    print(f"\n[{paired} paires] Instrument cohérent — les écarts ci-dessus sont des résultats.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
