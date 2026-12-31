#!/usr/bin/env python3
"""P23-104 (#2607) -- recensement « module -> page -> vue -> fichier servi » du site 2sxc.

LECTURE SEULE ET HORS LIGNE : cet outil n'ouvre aucune connexion a la base et ne lit
aucune chaine de connexion. Il separe le **releve** (fait par l'operateur, sur le poste
qui sert le site) de l'**analyse** (faite ici, sur les rangees du releve).

    sql         imprime (ou ecrit) les neuf `SELECT` a jouer sur la base servie ;
    inventaire  parcourt l'arbre servi et ecrit une rangee JSONL par vue `.cshtml`
                (chemin, taille, sha256, API Razor heritee) ;
    census      lit les rangees et etablit le lien
                module -> page -> groupe de contenu -> vue -> fichier servi ;
    compare     dit si deux repertoires de rangees portent les memes lignes.

QUELS MODULES SONT RECENSES
    Ceux que DNN rend par un controle 2sxc : la definition du module (`2sxc`, `2sxc-app`)
    en decide, pas ses reglages. Mesure du 30/12/2026 : 35 modules portent une telle
    definition, 28 seulement portent un reglage `TsDynData*`. Recenser par le reglage
    omettrait 7 modules -- dont un pose sur une page vivante. Un module sans reglage est
    donc compte, avec ses poses, et son lien est declare non mesurable.

POURQUOI LE GABARIT EST CHERCHE PAR (GUID, APPLICATION)
    Le lien module -> vue vit en base, pas dans l'arbre. Un module porte un reglage
    `TsDynDataContentGroup` (le GUID de son groupe de contenu) et, s'il s'agit d'un
    module d'application, un reglage `TsDynDataApp`. Le groupe de contenu porte le GUID
    de son gabarit ; le gabarit porte le `Path` de la vue et l'application a laquelle
    il appartient. Un GUID d'entite n'est PAS unique en base (le meme type est copie
    d'une application a l'autre : 81 GUID de gabarit sont portes par plusieurs entites,
    mesures le 30/12/2026). Cherche par son GUID seul, un gabarit designe la vue d'une
    autre generation d'application : il est donc recherche parmi les entites de
    l'application **du groupe de contenu**.

POURQUOI LE DOSSIER EST CELUI DE L'APPLICATION DU GABARIT
    Le chemin d'une vue est relatif au dossier servi de l'application du gabarit, qui
    n'est pas toujours celle du module (mesure : le module d'accordeon vit dans
    l'application 35, son gabarit `bs5/_Accordion.cshtml` aussi ; les entites de
    l'application 38 portent le meme GUID avec un autre chemin). L'entite « fantome »
    d'une application porte le nom de l'application comme dossier : elle est ecartee.

CE QUE LE RELEVE NE MESURE PAS
    - un module d'application rend sa vue d'entree, mais toute autre vue de son
      application reste atteignable par URL : elle n'est pas mesurable ici ;
    - un module pose sur une page supprimee, ou dont la pose est supprimee, n'est pas
      servi : le recensement le compte a part, il ne le confond pas avec un module lie.

Usage :

    python tools/2607-p23-104-census-module-vue.py sql [--sortie <dossier>]
    python tools/2607-p23-104-census-module-vue.py inventaire --racine <dossier 2sxc servi>
                                                             --sortie <servi.jsonl>
    python tools/2607-p23-104-census-module-vue.py census --releves <dossier> [--sortie <json>]
    python tools/2607-p23-104-census-module-vue.py compare --a <dossier> --b <dossier>

Codes de sortie. `sql`, `inventaire` : 0. `census` : 0 recensement imprime, 1 entree
incoherente ou illisible, 2 rien a mesurer (aucun module de definition 2sxc, aucun
reglage 2sxc). `compare` : 0 identique, 3 les rangees different, 1 entree incoherente.
"""

import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import stat
import sys

# Le perimetre du recensement : un module que DNN rend par un controle 2sxc, c'est-a-dire
# dont la DEFINITION est une definition 2sxc (ModuleDefinitions.DefinitionName). Le reglage
# ne suffit pas comme perimetre : mesure le 30/12/2026, 35 modules portent une definition
# 2sxc et 28 seulement portent un reglage `TsDynData*` -- les 7 autres sont comptes, posés
# ou non, et leur lien est declare non mesurable plutot que d'etre omis.
DEFINITIONS_2SXC = ("2sxc", "2sxc-app")
# La cle de definition d'un module d'application 2sxc.
DEFINITION_APP = "2sxc-app"
# Les reglages 2sxc d'un module DNN (ModuleSettings.SettingName).
REGLAGES_2SXC = ("TsDynDataApp", "TsDynDataContentGroup", "TsDynDataPreview")
_LISTE_DEFINITIONS = ", ".join("'%s'" % d for d in DEFINITIONS_2SXC)
_LISTE_REGLAGES = ", ".join("'%s'" % r for r in REGLAGES_2SXC)
def filtre_definition(colonne):
    """« la colonne designe un module rendu par un controle 2sxc » : a coller apres un
    WHERE. La sous-requete porte ses propres alias (`m2`, `md2`)."""
    return ("%s IN (SELECT m2.ModuleID FROM Modules m2\n"
            "                 JOIN ModuleDefinitions md2 ON md2.ModuleDefID = m2.ModuleDefID\n"
            "                 WHERE md2.DefinitionName IN (%s))" % (colonne, _LISTE_DEFINITIONS))


