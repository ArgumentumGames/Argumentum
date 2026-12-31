#!/usr/bin/env python3
"""W2-116 (#2812) -- banc des mini-applications 2sxc : compilation a blanc de leurs vues.

Deux etats par application, compares l un a l autre :

  - « inst » : les vues de l application INSTALLEE (copie en lecture seule de l arbre servi) ;
  - « pub »  : les vues de la version PUBLIEE (balise v* du depot 2sic correspondant).

Chaque etat est compile hors ligne, avec le moteur Razor et le Roslyn du site, contre les
assemblies de son bin\\ : c est `docs/dnn/136-compilation-vue-hors-ligne.ps1` qui fait le
travail, avec un temoin obligatoire (la source generee par le site pour une vue en service).
Le code que l application publiee porte avec elle (son dossier AppCode) est compile avec ses
vues, comme en service : le parametre -Code du banc le permet depuis #2812. Sans lui, une vue
publiee qui herite de AppCode.Razor.* echoue sur cette classe : c est une limite du banc,
pas un defaut de la vue.

Ce que le banc voit : les erreurs de type sur l API (membre inexistant, mauvais argument), et
les refus du parseur Razor du site (colonne vues_parse : une vue refusee par le parseur ne
tient pas sur cette pile, meme si le code genere compile).
Ce qu il ne voit pas : l affichage, les valeurs, et le nom d un attribut, qui reste une chaine.

Lecture seule sur l arbre servi : rien n y est ecrit, ni dans le site, ni dans son cache.
Le seul ecrit est sous --sortie, qui doit etre un dossier INEDIT.

Usage :

    python tools/2812-w2-116-banc-mini-apps.py --racine <site>
                                               --cache <cache ASP.NET du site>
                                               --sortie <dossier de sortie, nouveau>
                                               [--script <banc .ps1>]
                                               [--apps a,b,c] [--variante inst|pub|both]
                                               [--archives <dossier>] [--sans-telechargement]

--racine            racine de l arbre servi (celui qui contient bin\\ et Portals\\1\\2sxc).
--cache             racine du cache ASP.NET (celui qui contient les lots App_Web_xxxxxxxx).
--sortie            dossier de sortie ; il doit etre inexistant, il ne sera pas efface.
--script            le banc .ps1 ; par defaut docs/dnn/136-compilation-vue-hors-ligne.ps1.
--apps              applications mesurees, separees par des virgules (les dix par defaut).
--variante          inst, pub ou both (both par defaut).
--archives          dossier ou les archives <depot>.tar.gz sont deja telechargees, un
                    sous-dossier par application : evite le reseau, la mesure est la meme.
--sans-telechargement  refuse le reseau : la variante pub exige alors --archives.

Sortie : un tableau TSV (une ligne par etat mesure) et un detail JSON sous --sortie.
Code de sortie : 0 (l outil mesure, il ne juge pas), 2 sur une invocation refusee.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
CLASSE_CACHE = re.compile(r"(?m)^    public class (\S+)\s*:")
LIGNE_COMPILE = re.compile(r"^(T-\S+|C-\S+|V-\S+)\s+(COMPILE|ECHEC\s*)\s*\| erreurs (\d+)\s*$")
LIGNE_PARSE = re.compile(r"^(\S+) \| erreurs de parse Razor : (\d+)\s*$")
ERREUR = re.compile(r": error (CS\d+): (.*)$")
NOM_PROPRE = re.compile(r"'([^']+)'")
TEMOIN_HISTORIQUE = ("App_Web_i3dn0dne", "__RulesExplorer_RuleList_cshtml")
LIGNE_2SXC = re.compile(r'(?m)^\s*#line \d+ "[^"]*\\2sxc\\([^\\"]+)\\')

# Les dix mini-applications de #2812 : dossier servi, depot 2sic, balise publiee, version
# publiee, sous-dossier de l application dans l archive publiee (le reste de l archive est
# l atelier de developpement : pour Mobius Forms, l application est dans live/).
APPLICATIONS = [
    ("Gallery7", "app-gallery", "v07.21.02", "7.21.2", ""),
    ("Timeline3", "app-timeline", "v03.21.02", "3.21.2", ""),
    ("ImageHotspots3", "app-image-hotspots", "v03.21.02", "3.21.2", ""),
    ("ImageCompare2", "app-image-compare", "v02.21.02", "2.21.2", ""),
    ("PodCast2", "app-podcast", "v02.21.02", "2.21.2", ""),
    ("Faq4", "app-faq", "v04.21.02", "4.21.2", ""),
    ("Counter2", "app-counter", "v02.21.02", "2.21.2", ""),
    ("QrCode2", "app-qr", "v02.21.03", "2.21.3", ""),
    ("News5", "app-news", "v05.21.02", "5.21.2", ""),
    ("MobiusForms5", "app-mobius-forms", "v06.24.03", "6.24.3", "live"),
]

# Signatures d API : ce que l erreur nomme dit a quelle couche elle appartient.
API_2SXC = re.compile(r"(Custom\.Hybrid|ToSic\.|Kit\.|Customize\.|ICodeTyped|ITypedContext|"
                       r"IServiceRoot|IApp<|IAppTyped|IFile|IResponsivePicture|IRawHtmlString)")
API_DNN = re.compile(r"(DotNetNuke|Dnn\.|ModuleSettings|UserProfile|DnnHelper|ISearchItem|"
                      r"\bIModule\b|Dictionary<string, List<)")
LANG_VERSION = re.compile(r"(language version|feature .* is not available in C#)", re.I)
CODE_LANG_VERSION = re.compile(r"^CS(8370|8107|8936|8652|8773|8108|1519)$")


def maintenant():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def est_jonction(chemin):
    """Vrai si le chemin est un point d analyse : on ne le franchit pas."""
    try:
        st = os.lstat(chemin)
    except OSError:
        return True
    return bool(getattr(st, "st_file_attributes", 0) & REPARSE) or stat.S_ISLNK(st.st_mode)


def aplat(chemin_relatif):
    """Nom a plat et unique d un fichier : bs5/Album.cshtml -> bs5__Album.cshtml."""
    return chemin_relatif.replace("\\", "/").replace("/", "__")


def vues_dossier(dossier):
    """Les vues .cshtml d un dossier, sans suivre les points d analyse."""
    trouvees = []
    for parent, dirs, fichiers in os.walk(dossier, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not est_jonction(os.path.join(parent, d)))
        for nom in sorted(fichiers):
            if nom.lower().endswith(".cshtml"):
                rel = os.path.relpath(os.path.join(parent, nom), dossier)
                trouvees.append(rel.replace("\\", "/"))
    return sorted(trouvees)


def sources_dossier(dossier, sous_dossier=None):
    """Les sources .cs d un dossier (par defaut AppCode), a plat et uniques."""
    if dossier is None:
        return []
    racine = Path(dossier) / sous_dossier if sous_dossier else Path(dossier)
    if not racine.is_dir():
        return []
    trouvees = []
    for parent, dirs, fichiers in os.walk(racine, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not est_jonction(os.path.join(parent, d)))
        for nom in sorted(fichiers):
            if nom.lower().endswith(".cs"):
                rel = os.path.relpath(os.path.join(parent, nom), racine)
                trouvees.append(rel.replace("\\", "/"))
    return sorted(trouvees)


def sources_hors(dossier, excepte):
    """Les sources .cs d un dossier, SAUF celles qui sont sous le sous-dossier exclu.

    C est le cas des applications installees : leurs aides .cs sont a la racine de
    l application (bs5/SortImages.cs) et 2sxc les instancie a l execution
    (CreateInstance("SortImages.cs")) : chacune est compilee seule, pas avec les vues.
    """
    if dossier is None:
        return []
    prefixe = excepte.lower() + "/"
    return [s for s in sources_dossier(dossier) if not s.lower().startswith(prefixe)]


def copier_a_plat(source, relatives, destination):
    """Copie les fichiers donnes (relatifs a source) dans destination, a plat. Rend les noms copies."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    copies = []
    for rel in relatives:
        plat = aplat(rel)
        shutil.copy2(Path(source) / Path(*rel.split("/")), destination / plat)
        copies.append(plat)
    return copies


