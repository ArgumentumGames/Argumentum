#!/usr/bin/env python3
"""Garde des definitions de types 2sxc du site collaboratif (#2813, P24-205).

    python -I -X utf8 tools/2813-p24-205-types-modele.py              # la garde, sur le depot
    python -I -X utf8 tools/2813-p24-205-types-modele.py --selftest    # l'auto-test, hors ligne
    python -I -X utf8 tools/2813-p24-205-types-modele.py --json        # le verdict en JSON

Std-lib seule, hors ligne, aucun artefact requis.

CE QUE LA GARDE REGARDE

  1. LA FORME NATIVE. Chaque champ porte son type ET son mode de saisie ; le mode de
     saisie est un mode que 2sxc connait ; le nom du type et le nom du champ sont des
     noms de classe ; un seul champ titre par type. Les modes connus sont TIRES du
     depot : les bundles systeme de l'install 2sxc (v21 sous `ToSIC_SexyContent`, v22
     sous `ToSic.Sxc`) definissent les modes comme des types de contenu `@mode` et les
     portent sur des attributs. Aucun mode n'est copie a la main.

  2. LA LISTE DES CHAMPS. Les trois types de fiches (`Fallacy`, `Virtue`, `Scenario`)
     sont compares a `Dnn2sxc/Entity.cs`, la classe que l'export ecrit : un champ d'un
     cote et pas de l'autre est ROUGE, et nomme. Un type de fiche porte en outre les
     champs que l'export ecrit pour un AUTRE type mais que le site porte pour lui
     (`Virtue` porte `Order`, `Family`, `Date`...) : sans eux, un site refait depuis
     ces fichiers n'aurait pas le type entier (avis d'ai-01 du 01/01).

  3. LES CLAUSES DU GRAIN. Les trois champs de version (`Reason`, `State`, `Langue`)
     sur les trois types de fiches ; `Original` a une seule valeur et vise son propre
     type ; `Vote` relie une version et porte la valeur +1/-1 ; `FieldReport` lie
     `Fallacy` et `Scenario` par des relations ET garde leurs cles (`Pk`, `ScenarioGuid`).

  4. L'IDENTITE DES TYPES DE FICHES. Les trois types de fiches portent l'identifiant
     du type deja pose sur le site (mesure d'ai-01 du 01/01) : l'import **ajoute** et
     ne remplace jamais un type, donc un identifiant different creerait un second type
     du meme nom, a cote du premier, sans un mot.

  5. LES LIGNES DE SAISIE. Les champs de texte long (`Description`, `Example`,
     `Context`, `Issue`, `Suggestion`) offrent plusieurs lignes de saisie
     (metadonnee `@string-default`, `Number.RowCount`) : une seule ligne ne convient
     pas a une description (avis d'ai-01 du 01/01).

  6. LES CIBLES, LES TITRES ET LES IDENTIFIANTS LISIBLES (P24-219, avis d'ai-01 du
     01/01). Chaque relation vise le type qu'elle annonce : `Fallacy.Family` vise
     `Fallacy`, `Virtue.Family` vise `Virtue`, `Scenario.Category` vise `Scenario`,
     `FieldReport.Fallacy` vise `Fallacy`, `Comment.ParentComment` vise `Comment`...
     `InnerContent` et `Vote.Version` restent SANS cible : c'est voulu (les blocs de
     la page ; une version, de quel que soit type), et la garde le dit. Sans cible ne
     veut pas dire sans relation : ils restent de type `Entity` (relecture de po-2023
     du 02/01), comme les dix-huit autres. Chaque type
     porte le champ titre attendu (`Name`, `Title`, `Text`, `Argument`, `Voter`), et
     les trois types que l'import recree (`Vote`, `FieldReport`, `Comment`) gardent
     un identifiant LISIBLE : un GUID y creerait un second type du meme nom, a cote
     du premier, sans un mot.

SORTIE. `VERDICT : VERT` ou `VERDICT : ROUGE` suivi d'une ligne `PROBLEME : <cible> :
<motif>` par probleme, qui nomme le type et le champ. Code de sortie 1 si un probleme.

SOURCES. Issue #2813 (grain P24-205) ; decisions du proprietaire des 30/12 (commentaires
c.8222411536 et c.8222910455 de #2457) ; mesure W2-35 (schema de l'app 60 du 31/12) ;
relève des formes natives sur l'install 2sxc 22 du poste (31/12).
"""

import argparse
import json
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOSSIER_TYPES_DEFAUT = os.path.join(
    RACINE, "Generation", "Converters", "Argumentum.AssetConverter", "Dnn2sxc", "ContentTypes"
)
FICHIER_ENTITY_DEFAUT = os.path.join(
    RACINE, "Generation", "Converters", "Argumentum.AssetConverter", "Dnn2sxc", "Entity.cs"
)
DOSSIERS_BUNDLES_DEFAUT = [
    os.path.join(RACINE, "DNNPlatform", "DesktopModules", "ToSic.Sxc", "App_Data", "system", "bundles"),
    os.path.join(RACINE, "DNNPlatform", "DesktopModules", "ToSIC_SexyContent", "App_Data", "system", "bundles"),
]