# Les poses et leurs pages : `TabModules` est aliasee `tm` dans les deux requetes.
FILTRE_MODULES_2SXC = filtre_definition("tm.ModuleID")

# Les mots qu'aucune instruction de cet outil ne doit pas porter. Un mot reconnu n'importe
# ou, chaine comprise, est refuse : strict est plus simple a auditer.
INTERDITS = re.compile(
    r"\b(insert|update|delete|merge|drop|alter|create|truncate|exec|execute|into|set|with|use|"
    r"backup|restore|grant|revoke|deny|shutdown|bulk|reconfigure|dbcc|openrowset|opendatasource|"
    r"openquery)\b", re.IGNORECASE)

RE_INHERITS = re.compile(rb"@inherits\s+([^\r\n]*)")
# Les inclusions qu'un gabarit peut faire : Razor12 (`Html.Partial`), Razor14
# (`RenderPage`, `Html.RenderPartial`). Un appel passe par un helper (`@helpers.X()`)
# n'est PAS suivi : le releve le dit plutot que de le deviner.
RE_INCLUDE = re.compile(rb"(?:Html\.(?:Partial|RenderPartial)|RenderPage)\s*\(\s*\"([^\"]+)\"")

# Les rangees du releve, dans l'ordre du `sql`, et les colonnes que chacune doit porter.
REQUETES = (
    ("reglages",
     "SELECT ms.ModuleID AS module_id, ms.SettingName AS setting_name,\n"
     "       ms.SettingValue AS setting_value\n"
     "FROM ModuleSettings ms\n"
     "WHERE ms.SettingName IN (" + _LISTE_REGLAGES + ")",
     ("module_id", "setting_name", "setting_value")),
    ("modules",
     "SELECT m.ModuleID AS module_id, md.FriendlyName AS definition_name,\n"
     "       md.DefinitionName AS definition_key, ISNULL(m.PortalID, 0) AS portal_id,\n"
     "       CASE WHEN m.IsDeleted = 1 THEN 1 ELSE 0 END AS is_deleted\n"
     "FROM Modules m\n"
     "LEFT JOIN ModuleDefinitions md ON md.ModuleDefID = m.ModuleDefID\n"
     "WHERE md.DefinitionName IN (" + _LISTE_DEFINITIONS + ")",
     ("module_id", "definition_name", "definition_key", "portal_id", "is_deleted")),
    ("poses",
     "SELECT tm.TabModuleID AS tab_module_id, tm.TabID AS tab_id, tm.ModuleID AS module_id,\n"
     "       tm.ModuleOrder AS module_order, tm.ModuleTitle AS module_title,\n"
     "       CASE WHEN tm.IsDeleted = 1 THEN 1 ELSE 0 END AS is_deleted\n"
     "FROM TabModules tm\n"
     "WHERE " + FILTRE_MODULES_2SXC,
     ("tab_module_id", "tab_id", "module_id", "module_title", "is_deleted")),
    ("onglets",
     "SELECT t.TabID AS tab_id, t.TabName AS tab_name, t.TabPath AS tab_path,\n"
     "       ISNULL(t.PortalID, 0) AS portal_id,\n"
     "       CASE WHEN t.IsDeleted = 1 THEN 1 ELSE 0 END AS is_deleted\n"
     "FROM Tabs t\n"
     "WHERE t.TabID IN (SELECT tm.TabID FROM TabModules tm WHERE " + FILTRE_MODULES_2SXC + ")",
     ("tab_id", "tab_name", "tab_path", "is_deleted")),
    ("applications",
     "SELECT a.AppId AS app_id, a.ZoneId AS zone_id, a.Name AS app_name\n"
     "FROM TsDynDataApp a",
     ("app_id", "zone_id", "app_name")),
    ("entites-application",
     "SELECT e.EntityId AS entity_id, e.AppId AS app_id,\n"
     "       CONVERT(nvarchar(64), e.EntityGuid) AS entity_guid,\n"
     "       MAX(CASE WHEN s.[key] = 'Folder' THEN v.[value] END) AS folder\n"
     "FROM TsDynDataEntity e\n"
     "CROSS APPLY OPENJSON(e.Json, '$.Entity.Attributes.String') s\n"
     "CROSS APPLY OPENJSON(s.[value]) v\n"
     "WHERE JSON_VALUE(e.Json, '$.Entity.Type.Name') = '2SexyContent-App'\n"
     "GROUP BY e.EntityId, e.AppId, e.EntityGuid",
     ("entity_id", "app_id", "entity_guid", "folder")),
    ("groupes-contenu",
     "SELECT e.EntityId AS content_group_id, e.AppId AS app_id,\n"
     "       CONVERT(nvarchar(64), e.EntityGuid) AS content_group_guid,\n"
     "       CONVERT(nvarchar(64), t.[value]) AS template_guid\n"
     "FROM TsDynDataEntity e\n"
     "OUTER APPLY OPENJSON(e.Json, '$.Entity.Attributes.Entity.Template') g\n"
     "OUTER APPLY OPENJSON(g.[value]) t\n"
     "WHERE JSON_VALUE(e.Json, '$.Entity.Type.Name') = '2SexyContent-ContentGroup'",
     ("content_group_id", "app_id", "content_group_guid", "template_guid")),
    ("contenus-groupe",
     "SELECT e.EntityId AS content_group_id,\n"
     "       CONVERT(nvarchar(64), c.[value]) AS content_guid\n"
     "FROM TsDynDataEntity e\n"
     "CROSS APPLY OPENJSON(e.Json, '$.Entity.Attributes.Entity.Content') g\n"
     "CROSS APPLY OPENJSON(g.[value]) c\n"
     "WHERE JSON_VALUE(e.Json, '$.Entity.Type.Name') = '2SexyContent-ContentGroup'",
     ("content_group_id", "content_guid")),
    ("vues",
     "SELECT e.EntityId AS entity_id, e.AppId AS app_id,\n"
     "       CONVERT(nvarchar(64), e.EntityGuid) AS entity_guid,\n"
     "       MAX(CASE WHEN s.[key] = 'Name' THEN v.[value] END) AS view_name,\n"
     "       MAX(CASE WHEN s.[key] = 'Path' THEN v.[value] END) AS view_path,\n"
     "       MAX(CASE WHEN s.[key] = 'Type' THEN v.[value] END) AS view_type,\n"
     "       MAX(CASE WHEN s.[key] = 'Location' THEN v.[value] END) AS view_location\n"
     "FROM TsDynDataEntity e\n"
     "CROSS APPLY OPENJSON(e.Json, '$.Entity.Attributes.String') s\n"
     "CROSS APPLY OPENJSON(s.[value]) v\n"
     "WHERE JSON_VALUE(e.Json, '$.Entity.Type.Name') = '2SexyContent-Template'\n"
     "GROUP BY e.EntityId, e.AppId, e.EntityGuid",
     ("entity_id", "app_id", "entity_guid", "view_name", "view_path")),
)
RELEVE_ORDRE = tuple(nom for nom, _sql, _colonnes in REQUETES)
COLONNES = {nom: colonnes for nom, _sql, colonnes in REQUETES}
# La rangee de l'arbre servi n'est pas un resultat SQL : elle vient de `inventaire`.
SERVI = "servi"
COLONNES[SERVI] = ("path", "size", "sha256", "api", "inclus")

