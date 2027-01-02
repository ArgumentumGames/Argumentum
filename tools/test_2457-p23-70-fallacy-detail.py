#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la page d'une fiche (#2812, grain A01-26 ; prototype #2457, P23-70).

    python -I tools/test_2457-p23-70-fallacy-detail.py                # verdict
    python -I tools/test_2457-p23-70-fallacy-detail.py --self-test    # controle inverse
    python -I tools/test_2457-p23-70-fallacy-detail.py --app DOSSIER [--no-mutants]

Std-lib + `dotnet` (SDK 9), hors ligne.

CE QUE CE CONTRAT EXECUTE. Les fichiers `AppCode/Encyclopedia/*.cs` de l'application 2sxc,
copies tels quels et compiles par `dotnet` (outillage : `tools/2457-p23-70-harness/`, niveau de
langage C# 7.3). On donne a `EntryPage.Build` :
  - des fiches FICTIVES, avec des versions, et on compare la page a des attendus ecrits a la main ;
  - LE CORPUS ENTIER (les deux CSV vivants, 1 408 sophismes et 223 vertus) : la famille, la
    profondeur, l'en-tete, le parent et les enfants de chaque fiche sont compares au CSV.

  - DES ENVOIS de la correction dans la carte (#2865, A01-33) : ce que `ProposalDraft.From` ecrit
    ou refuse, et qui a le droit d'ecrire.

CE QU'IL LIT SEULEMENT. Le point d'entree `api/ProposalController.cs` et le script de saisie (les
droits, le jeton, aucune ecriture sur la fiche, aucun texte rendu en HTML). La vue Razor `_FallacyDetail_Root.cshtml`, les deux classes de
`AppCode/Data` et la feuille de style : des regles textuelles les epinglent (un bloc absent n'ecrit
rien, une cle inconnue rend 404, aucun HTML non encode, aucune ressource d'un autre site, les
couleurs des deux gabarits imprimes).

CE QU'IL NE PROUVE PAS. La compilation par le site (Razor, .NET Framework, classes generees par
2sxc), le rendu dans un navigateur et l'effet reel du statut 404 : la fiche
`docs/dnn/2812-a01-26-page-sophisme-2026-12-31.md` dit ce qui a ete mesure dans l'application
d'essai.

UN MUTANT QUI SURVIT EST UN ECHEC (code 1). `dotnet` absent est un echec, jamais un saut.
"""
import csv
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
APP = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
HARNESS = HERE / "2457-p23-70-harness"
CARDS = REPO / "Cards" / "Fallacies"

VIEW = "_FallacyDetail_Root.cshtml"
EXPLORER = "_FallacyExplorer_Root.cshtml"
STYLE = "src/styles/entry.css"
PAGE = "AppCode/Encyclopedia/EntryPage.cs"
LABELS = "AppCode/Encyclopedia/EntryLabels.cs"
FIELDS = "AppCode/Encyclopedia/IEntry.cs"
PROPOSAL = "AppCode/Encyclopedia/Proposal.cs"
API = "api/ProposalController.cs"
SCRIPT = "src/js/entry-propose.js"
FALLACY = "AppCode/Data/Fallacy.cs"
VIRTUE = "AppCode/Data/Virtue.cs"
FILES = (VIEW, EXPLORER, STYLE, PAGE, LABELS, FIELDS, PROPOSAL, API, SCRIPT, FALLACY, VIRTUE)

LANGUAGES = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR",
            "es": "es-ES", "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
GLOBAL_JSON = '{\n  "sdk": {\n    "version": "9.0.100",\n    "rollForward": "latestFeature"\n  }\n}\n'


# --------------------------------------------------------------------------------------
# Lecture
# --------------------------------------------------------------------------------------

def load(app):
    """Les fichiers de FILES, et les deux gabarits imprimes : {nom: texte}."""
    sources = {name: io.open(str(app / name), encoding="utf-8-sig").read() for name in FILES}
    for key, name in (("printed-fallacy", "Argumentum_Fallacies_Face_2_fr.json"),
                      ("printed-virtue", "Argumentum_Virtues_Face_fr.json")):
        sources[key] = json.loads(io.open(str(CARDS / name), encoding="utf-8-sig").read())["css"]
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
    """Les entrees `{ "xx", "..." }` du dictionnaire `name`, ou None."""
    found = re.search(re.escape(name) + r"\s*=\s*new Dictionary<string, string>\s*\{(.*?)\};", text, flags=re.S)
    if not found:
        return None
    return re.findall(r'\{\s*"([a-z]{2})"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}', found.group(1))


# --------------------------------------------------------------------------------------
# Regles textuelles. Chacune rend None (tenue) ou le motif de l'echec.
# --------------------------------------------------------------------------------------

def check_source(s):
    view = flat(view_of(s))
    if not view.startswith("@inherits Custom.Hybrid.RazorTyped "):
        return "la vue n'est pas en Razor type"
    for needle in ("App.Data.GetAll<Virtue>().Cast<IEntry>()", "App.Data.GetAll<Fallacy>().Cast<IEntry>()",
                   'MyView.Identifier == "virtue" ? "virtue" : "fallacy"',
                   'EntryPage.Build(kind, MyContext.Culture.CurrentCode, MyPage.Parameters.Get("pk"), all, urlOf)',
                   'key == EntryPage.RootKey ? Link.To() : Link.To(parameters: "pk=" + key)'):
        if needle not in view:
            return "la vue n'ecrit plus : " + needle
    return None


def check_adaptors(s):
    fallacy, virtue = csharp(s[FALLACY]), csharp(s[VIRTUE])
    if fallacy.replace("Fallacy", "Virtue") != virtue:
        return "les classes Fallacy et Virtue ne disent plus la meme chose"
    for needle in ("public partial class Fallacy : IEntry",
                   "int IEntry.Number { get { return Id; } }",
                   '_item.String("Pk", required: false)', '_item.Int("Order", required: false)',
                   "IEntry IEntry.ParentEntry { get { return Parent; } }",
                   "IEntry IEntry.OriginalEntry { get { return Original; } }",
                   '_item.String(field, required: false) ?? ""',
                   "bool IEntry.Has(string field) { return _item.ContainsKey(field); }"):
        if needle not in fallacy:
            return "la classe Fallacy n'ecrit plus : " + needle
    return None


def check_blocks(s):
    view = flat(view_of(s))
    # Mesure sur le site : un bloc dont l'application est introuvable fait lever 2sxc, et la fiche
    # entiere devient une page d'erreur. Le rendu des blocs est donc sous un catch.
    guarded = ('if (item != null) { '
               'try { blocks = new HtmlString(Kit.Render.All(item, field: "InnerContent").ToString()); } '
               'catch (Exception x) { blocksError = x.Message; } }')
    if view.count(guarded) != 1 or view.count("Kit.Render") != 1:
        return "un bloc casse peut de nouveau remplacer toute la fiche"
    expected = ('@if (item.IsNotEmpty("InnerContent") || MyUser.IsContentAdmin) { '
                '<section class="argu-entry-blocks"> @blocks '
                '@if (blocksError != null && MyUser.IsContentAdmin) { '
                '<p class="argu-entry-blocks-error">2sxc : @blocksError</p> } </section> }')
    if view.count(expected) != 1:
        return "les blocs de la fiche ne sont pas rendus une fois, sous leur condition"
    return None


def check_not_found(s):
    view = flat(view_of(s))
    if "} else { Kit.Page.SetHttpStatus(404, detail.Labels.NotFound); }" not in view:
        return "une cle inconnue n'est pas servie en 404"
    if view.count("SetHttpStatus") != 1:
        return "le statut est ecrit ailleurs que pour une cle inconnue"
    if "@if (!detail.Found) {" not in view:
        return "le balisage ne separe pas la fiche introuvable"
    return None


def check_head(s):
    view = flat(view_of(s))
    # Mesure sur le site : sans repere, 2sxc colle le titre devant celui de la page ; et son
    # SetDescription encode les accents deux fois, d'ou l'ecriture directe de la balise.
    if "Kit.Page.SetDescription" in view:
        return "la description passe de nouveau par 2sxc, qui l'encode deux fois"
    for needle in ('Kit.Page.SetTitle(detail.Name + " – Argumentum", '
                   'DotNetNuke.Entities.Portals.PortalSettings.Current.ActiveTab.Title);',
                   'host.FindControl("MetaDescription") as System.Web.UI.HtmlControls.HtmlMeta;',
                   "if (meta != null) { meta.Content = detail.Description; meta.Visible = true; }",
                   'Kit.Page.AddOpenGraph("og:title", detail.Name);',
                   'Kit.Page.AddOpenGraph("og:description", detail.Description);',
                   'if (picture != null) { Kit.Page.AddOpenGraph("og:image", Link.Image(picture, type: "full")); }'):
        if needle not in view:
            return "l'en-tete de la page n'ecrit plus : " + needle
    return None


ALLOWED_TARGETS = ("@App.Folder.Url/src/styles/entry.css", "@step.Url", "@link.Url", "@link.Url",
                   "@detail.MindMapUrl", "@detail.Link", "@picture", "@script")


def check_markup(s):
    view = view_of(s)
    # Un seul HtmlString : le rendu des blocs, que 2sxc a deja ecrit en HTML.
    if "Html.Raw" in view or view.count("new HtmlString(") != 1 or re.search(r"^\s*@:", view, flags=re.M):
        return "la page rend du texte non encode"
    targets = re.findall(r"""\b(?:href|src)\s*=\s*["']([^"']*)["']""", view)
    if sorted(targets) != sorted(ALLOWED_TARGETS):
        return "les cibles de liens et d'images ont change : %s" % sorted(targets)
    for guard, target in (("@if (detail.Link != null) {", '<a href="@detail.Link" target="_blank" rel="noopener">'),
                          ("@if (detail.MindMapUrl != null) {", '<a href="@detail.MindMapUrl">'),
                          ("@if (picture != null) {",
                           '<div class="argu-card-picture@(borrowed ? " argu-card-picture-borrowed" : "")" '
                           'data-picture="@pictureKey"><img src="@picture" alt="" /></div>')):
        if (guard + " " + target) not in flat(view):
            return "une cible n'est plus derriere sa garde : " + target
    # Une fiche sans illustration montre celle de son groupe le plus proche, et le dit.
    for needle in ("var pictureKey = detail.PictureKeys.FirstOrDefault(key => pictureOf(key) != null);",
                   "var picture = pictureKey == null ? null : pictureOf(pictureKey);",
                   'var borrowed = picture != null && kind == "fallacy" && pictureKey != detail.Key;',
                   'return file.Exists ? url + "?v=" + file.LastWriteTimeUtc.ToString("yyyyMMddHHmm") : null;'):
        if needle not in flat(view):
            return "l'image de la fiche n'est plus choisie par : " + needle
    containers = re.findall(r'<div class="argu-entry[ "][^>]*>', view)
    if len(containers) != 2 or any('lang="@detail.Lang" dir="@detail.Dir"' not in flat(c) for c in containers):
        return "un des deux conteneurs ne porte pas la langue et la direction de la page"
    if "@if (detail.Proposals.Count > 0 && mayPropose) {" not in view:
        return "les versions proposees ne sont plus reservees a ceux qui peuvent en ecrire"
    # Un texte vide n'est ecrit que pour qui peut le remplir ; un texte present n'est cache a personne.
    for name, css_class in (("Description", "description"), ("Example", "example")):
        needle = ('@if (detail.%s.Length > 0 || mayPropose) { <p class="argu-card-%s" data-field="%s" '
                  'hidden="@(detail.%s.Length == 0)">@detail.%s</p> }' % (name, css_class, name, name, name))
        if flat(view).count(needle) != 1:
            return "la carte n'ecrit plus le texte ainsi : " + needle
    return None


MAY_WRITE = "ProposalDraft.MayWrite(MyUser.IsContentAdmin, MyUser.Roles.Select(role => role.Name))"


def check_proposal(s):
    """La correction dans la carte : le meme droit dans la page et dans l'API, et rien d'ecrit sur la fiche."""
    view, api, script = flat(view_of(s)), flat(csharp(s[API])), flat(csharp(s[SCRIPT]))
    for needle in ("var mayPropose = detail.TakesVersions && " + MAY_WRITE + ";",
                   'if (mayPropose) { Kit.Page.Activate("2sxc.JsCore");',
                   '@if (mayPropose) { <div class="argu-propose" data-module="@MyContext.Module.Id"',
                   '<p class="argu-propose-note" role="status"></p> </div> <script src="@script" defer></script> }'):
        if view.count(needle) != 1:
            return "la page n'ecrit plus : " + needle
    for name in ("Name", "Description", "Example"):
        if view.count('data-field="%s"' % name) != 1:
            return "le champ %s n'est plus designe une fois dans la carte" % name
    gate = "if (!" + MAY_WRITE + ") { throw new HttpResponseException(HttpStatusCode.Forbidden); }"
    for needle in ("[DnnAuthorize] public class ProposalController : Custom.Hybrid.ApiTyped",
                   "[HttpPost] [ValidateAntiForgeryToken] public object Send([FromBody] ProposalInput input) { " + gate,
                   "EntryPage.NormalizeLanguage(MyContext.Culture.CurrentCode) != input.Lang",
                   "if (draft.Refusal != null) { return new { refusal = draft.Refusal }; }",
                   "App.Data.Create(draft.ContentType, draft.Values)"):
        if api.count(needle) != 1:
            return "l'API n'ecrit plus : " + needle
    if "AllowAnonymous" in api or re.search(r"App\.Data\.(?:Update|Delete)|\.Publish", api) or api.count("public object ") != 1:
        return "l'API a une autre porte, ou touche a une entite existante"
    if re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|https?://", script):
        return "le script rend du HTML ou nomme un autre site"
    return None


def check_labels(s):
    names = ("ParentTexts", "SiblingsTexts", "ChildrenTexts", "MindMapTexts", "FindOutMoreTexts",
             "ProposalsTexts", "FallacyNotFoundTexts", "VirtueNotFoundTexts", "ProposeTexts", "ReasonTexts",
             "SendTexts", "CancelTexts", "UnchangedTexts", "ReasonMissingTexts", "EmptyTexts", "TooLongTexts",
             "AlreadyTexts", "FailedTexts")
    for name in names:
        entries = dictionary(s[LABELS], name)
        if entries is None or sorted(key for key, _ in entries) != sorted(LANGUAGES):
            return "%s ne couvre pas les 8 langues, une fois chacune" % name
        values = dict(entries)
        if any(not value.strip() for value in values.values()):
            return "%s porte un libelle vide" % name
        for lang in LANGUAGES[1:]:
            if values[lang] == values["fr"]:
                return "%s : le libelle %s est le texte francais" % (name, lang)
    explorer = dictionary(razor(s[EXPLORER]), "findOutMore")
    if explorer is None or dictionary(s[LABELS], "FindOutMoreTexts") != explorer:
        return "le lien « en savoir plus » differe de celui de l'explorateur"
    return None


# La famille n (son rang sous la racine) et la classe de couleur de chaque gabarit imprime.
PRINTED_FALLACY = ("insuffisance", "influence", "erreurMathématique", "erreurDeRaisonnement",
                   "abusDeLangage", "tricherie", "obstruction")
PRINTED_VIRTUE = ("argumentPertinent", "présentationIntègre", "sensQuantitatif", "inférenceMaîtrisée",
                  "justesseLexicale", "honnêtetéIntellectuelle", "échangeEnrichissant")


def printed_colours(text, name):
    """(fond, titre, texte) de la classe `card.<name>` d'un gabarit imprime."""
    found = re.search(r"card\." + re.escape(name) + r"\s*(?:,[^{]*)?\{([^}]*)\}", css(text))
    if not found:
        return None
    values = dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", found.group(1)))
    return tuple(values.get(key, "").lower() for key in ("color-background", "color-background-title", "color-text-1"))


def check_colours(s):
    style = css(s[STYLE])
    for index in range(7):
        found = re.search(r"\.argu-family-%d\s*\{([^}]*)\}" % (index + 1), style)
        if not found:
            return "la famille %d n'a pas de couleur" % (index + 1)
        values = dict(re.findall(r"--argu-([a-z]+):\s*(#[0-9a-fA-F]{6})", found.group(1)))
        mine = tuple(values.get(key, "").lower() for key in ("color", "title", "text"))
        for printed, name in ((s["printed-fallacy"], PRINTED_FALLACY[index]),
                              (s["printed-virtue"], PRINTED_VIRTUE[index])):
            if mine != printed_colours(printed, name):
                return "la famille %d n'a pas les couleurs imprimees de %s : %s contre %s" % (
                    index + 1, name, mine, printed_colours(printed, name))
    return None


def check_local(s):
    """Aucune ressource d'un autre site : ni police, ni image, ni script."""
    style = css(s[STYLE])
    if re.search(r"url\(|@import|@font-face", style):
        return "la feuille de style charge une ressource"
    if re.search(r"https?://", view_of(s)) or view_of(s).count("<script") != 1:
        return "la vue nomme un autre site, ou porte un autre script que celui de la saisie"
    if 'var url = App.Folder.Url + "/src/js/entry-propose.js";' not in view_of(s):
        return "le script de la saisie ne vient plus de l'application"
    return None


TEXT_CHECKS = [("source", check_source), ("adaptateurs", check_adaptors), ("blocs", check_blocks),
               ("introuvable", check_not_found), ("en-tete", check_head), ("balisage", check_markup),
               ("libelles", check_labels), ("couleurs", check_colours), ("local", check_local),
               ("saisie", check_proposal)]

# (regle, fichier, motif, remplacement) : chaque mutant ne doit violer que sa regle.
TEXT_MUTANTS = [
    ("source", VIEW, "@inherits Custom.Hybrid.RazorTyped", "@inherits Custom.Hybrid.Razor14"),
    # « details » est l'adresse de la vue des regles, dans la meme application (#2812, A01-27).
    ("source", VIEW, 'MyPage.Parameters.Get("pk")', 'MyPage.Parameters.Get("details")'),
    ("source", VIEW, "App.Data.GetAll<Virtue>()", "App.Data.GetAll<Fallacy>()"),
    ("adaptateurs", VIRTUE, "return Original;", "return Parent;"),
    ("adaptateurs", FALLACY, 'String("Pk", required: false)', 'String("Pk")'),
    ("blocs", VIEW, "        @blocks\n", ""),
    ("blocs", VIEW, "catch (Exception x) { blocksError = x.Message; }", "finally { }"),
    ("blocs", VIEW, "blocksError != null && MyUser.IsContentAdmin", "blocksError != null"),
    ("blocs", VIEW, 'item.IsNotEmpty("InnerContent") || MyUser.IsContentAdmin', "true"),
    ("introuvable", VIEW, "SetHttpStatus(404", "SetHttpStatus(200"),
    ("en-tete", VIEW, "meta.Content = detail.Description;", "Kit.Page.SetDescription(detail.Description);"),
    ("en-tete", VIEW, ", DotNetNuke.Entities.Portals.PortalSettings.Current.ActiveTab.Title);", ");"),
    ("en-tete", VIEW, "if (picture != null) { Kit.Page", "{ Kit.Page"),
    ("balisage", VIEW, "@detail.Description</p>", "@Html.Raw(detail.Description)</p>"),
    ("balisage", VIEW, "@if (detail.Link != null) {", "@if (true) {"),
    ("balisage", VIEW, "detail.Proposals.Count > 0 && mayPropose", "detail.Proposals.Count > 0"),
    # Releve par web2 sur #2868 : la description cachee a tous, ou un paragraphe vide servi a tous.
    ("balisage", VIEW, 'hidden="@(detail.Description.Length == 0)"', 'hidden="true"'),
    ("balisage", VIEW, 'hidden="@(detail.Example.Length == 0)"', 'hidden="true"'),
    ("balisage", VIEW, "detail.Description.Length > 0 || mayPropose", "detail.Description.Length > 0 || true"),
    ("balisage", VIEW, "detail.Example.Length > 0 || mayPropose", "detail.Example.Length > 0 || true"),
    ("balisage", VIEW, '<li><a href="@step.Url">', '<li><a href="@step.Name">'),
    ("balisage", VIEW, "detail.PictureKeys.FirstOrDefault(key =>", "detail.PictureKeys.LastOrDefault(key =>"),
    ("balisage", VIEW, "pictureKey != detail.Key;", "false;"),
    ("libelles", LABELS, '{ "zh", "同组" }', '{ "zh", "Dans le même groupe" }'),
    ("libelles", LABELS, '{ "es", "saber más" }', '{ "es", "saber mas" }'),
    ("couleurs", STYLE, "--argu-color: #8dc801", "--argu-color: #8dc802"),
    ("couleurs", STYLE, ".argu-family-7 ", ".argu-family-8 "),
    ("local", STYLE, "margin-inline: auto;", "margin-inline: auto; background: url(https://exemple.org/f.png);"),
    ("local", VIEW, '<section class="argu-entry-community"', '<script></script><section class="argu-entry-community"'),
    ("local", VIEW, 'App.Folder.Url + "/src/js/', '"/ailleurs/" + "/src/js/'),
    ("saisie", VIEW, "var mayPropose = detail.TakesVersions\n    && ", "var mayPropose = "),
    ("saisie", VIEW, "@if (mayPropose) {", "@if (true) {"),
    ("saisie", API, "[DnnAuthorize]", "[AllowAnonymous]"),
    ("saisie", API, "  [ValidateAntiForgeryToken]\n", ""),
    ("saisie", API, "throw new HttpResponseException(HttpStatusCode.Forbidden);", ""),
    ("saisie", API, "!= input.Lang", "== null"),
    ("saisie", API, "App.Data.Create(draft.ContentType, draft.Values)", "App.Data.Update(1, draft.Values)"),
    ("saisie", SCRIPT, "field.textContent = shown", "field.innerHTML = shown"),
]


def run_text(sources, checks=TEXT_CHECKS):
    return [(name, why) for name, why in ((name, check(sources)) for name, check in checks) if why]


def run_text_mutants(sources, checks=TEXT_CHECKS):
    failures = []
    for index, (rule, name, old, new) in enumerate(TEXT_MUTANTS):
        label = "%s#%d" % (rule, index)
        stripped = view_of(sources) if name == VIEW else {STYLE: css}.get(name, csharp)(sources[name])
        if old not in stripped:
            failures.append("mutant %s : motif introuvable dans %s" % (label, name))
            continue
        broken = dict(sources)
        broken[name] = stripped.replace(old, new, 1)
        hit = [found for found, _why in run_text(broken, checks)]
        if hit != [rule]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (label, hit, rule))
    return failures


