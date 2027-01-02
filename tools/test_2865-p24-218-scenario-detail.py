#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la page d'un scénario (#2865, P24-218 ; le modèle est la page d'une fiche, #2812 A01-26).

    python -I tools/test_2865-p24-218-scenario-detail.py                # verdict
    python -I tools/test_2865-p24-218-scenario-detail.py --self-test    # contrôle inverse
    python -I tools/test_2865-p24-218-scenario-detail.py --app DOSSIER [--no-mutants]

Std-lib + `dotnet` (SDK 9), hors ligne.

CE QUE CE CONTRAT EXÉCUTE. `AppCode/Encyclopedia/ScenarioPage.cs`, copié tel quel et compilé par
`dotnet` avec ce dont il a besoin (`IEntry.cs`, `EntryLabels.cs`, `EntryPage.cs` ; outillage :
`tools/2865-p24-218-harness/`, niveau de langage C# 7.3). On donne à `ScenarioPage.Build` :
  - des scénarios FICTIFS, avec des versions, et on compare la page à des attentes écrites à la main ;
  - LE CORPUS ENTIER, tel que l'export suivi le porte (1 568 blocs : 196 entités × 8 langues,
    1 racine + 7 catégories + 21 sous-catégories + 167 scénarios) : profondeur, en-tête, parent,
    enfants et voisins de chaque entité dans les huit langues, et les six textes de chaque scénario
    comparés aux colonnes du CSV `Argumentum Scenarii - Cards.csv`. La forme de l'export est épinglée :
    ses deux relations n'y sont écrites que dans le bloc de français (1 373 blocs sans aucune,
    28 avec leur catégorie seuls, 167 avec les deux) ; une autre forme est refusée avant toute page.

CE QU'IL LIT SEULEMENT. La vue Razor `_ScenarioDetail_Root.cshtml` (ce qu'elle lit d'une entité,
la cle, le 404, aucun texte rendu en HTML, les blocs sous leur garde), `ScenarioLabels.cs`, et les
deux feuilles de style : des règles textuelles les épinglent — les noms des champs contre le
vocabulaire de l'export, les couleurs et les mesures de la carte imprimée
(`Argumentum_Scenarii_Face_fr.json`, lu par un analyseur JSON), aucune ressource d'un autre site,
une feuille qui ne touche que la page du scénario.

LES ILLUSTRATIONS ne sont pas commises. `2865-p24-218-illustrations.py` les fabrique depuis le
jeu imprimé ; le contrat le joue en `--check` (il ne les fabrique pas, il ne demande pas Pillow) :
la vue ne cherche que les vignettes qu'il fabrique, et chaque catégorie de l'export a son illustration.

CE QU'IL NE PROUVE PAS. La compilation par le site (Razor, .NET Framework), le rendu dans un
navigateur, l'effet réel du statut 404, et la lecture des relations `Category`/`Subcategory` hors
du français : la vue les lit comme le `Parent` d'un sophisme, mesuré sur l'application d'essai pour
celui-ci (fiche A01-26), pas encore pour celles-là. L'ordre des listes dépend du moteur
d'interclassement (ICU ici, NLS sur le site) : il n'est épinglé que sur des titres fictifs qui
tranchent sans en dépendre, et en chinois sur quatre titres que le pinyin range autrement que le
point de code ; sur le corpus, ce sont les ensembles qui sont comparés.

UN MUTANT QUI SURVIT EST UN ECHEC (code 1). `dotnet` absent est un echec, jamais un saut.
"""
import collections
import csv
import functools
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
APP = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
HARNESS = HERE / "2865-p24-218-harness"
ILLUSTRATIONS = HERE / "2865-p24-218-illustrations.py"
CARDS = REPO / "Cards" / "Scenarii"
EXPORT = (REPO / "Generation" / "Converters" / "Argumentum.AssetConverter" / "Data" / "Dnn2sxc"
          / "2sxcContentExport_Argumentum_Scenarii_0.0.1.xml")

VIEW = "_ScenarioDetail_Root.cshtml"
STYLE = "src/styles/scenario.css"
SHARED_STYLE = "src/styles/entry.css"
PAGE = "AppCode/Encyclopedia/ScenarioPage.cs"
LABELS = "AppCode/Encyclopedia/ScenarioLabels.cs"
SHARED_LABELS = "AppCode/Encyclopedia/EntryLabels.cs"
SHARED_PAGE = "AppCode/Encyclopedia/EntryPage.cs"
FIELDS = "AppCode/Encyclopedia/IEntry.cs"
FILES = (VIEW, STYLE, SHARED_STYLE, PAGE, LABELS, SHARED_LABELS, SHARED_PAGE, FIELDS)
COMPILED = (FIELDS, SHARED_LABELS, SHARED_PAGE, LABELS, PAGE)

LANGUAGES = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR",
            "es": "es-ES", "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
GLOBAL_JSON = '{\n  "sdk": {\n    "version": "9.0.100",\n    "rollForward": "latestFeature"\n  }\n}\n'

# Les éléments de l'export, hors les deux qui le décrivent : le vocabulaire du type `Scenario`.
EXPORT_ELEMENTS = ("Title", "Context", "Issue", "Suggestion", "SmoothTalker", "Drawer", "Category", "Subcategory",
                   "ScenarioGuid")


# --------------------------------------------------------------------------------------
# Lecture
# --------------------------------------------------------------------------------------

def export_vocabulary():
    """(éléments écrits, types des entités) lus dans l'export suivi."""
    names, types = set(), set()
    for entity in ElementTree.parse(str(EXPORT)).getroot().iter("Entity"):
        types.add(entity.get("Type"))
        names.update(child.tag for child in entity)
    return sorted(names - {"Guid", "Language"}), sorted(types)


def load(app):
    """Les fichiers de FILES, le CSS de la carte imprimée, le vocabulaire de l'export : {nom: valeur}."""
    sources = {name: io.open(str(app / name), encoding="utf-8-sig").read() for name in FILES}
    sources["printed"] = json.loads(io.open(str(CARDS / "Argumentum_Scenarii_Face_fr.json"),
                                            encoding="utf-8-sig").read())["css"]
    sources["export"] = export_vocabulary()
    return sources


def razor(text):
    """Le texte sans ses commentaires Razor : le contrat ne lit pas les commentaires."""
    return re.sub(r"@\*.*?\*@", "", text, flags=re.S)


def csharp(text):
    return re.sub(r"^\s*//.*$", "", text, flags=re.M)


def css(text):
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def view_of(s):
    """La vue sans ses commentaires, ceux du balisage et ceux du code."""
    return csharp(razor(s[VIEW]))


def flat(text):
    return " ".join(text.split())


def dictionary(text, name):
    """Les entrées `{ "xx", "..." }` du dictionnaire `name`, ou None."""
    found = re.search(re.escape(name) + r"\s*=\s*new Dictionary<string, string>\s*\{(.*?)\};", text, flags=re.S)
    if not found:
        return None
    return re.findall(r'\{\s*"([a-z]{2})"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}', found.group(1))


def rule_of(text, selector):
    """Les déclarations d'un sélecteur exact, dans une feuille de style ou le CSS d'un gabarit."""
    for head, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"@[a-z-]+[^;{}]*;", "", css(text))):
        for one in head.split(","):
            if not one.strip().startswith("@") and " ".join(one.split()) == selector:
                return dict((part.split(":", 1)[0].strip(), part.split(":", 1)[1].strip())
                            for part in body.split(";") if ":" in part)
    return None


def selectors(text):
    """Tous les sélecteurs d'une feuille."""
    found = [one.strip() for head in re.findall(r"([^{}]+)\{", re.sub(r"@[a-z-]+[^;{}]*;", "", css(text)))
             for one in head.split(",")]
    return [one for one in found if one and not one.startswith("@")]


# --------------------------------------------------------------------------------------
# Règles textuelles. Chacune rend None (tenue) ou le motif de l'échec.
# --------------------------------------------------------------------------------------

def check_source(s):
    view = flat(view_of(s))
    if not view.startswith("@inherits Custom.Hybrid.RazorTyped "):
        return "la vue n'est pas en Razor type"
    for needle in ("AsList(App.Data[ScenarioPage.TypeName]).Cast<IEntity>()",
                   "var rootKey = ScenarioPage.RootKeyOf(all);",
                   'key == rootKey ? Link.To() : Link.To(parameters: "pk=" + key)',
                   'ScenarioPage.Build(MyContext.Culture.CurrentCode, MyPage.Parameters.Get("pk"), all, urlOf)'):
        if needle not in view:
            return "la vue n'écrit plus : " + needle
    return None


def check_adaptor(s):
    """Ce que la vue lit d'une entité : la cle, l'arbre, les versions, le nom que le site donne au baratineur."""
    view = flat(view_of(s))
    for needle in ("private sealed class Node : IEntry {",
                   "public int Number { get { return Item.Id; } }",
                   'public string Key { get { return Entity.EntityGuid.ToString("D").ToLowerInvariant(); } }',
                   "public int Rank { get { return 0; } }",
                   "return Child(ScenarioPage.SubcategoryField) ?? Child(ScenarioPage.CategoryField);",
                   "return Child(EntryFields.Original);",
                   "field == ScenarioPage.SmoothTalkerField && !Item.ContainsKey(field) "
                   "&& Item.ContainsKey(ScenarioPage.SmoothTalkerLegacyField)) { "
                   "field = ScenarioPage.SmoothTalkerLegacyField; }",
                   'return Item.String(field, required: false) ?? "";',
                   "public bool Has(string field) { return Item.ContainsKey(field); }",
                   "if (!Has(field)) { return null; } var first = Item.Children(field).FirstOrDefault();",
                   "return first != null && Nodes.TryGetValue(first.Id, out node) ? node : null;"):
        if needle not in view:
            return "la vue ne lit plus l'entite ainsi : " + needle
    return None


def check_fields(s):
    """Les noms lus par la page sont ceux de l'export suivi, et ceux du type de 2021 pour le baratineur."""
    values = dict(re.findall(r'public const string (\w+) = "((?:[^"\\]|\\.)*)";', csharp(s[PAGE])))
    wanted = {"TypeName": "Scenario", "Kind": "scenario", "TitleField": "Title", "ContextField": "Context",
              "IssueField": "Issue", "DrawerField": "Drawer", "SmoothTalkerField": "SmoothTalker",
              "SmoothTalkerLegacyField": "Smooth talker", "SuggestionField": "Suggestion",
              "CategoryField": "Category", "SubcategoryField": "Subcategory", "BlocksField": "InnerContent"}
    for name, value in sorted(wanted.items()):
        if values.get(name) != value:
            return "%s ne vaut pas %r (lu %r)" % (name, value, values.get(name))
    names, types = s["export"]
    if sorted(names) != sorted(EXPORT_ELEMENTS) or types != ["Scenario"]:
        return "le vocabulaire de l'export a change : %s, %s - remesurer avant de repingler" % (names, types)
    return None


BLOCKS_RENDER = ('try { hasBlocks = item.IsNotEmpty(ScenarioPage.BlocksField); } '
                 'catch (Exception x) { blocksError = x.Message; } '
                 'if (hasBlocks) { try { blocks = new HtmlString(Kit.Render.All(item, field: ScenarioPage.BlocksField)'
                 '.ToString()); } catch (Exception x) { blocksError = x.Message; } }')