# --- Les trois types de fiches et leurs champs, vus par l'export (Entity.cs) ---------
# `Entity.cs` porte 26 proprietes [XmlElement] ; les trois types de fiches se
# partagent ce vocabulaire, avec les champs d'identite (`Guid`, `Language`) qui ne
# sont pas des champs de fiche.
CHAMPS_ATTENDUS = {
    "Fallacy": [
        "Name", "Description", "Example", "Parent", "Family", "Subfamily", "SubsubFamily",
        "Card", "Order", "Author", "Original", "Difficulty", "Licence", "Date", "Pk",
    ],
    "Virtue": ["Name", "Description", "Example", "Parent", "Original", "Pk"],
    "Scenario": [
        "Title", "Context", "Issue", "Suggestion", "SmoothTalker", "Drawer",
        "Category", "Subcategory", "Original", "ScenarioGuid",
    ],
}
# Champs que le SITE porte et que l'export n'ecrit pour AUCUN type (decision du 30/12).
SITE_SEUL = {
    "Fallacy": ["InnerContent", "Reason", "State", "Langue"],
    "Virtue": ["InnerContent", "Reason", "State", "Langue"],
    "Scenario": ["InnerContent", "Reason", "State", "Langue"],
}
# Champs que l'export ecrit pour un AUTRE type, mais que le site porte pour ce type
# la (avis d'ai-01 du 01/01, point 3) : `Virtue` doit porter le type entier.
CHAMPS_PARTAGES = {
    "Fallacy": [],
    "Virtue": [
        "Order", "Difficulty", "Family", "Subfamily", "SubsubFamily",
        "Card", "Date", "Author", "Licence",
    ],
    "Scenario": [],
}
# Les champs de texte long : plusieurs lignes de saisie (avis d'ai-01 du 01/01, point 4).
TEXTE_LONG = {
    "Fallacy": ["Description", "Example"],
    "Virtue": ["Description", "Example"],
    "Scenario": ["Context", "Issue", "Suggestion"],
}
LIGNES_SAISIE_MIN = 2
# Les identifiants des types deja poses sur le site (mesure d'ai-01 du 01/01 ;
# `Fallacy` et `Scenario` se lisent aussi dans l'export app 60 du 07/07).
IDENTIFIANTS_EXPECTES = {
    "Fallacy": "ce2041a3-622e-428c-809a-9e0cff5648a2",
    "Virtue": "f0d259f5-a574-716b-6b27-41fc14fea848",
    "Scenario": "7c936cb0-e125-4597-9fcf-cf0e244da5e0",
}
STRUCTURE = ["Guid", "Language"]
TYPES_CARD = ["Fallacy", "Virtue", "Scenario"]

# --- Les cibles des relations (P24-219, avis d'ai-01 du 01/01) ------------------------
# Chaque champ de type `Entity` vise un type ; ce type est epingle ici. Les trois
# `Original` ne sont pas repris : la clause du grain les epingle deja (une seule
# valeur, et sa propre cible).
CIBLES = {
    ("Fallacy", "Parent"): "Fallacy",
    ("Fallacy", "Family"): "Fallacy",
    ("Fallacy", "Subfamily"): "Fallacy",
    ("Fallacy", "SubsubFamily"): "Fallacy",
    ("Fallacy", "Author"): "Contributor",
    ("Fallacy", "Licence"): "License",
    ("Virtue", "Parent"): "Virtue",
    ("Virtue", "Family"): "Virtue",
    ("Virtue", "Subfamily"): "Virtue",
    ("Virtue", "SubsubFamily"): "Virtue",
    ("Virtue", "Author"): "Contributor",
    ("Virtue", "Licence"): "License",
    ("Scenario", "Category"): "Scenario",
    ("Scenario", "Subcategory"): "Scenario",
    ("Comment", "ParentComment"): "Comment",
    ("FieldReport", "Fallacy"): "Fallacy",
    ("FieldReport", "Scenario"): "Scenario",
    ("FieldReport", "Contributor"): "Contributor",
}
# Les deux qui n'ont PAS de cible, c'est voulu : les blocs de la page, et une version
# (de `Fallacy`, de `Virtue` ou de `Scenario` : c'est `Original` qui dit de quel type
# elle est). La garde le dit, et refuse une cible qui viendrait s'y poser. Sans cible
# ne veut pas dire sans relation : chacun reste de type `Entity` (relecture de po-2023
# du 02/01) -- un champ devenu texte etait accepte, la page perdait ses blocs.
SANS_CIBLE = (
    ("Fallacy", "InnerContent"),
    ("Virtue", "InnerContent"),
    ("Scenario", "InnerContent"),
    ("Vote", "Version"),
)
# Le champ titre de chaque type (P24-219). Source : la fiche P24-205, § 4.1 a § 4.6
# (`Name` sur les deux types de fiches nommes, `Title` sur le scenario, `Text` sur le
# commentaire, `Voter` sur le vote) ; `FieldReport.Argument` est mesure dans le
# depot (seul champ porte `IsTitle`).
TITRES = {
    "Fallacy": "Name",
    "Virtue": "Name",
    "Scenario": "Title",
    "Comment": "Text",
    "FieldReport": "Argument",
    "Vote": "Voter",
}
# Les trois types que l'import recree : ils gardent un identifiant lisible (fiche
# P24-205, § 3). Un GUID y creerait un second type du meme nom, a cote du premier.
IDENTIFIANTS_LISIBLES = ("Comment", "FieldReport", "Vote")