# --------------------------------------------------------------------------------------
# Les fiches fictives et leurs attendus, ecrits a la main.
# --------------------------------------------------------------------------------------

def node(id_, pk, rank=0, parent=0, original=0, **fields):
    return {"id": id_, "pk": pk, "rank": rank, "parent": parent, "original": original,
            "fields": {name: (value if isinstance(value, dict) else {"fr": value})
                       for name, value in fields.items()}}


TREE = [
    node(1, "0", 0, 0, Name={"fr": "Racine", "en": "Root", "ar": "الجذر"}, Description="Les sept familles."),
    # Les familles sont ecrites dans le desordre : le rang compte, pas la position ni la cle.
    node(30, "7", 3, 1, Name={"fr": "Famille trois", "en": "Family three"}),
    node(10, "40", 1, 1, Name={"fr": "Famille une", "en": "Family one", "ar": "العائلة الأولى"}),
    node(20, "9", 2, 1, Name={"fr": "Famille deux", "en": "Family two"}),
    node(11, "41", 4, 10, Name={"fr": "Sous-famille", "en": "Subfamily", "ar": "الفرع"}),
    node(12, "42", 5, 11, Name={"fr": "Groupe", "en": "Group", "ar": "المجموعة"}),
    node(15, "100", 6, 12, Name={"fr": "Faux dilemme", "en": "False dilemma", "ar": "معضلة زائفة"},
         Description={"fr": "Description <script>alert(1)</script>", "en": "Description EN"},
         Example={"fr": "Exemple FR", "en": "Example EN"}, Link="https://exemple.org/dilemme"),
    node(16, "102", 9, 12, Name={"fr": "Voisin deux", "en": "Neighbour two"}, Link="javascript:alert(1)"),
    node(17, "101", 8, 12, Name={"fr": "Voisin un", "en": "Neighbour one"}, Link="HTTPS://EXEMPLE.ORG/X"),
    node(18, "103", 7, 15, Name={"fr": "Enfant", "en": "Child"}),
    # Sans cle ou sans nom : jamais un lien, jamais une page.
    node(19, "", 7, 15, Name="Enfant sans cle"),
    node(21, "104", 7, 15, Name=""),
]