BLOCKS_MARKUP = ('@if (takesBlocks && (hasBlocks || MyUser.IsContentAdmin)) { '
                 '<section class="argu-entry-blocks"> @blocks '
                 '@if (blocksError != null && MyUser.IsContentAdmin) { '
                 '<p class="argu-entry-blocks-error">2sxc : @blocksError</p> } </section> }')


def check_blocks(s):
    view = flat(view_of(s))
    # Mesure sur le site : un bloc dont l'application est introuvable fait lever 2sxc, et la page
    # entière devient une erreur. Le rendu des blocs est donc sous un catch, et seulement si le
    # type porte leur champ : le type de 2021 ne le déclare pas (web2, 28/12/2026).
    if "var takesBlocks = item != null && detail.Entry.Has(ScenarioPage.BlocksField);" not in view:
        return "les blocs ne sont plus réservés au type qui porte leur champ"
    if BLOCKS_RENDER not in view or view.count("Kit.Render") != 1 or view.count("new HtmlString(") != 1:
        return "un bloc cassé peut de nouveau remplacer toute la page"
    if view.count(BLOCKS_MARKUP) != 1:
        return "les blocs ne sont pas rendus une fois, sous leur condition"
    return None


def check_not_found(s):
    view = flat(view_of(s))
    if "} else { Kit.Page.SetHttpStatus(404, detail.Labels.NotFound); }" not in view:
        return "une cle inconnue n'est pas servie en 404"
    if view.count("SetHttpStatus") != 1:
        return "le statut est écrit ailleurs que pour une cle inconnue"
    if "@if (!detail.Found) {" not in view or view.count("<h1>@detail.Labels.NotFound</h1>") != 1:
        return "le balisage ne sépare pas la page introuvable, ou n'écrit pas son libellé"
    return None


def check_head(s):
    view = flat(view_of(s))
    # Mesure sur le site : sans repère, 2sxc colle le titre devant celui de la page ; et son
    # SetDescription encode les accents deux fois, d'où l'écriture directe de la balise.
    if "Kit.Page.SetDescription" in view:
        return "la description passe de nouveau par 2sxc, qui l'encode deux fois"
    for needle in ('var description = detail.Context.Length > 0 ? detail.Context : detail.Name;',
                   'Kit.Page.SetTitle(detail.Name + " – Argumentum", ',
                   'DotNetNuke.Entities.Portals.PortalSettings.Current.ActiveTab.Title);',
                   'host.FindControl("MetaDescription") as System.Web.UI.HtmlControls.HtmlMeta;',
                   "if (meta != null) { meta.Content = description; meta.Visible = true; }",
                   'Kit.Page.AddOpenGraph("og:type", "article");',
                   'Kit.Page.AddOpenGraph("og:title", detail.Name);',
                   'Kit.Page.AddOpenGraph("og:description", description);',
                   'if (picture != null) { Kit.Page.AddOpenGraph("og:image", Link.Image(picture, type: "full")); }'):
        if needle not in view:
            return "l'en-tete de la page n'écrit plus : " + needle
    return None


ALLOWED_TARGETS = ("@App.Folder.Url/src/styles/entry.css", "@App.Folder.Url/src/styles/scenario.css",
                   "@step.Url", "@link.Url", "@link.Url", "@picture", "@drawerIcon", "@smoothTalkerIcon", "@quoteIcon")

# (garde, cible) : une image n'est écrite que si son fichier existe.
IMAGE_GUARDS = (("@if (picture != null) {",
                 '<div class="argu-card-picture" data-picture="@pictureKey"><img src="@picture" alt="" /></div>'),
                ("@if (drawerIcon != null) {", '<img src="@drawerIcon" alt="" />'),
                ("@if (smoothTalkerIcon != null) {", '<img src="@smoothTalkerIcon" alt="" />'),
                ("@if (quoteIcon != null) {", '<img src="@quoteIcon" alt="" />'))

# Les textes de la carte, dans l'ordre de la carte imprimée : un texte vide n'écrit rien.
CARD_TEXTS = (
    ('<h1 class="argu-card-title" data-field="Title">@detail.Name</h1>',),
    ('@if (detail.Header.Count > 0) { <header class="argu-card-header"> <p class="argu-card-family">'
     '@detail.Header[0]</p> @if (detail.Header.Count > 1) { <p class="argu-card-subfamily">'
     '@string.Join(" | ", detail.Header.Skip(1))</p> } </header> }',),
    ('@if (detail.Context.Length > 0) { <p class="argu-card-description" data-field="Context">@detail.Context</p> }',),
    ('@if (detail.Issue.Length > 0) { <p class="argu-card-description" data-field="Issue">@detail.Issue</p> }',),
    ('@if (detail.Drawer.Length > 0 || detail.SmoothTalker.Length > 0) { <ul class="argu-card-roles"> '
     '@if (detail.Drawer.Length > 0) { <li class="argu-card-role" data-field="Drawer"> '
     '@if (drawerIcon != null) { <img src="@drawerIcon" alt="" /> } <span>@detail.Drawer</span> </li> } '
     '@if (detail.SmoothTalker.Length > 0) { <li class="argu-card-role" data-field="SmoothTalker"> '
     '@if (smoothTalkerIcon != null) { <img src="@smoothTalkerIcon" alt="" /> } '
     '<span>@detail.SmoothTalker</span> </li> } </ul> }',),
    ('@if (detail.Suggestion.Length > 0) { <p class="argu-card-suggestion" data-field="Suggestion"> '
     '@if (quoteIcon != null) { <img src="@quoteIcon" alt="" /> } <span>@detail.Suggestion</span> </p> }',),
)
CARD_FIELDS = ("Title", "Context", "Issue", "Drawer", "SmoothTalker", "Suggestion")


def check_markup(s):
    view = view_of(s)
    shown = flat(view)
    # Un seul HtmlString : le rendu des blocs, que 2sxc a déjà écrit en HTML.
    if "Html.Raw" in view or view.count("new HtmlString(") != 1 or re.search(r"^\s*@:", view, flags=re.M):
        return "la page rend du texte non encodé"
    targets = re.findall(r"""\b(?:href|src)\s*=\s*["']([^"']*)["']""", view)
    if sorted(targets) != sorted(ALLOWED_TARGETS):
        return "les cibles de liens et d'images ont changé : %s" % sorted(targets)
    for guard, target in IMAGE_GUARDS:
        if (guard + " " + target) not in shown:
            return "une image n'est plus derrière sa garde : " + target
    for needle in ("var pictureKey = detail.PictureKeys.FirstOrDefault(key => fileOf(key) != null);",
                   "var picture = pictureKey == null ? null : fileOf(pictureKey);",
                   'return file.Exists ? url + "?v=" + file.LastWriteTimeUtc.ToString("yyyyMMddHHmm") : null;'):
        if needle not in shown:
            return "l'image de la carte n'est plus choisie par : " + needle
    # Les vignettes d'un rôle et de la suggestion s'écrivent entre la balise et son texte.
    for role, icon in (("Drawer", "drawerIcon"), ("SmoothTalker", "smoothTalkerIcon")):
        needle = ('@if (detail.%s.Length > 0) { <li class="argu-card-role" data-field="%s"> ' % (role, role)
                  + '@if (%s != null) { <img src="@%s" alt="" /> } ' % (icon, icon))
        if shown.count(needle) != 1:
            return "le rôle %s n'est plus écrit ainsi : %s" % (role, needle)
    if shown.count('@if (quoteIcon != null) { <img src="@quoteIcon" alt="" /> } <span>@detail.Suggestion</span>') != 1:
        return "la suggestion n'est plus écrite entre sa vignette et son texte"
    for texts in CARD_TEXTS:
        for needle in texts:
            if shown.count(needle) != 1:
                return "la carte n'écrit plus le texte ainsi : " + needle
    for name in CARD_FIELDS:
        if shown.count('data-field="%s"' % name) != 1:
            return "le champ %s n'est plus désigné une fois dans la carte" % name
    if any(re.search(r"<img\b(?![^>]*\balt=)", tag) for tag in re.findall(r"<img\b[^>]*>", view)):
        return "une image est écrite sans alternative"
    containers = re.findall(r'<div class="argu-entry[ "][^>]*>', view)
    if len(containers) != 2 or any('lang="@detail.Lang" dir="@detail.Dir"' not in flat(c) for c in containers):
        return "un des deux conteneurs ne porte pas la langue et la direction de la page"
    if shown.count('data-kind="@ScenarioPage.Kind"') != 1:
        return "la page ne dit plus son genre par ScenarioPage.Kind"
    if shown.count('data-kind="@ScenarioPage.Kind" data-key="@detail.Key"') != 1:
        return "la page ne dit plus sa cle"
    for section in ("Children", "Siblings"):
        needle = ('@if (detail.%s.Count > 0) { <section> <h2>@detail.Labels.%s</h2> <ul> '
                  '@foreach (var link in detail.%s) { <li><a href="@link.Url">@link.Name</a></li> } </ul> </section> }'
                  % (section, section, section))
        if shown.count(needle) != 1:
            return "la liste %s n'est plus écrite ainsi" % section
    return None


def check_correction(s):
    """La correction dans la carte (#2865, A01-33) n'est pas ouverte aux scénarios : son API refuse ce genre."""
    view = view_of(s)
    for needle in ("argu-propose", "mayPropose", "ProposalDraft", "<form", "<button", "<textarea", "argu-card-editing"):
        if needle in view:
            return "la page ouvre la correction dans la carte, que son API refuse aux scénarios : " + needle
    return None


def check_labels(s):
    # « Rattaché à » est celui d'EntryLabels ; les trois autres sont ceux de cette page.
    if "Parent = Pick(EntryLabels.ParentTexts, lang)," not in flat(csharp(s[LABELS])):
        return "le libellé du chemin n'est plus celui de la page d'une fiche"
    for name in ("NotFoundTexts", "ChildrenTexts", "SiblingsTexts"):
        entries = dictionary(s[LABELS], name)
        if entries is None or sorted(key for key, _ in entries) != sorted(LANGUAGES):
            return "%s ne couvre pas les 8 langues, une fois chacune" % name
        values = dict(entries)
        if any(not value.strip() for value in values.values()):
            return "%s porte un libellé vide" % name
        for lang in LANGUAGES[1:]:
            if values[lang] == values["fr"]:
                return "%s : le libellé %s est le texte français" % (name, lang)
    return None


SCENARIO = '.argu-entry[data-kind="scenario"]'