# Les trois champs de version, sur les trois types de fiches (decision du 30/12).
CHAMPS_VERSION = ["Reason", "State", "Langue"]
ETATS_VERSION = ["proposed", "elected", "rejected"]
LANGUES_VERSION = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]

IDENTIFIANTS = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
XML_ELEMENT = re.compile(r'\[XmlElement\(\s*ElementName\s*=\s*"([^"]+)"\s*\)\]')
XML_ATTRIBUTE = re.compile(r"\[XmlAttribute")
PUBLIC_STRING = re.compile(r"public\s+string\s+(\w+)\s*\{")


# --------------------------------------------------------------------------------------
# Lecture du depot
# --------------------------------------------------------------------------------------
def conteneurs(doc):
    """Les types de contenu d'un bundle 2sxc, quel que soit le conteneur."""
    if "Bundles" in doc:
        for bundle in doc.get("Bundles") or []:
            for entree in bundle.get("ContentTypes") or []:
                if isinstance(entree, dict) and isinstance(entree.get("ContentType"), dict):
                    yield entree["ContentType"]
    elif isinstance(doc.get("ContentType"), dict):
        yield doc["ContentType"]


def catalogue(dossiers_bundles):
    """Les modes de saisie et les types de champ connus, tires des bundles du depot.

    Un mode est connu s'il est defini (un type de contenu `@mode` de scope System.Fields)
    ou s'il est porte par un attribut d'un bundle -- les deux ensembles viennent du
    depot, aucun mode n'est recopie a la main.
    """
    modes_definis = set()
    modes_vus = set()
    types_vus = set()
    meta_types = set()
    paires = {}
    for dossier in dossiers_bundles:
        if not os.path.isdir(dossier):
            continue
        for nom in sorted(os.listdir(dossier)):
            if not nom.endswith(".json"):
                continue
            with open(os.path.join(dossier, nom), encoding="utf-8-sig") as f:
                try:
                    doc = json.load(f)
                except ValueError:
                    continue
            for ct in conteneurs(doc):
                ident = ct.get("Id") or ""
                if ident.startswith("@") and len(ident) > 1:
                    if ident[1].islower():
                        modes_definis.add(ident[1:])
                    else:
                        meta_types.add(ident)
                for attribut in ct.get("Attributes") or []:
                    type_champ = attribut.get("Type")
                    mode = attribut.get("InputType")
                    if type_champ:
                        types_vus.add(type_champ)
                    if mode:
                        modes_vus.add(mode)
                        if type_champ:
                            famille = mode.split("-")[0]
                            paires.setdefault(famille, set()).add(type_champ)
    modes = modes_definis | modes_vus
    # Un type de metadonnee `@DateTime` atteste le type de champ `DateTime`.
    types_champs = set(types_vus)
    for meta in meta_types:
        if meta != "@All":
            types_champs.add(meta[1:])
    # La famille d'un mode -> le type de champ attendu, deduit des paires vues.
    familles = {}
    for famille, types in paires.items():
        if len(types) == 1:
            familles[famille] = next(iter(types))
    return {
        "modes": modes,
        "types_champs": types_champs,
        "familles": familles,
    }


def lire_definitions(dossier):
    """Les definitions de types du dossier, et les problemes de lecture."""
    definitions = {}
    problemes = []
    if not os.path.isdir(dossier):
        return definitions, ["dossier de definitions absent : %s" % dossier]
    for nom in sorted(os.listdir(dossier)):
        if not nom.endswith(".json"):
            continue
        chemin = os.path.join(dossier, nom)
        with open(chemin, encoding="utf-8-sig") as f:
            try:
                doc = json.load(f)
            except ValueError as exc:
                problemes.append("%s : JSON illisible (%s)" % (nom, exc))
                continue
        definitions[os.path.splitext(nom)[0]] = doc
    return definitions, problemes


def type_de_conteneur(doc):
    """Le type de contenu porte par une definition (conteneur simple ou bundle)."""
    if isinstance(doc.get("ContentType"), dict):
        return doc["ContentType"]
    for ct in conteneurs(doc):
        return ct
    return None


