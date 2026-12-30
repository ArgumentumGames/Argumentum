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
  P1  ... dont le user-agent n'est pas celui d'un robot connu (jeton), ni celui d'un navigateur
      integre a une application (messagerie, reseau social : jeton compte a part), ni vide. Les
      robots sont reconnus les premiers : un robot nomme d'un nom de messagerie est un robot
  P2  ... dont le user-agent est celui d'un navigateur complet (`Mozilla/5.0` + un jeton de moteur)
  P3  ... dont le client a rendu la page : au moins une ressource statique chargee ce jour-la, ou
      un autre jour du meme mois (cache chaud d'un lecteur qui revient). Un aspirateur qui ne
      telecharge que le HTML ne passe pas. Cette regle ne vise que les documents dynamiques
      (`/Default.aspx`) : un document statique (`*_<lg>.html`, `/fallacies/fallacies.html`) EST
      le contenu -- sa presence prouve le rendu.
  P4  ... hors clients mecaniques : plus de 2 langues dans la journee, plus de 4 requetes de
      scanner ou d'erreur 404 dans la journee, plus de 149 pages dans la journee
  P5  ... enfin rendus completement : le client-jour a charge au moins `--seuil` ressources
      statiques (10 par defaut), ou le meme client a rendu le site aussi completement un autre
      jour du mois. La mesure est la meme pour un document statique, qui se suffit a lui-meme :
      une visite de document statique sans ressource n'est donc pas retenue, et le tableau dit
      combien cette regle ecarte de visites de documents statiques -- et ce que le mois compterait
      si elle les laissait passer : la borne haute.

Le client d'une requete est son jour, son adresse et son user-agent : deux navigateurs derriere la
 meme adresse ne se pretent ni leurs ressources ni leurs requetes de scanner. Le nombre de
« clients distincts » compte les adresses.

Le tableau retient P5. La sensibilite au seuil est imprimee a cote : un chiffre unique sans sa
sensibilite serait un chiffre invente. Sous chaque mois, une ligne dit ce que sont les visites hors
francais (part d'acces direct, clients vus un seul jour, a une seule page) : elle ne retire rien,
elle donne a lire si ces visites ressemblent a des personnes. Sous chaque mois encore, une ligne
dit ce que chaque palier a retire (et par quel motif au premier), combien de visites retenues
passent le dernier palier par le cache chaud d'un autre jour, et quels profils de user-agent ont
parti au deuxieme.

Ce que l'outil dit des journaux
-------------------------------
Le tableau commence par l'etendue des journaux : combien de fichiers, quel volume, du premier jour
au dernier jour, et quels jours ne portent aucune ligne (un mois qui commence « au 17 » ne dit rien
des seize jours d'avant). Puis les lignes : lues, analysees, ecartees -- une ligne trop courte, ou
qui porte plus de champs que l'en-tete, n'est jamais devinee.

Les URL manquantes (404) sont nommees par leur chemin, avec le nombre de clients qui les demandent
et le nombre de ceux qui sont des navigateurs : un chemin demande cent fois par un client est une
sonde, demande par cent clients c'est un lien mort.

Les lignes ecartees pour trop de champs ne sont pas muettes : leur statut se lit a sa place, depuis
la fin de la ligne, et le tableau dit combien ont ete refusees (400) et combien ont fait tomber la
reponse du serveur (500).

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
    "pingdom", "facebookexternalhit", "facebookcatalog", "meta-external", "applebot", "bing",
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

# Jetons des navigateurs integres aux applications : un lien ouvert depuis une messagerie. Ils
# retirent la requete du compte comme un robot le fait, mais ils sont comptes a part : un robot
# n'est pas la meme chose qu'un lecteur (contre-revue po-2024 du 30/12). Ils sont testes APRES
# les robots : voir `motif_robot`.
VENDEURS = ("whatsapp", "telegram", "slack", "discord", "skype", "linkedin", "pinterest", "twitter")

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
        "lignes": compte["lignes"],
        "premier_jour": compte["premier_jour"],
        "dernier_jour": compte["dernier_jour"],
        "jours_couverts": compte["jours_couverts"],
        "jours_sans_ligne": list(compte["jours_sans_ligne"]),
        # les lignes que la lecture a ecartees : un compte qui ne s'imprime pas est un compte muet
        "lignes_analysees": compte["lignes_analysees"],
        "lignes_courtes": compte["lignes_courtes"],
        "lignes_irregulieres": compte["lignes_irregulieres"],
        # le statut des lignes ecartees : une ligne de trop n'est pas muette, elle a une reponse
        "statuts_irregulieres": {k[len("statut_irregulier_"):]: v for k, v in compte.items()
                                 if k.startswith("statut_irregulier_")},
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
                    # Le statut se lit a sa place, compte depuis la fin de la ligne : les champs qui
                    # suivent le statut sont intacts, et la charge utile qui casse le decoupage est
                    # dans l'URL ou le user-agent, donc avant lui. Sans certitude, on ne devine pas.
                    pos = len(p) - (n - i_statut)
                    if 0 <= pos < len(p) and re.fullmatch(r"\d{3}", p[pos]) \
                            and re.fullmatch(r"\d+", p[-1]):
                        compte["statut_irregulier_%s" % p[pos]] += 1
                    else:
                        compte["statut_irregulier_illisible"] += 1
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


def motif_robot(ua):
    """Pourquoi la requete est ecartee au premier palier : user-agent vide, robot, ou navigateur
    integre a une application. Ce sont des motifs, pas des jugements : un lien ouvert dans une
    messagerie laisse la meme trace qu'un robot. `None` : la requete n'est pas ecartee.

    Les robots sont testes AVANT les navigateurs integres (contre-revue po-2024 du 30/12) : un
    robot nomme d'un nom de messagerie (`Twitterbot`, `Slackbot`, `TelegramBot`...) porte les
    deux jetons, et c'est un robot. Un lien ouvert dans une application (`Slack/4.0`,
    `WhatsApp/2.19`) ne porte que le sien."""
    u = ua.strip()
    if not u or u == "-":
        return "vide"
    bas = u.lower()
    if any(t in bas for t in ROBOTS):
        return "robot"
    if any(t in bas for t in VENDEURS):
        return "vendeur"
    return None


def est_robot(ua):
    """Le user-agent est deja decode (une fois) a la lecture."""
    return motif_robot(ua) is not None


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
    absents = defaultdict(lambda: {"requetes": 0, "clients": set(), "navigateurs": set(),
                                    "jours": set()})   # (mois, chemin) -> ce que vaut l'absence
    # Le compte de l'analyse ne garde qu'une ligne : les traces exclues par --exclure. Tout le
    # reste se lit dans les listes, palier par palier.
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
            if statut == "404":
                # Une URL manquante. DNN reecrit l'URL demandee vers l'onglet d'erreur : le
                # journal porte alors `/Default.aspx?TabId=141&...`, pas le chemin demande.
                # On le dit tel quel : nommer l'onglet d'erreur, c'est nommer ce que le journal
                # sait -- et c'est dire qu'ici l'URL d'origine n'est pas identifiable.
                cle = (mois_de(date), chemin_absent(bas, query))
                absents[cle]["requetes"] += 1
                absents[cle]["clients"].add(adresse)
                absents[cle]["jours"].add(date)
                if est_navigateur(ua):
                    absents[cle]["navigateurs"].add(adresse)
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
            "motif": motif_robot(ua),
            "defaut": bas == "/default.aspx",
        })

    # Le meilleur jour de chaque client (adresse et user-agent) dans le mois : c'est lui qui dit
    # si un client qui ne charge rien aujourd'hui a deja rendu le site -- un cache chaud.
    meilleure = defaultdict(int)
    jours_client = defaultdict(dict)
    for (jour, adresse, ua), n in ressources.items():
        cle = (mois_de(jour), adresse, ua)
        if n > meilleure[cle]:
            meilleure[cle] = n
        # les ressources de ce client, jour par jour : de quoi borner le cache chaud
        jours_client[cle][jour] = n

    # palier 1 : hors robots, navigateurs integres a une application et user-agents vides (le
    # motif de chaque ecart est nomme sous le mois) ; palier 2 : user-agent de navigateur complet.
    # Aucun compteur ici : ce que chaque palier retire se lit dans les listes elles-memes --
    # un compte qui ne s'imprime pas est un compte muet.
    p1 = []
    for d in documents:
        motif = d["motif"]
        if motif is not None:
            continue
        p1.append(d)
    p2 = []
    for d in p1:
        if not est_navigateur(d["ua"]):
            continue
        p2.append(d)

    # palier 3 : le client-jour a rendu la page -- une ressource statique au moins, aujourd'hui
    # ou un autre jour du mois (cache chaud d'un lecteur qui revient)
    p3 = []
    for d in p2:
        chaud = meilleure.get((d["mois"], d["adresse"], d["ua"]), 0)
        if d["defaut"] and ressources[d["client"]] == 0 and chaud == 0:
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

    return {
        "documents": documents, "p1": p1, "p2": p2, "p3": p3, "p4": p4, "p5": p5,
        "compte": compte, "ressources": ressources, "meilleure": meilleure,
        "jours_client": jours_client, "absents": absents,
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


# Ce qui vient des journaux et part dans un tableau est masque avant : une IPv4, une IPv6.
RE_V4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
RE_V6 = re.compile(r"(?<![0-9A-Fa-f:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f:.]*")

BORNES_CACHE = ((0, "aucun"), (1, "1 jour"), (3, "3 jours"), (7, "7 jours"), (14, "14 jours"),
                (30, "30 jours"), (None, "le mois"))


def masque(texte):
    """Un texte pris dans les journaux, sans adresse : une IPv4 ou une IPv6 devient `<adresse>`."""
    return RE_V6.sub("<adresse>", RE_V4.sub("<adresse>", texte))


def masque_chemin(chemin):
    """Un chemin sans adresse ni marque de tableau. Un morceau qui porte un deux-points est
    masque entier : une IPv6 a toujours un deux-points."""
    c = "/".join("<adresse>" if ":" in m else m for m in chemin.split("/"))
    return masque(c).replace("|", "/").replace("`", "'")[:80]


def chemin_absent(stem, query):
    """Le chemin d'une URL manquante, tel que le journal permet de le nommer.

    Pour `/Default.aspx`, c'est l'onglet : DNN reecrit vers l'onglet d'erreur une URL qu'il ne
    connait pas, et le journal ne garde pas l'URL demandee.
    """
    b = stem.lower()
    if b != "/default.aspx":
        return b
    for k, v in parse_qsl(query, keep_blank_values=True):
        if k.lower() == "tabid" and v.isdigit():
            return "/Default.aspx?TabId=%s" % v
    return b


def signature_ua(ua):
    """Ce qui distingue un user-agent sans le citer en entier : le produit, la plateforme, le nom
    du dernier jeton. Assez pour dire qui part, trop peu pour suivre une personne."""
    u = ua.strip()
    if not u or u == "-":
        return "(vide)"
    m = re.match(r"^(\S+)\s*\(([^;)]*)", u)
    produit = m.group(1) if m else u.split(" ")[0]
    plateforme = m.group(2).strip().split(" ")[0] if m else ""
    dernier = u.split(" ")[-1].split("/")[0]
    return masque("%s ; %s ; %s" % (produit[:24], plateforme[:24], dernier[:24])).replace("|", "/")


def bornes_statiques(p, mois):
    """Ce que la regle du palier 5 ecarte, en haut : les visites de documents statiques.

    Un document statique est son propre contenu : sa presence prouve le rendu. La regle exige
    pourtant des ressources, qu'un document statique n'a pas. Le tableau dit ce que la regle ecarte,
    et ce que le mois compterait si elle les laissait passer : la borne haute.
    """
    p5 = [d for d in p["p5"] if d["mois"] == mois]
    gardee = {id(d) for d in p5}
    statiques = [d for d in p["p4"] if d["mois"] == mois and not d["defaut"] and id(d) not in gardee]
    clients_p5 = {d["adresse"] for d in p5}
    return {
        "visites": len(statiques),
        "clients": len({d["adresse"] for d in statiques}),
        "visites_si_retenues": len(p5) + len(statiques),
        "clients_si_retenues": len(clients_p5 | {d["adresse"] for d in statiques}),
    }


def ecartes(p, mois, seuil):
    """Ce que chaque palier a retire du mois. Un ecart que le tableau ne nomme pas est un ecart muet."""
    n = {cle: sum(1 for d in p[cle] if d["mois"] == mois)
         for cle in ("documents", "p1", "p2", "p3", "p4", "p5")}
    motifs = Counter(d["motif"] for d in p["documents"]
                     if d["mois"] == mois and d["motif"] is not None)
    b = bornes_statiques(p, mois)
    return {
        "robots": motifs["robot"], "vendeurs": motifs["vendeur"], "vides": motifs["vide"],
        "sans_moteur": n["p1"] - n["p2"], "sans_ressource": n["p2"] - n["p3"],
        "mecaniques": n["p3"] - n["p4"], "rendus_incomplets": n["p4"] - n["p5"],
        "statiques_rejetes": b["visites"],
        "clients_statiques_rejetes": b["clients"],
    }


def part_du_cache_chaud(p, mois, seuil):
    """Parmi les visites retenues du mois, celles qui passent le palier 5 par un autre jour."""
    p5 = [d for d in p["p5"] if d["mois"] == mois]
    par_le_cache = [d for d in p5 if p["ressources"][d["client"]] < seuil]
    return {"retenues": len(p5), "par_le_cache": len(par_le_cache),
            "sans_ressource": sum(1 for d in par_le_cache if p["ressources"][d["client"]] == 0)}


def cache_chaud(jours_client, cle, jour, borne):
    """Le meilleur autre jour du client, a `borne` jours d'ecart au plus (None : tout le mois)."""
    origine = date.fromisoformat(jour).toordinal()
    valeurs = [n for j, n in jours_client.get(cle, {}).items() if j != jour and (
        borne is None or abs(date.fromisoformat(j).toordinal() - origine) <= borne)]
    return max(valeurs) if valeurs else 0


def retenus_selon_cache(p, mois, seuil, borne):
    """Les visites du mois qui passent le palier 5 quand le cache chaud est borne.

    Le point de depart est l'ensemble qui passe les paliers 1 a 4 sous la regle du mois entier :
    le tableau dit ce que la seule clause du cache chaud ajoute ou retire.
    """
    n = 0
    for d in p["p4"]:
        if d["mois"] != mois:
            continue
        if p["ressources"][d["client"]] >= seuil or cache_chaud(
                p["jours_client"], (d["mois"], d["adresse"], d["ua"]), d["jour"], borne) >= seuil:
            n += 1
    return n


def url_manquantes(p, mois):
    """Les chemins absents du mois : les plus demandes, et les plus demandes par des navigateurs.

    Un chemin demande cent fois par un client est une sonde ; demande par cent clients, c'est un
    lien mort. Les deux vues sont rendues, chacune par son ordre.
    """
    du_mois = [(chemin, v) for (m, chemin), v in p["absents"].items() if m == mois]
    ligne = lambda chemin, v: (chemin, v["requetes"], len(v["clients"]), len(v["navigateurs"]),
                               len(v["jours"]))
    return {
        "requetes": sum(v["requetes"] for _, v in du_mois),
        "chemins": len(du_mois),
        "clients": len(set().union(*(v["clients"] for _, v in du_mois))) if du_mois else 0,
        "par_requetes": [ligne(c, v) for c, v in sorted(
            du_mois, key=lambda kv: (-kv[1]["requetes"], kv[0]))[:10]],
        "par_navigateurs": [ligne(c, v) for c, v in sorted(
            du_mois, key=lambda kv: (-len(kv[1]["navigateurs"]), -kv[1]["requetes"], kv[0])
        )[:10] if v["navigateurs"]],
    }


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
    # les lignes que la lecture a ecartees : un compte muet est un compte qu'on croit nul
    lignes.append("Lignes : %d lue(s) ; %d analysee(s) ; %d ecartee(s) -- %d trop courte(s), "
                  "%d avec plus de champs que l'en-tete (un decoupage qui ne tombe pas juste "
                  "n'est jamais devine) ; %d requete(s) de trace de verification exclue(s) par "
                  "--exclure." % (
                      inv["lignes"], inv["lignes_analysees"],
                      inv["lignes_courtes"] + inv["lignes_irregulieres"], inv["lignes_courtes"],
                      inv["lignes_irregulieres"], p["compte"]["exclues"]))
    statuts = inv["statuts_irregulieres"]
    if statuts:
        lignes.append("Les %d ligne(s) ecartee(s) pour trop de champs portent leur statut, lu a sa "
                      "place depuis la fin de la ligne : %s." % (
                          inv["lignes_irregulieres"],
                          ", ".join("%s : %d" % (k, v) for k, v in sorted(
                              statuts.items(), key=lambda kv: (-kv[1], kv[0])))))
        lignes.append("Lecture : une ligne de trop porte une charge utile qui casse le decoupage "
                      "(des espaces ou des guillemets dans l'URL ou le user-agent) : ce ne sont pas "
                      "des lectures. Un 400 est un refus de la requete mal formee ; un 500 est une "
                      "erreur du serveur, a regarder.")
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
        e = ecartes(p, m, seuil)
        lignes.append("")
        lignes.append("Ecartes : P1 %d robot(s), %d navigateur(s) integre(s) a une application, "
                      "%d user-agent(s) vide ; P2 %d sans jeton de moteur ; P3 %d document(s) "
                      "dynamique(s) sans ressource ; P4 %d client(s) mecanique(s) ; P5 %d rendu(s) "
                      "incomplet(s), dont %d visite(s) de document statique (%d client(s))." % (
                          e["robots"], e["vendeurs"], e["vides"], e["sans_moteur"],
                          e["sans_ressource"], e["mecaniques"], e["rendus_incomplets"],
                          e["statiques_rejetes"], e["clients_statiques_rejetes"]))
        b = bornes_statiques(p, m)
        lignes.append("Documents statiques : %d visite(s) ecartee(s) au palier 5 par %d client(s) ; "
                      "si elles etaient retenues, le mois compterait %d visite(s) et %d client(s) "
                      "distinct(s) -- le tableau retient la borne basse." % (
                          b["visites"], b["clients"], b["visites_si_retenues"], b["clients_si_retenues"]))
        lignes.append("")
        c = part_du_cache_chaud(p, m, seuil)
        lignes.append("Cache chaud : %d visite(s) retenue(s) sur %d passent le palier 5 par un autre "
                      "jour du mois ; %d sans aucune ressource le jour meme." % (
                          c["par_le_cache"], c["retenues"], c["sans_ressource"]))
        partis = [d for d in p["p1"] if d["mois"] == m and not est_navigateur(d["ua"])]
        profils = Counter(signature_ua(d["ua"]) for d in partis)
        if profils:
            lignes.append("")
            lignes.append("Qui part au palier 2 : %d document(s), %d profil(s) de user-agent." % (
                len(partis), len(profils)))
            lignes.append("")
            lignes.append("| profil (produit ; plateforme ; dernier jeton) | documents |")
            lignes.append("|---|---:|")
            for profil, n in profils.most_common(8):
                lignes.append("| %s | %d |" % (profil, n))
            autres = len(profils) - min(8, len(profils))
            if autres > 0:
                lignes.append("| %d autre(s) profil(s) | %d |" % (
                    autres, sum(n for _, n in profils.most_common()[8:])))
        notes = diagnostic_non_fr(p5)
        if notes:
            lignes.append("")
            for note in notes:
                lignes.append("> " + note)
        lignes.append("")

    # les URL manquantes : un chemin demande et absent, et qui le demande
    for m in mois:
        u = url_manquantes(p, m)
        if not u["requetes"]:
            continue
        lignes.append("### URL manquantes (404) -- %s" % m)
        lignes.append("")
        lignes.append("%d requete(s) GET en 404, %d chemin(s), %d client(s)." % (
            u["requetes"], u["chemins"], u["clients"]))
        entete = "| chemin demande | requetes | clients | dont navigateur | jours |"
        separateur = "|---|---:|---:|---:|---:|"
        lignes.append("")
        lignes.append("Les plus demandes :")
        lignes.append("")
        lignes.append(entete)
        lignes.append(separateur)
        for chemin, r, cl, nv, j in u["par_requetes"]:
            lignes.append("| `%s` | %d | %d | %d | %d |" % (masque_chemin(chemin), r, cl, nv, j))
        if u["par_navigateurs"]:
            lignes.append("")
            lignes.append("Les plus demandes par des clients qui sont des navigateurs :")
            lignes.append("")
            lignes.append(entete)
            lignes.append(separateur)
            for chemin, r, cl, nv, j in u["par_navigateurs"]:
                lignes.append("| `%s` | %d | %d | %d | %d |" % (masque_chemin(chemin), r, cl, nv, j))
        lignes.append("")
    if any(url_manquantes(p, m)["requetes"] for m in mois):
        lignes.append("Lecture : un chemin demande cent fois par un seul client est une sonde ; "
                      "demande par cent clients, c'est un lien mort. Un chemin `/Default.aspx?TabId=…` "
                      "est l'onglet d'erreur : DNN a reecrit l'URL demandee, que le journal ne garde "
                      "pas. Les adresses sont masquees.")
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
    lignes.append("")

    # sensibilite au cache chaud : la clause du palier 5 est boree au mois, et sans autre limite
    lignes.append("### Sensibilite au cache chaud")
    lignes.append("")
    lignes.append("| mois | %s |" % " | ".join(nom for _, nom in BORNES_CACHE))
    lignes.append("|---|" + "---:|" * len(BORNES_CACHE))
    for m in mois:
        lignes.append("| %s | %s |" % (m, " | ".join(
            str(retenus_selon_cache(p, m, seuil, borne)) for borne, _ in BORNES_CACHE)))
    lignes.append("")
    lignes.append("Lecture : parmi les visites du mois qui passent les paliers 1 a 4, combien "
                  "passent encore le palier 5 quand le cache chaud est borne a N jours. « aucun » "
                  "retire la clause ; « le mois » est la regle retenue. Une colonne egale a la "
                  "precedente dit que la clause n'a rien ajoute entre les deux bornes.")
    return "\n".join(lignes)


def rendre_json(analyse, mois_choisis, seuil, compte=None):
    p = analyse
    mois = sorted({d["mois"] for d in p["documents"]})
    if mois_choisis:
        mois = [m for m in mois if m in mois_choisis]
    out = {"regle": REGLE, "seuil": seuil, "journaux": inventaire(compte) if compte else {},
           "exclues": p["compte"]["exclues"], "mois": {}}
    for m in mois:
        p5 = [d for d in p["p5"] if d["mois"] == m]
        u = url_manquantes(p, m)
        out["mois"][m] = {
            "visites": len(p5),
            "clients": len({d["adresse"] for d in p5}),
            "par_langue": dict(Counter(d["langue"] or "(sans langue)" for d in p5)),
            "par_page": dict(Counter(d["page"] for d in p5 if d["categorie"] == "lecture")),
            "par_origine": dict(Counter(d["origine"] for d in p5)),
            "par_categorie": dict(Counter(d["categorie"] for d in p5)),
            "ecartes": ecartes(p, m, seuil),
            "bornes_statiques": bornes_statiques(p, m),
            "cache_chaud": part_du_cache_chaud(p, m, seuil),
            "sensibilite_cache": {nom: retenus_selon_cache(p, m, seuil, borne)
                                  for borne, nom in BORNES_CACHE},
            "url_manquantes": {
                "requetes": u["requetes"], "chemins": u["chemins"], "clients": u["clients"],
                "par_requetes": [{"chemin": masque_chemin(c), "requetes": r, "clients": cl,
                                  "navigateurs": nv, "jours": j}
                                 for c, r, cl, nv, j in u["par_requetes"]],
                "par_navigateurs": [{"chemin": masque_chemin(c), "requetes": r, "clients": cl,
                                     "navigateurs": nv, "jours": j}
                                    for c, r, cl, nv, j in u["par_navigateurs"]],
            },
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

def version_d_adresse(jeton):
    """4, 6 ou None : la version d'un jeton qui a la syntaxe exacte d'une adresse."""
    try:
        return ipaddress.ip_address(jeton).version
    except ValueError:
        return None


def adresses_dans(texte):
    """Les adresses IPv4 et IPv6 d'un texte. Une heure `15:45:12` n'est pas une adresse.

    C'est la bibliotheque standard qui tranche : un jeton de chiffres, de lettres hexadecimales,
    de `:` et de `.` est une adresse si elle en a la syntaxe exacte -- une IPv6 oui, une heure
    non. Un jeton qui n'a pas la syntaxe d'une adresse est regarde morceau par morceau, apres ses
    `:` : une adresse suivie d'un port est une adresse quand meme. Les morceaux d'une heure ne
    portent ni `:` ni `.` : ils ne peuvent rien nommer.
    """
    n4 = n6 = 0
    for jeton in RE_JETON.findall(texte):
        if ":" not in jeton and "." not in jeton:
            continue
        trouvees = set()
        version = version_d_adresse(jeton)
        if version:
            trouvees.add((jeton, version))
        else:
            for morceau in jeton.split(":"):
                version = version_d_adresse(morceau)
                if version:
                    trouvees.add((morceau, version))
        for _, version in sorted(trouvees):
            if version == 4:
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