def version(id_, original, langue, state, **fields):
    return node(id_, "", original=original, Langue=langue, State=state, **fields)


VERSIONS = TREE + [
    # La premiere elue, puis une version qui part d'elle, elue aussi : la seconde l'emporte et
    # garde l'exemple de la premiere.
    version(201, 15, "fr", "elected", Description="Premiere elue", Example="Exemple elu"),
    version(202, 201, "fr-FR", "elected", Name="Dilemme elu"),
    # Les autres ne changent pas la page francaise : proposee, refusee, sans langue, anglaise.
    version(203, 15, "fr", "proposed", Description="Texte propose", Reason="Plus clair"),
    version(204, 15, "fr", "refused", Name="Refusee"),
    version(205, 15, "", "elected", Name="Sans langue"),
    version(206, 15, "en", "elected", Name="Elected dilemma"),
    # Une version a qui l'on a rempli une cle et un parent par erreur n'est ni une page ni un enfant.
    node(207, "300", 1, 15, 15, Name="Fausse fiche", Langue="fr", State="proposed"),
    # Une version elue sur un voisin change aussi son nom dans la liste.
    version(208, 17, "fr", "elected", Name="Voisin elu"),
    # Une version francaise partie d'une version anglaise ne prend rien de l'anglaise.
    version(209, 206, "fr", "proposed", Example="Depuis l'anglais"),
]