def lire_entity(chemin):
    """Les noms de champs portes par `Entity.cs`, et un probleme de lecture eventuel."""
    if not os.path.isfile(chemin):
        return None, ["Entity.cs absent : %s" % chemin]
    with open(chemin, encoding="utf-8-sig") as f:
        texte = f.read()
    noms = []
    proprietes = 0
    attributs = 0
    attente = None
    for ligne in texte.splitlines():
        element = XML_ELEMENT.search(ligne)
        if element:
            attente = element.group(1)
            continue
        if XML_ATTRIBUTE.search(ligne):
            attributs += 1
            attente = None
            continue
        if PUBLIC_STRING.search(ligne):
            proprietes += 1
            if attente is not None:
                noms.append(attente)
            attente = None
    if proprietes != len(noms) + attributs:
        return None, [
            "Entity.cs : lecture partielle (%d elements [XmlElement], %d attributs [XmlAttribute], "
            "%d proprietes string)" % (len(noms), attributs, proprietes)
        ]
    return noms, []


def meta_de(champ, type_meta):
    """La premiere metadonnee d'un champ qui porte le type donne."""
    for meta in champ.get("Metadata") or []:
        ident = (meta.get("Type") or {}).get("Id")
        if ident == type_meta:
            return meta
    return None


def valeurs_de(meta, chemin):
    """La valeur d'une entree de metadonnee, quel que soit le nombre de langues.

    `chemin` est de la forme `Groupe.Clef` (`String.InputType`, `Boolean.AllowMultiValue`).
    """
    if not meta:
        return None
    groupe, clef = chemin.split(".", 1)
    attrs = meta.get("Attributes") or {}
    valeur = attrs.get(groupe)
    if not isinstance(valeur, dict):
        return None
    brut = valeur.get(clef)
    if isinstance(brut, dict):
        return brut.get("en-us")
    return brut


def attribut_de(definitions, type_nom, nom):
    """L'attribut d'un champ d'un type, ou None si le type ou le champ n'existe pas."""
    ct = type_de_conteneur(definitions.get(type_nom) or {})
    if not ct:
        return None
    for attribut in ct.get("Attributes") or []:
        if attribut.get("Name") == nom:
            return attribut
    return None


# --------------------------------------------------------------------------------------
# Famille 1 : la forme native
# --------------------------------------------------------------------------------------
def controle_forme(nom, doc, cat):
    """Les problemes de forme native d'une definition."""
    problemes = []
    ct = type_de_conteneur(doc)
    if ct is None:
        return ["%s : aucun type de contenu dans le conteneur" % nom]
    type_nom = ct.get("Name") or ""
    if type_nom != nom:
        problemes.append("%s : le type se nomme « %s » mais le fichier %s.json" % (nom, type_nom, nom))
    if not IDENTIFIANTS.match(type_nom or ""):
        problemes.append(
            "%s : nom de type inutilisable comme classe (« %s ») — mesure du 30/12 : "
            "« class Scenario Category » ne compile pas" % (nom, type_nom)
        )
    attributs = ct.get("Attributes")
    if not isinstance(attributs, list) or not attributs:
        return problemes + ["%s : aucun champ" % nom]
    titres = 0
    vus = set()
    for attribut in attributs:
        champ = attribut.get("Name") or ""
        cible = "%s.%s" % (nom, champ) if champ else nom
        if not IDENTIFIANTS.match(champ):
            problemes.append(
                "%s : nom de champ inutilisable comme classe (« %s ») — le 30/12, "
                "« Smooth talker » a ete renomme « SmoothTalker »" % (cible, champ)
            )
        if champ in vus:
            problemes.append("%s : champ en double" % cible)
        vus.add(champ)
        type_champ = attribut.get("Type")
        if not type_champ:
            problemes.append("%s : champ sans type" % cible)
        elif type_champ not in cat["types_champs"]:
            problemes.append("%s : type de champ inconnu de 2sxc : « %s »" % (cible, type_champ))
        mode = attribut.get("InputType")
        if not mode:
            problemes.append("%s : champ sans mode de saisie" % cible)
        else:
            if mode.strip().lower() == "unknown":
                problemes.append("%s : mode de saisie « unknown »" % cible)
            elif mode not in cat["modes"]:
                problemes.append("%s : mode de saisie inconnu de 2sxc : « %s »" % (cible, mode))
            attendu = cat["familles"].get(mode.split("-")[0])
            if attendu and type_champ and attendu != type_champ:
                problemes.append(
                    "%s : mode de saisie « %s » pour un champ de type « %s » (attendu « %s »)"
                    % (cible, mode, type_champ, attendu)
                )
        if not isinstance(attribut.get("IsTitle"), bool):
            problemes.append("%s : IsTitle absent ou non booleen" % cible)
        elif attribut["IsTitle"]:
            titres += 1
        meta_all = meta_de(attribut, "@All")
        if meta_all is None:
            problemes.append("%s : champ sans metadonnee @All" % cible)
        else:
            mode_meta = valeurs_de(meta_all, "String.InputType")
            if mode_meta != mode:
                problemes.append(
                    "%s : la metadonnee @All annonce le mode « %s », le champ porte « %s »"
                    % (cible, mode_meta, mode)
                )
    if titres != 1:
        problemes.append("%s : %d champ(s) titre (un seul attendu)" % (nom, titres))
    return problemes