LIEE, ABSENTE, NON_MESURABLE = "liee", "absente", "non-mesurable"


class NothingMeasured(Exception):
    """Code de sortie 2 : les rangees sont coherentes mais ne portent rien a mesurer
    (aucun module de definition 2sxc, aucun reglage 2sxc)."""


# ---------------------------------------------------------------- SQL

def controler_select(sql):
    """Une seule instruction, en lecture, sans separateur ni mot interdit."""
    texte = sql.strip()
    if not re.match(r"select\s", texte, re.IGNORECASE):
        raise ValueError("une instruction doit commencer par SELECT")
    if ";" in texte or "--" in texte or "/*" in texte:
        raise ValueError("une instruction, sans separateur ni commentaire")
    hit = INTERDITS.search(texte)
    if hit:
        raise ValueError("mot refuse dans une instruction : %s" % hit.group(0))
    return texte


# ---------------------------------------------------------------- rangees

def lire_rangees(chemin):
    """JSONL (un objet par ligne) ou tableau JSON. UTF-8, BOM tolere."""
    with open(chemin, encoding="utf-8-sig") as fh:
        texte = fh.read().strip()
    if not texte:
        return []
    if texte[0] == "[":
        lignes = json.loads(texte)
    else:
        lignes = [json.loads(l) for l in texte.splitlines() if l.strip()]
    if not isinstance(lignes, list) or any(not isinstance(l, dict) for l in lignes):
        raise ValueError("%s : des objets JSON sont attendus" % chemin)
    return lignes


def controler_colonnes(nom, lignes):
    for index, ligne in enumerate(lignes):
        manquantes = [c for c in COLONNES[nom] if c not in ligne]
        if manquantes:
            raise ValueError("%s, ligne %d : colonne(s) manquante(s) %s"
                             % (nom, index + 1, ", ".join(manquantes)))


def en_entier(valeur, quoi):
    """Un entier venant d'un lecteur qui rend des chaines ('572') ou des nombres."""
    if valeur is None or valeur == "":
        return None
    if isinstance(valeur, bool):
        raise ValueError("%s : un entier est attendu, pas un booleen" % quoi)
    try:
        return int(str(valeur).strip())
    except ValueError:
        raise ValueError("%s : un entier est attendu, vu %r" % (quoi, valeur))


def en_booleen(valeur, quoi):
    if valeur is None or valeur == "":
        return False
    if isinstance(valeur, bool):
        return valeur
    texte = str(valeur).strip().casefold()
    if texte in ("true", "1"):
        return True
    if texte in ("false", "0"):
        return False
    raise ValueError("%s : un booleen est attendu, vu %r" % (quoi, valeur))


def en_texte(valeur):
    return "" if valeur is None else str(valeur).strip()


def en_guid(valeur):
    return en_texte(valeur).casefold()


def charger_releve(dossier):
    """Les dix rangees du releve, chacune verifiee. Un dossier incomplet est une erreur."""
    dossier = pathlib.Path(dossier)
    if not dossier.is_dir():
        raise ValueError("repertoire de releves introuvable : %s" % dossier)
    rangees = {}
    for nom in RELEVE_ORDRE + (SERVI,):
        chemin = dossier / (nom + ".jsonl")
        if not chemin.is_file():
            raise ValueError("rangee manquante : %s" % chemin)
        lignes = lire_rangees(chemin)
        controler_colonnes(nom, lignes)
        rangees[nom] = lignes
    return rangees


