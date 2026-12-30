#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 - W2-89 : UN seul outil de pose des fichiers du site, conduit par une liste canonique.

Regles d'ai-01 : #2438 c.7972842220 (lot de 40, W2-87) et #2642 c.7972842744 (lot de 4, W2-81+W2-84).
Deux listes, un outil, un banc (tools/test_2438-w289-pose-liste.py).

LA LISTE (UTF-8, lignes vides et commentaires # ignores) :
    <chemin dans le depot>  <sha256 servi attendu>  <sha256 cible>  <chemin servi>
  Les trois premiers champs sont ceux des listes publiees le 22/12 ; le quatrieme dit OU l'octet
  cible est ecrit, relatif a la racine de l'arbre servi. Aucun champ ne contient d'espace.
  Fichier jamais rendu par HTTP (.ascx, .cshtml, .cs) : la ligne se poursuit, sans saut de ligne :
    <memes 4 champs> | <page temoin, chemin absolu sur le site> | <texte avant> | <texte apres>
  Les trois temoins sont separes par « | », delimites puis debarrasses des espaces de bord ; aucun
  ne contient « | ». Les textes sont des litteraux UTF-8, sensibles a la casse, cherches dans le corps
  brut puis, s'il ne les porte pas, dans le corps DECODE (les entites HTML resolues : une page
  servie encode les caracteres accentues, « boite » -> « bo&#238;te »).
  Le chemin servi d'un fichier non rendu porte son extension en MINUSCULES (.ascx, .cshtml, .cs) ; le
  nom et les dossiers gardent leur casse. En majuscules (.CS), la ligne est refusee : refuser .CS
  comme .cs depend de l'hote, et l'outil ne parie pas — le 404 attendu a cette adresse se mesure sur
  la seule forme dont le site est connu.
  Cas INCHANGE (W2-97) : un fichier .cs, que rien ne rend, dont la page temoin ne change pas — un
  CINQUIEME champ, | INCHANGE, et le texte avant identique au texte apres :
    <memes 4 champs> | <page temoin> | <texte> | <texte> | INCHANGE
  La declaration n'est acceptee que pour un .cs ; elle dit que la page temoin ne bouge pas, et
  l'outil l'exige : 200 et le meme texte avant ET apres la pose, sinon retour par copie. Elle ne
  prouve PAS que les octets de la page sont identiques : un changement ailleurs dans la page passe
  inapercu. Le sha256 de la liste est celui de ses octets, fins de ligne ramenees a LF : celui du
  blob git, quel que soit core.autocrlf. C'est la valeur que le feu vert nomme.
  Au journal comme sur la sortie, la ligne d'un fichier INCHANGE porte le libelle INCHANGE (W2-111) :
  le meme texte avant et apres ne prouve ni que le service est rendu, ni que l'appel est atteint.
  Cas DIFFERE (W2-110) : un fichier .cshtml dont la sortie est gardee en cache par NBrightBuy — la
  page temoin peut encore porter le texte d'avant apres la pose — un CINQUIEME champ, | DIFFERE, et
  un texte avant different du texte apres :
    <memes 4 champs> | <page temoin> | <texte avant> | <texte apres> | DIFFERE
  La declaration n'est acceptee que pour un .cshtml. Pendant la pose, la page temoin doit repondre
  200 et porter le texte d'avant OU celui d'apres : l'outil ne juge pas la page, ecrit TEMOIN
  DIFFERE au journal et ne remet pas les fichiers. Page non 200 ou sans l'un des deux textes : c'est
  un ecart, le lot est remis par copie comme pour tout gabarit. Le jugement appartient au mode
  temoin --attendu cible, qui reste strict (texte apres present, texte avant absent) et se joue
  apres le recyclage du pool ; tant que la sortie reste en cache, check et temoin signalent l'ecart.
  La ligne LOT du journal compte les temoins differes ("differe": n ; verdict « OK, n temoin(s)
  differe(s) ») et la derniere ligne de la sortie dit la reserve en clair (W2-111).

LES IDENTIFIANTS D'UNE LISTE : les colonnes portent des sha256 (64 hexadecimaux). Dans les
  commentaires, un identifiant est nomme par son espace de noms — « id git (SHA-1) du blob », « id
  git du commit », « sha256 » — jamais par un prefixe seul : l'id git d'un blob et le sha256 de ses
  octets sont deux nombres differents pour un meme fichier (W2-111, P3-1 de la revue de #2760).
  Une liste dont un commentaire change apres une pose n'a plus l'empreinte de son manifeste :
  `retour` la refuse (GARDE retour-manifeste-liste) ; lui donner la liste du commit de la pose
  (git show <commit>:tools/<liste>), jamais une liste reecrite.

LE JOURNAL (une ligne JSON par geste) : RESERVE, POSE (une par fichier : verdict OK, INCHANGE ou TEMOIN
  DIFFERE — chaque ligne porte SA reserve), LOT (verdict, poses, differe, inchange), RETOUR. Un verdict
  LOT « OK » sans reserve etablit que chaque fichier pose est relu (disque = cible) et conforme par
  HTTP ; « OK, n temoin(s) differe(s) » etablit la meme chose et dit ce qu'il n'etablit pas : n pages
  temoins n'ont pas ete jugees.

L'AUTORISATION (JSON, en ligne ou @fichier ; ecrite depuis le commentaire du feu vert d'ai-01) :
    {"lane": "myia-web2", "par": "ai-01", "feu_vert": "<adresse du commentaire>",
     "liste": "<sha256 de la liste>", "commit": "<commit cible, 40 hex>",
     "blob": "<blob de l'outil, 40 hex>",
     "fenetre": {"debut": "<ISO 8601>", "fin": "<ISO 8601>"}}

CE QUE L'OUTIL REFUSE (rien n'est ecrit sur l'arbre servi, exit 2) : liste mal formee ; liste
d'une autre empreinte que celle de l'autorisation ; chemin interdit (web.config, *.config,
*.asax, *.dll, *.exe, bin, App_Code, App_GlobalResources, App_Browsers, App_WebReferences : ils
recyclent l'application ou relevent d'un autre instrument) ; cible absente du commit nomme, d'une
autre empreinte que la liste, ou changee depuis par un commit de origin/master ; blob de l'outil
execute ou de l'outil sur origin/master different de l'epingle (l'outil est fusionne APRES le
commit des cibles) ; autorisation incomplete ; --go absent ; lane et siege ; hors fenetre (00:00-05:00Z ET fenetre du
feu vert) ; taille du web.config servi differente de l'epingle (taille lue, contenu jamais lu) ;
dossier de sauvegarde non vide, dans un depot ou sous l'arbre servi ; fichier servi absent, lecture
seule, atteint par un lien, d'une autre empreinte que la liste ; lot a moitie pose ; HTTP different
du disque avant la pose ; droits illisibles ; sauvegarde relue differente du servi ; manifeste
relu different ; journal deja present.

CE QU'IL FAIT (pose) : le check complet, puis COPIE des originaux + manifeste relu + journal
reserve AVANT la premiere ecriture, puis fichier par fichier : relecture du servi, ecriture EN
PLACE (meme fichier : memes droits, meme proprietaire ; jamais de fichier temporaire renomme),
relecture (disque = cible), droits avant/apres, HTTP = disque (6 essais).
Fichier non rendu (.ascx/.cshtml/.cs) : son adresse repond 404, corps non encode, et JAMAIS son
source, avant et apres (un corps encode est un ecart a lui seul : compresse, un source publie y
serait illisible par octets) ; sa page temoin repond 200, texte avant avant la pose, texte apres
apres. Aucun essai differe apres l'ecriture : le premier ecart declenche le retour par copie.
Cas INCHANGE (fichier .cs) : sa page temoin repond 200 et porte le meme texte avant et apres la pose ;
si le texte disparait ou si la page cesse de repondre 200, le lot est remis par copie. Sa ligne
porte le libelle INCHANGE, au journal et sur la sortie (W2-111).
Cas DIFFERE (fichier .cshtml) : en pose, sa page temoin doit repondre 200 et porter le texte d'avant
OU celui d'apres (la sortie du gabarit peut rester en cache chez le module) ; verdict journal
TEMOIN DIFFERE, aucun retour par copie. Page non 200 ou sans l'un des deux textes : ecart, retour
par copie comme pour tout gabarit. Le mode temoin --attendu cible reste strict et juge.
La ligne LOT du journal compte les temoins differes ("differe": n, verdict « OK, n temoin(s)
differe(s) ») et la derniere ligne de la sortie porte la reserve en clair (W2-111).

APRES LE DEBUT D'UNE ECRITURE : servi modifie, ecriture en erreur, disque different de la cible,
HTTP non 200, adresse non rendue non 404 ou qui publie le source, page temoin en ecart -> les
fichiers deja poses sont remis par copie et RELUS : exit 3 (remise verifiee) ou 5 (non verifiee).
Deux arrets ne remettent rien, le disque etant la cible : droits changes, HTTP rendu illisible ou
qui porte encore les anciens octets apres 6 essais (temoin de cache) : exit 4. Un fichier non rendu
ne prend jamais l'arret 4 : sa page temoin illisible ou stale provoque aussi le retour par copie.

Modes :
  verifier   hors ligne : liste, cibles au commit, outil et autorisation ; dit le sha256 a nommer
  check      lecture seule : verifier + etat de chaque fichier servi (disque, droits, HTTP)
  pose       ecrit ; --go --lane --autorisation --bacas --webconfig-size requis
  temoin     lecture seule : etat du lot sur disque et par HTTP (--attendu servi|cible)
  retour     remet les originaux depuis --bacas, sans autorisation ni fenetre (--go --lane requis)

Usage :
  2438-w289-pose-liste.py verifier --liste F --depot R [--commit C | --autorisation A]
  2438-w289-pose-liste.py check    --liste F --depot R --servi S [--commit C | --autorisation A]
  2438-w289-pose-liste.py pose     --liste F --depot R --servi S --commit C --autorisation A
                                    --bacas D --webconfig-size N --go --lane myia-web2
  2438-w289-pose-liste.py temoin   --liste F --servi S [--attendu servi|cible]
  2438-w289-pose-liste.py retour   --liste F --servi S --bacas D --go --lane myia-web2
"""
import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, namedtuple

LANE = "myia-web2"
BASE = "https://www.argumentum.games/"
UA = "web2-w289"
REF = "origin/master"
FENETRE = (0, 5)                  # heures UTC : une pose n'a lieu qu'entre 00:00 et 05:00Z
ESSAIS_HTTP = 6
PAUSE_HTTP = 15
NOM_MANIFESTE = "manifeste.json"
NOM_JOURNAL = "journal.jsonl"
CHEMIN_OUTIL = "tools/" + os.path.basename(__file__)
REFUS_NOMS = frozenset(("bin", "app_code", "app_globalresources", "app_browsers", "app_webreferences"))
REFUS_EXTENSIONS = (".config", ".asax", ".dll", ".exe")
NON_RENDUS = (".ascx", ".cshtml", ".cs")
INCHANGE = "INCHANGE"                      # declaration : la page temoin ne change pas (W2-97, .cs seul)
DIFFERE = "DIFFERE"                        # declaration : sortie en cache, page temoin non jugee en pose (W2-110, .cshtml seul)
VERDICT_DIFFERE = "TEMOIN DIFFERE"         # verdict d'une ligne POSE dont la page temoin n'a pas ete jugee
RE_SHA256 = re.compile(r"^[0-9a-f]{64}$")
RE_OID = re.compile(r"^[0-9a-f]{40}$")
RE_FEU_VERT = re.compile(
    r"^https://github\.com/ArgumentumGames/Argumentum/(?:issues|pull)/\d+#issuecomment-\d+$")
FILE_ATTRIBUTE_READONLY = 0x1
FILE_ATTRIBUTE_REPARSE_POINT = 0x400

Entree = namedtuple("Entree", "servi depot servi_sha cible_sha temoin avant apres statique differe")


class Arret(Exception):
    """Un arret nomme. Code 2 : rien n'a ete ecrit sur l'arbre servi."""
    def __init__(self, message, code=2):
        Exception.__init__(self, message)
        self.message, self.code = message, code


class Ecart(Exception):
    """Un ecart sur le fichier en cours : le lot pose est remis par copie.
    `ecrit` : une ecriture a commence sur ce fichier (il est remis lui aussi)."""
    def __init__(self, cause, ecrit):
        Exception.__init__(self, cause)
        self.cause, self.ecrit = cause, ecrit


def die(message, code=2):
    raise Arret(message, code)


def verdict_pose(e):
    """Verdict de la ligne d'UN fichier pose, au journal et sur la sortie : OK, INCHANGE ou TEMOIN DIFFERE.

    Chaque ligne porte SA reserve (W2-111) : un meme « OK » sur les trois cas laissait croire qu'une
    page temoin qui ne bouge pas (INCHANGE) avait ete jugee comme les autres."""
    if e.differe:
        return VERDICT_DIFFERE
    if e.statique:
        return INCHANGE
    return "OK"


def compte_lot(poses):
    """La ligne LOT du journal : verdict et comptes de ce que le lot n'etablit pas (W2-111).

    Sans temoin differe, le verdict est « OK » et les comptes nuls. Avec n temoins differes, il lit
    « OK, n temoin(s) differe(s) » : la ligne LOT disait « OK » avec ou sans eux, et la reserve ne
    vivait que sur les lignes POSE (P2-2 de la revue de #2760)."""
    differe = sum(1 for e in poses if e.differe)
    inchange = sum(1 for e in poses if e.statique)
    verdict = "OK" if not differe else "OK, %d temoin(s) differe(s)" % differe
    return {"verdict": verdict, "differe": differe, "inchange": inchange}


def reserves_lot(poses):
    """Les reserves du lot, en clair, pour la derniere ligne de la sortie : ce que la pose n'etablit pas."""
    reserves = []
    if any(e.differe for e in poses):
        reserves.append("RESERVE : temoin differe = la page temoin etait encore en cache, elle n'a PAS ete "
                        "jugee ; la juger par temoin --attendu cible apres recyclage du pool")
    if any(e.statique for e in poses):
        reserves.append("RESERVE : temoin INCHANGE = la page temoin n'a pas bouge ; elle ne prouve ni que le "
                        "service est rendu ni que l'appel est atteint")
    return "".join(" ; " + reserve for reserve in reserves)


# ------------------------------------------------------------------ ce que le banc remplace
def maintenant():
    return datetime.datetime.now(datetime.timezone.utc)


def hote():
    return socket.gethostname().strip().lower()


def sommeil(secondes):
    time.sleep(secondes)


def attributs(chemin):
    """Attributs Windows du chemin, lien non resolu ; 0 hors Windows ou chemin absent."""
    try:
        return getattr(os.lstat(chemin), "st_file_attributes", 0)
    except OSError:
        return 0


def acl(chemin):
    """Sortie d'icacls sans sa premiere ligne (le chemin) ; None si la commande echoue ou ne rend rien."""
    try:
        p = subprocess.run(["icacls", chemin], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        return None
    if p.returncode != 0:
        return None
    codec = "mbcs" if os.name == "nt" else "utf-8"
    lignes = [ln.strip() for ln in p.stdout.decode(codec, errors="replace").splitlines() if ln.strip()]
    return "\n".join(lignes[1:]) or None


def sddl(chemin):
    p = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Acl -LiteralPath '%s').Sddl" % chemin.replace("'", "''")],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    sortie = p.stdout.decode(errors="replace").strip()
    return sortie if p.returncode == 0 and sortie else None


def http(adresse):
    """(statut, en-tetes, octets). Jamais d'exception : statut 0 = illisible (reseau, DNS, delai)."""
    requete = urllib.request.Request(adresse, headers={
        "Accept-Encoding": "identity", "Cache-Control": "no-cache", "Pragma": "no-cache",
        "User-Agent": UA})
    try:
        with urllib.request.urlopen(requete, timeout=180) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""
    except Exception as e:  # reseau, DNS, delai : jamais une exception nue au milieu d'un geste
        return 0, {"X-W289-Erreur": (type(e).__name__ + ": " + str(e))[:120]}, b""


def write_in_place(dest, donnees):
    """Ecriture EN PLACE : meme fichier, donc memes ACE heritees et meme proprietaire.
    Jamais de fichier temporaire renomme, jamais de remplacement."""
    with open(dest, "r+b") as f:
        f.write(donnees)
        f.truncate(len(donnees))
        f.flush()
        os.fsync(f.fileno())


# ------------------------------------------------------------------ mesures
def sha(donnees):
    return hashlib.sha256(donnees).hexdigest()


def oid_blob(donnees):
    """Identifiant git d'un blob, calcule sur ses octets."""
    return hashlib.sha1(b"blob %d\0" % len(donnees) + donnees).hexdigest()


def lit(chemin):
    """Octets d'un fichier, None s'il est absent."""
    try:
        with open(chemin, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


def iso(instant_):
    return instant_.strftime("%Y-%m-%dT%H:%M:%SZ")


def libelle_http(statut, en_tetes):
    if statut:
        return "HTTP %d" % statut
    return "HTTP illisible (%s)" % en_tetes.get("X-W289-Erreur", "erreur")


def url_de(chemin):
    return BASE + "/".join(urllib.parse.quote(seg) for seg in chemin.split("/"))


def chemin_servi(racine, servi):
    return os.path.join(racine, *servi.split("/"))


def sous(chemin, racine):
    a = os.path.normcase(os.path.realpath(chemin))
    b = os.path.normcase(os.path.realpath(racine))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def dans_git(chemin):
    p = os.path.abspath(chemin)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return True
        parent = os.path.dirname(p)
        if parent == p:
            return False
        p = parent


def droits(chemin):
    return {"icacls": acl(chemin), "sddl": sddl(chemin)}


def droits_lisibles(d):
    """Les deux lectures ont reussi : un controle vide n'est jamais un verdict."""
    return bool(d["icacls"]) and d["sddl"] is not None


# ------------------------------------------------------------------ la liste
def chemin_valide(chemin):
    """Relatif, segments POSIX non vides, ni `.` ni `..`, sans separateur inverse ni deux-points."""
    if not chemin or chemin != chemin.strip() or any(ord(c) < 32 for c in chemin):
        return False
    if chemin.startswith("/") or any(c in chemin for c in "\\:?#*"):
        return False
    return all(seg not in ("", ".", "..") for seg in chemin.split("/"))


def chemin_interdit(chemin):
    """Vrai si poser ce fichier recyclerait l'application ou sort du perimetre de cet outil."""
    nom = chemin.rsplit("/", 1)[-1].lower()
    return nom.endswith(REFUS_EXTENSIONS) or any(seg.lower() in REFUS_NOMS for seg in chemin.split("/")[:-1])


def non_rendu(chemin):
    return chemin.lower().endswith(NON_RENDUS)


def page_temoin_valide(page):
    """Adresse strictement relative au site, sans requete, fragment, identifiant ni parent."""
    if not isinstance(page, str) or not page.startswith("/") or page.startswith("//"):
        return False
    segments = page[1:].rstrip("/").split("/")
    return (bool(page[1:].rstrip("/")) and not page.endswith("//")
            and not any(c in page for c in "\\?#@:") and all(32 <= ord(c) < 127 for c in page)
            and all(seg not in ("", ".", "..") for seg in segments))


def parse_temoin(numero, corps, champs):
    """Surcharge d'une ligne non rendue : page temoin | texte avant | texte apres, sur la meme ligne.

    Reduit `champs` aux quatre premiers champs. Rend (page, avant, apres, statique, differe), ou
    (None, None, None, False, False) pour un fichier rendu. `statique` dit que la page temoin ne
    change pas : la ligne porte alors un cinquieme champ, INCHANGE, et un seul texte pour avant et
    apres. `differe` dit que la sortie du gabarit peut rester en cache chez le module : la ligne
    porte alors le cinquieme champ DIFFERE, reserve a un .cshtml.
    Un fichier non rendu porte son extension en minuscules dans le chemin servi."""
    surcharge = "|" in corps
    inchange, differe = False, False
    if surcharge:
        parties = [partie.strip() for partie in corps.split("|")]
        if len(parties) not in (4, 5) or not all(parties):   # GARDE liste-temoin-forme
            die("liste ligne %d : quatre champs puis page temoin | texte avant | texte apres [| %s | %s] ; "
                "quatre separateurs au plus, aucun champ vide, et aucun « | » dans un texte"
                % (numero, INCHANGE, DIFFERE))
        champs[:] = parties[0].split()
        if len(champs) != 4:                                 # GARDE liste-forme-non-rendu
            die("liste ligne %d : %d champ(s) avant le premier |, 4 attendus" % (numero, len(champs)))
        if len(parties) == 5 and parties[4] not in (INCHANGE, DIFFERE):   # GARDE liste-temoin-declaration
            die("liste ligne %d : declaration inconnue %r : les seules declarations acceptees sont %s et %s"
                % (numero, parties[4], INCHANGE, DIFFERE))
        inchange = len(parties) == 5 and parties[4] == INCHANGE
        differe = len(parties) == 5 and parties[4] == DIFFERE
    if non_rendu(champs[0]) != non_rendu(champs[3]):           # GARDE liste-temoin-type
        die("liste ligne %d : chemin de depot et chemin servi de types differents (rendu / non rendu)" % numero)
    if non_rendu(champs[3]) and not champs[3].endswith(NON_RENDUS):   # GARDE liste-temoin-casse
        die("liste ligne %d : fichier non rendu : l'extension du chemin servi s'ecrit en minuscules (%s)"
            % (numero, champs[3].rsplit("/", 1)[-1]))
    if not non_rendu(champs[3]) and (surcharge or len(champs) != 4):   # GARDE liste-temoin-sur-rendu
        die("liste ligne %d : un fichier rendu porte exactement 4 champs (chemin depot, sha256 servi, "
            "sha256 cible, chemin servi)" % numero)
    if not surcharge:
        if non_rendu(champs[3]):                             # GARDE liste-temoin-obligatoire
            die("liste ligne %d : fichier non rendu (.ascx/.cshtml/.cs) : page temoin | texte avant | "
                "texte apres obligatoires" % numero)
        return None, None, None, False, False
    page, avant, apres = parties[1:4]
    if not page_temoin_valide(page):                          # GARDE liste-temoin-page
        die("liste ligne %d : page temoin : chemin absolu sur le site attendu, sans requete, "
            "fragment, parent ni caractere de controle" % numero)
    if inchange and not champs[3].endswith(".cs"):            # GARDE liste-temoin-inchange
        die("liste ligne %d : la declaration %s n'est acceptee que pour un fichier .cs" % (numero, INCHANGE))
    if differe and not champs[3].endswith(".cshtml"):         # GARDE liste-temoin-differe
        die("liste ligne %d : la declaration %s n'est acceptee que pour un fichier .cshtml" % (numero, DIFFERE))
    if inchange and avant != apres:                          # GARDE liste-temoin-inchange-textes
        die("liste ligne %d : declaration %s : le texte avant et le texte apres doivent etre identiques"
            % (numero, INCHANGE))
    if avant == apres and not inchange:                       # GARDE liste-temoin-textes
        die("liste ligne %d : textes avant et apres identiques : le temoin ne discrimine pas" % numero)
    return page, avant, apres, inchange, differe


def parse_liste(octets):
    try:
        texte = octets.decode("utf-8")
    except UnicodeDecodeError:
        texte = None
    if texte is None:                                        # GARDE liste-encodage
        die("liste : pas de l'UTF-8")
    if texte.startswith("\ufeff"):                           # GARDE liste-bom
        die("liste : marque d'encodage (BOM) en tete")
    entrees = []
    for numero, ligne in enumerate(texte.split("\n"), 1):
        corps = ligne.strip()
        if not corps or corps.startswith("#"):
            continue
        champs = corps.split()
        if len(champs) < 4:                                   # GARDE liste-forme
            die("liste ligne %d : %d champ(s), 4 attendus (chemin depot, sha256 servi, sha256 cible, "
                "chemin servi)" % (numero, len(champs)))
        page, avant, apres, statique, differe = parse_temoin(numero, corps, champs)
        depot, servi_sha, cible_sha, servi = champs[:4]
        if not RE_SHA256.match(servi_sha) or not RE_SHA256.match(cible_sha):   # GARDE liste-sha256
            die("liste ligne %d : sha256 mal forme (64 caracteres hexadecimaux minuscules)" % numero)
        if not chemin_valide(depot):                         # GARDE liste-chemin-depot
            die("liste ligne %d : chemin de depot invalide : %r" % (numero, depot))
        if not chemin_valide(servi):                         # GARDE liste-chemin-servi
            die("liste ligne %d : chemin servi invalide : %r" % (numero, servi))
        if chemin_interdit(depot) or chemin_interdit(servi):   # GARDE liste-chemin-interdit
            die("liste ligne %d : chemin interdit (web.config, *.config, *.asax, *.dll, *.exe, bin, "
                "App_Code, App_GlobalResources, App_Browsers, App_WebReferences) : %r" % (numero, servi))
        if servi_sha == cible_sha:                           # GARDE liste-sans-effet
            die("liste ligne %d : sha256 servi = sha256 cible : ligne sans effet" % numero)
        entrees.append(Entree(servi, depot, servi_sha, cible_sha, page, avant, apres, statique, differe))
    if not entrees:                                          # GARDE liste-vide
        die("liste : aucune ligne")
    if len({e.servi.lower() for e in entrees}) != len(entrees):   # GARDE liste-doublon-servi
        die("liste : chemin servi en double")
    if len({e.depot for e in entrees}) != len(entrees):      # GARDE liste-doublon-depot
        die("liste : chemin de depot en double")
    return entrees


def charge_liste(chemin):
    """(octets LF, entrees). Le sha256 des octets LF est celui du blob git."""
    brut = lit(chemin)
    if brut is None:                                         # GARDE liste-absente
        die("liste absente : %s" % os.path.basename(chemin))
    octets = brut.replace(b"\r\n", b"\n")
    return octets, parse_liste(octets)


# ------------------------------------------------------------------ depôt git
def git(depot, *args, binary=False):
    p = subprocess.run(["git", "-C", depot] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise Arret("git %s : %s" % (" ".join(args[:3]), p.stderr.decode(errors="replace")[:200]))
    return p.stdout if binary else p.stdout.decode("utf-8", errors="replace").strip()


def verifie_cibles(depot, commit, entrees):
    """Rend {chemin servi : octets cible} lus au commit nomme, apres controle. Aucune ecriture."""
    p = subprocess.run(["git", "-C", depot, "merge-base", "--is-ancestor", commit, REF],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:                                    # GARDE commit-hors-master
        die("commit cible %s absent de %s" % (commit[:8], REF))
    cibles = {}
    for e in entrees:
        try:
            cible = git(depot, "cat-file", "blob", "%s:%s" % (commit, e.depot), binary=True)
        except Arret:
            cible = None
        if cible is None:                                    # GARDE cible-absente
            die("cible absente du commit %s : %s" % (commit[:8], e.depot))
        if sha(cible) != e.cible_sha:                        # GARDE cible-empreinte
            die("cible %s : sha256 different de la liste pour %s" % (sha(cible)[:12], e.depot))
        sur_master = git(depot, "rev-parse", "%s:%s" % (REF, e.depot))
        au_commit = git(depot, "rev-parse", "%s:%s" % (commit, e.depot))
        if sur_master != au_commit:                           # GARDE cible-perimee
            die("cible perimee : %s porte un autre blob pour %s depuis %s" % (REF, e.depot, commit[:8]))
        cibles[e.servi] = cible
    return cibles


def verifie_outil(depot, blob_epingle):
    """Le blob epingle est celui que origin/master porte au chemin de l'outil ET celui de l'outil
    execute. L'outil est fusionne APRES le commit des cibles : il n'a pas a y exister."""
    try:
        sur_master = git(depot, "rev-parse", "%s:%s" % (REF, CHEMIN_OUTIL))
    except Arret:
        sur_master = None
    if sur_master is None:                                   # GARDE outil-absent-master
        die("%s absent de %s" % (CHEMIN_OUTIL, REF))
    if blob_epingle != sur_master:                           # GARDE outil-blob-master
        die("blob de l'outil sur %s (%s) different de l'epingle (%s)" % (REF, sur_master[:8], blob_epingle[:8]))
    bruts = lit(os.path.abspath(__file__))
    executes = (oid_blob(bruts.replace(b"\r\n", b"\n")), oid_blob(bruts))
    if blob_epingle not in executes:                         # GARDE outil-blob-execute
        die("blob de l'outil execute (%s) different de l'epingle (%s)" % (executes[0][:8], blob_epingle[:8]))


# ------------------------------------------------------------------ autorisation
def instant(texte):
    """Instant UTC d'une date ISO 8601 (Z ou decalage accepte) ; None si absent, mal forme ou sans fuseau."""
    if not isinstance(texte, str) or not texte.strip():
        return None
    try:
        valeur = datetime.datetime.fromisoformat(texte.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if valeur.tzinfo is None:
        return None
    return valeur.astimezone(datetime.timezone.utc)


def charge_autorisation(valeur):
    """JSON en ligne ou @fichier ; None si absent ; {'erreur': ...} s'il est illisible."""
    if not valeur:
        return None
    try:
        if valeur.startswith("@"):
            with open(valeur[1:], encoding="utf-8-sig") as f:
                valeur = f.read()
        return json.loads(valeur)
    except (OSError, ValueError) as e:
        return {"erreur": (type(e).__name__ + ": " + str(e))[:120]}


def garde_autorisation(doc, liste_sha, commit):
    """Rend les ecarts ; vide = l'autorisation nomme CETTE liste, CE commit, CET outil, UNE fenetre."""
    if not isinstance(doc, dict) or "erreur" in doc:         # GARDE autorisation-illisible
        die("autorisation : objet JSON attendu (%s)" % (
            doc.get("erreur") if isinstance(doc, dict) else "lu : %r" % (doc,)))
    ecarts = []
    if doc.get("lane") != LANE:                              # GARDE autorisation-lane
        ecarts.append("autorisation.lane : %r lu, %r attendu" % (doc.get("lane"), LANE))
    if doc.get("par") != "ai-01":                            # GARDE autorisation-par
        ecarts.append("autorisation.par : %r lu, 'ai-01' attendu" % (doc.get("par"),))
    if not RE_FEU_VERT.match(doc.get("feu_vert") or ""):    # GARDE autorisation-feu-vert
        ecarts.append("autorisation.feu_vert : adresse d'un commentaire de l'issue attendue")
    if doc.get("liste") != liste_sha:                        # GARDE autorisation-liste
        ecarts.append("autorisation.liste : la liste lue n'est pas celle que le feu vert nomme")
    if doc.get("commit") != commit:                          # GARDE autorisation-commit
        ecarts.append("autorisation.commit : %r lu, %r donne" % (doc.get("commit"), commit))
    if not RE_OID.match(doc.get("blob") or ""):              # GARDE autorisation-blob
        ecarts.append("autorisation.blob : identifiant de blob git (40 hex) attendu")
    fenetre = doc.get("fenetre") if isinstance(doc.get("fenetre"), dict) else {}
    debut, fin = instant(fenetre.get("debut")), instant(fenetre.get("fin"))
    if debut is None or fin is None or fin <= debut:        # GARDE autorisation-fenetre
        ecarts.append("autorisation.fenetre : debut et fin (ISO 8601, fuseau horaire) attendus")
    return ecarts


def garde_fenetre_feu_vert(doc, now):
    """Vrai si l'heure UTC courante est dans la fenetre du feu vert (forme deja verifiee)."""
    fenetre = doc.get("fenetre") or {}
    debut, fin = instant(fenetre.get("debut")), instant(fenetre.get("fin"))
    return debut is not None and fin is not None and debut <= now < fin


# ------------------------------------------------------------------ arbre servi
def lecture_seule(chemin):
    return bool(attributs(chemin) & FILE_ATTRIBUTE_READONLY)


def est_lien(chemin):
    return bool(attributs(chemin) & FILE_ATTRIBUTE_REPARSE_POINT)


def lien_dans_chemin(racine, servi):
    """Vrai si le fichier servi ou l'un de ses dossiers sous la racine servie est un lien (jonction,
    lien symbolique) : l'ecriture en place sortirait de l'arbre servi."""
    dossier = racine
    for seg in servi.split("/")[:-1]:
        dossier = os.path.join(dossier, seg)
        if est_lien(dossier):
            return True
    return est_lien(chemin_servi(racine, servi))


def etat_fichier(racine, e):
    """Lecture seule : dest, octets, sha256, etat (SERVI, CIBLE ou AUTRE), ecarts."""
    dest = chemin_servi(racine, e.servi)
    etat = {"dest": dest, "octets": b"", "sha256": "", "o": 0, "etat": "AUTRE", "ecarts": []}
    if not os.path.isfile(dest):                             # GARDE servi-absent
        etat["ecarts"].append("fichier servi absent")
        return etat
    if lien_dans_chemin(racine, e.servi):                    # GARDE servi-lien
        etat["ecarts"].append("lien symbolique ou jonction dans le chemin servi")
        return etat
    brut = lit(dest) or b""
    empreinte = sha(brut)
    etat.update({"octets": brut, "sha256": empreinte, "o": len(brut),
                 "etat": "SERVI" if empreinte == e.servi_sha else "CIBLE" if empreinte == e.cible_sha else "AUTRE"})
    if lecture_seule(dest):                                  # GARDE servi-lecture-seule
        etat["ecarts"].append("attribut lecture seule sur le fichier servi")
    return etat


def controle_http(adresse, attendu):
    """(libelle, ecarts) : HTTP = disque ? Statut 200, corps identique octet pour octet, non encode."""
    statut, en_tetes, corps = http(adresse)
    ecarts = []
    if statut != 200:                                        # GARDE http-statut
        ecarts.append(libelle_http(statut, en_tetes))
    elif sha(corps) != sha(attendu):                         # GARDE http-corps
        ecarts.append("HTTP != disque (%d o, %s)" % (len(corps), sha(corps)[:12]))
    encodage = en_tetes.get("Content-Encoding")
    if encodage not in (None, "identity"):                   # GARDE http-encodage
        ecarts.append("corps HTTP encode %s" % encodage)
    return "%s %d/%s" % (libelle_http(statut, en_tetes), len(corps), sha(corps)[:12]), ecarts


def url_temoin(page):
    return BASE + "/".join(urllib.parse.quote(seg) for seg in page[1:].split("/"))


def controle_non_rendu(e, octets, cible=None, apres=False):
    """Un fichier non rendu repond 404, corps non encode, et ne publie ni l'ancien ni le nouveau source.

    Un corps encode est un ecart a lui seul : compresse, un source publie y echappe au controle par octets."""
    statut, en_tetes, corps = http(url_de(e.servi))
    ecarts = []
    encodage = en_tetes.get("Content-Encoding")
    if encodage not in (None, "identity"):                   # GARDE non-rendu-encodage
        ecarts.append("adresse d'un fichier non rendu : corps HTTP encode %s" % encodage)
    source_publie = any(source and (sha(corps) == sha(source) or source in corps)
                        for source in (octets, cible))
    if apres and statut != 404:                              # GARDE non-rendu-apres-statut
        ecarts.append("%s apres la pose : adresse d'un fichier non rendu, HTTP 404 attendu" % (
            libelle_http(statut, en_tetes)))
    if not apres and statut != 404:                          # GARDE non-rendu-statut
        ecarts.append("%s : adresse d'un fichier non rendu, HTTP 404 attendu" % libelle_http(statut, en_tetes))
    if apres and source_publie:                              # GARDE non-rendu-apres-source
        ecarts.append("source du fichier non rendu publie par HTTP apres la pose")
    if not apres and source_publie:                          # GARDE non-rendu-source
        ecarts.append("source du fichier non rendu publie par HTTP")
    return "HTTP %d %d/%s (non rendu)" % (statut, len(corps), sha(corps)[:12]), ecarts


def texte_decode(texte):
    """Le texte tel que le navigateur le lit : les entites HTML sont resolues.

    Une page servie encode les caracteres accentues : « boite » y parait « bo&#238;te ». Comparer le
    litteral attendu au seul corps BRUT declare un ecart sur une page conforme ; apres la pose, ce
    meme ecart fait retourner une pose CORRECTE par copie (garde temoin-apres-texte).
    Un seul decodage (W2-101, W2-111) : une page encodee DEUX fois — source « Cr&amp;#233;dits », que le
    visiteur lit « Cr&#233;dits » en toutes lettres — n'est pas la page attendue et reste un ecart.
    html.unescape ne leve rien sur une chaine : le `except` qui l'entourait etait une branche morte
    (W2-111, H3)."""
    return html.unescape(texte)


def present(litteral, texte, rendu):
    """Le litteral est-il porte par la page : dans le corps brut, ou dans le rendu decode ?

    Le brut d'abord : quand il porte le litteral, le rendu ne change rien au resultat ; le decode
    ne sert que lorsque le brut ne le porte pas. Un litteral ecrit dans la liste AVEC son entite
    (« bo&#238;te ») n'est trouve que dans le brut : le rendu decode dit « boîte » (W2-111, H1)."""
    return litteral in texte or litteral in rendu


def controle_temoin(e, phase, strict=True):
    """Page temoin : HTTP 200, corps non encode et decodable, texte attendu present, l'autre absent.

    Cas INCHANGE (e.statique) : avant et apres sont le meme litteral ; la page doit repondre 200 et
    le porter dans les deux phases. Les deux controles « l'autre texte » n'ont pas de sens ici.
    Cas DIFFERE (e.differe) : la sortie du gabarit peut rester en cache chez le module. En pose
    (strict=False, phase APRES), la page doit repondre 200 et porter le texte d'avant OU celui
    d'apres ; le mode temoin (strict) exige, lui, le texte APRES present et l'ancien absent."""
    statut, en_tetes, corps = http(url_temoin(e.temoin))
    ecarts, avant = [], phase == "AVANT"
    if avant and statut != 200:                              # GARDE temoin-avant-statut
        ecarts.append("page temoin %s avant la pose" % libelle_http(statut, en_tetes))
    if not avant and statut != 200:                          # GARDE temoin-apres-statut
        ecarts.append("page temoin %s apres la pose" % libelle_http(statut, en_tetes))
    encodage = en_tetes.get("Content-Encoding")
    charset = en_tetes.get_content_charset() if hasattr(en_tetes, "get_content_charset") else None
    try:
        texte = corps.decode(charset or "utf-8", errors="strict")
    except (UnicodeDecodeError, LookupError):
        texte = ""
        encodage = encodage or "charset illisible"
    if avant and encodage not in (None, "identity"):         # GARDE temoin-avant-encodage
        ecarts.append("page temoin : corps HTTP encode ou charset illisible (%s)" % encodage)
    if not avant and encodage not in (None, "identity"):     # GARDE temoin-apres-encodage
        ecarts.append("page temoin : corps HTTP encode ou charset illisible (%s)" % encodage)
    attendu, autre = (e.avant, e.apres) if avant else (e.apres, e.avant)
    rendu = texte_decode(texte)
    if e.differe and not strict and not avant:
        if statut == 200 and not (present(e.avant, texte, rendu) or present(e.apres, texte, rendu)):   # GARDE temoin-differe-texte
            ecarts.append("page temoin : texte AVANT ou APRES attendu (TEMOIN DIFFERE)")
        return "PAGE HTTP %d, texte avant ou apres (TEMOIN DIFFERE)" % statut, ecarts
    if avant and not present(attendu, texte, rendu):         # GARDE temoin-avant-texte
        ecarts.append("page temoin : texte AVANT absent")
    if not avant and not present(attendu, texte, rendu):     # GARDE temoin-apres-texte
        ecarts.append("page temoin : texte INCHANGE absent apres la pose" if e.statique
                      else "page temoin : texte APRES absent")
    if avant and present(autre, texte, rendu) and not e.statique:   # GARDE temoin-avant-neuf
        ecarts.append("page temoin : texte APRES deja present avant la pose")
    if not avant and present(autre, texte, rendu) and not e.statique:   # GARDE temoin-apres-ancien
        ecarts.append("page temoin : texte AVANT encore present apres la pose")
    return "PAGE HTTP %d, texte %s" % (statut, "AVANT" if avant else "APRES"), ecarts


def controle_fichier(e, f, cible=None, attendu=None, strict=True):
    """HTTP adapte au type : = disque pour un fichier rendu ; 404 + page temoin sinon."""
    if not non_rendu(e.servi):
        return controle_http(url_de(e.servi), f["octets"])
    libelle, ecarts = controle_non_rendu(e, f["octets"], cible)
    if attendu is not None:
        phase = {"servi": "AVANT", "cible": "APRES"}.get(str(attendu).lower(), str(attendu).upper())
    else:
        phase = "APRES" if f["etat"] == "CIBLE" else "AVANT"
    libelle_page, ecarts_page = controle_temoin(e, phase, strict=strict)
    return "%s ; %s" % (libelle, libelle_page), ecarts + ecarts_page


def verifie_servi(racine, entrees, cibles=None):
    """Lecture seule sur l'arbre servi : etat, droits et HTTP de chaque fichier du lot."""
    etats = {}
    for e in entrees:
        f = etat_fichier(racine, e)
        if not f["ecarts"]:
            f["droits"] = droits(f["dest"])
            if f["etat"] == "AUTRE":                         # GARDE servi-autre
                f["ecarts"].append("empreinte du fichier servi differente de la liste")
            if not droits_lisibles(f["droits"]):            # GARDE droits-illisibles
                f["ecarts"].append("droits illisibles (icacls ou SDDL)")
            f["http"], ecarts_http = controle_fichier(e, f, cibles[e.servi] if cibles else None)
            f["ecarts"] += ecarts_http
        else:
            f["droits"], f["http"] = None, "-"
        etats[e.servi] = f
    return etats


# ------------------------------------------------------------------ dossier de sauvegarde
def garde_bacas(chemin, racine, depot, vide=True):
    """Le dossier des originaux, du manifeste et du journal : hors depot git, hors arbre servi."""
    ecarts = []
    if not chemin:                                           # GARDE bacas-absent
        return ["--bacas absent : aucun dossier de sauvegarde"]
    present = os.path.exists(chemin)
    if present and not os.path.isdir(chemin):                # GARDE bacas-dossier
        ecarts.append("--bacas n'est pas un dossier")
    if vide and present and os.path.isdir(chemin) and os.listdir(chemin):   # GARDE bacas-vide
        ecarts.append("--bacas n'est pas vide : %s" % os.path.basename(chemin))
    if dans_git(chemin):                                     # GARDE bacas-depot
        ecarts.append("--bacas dans un depot git")
    if sous(chemin, racine):                                 # GARDE bacas-servi
        ecarts.append("--bacas sous l'arbre servi")
    return ecarts


def taille_webconfig(racine):
    """Taille du web.config servi, et rien d'autre : son contenu n'est jamais lu."""
    try:
        return os.path.getsize(os.path.join(racine, "web.config"))
    except OSError:
        return -1


def ecrit_json(chemin, objet):
    """Ecrit un JSON par fichier temporaire puis renommage (jamais d'ouverture en ecriture directe)."""
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(objet, f, indent=1, ensure_ascii=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, chemin)


def lit_json(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def reserve_journal(chemin, entete):
    """Cree le journal en mode exclusif AVANT toute ecriture ; un fichier present n'est jamais ecrase."""
    with open(chemin, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entete, ensure_ascii=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def journalise(chemin, ligne):
    """Ajoute une ligne au journal. Un journal devenu illisible ne masque pas le verdict : le dit."""
    try:
        with open(chemin, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(ligne, ensure_ascii=True) + "\n")
    except OSError as e:
        print("JOURNAL: ligne non ecrite (%s) : %s" % ((type(e).__name__ + ": " + str(e))[:80],
                                                       json.dumps(ligne, ensure_ascii=True)))


# ------------------------------------------------------------------ pose d'un fichier
def pose_une(e, racine, cible, chemin_journal):
    """Pose UN fichier. `ecrit` dit si une ecriture a commence sur lui : l'appelant remet le lot."""
    dest = chemin_servi(racine, e.servi)
    disque = lit(dest)
    if disque is None or sha(disque) != e.servi_sha:         # GARDE servi-modifie-avant-ecriture
        raise Ecart("servi modifie entre le check et l'ecriture", ecrit=False)
    avant = droits(dest)
    ligne = {"geste": "POSE", "chemin_servi": e.servi, "avant_o": len(disque), "avant_sha256": e.servi_sha,
             "cible_o": len(cible), "cible_sha256": e.cible_sha}
    try:
        write_in_place(dest, cible)
        apres, erreur = lit(dest), None
    except OSError as err:                                    # une ecriture a commence : le fichier sera remis
        apres, erreur = None, err
    if erreur is not None:                                    # GARDE ecriture-en-erreur
        raise Ecart("ecriture en erreur (%s)" % (type(erreur).__name__ + ": " + str(erreur))[:160], ecrit=True)
    if apres is None or sha(apres) != e.cible_sha:           # GARDE relecture-apres-ecriture
        raise Ecart("disque apres ecriture different de la cible (%s)" % sha(apres or b"")[:12], ecrit=True)
    ligne["apres_o"], ligne["apres_sha256"] = len(apres), sha(apres)
    if droits(dest) != avant:                                # GARDE droits-changes
        journalise(chemin_journal, dict(ligne, verdict="ARRET droits changes"))
        raise Arret("droits changes apres l'ecriture de %s ; disque = cible" % e.servi, 4)
    adresse = url_de(e.servi)
    if non_rendu(e.servi):
        # Un gabarit qui ne compile pas peut rendre toute la page indisponible. Aucune exception ici :
        # quel que soit l'ecart, l'appelant remet ce fichier et ceux deja poses par copie.
        libelle, ecarts = controle_non_rendu(e, disque, cible, apres=True)
        libelle_page, ecarts_page = controle_temoin(e, "APRES", strict=not e.differe)
        ecarts += ecarts_page
        ligne.update({"http": "%s ; %s" % (libelle, libelle_page), "http_essai": 1,
                      "temoin": e.temoin, "ecarts": ecarts})
        if ecarts:                                           # GARDE non-rendu-apres
            journalise(chemin_journal, dict(ligne, verdict="RETOUR : temoin non rendu"))
            raise Ecart("%s : %s — retour par copie" % (e.servi, "; ".join(ecarts)), ecrit=True)
        journalise(chemin_journal, dict(ligne, verdict=verdict_pose(e)))
        return ligne
    statut, en_tetes, corps = http(adresse)
    essai = 1
    while essai < ESSAIS_HTTP and (statut == 0 or (statut == 200 and sha(corps) != e.cible_sha)):
        sommeil(PAUSE_HTTP)
        essai += 1
        statut, en_tetes, corps = http(adresse)
    ligne.update({"http": libelle_http(statut, en_tetes), "http_o": len(corps),
                  "http_sha256": sha(corps), "http_essai": essai})
    if statut != 200 and statut != 0:                        # GARDE http-apres-statut
        raise Ecart("%s apres la pose" % libelle_http(statut, en_tetes), ecrit=True)
    if statut == 0:                                          # GARDE http-apres-illisible
        journalise(chemin_journal, dict(ligne, verdict="ARRET HTTP illisible apres %d essais" % essai))
        raise Arret("HTTP illisible apres la pose de %s (%d essais) ; disque = cible, HTTP non verifie"
                    % (e.servi, essai), 4)
    if sha(corps) != e.cible_sha:                            # GARDE http-apres-corps
        journalise(chemin_journal, dict(ligne, verdict="ARRET HTTP != disque apres %d essais (disque = cible)" % essai))
        raise Arret("HTTP apres la pose de %s porte encore d'autres octets apres %d essais ; disque = cible"
                    % (e.servi, essai), 4)
    journalise(chemin_journal, dict(ligne, verdict="OK"))
    return ligne


def remet_lot(poses, racine, bacas, chemin_journal, cause):
    """Remet par copie les fichiers poses, du dernier au premier, et les RELIT.
    Rend Vrai si chaque fichier pose est remis a son empreinte servie."""
    verifie = True
    for e in reversed(poses):
        dest, sauvegarde = chemin_servi(racine, e.servi), os.path.join(bacas, *e.servi.split("/"))
        ligne = {"geste": "RETOUR", "chemin_servi": e.servi, "cause": cause}
        original = lit(sauvegarde)
        if original is not None and sha(original) == e.servi_sha:
            try:
                write_in_place(dest, original)
                relu = lit(dest) or b""
            except OSError as err:
                ligne["erreur"] = (type(err).__name__ + ": " + str(err))[:120]
                relu = b""
        else:
            ligne["erreur"] = "sauvegarde absente ou differente du servi : non ecrite"
            relu = b""
        ligne["remis"] = sha(relu) == e.servi_sha
        ligne["etat_relu_sha256"] = sha(relu)
        verifie = verifie and ligne["remis"]
        journalise(chemin_journal, ligne)
        print("RETOUR %s : %s" % (e.servi, "remis et relu" if ligne["remis"] else "REMISE NON VERIFIEE"))
    return verifie


# ------------------------------------------------------------------ le check complet
def gardes_ecriture(a, racine, depot, doc, now):
    """Gardes d'une ecriture commitee qui ne dependent pas des fichiers du lot."""
    ecarts = []
    if not a.go:                                             # GARDE go-absent
        ecarts.append("--go absent : aucune pose")
    if a.lane != LANE:                                       # GARDE lane
        ecarts.append("--lane %r : seule la lane %r pose" % (a.lane, LANE))
    if hote() != LANE:                                       # GARDE siege
        ecarts.append("siege %r : la pose se fait depuis %r" % (hote(), LANE))
    if not FENETRE[0] <= now.hour < FENETRE[1]:              # GARDE fenetre-utc
        ecarts.append("hors fenetre %02d:00-%02d:00Z (heure UTC %s)" % (FENETRE[0], FENETRE[1], now.strftime("%H:%M:%S")))
    if not garde_fenetre_feu_vert(doc, now):                 # GARDE feu-vert-fenetre
        fenetre = doc.get("fenetre") or {}
        ecarts.append("hors fenetre du feu vert (%s -> %s), heure UTC %s" % (
            fenetre.get("debut"), fenetre.get("fin"), now.strftime("%Y-%m-%dT%H:%M:%SZ")))
    ecarts += garde_bacas(a.bacas, racine, depot)
    if a.webconfig_size is None:                             # GARDE webconfig-epingle
        ecarts.append("--webconfig-size <octets> requis : taille epinglee du web.config servi")
    else:
        lue = taille_webconfig(racine)
        if lue != a.webconfig_size:                          # GARDE webconfig-taille
            ecarts.append("web.config servi : %d o lus, %d epingles" % (lue, a.webconfig_size))
    return ecarts


def controle(a, poser):
    """Le CHECK complet ; la pose le rejoue tel quel, avant toute ecriture. Rend ce que la pose utilise."""
    if not a.depot:                                          # GARDE option-depot
        die("option requise : --depot <depot git>")
    if not a.servi:                                          # GARDE option-servi
        die("option requise : --servi <racine servie>")
    if poser and not a.autorisation:                         # GARDE option-autorisation
        die("option requise : --autorisation <JSON ou @fichier>")
    depot, racine = os.path.abspath(a.depot), os.path.abspath(a.servi)
    if not os.path.isdir(racine):                            # GARDE servi-racine-absente
        die("arbre servi absent : %s" % os.path.basename(racine))
    if sous(racine, depot) or sous(depot, racine):           # GARDE servi-depot-chevauchent
        die("arbre servi et depot se chevauchent")
    octets, entrees = charge_liste(a.liste)
    liste_sha = sha(octets)
    doc = charge_autorisation(a.autorisation)
    now = maintenant()
    commit = a.commit or (doc.get("commit") if isinstance(doc, dict) and "erreur" not in doc else None)
    if not RE_OID.match(commit or ""):                       # GARDE commit-forme
        die("--commit : 40 caracteres hexadecimaux attendus (lu %r)" % commit)
    blob_outil = None
    if doc is not None:
        ecarts = garde_autorisation(doc, liste_sha, commit)
        if ecarts:                                           # GARDE autorisation
            die("; ".join(ecarts))
        blob_outil = doc.get("blob")
    cibles = verifie_cibles(depot, commit, entrees)
    if blob_outil is not None:
        verifie_outil(depot, blob_outil)
    if poser:
        ecarts = gardes_ecriture(a, racine, depot, doc, now)
        if ecarts:                                           # GARDE ecriture
            die("; ".join(ecarts))
    etats = verifie_servi(racine, entrees, cibles)
    return {"depot": depot, "racine": racine, "entrees": entrees, "liste": a.liste, "liste_sha": liste_sha,
            "commit": commit, "cibles": cibles, "etats": etats, "autorisation": doc, "blob_outil": blob_outil,
            "now": now}


def imprime_etats(p):
    entrees = p["entrees"]
    print("liste %s (sha256 %s) | commit cible %s | outil %s | %d fichier(s)" % (
        os.path.basename(p["liste"]), p["liste_sha"], p["commit"][:8],
        p["blob_outil"][:8] if p["blob_outil"] else "sans epingle (pas d'autorisation)", len(entrees)))
    print("# | chemin servi | servi o/sha12 etat | cible o/sha12 | HTTP o/sha12 | droits | verdict")
    for i, e in enumerate(entrees, 1):
        f, cible = p["etats"][e.servi], p["cibles"][e.servi]
        print("%d | %s | %d/%s %s | %d/%s | %s | %s | %s" % (
            i, e.servi, f["o"], f["sha256"][:12], f["etat"] if not f["ecarts"] else "-", len(cible),
            sha(cible)[:12], f["http"], "lisibles" if f["droits"] and droits_lisibles(f["droits"]) else "-",
            "OK" if not f["ecarts"] else "ECART (%s)" % "; ".join(f["ecarts"])))


# ------------------------------------------------------------------ modes
def mode_verifier(a):
    depot = os.path.abspath(a.depot or "")
    if not a.depot:                                          # GARDE option-depot-verifier
        die("option requise : --depot <depot git>")
    octets, entrees = charge_liste(a.liste)
    liste_sha, doc = sha(octets), charge_autorisation(a.autorisation)
    commit = a.commit or (doc.get("commit") if isinstance(doc, dict) and "erreur" not in doc else None)
    if not RE_OID.match(commit or ""):                       # GARDE commit-forme-verifier
        die("--commit : 40 caracteres hexadecimaux attendus (lu %r)" % commit)
    cibles = verifie_cibles(depot, commit, entrees)
    blob_outil = None
    if doc is not None:
        ecarts = garde_autorisation(doc, liste_sha, commit)
        if ecarts:                                           # GARDE autorisation-verifier
            die("; ".join(ecarts))
        blob_outil = doc.get("blob")
        verifie_outil(depot, blob_outil)
    print("VERIFIER : %d fichier(s), cibles = blobs de %s aux chemins nommes ; %s porte les memes"
          % (len(entrees), commit[:8], REF))
    print("# | chemin servi | chemin depot | servi sha12 | cible o/sha12")
    for i, e in enumerate(entrees, 1):
        print("%d | %s | %s | %s | %d/%s" % (i, e.servi, e.depot, e.servi_sha[:12], len(cibles[e.servi]),
                                            e.cible_sha[:12]))
    if blob_outil is not None:
        print("outil : blob epingle %s = blob sur %s = blob execute" % (blob_outil[:8], REF))
    print("LISTE %s : sha256 %s — valeur que le feu vert nomme" % (os.path.basename(a.liste), liste_sha))
    return 0


def mode_check(a):
    p = controle(a, poser=False)
    print("CHECK — lecture seule : aucune ecriture sur l'arbre servi")
    imprime_etats(p)
    return verdict_lot(p, poser=False)


def verdict_lot(p, poser):
    etats, n = p["etats"], len(p["entrees"])
    ecarts = sum(len(f["ecarts"]) for f in etats.values())
    deja = sum(1 for f in etats.values() if not f["ecarts"] and f["etat"] == "CIBLE")
    if ecarts:                                               # GARDE lot-ecart
        die("lot non posable : %d fichier(s) en ecart — rien ecrit" % ecarts, 2)
    if deja == n:
        print("LOT : DEJA POSEE %d/%d, 0 ecart" % (deja, n))
        return 0
    if deja != 0:                                            # GARDE etat-mixte
        die("etat mixte : %d deja pose(s), %d a poser — rien ecrit ; joue retour ou relis" % (deja, n - deja), 2)
    print("LOT : POSABLE %d/%d (+%d o), 0 ecart" % (n, n, sum(len(p["cibles"][e.servi]) - p["etats"][e.servi]["o"]
                                                           for e in p["entrees"])))
    return 0


def mode_pose(a):
    p = controle(a, poser=True)
    print("POSE — check rejoue a %s UTC" % iso(p["now"]))
    imprime_etats(p)
    code = verdict_lot(p, poser=True)
    if code:
        return code
    entrees, etats, racine, cibles = p["entrees"], p["etats"], p["racine"], p["cibles"]
    n = len(entrees)
    if etats[entrees[0].servi]["etat"] == "CIBLE":
        print("rien a faire : aucun fichier ecrit")
        return 0
    bacas = os.path.abspath(a.bacas)
    manifeste = {"outil": os.path.basename(__file__), "blob_outil": p["blob_outil"],
                 "liste": os.path.basename(a.liste), "liste_sha256": p["liste_sha"], "commit": p["commit"],
                 "heure_utc": iso(p["now"]), "feu_vert": p["autorisation"].get("feu_vert"),
                 "fenetre": p["autorisation"].get("fenetre"), "fichiers": []}
    os.makedirs(bacas, exist_ok=True)
    for e in entrees:
        dest = chemin_servi(racine, e.servi)
        disque = lit(dest)
        if disque is None or sha(disque) != e.servi_sha:     # GARDE servi-modifie-avant-sauvegarde
            die("servi modifie pendant la sauvegarde : %s — rien ecrit sur le servi" % e.servi, 2)
        sauvegarde = os.path.join(bacas, *e.servi.split("/"))
        os.makedirs(os.path.dirname(sauvegarde), exist_ok=True)
        shutil.copy2(dest, sauvegarde)
        if sha(lit(sauvegarde) or b"") != e.servi_sha:      # GARDE sauvegarde-relue
            die("sauvegarde de %s differente du servi — rien ecrit sur le servi" % e.servi, 2)
        manifeste["fichiers"].append({
            "chemin_servi": e.servi, "chemin_depot": e.depot, "servi_sha256": e.servi_sha, "servi_o": len(disque),
            "cible_sha256": e.cible_sha, "cible_o": len(cibles[e.servi]),
            "droits": {k: v for k, v in etats[e.servi]["droits"].items()}})
    chemin_manifeste, chemin_journal = os.path.join(bacas, NOM_MANIFESTE), os.path.join(bacas, NOM_JOURNAL)
    ecrit_json(chemin_manifeste, manifeste)
    if lit_json(chemin_manifeste) != manifeste:             # GARDE manifeste-relu
        die("manifeste relu different de ce qui a ete ecrit — rien ecrit sur le servi", 2)
    if os.path.exists(chemin_journal):                      # GARDE journal-present
        die("journal deja present : %s n'est pas ecrase — rien ecrit sur le servi" % NOM_JOURNAL, 2)
    reserve_journal(chemin_journal, {
        "geste": "RESERVE", "heure_utc": iso(maintenant()), "lane": LANE, "hote": hote(),
        "liste": os.path.basename(a.liste), "liste_sha256": p["liste_sha"], "commit": p["commit"],
        "blob_outil": p["blob_outil"], "feu_vert": p["autorisation"].get("feu_vert"),
        "verdict": "RESERVE avant toute ecriture : tant que « verdict » lit RESERVE, la pose a pu etre jouee ou non"})
    poses, e = [], None
    try:
        for i, e in enumerate(entrees, 1):
            ligne = pose_une(e, racine, cibles[e.servi], chemin_journal)
            poses.append(e)
            print("%s %d/%d %s : %d -> %d o ; %s (essai %d)" % (
                verdict_pose(e),
                i, n, e.servi, ligne["avant_o"], ligne["apres_o"], ligne["http"], ligne["http_essai"]))
    except Ecart as err:
        if err.ecrit:
            poses.append(e)
        print("ECART sur %s : %s" % (e.servi, err.cause))
        verifie = remet_lot(poses, racine, bacas, chemin_journal, err.cause)
        journalise(chemin_journal, {"geste": "LOT", "verdict": "RETOUR" if verifie else "RETOUR NON VERIFIE",
                                    "poses": len(poses), "cause": err.cause})
        print("LOT REMIS : %d fichier(s) remis par copie et relus%s — cause : %s" % (
            len(poses), "" if verifie else " (REMISE NON VERIFIEE)", err.cause))
        return 3 if verifie else 5
    except Arret as err:
        journalise(chemin_journal, {"geste": "LOT", "verdict": "ARRET", "poses": len(poses), "cause": err.message})
        print("LOT ARRETE apres %d pose(s) sur %d : %s" % (len(poses), n, err.message))
        return err.code
    compte = compte_lot(poses)
    journalise(chemin_journal, dict({"geste": "LOT", "poses": len(poses)}, **compte))
    print("LOT %s : %d fichier(s) poses, relus (disque = cible) et verifies par HTTP%s ; "
          "sauvegardes, manifeste et journal : %s" % (
              compte["verdict"], len(poses), reserves_lot(poses), os.path.basename(bacas)))
    return 0


def mode_temoin(a):
    if not a.servi:                                          # GARDE option-servi-temoin
        die("option requise : --servi <racine servie>")
    racine = os.path.abspath(a.servi)
    octets, entrees = charge_liste(a.liste)
    if a.webconfig_size is not None and taille_webconfig(racine) != a.webconfig_size:   # GARDE webconfig-temoin
        die("web.config servi : %d o lus, %d epingles" % (taille_webconfig(racine), a.webconfig_size))
    ok = 0
    print("TEMOIN (%s) — lecture seule : %s" % (a.attendu, os.path.basename(a.liste)))
    for e in entrees:
        f = etat_fichier(racine, e)
        if f["ecarts"]:
            libelle, ecarts_http = "-", f["ecarts"]
        else:
            libelle, ecarts_http = controle_fichier(e, f, attendu=a.attendu)
        bon = not ecarts_http and f["etat"] == a.attendu.upper()
        ok += 1 if bon else 0
        print("%s | disque %d/%s %s | %s | %s" % (
            e.servi, f["o"], f["sha256"][:12], f["etat"], libelle, "OK" if bon else "ECART (%s)" % "; ".join(ecarts_http)))
    print("TEMOIN (%s) : %d/%d" % (a.attendu, ok, len(entrees)))
    return 0 if ok == len(entrees) else 2


def mode_retour(a):
    """Geste inverse du lot, par copie depuis --bacas : sans autorisation, a toute heure."""
    if not a.servi:                                          # GARDE option-servi-retour
        die("option requise : --servi <racine servie>")
    racine = os.path.abspath(a.servi)
    octets, entrees = charge_liste(a.liste)
    ecarts = []
    if not a.go:                                             # GARDE retour-go
        ecarts.append("--go absent : aucun retour")
    if a.lane != LANE:                                       # GARDE retour-lane
        ecarts.append("--lane %r : seule la lane %r remet" % (a.lane, LANE))
    if hote() != LANE:                                       # GARDE retour-siege
        ecarts.append("siege %r : le retour se fait depuis %r" % (hote(), LANE))
    ecarts += garde_bacas(a.bacas, racine, racine, vide=False)
    if ecarts:                                               # GARDE retour
        die("; ".join(ecarts))
    bacas = os.path.abspath(a.bacas)
    chemin_journal = os.path.join(bacas, NOM_JOURNAL)
    try:
        manifeste = lit_json(os.path.join(bacas, NOM_MANIFESTE))
    except (OSError, ValueError):
        manifeste = None
    lignes = []
    if os.path.exists(chemin_journal):
        with open(chemin_journal, encoding="utf-8") as f:
            for ln in f:
                try:
                    lignes.append(json.loads(ln))
                except ValueError:
                    pass
    if manifeste is None:                                    # GARDE retour-manifeste
        die("%s absent ou illisible dans --bacas" % NOM_MANIFESTE)
    fichiers = manifeste.get("fichiers") if isinstance(manifeste, dict) else None
    conforme = (isinstance(fichiers, list) and manifeste.get("liste_sha256") == sha(octets)
                and len(fichiers) == len(entrees)
                and all(f.get("chemin_servi") == e.servi and f.get("servi_sha256") == e.servi_sha
                        and f.get("cible_sha256") == e.cible_sha for f, e in zip(fichiers, entrees)))
    if not conforme:                                         # GARDE retour-manifeste-liste
        die("manifeste different de la liste : le retour s'arrete, rien ecrit")
    attestations = {(l.get("chemin_servi"), l.get("etat_relu_sha256")) for l in lignes
                    if isinstance(l, dict) and l.get("geste") == "RETOUR" and l.get("remis") is False}
    etats = {}
    for e in entrees:                                        # premiere passe : tout lire, n'ecrire rien
        f = etat_fichier(racine, e)
        if f["ecarts"]:                                      # GARDE retour-servi
            die("%s : %s — le retour s'arrete, rien ecrit" % (e.servi, "; ".join(f["ecarts"])))
        if f["etat"] == "AUTRE" and (e.servi, f["sha256"]) not in attestations:   # GARDE retour-servi-etranger
            die("servi %s ni l'avant ni la cible posee — le retour s'arrete, rien ecrit" % e.servi)
        sauvegarde = os.path.join(bacas, *e.servi.split("/"))
        original = lit(sauvegarde)
        if original is None or sha(original) != e.servi_sha:   # GARDE retour-sauvegarde
            die("sauvegarde de %s absente ou differente du servi epingle — le retour s'arrete, rien ecrit" % e.servi)
        etats[e.servi] = f
    remis, deja, arret = 0, 0, 0
    for e in reversed(entrees):                              # seconde passe : du dernier pose au premier
        f, dest = etats[e.servi], chemin_servi(racine, e.servi)
        if f["etat"] == "SERVI":
            deja += 1
            print("DEJA %s : servi = avant, rien a faire" % e.servi)
            continue
        avant = droits(dest)
        ligne = {"geste": "RETOUR", "chemin_servi": e.servi, "avant_sha256": f["sha256"]}
        try:
            write_in_place(dest, lit(os.path.join(bacas, *e.servi.split("/"))))
            relu = lit(dest) or b""
        except OSError as err:
            ligne["erreur"] = (type(err).__name__ + ": " + str(err))[:120]
            relu = b""
        if sha(relu) != e.servi_sha:                         # GARDE retour-relire
            remis_ok = remettre_apres_retour(e, dest, f["octets"])
            journalise(chemin_journal, dict(ligne, remis=remis_ok, etat_relu_sha256=sha(relu),
                                            verdict="RETOUR NON VERIFIE"))
            die("retour de %s : disque %d/%s different du servi ; cible remise %s" % (
                e.servi, len(relu), sha(relu)[:12], "et relue" if remis_ok else "NON VERIFIEE"), 3 if remis_ok else 5)
        if droits(dest) != avant:                            # GARDE retour-droits
            journalise(chemin_journal, dict(ligne, verdict="ARRET droits changes"))
            die("droits changes apres le retour de %s ; disque = servi" % e.servi, 4)
        remis += 1
        journalise(chemin_journal, dict(ligne, remis=True, etat_relu_sha256=sha(relu), verdict="OK"))
        print("RETOUR OK %s : %d -> %d o" % (e.servi, f["o"], len(relu)))
    print("RETOUR : %d remis, %d deja, %d/%d" % (remis, deja, remis + deja, len(entrees)))
    return 0 if not arret else 4


def remettre_apres_retour(e, dest, etat_avant):
    """Un retour mal ecrit remet l'etat d'avant le geste (la cible posee), et le relit."""
    try:
        write_in_place(dest, etat_avant)
        return sha(lit(dest) or b"") == sha(etat_avant)
    except OSError:
        return False


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="W2-89 : poser des fichiers du site depuis une liste canonique "
                    "(chemin depot, sha256 servi, sha256 cible, chemin servi)")
    parser.add_argument("mode", choices=["verifier", "check", "pose", "temoin", "retour"])
    parser.add_argument("--liste", required=True, help="fichier de la liste canonique")
    parser.add_argument("--depot", help="depot git (blobs cibles, origin/master)")
    parser.add_argument("--servi", help="racine de l'arbre servi")
    parser.add_argument("--commit", help="commit cible (40 hex) ; sinon autorisation.commit")
    parser.add_argument("--autorisation", help="JSON du feu vert, en ligne ou @fichier")
    parser.add_argument("--bacas", help="dossier des originaux, du manifeste et du journal (hors depot, hors servi)")
    parser.add_argument("--webconfig-size", dest="webconfig_size", type=int,
                        help="taille epinglee du web.config servi (octets)")
    parser.add_argument("--go", action="store_true", help="execute l'ecriture (pose, retour)")
    parser.add_argument("--lane", help="lane qui pose : %s" % LANE)
    parser.add_argument("--attendu", choices=["servi", "cible"], default="cible", help="mode temoin")
    a = parser.parse_args(argv)
    try:
        code = {"verifier": mode_verifier, "check": mode_check, "pose": mode_pose,
                "temoin": mode_temoin, "retour": mode_retour}[a.mode](a)
    except Arret as err:
        print("ARRET: %s" % err.message)
        code = err.code
    return code if isinstance(code, int) else 2


if __name__ == "__main__":
    sys.exit(main())