# --------------------------------------------------------------------------------------
# Famille 2 : la liste des champs contre Entity.cs
# --------------------------------------------------------------------------------------
def controle_champs(definitions, noms_entity):
    """Les problemes de la comparaison des types de fiches a `Entity.cs`."""
    problemes = []
    if not noms_entity:
        return problemes
    for type_nom in TYPES_CARD:
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct is None:
            problemes.append("%s : definition absente" % type_nom)
            continue
        champs = [a.get("Name") for a in ct.get("Attributes") or []]
        attendus = (
            set(CHAMPS_ATTENDUS[type_nom])
            | set(SITE_SEUL[type_nom])
            | set(CHAMPS_PARTAGES[type_nom])
        )
        presents = set(champs)
        for manquant in sorted(attendus - presents):
            problemes.append("%s : champ attendu absent : %s" % (type_nom, manquant))
        for en_trop in sorted(presents - attendus):
            problemes.append("%s : champ inattendu : %s" % (type_nom, en_trop))
        for nom in CHAMPS_ATTENDUS[type_nom]:
            if nom not in noms_entity:
                problemes.append("Entity.cs : %s est attendu par %s mais absent de la classe" % (nom, type_nom))
        for nom in SITE_SEUL[type_nom]:
            if nom in noms_entity:
                problemes.append(
                    "%s : l'exclusion de %s n'a plus lieu d'etre, Entity.cs la porte" % (type_nom, nom)
                )
        # Un champ partage est ecrit par l'export pour un autre type : la classe le
        # porte donc, et c'est l'autre type qui l'exige de la classe.
    # Un champ d'Entity.cs que personne ne declare : la classe a bouge, les definitions
    # non. Un champ que le SITE porte (l'exclusion) est declare, lui.
    declares = set()
    for type_nom in TYPES_CARD:
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct:
            declares |= set(a.get("Name") for a in ct.get("Attributes") or [])
    for nom in noms_entity:
        if nom in STRUCTURE or nom in declares:
            continue
        problemes.append("Entity.cs : champ non declare par un type de fiche : %s" % nom)
    return problemes


# --------------------------------------------------------------------------------------
# Famille 3 : les clauses du grain
# --------------------------------------------------------------------------------------
def controle_clauses(definitions):
    """Les problemes sur les clauses que le grain demande."""
    problemes = []

    def champ(type_nom, nom):
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if not ct:
            return None
        for attribut in ct.get("Attributes") or []:
            if attribut.get("Name") == nom:
                return attribut
        return None

    for type_nom in TYPES_CARD:
        for nom in CHAMPS_VERSION:
            attribut = champ(type_nom, nom)
            if attribut is None:
                problemes.append("%s.%s : champ de version absent (decision du 30/12)" % (type_nom, nom))
            elif attribut.get("Type") != "String":
                problemes.append(
                    "%s.%s : champ de version de type « %s » (attendu « String »)"
                    % (type_nom, nom, attribut.get("Type"))
                )
        attribut = champ(type_nom, "Original")
        if attribut is None:
            problemes.append("%s.Original : champ absent" % type_nom)
            continue
        if attribut.get("Type") != "Entity":
            problemes.append("%s.Original : type « %s » (attendu « Entity »)" % (type_nom, attribut.get("Type")))
        meta = meta_de(attribut, "@Entity")
        if meta is None:
            problemes.append("%s.Original : metadonnee @Entity absente" % type_nom)
            continue
        multi = valeurs_de(meta, "Boolean.AllowMultiValue")
        if multi is not False:
            problemes.append("%s.Original : accepte plusieurs valeurs (attendu une seule)" % type_nom)
        cible = valeurs_de(meta, "String.EntityType")
        if cible != type_nom:
            problemes.append("%s.Original : vise « %s » (attendu « %s »)" % (type_nom, cible, type_nom))
    # L'etat de version porte les trois etats.
    for type_nom in TYPES_CARD:
        attribut = champ(type_nom, "State")
        if attribut is None:
            continue
        meta = meta_de(attribut, "@string-dropdown")
        if meta is None:
            problemes.append("%s.State : liste de valeurs absente" % type_nom)
            continue
        bruts = valeurs_de(meta, "String.DropdownValues") or ""
        valeurs = set()
        for ligne in bruts.replace("\r\n", "\n").split("\n"):
            if ":" in ligne:
                valeurs.add(ligne.split(":", 1)[0])
        for etat in ETATS_VERSION:
            if etat not in valeurs:
                problemes.append("%s.State : etat « %s » absent de la liste" % (type_nom, etat))
    # La langue d'ecriture d'une version.
    for type_nom in TYPES_CARD:
        attribut = champ(type_nom, "Langue")
        if attribut is None:
            continue
        meta = meta_de(attribut, "@string-dropdown")
        if meta is None:
            problemes.append("%s.Langue : liste de valeurs absente" % type_nom)
            continue
        bruts = valeurs_de(meta, "String.DropdownValues") or ""
        valeurs = set()
        for ligne in bruts.replace("\r\n", "\n").split("\n"):
            if ":" in ligne:
                valeurs.add(ligne.split(":", 1)[0])
        for langue in LANGUES_VERSION:
            if langue not in valeurs:
                problemes.append("%s.Langue : langue « %s » absente de la liste" % (type_nom, langue))
    # Vote : une version, une personne, une valeur.
    attribut = champ("Vote", "Version")
    if attribut is None:
        problemes.append("Vote.Version : champ absent (un vote porte sur une version)")
    elif attribut.get("Type") != "Entity":
        problemes.append("Vote.Version : type « %s » (attendu « Entity »)" % attribut.get("Type"))
    for nom, type_attendu in (("Voter", "String"), ("Value", "Number"), ("CreatedAt", "DateTime")):
        attribut = champ("Vote", nom)
        if attribut is None:
            problemes.append("Vote.%s : champ absent" % nom)
        elif attribut.get("Type") != type_attendu:
            problemes.append(
                "Vote.%s : type « %s » (attendu « %s »)" % (nom, attribut.get("Type"), type_attendu)
            )
    attribut = champ("Vote", "Value")
    if attribut is not None:
        meta = meta_de(attribut, "@number-dropdown")
        if meta is None:
            problemes.append("Vote.Value : liste de valeurs absente")
        else:
            bruts = valeurs_de(meta, "String.DropdownValues") or ""
            valeurs = set()
            for ligne in bruts.replace("\r\n", "\n").split("\n"):
                if ":" in ligne:
                    valeurs.add(ligne.split(":", 1)[0])
            for valeur in ("1", "-1"):
                if valeur not in valeurs:
                    problemes.append("Vote.Value : valeur « %s » absente de la liste" % valeur)
    # FieldReport : les relations ET les cles.
    for nom, type_attendu in (
        ("Fallacy", "Entity"),
        ("Scenario", "Entity"),
        ("Pk", "String"),
        ("ScenarioGuid", "String"),
    ):
        attribut = champ("FieldReport", nom)
        if attribut is None:
            problemes.append("FieldReport.%s : champ absent" % nom)
        elif attribut.get("Type") != type_attendu:
            problemes.append(
                "FieldReport.%s : type « %s » (attendu « %s »)" % (nom, attribut.get("Type"), type_attendu)
            )
    # Comment : les champs du modele mesure.
    for nom in ("TargetKind", "TargetKey", "Text", "Lang", "Author", "CreatedAt", "Hidden", "ParentComment"):
        if champ("Comment", nom) is None:
            problemes.append("Comment.%s : champ absent" % nom)
    return problemes


