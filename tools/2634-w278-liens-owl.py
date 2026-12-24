#!/usr/bin/env python3
"""W2-78 (#2634) -- les liens qui menent au .owl brut : recensement en lecture seule.

Trois modes, bibliotheque standard seule. Rien n est ecrit hors du fichier --out.

  pages     lit des pages du site servi et releve chaque ancre dont la cible est un fichier .owl.
            Par defaut : les 8 pages d accueil, les 8 listes /actus, leurs pages suivantes (?page=N),
            les pages d article qu elles declarent, et la meme cle d article sous chacun des 8 prefixes
            de langue (une page par langue et par article). Les chemins sont lus sans distinction de
            casse : le site ecrit /en/Actus/details/<cle> (majuscule) dans ses listes non francaises.
  fichiers  statut, type, octets, sha256, racine et instruction xml-stylesheet de fichiers servis ;
            avec --depot et --blob, la meme empreinte d un blob du depot (git show).
  registre  cellules du registre EAV qui portent un .owl, par entite, par champ et par forme d URL.

    python -I tools/2634-w278-liens-owl.py pages    --out <fichier.json> [--base https://www.argumentum.games]
    python -I tools/2634-w278-liens-owl.py fichiers --out <fichier.json> --url <u> [--url <u> ...]
                                                    [--depot <checkout> --blob origin/master:docs/ontology/argumentum.owl]
    python -I tools/2634-w278-liens-owl.py registre --out <fichier.json> --registre docs/dnn-localization/eav-content.csv

Lecture seule : un GET par page, un temps de pause entre deux, aucune redirection suivie (l en-tete
Location est note), aucun schema autre que http et https, aucune identification. Le texte d une ancre
est lu avec ses references de caracteres resolues, les mots separes par une balise etant separes par
une espace. Le contexte d une ancre est la chaine de ses quatre balises ancetres : sur une page DNN il
ne dit pas, a lui seul, menu ou corps de page -- c est une lecture, pas un verdict. Le registre decrit
une cible, pas l etat servi : une cellule qui porte un lien ne dit pas que la page le montre.

Banc hors ligne : tools/test_2634-w278-liens-owl.py.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
PREFIXE = {"fr": ""}   # le francais n a pas de prefixe de langue dans le chemin
BASE = "https://www.argumentum.games"
UA = "Mozilla/5.0 (compatible; sonde-lecture-seule; Argumentum 2634)"
# Chemin designant un fichier .owl : ni .owlx, ni .owl.html ; la requete et le fragment ne comptent pas.
RE_OWL = re.compile(r"\.owl$", re.I)
# Page d article declaree par une liste : /actus/details/<cle> ou /<lang>/actus/details/<cle>.
# Sans distinction de casse : DNN ne distingue pas la casse d un chemin, et le site ecrit /en/Actus/details/<cle>
# (majuscule) dans les sept listes non francaises, /actus/details/<cle> dans la liste francaise.
RE_DETAILS = re.compile(r"(?:^|/)actus/details/[^/]+/?$", re.I)
# Cle d article et prefixe de langue dans le chemin d une page d article.
RE_CLE = re.compile(r"^(/[^/]+)?/actus/details/([^/]+)/?$", re.I)
# Nom ou URL d un fichier .owl dans un texte : URL absolue, chemin relatif (avec ou sans barre initiale) ou
# nom seul ; pas suivi d une lettre, d un chiffre, de _ - / , ni d un point lui-meme suivi d un tel
# caractere (.owlx, .owl.html ne comptent pas ; la ponctuation de fin de phrase compte).
RE_URL_OWL = re.compile(r"(?:https?://[^\s\"'<>()]+?/|\.{0,2}/(?:[A-Za-z0-9_.\-]+/)*|(?:[A-Za-z0-9_.\-]+/)+)?[A-Za-z0-9_.\-]+\.owl(?!(?:[A-Za-z0-9_\-/]|\.[A-Za-z0-9_\-]))", re.I)
RE_XSL = re.compile(r"<\?xml-stylesheet\s+[^>]*?href\s*=\s*[\"']([^\"']+)[\"']", re.I)
RE_RACINE = re.compile(r"<([A-Za-z_][\w.:\-]*)")
SANS_FIN = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def est_fichier_owl(url):
    """Vrai si le chemin de l URL designe un fichier .owl (fragment et requete admis)."""
    return bool(RE_OWL.search(urllib.parse.urlsplit(url).path))


def forme(url):
    """Canal que designe une URL absolue : site, pages (GitHub Pages), github-blob, github-raw, autre."""
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    if h in ("www.argumentum.games", "argumentum.games"):
        return "site"
    if h == "argumentumgames.github.io":
        return "pages"
    if h == "github.com" and "/blob/" in url:
        return "github-blob"
    if h == "raw.githubusercontent.com":
        return "github-raw"
    return "autre"


def forme_cible(u):
    """forme() pour une URL absolue http(s) ; relative pour un chemin, nom-seul pour un nom tout court."""
    if re.match(r"https?://", u):
        return forme(u)
    return "relative" if "/" in u else "nom-seul"


def lien_pagination(cible, page):
    """Vrai si cible est la page de liste <page> avec un numero de page (?page=N) autre que la premiere.

    Le chemin est compare sans distinction de casse des deux cotes : la liste demandee /en/actus pointe
    /en/Actus?page=2 ; une page de liste lue sous l orthographe du site (/en/Actus?page=2) pointe la suite.
    """
    a, b = urllib.parse.urlsplit(cible), urllib.parse.urlsplit(page)
    n = urllib.parse.parse_qs(a.query).get("page", [])
    return ((a.scheme, a.netloc, a.path.rstrip("/").lower()) == (b.scheme, b.netloc, b.path.rstrip("/").lower())
            and len(n) == 1 and n[0].isdigit() and n[0] != "1")


class Page(HTMLParser):
    """Releve, dans une page HTML, les ancres dont la cible est un fichier .owl, celles des pages d article,
    celles des pages suivantes d une liste, et le titre de la page."""

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.pile = []
        self.ancre = None
        self.nb_ancres = 0
        self.liens = []
        self.details = set()
        self.pagination = set()
        self.titre = None
        self.dans_titre = False

    def handle_starttag(self, tag, attrs):
        if self.ancre is not None:
            self.ancre["texte"] += " "
        if tag in SANS_FIN:
            return
        self.pile.append(tag)
        if tag == "title":
            self.titre = ""
            self.dans_titre = True
        if tag != "a":
            return
        self.ancre = None
        href = (dict(attrs).get("href") or "").strip()
        if not href:
            return
        self.nb_ancres += 1
        cible = urllib.parse.urljoin(self.base, href)
        if est_fichier_owl(cible):
            self.ancre = {"cible": cible, "texte": "", "contexte": " / ".join(self.pile[-5:-1])}
        elif RE_DETAILS.search(urllib.parse.urlsplit(cible).path):
            # Une page d article est designee par son chemin : ni le fragment ni la requete ne font une
            # page a part (?ctl=login est la vue de connexion de la meme page).
            chemin, fragment = urllib.parse.urldefrag(cible)
            u = urllib.parse.urlsplit(chemin)
            self.details.add(urllib.parse.urlunsplit((u.scheme, u.netloc, u.path.rstrip("/"), "", "")))
        elif lien_pagination(cible, self.base):
            self.pagination.add(urllib.parse.urldefrag(cible)[0])

    def handle_endtag(self, tag):
        if tag in SANS_FIN:
            return
        if tag == "title" and self.titre is not None:
            self.titre = " ".join(self.titre.split())
            self.dans_titre = False
        if tag == "a" and self.ancre is not None:
            self.ancre["texte"] = " ".join(self.ancre["texte"].split())
            self.liens.append(self.ancre)
            self.ancre = None
        elif self.ancre is not None:
            self.ancre["texte"] += " "
        while self.pile:
            if self.pile.pop() == tag:
                break

    def handle_data(self, data):
        if self.ancre is not None:
            self.ancre["texte"] += data
        if self.dans_titre:
            self.titre += data


def relever(html, base):
    p = Page(base)
    p.feed(html)
    return {"nb_ancres": p.nb_ancres, "liens": p.liens, "details": sorted(p.details), "pagination": sorted(p.pagination),
            "titre": p.titre}


class PasDeRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(PasDeRedirection)


def lire(url, borne=60):
    """Un GET http(s), sans suivre de redirection. Rend (requete, corps) ; corps vide sur erreur."""
    r = {"url": url}
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        return r | {"statut": None, "erreur": "scheme non http(s) : " + url[:120]}, b""
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        with OPENER.open(req, timeout=borne) as rep:
            corps = rep.read()
            r.update(statut=rep.status, type=rep.headers.get("Content-Type"),
                     derniere_modification=rep.headers.get("Last-Modified"))
    except urllib.error.HTTPError as e:
        return r | {"statut": e.code, "emplacement": e.headers.get("Location")}, b""
    except (urllib.error.URLError, OSError, ValueError) as e:
        return r | {"statut": None, "erreur": type(e).__name__ + " : " + str(e)[:160]}, b""
    r["secondes"] = round(time.time() - t0, 2)
    return r, corps


def langue_de(url):
    m = re.match(r"^/([a-z]{2})(?:/|$)", urllib.parse.urlsplit(url).path)
    return m.group(1) if m and m.group(1) in LANGS else "fr"


def canon(url):
    """Cle d une page deja lue : sans fragment, hote et chemin sans distinction de casse.

    /en/Actus/details/x (forme ecrite par une liste) et /en/actus/details/x (forme ecrite par le
    recensement pour la meme cle) sont une seule page : elle est lue une fois.
    """
    u = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path.lower(), u.query, ""))


def ecrire_json(chemin, obj):
    """JSON en UTF-8 sans BOM, fins de ligne LF, ecrit par fichier temporaire puis remplacement."""
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, chemin)


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


VIDE = {"nb_ancres": 0, "liens": [], "details": [], "pagination": [], "titre": None}


def mode_pages(args):
    base = args.base.rstrip("/")
    hote = urllib.parse.urlsplit(base).hostname
    # Chaque cle d article est lue sous chaque prefixe de langue, quelle que soit la liste qui la declare :
    # une page est cherchee dans les huit langues, pas seulement la ou une liste la pointe.
    prefixes = sorted({"/" + PREFIXE.get(lg, lg).strip("/") for lg in LANGS})
    a_lire, vues, resultat = [], set(), []
    for lg in LANGS:
        racine = base + "/" + PREFIXE.get(lg, lg).strip("/")   # page d accueil : / pour le francais, /<lang> pour les autres
        a_lire += [(racine, "accueil"), (racine.rstrip("/") + "/actus", "liste")]
    index = 0
    while index < len(a_lire):
        url, origine = a_lire[index]
        index += 1
        if canon(url) in vues:
            continue
        vues.add(canon(url))
        if index > 1:
            time.sleep(args.pause)
        r, corps = lire(url)
        p = relever(corps.decode("utf-8", errors="replace"), url) if corps else VIDE
        r.update(octets=len(corps), langue=langue_de(url[len(base):]), origine=origine, **p)
        resultat.append(r)
        for d in p["details"]:
            if urllib.parse.urlsplit(d).hostname == hote:
                a_lire.append((d, "article declare"))
        for u in p["pagination"]:
            a_lire.append((u, "liste, page suivante"))
        m = RE_CLE.match(urllib.parse.urlsplit(url).path)
        if m:
            for pf in prefixes:
                if pf.rstrip("/") != (m.group(1) or "").rstrip("/"):
                    a_lire.append((base + pf.rstrip("/") + "/actus/details/" + m.group(2), "meme cle, autre langue"))
    mesure = utc()
    ecrire_json(args.out, {"mesure_utc": mesure, "base": base, "pages": resultat})
    par = {}
    for r in resultat:
        for l in r["liens"]:
            # Deux ancres vers le meme fichier, a un fragment pres, designent le meme fichier.
            cible, fragment = urllib.parse.urldefrag(l["cible"])
            e = par.setdefault((cible, l["contexte"]), {"liens": 0, "pages": set(), "textes": set(), "fragments": set()})
            e["liens"] += 1
            e["pages"].add(r["url"])
            e["textes"].add(l["texte"])
            if fragment:
                e["fragments"].add("#" + fragment)
    origines = {}
    for r in resultat:
        origines[r["origine"]] = origines.get(r["origine"], 0) + 1
    autres = [r for r in resultat if r["statut"] != 200]
    print("MESURE %s -- %d page(s) lue(s) ; statuts : %s%s" % (
        mesure, len(resultat), ", ".join(sorted({str(r["statut"]) for r in resultat})),
        " ; %d page(s) autre que 200" % len(autres) if autres else ""))
    print("  par langue : " + " ".join("%s=%d" % (lg, sum(1 for r in resultat if r["langue"] == lg)) for lg in LANGS))
    print("  par origine : " + " | ".join("%s=%d" % kv for kv in sorted(origines.items())))
    portantes = [r for r in resultat if r["liens"]]
    print("LIENS .owl : %d cible(s) distincte(s) ; %d page(s) portant un lien sur %d ; liens par page portante : %d a %d" % (
        len({c for c, _ in par}), len(portantes), len(resultat),
        min([len(r["liens"]) for r in portantes] or [0]), max([len(r["liens"]) for r in portantes] or [0])))
    # Le contexte de l ancre la plus repandue est celui du menu ; tout autre contexte est un lien du corps
    # d une page, que le resume nomme avec sa page.
    menu = max(par, key=lambda k: len(par[k]["pages"]))[1] if par else None
    for (cible, contexte), e in sorted(par.items(), key=lambda kv: (-len(kv[1]["pages"]), kv[0])):
        print("  [%s] %s" % (forme(cible), cible))
        print("     contexte : %s | liens %d | pages %d | par langue : %s%s" % (
            contexte, e["liens"], len(e["pages"]),
            " ".join("%s=%d" % (lg, sum(1 for u in e["pages"] if langue_de(u[len(base):]) == lg)) for lg in LANGS),
            " | fragments : " + ", ".join(sorted(e["fragments"])) if e["fragments"] else ""))
        for t in sorted(e["textes"])[:8]:
            print("     texte : %s" % t[:90])
        if contexte != menu:
            for r in resultat:
                if r["url"] in e["pages"]:
                    print("     page : %s | %s | %s" % (r["langue"], (r.get("titre") or "-")[:70], r["url"][len(base):][:100]))
    for r in autres[:10]:
        print("  AUTRE QUE 200 : %s | %s | %s" % (r["url"], r["statut"], r.get("erreur") or r.get("emplacement") or ""))


def empreinte(octets):
    tete = re.sub(r"<\?[^>]*\?>", "", octets[:2000].decode("utf-8", errors="replace"))
    m = RE_RACINE.search(tete)
    xsl = RE_XSL.search(octets[:600].decode("utf-8", errors="replace"))
    return {"octets": len(octets), "sha256": hashlib.sha256(octets).hexdigest(),
            "xml_stylesheet": xsl.group(1) if xsl else None, "racine": m.group(1) if m else None}


def mode_fichiers(args):
    res = {"mesure_utc": utc(), "servis": [], "depot": []}
    for url in args.url:
        r, corps = lire(url, borne=180)
        r.update(empreinte(corps) if corps else {"octets": 0})
        res["servis"].append(r)
        time.sleep(args.pause)
    if args.depot:
        for b in args.blob:
            o = subprocess.run(["git", "-C", args.depot, "show", b], capture_output=True)
            if o.returncode != 0:
                res["depot"].append({"blob": b, "erreur": o.stderr.decode("utf-8", "replace")[:200]})
                continue
            res["depot"].append(empreinte(o.stdout) | {"blob": b})
    ecrire_json(args.out, res)
    blobs = {}
    for d in res["depot"]:
        if d.get("sha256"):
            blobs[d["sha256"]] = d["blob"]
    for r in res["servis"]:
        print("SERVI %s | %s | %s | %s o | sha256 %s | xml-stylesheet=%s | racine %s%s" % (
            r["url"], r.get("statut"), r.get("type"), r.get("octets", 0), (r.get("sha256") or "-")[:16],
            r.get("xml_stylesheet"), r.get("racine"), " | = blob " + blobs[r["sha256"]] if r.get("sha256") in blobs else ""))
        if r.get("emplacement") or r.get("erreur"):
            print("      %s" % (r.get("emplacement") and "emplacement=" + r["emplacement"] or r.get("erreur")))
    for d in res["depot"]:
        print("DEPOT %s | %s o | sha256 %s | xml-stylesheet=%s | racine %s%s" % (
            d["blob"], d.get("octets", "-"), (d.get("sha256") or "-")[:16], d.get("xml_stylesheet"), d.get("racine"),
            " | ERREUR " + d["erreur"] if d.get("erreur") else ""))


def mode_registre(args):
    with open(args.registre, encoding="utf-8-sig", newline="") as f:
        lignes = list(csv.reader(f))
    entete = lignes[0]
    i = {n: entete.index(n) for n in ("key", "content_type", "entity_guid", "field")}
    cellules_lang = [entete.index(lg) for lg in LANGS if lg in entete]
    if entete.index("fr") not in cellules_lang:
        sys.exit("registre sans colonne fr : %s" % args.registre)
    corps = [l for l in lignes[1:] if len(l) == len(entete) and l[0].strip()]
    titres = {l[i["entity_guid"]].upper(): l[entete.index("fr")].replace("\xa0", " ")
              for l in corps if l[i["field"]] == "Title"}
    entites, occurrences = {}, 0
    for l in corps:
        portees = [(entete[c], l[c]) for c in cellules_lang if RE_URL_OWL.search(l[c])]
        if not portees:
            continue
        guid = l[i["entity_guid"]].upper()
        e = entites.setdefault(guid, {"type": l[i["content_type"]], "titre": titres.get(guid, ""), "champs": {}})
        champ = e["champs"].setdefault(l[i["field"]], {"cellules": [], "formes": {}})
        for nom, v in portees:
            urls = sorted(set(m.group(0) for m in RE_URL_OWL.finditer(v)))
            occurrences += len(RE_URL_OWL.findall(v))
            champ["cellules"].append({"key": l[i["key"]], "langue": nom, "urls": urls})
            for u in urls:
                champ["formes"][forme_cible(u)] = champ["formes"].get(forme_cible(u), 0) + 1
    urls = {}
    for e in entites.values():
        for c in e["champs"].values():
            for cel in c["cellules"]:
                for u in cel["urls"]:
                    urls[u] = urls.get(u, 0) + 1
    n_cellules = sum(len(c["cellules"]) for e in entites.values() for c in e["champs"].values())
    ecrire_json(args.out, {"mesure_utc": utc(), "registre": args.registre, "occurrences": occurrences,
                           "cellules": n_cellules, "entites": entites, "urls": urls})
    print("REGISTRE %s -- %d occurrence(s) de .owl dans %d cellule(s), %d entite(s)" % (
        args.registre, occurrences, n_cellules, len(entites)))
    for guid, e in sorted(entites.items()):
        print("  %s | %s | %s" % (guid[:8], e["type"], e["titre"][:70]))
        for champ, c in sorted(e["champs"].items()):
            print("     %s | %d cellule(s) | %s" % (
                champ, len(c["cellules"]), ", ".join("%s=%d" % kv for kv in sorted(c["formes"].items())) or "-"))
    print("  cible(s) distincte(s) : %d" % len(urls))
    for u, n in sorted(urls.items(), key=lambda kv: (-kv[1], kv[0])):
        print("    %3d x %s" % (n, u))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("pages")
    a.add_argument("--base", default=BASE)
    a.add_argument("--pause", type=float, default=0.4)
    a.add_argument("--out", required=True)
    b = sub.add_parser("fichiers")
    b.add_argument("--url", action="append", required=True)
    b.add_argument("--depot")
    b.add_argument("--blob", action="append", default=[])
    b.add_argument("--pause", type=float, default=0.4)
    b.add_argument("--out", required=True)
    c = sub.add_parser("registre")
    c.add_argument("--registre", required=True)
    c.add_argument("--out", required=True)
    args = p.parse_args()
    {"pages": mode_pages, "fichiers": mode_fichiers, "registre": mode_registre}[args.mode](args)


if __name__ == "__main__":
    sys.exit(main())
