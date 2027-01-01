#!/usr/bin/env python3
"""Export du site vers le CSV, hors ligne (#2813, P24-206).

    python -I -X utf8 tools/2813-p24-206-export-site-csv.py --releve F [--releve F ...]
    python -I -X utf8 tools/2813-p24-206-export-site-csv.py --releve F --out D
    python -I -X utf8 tools/2813-p24-206-export-site-csv.py --releve F --appliquer
    python -I -X utf8 tools/2813-p24-206-export-site-csv.py --selftest

Std-lib seule, hors ligne, aucun artefact requis.

CE QUE FAIT L'OUTIL

  L'entree est un RELEVE DU SITE : l'export XML natif d'un type 2sxc
  (`<SexyContentData><Entity Type="Fallacy">…`), obtenu sur le serveur et copie dans le
  depot. Le releve porte les huit langues : l'API de donnees n'en rend qu'une a la fois,
  l'export XML les porte toutes (c'est la forme mesuree dans
  `Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_*.xml`).

  L'outil lit les FICHES (les entites dont `Original` est vide) et leurs VERSIONS ELUES
  (les entites dont `Original` est rempli et `State` vaut `elected`), compare au CSV du
  depot, et n'ecrit que les CELLULES CHANGEES. L'ecriture cellule par cellule est celle
  de P24-78 (`tools/2457-p24-78-proposition-pr.py`), reprise telle quelle : le module est
  charge, ses octets sont les nôtres, son verificateur independant est le notre.

  LE CONFLIT. Une cellule dont la valeur de depot differe de la valeur de la fiche
  (l'etat du site au dernier export) ET dont la valeur de la version elue differe aussi
  a la fois de la fiche : le depot et le site ont change le meme champ depuis le dernier
  export. Elle est LISTEE, jamais ecrite. Des qu'un conflit existe, RIEN n'est ecrit :
  le lot est refuse entier, pas cellule par cellule.

  LA LANGUE. Une version elue porte le champ `Langue` : c'est lui qui dit dans quelle
  colonne ecrire. 2sxc ecrit TOUTES les versions dans la langue principale du site, si
  bien qu'une `Langue` absente ne veut pas dire « francais » : elle ne veut rien dire.
  Une version elue sans `Langue` declaree est donc REFUSEE, et le refus porte sur le
  LOT ENTIER (contre-revue po-2023, 01/01). Deuter sur la colonne francaise etait
  possible, et silencieux.

  LA POSE. Les octets a ecrire sont tous calcules et verifies (par P24-78) AVANT la
  premiere pose. Chaque fichier est ecrit sous un nom temporaire, dans le dossier de
  sa cible, et les cibles ne sont remplacees que lorsque TOUS les temporaires sont
  poses. Un echec — au second fichier comme au premier — ne laisse donc aucun lot
  partiel : les cibles sont remises a leur etat d'origine, et cet etat est VERIFIE
  avant d'annoncer quoi que ce soit. « rien n'a ete ecrit » est une mesure, jamais une
  promesse.

LES QUATRE VERDICTS DU GRAIN (#2813)

  1. un releve sans changement rend un CSV identique a l'octet ;
  2. une version elue change UNE cellule et une seule ;
  3. une version anglaise ne change QUE la colonne anglaise ;
  4. un conflit est liste et rien n'est ecrit.

CE QUE L'OUTIL NE FAIT PAS

  Il n'ecrit que les TROIS jeux qui portent les champs de version (`Fallacy`,
  `Virtue`, `Scenario`) et seulement leurs CHAMPS TEXTUELS, tels que l'export les ecrit
  par culture. Les relations (`Parent`, `Category`, `Subcategory`) et les valeurs non
  textuelles (`Card`, `Order`) ne sont pas comparees : l'export les ecrit dans le seul
  bloc `fr-FR`, et le CSV les porte sous d'autres noms.

SOURCES. Issue #2813 (grain P24-206) ; decisions du proprietaire des 30/12 (commentaires
c.8222411536 et c.8222910455 de #2457) ; type d'identite pose en P24-205
(`Reason`, `State`, `Langue` sur les trois types de fiches) ; table de correspondance
CSV <-> site lue dans `Generation/Converters/Argumentum.AssetConverter/Dnn2sxc/Dnn2sxcConfig.cs`
(`Cultures` des quatre taxonomies) ; ecriture cellule par cellule : P24-78.
"""

import argparse
import importlib.util
import json
import os
import sys
import xml.etree.ElementTree as ET

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
CHEMIN_P78 = os.path.join(ICI, "2457-p24-78-proposition-pr.py")

BOM = b"\xef\xbb\xbf"

# La marque d'un fichier illisible : elle n'est jamais egale a elle-meme ailleurs,
# mais elle se compare par identite — deux mesures de la meme cible rendent la meme
# marque, ce qui suffit a dire « cette cible n'a pas bouge ».
INCONNU = object()

