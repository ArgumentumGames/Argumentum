#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 / W2-55 (#2471) -- temoin HTTP de la publication de l'article 6 (lecture seule, GET seul).

Pour chacune des 8 langues : la page de detail de l'article 6, servie par l'origine
(curl --resolve 127.0.0.1, comme la sonde 1105), avec un briseur de cache. Dans le bloc
article (du marqueur `app-news5-detail` a la fin du module) on compte deux marqueurs qui
discriminent les deux mondes :

  ANCIEN  present dans le texte d'AVANT P24-100 (blob `c18dd522^`), absent du texte actuel ;
  NOUVEAU present dans le texte ACTUEL (blob `c18dd522`), absent du texte d'avant.

Meme comptage, pour le teaser, sur les pages de liste (pages 1 et 2). Les marqueurs sont
des fenetres de texte choisies HORS LIGNE dans un seul noeud de texte du registre : ils
ne dependent ni de l'arbre de travail ni d'un etat de la base. Un marqueur se cherche
exactement comme il a ete choisi : 8 mots entoures d'espaces, ou 24 caracteres tels quels.

Un temoin ne vaut que ce qu'il voit : `--selftest` fabrique une page de detail et une
page de liste a partir du texte d'avant, puis a partir du texte actuel, et exige AVANT
puis APRES ; une page sans bloc article doit rendre AUCUN_BLOC ; un marqueur qui ne
discrimine pas est refuse (exit 1).

usage: 2471-w255-http.py <racine depot> <sortie json> [--selftest] [--marqueurs <json>]
"""
import collections
import csv
import hashlib
import html
import io
import json
import pathlib
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
ARGS = sys.argv[3:]
SELFTEST = "--selftest" in ARGS
MARQUEURS_IN = pathlib.Path(ARGS[ARGS.index("--marqueurs") + 1]) if "--marqueurs" in ARGS else None
BASE = "https://www.argumentum.games"
HOST = "www.argumentum.games"
RESOLVE = "127.0.0.1"
REG_REL = "docs/dnn-localization/eav-content.csv"
AVANT, ECRIT = "c18dd522^", "c18dd522"
GUID6 = "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF"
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
LISTING_PAGES = 2
UA = "argumentum-w255-temoin-readonly/1.0"
N_MOTS, N_LETTRES = 8, 24
NON_EDITORIAL = ("http", "www.", "/", "](", "`")


# ------------------------------------------------------------------ texte (comme la recette 2173)

def clean(fragment):
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def noeuds(fragment):
    """Texte de chaque noeud de texte, dans l'ordre (meme nettoyage que `clean`)."""
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    out = []
    for morceau in re.split(r"(?s)<[^>]+>", text):
        c = re.sub(r"\s+", " ", html.unescape(morceau)).strip()
        if c:
            out.append(c)
    return out


def article_block(page_html):
    """Le bloc article, du marqueur `app-news5-detail` jusqu'a la fin du module (2173)."""
    start = page_html.find("app-news5-detail")
    if start < 0:
        return None
    start = page_html.rfind("<", 0, start)
    end = page_html.find("End_Module", start)
    if end < 0:
        end = page_html.find("DnnModule", start + 20)
    return page_html[start:end if end > 0 else len(page_html)]


def page_culture(page_html):
    tag = re.search(r"<html[^>]*>", page_html, flags=re.I)
    if not tag:
        return None
    m = re.search(r"\blang=([\"'])([^\"']*)\1", tag.group(0), flags=re.I)
    return m.group(2) if m else None


# ------------------------------------------------------------------ marqueurs

def choisir_marqueur(html_cible, textes_interdits, mode):
    """Premiere fenetre prise dans UN noeud de texte editorial de `html_cible`, absente de
    chacun des `textes_interdits`. Rend (marqueur, noeud) ou (None, None).

    mode `mots`    : 8 mots consecutifs d'un noeud d'au moins 8 mots ; present et absent se
                     cherchent entoures d'espaces (un mot n'est pas un bout de mot).
    mode `lettres` : 24 caracteres consecutifs d'un noeud de moins de 8 mots (chinois, legende
                     courte) ; presents et absents se cherchent tels quels.
    Un noeud qui porte un lien, un chemin ou du code est ecart : le moteur peut le reecrire.
    """
    interdits = [" " + t + " " for t in textes_interdits]
    for noeud in noeuds(html_cible):
        if any(x in noeud for x in NON_EDITORIAL):
            continue
        tokens = noeud.split(" ")
        if mode == "mots":
            if len(tokens) < N_MOTS:
                continue
            candidats = [" ".join(tokens[i:i + N_MOTS]) for i in range(0, len(tokens) - N_MOTS + 1)]
        else:
            if len(tokens) >= N_MOTS or len(noeud) < N_LETTRES:
                continue
            candidats = [noeud[i:i + N_LETTRES] for i in range(0, len(noeud) - N_LETTRES + 1)]
        for f in candidats:
            if len(re.findall(r"\w", f)) < 6:
                continue
            present = (" " + f + " ") if mode == "mots" else f
            if all(present not in t for t in interdits):
                return {"texte": f, "mode": mode}, noeud
    return None, None