def check_colours(s):
    """La couleur est celle du bandeau de la carte imprimée ; son texte, noir ; le titre, blanc et gras comme elle."""
    printed, page = rule_of(s["printed"], ".title"), rule_of(s[STYLE], SCENARIO)
    if printed is None or page is None:
        return "la carte imprimée ou la page n'écrit plus son bandeau"
    band = printed.get("background-color") or printed.get("background")
    for name in ("--argu-color", "--argu-title"):
        if page.get(name, "").lower() != band.lower():
            return "%s n'est pas la couleur du bandeau de la carte imprimée : %s contre %s" % (
                name, page.get(name), band)
    title = rule_of(s[SHARED_STYLE], ".argu-entry .argu-card-title")
    if title is None or any(title.get(prop) != printed.get(prop) for prop in ("color", "font-weight", "text-transform")):
        return "le titre de la carte n'a plus la couleur, la graisse ou les capitales de la carte imprimée"
    text = rule_of(s[STYLE], SCENARIO + " .argu-card-description")
    if text is None or text.get("color", "").lower() not in ("#000", "#000000"):
        return "le texte de la carte n'est pas noir, comme sur la carte imprimée"
    return None


def check_card(s):
    """La page garde les mesures de la carte imprimée : le filet des rôles, la taille des trois vignettes."""
    printed, page = rule_of(s["printed"], ".roles"), rule_of(s[STYLE], ".argu-card-roles")
    if printed is None or page is None:
        return "la carte imprimée ou la page n'écrit plus ses rôles"
    for mine, its in (("border-block", "border-top"), ("border-block", "border-bottom")):
        if page.get(mine, "").split()[:2] != printed.get(its, "").split()[:2]:
            return "le filet des rôles n'a plus l'épaisseur de celui de la carte imprimée"
    if (page.get("justify-content") != printed.get("justify-content")
            or page.get("padding", "").replace("rem", "em") != printed.get("padding")):
        return "les rôles ne sont plus disposés comme sur la carte imprimée"
    for selector, its in (('.argu-card-role[data-field="Drawer"] img', ".roles .piocheur img"),
                          ('.argu-card-role[data-field="SmoothTalker"] img', ".roles .baratineur img"),
                          (".argu-card-suggestion img", ".suggestion img")):
        mine, printed_rule = rule_of(s[STYLE], selector), rule_of(s["printed"], its)
        if printed_rule is None or mine is None or any(mine.get(side) != printed_rule[side]
                                                      for side in ("width", "height") if side in printed_rule):
            return "la vignette %s n'a plus la taille de la carte imprimée" % selector
    return None


# Les classes que la vue écrit pour les marquer, sans règle à elles : le genre de la carte, la place
# réservée, la page introuvable (elle a les règles de .argu-entry).
MARKERS = ("argu-card-scenario", "argu-entry-community", "argu-entry-notfound")
OWN = re.compile(r'^\.argu-(?:entry\[data-kind="scenario"\]|card-(?:roles?|suggestion))(?![\w-])')
LINKS = ('<link rel="stylesheet" href="@App.Folder.Url/src/styles/entry.css" data-enableoptimizations="150" />\n'
         '<link rel="stylesheet" href="@App.Folder.Url/src/styles/scenario.css" data-enableoptimizations="150" />')


def check_sheet(s):
    """La feuille du scénario se lit après l'autre, ne touche qu'à sa page, et chaque classe de la vue a une règle."""
    view = view_of(s)
    if view.count(LINKS) != 1:
        return "la feuille du scénario n'est plus chargée une fois, après entry.css"
    for selector in selectors(s[STYLE]):
        if not OWN.match(selector):
            return "la feuille du scénario touche autre chose que sa page : " + selector
    both = css(s[STYLE]) + css(s[SHARED_STYLE])
    used = sorted(set(name for names in re.findall(r'class="([^"]+)"', view) for name in names.split()))
    for name in used:
        if name not in MARKERS and not re.search(r"\." + re.escape(name) + r"(?![\w-])", both):
            return "la classe %s n'a de règle dans aucune des deux feuilles" % name
    return None


def load_illustrations(name="p24_218_illustrations"):
    """L'outil qui fabrique les images que la vue cherche, chargé depuis son fichier."""
    spec = importlib.util.spec_from_file_location(name, str(ILLUSTRATIONS))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@functools.lru_cache(maxsize=None)
def illustrations():
    """Le même, chargé une fois par exécution : le contrat lit l'outil, il n'en recopie pas les noms."""
    return load_illustrations()


def illustrations_plan(tool):
    """(noms des vignettes, dos de carte à fabriquer, catégories sans illustration), lus dans l'outil."""
    todo, missing, _orphans = tool.plan()
    return sorted(tool.icons()), todo, missing


def refused_illustrations(tool):
    """Ce que dit l'outil d'illustrations quand son `--check` refuse (code et sortie) ; None s'il accepte."""
    buffer = io.StringIO()
    real, sys.stdout = sys.stdout, buffer
    try:
        code = tool.main(["--check"])
    finally:
        sys.stdout = real
    if code == 0:
        return None
    return "l'outil des illustrations dit non (code %s) : %s" % (code, " ".join(buffer.getvalue().split()))


def check_local(s):
    """Aucune ressource d'un autre site, ni police, ni image, ni script ; et les images que la vue
    cherche se fabriquent toutes depuis le dépôt."""
    if any(re.search(r"url\(|@import|@font-face", css(s[name])) for name in (STYLE, SHARED_STYLE)):
        return "une feuille de style charge une ressource"
    view = view_of(s)
    if re.search(r"https?://", view) or view.count("<script") != 0:
        return "la vue nomme un autre site, ou porte un script"
    if 'var url = App.Folder.Url + "/images/scenario/" + name + ".png";' not in view:
        return "les images de la carte ne viennent plus de l'application"
    try:
        names, _todo, missing = illustrations_plan(illustrations())
    except (Exception, SystemExit) as x:
        return "l'outil des illustrations ne se lit plus : %s : %s" % (type(x).__name__, x)
    looked = sorted(set(re.findall(r'fileOf\("([\w-]+)"\)', view)))
    if looked != names:
        return "la vue cherche des vignettes que l'outil ne fabrique pas : %s contre %s" % (looked, names)
    if missing:
        return "une categorie de l'export est restee sans son illustration : %s" % ", ".join(missing)
    return None


TEXT_CHECKS = [("source", check_source), ("adaptateur", check_adaptor), ("champs", check_fields),
               ("blocs", check_blocks), ("introuvable", check_not_found), ("en-tete", check_head),
               ("balisage", check_markup), ("correction", check_correction), ("libelles", check_labels),
               ("couleurs", check_colours), ("carte", check_card), ("feuille", check_sheet), ("local", check_local)]

# (règle, fichier, motif, remplacement) : chaque mutant ne doit violer que sa règle.
TEXT_MUTANTS = [
    ("source", VIEW, "@inherits Custom.Hybrid.RazorTyped", "@inherits Custom.Hybrid.Razor14"),
    # « details » est l'adresse de la vue des règles, dans la même application (#2812, A01-27).
    ("source", VIEW, 'MyPage.Parameters.Get("pk")', 'MyPage.Parameters.Get("details")'),
    ("source", VIEW, "AsList(App.Data[ScenarioPage.TypeName])", 'AsList(App.Data["Fallacy"])'),
    ("source", VIEW, "var rootKey = ScenarioPage.RootKeyOf(all);", 'var rootKey = "";'),
    ("source", VIEW, 'key == rootKey ? Link.To() : Link.To(parameters: "pk=" + key)',
     'key == rootKey ? "/Scenarios" : "pk=" + key'),
    ("adaptateur", VIEW, 'Entity.EntityGuid.ToString("D").ToLowerInvariant()', "Entity.EntityId.ToString()"),
    ("adaptateur", VIEW, "return Child(ScenarioPage.SubcategoryField) ?? Child(ScenarioPage.CategoryField);",
     "return Child(ScenarioPage.CategoryField);"),
    ("adaptateur", VIEW, "return Child(EntryFields.Original);", "return null;"),
    ("adaptateur", VIEW, 'return Item.String(field, required: false) ?? "";', "return Item.String(field);"),
    ("adaptateur", VIEW, "public bool Has(string field) { return Item.ContainsKey(field); }",
     "public bool Has(string field) { return true; }"),
    ("adaptateur", VIEW, "var first = Item.Children(field).FirstOrDefault();",
     "var first = Item.Children(ScenarioPage.CategoryField).FirstOrDefault();"),
    ("adaptateur", VIEW, "field == ScenarioPage.SmoothTalkerField && !Item.ContainsKey(field)",
     'field == "SmoothTalker" || !Item.ContainsKey(field)'),
    ("adaptateur", VIEW, "field = ScenarioPage.SmoothTalkerLegacyField;", "field = ScenarioPage.SmoothTalkerField;"),
    ("adaptateur", VIEW, "public int Rank { get { return 0; } }", "public int Rank { get { return 1; } }"),
    ("champs", PAGE, 'TitleField = "Title"', 'TitleField = "Name"'),
    ("champs", PAGE, 'SubcategoryField = "Subcategory"', 'SubcategoryField = "SubCategory"'),
    ("champs", PAGE, 'SmoothTalkerLegacyField = "Smooth talker"', 'SmoothTalkerLegacyField = "Smooth talker "'),
    ("champs", PAGE, 'TypeName = "Scenario"', 'TypeName = "Scenarii"'),
    ("champs", PAGE, 'BlocksField = "InnerContent"', 'BlocksField = "Content"'),
    ("champs", PAGE, 'DrawerField = "Drawer"', 'DrawerField = "Tireur"'),
    ("balisage", VIEW, 'data-kind="@ScenarioPage.Kind"', 'data-kind="fallacy"'),
    ("blocs", VIEW, "var takesBlocks = item != null && detail.Entry.Has(ScenarioPage.BlocksField);",
     "var takesBlocks = item != null;"),
    ("blocs", VIEW, "try { hasBlocks = item.IsNotEmpty(ScenarioPage.BlocksField); }", "try { hasBlocks = true; }"),
    ("blocs", VIEW, "if (hasBlocks) {", "if (true) {"),
    ("blocs", VIEW, "        @blocks\n", ""),
    ("blocs", VIEW, "ToString()); }\n      catch (Exception x) { blocksError = x.Message; }",
     "ToString()); }\n      finally { }"),
    ("blocs", VIEW, "blocksError != null && MyUser.IsContentAdmin", "blocksError != null"),
    ("blocs", VIEW, "@if (takesBlocks && (hasBlocks || MyUser.IsContentAdmin)) {", "@if (true) {"),
    ("introuvable", VIEW, "SetHttpStatus(404", "SetHttpStatus(200"),
    ("introuvable", VIEW, "<h1>@detail.Labels.NotFound</h1>", "<h1>Introuvable</h1>"),
    ("en-tete", VIEW, "meta.Content = description;", "Kit.Page.SetDescription(description);"),
    ("en-tete", VIEW, ", DotNetNuke.Entities.Portals.PortalSettings.Current.ActiveTab.Title);", ");"),
    ("en-tete", VIEW, "if (picture != null) { Kit.Page", "{ Kit.Page"),
    ("en-tete", VIEW, "var description = detail.Context.Length > 0 ? detail.Context : detail.Name;",
     "var description = detail.Name;"),
    ("en-tete", VIEW, 'Kit.Page.AddOpenGraph("og:description", description);',
     'Kit.Page.AddOpenGraph("og:description", detail.Name);'),
    ("balisage", VIEW, "@detail.Name</h1>", "@Html.Raw(detail.Name)</h1>"),
    ("balisage", VIEW, '<p class="argu-card-subfamily">@string.Join(" | ", detail.Header.Skip(1))</p>',
     '<p class="argu-card-subfamily">@Html.Raw(string.Join(" | ", detail.Header.Skip(1)))</p>'),
    ("balisage", VIEW, "        @if (picture != null) {\n", "        @if (true) {\n"),
    ("balisage", VIEW, '<li><a href="@step.Url">', '<li><a href="@step.Name">'),
    ("balisage", VIEW, "@if (detail.Context.Length > 0) {", "@if (true) {"),
    ("balisage", VIEW, "@if (detail.Suggestion.Length > 0) {", "@if (true) {"),
    ("balisage", VIEW, "@if (detail.Drawer.Length > 0 || detail.SmoothTalker.Length > 0) {", "@if (true) {"),
    ("balisage", VIEW, "@if (drawerIcon != null) {", "@if (true) {"),
    ("balisage", VIEW, "detail.PictureKeys.FirstOrDefault(key =>", "detail.PictureKeys.LastOrDefault(key =>"),
    ("balisage", VIEW, 'data-field="Issue"', 'data-field="Enjeu"'),
    ("balisage", VIEW, '<img src="@picture" alt="" />', '<img src="@picture" />'),
    ("balisage", VIEW, '<div class="argu-entry argu-entry-notfound" lang="@detail.Lang" dir="@detail.Dir">',
     '<div class="argu-entry argu-entry-notfound">'),
    ("balisage", VIEW, '<div class="argu-entry" lang="@detail.Lang" dir="@detail.Dir"\n', '<div class="argu-entry"\n'),
    ("balisage", VIEW, "@detail.Labels.Siblings</h2>", "@detail.Labels.Children</h2>"),
    ("correction", VIEW, '<section class="argu-entry-community"',
     '<form action="/api/argumentum/propose" method="post"></form><section class="argu-entry-community"'),
    ("libelles", LABELS, '{ "zh", "本栏目内" }', '{ "zh", "Dans cette rubrique" }'),
    ("libelles", LABELS, '{ "es", "En la misma sección" }', '{ "es", "Dans la même rubrique" }'),
    ("libelles", LABELS, '{ "ru", "Сценарий не найден" }', '{ "ru", "" }'),
    ("libelles", LABELS, "Parent = Pick(EntryLabels.ParentTexts, lang),", 'Parent = "Rattaché à",'),
    ("couleurs", STYLE, "--argu-color: #af1313;", "--argu-color: #af1314;"),
    ("couleurs", STYLE, "--argu-title: #af1313;", "--argu-title: #333333;"),
    ("couleurs", STYLE, "color: #000; }", "color: #333; }"),
    ("carte", STYLE, "border-block: 2px solid var(--argu-color);", "border-block: 3px solid var(--argu-color);"),
    ("carte", STYLE, '.argu-card-role[data-field="Drawer"] img { width: 2em; height: 2em; }',
     '.argu-card-role[data-field="Drawer"] img { width: 2.5em; height: 2.5em; }'),
    ("carte", STYLE, "padding: 1rem 0;", "padding: 1rem;"),
    ("feuille", STYLE, SCENARIO + " .argu-card-title { border-top: 0; }",
     ".argu-entry .argu-card-title { border-top: 0; }"),
    ("feuille", STYLE, ".argu-card-role {\n", ".argu-entry-main .argu-card-role {\n"),
    ("feuille", VIEW, LINKS, "\n".join(reversed(LINKS.split("\n")))),
    ("local", STYLE, "margin-top: -.1em; }",
     "margin-top: -.1em; } .argu-card-suggestion img { background: url(https://exemple.org/f.png); }"),
    ("local", VIEW, 'App.Folder.Url + "/images/scenario/"', '"/ailleurs/" + "/images/scenario/"'),
    ("local", VIEW, '<section class="argu-entry-community"',
     '<!-- https://exemple.org --><section class="argu-entry-community"'),
    ("local", VIEW, '<section class="argu-entry-community"',
     '<script></script><section class="argu-entry-community"'),
    # La vue cherche une vignette que l'outil d'illustrations ne fabrique pas.
    ("local", VIEW, 'fileOf("quote")', 'fileOf("citation")'),
]
STRIPPERS = {STYLE: css, SHARED_STYLE: css}


