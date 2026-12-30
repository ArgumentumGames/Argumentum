#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compte les visites du site servi, hors robots, par mois, par langue, par page et par origine.

Ce que l'outil lit
------------------
Les journaux W3C d'IIS du site `Argumentum` (identifiant de site 2 :
`%SystemDrive%\\inetpub\\logs\\LogFiles\\W3SVC2`), un fichier par jour, une rotation par jour, en UTC.
Il ne lit rien d'autre : ni la base, ni le site lui-meme, ni les fichiers servis. Il n'ecrit rien.

Ce que l'outil compte
---------------------
Une « visite » est une requete GET qui a rendu (200) un DOCUMENT de page du site :
`/Default.aspx` avec un `TabId` numerique, un wrapper statique `*_<lg>.html`, `/fallacies/fallacies.html`,
ou la racine. Les paliers, dans l'ordre :

  P0  documents rendus
  P1  ... dont le user-agent n'est pas celui d'un robot connu (jeton) ni vide
  P2  ... dont le user-agent est celui d'un navigateur complet (`Mozilla/5.0` + un jeton de moteur)
  P3  ... dont le client a rendu la page : au moins une ressource statique chargee ce jour-la, ou
      un autre jour du meme mois (cache chaud d'un lecteur qui revient). Un aspirateur qui ne
      telecharge que le HTML ne passe pas.
  P4  ... hors clients mecaniques : plus de 2 langues dans la journee, plus de 4 requetes de
      scanner ou d'erreur 404 dans la journee, plus de 149 pages dans la journee
  P5  ... enfin rendus completement : le client-jour a charge au moins `--seuil` ressources
      statiques (10 par defaut), ou le meme client a rendu le site aussi completement un autre jour

Le client d'une requete est son jour, son adresse et son user-agent : deux navigateurs derriere la
 meme adresse ne se pretent ni leurs ressources ni leurs requetes de scanner. Le nombre de
« clients distincts » compte les adresses.

Le tableau retient P5. La sensibilite au seuil est imprimee a cote : un chiffre unique sans sa
sensibilite serait un chiffre invente. Sous chaque mois, une ligne dit ce que sont les visites hors
francais (part d'acces direct, clients vus un seul jour, a une seule page) : elle ne retire rien,
elle donne a lire si ces visites ressemblent a des personnes.

Ce que l'outil dit des journaux
-------------------------------
Le tableau commence par l'etendue des journaux : combien de fichiers, quel volume, du premier jour
au dernier jour, et quels jours ne portent aucune ligne (un mois qui commence « au 17 » ne dit rien
des seize jours d'avant).

Ce que l'outil ne fait pas
---------------------------
Il ne sort aucune adresse IP -- ni client, ni serveur, ni dans un referent, ni dans un nom de
fichier. La sortie est verifiee avant d'etre ecrite : si une adresse IPv4 ou IPv6 y figurait,
l'outil sort en 3 sans l'ecrire. Un referent dont l'hote est une adresse est masque.

Usage
-----
  python -I -X utf8 tools/2652-w2-118-visites-site.py [options]

  --dossier DIR    dossier des journaux W3C (defaut : le W3SVC du site demande)
  --site-id N      identifiant de site IIS (defaut : 2)
  --mois AAAA-MM   ne garder que ce mois (repetable) ; par defaut : tous les mois lus
  --seuil N        ressources statiques par client-jour pour un rendu complet (defaut : 10)
  --temoin MARQ    chercher une visite faite expres (marqueur dans le user-agent) et dire
                   si elle se retrouve dans le tableau
  --exclure MARQ   ne pas compter les requetes dont le user-agent porte ce marqueur
                   (repetable) : les traces d'une verification ne doivent pas gonfler les compteurs
  --json           sortir les chiffres en JSON au lieu du tableau texte

Sortie : 0 = tableau rendu ; 2 = journaux illisibles ; 3 = garde interne (une adresse serait sortie).

Std-lib seule, hors ligne, lecture seule.
"""

from __future__ import annotations

import argparse
import io
import ipaddress
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from urllib.parse import parse_qsl, unquote_plus

# --------------------------------------------------------------------------- constantes

LANGUES = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")

# Extensions comptees comme « ressource statique » : ce qu'un navigateur charge en plus du HTML.
RESSOURCES = {".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".woff", ".woff2",
              ".ttf", ".eot", ".webp", ".avif", ".map", ".mp4", ".mp3", ".otf"}

# Jetons de robots connus : leur presence dans le user-agent retire la requete du compte.
ROBOTS = (
    "bot", "spider", "crawl", "slurp", "archiver", "scanner", "audit", "curl", "wget", "python",
    "libwww", "go-http", "okhttp", "java/", "httpclient", "openssl", "libcurl", "scrapy", "headless",
    "phantomjs", "selenium", "puppeteer", "playwright", "preview", "fetcher", "monitor", "uptime",
    "pingdom", "whatsapp", "telegram", "slack", "discord", "skype", "linkedin", "pinterest",
    "twitter", "facebookexternalhit", "facebookcatalog", "meta-external", "applebot", "bing",
    "yandex", "baiduspider", "sogou", "duckduck", "ahrefs", "semrush", "mj12", "dotbot", "petal",
    "gpt", "ccbot", "claude", "perplexity", "bytespider", "amazonbot", "archive.org", "ia_archiver",
    "datadog", "site24x7", "lighthouse", "gtmetrix", "mail.ru", "vkshare", "embedly", "censys",
    "zgrab", "nmap", "masscan", "nuclei", "zalo", "python-urllib", "powershell", "winhttp",
    "cryptoapi", "microdata", "domainsbot", "seznambot", "bearflix", "extlinks", "libredtail",
    "qwenbot", "moonshot", "hunyuan", "grok", "tlm-", "github", "generic", "netcraft", "explorer",
    "validator", "checker", "verifier", "notepad", "notebook", "emacs", "lynx", "w3m", "fabforce",
    "webcache", "corporator", "dataforseo", "imagesift", "trendiction", "weborama", "zoominfobot",
    "screaming", "paloalto", "captur", "snapshot", "render",
)

# Chemins de scanner : une requete vers l'un d'eux signale un client mecanique.
SCANNER = ("/wp-", ".php", "/.git", "/.env", "/.aws", "/config.", "/vendor/", "/xmlrpc", "/cgi-bin",
           "/actuator", "/solr", "/jenkins", "/phpunit", "/.ds_store", "/.htaccess", "/.ssh",
           "/.sqlite", "/.bak", "/backup", "/admin/config", "/app/config", "/sites/", "/telescope",
           "/druid", "/boaform", "/hudson", "/passwd", "/shell", "/.yml", "/.yaml", "/.toml",
           "/.ini", "/.conf", "/setup", "/install", "/owa/", "/autodiscover", "/eval-stdin",
           "/fckeditor", "/elfinder", "/tiny_mce", "/tinymce", "/ckeditor", "/webshell",
           "/xdebug", "/manager/html", "/ecp/", "/.listings", "/crm", "/phpmyadmin", "/pma",
           "/mysql", "/db/", "/database", "/dump", "/.log", "/www.", "/.well-known/", "/status",
           "/health")

# Hotes du site : un referent qui pointe vers eux est une navigation interne.
NOS_HOTES = ("argumentum.games", "argumentum.fr", "myia.org", "constituons.fr", "democratie.biz")

MOTEUR = re.compile(r"Safari/[\d.]+|Firefox/[\d.]+|Trident/|MSIE |FBAV/|FBAN/|Edg/[\d.]+|OPR/[\d.]+")

# Pages du site, par TabId, mesurees le 2026-12-30 sur le site servi (titre de la page).
# Une page inconnue reste affichee par son TabId.
PAGES = {
    "138": "accueil",
    "148": "actus",
    "152": "regles",
    "150": "telechargements",
    "151": "amis",
    "157": "detail d'un jeu",
    "169": "argumentation",
    "159": "mon compte - mes commandes",
    "160": "mon compte - carnet d'adresses",
    "161": "mon compte - liste de courses",
    "162": "mon compte - mes identifiants",
    "163": "identification",
    "164": "commande",
    "165": "paiement",
    "141": "page d'erreur 404 (rendue en 200)",
    "7": "administration - Host",
    "20": "administration - Superuser Accounts",
    "31": "administration - HTML Editor Manager",
    "32": "administration - File Management",
    "155": "administration - Telerik Removal",
}

# Pages qui ne sont pas une lecture : administration, erreur, connexion.
ADMIN_TABS = {"7", "20", "31", "32", "155"}
ERREUR_TABS = {"141"}

# Un jeton qui peut etre une adresse : chiffres, lettres hexadecimales, `:` et `.`.
RE_JETON = re.compile(r"[0-9A-Fa-f:.]+")

# Tokenizer W3C : un champ cite peut contenir des espaces.
CHAMP_RE = re.compile(r'"[^"]*"|[^\s]+')

SEUIL_DEFAUT = 10

REGLE = ("P5 = document de page servi (200), user-agent de navigateur complet hors robots, "
         "client-jour ayant rendu la page, client non mecanique, rendu complet")


# --------------------------------------------------------------------------- lecture

class JournauxIllisibles(Exception):
    """Les journaux n'ont pas pu etre lus : rien n'a ete mesure."""


def chemin_journaux(racine, site_id):
    """Le dossier des journaux d'un site IIS : la racine, puis le chemin IIS.

    La racine se colle a la suite avec un separateur explicite : `os.path.join("C:", "inetpub")`
    rend `C:inetpub`, un chemin *relatif* a la racine du lecteur courant, et la lecture echoue
    la ou elle devrait reussir.
    """
    return racine.rstrip("\\/") + "/" + "inetpub/logs/LogFiles/W3SVC%d" % site_id


def chemin_par_defaut(site_id):
    """Le dossier des journaux du site, d'apres la variable d'environnement `SystemDrive`."""
    racine = os.environ.get("SystemDrive")
    if not racine:
        raise JournauxIllisibles("dossier par defaut inconnu (pas de variable SystemDrive) : donnez --dossier")
    return chemin_journaux(racine, site_id)


def decouper(ligne):
    """Decoupe une ligne W3C en champs, en respectant les champs cites."""
    return [c[1:-1] if len(c) > 1 and c.startswith('"') and c.endswith('"') else c
            for c in CHAMP_RE.findall(ligne)]


def mois_de(jour):
    """Le mois d'une date de journal `AAAA-MM-JJ` : `AAAA-MM`.

    Le prefixe de sept caracteres : six confondraient octobre et novembre.
    """
    return jour[:7]


def jours_sans_ligne(jours):
    """Les jours sans aucune ligne entre le premier et le dernier jour observes.

    Un jour sans ligne n'est pas un jour sans visite : c'est un jour dont le journal manque --
    un mois qui commence « au 17 » ne dit rien des seize jours d'avant.
    """
    try:
        tries = sorted(date.fromisoformat(j) for j in jours)
    except ValueError:
        return []
    vus, manquants, j = set(tries), [], (tries[0] if tries else None)
    while j is not None and tries and j < tries[-1]:
        j += timedelta(days=1)
        if j not in vus:
            manquants.append(j.isoformat())
    return manquants


def plages(jours):
    """Des dates ISO en plages : `a, b` devient « a a b » si elles se suivent."""
    if not jours:
        return ""
    tries = sorted(date.fromisoformat(j) for j in jours)
    plages, debut, fin = [], tries[0], tries[0]
    for j in tries[1:]:
        if (j - fin).days == 1:
            fin = j
            continue
        plages.append((debut, fin))
        debut = fin = j
    plages.append((debut, fin))
    return ", ".join(a.isoformat() if a == b else "%s a %s" % (a.isoformat(), b.isoformat())
                     for a, b in plages)


def inventaire(compte):
    """Ce que les journaux couvrent : le reponse a « existent-ils, et depuis quand ? »."""
    return {
        "fichiers": compte["fichiers_lus"],
        "octets": compte["octets"],
        "premier_jour": compte["premier_jour"],
        "dernier_jour": compte["dernier_jour"],
        "jours_couverts": compte["jours_couverts"],
        "jours_sans_ligne": list(compte["jours_sans_ligne"]),
    }


def lire(dossier):
    """Lit les journaux W3C et rend (lignes, compte).

    Chaque ligne est un tuple : (date, heure, methode, stem, query, statut, adresse, ua, referer).
    """
    if not os.path.isdir(dossier):
        raise JournauxIllisibles("dossier absent : %s" % dossier)
    try:
        fichiers = sorted(x for x in os.listdir(dossier) if x.lower().endswith(".log"))
    except OSError as e:
        raise JournauxIllisibles("dossier illisible : %s" % e)
    if not fichiers:
        raise JournauxIllisibles("aucun fichier .log dans le dossier")

    lignes = []
    compte = Counter()
    jours = set()
    for nom in fichiers:
        try:
            compte["octets"] += os.path.getsize(os.path.join(dossier, nom))
        except OSError:
            pass
        with io.open(os.path.join(dossier, nom), "rb") as f:
            entete = None
            for brute in f:
                if brute.startswith(b"#Fields:"):
                    entete = brute[9:].strip().decode("ascii", "replace").split(" ")
                    break
            if not entete:
                compte["fichiers_sans_entete"] += 1
                continue
            compte["fichiers_lus"] += 1
            index = {k: i for i, k in enumerate(entete)}
            manquants = [k for k in ("date", "cs-method", "cs-uri-stem", "cs-uri-query", "sc-status",
                                     "c-ip", "cs(User-Agent)") if k not in index]
            if manquants:
                raise JournauxIllisibles("champs absents de l'en-tete W3C : %s" % ", ".join(manquants))
            i_date = index["date"]
            i_heure = index.get("time", -1)
            i_methode = index["cs-method"]
            i_stem = index["cs-uri-stem"]
            i_query = index["cs-uri-query"]
            i_statut = index["sc-status"]
            i_ip = index["c-ip"]
            i_ua = index["cs(User-Agent)"]
            i_ref = index.get("cs(Referer)", -1)
            n = len(entete)
            for brute in f:
                if brute[:1] in (b"#", b""):
                    continue
                compte["lignes"] += 1
                p = decouper(brute.decode("utf-8", "replace"))
                if len(p) < n:
                    compte["lignes_courtes"] += 1
                    continue
                if len(p) > n:
                    compte["lignes_irregulieres"] += 1
                    continue
                compte["lignes_analysees"] += 1
                if len(p[i_date]) == 10 and p[i_date][4] == "-" and p[i_date][7] == "-":
                    jours.add(p[i_date])
                lignes.append((
                    p[i_date],
                    p[i_heure] if i_heure >= 0 else "",
                    p[i_methode],
                    p[i_stem],
                    p[i_query],
                    p[i_statut],
                    p[i_ip],
                    unquote_plus(p[i_ua]),   # decode une fois pour toutes : les deux ecritures
                    p[i_ref] if i_ref >= 0 else "-",   # d'IIS designent le meme client
                ))
    if not compte["fichiers_lus"]:
        raise JournauxIllisibles("aucun fichier .log lisible (pas d'en-tete #Fields)")
    tries = sorted(jours)
    compte["premier_jour"] = tries[0] if tries else ""
    compte["dernier_jour"] = tries[-1] if tries else ""
    compte["jours_couverts"] = len(tries)
    compte["jours_sans_ligne"] = tuple(jours_sans_ligne(jours))
    return lignes, compte


# --------------------------------------------------------------------------- classification

def langue_de(stem, requete):
    """La langue de la page demandee. `/Default.aspx` sans parametre `language` rend du francais."""
    b = stem.lower()
    if b == "/default.aspx":
        for k, v in requete:
            if k == "language" and v:
                return v[:2].lower()
        return "fr"
    m = re.match(r"^/([a-z]{2})/", b)
    if m and m.group(1) in LANGUES:
        return m.group(1)
    m = re.search(r"_([a-z]{2})\.html?$", b)
    if m and m.group(1) in LANGUES:
        return m.group(1)
    return "fr" if b == "/" else ""


def page_de(stem, requete):
    """La page demandee, nommee quand elle est connue."""
    b = stem.lower()
    if b == "/default.aspx":
        for k, v in requete:
            if k == "tabid" and v.isdigit():
                return "TabId=%s (%s)" % (v, PAGES.get(v, "page inconnue"))
        return "Default.aspx (sans tabid)"
    return b


def est_document(stem, requete):
    """Vrai si la requete rend un document de page du site."""
    b = stem.lower()
    if b == "/default.aspx":
        return any(k == "tabid" and v.isdigit() for k, v in requete)
    return bool(re.search(r"_([a-z]{2})\.html?$", b)) or b == "/fallacies/fallacies.html" or b == "/"


def est_robot(ua):
    """Le user-agent est deja decode (une fois) a la lecture."""
    u = ua.strip()
    if not u or u == "-":
        return True
    return any(t in u.lower() for t in ROBOTS)


def est_navigateur(ua):
    u = ua.strip()
    return u.startswith("Mozilla/5.0") and bool(MOTEUR.search(u))


def origine(referer):
    """Le site d'origine : direct, interne, un domaine, ou un hote masque s'il est une adresse."""
    if not referer or referer == "-":
        return "direct"
    u = unquote_plus(referer)
    m = re.match(r"^[a-z][a-z0-9+.-]*://([^/?#]+)", u, re.I)
    if not m:
        return "autre"
    if u.split("://", 1)[0].lower() == "android-app":
        return "application android"
    hote = m.group(1).split("@")[-1].split(":")[0].lower()
    if re.match(r"^[\d.]+$", hote) or "[" in hote:
        return "(hote masque)"
    parts = hote.split(".")
    if len(parts) > 2 and parts[-2] in ("co", "com", "org", "net", "gov", "ac") and len(parts[-1]) == 2:
        domaine = ".".join(parts[-3:])
    elif len(parts) > 1:
        domaine = ".".join(parts[-2:])
    else:
        domaine = hote
    return "interne" if domaine in NOS_HOTES else domaine


def categorie(page, requete):
    """`lecture`, `connexion`, `administration` ou `erreur`.

    L'onglet demande l'emporte sur le parametre `ctl` : un visiteur non connecte qui demande
    un onglet d'administration est renvoye vers le FORMULAIRE DE CONNEXION, rendu sur l'URL de
    l'onglet (`ctl=Login`). La reponse est un formulaire, la cible reste une page
    d'administration : la classer « connexion » masquerait les onglets d'administration.
    """
    m = re.search(r"TabId=(\d+)", page)
    if m:
        if m.group(1) in ADMIN_TABS:
            return "administration"
        if m.group(1) in ERREUR_TABS:
            return "erreur"
    if "ctl" in dict(requete):
        return "connexion"
    return "lecture"


def analyser(lignes, seuil, exclure=()):
    """Les paliers et les tableaux. Une seule lecture des journaux.

    `exclure` : des marqueurs de user-agent a ne pas compter. Une verification (celle du
    travail lui-meme) laisse des traces dans les journaux : sans cette option, elle gonflerait
    les compteurs de documents -- les visites retenues, elles, ne bougent pas.
    """
    ressources = Counter()   # client-jour -> ressources statiques chargees
    scans = Counter()         # client-jour -> requetes de scanner ou d'erreur 404
    documents = []
    compte = Counter()

    for (date, heure, methode, stem, query, statut, adresse, ua, referer) in lignes:
        if exclure and any(m in ua for m in exclure):
            compte["exclues"] += 1
            continue
        if methode != "GET":
            continue
        bas = stem.lower()
        # Le client est (jour, adresse, user-agent) : deux navigateurs derriere la meme adresse
        # (un partage de connexion, un outil a cote d'un lecteur) ne se pretent ni leurs ressources
        # ni leurs requetes de scanner.
        client_jour = (date, adresse, ua)
        if statut[:1] in ("2", "3") and os.path.splitext(bas)[1] in RESSOURCES:
            ressources[client_jour] += 1
            continue
        if statut == "404" or any(x in bas for x in SCANNER):
            scans[client_jour] += 1
            continue
        if statut != "200":
            continue
        requete = [(k.lower(), v) for k, v in parse_qsl(query, keep_blank_values=True)]
        if not est_document(bas, requete):
            continue
        page = page_de(bas, requete)
        documents.append({
            "mois": mois_de(date),
            "jour": date,
            "client": (date, adresse, ua),
            "adresse": adresse,
            "langue": langue_de(bas, requete),
            "page": page,
            "categorie": categorie(page, requete),
            "origine": origine(referer),
            "heure": heure,
            "ua": ua,
            "defaut": bas == "/default.aspx",
        })
        compte["documents"] += 1

    # Le meilleur jour de chaque client (adresse et user-agent) dans le mois : c'est lui qui dit
    # si un client qui ne charge rien aujourd'hui a deja rendu le site -- un cache chaud.
    meilleure = defaultdict(int)
    for (jour, adresse, ua), n in ressources.items():
        cle = (mois_de(jour), adresse, ua)
        if n > meilleure[cle]:
            meilleure[cle] = n

    # palier 1 : hors robots ; palier 2 : user-agent de navigateur complet
    p1 = []
    for d in documents:
        if est_robot(d["ua"]):
            compte["robots"] += 1
            continue
        p1.append(d)
    p2 = []
    for d in p1:
        if not est_navigateur(d["ua"]):
            compte["ua_incomplet"] += 1
            continue
        p2.append(d)

    # palier 3 : le client-jour a rendu la page -- une ressource statique au moins, aujourd'hui
    # ou un autre jour du mois (cache chaud d'un lecteur qui revient)
    p3 = []
    for d in p2:
        chaud = meilleure.get((d["mois"], d["adresse"], d["ua"]), 0)
        if d["defaut"] and ressources[d["client"]] == 0 and chaud == 0:
            compte["sans_ressource"] += 1
            continue
        p3.append(d)

    # palier 4 : hors clients mecaniques
    langues_jour = defaultdict(set)
    pages_jour = Counter()
    for d in p3:
        langues_jour[d["client"]].add(d["langue"])
        pages_jour[d["client"]] += 1
    p4 = []
    for d in p3:
        if (len(langues_jour[d["client"]]) >= 3 or scans[d["client"]] >= 5
                or pages_jour[d["client"]] >= 150):
            compte["mecanique"] += 1
            continue
        p4.append(d)

    # palier 5 : rendu complet. Meme regle pour le cache chaud : le meilleur jour du client
    # dans le mois fait foi.
    p5 = []
    for d in p4:
        adresse, ua = d["adresse"], d["ua"]
        if (ressources[d["client"]] >= seuil
                or meilleure.get((d["mois"], adresse, ua), 0) >= seuil):
            p5.append(d)
        else:
            compte["rendu_incomplet"] += 1

    return {
        "documents": documents, "p1": p1, "p2": p2, "p3": p3, "p4": p4, "p5": p5,
        "compte": compte, "ressources": ressources, "meilleure": meilleure,
    }


# --------------------------------------------------------------------------- tableaux

def diagnostic_non_fr(visites):
    """Ce que disent les visites hors francais, en agregats : elles ne retirent aucune visite.

    Une langue etrangere qui se lit comme des personnes est rare, inegale entre langues, et arrive
    par un lien (moteur, site, messagerie). Un parcours automatise est egal entre langues, presque
    tout en acces direct, une page par client. Les deux mesures sont imprimees, sans conclusion a
    la place du lecteur.
    """
    hors = [d for d in visites if d["langue"] and d["langue"] != "fr"]
    if len(hors) < 20:
        return []
    par_langue = Counter(d["langue"] for d in hors)
    clients = {d["adresse"] for d in hors}
    pages_par_client = defaultdict(set)
    jours_par_client = defaultdict(set)
    for d in hors:
        pages_par_client[d["adresse"]].add(d["page"])
        jours_par_client[d["adresse"]].add(d["jour"])
    notes = []
    notes.append("visites hors francais : %d, clients %d" % (len(hors), len(clients)))
    notes.append("langues : %s" % ", ".join("%s=%d" % (k, v) for k, v in sorted(par_langue.items())))
    notes.append("acces direct : %d%% ; clients vus un seul jour : %d%% ; clients a une seule page : %d%%" % (
        round(100.0 * sum(1 for d in hors if d["origine"] == "direct") / len(hors)),
        round(100.0 * sum(1 for c in clients if len(jours_par_client[c]) == 1) / len(clients)),
        round(100.0 * sum(1 for c in clients if len(pages_par_client[c]) == 1) / len(clients))))
    if len(par_langue) >= 5:
        valeurs = sorted(par_langue.values())
        if valeurs[0] > 0 and valeurs[-1] <= 3 * valeurs[0]:
            notes.append("ces %d langues sont dans un rapport de 1 a %d (max %d, min %d)" % (
                len(par_langue), round(valeurs[-1] * 1.0 / valeurs[0]), valeurs[-1], valeurs[0]))
    return notes


def rendre(analyse, mois_choisis, seuil, dossier, compte):
    p = analyse
    mois = sorted({d["mois"] for d in p["documents"]})
    if mois_choisis:
        mois = [m for m in mois if m in mois_choisis]
    lignes = []
    lignes.append("Visites du site servi, hors robots (W2-118, #2652)")
    lignes.append("Source : journaux W3C d'IIS du site Argumentum (identifiant 2), dossier `%s`"
                  % os.path.basename(dossier.rstrip("\\/")))
    inv = inventaire(compte)
    texte_jours = " ; %d jour(s) sans aucune ligne entre les deux (%s)" % (
        len(inv["jours_sans_ligne"]), plages(inv["jours_sans_ligne"])) if inv["jours_sans_ligne"] else ""
    lignes.append("Journaux : %d fichier(s), %.1f Mio ; des lignes du %s au %s, sur %d jour(s)%s."
                  % (inv["fichiers"], inv["octets"] / 1048576.0, inv["premier_jour"] or "?",
                     inv["dernier_jour"] or "?", inv["jours_couverts"], texte_jours))
    lignes.append("Regle : %s." % REGLE)
    lignes.append("")
    lignes.append("| mois | documents | hors robots | navigateur | rendus | hors mecanique | "
                  "visites retenues | clients distincts |")
    lignes.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for m in mois:
        docs = [d for d in p["documents"] if d["mois"] == m]
        p1 = [d for d in p["p1"] if d["mois"] == m]
        p2 = [d for d in p["p2"] if d["mois"] == m]
        p3 = [d for d in p["p3"] if d["mois"] == m]
        p4 = [d for d in p["p4"] if d["mois"] == m]
        p5 = [d for d in p["p5"] if d["mois"] == m]
        clients = len({d["adresse"] for d in p5})
        lignes.append("| %s | %d | %d | %d | %d | %d | **%d** | %d |" % (
            m, len(docs), len(p1), len(p2), len(p3), len(p4), len(p5), clients))
    lignes.append("")
    lignes.append("Lecture : les visites retenues sont celles du palier P5 (rendu complet, "
                  "seuil de %d ressources statiques par client-jour)." % seuil)
    lignes.append("")

    for m in mois:
        p5 = [d for d in p["p5"] if d["mois"] == m]
        if not p5:
            continue
        lectures = [d for d in p5 if d["categorie"] == "lecture"]
        lignes.append("### %s" % m)
        lignes.append("")
        lignes.append("| langue | visites | clients distincts |")
        lignes.append("|---|---:|---:|")
        for langue, n in Counter(d["langue"] or "(sans langue)" for d in p5).most_common():
            cl = len({d["adresse"] for d in p5 if (d["langue"] or "(sans langue)") == langue})
            lignes.append("| %s | %d | %d |" % (langue, n, cl))
        lignes.append("")
        lignes.append("| page (lectures) | visites |")
        lignes.append("|---|---:|")
        for page, n in Counter(d["page"] for d in lectures).most_common():
            lignes.append("| %s | %d |" % (page, n))
        lignes.append("")
        lignes.append("| origine | visites |")
        lignes.append("|---|---:|")
        for orig, n in Counter(d["origine"] for d in p5).most_common():
            lignes.append("| %s | %d |" % (orig, n))
        lignes.append("")
        repartition = Counter(d["categorie"] for d in p5)
        lignes.append("Repartition : %s. Une visite de connexion, d'administration ou d'erreur "
                      "n'est pas une lecture : les lignes de lecture valent %d visites." % (
                          ", ".join("%s %d" % (k, v) for k, v in sorted(repartition.items())),
                          len(lectures)))
        notes = diagnostic_non_fr(p5)
        if notes:
            lignes.append("")
            for note in notes:
                lignes.append("> " + note)
        lignes.append("")

    # sensibilite au seuil : un chiffre seul serait invente
    lignes.append("### Sensibilite au seuil de rendu complet")
    lignes.append("")
    lignes.append("| mois | seuil 1 | seuil 5 | seuil 10 | seuil 20 | seuil 30 |")
    lignes.append("|---|---:|---:|---:|---:|---:|")
    for m in mois:
        cells = []
        for s in (1, 5, 10, 20, 30):
            sel = [d for d in p["p4"] if d["mois"] == m and (
                p["ressources"][d["client"]] >= s
                or p["meilleure"].get((d["mois"], d["adresse"], d["ua"]), 0) >= s)]
            cells.append(str(len(sel)))
        lignes.append("| %s | %s |" % (m, " | ".join(cells)))
    lignes.append("")
    lignes.append("Lecture : plus le seuil est haut, plus il ne reste que les rendus complets. "
                  "La difference entre deux seuils est la part des visites legeres.")
    return "\n".join(lignes)


def rendre_json(analyse, mois_choisis, seuil, compte=None):
    p = analyse
    mois = sorted({d["mois"] for d in p["documents"]})
    if mois_choisis:
        mois = [m for m in mois if m in mois_choisis]
    out = {"regle": REGLE, "seuil": seuil, "journaux": inventaire(compte) if compte else {}, "mois": {}}
    for m in mois:
        p5 = [d for d in p["p5"] if d["mois"] == m]
        out["mois"][m] = {
            "visites": len(p5),
            "clients": len({d["adresse"] for d in p5}),
            "par_langue": dict(Counter(d["langue"] or "(sans langue)" for d in p5)),
            "par_page": dict(Counter(d["page"] for d in p5 if d["categorie"] == "lecture")),
            "par_origine": dict(Counter(d["origine"] for d in p5)),
            "par_categorie": dict(Counter(d["categorie"] for d in p5)),
        }
    return out


def rendre_temoin(analyse, lignes, temoin, seuil):
    """La visite faite expres : se retrouve-t-elle dans le tableau ? Et sinon, ou s'arrete-t-elle ?

    Chaque palier dit pourquoi il ecarte : le temoin doit montrer le palier, pas seulement « absent ».
    """
    marquees = [d for d in analyse["documents"] if temoin in d["ua"]]
    ressources = 0
    for (date, heure, methode, stem, query, statut, adresse, ua, referer) in lignes:
        if methode == "GET" and temoin in ua and statut[:1] in ("2", "3") \
                and os.path.splitext(stem.lower())[1] in RESSOURCES:
            ressources += 1
    if not marquees:
        return ("Temoin « %s » : aucune requete de document trouvee avec ce marqueur dans les journaux "
                "(%d ressource(s) statique(s) chargee(s))." % (temoin, ressources))
    paliers = (("P1", "comptee comme robot (user-agent)", "p1"),
               ("P2", "user-agent qui n'est pas celui d'un navigateur complet", "p2"),
               ("P3", "aucune ressource statique chargee par ce client ce jour-la", "p3"),
               ("P4", "client mecanique (langues, scanner ou volume)", "p4"),
               ("P5", "rendu incomplet (moins de %d ressources statiques)" % seuil, "p5"))
    ensembles = [(nom, raison, {id(d) for d in analyse[cle]}) for nom, raison, cle in paliers]
    rendus = []
    for d in marquees:
        arret = None
        for nom, raison, ens in ensembles:
            if id(d) not in ens:
                arret = "arretee au palier %s : %s" % (nom, raison)
                break
        rendus.append("%s (%s, %s, %s) : %s" % (
            d["mois"], d["langue"] or "sans langue", d["page"], d["categorie"],
            arret or "COMPTEE au palier P5"))
    return ("Temoin « %s » : %d requete(s) de document, %d ressource(s) statique(s) chargee(s) -- %s"
            % (temoin, len(marquees), ressources, " ; ".join(rendus)))


# --------------------------------------------------------------------------- garde

def adresses_dans(texte):
    """Les adresses IPv4 et IPv6 d'un texte. Une heure `15:45:12` n'est pas une adresse.

    C'est la bibliotheque standard qui tranche : un jeton de chiffres, de lettres hexadecimales,
    de `:` et de `.` est une adresse si elle en a la syntaxe exacte -- `2001:db8::1` oui,
    `15:45:12` non.
    """
    n4 = n6 = 0
    for jeton in RE_JETON.findall(texte):
        if ":" not in jeton and "." not in jeton:
            continue
        try:
            adresse = ipaddress.ip_address(jeton)
        except ValueError:
            continue
        if adresse.version == 4:
            n4 += 1
        else:
            n6 += 1
    return n4, n6


# --------------------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="Compte les visites du site servi, hors robots.")
    ap.add_argument("--dossier", default=None, help="dossier des journaux W3C")
    ap.add_argument("--site-id", type=int, default=2, help="identifiant de site IIS (defaut 2)")
    ap.add_argument("--mois", action="append", default=None, help="ne garder que ce mois (AAAA-MM)")
    ap.add_argument("--seuil", type=int, default=SEUIL_DEFAUT, help="ressources par client-jour")
    ap.add_argument("--temoin", default=None, help="marqueur d'une visite faite expres")
    ap.add_argument("--exclure", action="append", default=None,
                    help="marqueur de user-agent a ne pas compter (repetable)")
    ap.add_argument("--json", action="store_true", help="sortie JSON")
    args = ap.parse_args(argv)

    dossier = args.dossier
    if dossier is None:
        try:
            dossier = chemin_par_defaut(args.site_id)
        except JournauxIllisibles as e:
            sys.stderr.write("journaux illisibles : %s\n" % e)
            return 2
    try:
        lignes, compte = lire(dossier)
    except JournauxIllisibles as e:
        sys.stderr.write("journaux illisibles : %s\n" % e)
        return 2
    if compte["fichiers_sans_entete"]:
        sys.stderr.write("note : %d fichier(s) sans en-tete #Fields ignores\n" % compte["fichiers_sans_entete"])

    analyse = analyser(lignes, args.seuil, tuple(args.exclure or ()))

    if args.json:
        texte = json.dumps(rendre_json(analyse, args.mois, args.seuil, compte), ensure_ascii=False,
                           indent=2, sort_keys=True)
    else:
        texte = rendre(analyse, args.mois, args.seuil, dossier, compte)
    if args.temoin:
        texte = rendre_temoin(analyse, lignes, args.temoin, args.seuil) + "\n\n" + texte

    n4, n6 = adresses_dans(texte)
    if n4 or n6:
        sys.stderr.write("garde interne : %d adresse(s) IPv4 et %d IPv6 seraient sorties ; "
                         "rien n'est ecrit.\n" % (n4, n6))
        return 3
    sys.stdout.write(texte + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