def compte(texte_nettoye, marqueur):
    """Occurrences d'un marqueur dans un texte deja nettoye ; -1 si le marqueur manque."""
    if not marqueur:
        return -1
    t = " " + texte_nettoye + " "
    if marqueur["mode"] == "mots":
        return t.count(" " + marqueur["texte"] + " ")
    return t.count(marqueur["texte"])


def blob(ref):
    p = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{REG_REL}"], capture_output=True)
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


def marqueurs():
    """Par langue : marqueurs ANCIEN / NOUVEAU du contenu et du teaser, titre ; et le slug."""
    avant = cellules(blob(AVANT))
    actuel = cellules(blob(ECRIT))
    marque = {}
    for lang, _, _ in LANGS:
        def c(cells, champ):
            return cells.get((GUID6, champ, lang), "")
        texte = {(nom, champ): clean(c(v, champ))
                 for nom, v in (("avant", avant), ("actuel", actuel)) for champ in ("Content", "Teaser")}
        m = {"titre": c(actuel, "Title")}
        for champ in ("Content", "Teaser"):
            if champ == "Teaser":
                # Le teaser s'affiche sur les pages de liste, sans le contenu : ses marqueurs
                # ne doivent discriminator que les deux teasers (le titre ne change pas).
                interdits_nouveau = [texte[("avant", "Teaser")]]
                interdits_ancien = [texte[("actuel", "Teaser")]]
            else:
                # Le bloc de detail peut afficher teaser ET contenu : un marqueur de contenu
                # doit etre absent de tout ce que l'autre monde sert dans ce bloc.
                interdits_nouveau = [texte[("avant", champ)], texte[("avant", "Teaser")],
                                     texte[("actuel", "Teaser")]]
                interdits_ancien = [texte[("actuel", champ)], texte[("actuel", "Teaser")],
                                    texte[("avant", "Teaser")]]
            n = a = None
            for mode in ("mots", "lettres"):
                if n is None:
                    n, _ = choisir_marqueur(c(actuel, champ), interdits_nouveau, mode)
                if a is None:
                    a, _ = choisir_marqueur(c(avant, champ), interdits_ancien, mode)
            m[champ] = {"nouveau": n, "ancien": a,
                        "len_avant": len(texte[("avant", champ)]),
                        "len_actuel": len(texte[("actuel", champ)])}
        marque[lang] = m
    slug = actuel.get((GUID6, "UrlKey", "fr"), "").strip()
    return marque, slug


def juger(bloc_html, m):
    """(verdict, occurrences NOUVEAU, occurrences ANCIEN) d'une page de detail."""
    if bloc_html is None:
        return "AUCUN_BLOC", -1, -1
    texte = clean(bloc_html)
    n = compte(texte, m["Content"]["nouveau"])
    a = compte(texte, m["Content"]["ancien"])
    verdict = ("AVANT" if (a >= 1 and n == 0) else
               "APRES" if (n >= 1 and a == 0) else
               "MIXTE" if (a >= 1 and n >= 1) else "AUCUN")
    return verdict, n, a


# ------------------------------------------------------------------ reseau

def curl(url, max_time=120):
    """GET seul (-L). Le statut vient de curl (%{http_code}) ; 0 = aucune reponse dans la borne."""
    cmd = ["curl", "-sL", "--max-time", str(max_time), "-A", UA, "-w", "\n%{http_code}",
           "--resolve", f"{HOST}:443:{RESOLVE}", url]
    p = subprocess.run(cmd, capture_output=True)
    parts = p.stdout.rsplit(b"\n", 1)
    if len(parts) != 2:
        return {"status": 0, "len": 0, "sha": "", "body": b""}
    body, code = parts[0], parts[1].strip()
    try:
        status = int(code)
    except ValueError:
        status = 0
    return {"status": status, "len": len(body), "sha": hashlib.sha256(body).hexdigest()[:16], "body": body}