def run_text(sources, checks=TEXT_CHECKS):
    return [(name, why) for name, why in ((name, check(sources)) for name, check in checks) if why]


def run_text_mutants(sources, checks=TEXT_CHECKS, kills=None):
    failures = []
    for index, (rule, name, old, new) in enumerate(TEXT_MUTANTS):
        label = "%s#%d" % (rule, index)
        stripped = view_of(sources) if name == VIEW else STRIPPERS.get(name, csharp)(sources[name])
        if old not in stripped:
            failures.append("mutant %s : motif introuvable dans %s" % (label, name))
            continue
        broken = dict(sources)
        broken[name] = stripped.replace(old, new, 1)
        hit = [found for found, _why in run_text(broken, checks)]
        if kills is not None:
            kills.append((label, hit))
        if hit != [rule]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (label, hit, rule))
    return failures


# --------------------------------------------------------------------------------------
# Les scénarios fictifs et leurs attentes, écrits à la main.
# --------------------------------------------------------------------------------------

def key(n):
    return "00000000-0000-0000-0000-%012d" % n


# 36 caractères hexadécimaux, sans tirets : la longueur d'une cle, pas sa forme.
BAD_KEY = "5f3a5f3a5f3a5f3a5f3a5f3a5f3a5f3a5f3a"
ROOT, MYTH, HIST, POLIT, ANTIQ, MOYEN = (key(n) for n in range(1, 7))
# Des lettres hexadécimales, pour que la cle écrite en majuscules soit une autre écriture.
MUFFIN = "00000000-0000-0000-0000-00000000cafe"
UN, DEUX, DIRECT, SANS_NOM = key(8), key(9), key(10), key(11)
VETO, VETO_BAS, ZULU, AVION = key(12), key(13), key(14), key(15)
CONTES, CONTES_BIS, DERNIER, ENFANT = key(16), key(17), key(18), key(19)
# Des titres en arabe : la page s'écrit de droite à gauche, et garde l'ordre de ses listes.
AR_ROOT, AR_HIST, AR_ANTIQ, AR_MUFFIN = "السيناريوهات", "التاريخ", "العصور القديمة", "الكعكة"


def node(id_, guid, subcategory=0, category=0, original=0, **fields):
    return {"id": id_, "guid": guid, "subcategory": subcategory, "category": category, "original": original,
            "fields": {name: (value if isinstance(value, dict) else {"fr": value})
                       for name, value in fields.items()}}


TREE = [
    node(1, ROOT, Title={"fr": "Scénarios", "en": "Scenarios", "ar": AR_ROOT}),
    # Les catégories sont écrites dans le désordre : le type n'a pas de rang, l'ordre est alphabétique.
    node(30, MYTH, category=1, Title={"fr": "Mythologie", "en": "Mythology"}),
    node(40, POLIT, category=1, Title={"fr": "Politique", "en": "Politics"}),
    node(20, HIST, category=1, Title={"fr": "Histoire", "en": "History", "ar": AR_HIST}),
    node(52, MOYEN, category=20, Title={"fr": "Moyen Age", "en": "Middle Ages"}),
    node(51, ANTIQ, category=20, Title={"fr": "Antiquite", "en": "Antiquity", "ar": AR_ANTIQ}),
    node(70, MUFFIN, subcategory=51, Title={"fr": "Le muffin", "en": "The muffin", "ar": AR_MUFFIN},
         Context={"fr": "Contexte FR <script>alert(1)</script>", "en": "Context EN"},
         Issue={"fr": "Enjeu FR", "en": "Issue EN"}, Drawer={"fr": "Piocheur FR", "en": "Drawer EN"},
         SmoothTalker={"fr": "Baratineur FR", "en": "Smooth talker EN"},
         Suggestion={"fr": "Suggestion FR", "en": "Suggestion EN"}),
    node(81, UN, subcategory=51, Title={"fr": "Voisin un", "en": "Neighbour one"}),
    node(82, DEUX, subcategory=51, Title={"fr": "Voisin deux", "en": "Neighbour two"}),
    # Un scénario directement sous une catégorie, sans sous-catégorie.
    node(100, DIRECT, category=30, Title="Direct"),
    # Sans nom, ou sans cle bien écrite : jamais un lien. Sans cle bien écrite : jamais une page.
    node(110, SANS_NOM, subcategory=51, Title=""),
    node(111, BAD_KEY, subcategory=51, Title="Cle mal ecrite"),
    # L'ordre ne dépend ni de la casse ni du point de code : « VETO » et « veto » sont un même titre,
    # que la cle départage ; « avion » vient avant « Zulu ».
    node(121, VETO, category=40, Title="VETO"),
    node(122, VETO_BAS, category=40, Title="veto"),
    node(123, ZULU, category=40, Title="Zulu"),
    node(124, AVION, category=40, Title="avion"),
    # Deux feuilles de même titre : la cle les départage.
    node(132, CONTES_BIS, category=30, Title="Contes"),
    node(131, CONTES, category=30, Title="Contes"),
    # Une profondeur que le corpus n'a pas : quatre.
    node(140, DERNIER, subcategory=52, Title="Dernier"),
    node(141, ENFANT, subcategory=140, Title="Enfant"),
]


def version(id_, original, langue, state, **fields):
    return node(id_, "", original=original, Langue=langue, State=state, **fields)


VERSIONS = TREE + [
    # La première élue, puis une version qui part d'elle, élue aussi : la seconde l'emporte et
    # garde les textes de la première.
    version(201, 70, "fr", "elected", Context="Premiere elue", Issue="Enjeu elu", Drawer="Piocheur elu"),
    version(202, 201, "fr-FR", "elected", Title="Muffin elu"),
    # Les autres ne changent pas la page française : proposée, refusée, sans langue, anglaise.
    version(203, 70, "fr", "proposed", Context="Texte propose", Reason="Plus clair"),
    version(204, 70, "fr", "refused", Title="Refusee"),
    version(205, 70, "", "elected", Title="Sans langue"),
    version(206, 70, "en", "elected", Title="Elected muffin"),
    # Une version à qui l'on a rempli une cle et une sous-catégorie par erreur n'est ni une page ni un enfant.
    node(207, key(207), subcategory=51, original=70, Title="Fausse fiche", Langue="fr", State="proposed"),
    # Une version élue sur un voisin change aussi son nom, et sa place, dans la liste.
    version(208, 81, "fr", "elected", Title="Avant tout"),
    # Une version française partie d'une version anglaise ne prend rien de l'anglaise.
    version(209, 206, "fr", "proposed", Context="Depuis l'anglais"),
]

# Une saisie fautive : deux fiches qui se désignent l'une l'autre, et deux versions en cercle.
LOOP = [node(1, key(1), subcategory=2, Title="Une"), node(2, key(2), subcategory=1, Title="Deux"),
        version(3, 4, "fr", "elected", Title="Cercle"), version(4, 3, "fr", "elected", Title="Cercle")]

# Le même corpus importé deux fois sous des identifiants différents : la dernière copie gagne.
TWICE = [node(1, ROOT, Title="Ancienne racine"), node(2, MYTH, category=1, Title="Ancienne"),
         node(11, ROOT, Title="Racine"), node(12, MYTH, category=11, Title="Nouvelle")]