# Les huit cultures du corpus, et le code court que portent le champ `Langue` d'une
# version et les colonnes du CSV. Mesure : `Dnn2sxcConfig.cs` (les huit entrees `Cultures`
# de chaque taxonomie) et les en-tetes REELS des trois CSV.
CULTURE_CODE = {
    "fr-FR": "fr",
    "en-US": "en",
    "ru-RU": "ru",
    "pt-BR": "pt",
    "es-ES": "es",
    "ar-SA": "ar",
    "fa-IR": "fa",
    "zh-CN": "zh",
}
CODE_CULTURE = {code: cult for cult, code in CULTURE_CODE.items()}

# Les trois jeux qui portent les champs de version. `cle` est la colonne du CSV qui
# joint la fiche au releve ; `cle_site` est l'element que l'export ecrit pour cette
# meme cle (`ScenarioGuid` pour les scenarii, `Pk` sinon).
JEUX = {
    "Fallacies": {
        "type": "Fallacy",
        "path": "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv",
        "cle": "PK",
        "cle_site": "Pk",
    },
    "Virtues": {
        "type": "Virtue",
        "path": "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv",
        "cle": "pk",
        "cle_site": "Pk",
    },
    "Scenarii": {
        "type": "Scenario",
        "path": "Cards/Scenarii/Argumentum Scenarii - Cards.csv",
        "cle": "guid",
        "cle_site": "ScenarioGuid",
    },
}

ETAT_ELU = "elected"


def colonnes(type_jeu: str, code: str) -> dict:
    """Les colonnes du CSV que le champ du site alimente, pour une langue.

    La table est lisible dans `Dnn2sxcConfig.cs` : les expressions de culture nomment
    la colonne CSV pour chaque element ecrit. Les trois exceptions sont les colonnes
    francaises et anglaises des scenarii (le CSV ne les suffixe pas de la meme facon).
    """
    if type_jeu == "Fallacy":
        return {
            "Name": "text_%s" % code,
            "Description": "desc_%s" % code,
            "Example": "example_%s" % code,
        }
    if type_jeu == "Virtue":
        return {
            "Name": "title_%s" % code,
            "Description": "description_%s" % code,
            "Example": "remark_%s" % code,
        }
    if type_jeu == "Scenario":
        if code == "fr":
            return {
                "Title": "titre",
                "Context": "contexte",
                "Issue": "enjeu",
                "Suggestion": "suggestion",
                "SmoothTalker": "baratineur",
                "Drawer": "piocheur",
            }
        if code == "en":
            return {
                "Title": "title",
                "Context": "context",
                "Issue": "issue",
                "Suggestion": "suggestion_en",
                "SmoothTalker": "smoothTalker",
                "Drawer": "drawer",
            }
        return {
            "Title": "title_%s" % code,
            "Context": "context_%s" % code,
            "Issue": "issue_%s" % code,
            "Suggestion": "suggestion_%s" % code,
            "SmoothTalker": "smoothTalker_%s" % code,
            "Drawer": "drawer_%s" % code,
        }
    raise ValueError("type de fiche inconnu : %s" % type_jeu)


# ---------------------------------------------------------------- P24-78
_P78 = None


def p78():
    """Le module de P24-78 : l'ecriture cellule par cellule, reprise telle quelle."""
    global _P78
    if _P78 is None:
        if not os.path.exists(CHEMIN_P78):
            raise RuntimeError("P24-78 est absent : %s" % CHEMIN_P78)
        spec = importlib.util.spec_from_file_location("p24_78_proposition_pr", CHEMIN_P78)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _P78 = module
    return _P78


# ---------------------------------------------------------------- le releve
class Entite:
    """Une entite du releve : son type, son guid, sa culture, ses champs."""

    __slots__ = ("type", "guid", "culture", "champs")

    def __init__(self, type_, guid, culture, champs):
        self.type = type_
        self.guid = guid
        self.culture = culture
        self.champs = champs

    @property
    def version(self) -> bool:
        """Une version est une entite dont `Original` est rempli (modele du 30/12)."""
        return bool(self.champs.get("Original", "").strip())

    @property
    def original(self) -> str:
        return self.champs.get("Original", "").strip()

    @property
    def etat(self) -> str:
        return self.champs.get("State", "").strip()

    def code(self) -> str:
        """La langue DECLAREE de la version : le champ `Langue`, vide s'il est absent.

        Le repli sur la culture est INTERDIT : 2sxc ecrit toutes les versions dans la
        langue principale du site, si bien qu'une `Langue` absente ne veut pas dire
        « francais » — elle ne veut rien dire (contre-revue po-2023, 01/01). Le
        repli, lui, existe pour l'affichage : voir `langue_affichee`.
        """
        return self.champs.get("Langue", "").strip()

    def langue_affichee(self) -> str:
        """La langue pour l'affichage : la declaree, sinon celle de l'entite."""
        return self.code() or CULTURE_CODE.get(self.culture, "")

    def etiquette(self) -> str:
        return "%s guid=%s langue=%s" % (self.type, self.guid or "?",
                                         self.langue_affichee() or "?")