def chemins(prefixe, page_liste, slug):
    liste = "/actus" if not prefixe else f"/{prefixe}/actus"
    if page_liste > 1:
        liste += f"/page/{page_liste}"
    detail = f"/actus/details/{slug}" if not prefixe else f"/{prefixe}/Actus/details/{slug}"
    return liste, detail


# ------------------------------------------------------------------ auto-test

def selftest(marque, slug):
    ok = 0
    total = 0
    avant, actuel = cellules(blob(AVANT)), cellules(blob(ECRIT))
    for lang, _, _ in LANGS:
        m = marque[lang]
        for champ in ("Content", "Teaser"):
            for monde in ("nouveau", "ancien"):
                total += 1
                bon = bool(m[champ][monde]) and len(m[champ][monde]["texte"]) >= 20
                ok += int(bon)
                if not bon:
                    print(f"  ECHEC {lang} {champ} {monde}: aucun marqueur discriminant")
        titre = html.escape(m["titre"])
        for monde, cells in (("AVANT", avant), ("APRES", actuel)):
            corps = cells.get((GUID6, "Content", lang), "")
            page = (f"<html lang='x'><body><div class='app-news5 app-news5-detail'>"
                    f"<h2>{titre}</h2>{corps}</div><!-- End_Module[588] --></body></html>")
            v, n, a = juger(page, m)
            total += 1
            ok += int(v == monde)
            if v != monde:
                print(f"  ECHEC {lang}: detail fabrique a partir du texte {'avant' if monde == 'AVANT' else 'actuel'}"
                      f" -> {v} (nouveau={n}, ancien={a})")
            page_liste = (f"<html><body><div class='app-news5 app-news5-liste'><h3>{titre}</h3>"
                          f"<p>{cells.get((GUID6, 'Teaser', lang), '')}</p></div></body></html>")
            t = clean(page_liste)
            n = compte(t, m["Teaser"]["nouveau"])
            a = compte(t, m["Teaser"]["ancien"])
            v = "AVANT" if (a >= 1 and n == 0) else "APRES" if (n >= 1 and a == 0) else "INCONCLU"
            total += 1
            ok += int(v == monde)
            if v != monde:
                print(f"  ECHEC {lang}: liste fabriquee a partir du teaser {'avant' if monde == 'AVANT' else 'actuel'}"
                      f" -> {v} (nouveau={n}, ancien={a})")
        v, _, _ = juger(article_block("<html><body>sans bloc</body></html>"), m)
        total += 1
        ok += int(v == "AUCUN_BLOC")
        if v != "AUCUN_BLOC":
            print(f"  ECHEC {lang}: page sans bloc article -> {v} (attendu AUCUN_BLOC)")
        # Le titre doit etre VU sur une page qui le porte, meme avec une espace insecable.
        page_titre = (f"<html><body><div class='app-news5 app-news5-detail'><h2>{html.escape(m['titre'])}</h2>"
                      f"<p>corps</p></div><!-- End_Module[588] --></body></html>")
        bloc_t = article_block(page_titre)
        vu = bool(m["titre"]) and clean(m["titre"]) in (clean(bloc_t) if bloc_t else "")
        total += 1
        ok += int(vu)
        if not vu:
            print(f"  ECHEC {lang}: le titre de la page fabriquee n'est pas vu (insecable : "
                  f"{'\\xa0' in m['titre']})")
    # Le slug et le titre ne changent pas d'un monde a l'autre : la page est bien celle-la.
    total += 1
    ok += int(bool(slug) and all(marque[l]["titre"] for l, _, _ in LANGS))
    print(f"SELFTEST: {ok}/{total} OK")
    return 0 if ok == total else 1


# ------------------------------------------------------------------ course