# Une saisie fautive : deux fiches qui se designent l'une l'autre, et deux versions en cercle.
LOOP = [
    node(1, "1", 1, 2, Name="Une"),
    node(2, "2", 2, 1, Name="Deux"),
    version(3, 4, "fr", "elected", Name="Cercle"),
    version(4, 3, "fr", "elected", Name="Cercle"),
]

# Le meme corpus importe deux fois sous des identifiants differents : la derniere copie gagne.
TWICE = [node(1, "0", 0, 0, Name="Ancienne racine"), node(2, "5", 1, 1, Name="Ancienne"),
         node(11, "0", 0, 0, Name="Racine"), node(12, "5", 1, 11, Name="Nouvelle")]

# L'application du site pendant l'import (A01-19) : la racine garde son identifiant, donc les
# anciennes fiches, sans cle, sont encore ses enfants a cote des nouvelles ; et des fiches
# importees deux fois portent la meme cle.
TRANSITION = [node(1, "0", 0, 0, Name="Racine")]
TRANSITION += [node(100 + i, "", 0, 1, Name="Ancienne %d" % i) for i in range(1, 8)]
TRANSITION += [node(200 + i, str(i), 0, 1, Name="Premiere copie %d" % i) for i in range(1, 8)]
TRANSITION += [node(300 + i, str(i), i, 1, Name="Famille %d" % i) for i in range(1, 8)]
TRANSITION += [node(400, "50", 1, 303, Name="Fiche")]