# ---------------------------------------------------------------- inventaire de l'arbre servi

def sur_jonction(chemin):
    """Vrai si le fichier ou un de ses parents est un point d'analyse : non franchi."""
    cur = os.path.abspath(chemin)
    while True:
        try:
            st = os.lstat(cur)
        except OSError:
            return False
        if getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return True
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


def api_de(data):
    """L'API Razor que la vue declare par `@inherits` : Razor12, Razor14, la valeur telle
    quelle si elle est d'une autre forme, '' si la vue n'en declare pas."""
    hit = RE_INHERITS.search(data)
    if not hit:
        return ""
    heritee = hit.group(1).decode("utf-8", "replace").strip()
    minuscule = heritee.casefold()
    if "razor14" in minuscule:
        return "Razor14"
    if "razor12" in minuscule:
        return "Razor12"
    return heritee


def inclus_de(data):
    """Les fichiers qu'un gabarit inclut, tels qu'il les ecrit."""
    return [m.decode("utf-8", "replace").strip()
            for m in RE_INCLUDE.findall(data)]


def inventaire(racine, sortie):
    """Une rangee JSONL par vue `.cshtml` de l'arbre servi. L'arbre est seulement lu."""
    racine = os.path.abspath(racine)
    sortie = os.path.abspath(sortie)
    if not os.path.isdir(racine):
        raise ValueError("racine introuvable : %s" % racine)
    if os.path.commonpath([racine, sortie]) == racine:
        raise ValueError("la sortie ne doit pas etre dans l'arbre servi : %s" % sortie)
    lignes, ignorees = [], []
    for repertoire, dossiers, fichiers in os.walk(racine, followlinks=False):
        dossiers.sort()
        for nom in sorted(fichiers):
            if not nom.casefold().endswith(".cshtml"):
                continue
            absolu = os.path.join(repertoire, nom)
            relatif = os.path.relpath(absolu, racine).replace(os.sep, "/")
            if sur_jonction(absolu):
                ignorees.append(relatif)
                continue
            with open(absolu, "rb") as fh:
                data = fh.read()
            lignes.append({"path": relatif, "size": len(data),
                           "sha256": hashlib.sha256(data).hexdigest(), "api": api_de(data),
                           "inclus": inclus_de(data)})
    lignes.sort(key=lambda l: l["path"].casefold())
    with open(sortie, "w", encoding="utf-8", newline="\n") as fh:
        for ligne in lignes:
            fh.write(json.dumps(ligne, ensure_ascii=False, sort_keys=True) + "\n")
    print("vues inventoriees : %d -> %s" % (len(lignes), sortie))
    if ignorees:
        print("NON INVENTORIEES (point d'analyse sur le chemin) : %d" % len(ignorees))
        for relatif in ignorees:
            print("  " + relatif)
    return 0


# ---------------------------------------------------------------- le recensement

def dossiers_de_app(app_id, app_name, entites):
    """Les dossiers servis possibles d'une application, l'entite fantome ecartee."""
    candidats = [en_texte(e.get("folder")) for e in entites
                 if en_entier(e.get("app_id"), "app_id") == app_id and en_texte(e.get("folder"))]
    return sorted({d for d in candidats if d.casefold() != app_name.casefold()})


def app_du_module(guid, app_preferee, applications):
    """L'application qu'un module d'application designe par le GUID de son nom.

    Un meme nom est porte par une application de chaque generation (une par zone :
    l'ancienne et l'actuelle). Le reglage du module ne dit pas laquelle : c'est la zone
    de l'application **de son groupe de contenu** qui les departage. Sans groupe, ou
    avec plusieurs candidates dans cette zone, le lien n'est pas mesurable : None.
    Rend (application retenue ou None, liste des candidates)."""
    candidats = [en_entier(a["app_id"], "app_id") for a in applications
                 if en_guid(a["app_name"]) == guid]
    if len(candidats) == 1:
        return candidats[0], candidats
    if len(candidats) > 1 and app_preferee is not None:
        zone = zone_de(app_preferee, applications)
        dans_la_zone = [en_entier(a["app_id"], "app_id") for a in applications
                        if en_guid(a["app_name"]) == guid and en_entier(a.get("zone_id"), "zone_id") == zone]
        if len(dans_la_zone) == 1:
            return dans_la_zone[0], candidats
    return None, candidats


def zone_de(app_id, applications):
    """La zone d'une application, ou None si elle n'est pas dans la table."""
    zones = [en_entier(a.get("zone_id"), "zone_id") for a in applications
             if en_entier(a["app_id"], "app_id") == app_id]
    return zones[0] if len(zones) == 1 else None