# Deux racines distinctes : la plus ancienne est la page nue.
TWO_ROOTS = [node(1, ROOT, Title="Ancienne"), node(9, MYTH, Title="Autre")]

# Une version anglaise élue, puis une version française élue qui part d'elle : la page française
# saute l'étape anglaise et lit le reste du texte sur la fiche (contre-revue de po-2024, 31/12).
CROSS = [dict(TREE[6])] + [
    version(201, 70, "en", "elected", Context="Elected context", Issue="Elected issue"),
    version(202, 201, "fr", "elected", Title="Muffin lu")]

# Le type de 2021 nommait « Smooth talker » le baratineur (web2, 28/12/2026) ; la pose le renomme
# (P24-191). La page lit le nom que le site porte.
OLD_NAME = []
for entry in TREE:
    copy = dict(entry, fields=dict(entry["fields"]))
    if copy["guid"] == MUFFIN:
        copy["fields"]["Smooth talker"] = copy["fields"].pop("SmoothTalker")
    OLD_NAME.append(copy)

SETS = {"arbre": TREE, "versions": VERSIONS, "cercle": LOOP, "deux-fois": TWICE, "deux-racines": TWO_ROOTS,
        "langue-en-chaine": CROSS, "champ-de-2021": OLD_NAME}


def to(key_, name):
    return [key_, name, "url:" + key_]


LIBELLES = {"fr": dict(notFound="Scénario introuvable", parent="Rattaché à", children="Dans cette rubrique",
                       siblings="Dans la même rubrique"),
            "en": dict(notFound="Scenario not found", parent="Part of", children="In this section",
                       siblings="In the same section"),
            "ar": dict(notFound="السيناريو غير موجود", parent="ينتمي إلى", children="في هذا القسم",
                       siblings="في القسم نفسه")}

SCENARIOS = [
    ("fiche-fr", "arbre", "fr-FR", MUFFIN, dict(
        found=True, lang="fr", dir="ltr", key=MUFFIN, rootKey=ROOT, id=70, elected=0, takesVersions=True,
        name="Le muffin", context="Contexte FR <script>alert(1)</script>", issue="Enjeu FR", drawer="Piocheur FR",
        smoothTalker="Baratineur FR", suggestion="Suggestion FR", level=3, header=["Histoire", "Antiquite"],
        path=[to(ROOT, "Scénarios"), to(HIST, "Histoire"), to(ANTIQ, "Antiquite")], parent=to(ANTIQ, "Antiquite"),
        siblings=[to(DEUX, "Voisin deux"), to(UN, "Voisin un")], children=[], pictures=[MUFFIN, ANTIQ, HIST, ROOT],
        labels=LIBELLES["fr"])),
    ("fiche-en", "arbre", "en-US", MUFFIN, dict(
        found=True, lang="en", name="The muffin", context="Context EN", issue="Issue EN", drawer="Drawer EN",
        smoothTalker="Smooth talker EN", suggestion="Suggestion EN", header=["History", "Antiquity"],
        path=[to(ROOT, "Scenarios"), to(HIST, "History"), to(ANTIQ, "Antiquity")], parent=to(ANTIQ, "Antiquity"),
        # En anglais, l'ordre des voisins n'est pas celui du français.
        siblings=[to(UN, "Neighbour one"), to(DEUX, "Neighbour two")], labels=LIBELLES["en"])),
    ("fiche-ar", "arbre", "ar-SA", MUFFIN, dict(
        found=True, lang="ar", dir="rtl", name=AR_MUFFIN, header=[AR_HIST, AR_ANTIQ],
        path=[to(ROOT, AR_ROOT), to(HIST, AR_HIST), to(ANTIQ, AR_ANTIQ)], labels=LIBELLES["ar"])),
    ("direction-fa", "arbre", "fa-IR", MUFFIN, dict(lang="fa", dir="rtl")),
    ("sans-cle", "arbre", "fr-FR", None, dict(
        found=True, key=ROOT, rootKey=ROOT, id=1, name="Scénarios", level=0, header=[], path=[], parent=None,
        siblings=[], children=[to(HIST, "Histoire"), to(MYTH, "Mythologie"), to(POLIT, "Politique")],
        pictures=[ROOT])),
    ("cle-vide", "arbre", "en-US", "  ", dict(found=True, key=ROOT, name="Scenarios")),
    ("categorie", "arbre", "fr-FR", HIST, dict(
        found=True, level=1, name="Histoire", header=[], parent=to(ROOT, "Scénarios"),
        siblings=[to(MYTH, "Mythologie"), to(POLIT, "Politique")],
        children=[to(ANTIQ, "Antiquite"), to(MOYEN, "Moyen Age")], pictures=[HIST, ROOT])),
    ("sous-categorie", "arbre", "fr-FR", ANTIQ, dict(
        level=2, name="Antiquite", header=["Histoire"], siblings=[to(MOYEN, "Moyen Age")],
        children=[to(MUFFIN, "Le muffin"), to(DEUX, "Voisin deux"), to(UN, "Voisin un")],
        pictures=[ANTIQ, HIST, ROOT])),
    ("scenario-direct", "arbre", "fr-FR", DIRECT, dict(
        found=True, level=2, name="Direct", header=["Mythologie"], parent=to(MYTH, "Mythologie"),
        siblings=[to(CONTES, "Contes"), to(CONTES_BIS, "Contes")], pictures=[DIRECT, MYTH, ROOT])),
    ("profondeur-quatre", "arbre", "fr-FR", ENFANT, dict(
        found=True, level=4, name="Enfant", header=["Histoire", "Moyen Age", "Dernier"],
        path=[to(ROOT, "Scénarios"), to(HIST, "Histoire"), to(MOYEN, "Moyen Age"), to(DERNIER, "Dernier")],
        parent=to(DERNIER, "Dernier"), pictures=[ENFANT, DERNIER, MOYEN, HIST, ROOT])),
    ("ordre-sans-casse-ni-point-de-code", "arbre", "fr-FR", POLIT, dict(
        children=[to(AVION, "avion"), to(VETO, "VETO"), to(VETO_BAS, "veto"), to(ZULU, "Zulu")])),
    ("memes-titres", "arbre", "fr-FR", MYTH, dict(
        children=[to(CONTES, "Contes"), to(CONTES_BIS, "Contes"), to(DIRECT, "Direct")])),
    ("sans-nom", "arbre", "fr-FR", SANS_NOM, dict(found=True, id=110, name="")),
    ("cle-mal-ecrite", "arbre", "fr-FR", BAD_KEY, dict(found=False, id=0, key=BAD_KEY)),
    ("cle-inconnue", "arbre", "fr-FR", key(99), dict(found=False, id=0, key=key(99), name=None, children=[])),
    ("cle-chemin", "arbre", "fr-FR", "../../web.config", dict(found=False, id=0)),
    ("cle-accolades", "arbre", "fr-FR", "{" + MUFFIN.upper() + "}", dict(found=False)),
    ("cle-sans-tirets", "arbre", "fr-FR", MUFFIN.replace("-", ""), dict(found=False)),
    ("cle-trop-longue", "arbre", "fr-FR", MUFFIN + "0", dict(found=False)),
    ("cle-majuscules", "arbre", "fr-FR", MUFFIN.upper(), dict(found=True, key=MUFFIN)),
    ("cle-espaces", "arbre", "fr-FR", " " + MUFFIN + " ", dict(found=True, key=MUFFIN)),
    ("culture-inconnue", "arbre", "xx-YY", MUFFIN, dict(found=True, lang="fr", dir="ltr")),
    ("culture-absente", "arbre", None, MUFFIN, dict(found=True, lang="fr")),
    ("version-elue", "versions", "fr-FR", MUFFIN, dict(
        found=True, id=70, elected=202, name="Muffin elu", context="Premiere elue", issue="Enjeu elu",
        drawer="Piocheur elu", smoothTalker="Baratineur FR", suggestion="Suggestion FR", takesVersions=True,
        siblings=[to(UN, "Avant tout"), to(DEUX, "Voisin deux")])),
    ("version-autre-langue", "versions", "en-US", MUFFIN, dict(
        found=True, elected=206, name="Elected muffin", context="Context EN", issue="Issue EN",
        siblings=[to(UN, "Neighbour one"), to(DEUX, "Neighbour two")])),
    ("version-aucune-ici", "versions", "ar-SA", MUFFIN, dict(elected=0, name=AR_MUFFIN)),
    ("version-en-chaine", "langue-en-chaine", "fr-FR", MUFFIN, dict(
        found=True, elected=202, name="Muffin lu", context="Contexte FR <script>alert(1)</script>", issue="Enjeu FR")),
    ("version-nest-pas-une-fiche", "versions", "fr-FR", key(207), dict(found=False, id=0)),
    ("nom-elu-chez-l-enfant", "versions", "fr-FR", ANTIQ, dict(
        children=[to(UN, "Avant tout"), to(MUFFIN, "Muffin elu"), to(DEUX, "Voisin deux")])),
    ("cercle", "cercle", "fr-FR", key(1), dict(
        found=True, name="Une", elected=0, level=1, parent=to(key(2), "Deux"), rootKey="")),
    ("cercle-sans-cle", "cercle", "fr-FR", None, dict(found=False, id=0)),
    ("deux-fois", "deux-fois", "fr-FR", MYTH, dict(
        found=True, id=12, name="Nouvelle", parent=to(ROOT, "Racine"), rootKey=ROOT)),
    ("deux-fois-racine", "deux-fois", "fr-FR", None, dict(
        found=True, id=11, name="Racine", children=[to(MYTH, "Nouvelle")], rootKey=ROOT)),
    ("deux-racines", "deux-racines", "fr-FR", None, dict(found=True, id=1, name="Ancienne", rootKey=ROOT)),
    ("champ-de-2021", "champ-de-2021", "fr-FR", MUFFIN, dict(found=True, smoothTalker="Baratineur FR")),
    ("champ-de-2021-en", "champ-de-2021", "en-US", MUFFIN, dict(smoothTalker="Smooth talker EN")),
] + [("langue-" + lang, "arbre", CULTURES[lang], MUFFIN, dict(
    found=True, lang=lang, dir="rtl" if lang in ("ar", "fa") else "ltr",
    name={"ar": AR_MUFFIN, "en": "The muffin"}.get(lang, "Le muffin"))) for lang in LANGUAGES]

# Un type sans les champs d'une version, comme celui du site tant qu'A01-28 n'est pas posé.
SETS["sans-champs"] = [dict(entry, bare=True) for entry in TREE]
SCENARIOS += [("prend-des-versions", "arbre", "fr-FR", MUFFIN, dict(takesVersions=True)),
              ("type-sans-champs", "sans-champs", "fr-FR", MUFFIN, dict(found=True, takesVersions=False))]