# Une version anglaise elue, puis une version francaise elue qui part d'elle : la page francaise
# saute l'etape anglaise et lit le reste du texte sur la fiche (contre-revue de po-2024, 31/12).
CROSS = [node(15, "100", 6, 0, Name={"fr": "Faux dilemme", "en": "False dilemma"},
              Description="Description FR", Example="Exemple FR"),
         version(201, 15, "en", "elected", Description="Elected description", Example="Elected example"),
         version(202, 201, "fr", "elected", Name="Dilemme lu")]

SETS = {"transition": TRANSITION, "arbre": TREE, "versions": VERSIONS, "cercle": LOOP, "deux-fois": TWICE,
        "langue-en-chaine": CROSS}


def to(key, name):
    return [key, name, "url:" + key]


SCENARIOS = [
    ("fiche-fr", "arbre", "fallacy", "fr-FR", "100", dict(
        found=True, id=15, key="100", lang="fr", dir="ltr", elected=0, name="Faux dilemme",
        description="Description <script>alert(1)</script>", example="Exemple FR",
        link="https://exemple.org/dilemme", family=1, level=4, printedLevel=4,
        header=["Famille une", "Sous-famille", "Groupe"],
        path=[to("0", "Racine"), to("40", "Famille une"), to("41", "Sous-famille"), to("42", "Groupe")],
        parent=to("42", "Groupe"), siblings=[to("101", "Voisin un"), to("102", "Voisin deux")],
        children=[to("103", "Enfant")], mindMapUrl="/fallacies_fr.html#pk=100",
        pictures=["100", "42", "41", "40", "0"], proposals=[])),
    ("fiche-en", "arbre", "fallacy", "en-US", "100", dict(
        found=True, lang="en", dir="ltr", name="False dilemma", description="Description EN",
        header=["Family one", "Subfamily", "Group"], siblings=[to("101", "Neighbour one"), to("102", "Neighbour two")],
        mindMapUrl="/fallacies_en.html#pk=100")),
    ("fiche-ar", "arbre", "fallacy", "ar-SA", "100", dict(
        found=True, lang="ar", dir="rtl", name="معضلة زائفة", parent=to("42", "المجموعة"),
        header=["العائلة الأولى", "الفرع", "المجموعة"], mindMapUrl="/fallacies_ar.html#pk=100")),
    ("direction-fa", "arbre", "fallacy", "fa-IR", "100", dict(lang="fa", dir="rtl")),
    ("sans-cle", "arbre", "fallacy", "fr-FR", None, dict(
        found=True, key="0", name="Racine", family=0, level=0, printedLevel=0, header=[], path=[], parent=None,
        siblings=[], children=[to("40", "Famille une"), to("9", "Famille deux"), to("7", "Famille trois")])),
    ("cle-vide", "arbre", "fallacy", "en-US", "  ", dict(found=True, key="0", name="Root")),
    ("famille", "arbre", "fallacy", "fr-FR", "7", dict(
        found=True, family=3, level=1, printedLevel=1, header=[], parent=to("0", "Racine"),
        siblings=[to("40", "Famille une"), to("9", "Famille deux")], children=[])),
    ("sous-famille", "arbre", "fallacy", "fr-FR", "41", dict(
        family=1, level=2, printedLevel=2, header=["Famille une", "Sous-famille"])),
    ("profondeur-cinq", "arbre", "fallacy", "fr-FR", "103", dict(level=5, printedLevel=4, family=1, children=[])),
    ("vertu", "arbre", "virtue", "fr-FR", "100", dict(
        found=True, name="Faux dilemme", mindMapUrl=None, siblings=[to("101", "Voisin un"), to("102", "Voisin deux")])),
    ("lien-refuse", "arbre", "fallacy", "fr-FR", "102", dict(found=True, link=None)),
    ("lien-majuscule", "arbre", "fallacy", "fr-FR", "101", dict(found=True, link="HTTPS://EXEMPLE.ORG/X")),
    ("lien-absent", "arbre", "fallacy", "fr-FR", "42", dict(found=True, link=None)),
    ("cle-inconnue", "arbre", "fallacy", "fr-FR", "999", dict(found=False, id=0, key="999", name=None, children=[])),
    ("cle-chemin", "arbre", "fallacy", "fr-FR", "../../web.config", dict(found=False, id=0)),
    ("cle-zeros", "arbre", "fallacy", "fr-FR", "0100", dict(found=False)),
    ("cle-signe", "arbre", "fallacy", "fr-FR", "+100", dict(found=False)),
    ("cle-espaces", "arbre", "fallacy", "fr-FR", " 100 ", dict(found=True, key="100")),
    ("cle-longue", "arbre", "fallacy", "fr-FR", "100000000000000000000", dict(found=False)),
    ("culture-inconnue", "arbre", "fallacy", "xx-YY", "100", dict(found=True, lang="fr", dir="ltr")),
    ("culture-absente", "arbre", "fallacy", None, "100", dict(found=True, lang="fr")),
    ("version-elue", "versions", "fallacy", "fr-FR", "100", dict(
        found=True, id=15, elected=202, name="Dilemme elu", description="Premiere elue", example="Exemple elu",
        link="https://exemple.org/dilemme", siblings=[to("101", "Voisin elu"), to("102", "Voisin deux")],
        children=[to("103", "Enfant")],
        proposals=[[203, "", "Texte propose", "", "Plus clair"], [207, "Fausse fiche", "", "", ""],
                   [209, "", "", "Depuis l'anglais", ""]])),
    ("version-autre-langue", "versions", "fallacy", "en-US", "100", dict(
        found=True, elected=206, name="Elected dilemma", description="Description EN", example="Example EN",
        siblings=[to("101", "Neighbour one"), to("102", "Neighbour two")], proposals=[])),
    ("version-aucune-ici", "versions", "fallacy", "ar-SA", "100", dict(
        elected=0, name="معضلة زائفة", proposals=[])),
    ("version-en-chaine", "langue-en-chaine", "fallacy", "fr-FR", "100", dict(
        found=True, elected=202, name="Dilemme lu", description="Description FR", example="Exemple FR")),
    ("version-nest-pas-une-fiche", "versions", "fallacy", "fr-FR", "300", dict(found=False, id=0)),
    ("nom-elu-chez-l-enfant", "versions", "fallacy", "fr-FR", "103", dict(parent=to("100", "Dilemme elu"))),
    ("cercle", "cercle", "fallacy", "fr-FR", "1", dict(found=True, name="Une", elected=0, level=1)),
    ("deux-fois", "deux-fois", "fallacy", "fr-FR", "5", dict(
        found=True, id=12, name="Nouvelle", parent=to("0", "Racine"), siblings=[], family=1)),
    ("transition-famille", "transition", "fallacy", "fr-FR", "50", dict(
        found=True, family=3, level=2, header=["Famille 3", "Fiche"], parent=to("3", "Famille 3"))),
    ("transition-racine", "transition", "fallacy", "fr-FR", None, dict(
        children=[to(str(i), "Famille %d" % i) for i in range(1, 8)])),
] + [("langue-" + lang, "arbre", "fallacy", CULTURES[lang], "100", dict(
        found=True, lang=lang, dir="rtl" if lang in ("ar", "fa") else "ltr",
        mindMapUrl="/fallacies_%s.html#pk=100" % lang)) for lang in LANGUAGES]