def identifiants_propres(sources):
    """Les noms que le code de l application definit lui-meme (types, classes, membres).

    Rend l ensemble des identifiants declares dans les sources .cs de l application : c est
    ce qui permet de dire qu une erreur porte sur le code de l application et non sur l API.
    """
    noms = set()
    for rel in sources:
        chemin = Path(rel) if os.path.isabs(rel) else None
        if chemin is None or not chemin.is_file():
            continue
        texte = chemin.read_text(encoding="utf-8", errors="replace")
        for motif in (r"\bclass\s+(\w+)", r"\binterface\s+(\w+)", r"\bstruct\s+(\w+)",
                      r"\benum\s+(\w+)", r"\bpartial\s+class\s+(\w+)"):
            noms.update(re.findall(motif, texte))
    return noms


def vue_du_cache(texte, application):
    """Les vues d origine citees par les directives #line d une source generee par le site.

    Une source generee cite le chemin de sa vue dans une directive #line : c est le seul
    signe qui dit qu elle vient de cette application. Un simple nom cite dans un commentaire
    ne prouve rien (mesure du 30/12/2026 : une vue de News5 porte un commentaire
    « convention as Gallery7/bs5/_Album.cshtml », et Gallery7 n a jamais ete compile).
    """
    vues = set()
    for chemin in re.findall(r'(?m)^\s*#line \d+ "([^"]*)"', texte):
        marque = "\\2sxc\\%s\\" % application
        i = chemin.find(marque)
        if i >= 0:
            vues.add(chemin[i + len(marque):].replace("\\", "/"))
    return vues