def lire_releve(chemins) -> list:
    """Lit un ou plusieurs exports XML natifs. Leve ValueError si le XML est illisible."""
    entites = []
    for chemin in chemins:
        try:
            arbre = ET.parse(chemin)
        except ET.ParseError as exc:
            raise ValueError("%s : XML illisible (%s)" % (chemin, exc))
        racine = arbre.getroot()
        noeuds = racine.iter("Entity")
        for noeud in noeuds:
            type_ = (noeud.get("Type") or "").strip()
            champs = {}
            for enfant in noeud:
                # Un element present mais vide vaut la chaine vide ; un element ABSENT
                # est une information absente, pas une valeur vide : la distinction
                # decide qu'une version sans `Example` n'ecrase pas l'exemple du CSV.
                champs[enfant.tag] = enfant.text or ""
            entites.append(Entite(
                type_,
                champs.get("Guid", "").strip(),
                champs.get("Language", "").strip(),
                champs,
            ))
    return entites


# ---------------------------------------------------------------- le CSV
def lire_csv(chemin: str, module):
    """Les octets du CSV, ses enregistrements, son en-tete, et l'index de la cle."""
    raw = open(chemin, "rb").read()
    bom = raw.startswith(BOM)
    body = raw[len(BOM):] if bom else raw
    records = module.scan(body)
    if not records:
        raise ValueError("%s : fichier vide" % chemin)
    header = [module.decode_cell(body, c) for c in records[0].cells]
    return raw, bom, body, records, header


def index_cle(body: bytes, records: list, header: list, cle: str, module) -> dict:
    """La jointure cle -> index d'enregistrement. Les cles dupliquees sont refusees."""
    if cle not in header:
        raise ValueError("la cle « %s » n'est pas dans l'en-tete du fichier" % cle)
    if header.count(cle) > 1:
        raise ValueError("la colonne de cle « %s » apparait %d fois dans l'en-tete"
                         % (cle, header.count(cle)))
    ki = header.index(cle)
    table = {}
    doublons = set()
    for ridx in range(1, len(records)):
        rec = records[ridx]
        if ki >= len(rec.cells):
            continue
        valeur = module.decode_cell(body, rec.cells[ki])
        if valeur in table:
            doublons.add(valeur)
        table[valeur] = ridx
    for valeur in sorted(doublons):
        table[valeur] = None
    return table


# ---------------------------------------------------------------- le plan
class Refus(Exception):
    """Un refus nomme : rien n'est ecrit."""