def portee_statique(index, entrees):
    """Les vues servies qu'on atteint en suivant les inclusions des vues d'entree.

    Une inclusion est resolue d'abord par rapport au dossier de la vue qui la declare,
    puis par rapport au dossier de l'application (Razor cherche les deux). Le serveur
    de fichiers ne distingue pas la casse : la recherche est faite sans casse, et le
    chemin servi est celui du disque. Ce qui n'est pas resolu est **nomme**, jamais
    abandone : une inclusion non resolue peut etre une vue qui n'est pas sur l'arbre."""
    vues, non_resolues, vus = set(), [], set()
    pile = list(entrees)
    while pile:
        chemin = pile.pop()
        if chemin.casefold() in vus:
            continue
        vus.add(chemin.casefold())
        vues.add(chemin)
        ligne = index.get(chemin.casefold())
        if ligne is None:
            continue
        dossier = os.path.dirname(chemin)
        racine = chemin.split("/")[0]
        for include in ligne.get("inclus") or []:
            trouve = None
            for base in (dossier, racine):
                candidat = os.path.normpath(os.path.join(base, include)).replace(os.sep, "/")
                trouve = index.get(candidat.casefold())
                if trouve is not None:
                    break
            if trouve is None:
                non_resolues.append({"source": chemin, "include": include})
            else:
                pile.append(trouve["path"])
    return sorted(vues), non_resolues