# --------------------------------------------------------------------------------------
# Famille 3 bis : les cibles, les titres et les identifiants lisibles (P24-219)
# --------------------------------------------------------------------------------------
def controle_cibles(definitions):
    """La cible de chaque relation ; et les quatre sans cible restent des relations.

    Les trois `Original` sont epingles par la clause du grain (une seule valeur, et
    sa propre cible) : ils ne sont pas repris ici.

    Les quatre champs sans cible (`InnerContent` des trois types de fiches,
    `Vote.Version`) ne visent aucun type, et c'est voulu ; mais ils restent des
    relations. Un champ sans cible devenu texte passait la garde (relecture de
    po-2023 du 02/01) : la page perdait ses blocs, le champ etant toujours la.
    """
    problemes = []
    for (type_nom, nom), attendu in sorted(CIBLES.items()):
        attribut = attribut_de(definitions, type_nom, nom)
        if attribut is None:
            problemes.append("%s.%s : champ absent" % (type_nom, nom))
            continue
        if attribut.get("Type") != "Entity":
            problemes.append(
                "%s.%s : type « %s » (attendu « Entity »)" % (type_nom, nom, attribut.get("Type"))
            )
            continue
        meta = meta_de(attribut, "@Entity")
        if meta is None:
            problemes.append("%s.%s : metadonnee @Entity absente" % (type_nom, nom))
            continue
        cible = valeurs_de(meta, "String.EntityType")
        if cible != attendu:
            problemes.append(
                "%s.%s : vise « %s » (attendu « %s »)" % (type_nom, nom, cible, attendu)
            )
    for type_nom, nom in SANS_CIBLE:
        attribut = attribut_de(definitions, type_nom, nom)
        if attribut is None:
            continue
        if attribut.get("Type") != "Entity":
            problemes.append(
                "%s.%s : type « %s » (attendu « Entity » : sans cible ne veut pas dire sans relation)"
                % (type_nom, nom, attribut.get("Type"))
            )
            continue
        meta = meta_de(attribut, "@Entity")
        if meta is None:
            continue
        cible = valeurs_de(meta, "String.EntityType")
        if cible:
            problemes.append(
                "%s.%s : vise « %s » (sans cible : c'est voulu)" % (type_nom, nom, cible)
            )
    return problemes