def construire_plan(entites: list, repo: str, module) -> dict:
    """Compare le releve aux CSV du depot. Ne rien ecrire ici.

    Rend un plan : par jeu, la liste des changements (cellule visee, valeur du site) et
    la liste des conflits. Un changement porte le `span` de la cellule : l'ecriture
    remplace l'octet, jamais la ligne, jamais le fichier.
    """
    plan = {"jeux": {}, "conflits": [], "anomalies": [], "mesures": {}}

    par_type = {}
    for entite in entites:
        par_type.setdefault(entite.type, []).append(entite)

    for nom, conf in JEUX.items():
        type_jeu = conf["type"]
        brut = par_type.get(type_jeu, [])
        fiches = {}
        versions = []
        sans_cle = 0
        for entite in brut:
            if entite.version:
                versions.append(entite)
                continue
            cle = entite.champs.get(conf["cle_site"], "").strip()
            if not cle:
                # Les noeuds de groupe synthetises par l'export n'ont pas de rangee
                # au CSV : ils ne sont pas des fiches a reecrire.
                sans_cle += 1
                continue
            fiche = fiches.setdefault(entite.guid, {"cle": cle, "cultures": {}})
            if entite.culture:
                fiche["cultures"].setdefault(entite.culture, entite)
        plan["mesures"][nom] = {
            "entites": len(brut),
            "fiches": len(fiches),
            "versions": len(versions),
            "sans_cle": sans_cle,
        }

        chemin = os.path.join(repo, conf["path"])
        if not brut:
            # Le releve ne porte pas ce type : ce jeu n'a rien a dire. Son CSV n'est
            # meme pas demande — un releve de fallacies ne doit pas exiger les scenarii.
            plan["jeux"][nom] = {"chemin": chemin, "changes": [], "deja": []}
            continue
        if not os.path.exists(chemin):
            raise Refus("le fichier %s est absent du depot" % conf["path"])
        raw, bom, body, records, header = lire_csv(chemin, module)
        table = index_cle(body, records, header, conf["cle"], module)
        changements = []
        deja = []
        vues = set()

        for version in versions:
            fiche = fiches.get(version.original)
            if fiche is None:
                plan["anomalies"].append(
                    "%s : version sans fiche (Original=%s) — ecartee"
                    % (nom, version.original or "?"))
                continue
            if version.etat != ETAT_ELU:
                continue
            code = version.code()
            if not code:
                # Une version elue sans `Langue` declaree : la colonne visee est
                # AMBIGUE. Deviner le francais (le repli sur la culture) ecrirait
                # dans la mauvaise colonne sans rien signaler ; le refus porte sur
                # le lot entier (contre-revue po-2023, 01/01).
                raise Refus("%s : version elue sans langue declaree (champ `Langue` vide) — le lot est refuse entier" % nom)
            if code not in CODE_CULTURE:
                plan["anomalies"].append(
                    "%s : version de langue inconnue (« %s ») — ecartee"
                    % (nom, code or "?"))
                continue
            if (fiche["cle"], code) in vues:
                plan["conflits"].append({
                    "jeu": nom,
                    "cle": fiche["cle"],
                    "colonne": None,
                    "motif": "deux versions elues pour la meme fiche et la meme langue",
                })
                continue
            vues.add((fiche["cle"], code))
            base = fiche["cultures"].get(CODE_CULTURE[code])
            if base is None:
                plan["anomalies"].append(
                    "%s : pas de fiche de reference en %s pour la cle %s — version ecartee"
                    % (nom, code, fiche["cle"]))
                continue
            ridx = table.get(fiche["cle"])
            if ridx is None:
                if fiche["cle"] in table:
                    plan["anomalies"].append(
                        "%s : cle dupliquee dans le CSV (%s) — version ecartee"
                        % (nom, fiche["cle"]))
                else:
                    plan["anomalies"].append(
                        "%s : cle absente du CSV (%s) — version ecartee"
                        % (nom, fiche["cle"]))
                continue
            rec = records[ridx]
            for champ_site, colonne in colonnes(type_jeu, code).items():
                if champ_site not in version.champs or champ_site not in base.champs:
                    # Un champ absent d'un des deux bouts est une information absente :
                    # on ne compare pas, on n'ecrit pas.
                    continue
                if colonne not in header:
                    raise Refus("%s : la colonne « %s » est absente de l'en-tete du CSV"
                                % (nom, colonne))
                ci = header.index(colonne)
                if ci >= len(rec.cells):
                    plan["anomalies"].append(
                        "%s : enregistrement trop court pour la colonne « %s » — ecartee"
                        % (nom, colonne))
                    continue
                span = rec.cells[ci]
                valeur_depot = module.decode_cell(body, span)
                valeur_site = version.champs[champ_site]
                valeur_base = base.champs[champ_site]
                if valeur_site == valeur_base:
                    continue
                if valeur_depot == valeur_base:
                    changements.append({
                        "p": {"proposed_value": valeur_site},
                        "ridx": ridx,
                        "ci": ci,
                        "span": span,
                        "actual": valeur_depot,
                        "cle": fiche["cle"],
                        "colonne": colonne,
                        "champ_site": champ_site,
                        "langue": code,
                        "base": valeur_base,
                        "site": valeur_site,
                    })
                elif valeur_depot == valeur_site:
                    deja.append({
                        "cle": fiche["cle"],
                        "colonne": colonne,
                        "langue": code,
                    })
                else:
                    plan["conflits"].append({
                        "jeu": nom,
                        "cle": fiche["cle"],
                        "colonne": colonne,
                        "motif": ("le depot et le site ont change le champ depuis le "
                                  "dernier export"),
                        "depot": valeur_depot,
                        "site": valeur_site,
                        "base": valeur_base,
                    })

        plan["jeux"][nom] = {
            "chemin": chemin,
            "raw": raw,
            "bom": bom,
            "body": body,
            "records": records,
            "header": header,
            "changes": changements,
            "deja": deja,
        }
    return plan


# ---------------------------------------------------------------- l'ecriture
SUFFIX_TEMP = ".p24-206.tmp"


class ErreurEcriture(Exception):
    """Une pose a echoue : le lot a ete remis en l'etat, et l'etat est dit.

    `intact` dit si le retour a l'etat initial a ete VERIFIE octet par octet.
    Annoncer « rien n'a ete ecrit » sans cette verification serait une affirmation,
    pas une mesure (contre-revue po-2023, 01/01).
    """

    def __init__(self, message, chemins, intact):
        Exception.__init__(self, message)
        self.chemins = chemins
        self.intact = intact


def _octets_existants(chemin: str):
    """Les octets d'un fichier ; None s'il n'existe pas ; INCONNU s'il est illisible."""
    try:
        with open(chemin, "rb") as fh:
            return fh.read()
    except FileNotFoundError:
        return None
    except OSError:
        return INCONNU


def _preparer(plan: dict, module, out: str, appliquer: bool) -> list:
    """Calcule et verifie TOUTES les poses, sans ecrire un seul octet.

    `apply_plan` (P24-78) relit les octets qu'il va ecrire : une verification en
    echec doit tomber AVANT la premiere pose, sinon le lot peut etre a moitie pose.
    Les cibles et leurs octets d'origine sont releves ici : la remise en l'etat apres
    un echec a besoin des deux.
    """
    poses = []
    for nom, jeu in plan["jeux"].items():
        if "raw" not in jeu:
            continue
        if not jeu["changes"]:
            if not out:
                continue
            apres = jeu["raw"]
        else:
            apres, _attendu = module.apply_plan(jeu)
        if out:
            if not os.path.isdir(out):
                os.makedirs(out, exist_ok=True)
            chemin = os.path.join(out, os.path.basename(jeu["chemin"]))
        elif appliquer and jeu["changes"]:
            chemin = jeu["chemin"]
        else:
            continue
        poses.append({
            "chemin": chemin,
            "octets": apres,
            "change": bool(jeu["changes"]),
            "origine": _octets_existants(chemin),
        })
    return poses