# En chinois, l'ordre des listes est celui du pinyin : 公鸡, 黄牛, 马路, 兔子. Le point de code les
# rangerait autrement, 兔子 la première (mesure du 02/01/2027 sous ICU, où le français, l'anglais et le
# portugais rangent pareil) : ils sont écrits ici dans cet ordre-là, pour qu'un ordre qui ne trie pas se voie.
ZH_PEN, ZH_RABBIT, ZH_ROOSTER, ZH_ROAD, ZH_OX = (key(n) for n in range(302, 307))
SETS["chinois"] = [
    node(301, key(301), Title="Animaux"),
    node(302, ZH_PEN, category=301, Title="Quatre mots"),
    node(303, ZH_RABBIT, subcategory=302, Title={"zh": "兔子"}),
    node(304, ZH_ROOSTER, subcategory=302, Title={"zh": "公鸡"}),
    node(305, ZH_ROAD, subcategory=302, Title={"zh": "马路"}),
    node(306, ZH_OX, subcategory=302, Title={"zh": "黄牛"}),
]
SCENARIOS += [("ordre-en-chinois", "chinois", CULTURES["zh"], ZH_PEN, dict(
    found=True, lang="zh",
    children=[to(ZH_ROOSTER, "公鸡"), to(ZH_OX, "黄牛"), to(ZH_ROAD, "马路"), to(ZH_RABBIT, "兔子")]))]


# --------------------------------------------------------------------------------------
# Le corpus entier : ce que disent le CSV et l'export, comparé à ce que la page calcule.
# --------------------------------------------------------------------------------------

COUNTS = {0: 1, 1: 7, 2: 21, 3: 167}
# (champ du modele, colonne du CSV) : le titre se lit `titre` en francais, `title` sinon.
COLUMNS = {"name": {"fr": "titre", "en": "title"}, "smoothTalker": {"fr": "baratineur", "en": "smoothTalker"},
           "drawer": {"fr": "piocheur", "en": "drawer"}, "context": {"fr": "contexte", "en": "context"},
           "issue": {"fr": "enjeu", "en": "issue"}, "suggestion": {"fr": "suggestion", "en": "suggestion_en"}}
BASES = {"name": "title", "smoothTalker": "smoothTalker", "drawer": "drawer", "context": "context",
         "issue": "issue", "suggestion": "suggestion"}


def column(field, lang):
    if lang in ("fr", "en"):
        return COLUMNS[field][lang]
    return BASES[field] + "_" + lang


def export_shapes():
    """Les deux relations de l'export, par bloc : [(forme, nombre)], mesuré sur le fichier suivi.

    La page lit la rubrique d'une entité dans ses relations `Category` et `Subcategory`. Mesure du
    02/01/2027 : elles ne sont écrites que dans le bloc de français — 1 373 blocs sans aucune (les
    sept autres langues, et la racine), 28 avec leur catégorie seules (catégories et
    sous-catégories), 167 avec les deux (les scénarios). C'est ce que le site doit replier dans les
    sept autres langues, et ce que la pose vérifie en premier (fiche P24-218)."""
    shapes = collections.Counter()
    for entity in ElementTree.parse(str(EXPORT)).getroot().iter("Entity"):
        category = (entity.findtext("Category") or "").strip()
        subcategory = (entity.findtext("Subcategory") or "").strip()
        if category and subcategory:
            forme = "les deux"
        elif category:
            forme = "categorie"
        elif subcategory:
            forme = "sous-categorie seule"
        else:
            forme = "aucune"
        shapes[forme] += 1
    return sorted(shapes.items())


def read_export():
    """(textes par Guid : {champ: {lang: texte}}, {Guid: (catégorie, sous-catégorie)}) de l'export suivi.

    Les deux relations n'y sont écrites que dans le bloc de français : une autre forme de l'export
    est refusée en la nommant, avant toute page jouée."""
    shapes = export_shapes()
    if shapes != PINNED["relations de l'export"]:
        raise ValueError("relations de l'export : %s (epingle : %s) - remesurer avant de repingler"
                         % (shapes, PINNED["relations de l'export"]))
    fields, relations = collections.OrderedDict(), {}
    for entity in ElementTree.parse(str(EXPORT)).getroot().iter("Entity"):
        guid, lang = entity.findtext("Guid").strip().lower(), entity.findtext("Language").strip()[:2].lower()
        values = fields.setdefault(guid, collections.defaultdict(dict))
        for child in entity:
            if child.tag not in ("Guid", "Language", "Category", "Subcategory"):
                values[child.tag][lang] = child.text or ""
        if lang == "fr":
            relations[guid] = ((entity.findtext("Category") or "").strip().lower(),
                               (entity.findtext("Subcategory") or "").strip().lower())
    return fields, relations