def applications_du_cache(texte):
    """Les applications citees par les directives #line d une source generee par le site."""
    return set(LIGNE_2SXC.findall(texte))


def lots_du_cache(cache_root):
    """Les lots du cache qui portent les vues des applications, en une seule lecture.

    Rend {application: [(dossier, lot, temoin, compile, ecriture)]} : le dossier du cache,
    le nom du lot, la premiere classe declaree (le temoin du banc), le fait que le lot a
    produit une DLL -- c est-a-dire que le site a reussi a le compiler -- et l instant
    d ecriture de la source, pour retenir le lot le plus recent.
    """
    trouve = {}
    for premier in sorted(Path(cache_root).iterdir()):
        if not premier.is_dir():
            continue
        for second in sorted(premier.iterdir()):
            if not second.is_dir():
                continue
            for f in sorted(second.glob("App_Web_*.cs")):
                try:
                    texte = f.read_bytes().decode("utf-8", "replace")
                except OSError:
                    continue
                classes = CLASSE_CACHE.findall(texte)
                if not classes:
                    continue
                lot = f.name.split(".")[0]
                compile = (second / (lot + ".dll")).is_file()
                for application in applications_du_cache(texte):
                    trouve.setdefault(application, []).append(
                        (str(second), lot, classes[0], compile, f.stat().st_mtime))
    return trouve


def lot_du_cache(cache_root, application, index=None):
    """(cache_dir, lot, temoin) du lot qui porte les vues de l application ; None sinon.

    On prefere un lot que le site a compile (DLL presente) et, a egalite, le plus recent.
    """
    if index is None:
        index = lots_du_cache(cache_root)
    candidats = index.get(application) or []
    if not candidats:
        return None
    candidates = sorted(candidats, key=lambda c: (not c[3], -c[4]))
    dossier, lot, temoin = candidates[0][:3]
    return dossier, lot, temoin