def _poser(poses: list) -> list:
    """Pose les fichiers prepares. Un echec ne laisse aucun lot partiel.

    Chaque fichier est ecrit d'abord sous un nom temporaire, dans le dossier de sa
    cible ; les cibles ne sont remplacees que lorsque TOUS les temporaires sont
    poses. Si une pose echoue, les cibles deja remplacees sont remises a leur etat
    d'origine, les temporaires sont retires, et l'etat obtenu est MESURE.
    """
    if not poses:
        return []
    temporaires = []
    remplacees = []
    try:
        for pose in poses:
            temporaire = pose["chemin"] + SUFFIX_TEMP
            with open(temporaire, "wb") as fh:
                fh.write(pose["octets"])
            temporaires.append((temporaire, pose["chemin"]))
        for temporaire, cible in temporaires:
            os.replace(temporaire, cible)
            remplacees.append(cible)
    except OSError as exc:
        message = "%s" % exc
    else:
        return [(pose["chemin"], pose["change"]) for pose in poses]

    # --- l'echec : on remet le lot en l'etat, puis on le MESURE
    for temporaire, _cible in temporaires:
        try:
            if os.path.exists(temporaire):
                os.remove(temporaire)
        except OSError:
            pass
    for pose in poses:
        if pose["chemin"] not in remplacees:
            continue
        try:
            if pose["origine"] is None:
                os.remove(pose["chemin"])
            else:
                with open(pose["chemin"], "wb") as fh:
                    fh.write(pose["origine"])
        except OSError:
            pass
    intact = True
    for pose in poses:
        if pose["chemin"] not in remplacees:
            continue
        if _octets_existants(pose["chemin"]) != pose["origine"]:
            intact = False
            break
    raise ErreurEcriture(message, [pose["chemin"] for pose in poses], intact)


def ecrire(plan: dict, module, out: str, appliquer: bool) -> list:
    """Applique les changements et rend la liste des fichiers ecrits.

    Le verificateur de P24-78 relit les deux fichiers en octets : meme BOM, meme
    nombre d'enregistrements, memes terminateurs, et EXACTEMENT les cellules attendues
    differentes. Une verification en echec = rien n'est ecrit.

    Un conflit interdit TOUTE ecriture : le lot est refuse entier. Le controle est
    ici, dans l'ecriture, et pas seulement dans la ligne de commande — un appelant
    qui oublierait le test prealable n'ecrirait pas non plus.

    La pose est en deux temps : tout est prepare et verifie, puis tout est pose.
    Un echec au second fichier ne laisse donc aucun lot partiel derriere lui.
    """
    if plan["conflits"]:
        return []
    return _poser(_preparer(plan, module, out, appliquer))


# ---------------------------------------------------------------- le rapport
def decrire(plan: dict, module) -> list:
    lignes = []
    for nom, jeu in plan["jeux"].items():
        mesures = plan["mesures"][nom]
        lignes.append(
            "%s : %d entite(s) relevee(s), %d fiche(s), %d version(s), %d sans cle ; "
            "%d cellule(s) a ecrire, %d deja appliquee(s)"
            % (nom, mesures["entites"], mesures["fiches"], mesures["versions"],
               mesures["sans_cle"], len(jeu["changes"]), len(jeu["deja"]))
        )
        for changement in jeu["changes"]:
            lignes.append(
                "  %s %s : %d -> %d car. (base %d car.)"
                % (nom, changement["colonne"], len(changement["actual"]),
                   len(changement["site"]), len(changement["base"]))
            )
        for deja in jeu["deja"]:
            lignes.append("  %s %s : deja appliquee (depot = site)" % (nom, deja["colonne"]))
    for conflit in plan["conflits"]:
        if conflit["colonne"] is None:
            lignes.append("  CONFLIT %s %s : %s" % (conflit["jeu"], conflit["cle"],
                                                    conflit["motif"]))
        else:
            lignes.append(
                "  CONFLIT %s %s %s : %s (depot %d car., site %d car., base %d car.)"
                % (conflit["jeu"], conflit["cle"], conflit["colonne"], conflit["motif"],
                   len(conflit["depot"]), len(conflit["site"]), len(conflit["base"]))
            )
    for anomalie in plan["anomalies"]:
        lignes.append("  ANOMALIE %s" % anomalie)
    return lignes


