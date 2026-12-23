#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 / W2-85 (#2472) -- temoin HTTP de la pose des 105 cellules de P24-112 (GET seul).

Le perimetre n'est pas recopie : il est LU. Les 15 cles sont celles dont une cellule des sept
langues (en, ru, pt, es, ar, fa, zh) a change entre le registre d'AVANT P24-112 (blob
`ffc6261d^`, commit ec655385) et le registre HEAD ; les 105 cellules sont celles qui ont
change. Si la forme lue n'est pas 15 cles / 105 cellules changees / 120 cellules non vides
examinees / 0 base `fr` changee, l'instrument REFUSE (exit 1, sans TEMOIN) : un perimetre qui
s'elargit tout seul n'est plus le temoin de ce grain.

Pour chacune des 8 langues, cinq routes servies par l'origine (curl --resolve 127.0.0.1,
comme la sonde 1105, avec un briseur de cache) : les quatre pages qui portent les 15 cles
(accueil, regles, argumentation, telechargements) et la page amis, temoin negatif.

Le marqueur d'une cellule n'est pas une fenetre de mots : c'est son texte nettoye ENTIER
(balises retirees, entites decodees, blancs reduits), cherche tel quel dans le texte nettoye
de la page. Un texte entier ne se retrouve pas par accident de vocabulaire commun, et il ne
depend ni de l'arbre de travail ni d'un etat de la base : les deux registres sont des blobs
git. Un marqueur qui ne discriminerait pas les deux mondes (un texte contenu dans l'autre,
ou dans celui d'une autre cle de la meme langue) est refuse.

Ce qui est attendu, par langue des sept :

  AVANT   les 14 textes d'avant sont servis entiers, aucun texte nouveau ;
  APRES   aucun texte ancien, les textes nouveaux servis entiers (14 cles rendues ; la
          jumelle non rendue y compte par le texte identique de sa soeur) ;
  autre   INCONCLU : etat mixte, page qui ne repond pas 200, culture <html lang> inattendue,
          cle du perimetre servie sur la page amis, cle qu'on croyait rendue et absente.
          Rien n'est etabli : le lanceur ne pose pas.

Une seule epingle structurelle, mesuree le 2026-12-22 sur les pages servies : `22735AB5|Text`
n'est rendu par aucune page des huit langues ; sa jumelle `39622E28|Text` (meme texte actuel
dans les 8 langues) est celle que l'accueil sert. Les 14 autres cles sont visibles.

Le `fr` n'a pas change (0 base fr changee) : c'est un CONTROLE DE STABILITE, pas un verdict --
avant comme apres la pose, les textes fr doivent etre la.

`--selftest` fabrique les pages a partir des textes d'avant, puis des textes actuels, et
exige AVANT puis APRES ; chaque ecart est eprouve par un mutant. Aucune base, aucun reseau.