def lire_journal(texte):
    """Le journal du banc -> (temoin, code, vues, refus).

    temoin : (ok, nb erreurs, [lignes]) ; code : idem pour le code de l application ;
    vues   : {etiquette : (ok, nb erreurs, [lignes d erreur])} ; refus : lignes REFUSE/ARRET/ECHEC ;
    parses : {vue : [erreurs de parse Razor citees par le banc]}.
    """
    parse, parses, resultats, refus = {}, {}, {}, []
    dernier, en_parse = None, None
    for ligne in texte.splitlines():
        s = ligne.rstrip()
        m = LIGNE_PARSE.match(s)
        if m:
            en_parse = m.group(1)
            parse[en_parse] = int(m.group(2))
            continue
        if s.startswith("      parse ") and en_parse:
            # la ligne est rognee AVANT : la longueur a retirer est celle du prefixe rogne
            # ("parse "), sinon le message perd ses six premiers caracteres (mesure du 30/12/2026)
            parses.setdefault(en_parse, []).append(s.strip()[len("parse "):])
            continue
        m = LIGNE_COMPILE.match(s)
        if m:
            en_parse = None
            dernier = m.group(1)
            resultats[dernier] = [m.group(2) == "COMPILE", int(m.group(3)), []]
            continue
        if s.startswith("      ") and ": error " in s and dernier:
            resultats[dernier][2].append(s.strip())
            continue
        if s.startswith(("REFUSE", "ARRET", "ECHEC :")):
            refus.append(s)
    temoin = resultats.get("T-temoin-cache", [False, 0, []])
    code = resultats.get("C-code-application", [None, 0, []])
    vues = {k: v for k, v in resultats.items() if k.startswith("V-")}
    return {"temoin": temoin, "code": code, "vues": vues, "parse": parse, "parses": parses,
            "refus": refus}


def classer_erreur(ligne, propres=()):
    """La couche d API que l erreur nomme : PROPRE_APP, LANG_VERSION, API_2SXC, API_DNN, AUTRE.

    « propres » : les identifiants definis par le code de l application (cf. identifiants_propres).
    """
    m = ERREUR.search(ligne)
    if not m:
        return "AUTRE", ""
    code, message = m.group(1), m.group(2)
    if code and CODE_LANG_VERSION.match(code):
        return "LANG_VERSION", message
    if LANG_VERSION.search(message):
        return "LANG_VERSION", message
    nommes = NOM_PROPRE.findall(message)
    for nom in nommes:
        court = nom.split(".")[-1]
        if nom in propres or court in propres:
            return "PROPRE_APP", message
    if API_2SXC.search(message):
        return "API_2SXC", message
    if API_DNN.search(message):
        return "API_DNN", message
    return "AUTRE", message


def erreurs_d_etat(lu, propres=()):
    """(couches, erreurs) d un etat lu : chaque erreur citee, avec la couche qu elle nomme.

    Les erreurs de compilation des vues, du temoin et du code de l application sont classees
    (PROPRE_APP, API_2SXC, API_DNN, LANG_VERSION) ; une erreur de parse Razor est une couche
    a elle seule (PARSE_RAZOR) : la vue est refusee par le parseur du site, meme quand le
    code genere compile.
    """
    couches, erreurs = [], []
    for etiquette, res in sorted(lu["vues"].items()):
        for ligne in res[2]:
            couche, message = classer_erreur(ligne, propres)
            couches.append(couche)
            erreurs.append({"vue": etiquette, "couche": couche, "message": message})
    for etiquette, res in (("T-temoin-cache", lu["temoin"]), ("C-code-application", lu["code"])):
        for ligne in res[2]:
            couche, message = classer_erreur(ligne, propres)
            couches.append(couche)
            erreurs.append({"vue": etiquette, "couche": couche, "message": message})
    for etiquette in sorted(lu["parses"]):
        for message in lu["parses"][etiquette]:
            couches.append("PARSE_RAZOR")
            erreurs.append({"vue": etiquette, "couche": "PARSE_RAZOR", "message": message})
    return couches, erreurs