# Un type sans les champs d'une version, comme l'application du site avant A01-28.
BARE = [dict(entry, bare=True) for entry in TREE]
SETS["sans-champs"] = BARE
SCENARIOS += [("prend-des-versions", "arbre", "fallacy", "fr-FR", "100", dict(takesVersions=True)),
              ("type-sans-champs", "sans-champs", "fallacy", "fr-FR", "100", dict(found=True, takesVersions=False))]


def send(**fields):
    return dict(dict(Kind="fallacy", Key="100", Lang="fr", Reason="Plus clair"), **fields)


def refused(why):
    return dict(refusal=why, type=None, values=None)


def written(original, lang="fr", kind="Fallacy", reason="Plus clair", **fields):
    return dict(refusal=None, type=kind, values=dict(
        fields, Reason=reason, State="proposed", Langue=lang, Original=original))


# (nom, jeu, culture, envoi, attendu) : ce que le serveur ecrit, ou pourquoi il refuse.
SENDS = [
    ("un-champ", "arbre", "fr-FR", send(Name="Dilemme"), written(15, Name="Dilemme")),
    ("trois-champs", "arbre", "fr-FR", send(Name="A", Description="B", Example="C\r\nD"),
     written(15, Name="A", Description="B", Example="C\nD")),
    ("en-anglais", "arbre", "en-US", send(Lang="en", Description="Clearer"), written(15, "en", Description="Clearer")),
    ("vertu", "arbre", "fr-FR", send(Kind="virtue", Name="Dilemme"), written(15, kind="Virtue", Name="Dilemme")),
    # La balise est du texte : elle est gardee telle quelle, et la page l'encode.
    ("balise-gardee", "arbre", "fr-FR", send(Name="<b>A</b>"), written(15, Name="<b>A</b>")),
    # L'espace insecable et le separateur sans chasse sont du texte ; un caractere de commande, non.
    ("espaces-et-commandes", "arbre", "fr-FR", send(Name=" Quoi\u00a0?\u200c\u0000\u0007 "), written(15, Name="Quoi\u00a0?\u200c")),
    # Le visiteur ne decide ni de l'etat, ni de l'original : ces champs n'existent pas dans l'envoi.
    ("etat-impose", "arbre", "fr-FR", send(Name="A", State="elected", Original="1"), written(15, Name="A")),
    ("version-de-la-version", "versions", "fr-FR", send(Name="Autre"), written(202, Name="Autre")),
    ("texte-de-l-elue-inchange", "versions", "fr-FR", send(Name="Dilemme elu", Description="Premiere elue"), refused("unchanged")),
    ("rien-de-change", "arbre", "fr-FR", send(Name="Faux dilemme", Example=" Exemple FR\r\n"), refused("unchanged")),
    ("rien-d-envoye", "arbre", "fr-FR", send(), refused("unchanged")),
    ("champ-vide", "arbre", "fr-FR", send(Name="A", Example="  "), refused("empty")),
    ("nom-trop-long", "arbre", "fr-FR", send(Name="x" * 201), refused("long")),
    ("nom-au-plus-long", "arbre", "fr-FR", send(Name="x" * 200), written(15, Name="x" * 200)),
    ("texte-trop-long", "arbre", "fr-FR", send(Description="x" * 2001), refused("long")),
    ("raison-trop-longue", "arbre", "fr-FR", send(Name="A", Reason="x" * 2001), refused("long")),
    ("sans-raison", "arbre", "fr-FR", send(Name="A", Reason=" \n "), refused("reason")),
    ("raison-absente", "arbre", "fr-FR", send(Name="A", Reason=None), refused("reason")),
    ("deja-proposee", "versions", "fr-FR", send(Description="Texte propose"), refused("already")),
    ("presque-deja-proposee", "versions", "fr-FR", send(Description="Texte propose", Name="Autre"),
     written(202, Description="Texte propose", Name="Autre")),
    ("cle-inconnue", "arbre", "fr-FR", send(Key="999", Name="A"), refused("entry")),
    ("cle-de-version", "versions", "fr-FR", send(Key="300", Name="A"), refused("entry")),
    ("cle-absente", "arbre", "fr-FR", send(Key=None, Name="A"), refused("entry")),
    ("genre-inconnu", "arbre", "fr-FR", send(Kind="Scenario", Name="A"), refused("entry")),
    ("langue-inconnue", "arbre", "fr-FR", send(Lang="fr-FR", Name="A"), refused("entry")),
    ("langue-absente", "arbre", "fr-FR", send(Lang=None, Name="A"), refused("entry")),
    ("type-sans-champs", "sans-champs", "fr-FR", send(Name="A"), refused("entry")),
    ("corps-illisible", "arbre", "fr-FR", None, refused("entry")),
]
# (nom, editeur, roles, attendu)
ACCOUNTS = [("editeur", True, [], True), ("contributeur", False, ["Registered Users", "Contributeurs"], True),
            ("simple-compte", False, ["Registered Users", "contributeurs "], False), ("sans-role", False, None, False)]


# --------------------------------------------------------------------------------------
# Le corpus entier : ce que dit le CSV, compare a ce que la page calcule.
# --------------------------------------------------------------------------------------

CORPORA = {
    "fallacy": ("Argumentum Fallacies - Taxonomy.csv", "PK", "text_fr", "desc_fr", "example_fr",
                ("Famille", "Sous-Famille", "Soussousfamille"), 1408),
    "virtue": ("Argumentum Virtues - Taxonomy.csv", "pk", "title_fr", "description_fr", "remark_fr",
               ("family_fr", "subfamily_fr", "subsubfamily_fr"), 223),
}