def recenser(rangees):
    """Le recensement : une ligne par module 2sxc, le renverse par vue servi."""
    reglages = {}
    for ligne in rangees["reglages"]:
        reglages.setdefault(en_entier(ligne["module_id"], "module_id"), {})[
            en_texte(ligne["setting_name"])] = en_texte(ligne["setting_value"])
    modules = {en_entier(l["module_id"], "module_id"): l for l in rangees["modules"]}
    onglets = {en_entier(l["tab_id"], "tab_id"): l for l in rangees["onglets"]}
    applications = rangees["applications"]
    entites_app = rangees["entites-application"]

    groupes, vues, contenus, poses = {}, {}, {}, {}
    for ligne in rangees["groupes-contenu"]:
        groupes.setdefault(en_guid(ligne["content_group_guid"]), []).append(ligne)
    for ligne in rangees["vues"]:
        vues.setdefault((en_entier(ligne["app_id"], "app_id"), en_guid(ligne["entity_guid"])),
                        []).append(ligne)
    for ligne in rangees["contenus-groupe"]:
        contenus.setdefault(en_entier(ligne["content_group_id"], "content_group_id"), []).append(ligne)
    for ligne in rangees["poses"]:
        poses.setdefault(en_entier(ligne["module_id"], "module_id"), []).append(ligne)
    servi = {en_texte(l["path"]): l for l in rangees[SERVI]}
    noms_apps = {en_entier(a["app_id"], "app_id"): en_texte(a["app_name"]) for a in applications}

    # Le perimetre est la definition (table `modules`). Un module qui porterait un reglage
    # 2sxc SANS definition 2sxc est garde et nomme : l'ecart est une information, pas un tri.
    module_ids = sorted(set(modules) | set(reglages))
    if not module_ids:
        raise NothingMeasured("aucun module n'est rendu par un controle 2sxc "
                              "ni ne porte un reglage 2sxc")

    resultat = []
    for module_id in module_ids:
        regl = reglages.get(module_id, {})
        info = modules.get(module_id, {})
        # --- les pages ou le module est pose : une pose ou une page supprimee n'est pas servie ---
        actives, supprimees, pages, titres = 0, 0, set(), set()
        for pose in poses.get(module_id, []):
            onglet = onglets.get(en_entier(pose["tab_id"], "tab_id"), {})
            if en_booleen(pose.get("is_deleted"), "is_deleted") or \
                    en_booleen(onglet.get("is_deleted"), "is_deleted"):
                supprimees += 1
                continue
            actives += 1
            # DNN stocke les titres encodes en HTML : ils sont relus tels qu'un visiteur les lit.
            pages.add(html.unescape(en_texte(onglet.get("tab_name"))) or "onglet %s" % pose["tab_id"])
            if en_texte(pose.get("module_title")):
                titres.add(html.unescape(en_texte(pose.get("module_title"))))

        # --- le groupe de contenu du module, son gabarit, la vue, le fichier servi ---
        etat, raison = LIEE, ""
        dossier = cible = fichier = api = ""
        app_vue = app_groupe = groupe_id = None
        vue = None
        guid_groupe = en_guid(regl.get("TsDynDataContentGroup"))
        if module_id not in modules:
            # Un reglage 2sxc sur un module dont la definition n'est pas dans le releve :
            # ce que DNN en rend n'est pas etabli ici. Il est nomme, pas fusionne.
            etat, raison = NON_MESURABLE, "le module n'a pas de definition 2sxc dans le releve"
        elif not regl:
            etat, raison = NON_MESURABLE, "le module ne porte aucun reglage 2sxc : rien a lier"
        elif not guid_groupe:
            etat, raison = NON_MESURABLE, "le module ne porte aucun groupe de contenu"
        else:
            trouves = groupes.get(guid_groupe, [])
            if not trouves:
                etat, raison = NON_MESURABLE, "le groupe de contenu n'est pas dans la base"
            elif len(trouves) > 1:
                etat, raison = NON_MESURABLE, "le groupe de contenu est ambigu (%d entites)" \
                    % len(trouves)
            else:
                groupe = trouves[0]
                groupe_id = en_entier(groupe["content_group_id"], "content_group_id")
                app_groupe = en_entier(groupe["app_id"], "app_id")
                guid_vue = en_guid(groupe.get("template_guid"))
                if not guid_vue:
                    etat, raison = NON_MESURABLE, "le groupe de contenu ne designe aucun gabarit"
                else:
                    trouvees = vues.get((app_groupe, guid_vue), [])
                    ailleurs = sorted({app for (app, guid) in vues if guid == guid_vue})
                    if not trouvees:
                        if ailleurs:
                            raison = ("le gabarit n'est pas dans l'application du groupe "
                                      "(porteur%s : %s)"
                                      % ("s" if len(ailleurs) > 1 else "",
                                         ", ".join("app %s" % a for a in ailleurs)))
                        else:
                            raison = "le gabarit n'est pas dans la base"
                        etat = NON_MESURABLE
                    elif len(trouvees) > 1:
                        etat, raison = NON_MESURABLE, \
                            "le gabarit est ambigu dans l'application du groupe (%d entites)" \
                            % len(trouvees)
                    else:
                        vue = trouvees[0]
                        app_vue = app_groupe
                        dossiers = dossiers_de_app(
                            app_groupe, noms_apps.get(app_groupe, ""), entites_app)
                        chemin = en_texte(vue.get("view_path")).replace("\\", "/").lstrip("/")
                        if not dossiers:
                            etat, raison = NON_MESURABLE, "l'application du gabarit n'a aucun dossier servi"
                        elif len(dossiers) > 1:
                            etat, raison = NON_MESURABLE, \
                                "le dossier de l'application du gabarit est ambigu (%s)" % ", ".join(dossiers)
                        elif not chemin:
                            etat, raison = NON_MESURABLE, "le gabarit ne porte aucun chemin de vue"
                        else:
                            dossier = dossiers[0]
                            cible = "%s/%s" % (dossier, chemin)
                            entree = servi.get(cible) or \
                                next((v for k, v in servi.items() if k.casefold() == cible.casefold()), None)
                            if entree is None:
                                etat, raison = ABSENTE, "le fichier n'est pas sur l'arbre servi"
                            else:
                                fichier, api = entree["path"], en_texte(entree.get("api"))

        guid_app = en_guid(regl.get("TsDynDataApp"))
        if guid_app:
            app_module, candidates = app_du_module(guid_app, app_groupe, applications)
        else:
            app_module, candidates = None, []
        resultat.append({
            "module_id": module_id,
            "definition": en_texte(info.get("definition_name")),
            "definition_key": en_texte(info.get("definition_key")),
            "module_supprime": en_booleen(info.get("is_deleted"), "is_deleted"),
            "reglages": sorted(regl),
            "titres": sorted(titres),
            "poses_actives": actives,
            "poses_supprimees": supprimees,
            "pages": sorted(pages),
            "app_module": app_module,
            "app_module_candidates": candidates,
            "app_groupe": app_groupe,
            "app_vue": app_vue,
            "groupe_contenu": groupe_id,
            "contenus": len(contenus.get(groupe_id, [])),
            "dossier": dossier,
            "vue": en_texte(vue.get("view_name")) if vue else "",
            "chemin_vue": en_texte(vue.get("view_path")) if vue else "",
            "fichier_servi": fichier,
            "api": api,
            "etat": etat,
            "raison": raison,
        })

    # --- le renverse : quelle vue servi est rendue par quel module pose ---
    rendues, liees_non_posees = {}, {}
    for ligne in resultat:
        if ligne["etat"] != LIEE:
            continue
        cible = ligne["fichier_servi"]
        if ligne["poses_actives"] and not ligne["module_supprime"]:
            rendues.setdefault(cible, []).append(ligne["module_id"])
        else:
            liees_non_posees.setdefault(cible, []).append(ligne["module_id"])
    # Une vue liee a un module pose ET a un module sans pose active est RENDUE : elle
    # n'est comptee que dans la premiere partition.
    liees_non_posees = {k: v for k, v in liees_non_posees.items() if k not in rendues}
    sans_module = sorted(p for p in servi if p not in rendues and p not in liees_non_posees)

    # --- les applications : ce que le releve n'atteint pas ---
    apps = {}
    for ligne in resultat:
        for cle in ("app_module", "app_vue"):
            app_id = ligne[cle]
            if app_id is None:
                continue
            entree = apps.setdefault(app_id, {"modules": set(), "poses": set(), "vues_liees": set()})
            entree["modules"].add(ligne["module_id"])
            if ligne["poses_actives"] and not ligne["module_supprime"]:
                entree["poses"].add(ligne["module_id"])
            if cle == "app_vue" and ligne["fichier_servi"]:
                entree["vues_liees"].add(ligne["fichier_servi"])
    applications_rec = {}
    for app_id, entree in sorted(apps.items()):
        dossiers = dossiers_de_app(app_id, noms_apps.get(app_id, ""), entites_app)
        prefixe = dossiers[0].casefold() + "/" if len(dossiers) == 1 else None
        sous = sorted(p for p in servi if prefixe and p.casefold().startswith(prefixe))
        rendues_app = sorted(p for p in sous if p in rendues)
        posee = bool(entree["poses"])
        applications_rec[str(app_id)] = {
            "dossier": dossiers[0] if len(dossiers) == 1 else "",
            "dossiers_candidates": dossiers,
            "modules": sorted(entree["modules"]),
            "modules_poses": sorted(entree["poses"]),
            "module_pose": posee,
            "vues_servies": sous,
            "vues_rendues": rendues_app,
            # Les autres vues de l'application : atteignables par l'URL d'un module pose
            # (vue de detail, liste alternative), jamais par un releve statique.
            "atteignables_non_mesurees": sorted(p for p in sous if p not in rendues) if posee else [],
        }
    # --- la portee statique : ce que les vues d'entree des modules poses atteignent ---
    index = {p.casefold(): l for p, l in servi.items()}
    vues_portee, non_resolues = portee_statique(index, sorted(rendues))
    apis_portee = {}
    api_par_vue = {}
    for chemin in vues_portee:
        api = en_texte((index.get(chemin.casefold()) or {}).get("api")) or "inconnue"
        api_par_vue[chemin] = api
        apis_portee[api] = apis_portee.get(api, 0) + 1
    portee = {"vues": vues_portee, "apis": dict(sorted(apis_portee.items())),
              "api_par_vue": api_par_vue,
              "inclusions_non_resolues": non_resolues}

    return {"modules": resultat,
            # Modules portant un reglage 2sxc sans definition 2sxc dans le releve : attendu vide.
            "reglages_hors_definition": sorted(set(reglages) - set(modules)),
            "applications": applications_rec,
            "vues_rendues": {k: sorted(v) for k, v in sorted(rendues.items())},
            "vues_liees_sans_pose_active": {k: sorted(v) for k, v in sorted(liees_non_posees.items())},
            "vues_servies": len(servi),
            "vues_servies_sans_module": sans_module,
            "portee_statique": portee,
            "inclusions_non_resolues": non_resolues}