usage : 2472-w285-http.py <racine depot> <sortie json> [--selftest]
"""
import argparse
import csv
import hashlib
import html
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.parse

REG_REL = "docs/dnn-localization/eav-content.csv"
AVANT = "ffc6261d^"            # master d'avant la fusion de P24-112 (#2639) ; == ec655385 sur le registre
GRAIN = "P24-112"
ATTENDU = {"cles": 15, "cellules": 105, "examinees": 120}
LANGS = [
    ("fr", "", "fr-FR"),
    ("en", "en", "en-US"),
    ("ru", "ru", "ru-RU"),
    ("pt", "pt", "pt-BR"),
    ("es", "es", "es-ES"),
    ("ar", "ar", "ar-SA"),
    ("fa", "fa", "fa-IR"),
    ("zh", "zh", "zh-CN"),
]
L7 = [lang for lang, _, _ in LANGS if lang != "fr"]
# Les quatre pages qui portent les 15 cles, puis la page amis : temoin negatif (ses deux cles
# n'ont pas ete traduites par P24-112 ; rien du perimetre ne doit y etre servi).
PAGES = [
    ("accueil", ""),
    ("regles", "/R\u00e8gles"),
    ("argumentation", "/Argumentation"),
    ("telechargements", "/T\u00e9l\u00e9chargements"),
]
NEGATIF = ("amis", "/Amis")
ROUTES = PAGES + [NEGATIF]
PERIMETRE = [nom for nom, _ in PAGES]
JUMELLE_NON_RENDUE = "22735AB5-C812-4F51-8EC6-D6D361F26562"
SOEUR = "39622E28-FD7B-4262-8FC8-0AD395C5B203"
VISIBLES = ATTENDU["cles"] - 1   # 14 : les 15 cles moins la jumelle qu'aucune page ne rend
BASE = "https://www.argumentum.games"
HOST = "www.argumentum.games"
RESOLVE = "127.0.0.1"
UA = "argumentum-w285-temoin-readonly/1.0"


# ------------------------------------------------------------------ registre et perimetre (lu)

def blob(racine, ref):
    p = subprocess.run(["git", "-C", str(racine), "show", f"{ref}:{REG_REL}"], capture_output=True)
    if p.returncode != 0:
        raise SystemExit(f"git show {ref} a echoue (exit {p.returncode})")
    return p.stdout


def cellules(raw):
    """dict (GUID, champ, langue) -> valeur NON VIDE."""
    out = {}
    with io.StringIO(raw.decode("utf-8-sig"), newline="") as f:
        for r in csv.DictReader(f):
            g = r["entity_guid"].upper()
            for lang, _, _ in LANGS:
                if r.get(lang):
                    out[(g, r["field"], lang)] = r[lang]
    return out


def perimetre(avant, actuel):
    """Les 15 cles et les 105 cellules changees par le grain, LUES sur les deux registres.
    Toute autre forme est un REFUS : l'instrument ne s'elargit pas tout seul."""
    changees = {k for k in set(avant) | set(actuel)
                if k[2] in L7 and avant.get(k) != actuel.get(k)}
    cles = sorted({(k[0], k[1]) for k in changees})
    examinees = sorted(k for k in actuel if (k[0], k[1]) in set(cles))
    fr_changees = sorted(k for k in examinees if k[2] == "fr" and avant.get(k) != actuel.get(k))
    if fr_changees:
        raise SystemExit(f"REFUS: {len(fr_changees)} base(s) fr changee(s) par {GRAIN} -- le fr n'est plus "
                         "un controle de stabilite")
    if (len(cles), len(changees), len(examinees)) != (ATTENDU["cles"], ATTENDU["cellules"], ATTENDU["examinees"]):
        raise SystemExit("REFUS: perimetre lu %d cle(s) / %d cellule(s) changee(s) / %d examinee(s), attendu "
                         "%d / %d / %d -- le registre a bouge ailleurs que dans ce grain" % (
                             len(cles), len(changees), len(examinees),
                             ATTENDU["cles"], ATTENDU["cellules"], ATTENDU["examinees"]))
    if len({g[:8] for g, _ in cles}) != len(cles):
        raise SystemExit("REFUS: deux cles du perimetre partagent leurs 8 premiers caracteres -- les sorties "
                         "nomment les cles par ce prefixe")
    return cles, sorted(changees), examinees


def clean(fragment):
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def page_culture(page_html):
    tag = re.search(r"<html[^>]*>", page_html, flags=re.I)
    if not tag:
        return None
    m = re.search(r"\blang=([\"'])([^\"']*)\1", tag.group(0), flags=re.I)
    return m.group(2) if m else None


def marqueurs(avant, actuel, cles):
    """(GUID, champ, langue) -> {"avant": texte nettoye entier, "actuel": idem}.

    REFUS si un marqueur d'une des sept langues est vide, ou s'il ne discrimine pas les deux
    mondes : un texte contenu dans l'autre de la meme cellule, ou le nouveau d'une cle contenu
    dans l'ancien d'une autre cle de la meme langue (et l'inverse). Le fr est ecart du test :
    avant et actuel y sont le meme texte, c'est un controle.
    """
    m = {}
    for g, f in cles:
        for lang, _, _ in LANGS:
            a = clean(avant.get((g, f, lang), "") or "")
            n = clean(actuel.get((g, f, lang), "") or "")
            if lang in L7 and not (a and n):
                raise SystemExit(f"REFUS: cellule vide au registre pour {g[:8]} {f} [{lang}] : "
                                 "un marqueur vide serait present partout")
            m[(g, f, lang)] = {"avant": a, "actuel": n}
    for lang in L7:
        for g, f in cles:
            a, n = m[(g, f, lang)]["avant"], m[(g, f, lang)]["actuel"]
            if a in n or n in a:
                raise SystemExit(f"REFUS: {g[:8]} {f} [{lang}] : l'ancien texte est contenu dans le nouveau "
                                 "(ou l'inverse) -- le marqueur ne discrimine pas les deux mondes")
            for g2, f2 in cles:
                a2, n2 = m[(g2, f2, lang)]["avant"], m[(g2, f2, lang)]["actuel"]
                if (g2, f2) != (g, f) and (n in a2 or a in n2):
                    raise SystemExit(f"REFUS: {g[:8]} {f} [{lang}] : un texte est contenu dans celui d'une autre "
                                     f"cle ({g2[:8]} {f2}) -- le marqueur ne discrimine pas les deux mondes")
    return m


def prefixe(s, t):
    """Diagnostic seulement : longueur du plus long prefixe de `s` present dans `t`."""
    lo, hi = 0, len(s)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if s[:mid] in t:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ------------------------------------------------------------------ jugement

def juger_langue(lang, pages, cles, m, culture_attendue):
    """Verdict d'une langue. pages : {nom de route : {"statut", "html", "octets", "sha"}}."""
    r = {"culture_attendue": culture_attendue, "pages": {}, "cles": {}, "motifs": []}
    textes = {}
    for nom, _ in ROUTES:
        p = pages.get(nom) or {}
        statut, corps = int(p.get("statut") or 0), p.get("html") or ""
        culture = page_culture(corps)
        r["pages"][nom] = {"statut": statut, "octets": p.get("octets", 0), "sha": p.get("sha", ""),
                           "culture": culture}
        if statut != 200:
            r["motifs"].append(f"{nom}: statut {statut}")
        if culture != culture_attendue:
            r["motifs"].append(f"{nom}: culture {culture!r}, attendue {culture_attendue!r}")
        textes[nom] = clean(corps)
    partout = " | ".join(textes[nom] for nom in PERIMETRE)
    vus_avant, vus_actuel, vus_amis = [], [], []
    for g, f in cles:
        a, n = m[(g, f, lang)]["avant"], m[(g, f, lang)]["actuel"]
        pa = [nom for nom in PERIMETRE if a in textes[nom]]
        pn = [nom for nom in PERIMETRE if n in textes[nom]]
        if a in textes[NEGATIF[0]] or n in textes[NEGATIF[0]]:
            vus_amis.append(g[:8])
        if pa:
            vus_avant.append(g[:8])
        if pn:
            vus_actuel.append(g[:8])
        r["cles"][g[:8]] = {"avant_sur": pa, "actuel_sur": pn, "len_avant": len(a), "len_actuel": len(n),
                        "prefixe_avant": prefixe(a, partout), "prefixe_actuel": prefixe(n, partout)}
    r["anciens"], r["nouveaux"] = len(vus_avant), len(vus_actuel)
    r["non_visibles"] = sorted(g[:8] for g, _ in cles if g[:8] not in vus_avant)
    attendu_depuis_soeur = []
    if JUMELLE_NON_RENDUE[:8] not in vus_avant and SOEUR[:8] in vus_avant:
        attendu_depuis_soeur.append(JUMELLE_NON_RENDUE[:8])
    if JUMELLE_NON_RENDUE[:8] not in vus_actuel and SOEUR[:8] in vus_actuel:
        attendu_depuis_soeur.append(JUMELLE_NON_RENDUE[:8])
    r["vues_via_soeur"] = sorted(set(attendu_depuis_soeur))
    # Comptes de cles SERVIES. Le fr : avant == actuel, donc les deux comptes valent le nombre de
    # textes fr servis, et la jumelle y compte par sa soeur (texte identique). Les sept langues :
    # la jumelle est ecartee du compte effectif (14 textes rendus), le detail garde sa trace.
    if lang == "fr":
        r["anciens_effectifs"], r["nouveaux_effectifs"] = r["anciens"], r["nouveaux"]
        r["verdict"] = "CONTROLE_OK" if not r["motifs"] and r["anciens"] == ATTENDU["cles"] else "INCONCLU"
        if r["verdict"] == "INCONCLU" and not r["motifs"]:
            r["motifs"].append(f"controle fr : {r['anciens']} texte(s) servi(s), attendu {ATTENDU['cles']}")
        return r
    anciens_effectifs = len([x for x in vus_avant if x != JUMELLE_NON_RENDUE[:8]])
    nouveaux_effectifs = len([x for x in vus_actuel if x != JUMELLE_NON_RENDUE[:8]])
    r["anciens_effectifs"], r["nouveaux_effectifs"] = anciens_effectifs, nouveaux_effectifs
    if r["motifs"]:
        r["verdict"] = "INCONCLU"
    elif nouveaux_effectifs == 0 and anciens_effectifs == VISIBLES and r["non_visibles"] == [JUMELLE_NON_RENDUE[:8]]:
        r["verdict"] = "AVANT"
    elif anciens_effectifs == 0 and nouveaux_effectifs == VISIBLES:
        r["verdict"] = "APRES"
    else:
        r["verdict"] = "INCONCLU"
        r["motifs"].append(f"comptes anciens={anciens_effectifs} nouveaux={nouveaux_effectifs} (AVANT : {VISIBLES}/0 ; "
                           f"APRES : 0/{VISIBLES}) ; non visibles : {r['non_visibles']}")
    return r


def verdict_global(res):
    """Le temoin : les sept langues du meme avis, le fr stable. Toute autre chose : INCONCLU."""
    v = {lang: res["langues"][lang]["verdict"] for lang, _, _ in LANGS}
    if v["fr"] != "CONTROLE_OK":
        return "INCONCLU -- le controle fr n'est pas stable : " + "; ".join(res["langues"]["fr"]["motifs"][:3])
    if all(v[lang] == "AVANT" for lang in L7):
        return (f"AVANT (les 7 langues servent {VISIBLES} textes d'avant {GRAIN} entiers et aucun texte nouveau ; "
                f"fr stable ; la jumelle {JUMELLE_NON_RENDUE[:8]} n'est rendue nulle part)")
    if all(v[lang] == "APRES" for lang in L7):
        return f"APRES (les 7 langues servent les textes de {GRAIN} entiers et aucun texte ancien ; fr stable)"
    return "INCONCLU -- instrument a corriger ou etat mixte : " + json.dumps(v, ensure_ascii=False)


# ------------------------------------------------------------------ reseau

def curl(url, max_time=120):
    """GET seul. Le statut vient de curl (%{http_code}) ; 0 = aucune reponse dans la borne."""
    cmd = ["curl", "-sL", "--max-time", str(max_time), "-A", UA, "-w", "\n%{http_code}",
           "--resolve", f"{HOST}:443:{RESOLVE}", url]
    p = subprocess.run(cmd, capture_output=True)
    parts = p.stdout.rsplit(b"\n", 1)
    if len(parts) != 2:
        return {"status": 0, "html": "", "octets": 0, "sha": ""}
    try:
        status = int(parts[1].strip())
    except ValueError:
        status = 0
    return {"status": status, "html": parts[0].decode("utf-8", "replace"), "octets": len(parts[0]),
            "sha": hashlib.sha256(parts[0]).hexdigest()[:16]}


def ecrire(chemin, texte):
    """En deux temps : un echec apres l'ouverture ne laisse pas un fichier vide."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name(chemin.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(texte.encode("utf-8"))
    os.replace(tmp, chemin)


# ------------------------------------------------------------------ auto-test (pages fabriquees, hors ligne)

def selftest(racine):
    ok, total = 0, 0

    def attendu(nom, cond):
        nonlocal ok, total
        total += 1
        ok += int(bool(cond))
        print(("  OK    " if cond else "  ECHEC ") + nom)

    def refuse(nom, fonction, extrait="REFUS"):
        try:
            fonction()
        except SystemExit as e:
            attendu(nom, extrait in str(e))
            if extrait not in str(e):
                print(f"        message recu : {e}")
            return str(e)
        attendu(nom, False)
        print("        (aucune exception levee : la fonction n'a rien refuse)")
        return ""

    def avec(d, k, v):
        x = dict(d)
        x[k] = v
        return x

    av, ac = cellules(blob(racine, AVANT)), cellules(blob(racine, "HEAD"))
    cles, changees, examinees = perimetre(av, ac)
    m = marqueurs(av, ac, cles)
    attendu("perimetre lu : 15 cles, 105 cellules changees, 120 examinees ; la jumelle et sa soeur y sont",
            len(cles) == 15 and len(changees) == 105 and len(examinees) == 120
            and (JUMELLE_NON_RENDUE, "Text") in cles and (SOEUR, "Text") in cles)
    attendu("aucun marqueur des sept langues ne fait moins de 20 caracteres nettoyes",
            min(len(m[(g, f, l)][x]) for g, f in cles for l in L7 for x in ("avant", "actuel")) >= 20)
    attendu("fr : avant == actuel, nettoye, sur les 15 cles (c'est un controle, pas un verdict)",
            all(m[(g, f, "fr")]["avant"] == m[(g, f, "fr")]["actuel"] for g, f in cles))
    attendu("la jumelle non rendue et sa soeur : memes textes actuels, textes d'avant differents, dans les 7 langues",
            all(m[(JUMELLE_NON_RENDUE, "Text", l)]["actuel"] == m[(SOEUR, "Text", l)]["actuel"]
                and m[(JUMELLE_NON_RENDUE, "Text", l)]["avant"] != m[(SOEUR, "Text", l)]["avant"] for l in L7))

    def lieu_banc(g, f):
        """Place de BANC seulement : l'instrument n'en retient rien, il cherche sur les quatre pages."""
        if f == "Description":
            return "telechargements"
        return "argumentation" if g.startswith("8A8636A4") else "regles" if g.startswith("2538A3F0") else "accueil"

    cle_accueil = next((g, f) for g, f in cles if f == "Text"
                       and g not in (JUMELLE_NON_RENDUE, SOEUR) and not g.startswith(("8A8636A4", "2538A3F0")))

    # Comme le site mesure : la jumelle 22735AB5 n'est pas rendue, sauf si le banc la demande.
    def fabriquer(cells, jumelle=False, tronquer=None, culture=None, muette=None, sur_amis=None, retirer=None):
        pages = {}
        for lang, _, culture_attendue in LANGS:
            pages[lang] = {}
            corps = {nom: [] for nom, _ in ROUTES}
            for g, f in cles:
                if g == JUMELLE_NON_RENDUE and not jumelle:
                    continue
                v = cells[(g, f, lang)]
                if (lang, g) == tronquer:
                    v = v[:len(v) // 2]
                if sur_amis == (lang, g):
                    corps["amis"].append(f"<div class='cellule'>{v}</div>")
                    continue
                if retirer != (lang, g):
                    corps[lieu_banc(g, f)].append(f"<div class='cellule'>{v}</div>")
            for nom, _ in ROUTES:
                vide = muette == (lang, nom)
                brut = b"" if vide else (
                    f"<html lang='{culture or culture_attendue}'><body>{''.join(corps[nom])}</body></html>"
                ).encode("utf-8")
                pages[lang][nom] = {"statut": 0 if vide else 200, "html": "" if vide else brut.decode("utf-8"),
                                    "octets": len(brut), "sha": hashlib.sha256(brut).hexdigest()[:16]}
        return pages

    def juger(pages):
        return {"langues": {lang: juger_langue(lang, pages[lang], cles, m, culture)
                            for lang, _, culture in LANGS}}

    for monde, cells in (("AVANT", av), ("APRES", ac)):
        res = juger(fabriquer(cells))
        attendu(f"pages fabriquees a partir du registre {'d\'avant' if monde == 'AVANT' else 'actuel'} : TEMOIN {monde}",
                verdict_global(res).startswith(monde))
        attendu(f"  {monde} : les 7 langues donnent {monde}", all(res["langues"][lang]["verdict"] == monde for lang in L7))
        comptes = [(res["langues"][lang]["anciens"], res["langues"][lang]["nouveaux"]) for lang in L7]
        attendu(f"  {monde} : anciens/nouveaux par langue = {comptes[0]} dans les 7 langues",
                len(set(comptes)) == 1 and comptes[0] == ((VISIBLES, 0) if monde == "AVANT" else (0, ATTENDU["cles"])))
        attendu(f"  {monde} : controle fr stable, {res['langues']['fr']['anciens']} textes servis (la jumelle y compte par sa soeur)",
            res["langues"]["fr"]["verdict"] == "CONTROLE_OK" and res["langues"]["fr"]["anciens"] == ATTENDU["cles"]
            and res["langues"]["fr"]["anciens_effectifs"] == ATTENDU["cles"])

    res = juger(fabriquer(av, jumelle=True))
    attendu("AVANT, mais la jumelle 22735AB5 sert son texte d'avant : INCONCLU (l'instrument ne s'elargit pas tout seul)",
            res["langues"]["en"]["verdict"] == "INCONCLU" and res["langues"]["en"]["anciens"] == ATTENDU["cles"]
            and verdict_global(res).startswith("INCONCLU"))
    res = juger(fabriquer(av, retirer=("en", cle_accueil[0])))
    attendu("un texte d'avant absent de sa page : INCONCLU en cette langue, les six autres restent AVANT",
            res["langues"]["en"]["verdict"] == "INCONCLU" and res["langues"]["en"]["anciens"] == VISIBLES - 1
            and all(res["langues"][lang]["verdict"] == "AVANT" for lang in L7 if lang != "en"))
    # La pose n'a pas atteint cette cellule : la page sert encore le texte d'avant.
    partielle = dict(ac)
    k_fa = (cle_accueil[0], cle_accueil[1], "fa")
    partielle[k_fa] = av[k_fa]
    res = juger(fabriquer(partielle))
    fa = res["langues"]["fa"]
    attendu("APRES, mais une cellule n'a pas ete ecrite (encore le texte d'avant) : INCONCLU fa, jamais APRES",
            fa["verdict"] == "INCONCLU" and fa["anciens"] == 1 and fa["nouveaux_effectifs"] == VISIBLES - 1
            and all(res["langues"][lang]["verdict"] == "APRES" for lang in L7 if lang != "fa")
            and verdict_global(res).startswith("INCONCLU"))
    res = juger(fabriquer(ac, retirer=("fa", cle_accueil[0])))
    attendu("APRES, mais une cellule n'est rendue nulle part (page qui ne la sert plus) : INCONCLU fa",
            res["langues"]["fa"]["verdict"] == "INCONCLU" and res["langues"]["fa"]["anciens"] == 0
            and res["langues"]["fa"]["nouveaux_effectifs"] == VISIBLES - 1 and verdict_global(res).startswith("INCONCLU"))
    res = juger(fabriquer(av, tronquer=("ru", cle_accueil[0])))
    attendu("un texte d'avant servi tronque : INCONCLU ru (un texte entier, pas des bribes)",
            res["langues"]["ru"]["verdict"] == "INCONCLU"
            and res["langues"]["ru"]["cles"][cle_accueil[0][:8]]["prefixe_avant"] < len(
                m[(cle_accueil[0], cle_accueil[1], "ru")]["avant"]))
    res = juger(fabriquer(av, culture="fr-FR"))
    attendu("culture fausse sur les pages : INCONCLU dans les sept langues, le texte juste ne suffit pas",
            verdict_global(res).startswith("INCONCLU") and all(res["langues"][lang]["verdict"] == "INCONCLU" for lang in L7))
    res = juger(fabriquer(av, muette=("pt", "telechargements")))
    attendu("une page sans reponse (statut 0) : INCONCLU pt", res["langues"]["pt"]["verdict"] == "INCONCLU")
    pages = fabriquer(ac)
    for lang, _, _ in LANGS:
        pages[lang]["accueil"]["statut"] = 500
    res = juger(pages)
    attendu("statut 500 sur un corps qui porte le texte : INCONCLU dans les huit langues",
            verdict_global(res).startswith("INCONCLU")
            and all(res["langues"][lang]["verdict"] == "INCONCLU" for lang, _, _ in LANGS))
    res = juger(fabriquer(av, sur_amis=("es", cle_accueil[0])))
    attendu("une cle du perimetre servie sur la page amis : INCONCLU es", res["langues"]["es"]["verdict"] == "INCONCLU")
    # Etat mixte : la moitie des cellules d'une langue ecrites, l'autre non.
    mixte = dict(ac)
    for k in sorted(k for k in changees if k[2] == "ar")[::2]:
        mixte[k] = av[k]
    res = juger(fabriquer(mixte))
    attendu("etat mixte (une cellule d'ar sur deux ecrite) : INCONCLU ar, jamais AVANT ni APRES",
            res["langues"]["ar"]["verdict"] == "INCONCLU" and res["langues"]["ar"]["anciens"] > 0
            and res["langues"]["ar"]["nouveaux"] > 0)

    g0, f0 = cles[0]
    refuse("une base fr changee par le grain : REFUS",
           lambda: perimetre(av, avec(ac, (g0, f0, "fr"), ac[(g0, f0, "fr")] + " change")))
    refuse("deux registres identiques : REFUS, jamais un verdict sur un perimetre vide", lambda: perimetre(av, av))
    refuse("une cle de plus au perimetre : REFUS",
           lambda: perimetre(av, avec(ac, ("G0000016-0000-0000-0000-000000000000", "Text", "en"), "ajout")))
    k0 = (cle_accueil[0], cle_accueil[1], "en")
    bout_avant = clean(av[k0])
    attendu("  (le mutant suivant n'est pas deja refuse par le perimetre : ancien + suffixe differe de l'actuel)",
            bout_avant + " et encore" != clean(ac[k0]))
    refuse("un nouveau texte qui contient l'ancien : REFUS, le marqueur ne discrimine pas",
           lambda: marqueurs(av, avec(ac, k0, av[k0] + " et encore"), cles), "l'ancien texte est contenu")
    bout = clean(av[(SOEUR, "Text", "en")])[:60]
    attendu("  (le mutant suivant est bien etranger a la cellule visee : le bout de la soeur n'est pas dans "
            "l'ancien texte de la cle visee)", bout not in m[k0]["avant"])
    refuse("un nouveau texte contenu dans l'ancien d'une autre cle : REFUS",
           lambda: marqueurs(av, avec(ac, k0, bout), cles), "une autre")

    print(f"SELFTEST: {ok}/{total} OK")
    return 0 if ok == total else 1


# ------------------------------------------------------------------ course

def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description="W2-85 (#2472) : temoin HTTP des pages servies. GET seul, rien d'ecrit.")
    ap.add_argument("racine", help="racine du depot ; les deux registres y sont lus par git show")
    ap.add_argument("sortie", help="fichier JSON de sortie")
    ap.add_argument("--selftest", action="store_true", help="banc hors ligne : pages fabriquees a partir des registres")
    a = ap.parse_args(argv)
    racine = pathlib.Path(a.racine)
    if a.selftest:
        return selftest(racine)

    av, ac = cellules(blob(racine, AVANT)), cellules(blob(racine, "HEAD"))
    cles, changees, examinees = perimetre(av, ac)
    m = marqueurs(av, ac, cles)
    t0 = time.monotonic()
    stamp = int(time.time())
    res = {"horloge_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "grain": GRAIN,
           "avant": AVANT, "cles": len(cles), "cellules_changees": len(changees),
           "cellules_examinees": len(examinees), "cle_non_rendue": JUMELLE_NON_RENDUE,
           "routes": [chemin for _, chemin in ROUTES], "langues": {}}
    for lang, prefixe_lang, culture in LANGS:
        pref = "" if not prefixe_lang else "/" + prefixe_lang
        pages = {}
        for nom, chemin in ROUTES:
            url = f"{BASE}{pref}{urllib.parse.quote(chemin)}?w285={stamp}"
            r = curl(url)
            pages[nom] = {"statut": r["status"], "html": r["html"], "octets": r["octets"], "sha": r["sha"]}
        res["langues"][lang] = juger_langue(lang, pages, cles, m, culture)
    res["temoin"] = verdict_global(res)
    res["duree_s"] = round(time.monotonic() - t0, 1)
    out = pathlib.Path(a.sortie)
    ecrire(out, json.dumps(res, ensure_ascii=False, indent=1))

    for lang, _, _ in LANGS:
        r = res["langues"][lang]
        print(f"HTTP|{lang}|verdict={r['verdict']}|anciens={r['anciens']}|nouveaux={r['nouveaux']}"
              f"|statuts={' '.join(nom + '=' + str(r['pages'][nom]['statut']) for nom, _ in ROUTES)}")
        for nom, _ in ROUTES:
            p = r["pages"][nom]
            print(f"HTTP|{lang}|{nom}|statut={p['statut']}|culture={p['culture']}/{r['culture_attendue']}"
                  f"|octets={p['octets']}|sha={p['sha']}")
        for g8, c in r["cles"].items():
            print(f"HTTP|{lang}|{g8}|avant_sur={','.join(c['avant_sur']) or '-'}|actuel_sur={','.join(c['actuel_sur']) or '-'}"
                  f"|prefixe_avant={c['prefixe_avant']}/{c['len_avant']}|prefixe_actuel={c['prefixe_actuel']}/{c['len_actuel']}")
        if r["motifs"]:
            print(f"HTTP|{lang}|motifs={' ; '.join(r['motifs'])}")
    statuts = sum(1 for lang, _, _ in LANGS for nom, _ in ROUTES if res["langues"][lang]["pages"][nom]["statut"] == 200)
    print(f"HTTP|resume|cles={len(cles)}|cellules={len(changees)}|visibles={VISIBLES}|statuts_200={statuts}/"
          f"{len(LANGS) * len(ROUTES)}|duree_s={res['duree_s']}")
    print("TEMOIN : " + res["temoin"])
    print(f"JSON : {out} ({out.stat().st_size} octets)")
    return 0 if res["temoin"].startswith(("AVANT", "APRES")) else 1


if __name__ == "__main__":
    sys.exit(main())