# ---------------------------------------------------------------- auto-test
FIXTURE_CSV = (
    BOM
    + "PK,text_fr,text_en,desc_fr,desc_en,example_fr,example_en\r\n".encode()
    + '1,"texte, avec virgule","english one","description","english desc","exemple","example"\r\n'.encode()
    + '2,deux,two,"deux\r\nlignes","two desc","",""\r\n'.encode()
    + '3,trois,three,three desc,three desc en,,""\r\n'.encode()
)

# Les fixtures sont ecrites comme des FRAGMENTS d'entites : le releve est un seul
# document XML, et deux documents concatenes ne seraient pas du XML.
ENTITES_BASE = """  <Entity Type="Fallacy">
    <Guid>g1</Guid>
    <Language>fr-FR</Language>
    <Name>texte, avec virgule</Name>
    <Description>description</Description>
    <Example />
    <Pk>1</Pk>
  </Entity>
  <Entity Type="Fallacy">
    <Guid>g1</Guid>
    <Language>en-US</Language>
    <Name>english one</Name>
    <Description>english desc</Description>
    <Example />
    <Pk>1</Pk>
  </Entity>
  <Entity Type="Fallacy">
    <Guid>g2</Guid>
    <Language>fr-FR</Language>
    <Name>deux</Name>
    <Description>deux
lignes</Description>
    <Example />
    <Pk>2</Pk>
  </Entity>
"""

VERSION_EN = """  <Entity Type="Fallacy">
    <Guid>v1</Guid>
    <Language>fr-FR</Language>
    <Name>english version</Name>
    <Description>english desc</Description>
    <Example />
    <Pk>1</Pk>
    <Original>g1</Original>
    <Reason>typo</Reason>
    <State>elected</State>
    <Langue>en</Langue>
  </Entity>
"""

VERSION_FR = VERSION_EN.replace("english version", "texte version").replace(
    "<Langue>en</Langue>", "<Langue>fr</Langue>").replace(
    "<Original>g1</Original>", "<Original>g2</Original>").replace(
    "<Guid>v1</Guid>", "<Guid>v2</Guid>").replace("<Pk>1</Pk>", "<Pk>2</Pk>")