def afficher(rec, sortie=None):
    """Le recensement en Markdown : comptes, une ligne par module, le renverse."""
    if sortie is None:
        sortie = sys.stdout
    modules = rec["modules"]
    emplacement = lambda l: "%d" % l["poses_actives"] + (" (+%d supprimee)" % l["poses_supprimees"]
                                                         if l["poses_supprimees"] else "")
    def ecrire(texte=""):
        sortie.write(texte + "\n")
    # Un nom de vue peut contenir un barre verticale (« Text | image 2:1 ») : dans une
    # table Markdown, un barre verticale non echappe coupe la cellule en deux.
    def cell(valeur):
        return str(valeur).replace("|", "\\|").replace("\r", "").replace("\n", " ")
    etats = [l["etat"] for l in modules]
    posees = [l for l in modules if l["poses_actives"] and not l["module_supprime"]]
    avec_reglage = sum(1 for l in modules if l["reglages"])
    ecrire("RECENSEMENT module -> page -> vue -> fichier servi")
    ecrire("  modules de definition 2sxc : %d (%d portent un reglage 2sxc, %d n'en portent aucun)"
           % (len(modules), avec_reglage, len(modules) - avec_reglage))
    ecrire("  poses sur une page active : %d ; sans pose active : %d" % (len(posees), len(modules) - len(posees)))
    ecrire("  lien vers une vue : %d liee(s), %d absente(s), %d non mesurable(s)"
           % (etats.count(LIEE), etats.count(ABSENTE), etats.count(NON_MESURABLE)))
    # Les 256 vues servies se partagent en trois blocs qui s'additionnent.
    ecrire("  vues servies : %d = rendues par un module pose : %d, liees a un module sans pose "
           "active : %d, sans module : %d"
           % (rec["vues_servies"], len(rec["vues_rendues"]),
              len(rec["vues_liees_sans_pose_active"]), len(rec["vues_servies_sans_module"])))
    ecrire()
    ecrire("| module | definition | titre | poses | application (dossier) | vue | fichier servi | API | etat |")
    ecrire("|---|---|---|---|---|---|---|---|---|")
    for l in modules:
        ecrire("| %s |" % " | ".join(cell(c) for c in (
            l["module_id"], l["definition"] or "-", " / ".join(l["titres"]) or "-",
            emplacement(l), l["dossier"] or "-", l["vue"] or "-",
            l["fichier_servi"] or "-", l["api"] or "-", l["etat"])))
    if rec.get("reglages_hors_definition"):
        ecrire()
        ecrire("REGLAGES 2SXC SUR UN MODULE D'AUTRE DEFINITION (attendu : aucun) : %s"
               % ", ".join(str(i) for i in rec["reglages_hors_definition"]))
    blocs = [(NON_MESURABLE, "LIENS NON MESURABLES"), (ABSENTE, "VUES ABSENTES DE L'ARBRE SERVI")]
    for etat, titre in blocs:
        lignes = [l for l in modules if l["etat"] == etat]
        if not lignes:
            continue
        ecrire()
        ecrire("%s (%d) :" % (titre, len(lignes)))
        for l in lignes:
            ecrire("  - module %d : %s" % (l["module_id"], l["raison"]))
    ecrire()
    ecrire("VUES SERVIES RENDUES PAR UN MODULE POSE (%d) :" % len(rec["vues_rendues"]))
    apis = {}
    for chemin, ids in sorted(rec["vues_rendues"].items()):
        api = next(l["api"] for l in posees if l["fichier_servi"] == chemin)
        apis[api or "inconnue"] = apis.get(api or "inconnue", 0) + 1
        ecrire("  - `%s` (%s) : module %s" % (chemin, api or "API inconnue",
                                               ", ".join(str(i) for i in ids)))
    ecrire("  par API : %s" % ", ".join("%s %d" % kv for kv in sorted(apis.items())))
    portee = rec.get("portee_statique") or {}
    if portee:
        ecrire("  portee statique (vues d'entree + inclusions) : %d vue(s) -- %s"
               % (len(portee["vues"]),
                  ", ".join("%s %d" % kv for kv in sorted(portee["apis"].items()))))
        for vue in portee["vues"]:
            if vue not in rec["vues_rendues"]:
                ecrire("      inclus : `%s` (%s)" % (vue, portee["api_par_vue"].get(vue, "inconnue")))
    if portee.get("inclusions_non_resolues"):
        ecrire("  inclusions NON RESOLUES : %d" % len(portee["inclusions_non_resolues"]))
        for manquant in portee["inclusions_non_resolues"]:
            ecrire("      %s inclut %s" % (manquant["source"], manquant["include"]))
    if rec["vues_liees_sans_pose_active"]:
        ecrire()
        ecrire("VUES LIEES A AUCUN MODULE POSE (%d) : %s"
               % (len(rec["vues_liees_sans_pose_active"]),
                  ", ".join("`%s` (module %s)" % (c, ", ".join(str(i) for i in ids))
                            for c, ids in sorted(rec["vues_liees_sans_pose_active"].items()))))
    ecrire()
    ecrire("APPLICATIONS DES MODULES (ce que le releve n'atteint pas) :")
    for app_id, a in sorted(rec["applications"].items(), key=lambda kv: int(kv[0])):
        candidats = a["dossiers_candidates"]
        # Trois cas, qui ne se confondent pas : un dossier, plusieurs, aucun.
        nom_dossier = a["dossier"] or ("dossier ambigu (%s)" % ", ".join(candidats)
                                      if candidats else "sans dossier servi")
        if not a["module_pose"]:
            ecrire("  - app %s (%s) : %d vues servies, AUCUN module pose : aucune n'est rendue "
                   "par un module ; modules %s"
                   % (app_id, nom_dossier, len(a["vues_servies"]),
                      ", ".join(str(m) for m in a["modules"])))
            continue
        ecrire("  - app %s (%s) : %d vues servies, %d rendue(s) par un module pose, %d atteignables "
               "par l'URL du module et NON MESUREES ; modules poses %s"
               % (app_id, nom_dossier, len(a["vues_servies"]),
                  len(a["vues_rendues"]), len(a["atteignables_non_mesurees"]),
                  ", ".join(str(m) for m in a["modules_poses"])))