def corpus(kind):
    """(entites, attendus par cle) lus dans le CSV. Le parent vient de `path`.

    Le rang d'un sophisme est le dernier nombre de `path`, comme l'export l'ecrit dans `Order`
    (`RankAmongSiblings`, Dnn2sxcTaxonomyExporter.cs) ; `Virtue` n'a pas de rang. L'ordre des
    lignes du CSV n'est PAS celui du site : la fiche 824 (rang 24) y suit la 825 (rang 3)."""
    name, pk, title, description, example, header, count = CORPORA[kind]
    with io.open(str(CARDS / name), encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != count:
        raise ValueError("%s : %d lignes (attendu %d) - remesurer avant de repingler" % (name, len(rows), count))
    by_path = {row["path"]: row for row in rows}
    ids = {row["path"]: 5000 + index for index, row in enumerate(rows)}
    entities, expected, ranks = [], {}, {}
    for row in rows:
        path = row["path"]
        parent = None if path == "0" else by_path[path.rsplit(".", 1)[0] if "." in path else "0"]
        rank = int(path.rsplit(".", 1)[-1]) if kind == "fallacy" else 0
        ranks[row[pk]] = rank
        entities.append(node(ids[path], row[pk], rank, ids[parent["path"]] if parent else 0,
                             Name=row[title], Description=row[description], Example=row[example]))
        depth = 0 if path == "0" else path.count(".") + 1
        expected[row[pk]] = dict(
            found=True, name=row[title].strip(), family=0 if path == "0" else int(path.split(".")[0]), level=depth,
            printedLevel=min(depth, 4),
            header=[row[column].strip() for column in header if row[column].strip()] if depth > 1 else [],
            parent=to(parent[pk], parent[title].strip()) if parent else None)
    return entities, expected, ranks


# --------------------------------------------------------------------------------------
# L'execution
# --------------------------------------------------------------------------------------

def dotnet_path():
    override = os.environ.get("P23_70_DOTNET")
    if override is not None:
        return override if os.path.isfile(override) else None
    return shutil.which("dotnet")


def dotnet_env():
    env = dict(os.environ)
    env.update({"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
                "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_CLI_UI_LANGUAGE": "en"})
    return env


def build(work, sources, dotnet):
    """Compile les fichiers de l'application. Rend None, ou le motif de l'echec."""
    for name in ("Harness.csproj", "Program.cs"):
        shutil.copyfile(str(HARNESS / name), str(work / name))
    (work / "global.json").write_text(GLOBAL_JSON, encoding="utf-8")
    for name in (PAGE, LABELS, FIELDS, PROPOSAL):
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
    requests = [{"set": s, "kind": k, "culture": c, "key": key} for _n, s, k, c, key, _e in SCENARIOS]
    models, error = play(work, dotnet, SETS, requests)
    if error:
        return None, error
    found = {}
    for (name, _s, _k, _c, _key, expected), model in zip(SCENARIOS, models):
        for field, got, want in gaps(model, expected):
            found["%s.%s" % (name, field)] = "%r (attendu %r)" % (got, want)
    requests = [{"set": s, "culture": c, "send": body} for _n, s, c, body, _e in SENDS]
    requests += [{"editor": editor, "roles": roles} for _n, editor, roles, _e in ACCOUNTS]
    models, error = play(work, dotnet, SETS, requests)
    if error:
        return None, error
    wanted = [("envoi " + item[0], item[-1]) for item in SENDS]
    wanted += [("compte " + item[0], {"mayWrite": item[-1]}) for item in ACCOUNTS]
    for (name, expected), model in zip(wanted, models):
        for field, got, want in gaps(model, expected):
            found["%s.%s" % (name, field)] = "%r (attendu %r)" % (got, want)
    return found, None


def play_corpus(work, dotnet):
    """(ecarts, nombre de fiches). Les enfants sont recomptes a partir des parents."""
    found, played = {}, 0
    for kind in CORPORA:
        entities, expected, ranks = corpus(kind)
        keys = list(expected)
        models, error = play(work, dotnet, {kind: entities},
                             [{"set": kind, "kind": kind, "culture": "fr-FR", "key": key} for key in keys])
        if error:
            return {kind: error}, played
        children = {key: [] for key in keys}
        for key in keys:
            if expected[key]["parent"]:
                children[expected[key]["parent"][0]].append(key)
        for same in children.values():
            same.sort(key=lambda key: (ranks[key], int(key)))
        for key, model in zip(keys, models):
            played += 1
            for field, got, want in gaps(model, expected[key]):
                found["%s %s.%s" % (kind, key, field)] = "%r (attendu %r)" % (got, want)
            if [link[0] for link in model["children"]] != children[key]:
                found["%s %s.children" % (kind, key)] = "%r (attendu %r)" % (
                    [link[0] for link in model["children"]], children[key])
    return found, played


# (nom, fichier, motif, remplacement, ecarts dont un au moins doit paraitre)
RUN_MUTANTS = [
    ("langue-ignoree", PAGE, 'page.Lang = NormalizeLanguage(culture) ?? "fr";', 'page.Lang = "fr";',
     {"fiche-ar.lang", "fiche-en.mindMapUrl"}),
    ("direction-toujours-ltr", PAGE, 'page.Lang == "ar" || page.Lang == "fa" ? "rtl" : "ltr"', '"ltr"',
     {"fiche-ar.dir", "direction-fa.dir"}),
    ("version-comptee-comme-fiche", PAGE, "everything.Where(e => e.OriginalEntry == null && IsKey(KeyOf(e)))",
     "everything.Where(e => IsKey(KeyOf(e)))", {"version-nest-pas-une-fiche.found", "version-elue.children"}),
    ("langue-de-version-ignoree", PAGE, "return NormalizeLanguage(version.Read(EntryFields.Language)) == lang;",
     "return true;", {"version-elue.name", "version-autre-langue.name", "version-aucune-ici.elected"}),
    ("etat-de-version-ignore", PAGE, "if (!IsState(version, EntryFields.StateElected) || !IsHere(version)) { continue; }",
     "if (!IsHere(version)) { continue; }", {"version-elue.name", "version-elue.elected"}),
    ("origine-de-version-perdue", PAGE, "step = step.OriginalEntry;\n        }\n        return entry.Read(field).Trim();",
     "break;\n        }\n        return entry.Read(field).Trim();", {"version-elue.description", "version-elue.example"}),
    ("etape-d-autre-langue-lue", PAGE, "if (IsHere(step)) {", "if (true) {",
     {"version-en-chaine.description", "version-en-chaine.example"}),
    ("voisins-avec-soi-meme", PAGE, ".Where(e => e.Number != entry.Number)", "",
     {"fiche-fr.siblings", "famille.siblings"}),
    ("ordre-par-cle-seule", PAGE, ".OrderBy(e => e.Rank).ThenBy(e =>", ".OrderBy(e =>",
     {"famille.family", "sans-cle.children"}),
    ("lien-javascript-accepte", PAGE, "page.Link = IsSafeHttpLink(link) ? link : null;", "page.Link = link;",
     {"lien-refuse.link"}),
    ("cle-inconnue-montre-la-racine", PAGE, "if (entry == null) { return page; }",
     'if (entry == null) { entry = entries.First(e => e.Key == RootKey); }', {"cle-inconnue.found"}),
    ("cle-a-plusieurs-ecritures", PAGE, "&& (text == \"0\" || text[0] != '0');", ";", {"cle-zeros.found"}),
    ("lien-sans-nom-rendu", PAGE, "if (!IsKey(key) || name.Length == 0) { return null; }",
     "if (!IsKey(key)) { return null; }", {"fiche-fr.children"}),
    ("ancienne-copie-prefere", PAGE, "same.OrderByDescending(e => e.Number).First()", "same.First()",
     {"deux-fois.id", "deux-fois.name"}),
    ("copies-toutes-gardees", PAGE, ".GroupBy(KeyOf).Select(same => same.OrderByDescending(e => e.Number).First())",
     ".OrderByDescending(e => e.Number)", {"transition-famille.family", "transition-racine.children"}),
    ("version-sans-champs", PAGE, ".All(entry.Has);", ".Any(entry.Has);", {"type-sans-champs.takesVersions"}),
    ("envoi-sans-champs", PROPOSAL, "if (!page.Found || !page.TakesVersions)", "if (!page.Found)",
     {"envoi type-sans-champs.refusal"}),
    ("role-ignore", PROPOSAL, "roles.Any(name => name == ContributorRole)", "roles.Any()", {"compte simple-compte.mayWrite"}),
    ("original-sans-l-elue", PROPOSAL, "(page.Elected ?? page.Entry).Number", "page.Entry.Number",
     {"envoi version-de-la-version.values"}),
    ("inchange-ecrit", PROPOSAL, "if (text == Clean(shown)) { return null; }", "", {"envoi rien-de-change.refusal"}),
    ("vide-accepte", PROPOSAL, "if (text.Length == 0) { return RefusedEmpty; }", "", {"envoi champ-vide.refusal"}),
    ("longueur-ignoree", PROPOSAL, "if (text.Length > max) { return RefusedLong; }", "",
     {"envoi nom-trop-long.refusal", "envoi texte-trop-long.refusal"}),
    ("raison-facultative", PROPOSAL, "if (reason.Length == 0) { return Refuse(RefusedReason); }", "",
     {"envoi sans-raison.refusal"}),
    ("doublon-ecrit", PROPOSAL, "return Refuse(RefusedAlready);", "{ }", {"envoi deja-proposee.refusal"}),
    ("langue-de-l-envoi-ignoree", PROPOSAL, "|| !EntryPage.Languages.Contains(input.Lang) ", "",
     {"envoi langue-inconnue.refusal", "envoi langue-absente.refusal"}),
    ("commandes-gardees", PROPOSAL, "lines.Where(c => c == '\\n' || !char.IsControl(c)).ToArray()", "lines.ToArray()",
     {"envoi espaces-et-commandes.values"}),
]
# Un mutant peut rendre la cle « 0100 » valide sans qu'aucune fiche ne la porte : la fiche fictive
# qui suit la porte, pour que la regle d'ecriture unique soit eprouvee pour de vrai.
TREE.append(node(22, "0100", 99, 1, Name="Cle mal ecrite"))
VERSIONS.append(TREE[-1])


def verdict(app, work, dotnet, checks=TEXT_CHECKS, mutants=True):
    sources = load(app)
    failures = ["ECHEC %s : %s" % item for item in run_text(sources, checks)]
    lines = []
    if mutants:
        failures += ["ECHEC " + why for why in run_text_mutants(sources, checks)]
    if dotnet is None:
        failures.append("ECHEC moteur : `dotnet` introuvable - la page n'est PAS prouvee "
                        "(poser P23_70_DOTNET ou installer le SDK .NET 9)")
    else:
        why = build(work, sources, dotnet)
        found, played = {}, 0
        if why is None:
            found, why = play_scenarios(work, dotnet)
        if why:
            failures.append("ECHEC " + why)
        else:
            failures += ["ECHEC page %s = %s" % item for item in sorted(found.items())]
            found, played = play_corpus(work, dotnet)
            failures += ["ECHEC corpus %s = %s" % item for item in sorted(found.items())[:12]]
            if len(found) > 12:
                failures.append("ECHEC corpus : %d ecarts en tout" % len(found))
        lines.append("pages executees : %d scenarios, %d attendus ; %d envois, %d comptes ; corpus : %d fiches"
                     % (len(SCENARIOS), sum(len(s[5]) for s in SCENARIOS), len(SENDS), len(ACCOUNTS), played))
        for name, target, old, new, wanted in (RUN_MUTANTS if mutants and why is None else ()):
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
    lines = failures + lines
    lines.append("%s : %d regles textuelles, %d mutants de texte, %d mutants d'execution"
                 % ("KO" if failures else "OK", len(checks), len(TEXT_MUTANTS) if mutants else 0,
                    len(RUN_MUTANTS) if mutants else 0))
    return lines, (1 if failures else 0)


# --------------------------------------------------------------------------------------
# Le controle inverse
# --------------------------------------------------------------------------------------

PINNED = {"regles textuelles": (TEXT_CHECKS, 10), "mutants de texte": (TEXT_MUTANTS, 38),
          "mutants d'execution": (RUN_MUTANTS, 26), "scenarios": (SCENARIOS, 41), "envois": (SENDS, 28),
          "comptes": (ACCOUNTS, 4)}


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
    # 2. un attendu faux rougit : la comparaison lit bien la page.
    played += 1
    why = build(work, sources, dotnet) if dotnet else "dotnet introuvable"
    if why:
        failures.append("page saine : " + why)
    else:
        models, error = play(work, dotnet, SETS, [{"set": "arbre", "kind": "fallacy", "culture": "ar-SA", "key": "100"}])
        if error or not gaps(models[0], {"name": "Faux dilemme"}):
            failures.append("un nom francais passe pour le rendu arabe (%s)" % error)
        # 3. la sortie suit l'entree.
        played += 1
        models, error = play(work, dotnet, {"sonde": [node(1, "0", Name="SONDE 7f3a")]},
                             [{"set": "sonde", "kind": "virtue", "culture": "fr-FR", "key": None}])
        if error or models[0]["name"] != "SONDE 7f3a":
            failures.append("la page ne suit pas la fiche (%s)" % error)
        # 4. le corpus rougit quand une fiche change de famille.
        played += 1
        entities, expected, _ = corpus("virtue")
        moved = next(e for e in entities if e["pk"] == "59")
        moved["rank"] = -1
        models, error = play(work, dotnet, {"virtue": entities},
                             [{"set": "virtue", "kind": "virtue", "culture": "fr-FR", "key": "59"}])
        if error or not gaps(models[0], {"family": expected["59"]["family"]}):
            failures.append("une famille deplacee garde sa couleur (%s)" % error)
    # 5. sans moteur, le contrat echoue.
    played += 1
    if verdict(APP, work, None, mutants=False)[1] != 1:
        failures.append("moteur absent : le contrat ne sort pas en 1")
    # 6. le processus lui-meme sort en 1 sur une application cassee, et en 0 sur sa copie saine.
    for label, old, new, code in (("saine", "", "", 0), ("cassee", "        @blocks\n", "", 1)):
        played += 1
        copy = pathlib.Path(tempfile.mkdtemp(prefix="a0126-copie-", dir=str(work)))
        for name in FILES:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            text = sources[name].replace(old, new, 1) if name == VIEW and old else sources[name]
            with io.open(str(copy / name), "w", encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(pathlib.Path(__file__).resolve()),
                               "--app", str(copy), "--no-mutants"], capture_output=True)
        if proc.returncode != code:
            failures.append("application %s : code %d (attendu %d)" % (label, proc.returncode, code))
    # 7. le contrat n'a pas maigri.
    played += 1
    for label, (items, pinned) in PINNED.items():
        if len(items) != pinned:
            failures.append("%s : %d (epingle : %d)" % (label, len(items), pinned))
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
    with tempfile.TemporaryDirectory(prefix="a0126-", ignore_cleanup_errors=True) as temporary:
        work = pathlib.Path(temporary)
        if "--self-test" in argv:
            return self_test(work, dotnet_path())
        lines, code = verdict(app, work, dotnet_path(), mutants="--no-mutants" not in argv)
        print("\n".join(lines))
        return code


if __name__ == "__main__":
    sys.exit(main())