def verdict(couches):
    """Le verdict d un etat mesure : OK, NON_CONCLUANT ou INCOMPATIBLE.

    NON_CONCLUANT : toutes les erreurs sont imputables au code de l application lui-meme
    (il manquait a la compilation) -- le banc ne dit rien de la compatibilite.
    INCOMPATIBLE : au moins une erreur porte sur l API 2sxc, sur l API DNN, sur la version
    du langage, ou une vue est refusee par le parseur Razor du site -- cette version ne
    tient pas sur cette pile.
    """
    if not couches:
        return "OK"
    if all(c == "PROPRE_APP" for c in couches):
        return "NON_CONCLUANT"
    return "INCOMPATIBLE"


def extraire(archive, destination):
    """Extrait une archive .tar.gz dans destination ; rend (racine, refuses)."""
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    refuses, racines = [], set()
    with tarfile.open(archive, "r:gz") as tf:
        for membre in tf:
            if not membre.isfile():
                continue
            try:
                tf.extract(membre, destination, filter="data")
            except (tarfile.TarError, OSError, ValueError) as exc:
                refuses.append("%s : %s" % (membre.name, exc))
                continue
            racines.add(membre.name.split("/")[0])
    if not racines:
        return None, refuses
    return destination / sorted(racines)[0], refuses


def telecharger_publie(depot, balise, dossier):
    """Telecharge l archive de la balise dans un dossier VIDE et n en extrait que les fichiers.

    Rend (racine extraite, octets, liste des fichiers refuses).
    """
    dossier = Path(dossier)
    dossier.mkdir(parents=True)  # doit etre nouveau : FileExistsError sinon
    url = "https://codeload.github.com/2sic/%s/tar.gz/refs/tags/%s" % (depot, balise)
    requete = urllib.request.Request(url, headers={"User-Agent": "w2-116-banc"})
    with urllib.request.urlopen(requete, timeout=180) as reponse:
        brut = reponse.read()
    archive = dossier / ("%s.tar.gz" % depot)
    archive.write_bytes(brut)
    racine, refuses = extraire(archive, dossier / "extrait")
    if racine is None:
        return None, len(brut), refuses
    return racine, len(brut), refuses


def archive_deja_telechargee(archives, application, depot):
    """L archive deja telechargee pour cette application, ou None."""
    if not archives:
        return None
    chemin = Path(archives) / application / ("%s.tar.gz" % depot)
    return chemin if chemin.is_file() else None


def compiler(banc, racine_site, cache_dir, lot, temoin, vues, code, sortie, journal):
    """Lance le banc .ps1 et rend son code de sortie ; ecrit le journal."""
    cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.normpath(banc),
           "-Root", os.path.normpath(racine_site), "-CacheDir", os.path.normpath(cache_dir),
           "-Batch", lot, "-Witness", temoin,
           "-Views", os.path.normpath(str(vues)), "-Out", os.path.normpath(str(sortie))]
    if code:
        cmd += ["-Code", os.path.normpath(str(code))]
    debut = maintenant()
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=3600)
    Path(journal).write_text(
        "commande : " + " ".join('"%s"' % c if " " in c else c for c in cmd) + "\n"
        "debut : " + debut + " | fin : " + maintenant() + "\n[stdout]\n" + (proc.stdout or "")
        + ("\n[stderr]\n" + proc.stderr if proc.stderr else "") + "\n[code] " + str(proc.returncode) + "\n",
        encoding="utf-8", newline="\n")
    return proc.returncode


def mesurer_aides(banc, racine_site, cache_dir, lot, temoin, dossier_servei, base):
    """Compile seule chaque aide .cs que l application installee porte hors AppCode.

    2sxc instancie ces aides a l execution (CreateInstance("SortImages.cs")) : chacune est
    compilee pour elle, avec le temoin, et jamais avec les vues. Le banc les mesure donc
    une par une, sans vue.
    """
    resultats = []
    aides = sources_hors(dossier_servei, "AppCode")
    for i, aide in enumerate(aides):
        racine = base / ("aide-%02d" % i)
        code_dir = racine / "code"
        vues_dir = racine / "vues"
        vues_dir.mkdir(parents=True, exist_ok=True)
        copier_a_plat(dossier_servei, [aide], code_dir)
        journal_aide = racine / "journal.txt"
        compiler(banc, racine_site, cache_dir, lot, temoin, vues_dir, code_dir, racine / "bench", journal_aide)
        lu = lire_journal(journal_aide.read_text(encoding="utf-8", errors="replace"))
        res = lu["code"]
        resultats.append({"aide": aide, "ok": bool(res[0]), "erreurs": res[2]})
    return resultats