# ---------------------------------------------------------------- commandes

def commande_sql(args):
    for _nom, sql, _colonnes in REQUETES:
        controler_select(sql)
    if args.sortie:
        dossier = pathlib.Path(args.sortie)
        dossier.mkdir(parents=True, exist_ok=True)
        for nom, sql, _colonnes in REQUETES:
            with open(dossier / (nom + ".sql"), "w", encoding="ascii", newline="\n") as fh:
                fh.write(sql + ";\n")
        print("ecrit dans %s : %d instructions" % (dossier, len(REQUETES)))
    else:
        for _nom, sql, _colonnes in REQUETES:
            print(sql + ";")
            print()
    return 0


def commande_inventaire(args):
    return inventaire(args.racine, args.sortie)


def commande_census(args):
    rec = recenser(charger_releve(args.releves))
    afficher(rec)
    if args.sortie:
        with open(args.sortie, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
    return 0


def commande_compare(args):
    a, b = pathlib.Path(args.a), pathlib.Path(args.b)
    ecarts = []
    for nom in RELEVE_ORDRE + (SERVI,):
        chemins = (a / (nom + ".jsonl"), b / (nom + ".jsonl"))
        if not all(c.is_file() for c in chemins):
            raise ValueError("rangee manquante : %s" % " ou ".join(
                str(c) for c in chemins if not c.is_file()))
        cle = lambda l: json.dumps(l, sort_keys=True, ensure_ascii=False)
        la, lb = sorted(cle(l) for l in lire_rangees(chemins[0])), \
            sorted(cle(l) for l in lire_rangees(chemins[1]))
        if la != lb:
            ecarts.append("%s : %d ligne(s) en A, %d en B" % (nom, len(la), len(lb)))
    if ecarts:
        print("DIFFERENT :")
        for ecart in ecarts:
            print("  " + ecart)
        return 3
    print("IDENTIQUE : les %d rangees portent les memes lignes" % (len(RELEVE_ORDRE) + 1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sous = ap.add_subparsers(dest="commande", required=True)

    p = sous.add_parser("sql", help="imprime les SELECT du releve")
    p.add_argument("--sortie", help="dossier ou ecrire un .sql par instruction")
    p.set_defaults(func=commande_sql)

    p = sous.add_parser("inventaire", help="inventorie les vues de l'arbre servi")
    p.add_argument("--racine", required=True, help="dossier 2sxc servi")
    p.add_argument("--sortie", required=True, help="servi.jsonl a ecrire (hors de l'arbre servi)")
    p.set_defaults(func=commande_inventaire)

    p = sous.add_parser("census", help="recense module -> page -> vue -> fichier servi")
    p.add_argument("--releves", required=True, help="dossier des rangees du releve")
    p.add_argument("--sortie", help="recensement JSON a ecrire")
    p.set_defaults(func=commande_census)

    p = sous.add_parser("compare", help="compare deux repertoires de releves")
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.set_defaults(func=commande_compare)

    args = ap.parse_args(argv)
    try:
        return args.func(args)
    except NothingMeasured as exc:
        print("RIEN A MESURER : %s" % exc)
        return 2
    except (ValueError, OSError) as exc:
        print("ERREUR : %s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