def corpus():
    """(entites, attendus par (langue, Guid), liens attendus, textes attendus).

    Les entites viennent de l'export suivi - une par Guid, ses huit langues, ses deux relations - ;
    les textes attendus sont les six colonnes du CSV, dans les huit langues. L'arbre de l'export est
    recoupé avec le `path` du CSV : les scénarios d'une sous-catégorie sont ceux d'un même « N.M »,
    les sous-catégories d'une catégorie ceux d'un même « N »."""
    fields, relations = read_export()
    with io.open(str(CARDS / "Argumentum Scenarii - Cards.csv"), encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_guid = {row["guid"].strip().lower(): row for row in rows}

    def above(guid):
        """Le Guid de la sous-catégorie, sinon de la catégorie, d'une entité ; '' pour la racine."""
        category, subcategory = relations[guid]
        return subcategory or category

    def ancestors(guid):
        """De la racine à l'entité."""
        chain, seen = [guid], set()
        while guid not in seen and above(guid):
            seen.add(guid)
            guid = above(guid)
            chain.append(guid)
        chain.reverse()
        return chain

    def level(guid):
        return len(ancestors(guid)) - 1

    children = collections.defaultdict(list)
    for guid in fields:
        if above(guid):
            if above(guid) not in fields:
                raise ValueError("%s : sa rubrique %s n'est pas dans l'export - remesurer" % (guid, above(guid)))
            children[above(guid)].append(guid)
    depths = collections.Counter(level(guid) for guid in fields)
    if dict(sorted(depths.items())) != COUNTS:
        raise ValueError("profondeurs de l'export : %s (epingle : %s) - remesurer avant de repingler"
                         % (dict(sorted(depths.items())), sorted(COUNTS.items())))
    leaves = sorted(guid for guid in fields if level(guid) == 3)
    if len(rows) != COUNTS[3] or len(by_guid) != COUNTS[3] or leaves != sorted(by_guid):
        raise ValueError("%d lignes au CSV, %d Guid distincts, %d feuilles a l'export (epingle : %d) - "
                         "remesurer avant de repingler" % (len(rows), len(by_guid), len(leaves), COUNTS[3]))
    prefixes = {}
    for sub in (guid for guid in fields if level(guid) == 2):
        names = {by_guid[leaf]["path"].rsplit(".", 1)[0] for leaf in children[sub]}
        if len(names) != 1:
            raise ValueError("%s : ses scenarios ont %d chemins dans le CSV" % (sub, len(names)))
        prefixes[sub] = names.pop()
    if len(set(prefixes.values())) != COUNTS[2]:
        raise ValueError("deux sous-categories de l'export melangent les memes chemins du CSV")
    numbers = {}
    for cat in (guid for guid in fields if level(guid) == 1):
        found = {prefixes[sub].split(".")[0] for sub in children[cat]}
        if len(found) != 1:
            raise ValueError("%s : ses sous-categories ont %d numeros dans le CSV" % (cat, len(found)))
        numbers[cat] = found.pop()
    if len(set(numbers.values())) != COUNTS[1]:
        raise ValueError("deux categories de l'export melangent les memes chemins du CSV")

    ids = {guid: 5000 + index for index, guid in enumerate(fields)}
    entities = [{"id": ids[guid], "guid": guid, "category": ids.get(rel[0], 0), "subcategory": ids.get(rel[1], 0),
                 "fields": {name: dict(values) for name, values in fields[guid].items()}}
                for guid, rel in relations.items()]
    expected, links, texts = collections.OrderedDict(), {}, {}
    for lang in LANGUAGES:
        def title(guid):
            return (fields[guid]["Title"].get(lang) or fields[guid]["Title"]["fr"]).strip()

        for guid in fields:
            chain = ancestors(guid)
            expected[(lang, guid)] = dict(
                found=True, lang=lang, dir="rtl" if lang in ("ar", "fa") else "ltr", key=guid,
                level=level(guid), name=title(guid), header=[title(above) for above in chain[1:-1]],
                path=[to(above, title(above)) for above in chain[:-1]],
                parent=to(chain[-2], title(chain[-2])) if len(chain) > 1 else None,
                pictures=list(reversed(chain)))
            links[(lang, guid, "children")] = {below: title(below) for below in children[guid]}
            links[(lang, guid, "siblings")] = ({below: title(below) for below in children[chain[-2]]
                                                if below != guid} if len(chain) > 1 else {})
            if level(guid) == 3:
                texts[(lang, guid)] = {field: by_guid[guid][column(field, lang)].strip() for field in COLUMNS}
    return entities, expected, links, texts


# --------------------------------------------------------------------------------------
# L'exécution
# --------------------------------------------------------------------------------------

def dotnet_path():
    override = os.environ.get("P24_218_DOTNET")
    if override is not None:
        return override if os.path.isfile(override) else None
    return shutil.which("dotnet")


def dotnet_env():
    env = dict(os.environ)
    env.update({"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
                "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_CLI_UI_LANGUAGE": "en"})
    return env


def build(work, sources, dotnet):
    """Compile les fichiers de l'application. Rend None, ou le motif de l'échec."""
    for name in ("Harness.csproj", "Program.cs"):
        shutil.copyfile(str(HARNESS / name), str(work / name))
    (work / "global.json").write_text(GLOBAL_JSON, encoding="utf-8")
    for name in COMPILED:
        with io.open(str(work / name.rsplit("/", 1)[1]), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(sources[name])
    proc = subprocess.run([dotnet, "build", str(work / "Harness.csproj"), "-c", "Debug", "-nologo", "-v", "q",
                           "-clp:NoSummary", "-nodeReuse:false", "-p:UseSharedCompilation=false"],
                          cwd=str(work), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=420, env=dotnet_env())
    if proc.returncode != 0:
        lines = [line for line in ((proc.stdout or "") + (proc.stderr or "")).splitlines() if line.strip()]
        return "compilation en echec : " + " | ".join(lines[-4:])
    return None


def play(work, dotnet, sets, requests):
    """Rend (modeles, erreur) pour une liste de demandes."""
    path = work / "requests.json"
    with io.open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"sets": sets, "requests": requests}, handle, ensure_ascii=False)
    proc = subprocess.run([dotnet, str(work / "bin" / "Debug" / "net9.0" / "Harness.dll"), str(path)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                          env=dotnet_env())
    if proc.returncode != 0:
        return None, "execution en echec (code %d) : %s" % (proc.returncode, (proc.stderr or proc.stdout or "")[:300])
    try:
        models = json.loads(proc.stdout)
    except ValueError:
        return None, "sortie illisible : %r" % proc.stdout[:200]
    if len(models) != len(requests):
        return None, "%d pages rendues pour %d demandes" % (len(models), len(requests))
    return models, None


def gaps(model, expected):
    """Les champs du modele qui different de l'attendu : [(champ, rendu, attendu)]."""
    return [(field, model.get(field), want) for field, want in expected.items() if model.get(field) != want]


def play_scenarios(work, dotnet):
    requests = [{"set": s, "culture": c, "key": k} for _n, s, c, k, _e in SCENARIOS]
    models, error = play(work, dotnet, SETS, requests)
    if error:
        return None, error
    found = {}
    for (name, _s, _c, _key, expected), model in zip(SCENARIOS, models):
        for field, got, want in gaps(model, expected):
            found["%s.%s" % (name, field)] = "%r (attendu %r)" % (got, want)
    return found, None


def play_corpus(work, dotnet):
    """(ecarts, pages jouees, textes compares). Les listes y sont comparees comme des ensembles nommes."""
    entities, expected, links, texts = corpus()
    order = list(expected)
    requests = [{"set": "export", "culture": CULTURES[lang], "key": guid} for lang, guid in order]
    models, error = play(work, dotnet, {"export": entities}, requests)
    if error:
        return {"corpus": error}, 0, 0
    found, compared = {}, 0
    for model, (lang, guid) in zip(models, order):
        for field, got, want in gaps(model, expected[(lang, guid)]):
            found["%s %s.%s" % (lang, guid[:8], field)] = "%r (attendu %r)" % (got, want)
        for name in ("children", "siblings"):
            got = {link[0]: link[1] for link in model[name]}
            if got != links[(lang, guid, name)] or len(model[name]) != len(got):
                found["%s %s.%s" % (lang, guid[:8], name)] = "%s (attendu %s)" % (
                    dict(sorted(got.items())), dict(sorted(links[(lang, guid, name)].items())))
        if (lang, guid) in texts:
            for field, got, want in gaps(model, texts[(lang, guid)]):
                found["%s %s.%s" % (lang, guid[:8], field)] = "%r (attendu %r)" % (got, want)
            compared += len(texts[(lang, guid)])
    return found, len(models), compared


# (nom, fichier, motif, remplacement, écarts dont un au moins doit paraître). Un motif se lit une fois.
RUN_MUTANTS = [
    ("langue-ignoree", PAGE, 'page.Lang = EntryPage.NormalizeLanguage(culture) ?? "fr";', 'page.Lang = "fr";',
     {"fiche-ar.lang", "fiche-en.name"}),
    ("direction-toujours-ltr", PAGE, 'page.Lang == "ar" || page.Lang == "fa" ? "rtl" : "ltr"', '"ltr"',
     {"fiche-ar.dir", "direction-fa.dir"}),
    ("cle-demandee-telle-quelle", PAGE, 'var wanted = (requestedKey ?? "").Trim().ToLowerInvariant();',
     'var wanted = requestedKey ?? "";', {"cle-majuscules.found", "cle-espaces.key"}),
    # Toute cle est mise en minuscules avant IsKey : les lettres hexadecimales s'y lisent en minuscules.
    ("lettres-hexadecimales-refusees", PAGE, "(c >= 'a' && c <= 'f')", "(c >= 'a' && c <= 'a')",
     {"fiche-fr.found", "cle-majuscules.found"}),
    ("tirets-de-la-cle-ignores", PAGE, "if (dash ? text[i] != '-' : !IsHex(text[i])) { return false; }",
     "if (dash ? false : !IsHex(text[i])) { return false; }", {"cle-mal-ecrite.found", "sous-categorie.children"}),
    ("version-comptee-comme-fiche", PAGE, "all.Where(e => e != null && e.OriginalEntry == null && IsKey(KeyOf(e)))",
     "all.Where(e => e != null && IsKey(KeyOf(e)))", {"version-nest-pas-une-fiche.found", "nom-elu-chez-l-enfant.children"}),
    ("langue-de-version-ignoree", PAGE, "return EntryPage.NormalizeLanguage(version.Read(EntryFields.Language)) == lang;",
     "return true;", {"version-elue.name", "version-autre-langue.siblings", "version-aucune-ici.elected"}),
    ("etat-de-version-ignore", PAGE, "if (!IsState(version, EntryFields.StateElected) || !IsHere(version)) { continue; }",
     "if (!IsHere(version)) { continue; }", {"version-elue.elected", "version-elue.name"}),
    ("premiere-version-elue-gagne", PAGE, "foreach (var version in versions.OrderBy(v => v.Number)) {",
     "foreach (var version in versions.OrderByDescending(v => v.Number)) {", {"version-elue.elected", "version-elue.name"}),
    ("origine-de-version-perdue", PAGE, "step = step.OriginalEntry;\n        }\n        return entry.Read(field).Trim();",
     "break;\n        }\n        return entry.Read(field).Trim();", {"version-elue.context", "version-elue.issue"}),
    ("etape-d-autre-langue-lue", PAGE, "if (IsHere(step)) {", "if (true) {",
     {"version-en-chaine.context", "version-en-chaine.issue"}),
    ("voisins-avec-soi-meme", PAGE, ".Where(e => e.Number != entry.Number)", "",
     {"fiche-fr.siblings", "categorie.siblings"}),
    ("ordre-ignore", PAGE, "return same.OrderBy(e => texts.Of(e, TitleField), compare)"
     ".ThenBy(e => KeyOf(e), StringComparer.Ordinal)\n        .ToList();", "return same.ToList();",
     {"sans-cle.children", "ordre-sans-casse-ni-point-de-code.children"}),
    ("ordre-par-point-de-code", PAGE, "StringComparer.Create(CultureInfo.GetCultureInfo(lang), true)",
     "StringComparer.Ordinal", {"ordre-sans-casse-ni-point-de-code.children"}),
    ("ordre-sensible-a-la-casse", PAGE, "StringComparer.Create(CultureInfo.GetCultureInfo(lang), true)",
     "StringComparer.Create(CultureInfo.GetCultureInfo(lang), false)", {"ordre-sans-casse-ni-point-de-code.children"}),
    # Entre le français et l'anglais, ICU range pareil des titres latins (mesure du 02/01/2027) : seul
    # le chinois, qui suit le pinyin, dit que la langue de la page est lue.
    ("ordre-toujours-en-francais", PAGE, "StringComparer.Create(CultureInfo.GetCultureInfo(lang), true)",
     'StringComparer.Create(CultureInfo.GetCultureInfo("fr"), true)', {"ordre-en-chinois.children"}),
    ("ordre-par-cle-seule", PAGE, "same.OrderBy(e => texts.Of(e, TitleField), compare)", 'same.OrderBy(e => "", compare)',
     {"sans-cle.children"}),
    ("nom-elu-ignore-dans-les-listes", PAGE, "same.OrderBy(e => texts.Of(e, TitleField), compare)",
     "same.OrderBy(e => e.Read(TitleField), compare)", {"version-elue.siblings", "nom-elu-chez-l-enfant.children"}),
    ("sans-cle-pas-la-racine", PAGE, "var entry = wanted.Length == 0 ? RootOf(entries)",
     "var entry = wanted.Length == 0 ? null", {"sans-cle.found", "cle-vide.found"}),
    ("cle-inconnue-montre-la-racine", PAGE, "if (entry == null) { return page; }",
     "if (entry == null) { entry = RootOf(entries); if (entry == null) { return page; } }",
     {"cle-inconnue.found", "cle-mal-ecrite.found"}),
    ("racine-la-plus-recente", PAGE, "return entries.Where(e => e.ParentEntry == null).OrderBy(e => e.Number).FirstOrDefault();",
     "return entries.Where(e => e.ParentEntry == null).OrderByDescending(e => e.Number).FirstOrDefault();",
     {"deux-racines.name", "deux-racines.id"}),
    ("ancienne-copie-preferee", PAGE, "same.OrderByDescending(e => e.Number).First()", "same.First()",
     {"deux-fois.id", "deux-fois.name"}),
    ("copies-toutes-gardees", PAGE, ".GroupBy(KeyOf).Select(same => same.OrderByDescending(e => e.Number).First())",
     ".OrderByDescending(e => e.Number)", {"deux-fois-racine.id", "deux-fois-racine.name"}),
    ("version-sans-champs", PAGE, ".All(entry.Has);", ".Any(entry.Has);", {"type-sans-champs.takesVersions"}),
    ("lien-sans-nom-rendu", PAGE, "if (!IsKey(key) || name.Length == 0) { return null; }",
     "if (!IsKey(key)) { return null; }", {"sous-categorie.children", "sans-cle.children"}),
    ("en-tete-sans-la-sous-rubrique", PAGE, "chain.Skip(1).Take(chain.Count - 2)", "chain.Skip(1).Take(1)",
     {"fiche-fr.header", "profondeur-quatre.header"}),
    ("en-tete-avec-la-racine", PAGE, "chain.Skip(1).Take(chain.Count - 2)", "chain.Take(chain.Count - 2)",
     {"fiche-fr.header", "sous-categorie.header"}),
    ("en-tete-avec-la-fiche", PAGE, "chain.Skip(1).Take(chain.Count - 2)", "chain.Skip(1).Take(chain.Count - 1)",
     {"fiche-fr.header", "sous-categorie.header"}),
    ("profondeur-decalee", PAGE, "page.Level = chain.Count - 1;", "page.Level = chain.Count;", {"fiche-fr.level"}),
    ("chemin-avec-la-fiche", PAGE, "chain.Take(chain.Count - 1)", "chain.Take(chain.Count)", {"fiche-fr.path"}),
    ("parent-tue", PAGE, "page.Parent = links.To(parent);", "page.Parent = null;", {"fiche-fr.parent"}),
    ("images-depuis-la-fiche", PAGE, "Enumerable.Reverse(chain).Select(KeyOf)", "chain.Select(KeyOf)",
     {"fiche-fr.pictures"}),
    ("champ-lu-sans-la-version", PAGE, "page.Drawer = texts.Of(entry, DrawerField);",
     "page.Drawer = entry.Read(DrawerField).Trim();", {"version-elue.drawer"}),
    ("cle-de-la-racine-toujours-vide", PAGE, 'return root == null ? "" : KeyOf(root);', 'return "";',
     {"fiche-fr.rootKey", "sans-cle.rootKey"}),
    ("libelles-permutes", LABELS, "Children = Pick(ChildrenTexts, lang),", "Children = Pick(SiblingsTexts, lang),",
     {"fiche-fr.labels"}),
]


def verdict(app, work, dotnet, checks=TEXT_CHECKS, mutants=True):
    sources = load(app)
    failures = ["ECHEC %s : %s" % item for item in run_text(sources, checks)]
    lines, kills, executed = [], [], 0
    if mutants:
        failures += ["ECHEC " + why for why in run_text_mutants(sources, checks, kills)]
    # Les images de la page ne sont pas commises : l'outil qui les fabrique depuis le dépôt est joué.
    try:
        names, todo, _missing = illustrations_plan(illustrations())
        trouble = refused_illustrations(illustrations())
    except (Exception, SystemExit) as x:
        trouble = "illustrations : l'outil ne se lit plus : %s : %s" % (type(x).__name__, x)
    if trouble:
        failures.append("ECHEC " + trouble)
    else:
        lines.append("illustrations : %d dos de carte, %d vignettes (%s), fabriques depuis le depot, jamais commises"
                     % (len(todo), len(names), ", ".join(names)))
    if dotnet is None:
        failures.append("ECHEC moteur : `dotnet` introuvable - la page n'est PAS prouvee "
                        "(poser P24_218_DOTNET ou installer le SDK .NET 9)")
    else:
        why = build(work, sources, dotnet)
        found, played, compared = {}, 0, 0
        if why is None:
            found, why = play_scenarios(work, dotnet)
        if why:
            failures.append("ECHEC " + why)
        else:
            failures += ["ECHEC page %s = %s" % item for item in sorted(found.items())]
            try:
                corpus_gaps, played, compared = play_corpus(work, dotnet)
            except (ValueError, KeyError, IndexError, TypeError, AttributeError) as x:
                corpus_gaps, played, compared = {"forme": "%s : %s" % (type(x).__name__, x)}, 0, 0
            failures += ["ECHEC corpus %s = %s" % item for item in sorted(corpus_gaps.items())[:12]]
            if len(corpus_gaps) > 12:
                failures.append("ECHEC corpus : %d ecarts en tout" % len(corpus_gaps))
            lines.append("pages executees : %d scenarios, %d attendus ; corpus : %d pages (%d entites x %d langues), "
                         "%d textes compares au CSV"
                         % (len(SCENARIOS), sum(len(s[4]) for s in SCENARIOS), played, sum(COUNTS.values()),
                            len(LANGUAGES), compared))
            for label, hit in kills:
                lines.append("mutant de texte %-28s : regle violee %s" % (label, hit))
            if mutants:
                for name, target, old, new, wanted in RUN_MUTANTS:
                    executed += 1
                    if sources[target].count(old) != 1:
                        failures.append("ECHEC mutant %s : motif trouve %d fois" % (name, sources[target].count(old)))
                        continue
                    broken = dict(sources)
                    broken[target] = sources[target].replace(old, new, 1)
                    why = build(work, broken, dotnet)
                    hit = {}
                    if why is None:
                        hit, why = play_scenarios(work, dotnet)
                    if why:
                        failures.append("ECHEC mutant %s : %s" % (name, why))
                    elif not set(hit) & wanted:
                        failures.append("ECHEC mutant %s : survit (attendu un ecart sur %s ; vu %s)"
                                        % (name, sorted(wanted), sorted(hit)[:6]))
                    else:
                        lines.append("mutant d'execution %-34s : tue par %s" % (name, ", ".join(sorted(set(hit) & wanted))))
    lines = failures + lines
    lines.append("%s : %d regles textuelles, %d mutants de texte, %d mutants d'execution"
                 % ("KO" if failures else "OK", len(checks), len(TEXT_MUTANTS) if mutants else 0, executed))
    return lines, (1 if failures else 0)


# --------------------------------------------------------------------------------------
# Le contrôle inverse
# --------------------------------------------------------------------------------------

# Ce que le contrat compte de lui-même : un nombre qui bouge se relit avant d'être repingué.
PINNED = {"regles textuelles": 13, "mutants de texte": 68, "mutants d'execution": 35, "scenarios": 47,
          "attendus": 204, "profondeurs du corpus": [(0, 1), (1, 7), (2, 21), (3, 167)], "langues": 8,
          "relations de l'export": [("aucune", 1373), ("categorie", 28), ("les deux", 167)]}


def measured():
    return collections.OrderedDict([("regles textuelles", len(TEXT_CHECKS)), ("mutants de texte", len(TEXT_MUTANTS)),
                                    ("mutants d'execution", len(RUN_MUTANTS)), ("scenarios", len(SCENARIOS)),
                                    ("attendus", sum(len(s[4]) for s in SCENARIOS)),
                                    ("profondeurs du corpus", sorted(COUNTS.items())), ("langues", len(LANGUAGES)),
                                    ("relations de l'export", export_shapes())])


def self_test(work, dotnet):
    played, failures = 0, []
    sources = load(APP)
    # 1. chaque regle aveuglee laisse survivre ses mutants, et eux seuls.
    for name, _check in TEXT_CHECKS:
        played += 1
        blinded = [(n, ((lambda _s: None) if n == name else check)) for n, check in TEXT_CHECKS]
        surviving = run_text_mutants(sources, blinded)
        expected = ["mutant %s#%d : regles violees [] (attendu [%s])" % (rule, index, rule)
                    for index, (rule, _f, _o, _n) in enumerate(TEXT_MUTANTS) if rule == name]
        if not expected or surviving != expected:
            failures.append("regle %s aveuglee : %s (attendu %s)" % (name, surviving, expected))
    # 2. sans regle aveuglee, chaque mutant viole sa regle et elle seule.
    played += 1
    broken = run_text_mutants(sources)
    if broken:
        failures.append("mutants de texte : %s" % broken)
    # 3. un attendu faux rougit : la comparaison lit bien la page.
    played += 1
    why = build(work, sources, dotnet) if dotnet else "dotnet introuvable"
    if why:
        failures.append("page saine : " + why)
    else:
        models, error = play(work, dotnet, SETS, [{"set": "arbre", "culture": "ar-SA", "key": MUFFIN}])
        if error or not gaps(models[0], {"name": "Le muffin"}):
            failures.append("un nom francais passe pour le rendu arabe (%s)" % error)
        # 4. la sortie suit l'entree.
        played += 1
        models, error = play(work, dotnet, {"sonde": [node(1, ROOT, Title="SONDE 7f3a")]},
                             [{"set": "sonde", "culture": "fr-FR", "key": None}])
        if error or models[0]["name"] != "SONDE 7f3a":
            failures.append("la page ne suit pas le scenario (%s)" % error)
        # 5. le corpus rougit quand un scenario change de sous-categorie.
        played += 1
        entities, expected, links, texts = corpus()
        moved = next(e for e in entities if expected[("fr", e["guid"])]["level"] == 3 and texts[("fr", e["guid"])]["context"])
        other = next(e["id"] for e in entities if e["subcategory"] == 0 and e["category"] and e["id"] != moved["subcategory"])
        moved["subcategory"] = other
        models, error = play(work, dotnet, {"export": entities},
                             [{"set": "export", "culture": "fr-FR", "key": moved["guid"]}])
        if error or not gaps(models[0], {"parent": expected[("fr", moved["guid"])]["parent"]}):
            failures.append("un scenario change de rubrique garde son parent (%s)" % error)
    # 6. sans moteur, le contrat echoue.
    played += 1
    if verdict(APP, work, None, mutants=False)[1] != 1:
        failures.append("moteur absent : le contrat ne sort pas en 1")
    # 7. le processus lui-meme sort en 1 sur une application cassee, et en 0 sur sa copie saine.
    for label, old, code in (("saine", "", 0), ("cassee", "        @blocks\n", 1)):
        played += 1
        copy = pathlib.Path(tempfile.mkdtemp(prefix="p24218-copie-", dir=str(work)))
        for name in FILES:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            text = sources[name].replace(old, "", 1) if name == VIEW and old else sources[name]
            with io.open(str(copy / name), "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(pathlib.Path(__file__).resolve()),
                               "--app", str(copy), "--no-mutants"], capture_output=True)
        if proc.returncode != code:
            failures.append("application %s : code %d (attendu %d)" % (label, proc.returncode, code))
    # 8. le contrat n'a pas maigri.
    played += 1
    if dict(measured()) != PINNED:
        failures.append("comptes du contrat : %s (epingles : %s)" % (dict(measured()), PINNED))
    # 9. l'outil des illustrations, joue par le contrat, nomme la catégorie qui n'a plus son dos de carte.
    played += 1
    tool = load_illustrations("p24_218_illustrations_sans_dos")
    kept = tool.BACKS
    copy = pathlib.Path(tempfile.mkdtemp(prefix="p24218-dos-", dir=str(work)))
    try:
        for file in kept.glob("img-*.png"):
            if file.stem[4:].casefold() != "pop culture":
                shutil.copyfile(file, copy / file.name)
        tool.BACKS = copy
        said = refused_illustrations(tool)
    finally:
        tool.BACKS = kept
    if said is None or "pop culture" not in said:
        failures.append("un dos de carte absent : l'outil dit %r (attendu son refus, et le nom de la categorie)" % said)
    # 10. une catégorie de moins à l'export, tous ses dos présents : il refuse encore (son plancher).
    played += 1
    tool = load_illustrations("p24_218_illustrations_sans_categorie")
    kept = tool.EXPORT
    copy = pathlib.Path(tempfile.mkdtemp(prefix="p24218-export-", dir=str(work))) / kept.name
    tree = ElementTree.parse(str(kept))
    gone = 0
    for parent in tree.getroot().iter():
        for entity in list(parent):
            if (entity.tag == "Entity" and (entity.findtext("Language") or "").strip().lower().startswith("fr")
                    and (entity.findtext("Title") or "").strip().casefold() == "pop culture"):
                parent.remove(entity)
                gone += 1
    tree.write(str(copy), encoding="utf-8")
    try:
        tool.EXPORT = copy
        said = refused_illustrations(tool)
    finally:
        tool.EXPORT = kept
    if gone != 1 or said is None or "pas " + str(tool.CATEGORIES) not in said:
        failures.append("une categorie de moins a l'export : %d retiree, l'outil dit %r (attendu 1, et son refus)"
                        % (gone, said))
    # 11. une relation écrite hors du français : l'export change de forme, le contrat le refuse avant toute page.
    played += 1
    kept = EXPORT
    copy = pathlib.Path(tempfile.mkdtemp(prefix="p24218-relations-", dir=str(work))) / kept.name
    tree = ElementTree.parse(str(kept))
    moved = 0
    for entity in tree.getroot().iter("Entity"):
        if moved == 0 and (entity.findtext("Language") or "").strip().lower().startswith("en"):
            ElementTree.SubElement(entity, "Category").text = entity.findtext("Guid")
            moved += 1
    tree.write(str(copy), encoding="utf-8")
    said = None
    if moved == 1:
        try:
            globals()["EXPORT"] = copy
            try:
                read_export()
            except ValueError as x:
                said = str(x)
        finally:
            globals()["EXPORT"] = kept
    if said is None or "relations de l'export" not in said or "remesurer" not in said:
        failures.append("une relation ecrite hors du francais : %d bloc change, le contrat dit %r "
                        "(attendu son refus, qui nomme la forme et l'epingle)" % (moved, said))
    for line in failures:
        print("SELF-TEST ECHEC " + line)
    print("self-test : %d controles joues, %d echecs" % (played, len(failures)))
    return 1 if failures else 0


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
        except AttributeError:
            pass
    argv = sys.argv[1:]
    app = pathlib.Path(argv[argv.index("--app") + 1]) if "--app" in argv else APP
    missing = [name for name in FILES if not (app / name).is_file()]
    if missing:
        print("fichier(s) absent(s) de %s : %s" % (app, ", ".join(missing)))
        return 1
    with tempfile.TemporaryDirectory(prefix="p24218-", ignore_cleanup_errors=True) as temporary:
        work = pathlib.Path(temporary)
        if "--self-test" in argv:
            return self_test(work, dotnet_path())
        lines, code = verdict(app, work, dotnet_path(), mutants="--no-mutants" not in argv)
        print("\n".join(lines))
        return code


if __name__ == "__main__":
    sys.exit(main())