def etat(application, variante, racine_site, cache_root, banc, sortie, depot=None, balise=None,
         version=None, sous_racine="", archives=None, sans_reseau=False, index=None):
    """Mesure un etat (inst ou pub) d une application. Rend un enregistrement."""
    dossier_servei = os.path.join(racine_site, "Portals", "1", "2sxc", application)
    base = Path(sortie) / variante / application
    vues_dir = base / "vues"
    code_dir = base / "code"
    publication = ""
    if variante == "inst":
        relatives = vues_dossier(dossier_servei)
        # le code que 2sxc compile en service est celui du dossier AppCode de l application ;
        # une source .cs posee ailleurs est instancie a l execution, elle est mesuree a part
        sources = sources_dossier(dossier_servei, "AppCode")
        racine_code = dossier_servei
    else:
        deja = archive_deja_telechargee(archives, application, depot)
        if deja is not None:
            racine, refuses = extraire(deja, base / "extrait")
            if racine is None:
                return {"variante": variante, "application": application, "statut": "INTROUVABLE",
                        "publication": "archive sans racine"}
            publication = "archive deja telechargee : %s" % deja.name
            racine_code = str(racine)
        else:
            if sans_reseau:
                return {"variante": variante, "application": application, "statut": "INTROUVABLE",
                        "publication": "telechargement refuse"}
            extraite, octets, refuses = telecharger_publie(depot, balise, base / "dl")
            if extraite is None:
                return {"variante": variante, "application": application, "statut": "INTROUVABLE",
                        "publication": "archive sans racine"}
            racine_code = str(extraite)
            publication = "%s octets, %d fichier(s) refuse(s)" % (octets, len(refuses))
        if sous_racine:
            racine_code = os.path.join(racine_code, sous_racine)
        relatives = vues_dossier(racine_code)
        sources = sources_dossier(racine_code, "AppCode")
    copier_a_plat(racine_code, relatives, vues_dir)
    if sources:
        # les sources sont relatives au dossier AppCode, pas a la racine de l application
        copier_a_plat(os.path.join(str(racine_code), "AppCode"), sources, code_dir)
    lot = lot_du_cache(cache_root, application, index)
    if lot:
        cache_dir, batch, temoin = lot
    else:
        cache_dir, batch, temoin = (str(Path(cache_root) / "1c91b331" / "2ffaddb4"),
                                    TEMOIN_HISTORIQUE[0], TEMOIN_HISTORIQUE[1])
    journal = base / "journal.txt"
    journal.parent.mkdir(parents=True, exist_ok=True)
    code_retour = compiler(banc, racine_site, cache_dir, batch, temoin, vues_dir,
                           code_dir if sources else None, base / "bench", journal)
    lu = lire_journal(journal.read_text(encoding="utf-8", errors="replace"))
    if sources:
        propres = identifiants_propres([str(code_dir / aplat(s)) for s in sources])
    elif variante == "inst":
        propres = identifiants_propres([str(dossier_servei / Path(*s.split("/")))
                                        for s in sources_dossier(dossier_servei)])
    else:
        propres = set()
    couches, erreurs = erreurs_d_etat(lu, propres)
    vues_ok = sum(1 for v in lu["vues"].values() if v[0])
    vues_parse = sum(1 for n in lu["parse"].values() if n)
    enregistrement = {
        "variante": variante, "application": application, "version_publiee": version,
        "depot": depot, "balise": balise, "publication": publication, "sous_racine": sous_racine,
        "lot": batch, "temoin": temoin, "temoin_ok": lu["temoin"][0],
        "code_application_ok": lu["code"][0], "code_sources": len(sources),
        "vues": len(relatives), "vues_ok": vues_ok,
        "vues_echec": len(lu["vues"]) - vues_ok,
        "vues_parse": vues_parse,
        "vues_non_mesurees": len(relatives) - len(lu["vues"]),
        "code": code_retour,
        "verdict": verdict(couches), "erreurs": erreurs, "refus": lu["refus"],
    }
    if variante == "inst":
        enregistrement["aides"] = mesurer_aides(banc, racine_site, cache_dir, batch, temoin,
                                                 dossier_servei, base / "aides")
    return enregistrement