def releve(blocs: str) -> str:
    """Un releve : un document XML, ses entites."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<SexyContentData>\n'
            + blocs + "</SexyContentData>\n")


FIXTURE_XML = releve(ENTITES_BASE)


def _jeu_de_test(dossier: str, csv: bytes, xml: str, module=None):
    """Un depot de test : un seul CSV de fallacies, avec le releve a cote.

    `module` est le module de P24-78 : il n'est pas utilise ici (la fixture ne
    touche qu'aux octets), mais les appels le passent pour rester lisibles.
    """
    racine = os.path.join(dossier, "repo")
    os.makedirs(os.path.join(racine, "Cards", "Fallacies"), exist_ok=True)
    with open(os.path.join(racine, "Cards", "Fallacies",
                           "Argumentum Fallacies - Taxonomy.csv"), "wb") as fh:
        fh.write(csv)
    chemin_xml = os.path.join(dossier, "releve.xml")
    with open(chemin_xml, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    return racine, chemin_xml


def auto_test() -> int:
    """Les quatre verdicts du grain, joues sur des fixtures jetables."""
    import shutil
    import tempfile

    module = p78()
    ok = 0
    ko = []

    def verifie(nom, condition, detail=""):
        nonlocal ok
        if condition:
            ok += 1
        else:
            ko.append("%s %s" % (nom, detail))

    dossier = tempfile.mkdtemp(prefix="p24-206-")
    try:
        # 1. un releve sans changement rend un CSV identique a l'octet
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV, FIXTURE_XML, module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("1-conflits", not plan["conflits"], str(plan["conflits"]))
        verifie("1-changements", not plan["jeux"]["Fallacies"]["changes"],
                str(plan["jeux"]["Fallacies"]["changes"]))
        apres, _ = module.apply_plan(plan["jeux"]["Fallacies"])
        verifie("1-octets", apres == FIXTURE_CSV, "le CSV a change")
        verifie("1-bom", apres.startswith(BOM), "le BOM a disparu")

        # 2. une version elue change UNE cellule et une seule
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + VERSION_EN), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        changements = plan["jeux"]["Fallacies"]["changes"]
        verifie("2-un-changement", len(changements) == 1, str(len(changements)))
        if len(changements) == 1:
            verifie("2-colonne", changements[0]["colonne"] == "text_en",
                    changements[0]["colonne"])
        verifie("2-conflits", not plan["conflits"], str(plan["conflits"]))

        # 3. une version anglaise ne change que la colonne anglaise
        apres, _ = module.apply_plan(plan["jeux"]["Fallacies"])
        lignes = apres.split(b"\r\n")
        verifie("3-lignes", len(lignes) == len(FIXTURE_CSV.split(b"\r\n")),
                "%d lignes" % len(lignes))
        verifie("3-anglais", b"english version" in apres, "la colonne anglaise n'a pas ete ecrite")
        verifie("3-francais", apres.count(b"texte, avec virgule") == 1,
                "la colonne francaise a ete touchee")

        # 4. un conflit est liste et rien n'est ecrit
        csv_modifie = FIXTURE_CSV.replace(b"english one", b"english UN")
        racine, xml = _jeu_de_test(dossier, csv_modifie,
                                   releve(ENTITES_BASE + VERSION_EN), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("4-conflits", len(plan["conflits"]) == 1, str(plan["conflits"]))
        verifie("4-rien", not plan["jeux"]["Fallacies"]["changes"],
                str(plan["jeux"]["Fallacies"]["changes"]))
        out = os.path.join(dossier, "out")
        ecrits = ecrire(plan, module, out, False)
        verifie("4-fichiers", not ecrits, str(ecrits))

        # une version francaise ne touche que la colonne francaise
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + VERSION_FR), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        changements = plan["jeux"]["Fallacies"]["changes"]
        verifie("5-colonne", len(changements) == 1 and changements[0]["colonne"] == "text_fr",
                str(changements))
        verifie("5-langue", len(changements) == 1 and changements[0]["langue"] == "fr",
                str(changements))

        # une version non elue n'ecrit rien
        xml_proposee = VERSION_EN.replace("<State>elected</State>",
                                         "<State>proposed</State>")
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + xml_proposee), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("6-proposee", not plan["jeux"]["Fallacies"]["changes"],
                str(plan["jeux"]["Fallacies"]["changes"]))

        # deux versions elues pour la meme fiche et la meme langue : conflit
        xml_double = releve(ENTITES_BASE + VERSION_EN
                            + VERSION_EN.replace("english version", "english other"))
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV, xml_double, module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("7-double", len(plan["conflits"]) == 1, str(plan["conflits"]))

        # une valeur deja appliquee n'est pas reecrite
        csv_deja = FIXTURE_CSV.replace(b"english one", b"english version")
        racine, xml = _jeu_de_test(dossier, csv_deja,
                                   releve(ENTITES_BASE + VERSION_EN), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("8-deja", not plan["jeux"]["Fallacies"]["changes"],
                str(plan["jeux"]["Fallacies"]["changes"]))
        verifie("8-compte", len(plan["jeux"]["Fallacies"]["deja"]) == 1,
                str(plan["jeux"]["Fallacies"]["deja"]))

        # l'ecriture passe par P24-78 : le fichier ecrit est le CSV modifie
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + VERSION_EN), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        out = os.path.join(dossier, "out2")
        ecrits = ecrire(plan, module, out, False)
        verifie("9-ecrit", len(ecrits) == 1, str(ecrits))
        if ecrits:
            with open(ecrits[0][0], "rb") as fh:
                contenu = fh.read()
            verifie("9-contenu", b"english version" in contenu, "le contenu n'a pas ete ecrit")
            verifie("9-bom", contenu.startswith(BOM), "le BOM a disparu")
            verifie("9-lignes", contenu.count(b"\r\n") == FIXTURE_CSV.count(b"\r\n"),
                    "le nombre de lignes a change")

        # un champ absent de la version n'ecrase pas la valeur du CSV
        xml_sans_description = VERSION_EN.replace("    <Description>english desc</Description>\n", "")
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + xml_sans_description), module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        verifie("10-absent", len(plan["jeux"]["Fallacies"]["changes"]) == 1,
                str(plan["jeux"]["Fallacies"]["changes"]))

        # un XML illisible est un refus nomme, pas une panne silencieuse
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV, "<SexyContentData><Entity>\n", module)
        try:
            lire_releve([xml])
            verifie("11-xml", False, "aucune exception")
        except ValueError:
            verifie("11-xml", True)

        # un releve sans changement rend un CSV identique a l'octet : le fichier
        # SORTI est ecrit, et ses octets sont ceux du fichier du depot.
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV, FIXTURE_XML, module)
        plan = construire_plan(lire_releve([xml]), racine, module)
        out = os.path.join(dossier, "out3")
        ecrits = ecrire(plan, module, out, False)
        verifie("12-ecrit", len(ecrits) == 1, str(ecrits))
        if ecrits:
            with open(ecrits[0][0], "rb") as fh:
                contenu = fh.read()
            verifie("12-identique", contenu == FIXTURE_CSV, "le CSV sorti differe")
            verifie("12-inchange", ecrits[0][1] is False, "le fichier est marque change")

        # une version elue sans langue declaree est refusee : le lot entier
        xml_sans_langue = VERSION_EN.replace("    <Langue>en</Langue>\n", "")
        racine, xml = _jeu_de_test(dossier, FIXTURE_CSV,
                                   releve(ENTITES_BASE + xml_sans_langue), module)
        try:
            construire_plan(lire_releve([xml]), racine, module)
            verifie("13-langue", False, "aucun refus")
        except Refus as exc:
            verifie("13-langue", "langue" in str(exc), str(exc))

        # un echec de pose au second fichier ne laisse pas de lot partiel
        out = os.path.join(dossier, "out4")
        os.makedirs(out, exist_ok=True)
        # la seconde cible est un DOSSIER : la pose doit echouer
        os.makedirs(os.path.join(out, "second.csv"), exist_ok=True)
        plan_faux = {
            "jeux": {
                "Premier": {"chemin": os.path.join(out, "premier.csv"),
                            "raw": b"un\r\n", "changes": []},
                "Second": {"chemin": os.path.join(out, "second.csv"),
                           "raw": b"deux\r\n", "changes": []},
            },
            "conflits": [],
        }
        try:
            ecrire(plan_faux, module, out, False)
            verifie("14-echec", False, "aucune exception")
        except ErreurEcriture as exc:
            verifie("14-echec", not os.path.exists(os.path.join(out, "premier.csv")),
                    "le premier fichier est reste : le lot est partiel")
            verifie("14-intact", exc.intact, "l'etat du lot n'a pas ete verifie")
    finally:
        shutil.rmtree(dossier, ignore_errors=True)

    for ligne in ko:
        print("ECHEC : %s" % ligne)
    print("auto-test : %d verifications, %d echecs" % (ok, len(ko)))
    return 1 if ko else 0


# ---------------------------------------------------------------- la ligne de commande
def main(argv=None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--releve", action="append", default=[],
                           help="export XML natif du site (repetable)")
    analyseur.add_argument("--repo", default=RACINE, help="racine du depot")
    analyseur.add_argument("--out", help="dossier de sortie : les CSV modifies y sont copies")
    analyseur.add_argument("--appliquer", action="store_true",
                           help="ecrire les CSV modifies dans le depot")
    analyseur.add_argument("--rapport", help="ecrire le rapport JSON dans ce fichier")
    analyseur.add_argument("--selftest", action="store_true", help="l'auto-test, hors ligne")
    args = analyseur.parse_args(argv)

    if args.selftest:
        return auto_test()

    if not args.releve:
        analyseur.error("--releve est requis (ou --selftest)")

    module = p78()
    try:
        entites = lire_releve(args.releve)
    except (OSError, ValueError) as exc:
        print("ERREUR releve : %s" % exc, file=sys.stderr)
        return 1

    try:
        plan = construire_plan(entites, args.repo, module)
    except Refus as exc:
        print("REFUS : %s" % exc, file=sys.stderr)
        print("rien n'a ete ecrit.", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print("ERREUR instrument : %s" % exc, file=sys.stderr)
        return 1

    for ligne in decrire(plan, module):
        print(ligne)

    # L'ecriture passe TOUJOURS par `ecrire`, qui refuse lui-meme d'ecrire quand il y a
    # un conflit. Le refus est donc dans la fonction qui ecrit, pas seulement dans la
    # ligne de commande : un appelant qui oublierait le test ne pourrait pas ecrire.
    try:
        ecrits = ecrire(plan, module, args.out, args.appliquer)
    except ErreurEcriture as exc:
        # L'etat du lot est une MESURE : `intact` dit si le retour a l'etat initial
        # a ete verifie octet par octet. On ne l'annonce jamais sans le dire.
        print("ERREUR ecriture : %s" % exc, file=sys.stderr)
        if exc.intact:
            print("rien n'a ete ecrit : les cibles ont ete verifiees intactes.",
                  file=sys.stderr)
        else:
            print("ATTENTION : le lot n'a pas pu etre remis en l'etat ; verifiez : %s"
                  % ", ".join(exc.chemins), file=sys.stderr)
        return 1
    except (OSError, AssertionError) as exc:
        # L'echec est survenu pendant la PREPARATION (verification de P24-78) : aucune
        # cible n'a encore ete remplacee.
        print("ERREUR ecriture : %s" % exc, file=sys.stderr)
        print("aucune cible n'a ete remplacee (la preparation echoue avant la pose).",
              file=sys.stderr)
        return 1

    if plan["conflits"]:
        print("%d conflit(s) : rien n'est ecrit." % len(plan["conflits"]), file=sys.stderr)
        if args.rapport:
            _ecrire_rapport(args.rapport, plan)
        return 2

    if not args.out and not args.appliquer:
        print("essai a blanc : aucun fichier modifie (--out ou --appliquer pour ecrire).")
    for chemin, change in ecrits:
        print("ecrit : %s%s" % (chemin, "" if change else " (identique)"))
    if args.rapport:
        _ecrire_rapport(args.rapport, plan)
    return 0


def _ecrire_rapport(chemin: str, plan: dict) -> None:
    rapport = {
        "mesures": plan["mesures"],
        "changements": [
            {
                "jeu": nom,
                "cle": changement["cle"],
                "colonne": changement["colonne"],
                "langue": changement["langue"],
                "avant": changement["actual"],
                "apres": changement["site"],
            }
            for nom, jeu in plan["jeux"].items()
            for changement in jeu["changes"]
        ],
        "conflits": plan["conflits"],
        "anomalies": plan["anomalies"],
    }
    with open(chemin, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(rapport, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.exit(main())