def main():
    if MARQUEURS_IN is not None:
        data = json.loads(MARQUEURS_IN.read_text(encoding="utf-8"))
        marque, slug = data["marqueurs"], data["slug"]
        print(f"marqueurs: repris de {MARQUEURS_IN.name}")
    else:
        marque, slug = marqueurs()
    if not slug:
        raise SystemExit("REFUS: pas de slug au registre pour l'article 6")
    if SELFTEST:
        return selftest(marque, slug)

    t0 = time.monotonic()
    stamp = int(time.time())
    res = {"horloge_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "slug": slug,
           "source_marqueurs": MARQUEURS_IN.name if MARQUEURS_IN else "calcul (c18dd522^ / c18dd522)",
           "langues": {}}
    for lang, prefixe, culture in LANGS:
        r = {"marqueurs": marque[lang]}
        for page_liste in range(1, LISTING_PAGES + 1):
            liste, detail = chemins(prefixe, page_liste, slug)
            l = curl(f"{BASE}{liste}?w255={stamp}", max_time=240)
            texte_liste = clean(l["body"].decode("utf-8", "replace"))
            r[f"liste{page_liste}"] = {
                "chemin": liste, "statut": l["status"], "octets": l["len"], "sha": l["sha"],
                "teaser_ancien": compte(texte_liste, marque[lang]["Teaser"]["ancien"]),
                "teaser_nouveau": compte(texte_liste, marque[lang]["Teaser"]["nouveau"]),
            }
            if page_liste == 1:
                d = curl(f"{BASE}{detail}?w255={stamp}")
                page = d["body"].decode("utf-8", "replace")
                bloc = article_block(page)
                v, n, a = juger(bloc, marque[lang])
                titre = marque[lang]["titre"]
                r["detail"] = {
                    "chemin": detail, "statut": d["status"], "octets": d["len"], "sha": d["sha"],
                    "culture": page_culture(page), "culture_attendue": culture,
                    # Le titre du registre peut porter une espace insecable (fr : avant le
                    # deux-points) ; le texte servi la porte aussi, mais `clean` la reduit a une
                    # espace simple. On compare les deux cotes NETTOYES, jamais brut contre nettoye.
                    "titre_present": bool(titre) and clean(titre) in (clean(bloc) if bloc else ""),
                    "verdict": v, "nouveau": n, "ancien": a, "bloc_present": bloc is not None,
                }
        res["langues"][lang] = r
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

    for lang, _, _ in LANGS:
        r = res["langues"][lang]
        d, l1, l2 = r["detail"], r["liste1"], r["liste2"]
        print(f"HTTP|{lang}|detail={d['statut']}|bloc={'oui' if d['bloc_present'] else 'NON'}"
              f"|culture={d['culture']}/{d['culture_attendue']}"
              f"|titre={'oui' if d['titre_present'] else 'NON'}"
              f"|verdict={d['verdict']}|marqueur_ancien={d['ancien']}|marqueur_nouveau={d['nouveau']}"
              f"|octets={d['octets']}|sha={d['sha']}")
        print(f"HTTP|{lang}|liste1={l1['statut']}|teaser_ancien={l1['teaser_ancien']}|teaser_nouveau={l1['teaser_nouveau']}"
              f"|liste2={l2['statut']}|teaser_ancien2={l2['teaser_ancien']}|teaser_nouveau2={l2['teaser_nouveau']}")
    verdicts = collections.Counter(res["langues"][lang]["detail"]["verdict"] for lang, _, _ in LANGS)
    cultures = sum(1 for lang, _, culture in LANGS
                   if res["langues"][lang]["detail"]["culture"] == culture)
    titres = sum(1 for lang, _, _ in LANGS if res["langues"][lang]["detail"]["titre_present"])
    teasers_avant = sum(1 for lang, _, _ in LANGS if max(
        res["langues"][lang]["liste1"]["teaser_ancien"], res["langues"][lang]["liste2"]["teaser_ancien"]) >= 1)
    teasers_apres = sum(1 for lang, _, _ in LANGS if max(
        res["langues"][lang]["liste1"]["teaser_nouveau"], res["langues"][lang]["liste2"]["teaser_nouveau"]) >= 1)
    n = len(LANGS)
    print(f"HTTP|resume|verdicts={dict(verdicts)}|culture_attendue={cultures}/{n}|titre_present={titres}/{n}"
          f"|teaser_ancien_sur_une_liste={teasers_avant}/{n}|teaser_nouveau_sur_une_liste={teasers_apres}/{n}"
          f"|duree_s={int(time.monotonic() - t0)}")
    if verdicts["AVANT"] == n and teasers_apres == 0 and cultures == n and titres == n:
        temoin = "AVANT (les 8 pages de detail servent le texte d'avant P24-100, aucun texte nouveau)"
    elif verdicts["APRES"] == n and teasers_avant == 0:
        temoin = "APRES (les 8 pages de detail servent le texte de P24-100, aucun texte ancien)"
    else:
        temoin = "INCONCLU -- instrument a corriger ou etat mixte : rien n'est etabli"
    print("TEMOIN : " + temoin)
    print(f"JSON : {OUT} ({OUT.stat().st_size} octets)")
    return 0 if not temoin.startswith("INCONCLU") else 1


if __name__ == "__main__":
    sys.exit(main())