def controle_titres(definitions):
    """Le champ titre de chaque type : le bon champ.

    Le *nombre* de champs titre est deja compte par `controle_forme` (un seul
    attendu) : la clause d'ici ne dit que **lequel**. C'est elle qui distingue un
    type au bon titre d'un type dont le titre a change de champ.
    """
    problemes = []
    for type_nom, nom_attendu in sorted(TITRES.items()):
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct is None:
            continue
        attribut = attribut_de(definitions, type_nom, nom_attendu)
        if attribut is None:
            problemes.append("%s : champ titre « %s » absent" % (type_nom, nom_attendu))
            continue
        if not attribut.get("IsTitle"):
            problemes.append(
                "%s : le champ titre « %s » ne porte pas IsTitle" % (type_nom, nom_attendu)
            )
    return problemes


def controle_identifiants_lisibles(definitions):
    """Les trois types recrees par l'import gardent un identifiant lisible."""
    problemes = []
    for type_nom in IDENTIFIANTS_LISIBLES:
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct is None:
            continue
        ident = ct.get("Id") or ""
        if ident != type_nom:
            problemes.append(
                "%s : identifiant « %s » au lieu du nom lisible « %s »"
                % (type_nom, ident, type_nom)
            )
    return problemes


# --------------------------------------------------------------------------------------
# Famille 4 : l'identite des types de fiches
# --------------------------------------------------------------------------------------
def controle_identifiants(definitions):
    """Les trois types de fiches doivent porter l'identifiant du type deja pose.

    L'import 2sxc **ajoute** et ne remplace jamais un type : un identifiant different
    creerait un second type du meme nom, a cote de celui qui porte le corpus, sans un
    mot (mesure d'ai-01 du 01/01, import joue sur le poste).
    """
    problemes = []
    for type_nom in sorted(IDENTIFIANTS_EXPECTES):
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct is None:
            continue
        ident = ct.get("Id")
        if ident != IDENTIFIANTS_EXPECTES[type_nom]:
            problemes.append("%s : identifiant « %s » au lieu de « %s »" % (type_nom, ident, IDENTIFIANTS_EXPECTES[type_nom]))
    return problemes


# --------------------------------------------------------------------------------------
# Famille 5 : les lignes de saisie
# --------------------------------------------------------------------------------------
def lignes_de_saisie(champ):
    """Le nombre de lignes de saisie porte par la metadonnee `@string-default`."""
    meta = meta_de(champ, "@string-default")
    if meta is None:
        return None
    nombre = (meta.get("Attributes") or {}).get("Number") or {}
    brut = nombre.get("RowCount")
    valeurs = list(brut.values()) if isinstance(brut, dict) else [brut]
    for valeur in valeurs:
        try:
            return int(valeur)
        except (TypeError, ValueError):
            continue
    return None


def controle_lignes_de_saisie(definitions):
    """Les champs de texte long doivent offrir plusieurs lignes de saisie.

    Une seule ligne ne convient pas a une description (avis d'ai-01 du 01/01) : le
    mode `@string-default` porte le nombre de lignes dans `Number.RowCount`.
    """
    problemes = []
    for type_nom in sorted(TEXTE_LONG):
        ct = type_de_conteneur(definitions.get(type_nom) or {})
        if ct is None:
            continue
        par_nom = {a.get("Name"): a for a in ct.get("Attributes") or []}
        for nom in TEXTE_LONG[type_nom]:
            attribut = par_nom.get(nom)
            if attribut is None:
                continue
            lignes = lignes_de_saisie(attribut)
            decrit = "aucune metadonnee @string-default" if lignes is None else "%d ligne(s)" % lignes
            if lignes is None or lignes < LIGNES_SAISIE_MIN:
                problemes.append("%s.%s : %s de saisie (attendu au moins %d lignes)" % (type_nom, nom, decrit, LIGNES_SAISIE_MIN))
    return problemes


# --------------------------------------------------------------------------------------
# La garde
# --------------------------------------------------------------------------------------
def controler(dossier_types, fichier_entity, dossiers_bundles):
    """La garde complete. Renvoye (problemes, mesures)."""
    cat = catalogue(dossiers_bundles)
    definitions, problemes = lire_definitions(dossier_types)
    noms_entity, problemes_entity = lire_entity(fichier_entity)
    problemes = list(problemes) + list(problemes_entity)
    for nom in sorted(definitions):
        problemes += controle_forme(nom, definitions[nom], cat)
    problemes += controle_champs(definitions, noms_entity)
    problemes += controle_clauses(definitions)
    problemes += controle_cibles(definitions)
    problemes += controle_titres(definitions)
    problemes += controle_identifiants_lisibles(definitions)
    problemes += controle_identifiants(definitions)
    problemes += controle_lignes_de_saisie(definitions)
    nb_champs = 0
    for nom in definitions:
        ct = type_de_conteneur(definitions[nom])
        if ct:
            nb_champs += len(ct.get("Attributes") or [])
    mesures = {
        "types": len(definitions),
        "champs": nb_champs,
        "modes_connus": len(cat["modes"]),
        "types_de_champ_connus": len(cat["types_champs"]),
        "entity_cs": len(noms_entity or []),
    }
    return problemes, mesures