ENTETE_TABLEAU = ("variante\tapplication\tversion\tvues\tvues_ok\tvues_echec\tnon_mesurees\tvues_parse\t"
                  "temoin\tcode_app\tcode_sources\tverdict\tcode")


def ligne_tableau(enregistrement):
    """La ligne TSV d un etat mesure : autant de cases que l en-tete, dans le meme ordre."""
    return "\t".join([
        str(enregistrement.get("variante", "-")), str(enregistrement.get("application", "-")),
        str(enregistrement.get("version_publiee") or "-"), str(enregistrement.get("vues", 0)),
        str(enregistrement.get("vues_ok", "-")), str(enregistrement.get("vues_echec", "-")),
        str(enregistrement.get("vues_non_mesurees", "-")), str(enregistrement.get("vues_parse", "-")),
        "oui" if enregistrement.get("temoin_ok") else "NON",
        "oui" if enregistrement.get("code_application_ok") is True else
        ("non" if enregistrement.get("code_application_ok") is False else "-"),
        str(enregistrement.get("code_sources", "-")),
        str(enregistrement.get("verdict", enregistrement.get("statut", "-"))),
        str(enregistrement.get("code", "-"))])


def main(argv=None):
    analyseur = argparse.ArgumentParser(description="banc des mini-applications 2sxc (#2812)")
    analyseur.add_argument("--racine", required=True, help="racine de l arbre servi")
    analyseur.add_argument("--cache", required=True, help="racine du cache ASP.NET du site")
    analyseur.add_argument("--sortie", required=True, help="dossier de sortie, inexistant")
    analyseur.add_argument("--script", default="docs/dnn/136-compilation-vue-hors-ligne.ps1")
    analyseur.add_argument("--apps", default=",".join(a[0] for a in APPLICATIONS))
    analyseur.add_argument("--variante", default="both", choices=["inst", "pub", "both"])
    analyseur.add_argument("--archives", default=None,
                           help="dossier des archives <depot>.tar.gz deja telechargees")
    analyseur.add_argument("--sans-telechargement", action="store_true")
    args = analyseur.parse_args(argv)

    sortie = Path(args.sortie)
    if sortie.exists():
        print("REFUSE : --sortie existe deja : %s" % sortie)
        return 2
    sortie.mkdir(parents=True)
    connues = {a[0]: a for a in APPLICATIONS}
    apps = []
    for nom in [a.strip() for a in args.apps.split(",") if a.strip()]:
        if nom not in connues:
            print("REFUSE : application inconnue : %s" % nom)
            return 2
        apps.append(connues[nom])
    variantes = ["inst", "pub"] if args.variante == "both" else [args.variante]
    index = lots_du_cache(args.cache)
    lignes, detail = [], []
    print("debut : " + maintenant())
    for cle, depot, balise, version, sous_racine in apps:
        for variante in variantes:
            enregistrement = etat(cle, variante, args.racine, args.cache, args.script, sortie,
                                   depot, balise, version, sous_racine, args.archives,
                                   args.sans_telechargement, index)
            detail.append(enregistrement)
            lignes.append(ligne_tableau(enregistrement))
            (sortie / "tableau.tsv").write_text(
                ENTETE_TABLEAU + "\n" + "\n".join(lignes) + "\n",
                encoding="utf-8", newline="\n")
            (sortie / "detail.json").write_text(json.dumps(detail, ensure_ascii=False, indent=1),
                                                 encoding="utf-8", newline="\n")
    print("fin : " + maintenant())
    print("\n".join(lignes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