def auto_test():
    """L'auto-test : chaque cas doit produire le nombre de problemes attendu."""
    cat = {
        "modes": {"string-default", "string-dropdown", "entity-default", "number-dropdown"},
        "types_champs": {"String", "Number", "Entity", "Boolean"},
        "familles": {"string": "String", "number": "Number", "entity": "Entity"},
    }

    def definition(nom_type, champs, titre=None):
        attributs = []
        for index, (nom_champ, type_champ, mode) in enumerate(champs):
            attributs.append(
                {
                    "Name": nom_champ,
                    "Type": type_champ,
                    "InputType": mode,
                    "IsTitle": (nom_champ == (titre or champs[0][0])),
                    "Metadata": [
                        {
                            "Version": 1,
                            "Guid": "00000000-0000-0000-0000-000000000000",
                            "Type": {"Id": "@All", "Name": "@All"},
                            "Attributes": {
                                "String": {
                                    "InputType": {"en-us": mode},
                                    "Name": {"en-us": nom_champ},
                                }
                            },
                        }
                    ],
                }
            )
        return {
            "_": {"V": 1},
            "ContentType": {
                "Id": nom_type,
                "Name": nom_type,
                "Scope": "Default",
                "Attributes": attributs,
                "Metadata": [],
                "Entities": [],
            },
        }

    valide = definition("Fallacy", [("Name", "String", "string-default"), ("Card", "Boolean", "string-default")])
    cas = []

    def ajouter(nom, doc, attendu):
        cas.append((nom, doc, attendu))

    ajouter("une definition conforme ne pose aucun probleme", valide, [])
    sans_mode = json.loads(json.dumps(valide))
    del sans_mode["ContentType"]["Attributes"][1]["InputType"]
    ajouter("un champ sans mode de saisie est refuse", sans_mode, ["mode de saisie"])
    inconnu = json.loads(json.dumps(valide))
    inconnu["ContentType"]["Attributes"][1]["InputType"] = "unknown"
    ajouter("un mode de saisie « unknown » est refuse", inconnu, ["unknown"])
    hors_catalogue = json.loads(json.dumps(valide))
    hors_catalogue["ContentType"]["Attributes"][1]["InputType"] = "string-defaut"
    ajouter("un mode de saisie hors catalogue est refuse", hors_catalogue, ["inconnu de 2sxc"])
    espace = json.loads(json.dumps(valide))
    espace["ContentType"]["Name"] = "Scenario Category"
    ajouter("un nom de type avec une espace est refuse", espace, ["classe"])
    sans_type = json.loads(json.dumps(valide))
    del sans_type["ContentType"]["Attributes"][1]["Type"]
    ajouter("un champ sans type est refuse", sans_type, ["sans type"])
    deux_titres = json.loads(json.dumps(valide))
    deux_titres["ContentType"]["Attributes"][1]["IsTitle"] = True
    ajouter("deux champs titre sont refuses", deux_titres, ["titre"])
    desaccord = json.loads(json.dumps(valide))
    desaccord["ContentType"]["Attributes"][1]["Metadata"][0]["Attributes"]["String"]["InputType"]["en-us"] = "string-dropdown"
    ajouter("la metadonnee @All doit porter le meme mode que le champ", desaccord, ["@All"])

    reussis = 0
    for nom, doc, attendu in cas:
        problemes = controle_forme("Fallacy", doc, cat)
        if all(any(motif in p for p in problemes) for motif in attendu):
            reussis += 1
        else:
            print("AUTO-TEST : %s -- problemes %s, motifs attendus %s" % (nom, problemes, attendu))
    print("SELFTEST: %d/%d" % (reussis, len(cas)))
    return 0 if reussis == len(cas) else 1


def main(argv=None):
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--types", default=DOSSIER_TYPES_DEFAUT, help="dossier des definitions")
    analyseur.add_argument("--entity", default=FICHIER_ENTITY_DEFAUT, help="chemin de Entity.cs")
    analyseur.add_argument(
        "--bundles", nargs="*", default=DOSSIERS_BUNDLES_DEFAUT, help="dossiers de bundles 2sxc"
    )
    analyseur.add_argument("--selftest", action="store_true", help="l'auto-test, hors ligne")
    analyseur.add_argument("--json", action="store_true", help="le verdict en JSON")
    args = analyseur.parse_args(argv)

    if args.selftest:
        return auto_test()

    problemes, mesures = controler(args.types, args.entity, args.bundles)
    if args.json:
        print(json.dumps({"verdict": "VERT" if not problemes else "ROUGE",
                          "problemes": problemes, "mesures": mesures},
                         ensure_ascii=False, indent=2))
    else:
        print("VERDICT : %s" % ("VERT" if not problemes else "ROUGE"))
        print(
            "types : %d | champs : %d | modes de saisie connus : %d | Entity.cs : %d champs"
            % (mesures["types"], mesures["champs"], mesures["modes_connus"], mesures["entity_cs"])
        )
        for probleme in problemes:
            print("PROBLEME : %s" % probleme)
    return 1 if problemes else 0


if __name__ == "__main__":
    sys.exit(main())
