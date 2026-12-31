#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la page d'un sophisme (#2457, grain P23-70) - stdlib + `dotnet`, hors ligne.

    python -I tools/test_2457-p23-70-fallacy-detail.py                # verdict + rendu fr et ar
    python -I tools/test_2457-p23-70-fallacy-detail.py --self-test    # controle inverse
    python -I tools/test_2457-p23-70-fallacy-detail.py --view F [--work D] [--render-out F]

CE QUE CE CONTRAT EXECUTE. Le bloc `@functions` de la vue
`DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyDetail_Root.cshtml` est copie VERBATIM dans
un projet console compile par `dotnet` (outillage : `tools/2457-p23-70-harness/`, niveau de
langage C# 5, SDK .NET 9 epingle par un global.json ecrit dans le dossier de travail), avec
des doublures minimales des types 2sxc qu'il touche. On lui donne des entites FICTIVES (deux
langues dont une RTL) et on compare le modele de page rendu aux attendus ecrits a la main
ci-dessous. La semantique des deux methodes de relation est celle DOCUMENTEE dans
DNNPlatform/bin/ToSic.Eav.Data.xml (Children = ce que MON champ designe, Parents = ce qui me
designe) : c'est une lecture de documentation, pas une execution de 2sxc.

CE QU'IL N'EXECUTE PAS. Le balisage Razor (il est epingle par des regles textuelles : aucun
`Html.Raw`, tout `href` vient d'une propriete gardee, `lang`/`dir` viennent du modele), ni la
compilation par le moteur du site (`docs/dnn/136-compilation-vue-hors-ligne.ps1`), ni l'API
`CmsContext`/`App.Data` reelle (adaptateur non execute), ni le rendu dans un navigateur.

UN MUTANT QUI SURVIT EST UN ECHEC (code 1). Deux familles de mutants :
  - TEXTE (hors compilation) : une regle par mutant, qui ne doit violer que sa regle ;
  - EXECUTION (recompilation) : langue ignoree, lien `javascript:` accepte, cascade sans
    anglais, direction toujours ltr, carte mentale figee en fr, arbre Parent/descendants
    inverse, lien sans cible rendu - chacun doit rougir sur ses scenarios declares.
`--self-test` est le controle inverse : chaque regle aveuglee laisse survivre son mutant,
une comparaison empoisonnee rougit, une sonde de fixture prouve que la sortie suit l'entree,
un moteur `dotnet` absent ECHOUE au lieu de verdir, le processus lui-meme sort en 1 sur
une vue cassee, et les comptes joues sont compares a des constantes distinctes des listes
qu'ils comptent (le contrat n'a pas maigri).
"""
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
APP = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
VIEW = APP / "_FallacyDetail_Root.cshtml"
EXPLORER = APP / "_FallacyExplorer_Root.cshtml"
HARNESS = HERE / "2457-p23-70-harness"
DOC = REPO / "docs" / "dnn" / "2457-p23-70-page-sophisme-2026-12-05.md"

LANGUAGES = frozenset(["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"])
RTL = frozenset(["ar", "fa"])
# Type `Fallacy` de l'app 60, mesure en preproduction le 30/11/2026 (14 attributs).
MEASURED_ATTRIBUTES = frozenset([
    "Name", "Description", "Example", "Parent", "Order", "Original", "Difficulty",
    "Family", "Subfamily", "SubsubFamily", "Card", "Date", "Author", "Licence",
])
# `Link` : absent par dessein (mesure du 30/11). `Pk` : propose par le modele du site
# (docs/dnn/2457-modele-site-collaboratif-2026-12-03.md §3.1), pas encore dans le type.
PROPOSED_ATTRIBUTES = frozenset(["Link", "Pk"])

# Nom de page propose, tenu ICI et pas lu dans la vue : l'attendu des URL est recalcule par
# une autre bibliotheque que celle de la vue (quote() contre Uri.EscapeDataString). Le MEME
# segment dans les 8 langues : mesure du 05/12/2026 sur www.argumentum.games (/en/Actus,
# /en/Regles = 200 ; /en/Rules = 404 ; /fr/Actus = 404).
PAGE_NAME = "Sophismes"
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR",
            "es": "es-ES", "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}

LABELS_FR = {"example": "Exemple", "parent": "Rattaché à", "children": "Thèmes dérivés",
             "mindMap": "Voir sur la carte mentale", "notFound": "Sophisme introuvable"}
LABELS_AR = {"example": "مثال", "parent": "ينتمي إلى", "children": "مواضيع فرعية",
             "mindMap": "انظر إلى الخريطة الذهنية", "notFound": "المغالطة غير موجودة"}
LABELS_FA = {"example": "مثال", "parent": "بخشی از", "children": "زیرموضوع‌ها",
             "mindMap": "دیدن روی نقشه ذهنی", "notFound": "این مغالطه یافت نشد"}
LABEL_KEYS = ("example", "parent", "children", "mindMap", "notFound")
NON_FR = "non-fr"     # sentinelle : libelles non vides et non francais, sans copier les textes

# Un nom d'attribut suffixe de langue (`Name_fr`) est le defaut que la vue de #136 a
# supprime : il est cherche dans TOUTE la vue.
SUFFIXED = re.compile(r'"[A-Za-z]+_(?:fr|en|ru|pt|es|ar|fa|zh)"')

GLOBAL_JSON = '{\n  "sdk": {\n    "version": "9.0.100",\n    "rollForward": "latestFeature"\n  }\n}\n'


def code(text):
    """Le texte sans ses commentaires Razor (le contrat ne lit pas les commentaires)."""
    return re.sub(r"@\*.*?\*@", "", text, flags=re.S)


def skip_literal(text, index):
    quote_char = text[index]
    index += 1
    while index < len(text):
        if text[index] == "\\":
            index += 2
        elif text[index] == quote_char:
            return index + 1
        else:
            index += 1
    return -1


def scan_braces(text, index):
    """Index de l'accolade qui ferme celle ouverte en `index`, ou -1."""
    depth = 0
    while index < len(text):
        if text.startswith("//", index):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
        elif text.startswith("/*", index):
            end = text.find("*/", index)
            if end < 0:
                return -1
            index = end + 2
        elif text.startswith('@"', index) or text.startswith('$"', index):
            return -1                                  # chaine verbatim/interpolee : non couverte
        elif text[index] in '"\'':
            index = skip_literal(text, index)
            if index < 0:
                return -1
        elif text[index] == "{":
            depth += 1
            index += 1
        elif text[index] == "}":
            depth -= 1
            index += 1
            if depth == 0:
                return index - 1
        else:
            index += 1
    return -1


def block_after(text, marker):
    """Le contenu entre l'accolade qui suit `marker` et la sienne (None si introuvable)."""
    start = text.find(marker)
    if start < 0:
        return None
    opening = text.find("{", start + len(marker))
    if opening < 0:
        return None
    closing = scan_braces(text, opening)
    return None if closing < 0 else text[opening + 1:closing]


def extract_functions(text):
    return block_after(text, "@functions")


def norm(line):
    return " ".join(line.split())


def lines_of(block):
    return [norm(line) for line in block.replace("\r\n", "\n").split("\n") if line.strip()]


def dict_entries(text, name):
    """Les entrees `{ "xx", "..." }` du dictionnaire `name`, dans l'ordre du texte."""
    body = block_after(text, name)
    if body is None:
        return None
    return [(key, value) for key, value in
            re.findall(r'\{\s*"([a-zA-Z]{2})"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}', body)]


# --------------------------------------------------------------------------------------
# Regles textuelles (hors compilation). Chacune rend None (tenue) ou le motif de l'echec.
# --------------------------------------------------------------------------------------

def check_source(t, _explorer):
    if 'App.Data["Fallacy"]' not in t:
        return 'la vue ne lit pas App.Data["Fallacy"]'
    if 'AsList(App.Data["Fallacy"]).Cast<IEntity>()' not in t:
        return "la vue ne projette pas les entites de l'application en IEntity"
    for forbidden in ("App.Query", "FallaciesFromCSV", 'field + "_"'):
        if forbidden in t:
            return "la vue lit encore une autre source : " + forbidden
    suffixed = sorted(set(SUFFIXED.findall(t)))
    if suffixed:
        return "champ a suffixe de langue : " + ", ".join(suffixed)
    return None


def read_fields(t):
    """Les champs lus par la cascade : directement (Localize) ou par la cle (KeyValue)."""
    fields = set(re.findall(r'\bLocalize\(\s*\w+\s*,\s*"([A-Za-z]+)"\s*,', t))
    fields |= set(re.findall(r'\bKeyValue\(\s*\w+\s*,\s*"([A-Za-z]+)"\s*\)', t))
    return fields


def check_attributes(t, _explorer):
    used = read_fields(t)
    unknown = sorted(used - MEASURED_ATTRIBUTES - PROPOSED_ATTRIBUTES)
    if unknown:
        return "attribut(s) absent(s) du type mesure et du modele : " + ", ".join(unknown)
    missing = sorted({"Name", "Description", "Example", "Link", "Pk"} - used)
    if missing:
        return "attribut(s) attendu(s) non lu(s) : " + ", ".join(missing)
    if 'Localize(entity, "Link"' not in t or 'KeyValue(entity, "Pk")' not in t:
        return "Link et Pk ne passent pas par la meme cascade que les autres champs"
    key_body = block_after(t, "public static int? KeyValue(IEntity entity, string field)")
    if key_body is None or "Localize(entity, field," not in key_body:
        return "la cle Pk n'est pas lue par la cascade (Localize)"
    # Sens 2sxc (ToSic.Eav.Data.xml) : le parent de taxonomie est un Children(), les
    # descendants un Parents(). L'inversion est jouee par un mutant d'execution.
    if 'var parent = entity.Children(field: "Parent").FirstOrDefault();' not in t:
        return 'le parent n\'est pas lu par Children(field: "Parent")'
    if 'foreach (var child in entity.Parents(field: "Parent"))' not in t:
        return 'les descendants ne sont pas lus par Parents(field: "Parent")'
    return None


CASCADE_DECLARE = 'var cascade = new[] { lang, "en" };'
CASCADE_LOOP = "foreach (var prefix in cascade)"


def check_cascade(t, explorer_text):
    """Meme cascade que _FallacyExplorer_Root.cshtml : le corps est compare LIGNE A LIGNE."""
    if CASCADE_DECLARE not in t:
        return "la cascade n'est pas : langue demandee, puis anglais"
    if "StartsWith(prefix" not in t:
        return "la cascade est declaree mais le prefixe n'est pas utilise"
    mine = block_after(t, "public static string Localize(IEntity entity, string field, string[] cascade)")
    theirs = block_after(explorer_text, "Func<IEntity, string, string> loc = (entity, field) =>")
    if mine is None or theirs is None:
        return "corps de la cascade introuvable (vue ou explorateur)"
    left, right = lines_of(mine), lines_of(theirs)
    if left != right:
        for index in range(max(len(left), len(right))):
            a = left[index] if index < len(left) else "(absent)"
            b = right[index] if index < len(right) else "(absent)"
            if a != b:
                return "le corps de Localize differe de la lambda loc de l'explorateur : %r contre %r" % (a, b)
    positions = [mine.find(CASCADE_LOOP),
                 mine.find("return null;", mine.find(CASCADE_LOOP) + 1),
                 mine.find("if (languages == null || !languages.Any())")]
    if any(position < 0 for position in positions) or not positions[0] < positions[2] < positions[1]:
        return "la valeur sans langue n'est pas lue apres la cascade"
    return None


def check_languages(t, explorer_text):
    supported = block_after(t, "HashSet<string> Supported")
    keys = re.findall(r'"([a-z]{2})"', supported) if supported is not None else []
    if len(keys) != 8 or set(keys) != LANGUAGES:
        return "langues admises differentes des 8 : " + ",".join(sorted(keys))
    names = dict_entries(t, "Dictionary<string, string> PageNames")
    if names is not None:
        return "le nom de page varie par langue (aucune page mesuree du site ne le fait)"
    if 'public const string PageName = "' not in t:
        return "le nom de page n'est pas une constante unique"
    for label in ("LabelExample", "LabelParent", "LabelChildren", "LabelMindMap", "LabelNotFound"):
        entries = dict_entries(t, "Dictionary<string, string> " + label)
        if entries is None or set(key for key, _ in entries) != LANGUAGES:
            return "les libelles de %s ne couvrent pas les 8 langues" % label
        values = dict(entries)
        if any(not text.strip() for text in values.values()):
            return "un libelle de %s est vide" % label
        for lang in sorted(LANGUAGES - {"fr"}):
            if values[lang] == values["fr"]:
                return "le libelle %s de %s est le texte francais" % (label, lang)
    mine = dict_entries(t, "Dictionary<string, string> FindOutMore")
    theirs = dict_entries(explorer_text, "var findOutMore = new Dictionary<string, string>")
    if mine is None or mine != theirs:
        return "les libelles du lien different du dictionnaire de l'explorateur"
    return None


LINK_ANCHOR = '<a href="@detail.Link" target="_blank" rel="noopener">'


def check_link(t, _explorer):
    body = block_after(t, "public static bool IsSafeHttpLink(string link)")
    if body is None:
        return "la garde IsSafeHttpLink a disparu"
    for needle in ("!string.IsNullOrWhiteSpace(link)",
                   'link.StartsWith("http://", StringComparison.OrdinalIgnoreCase)',
                   'link.StartsWith("https://", StringComparison.OrdinalIgnoreCase)'):
        if needle not in body:
            return "la garde n'exige pas : " + needle
    if "javascript:" in body or "mailto:" in body:
        return "la garde admet un schema qui n'est pas http(s)"
    safe_branch = re.search(r"else if \(IsSafeHttpLink\(rawLink\)\) \{\s*page\.Link = rawLink;", t)
    if not safe_branch:
        return "page.Link n'est pas assigne dans la branche qui passe la garde"
    if t.count("page.Link = ") != 1:
        return "page.Link est assigne ailleurs que derriere la garde"
    guarded = block_after(t, "@if (detail.Link != null)")
    if guarded is None or LINK_ANCHOR not in guarded:
        return "le href du lien n'est pas rendu dans la branche gardee par detail.Link != null"
    if t.count(LINK_ANCHOR) != 1:
        return "la vue doit ecrire un seul lien externe garde"
    return None


# Valeurs de `href` admises dans le balisage (avec leurs guillemets, comme relevees) et le
# nombre de fois ou chacune doit y etre.
ALLOWED_HREFS = {
    '"@App.Path/src/styles/argumentum.css"': 1,
    '"@detail.Link"': 1,
    '"@detail.Parent.Url"': 1,
    '"@child.Url"': 1,
    '"@detail.MindMapUrl"': 1,
}


def declared_members(functions, class_name):
    body = block_after(functions, "class %s" % class_name)
    if body is None:
        return set()
    return set(re.findall(r"public\s+(?:static\s+)?[\w<>\[\],\s\.]+?\s+(\w+)\s*[;=({]", body))


def check_markup(t, _explorer):
    if "Html.Raw" in t:
        return "la page rend du HTML non encode (Html.Raw)"
    start = t.find('<link rel="stylesheet"')
    if start < 0:
        return "le balisage est introuvable"
    markup = t[start:]
    hrefs = re.findall(r"""href\s*=\s*(@?"[^"]*"|@?'[^']*')""", markup)
    for href in sorted(set(hrefs)):
        if href not in ALLOWED_HREFS:
            return "href hors de la liste gardee : " + href
    for href, expected in ALLOWED_HREFS.items():
        if hrefs.count(href) != expected:
            return "%s rendu %d fois (attendu %d)" % (href, hrefs.count(href), expected)
    if markup.count('<div class="fallacy-detail') != 2:
        return "les deux branches (trouve / introuvable) ne portent pas chacune leur conteneur"
    for match in re.finditer(r'<div class="fallacy-detail[^"]*"([^>]*)>', markup):
        attributes = match.group(1)
        if 'lang="@detail.Lang"' not in attributes or 'dir="@detail.Dir"' not in attributes:
            return "un conteneur ne porte pas lang et dir venus du modele"
    functions = extract_functions(t) or ""
    page_members = declared_members(functions, "FallacyPage")
    link_members = declared_members(functions, "FallacyLink")
    label_members = declared_members(functions, "FallacyLabels")
    statics = declared_members(functions, "FallacyDetail")
    for member in sorted(set(re.findall(r"@detail\.([A-Za-z]\w*)", markup))):
        if member not in page_members:
            return "le balisage lit detail.%s, absent du modele" % member
    for member in sorted(set(re.findall(r"@detail\.Parent\.([A-Za-z]\w*)", markup))):
        if member not in link_members:
            return "le balisage lit detail.Parent.%s, absent de FallacyLink" % member
    for member in sorted(set(re.findall(r"@detail\.Labels\.([A-Za-z]\w*)", markup))):
        if member not in label_members:
            return "le balisage lit detail.Labels.%s, absent de FallacyLabels" % member
    for member in sorted(set(re.findall(r"@child\.([A-Za-z]\w*)", markup))):
        if member not in link_members:
            return "le balisage lit child.%s, absent de FallacyLink" % member
    for member in sorted(set(re.findall(r"@FallacyDetail\.([A-Za-z]\w*)", markup))):
        if member not in statics:
            return "le balisage appelle FallacyDetail.%s, statique inconnu" % member
    if re.search(r"^\s*@:", markup, flags=re.M):
        return "une ligne @: rend du texte sans encodage Razor"
    return None


RESERVED = '<section id="fallacy-blocks" class="fallacy-blocks" data-reserved="2457"></section>'


def check_reserved(t, _explorer):
    if t.count(RESERVED) != 1:
        return "la place reservee des blocs de #2457 n'est pas un conteneur vide unique"
    return None


def check_adapter(t, _explorer):
    call = "FallacyDetail.Build(CmsContext.Culture.CurrentCode, requestedKey, fallacies)"
    if t.count(call) != 1:
        return "la page ne construit pas son modele sur la culture du visiteur"
    for needle in ('var requestedKey = CmsContext.Page.Parameters.Get("details");',
                   'System.Web.HttpContext.Current.Request.QueryString["details"]',
                   'int.TryParse(requestedKey.Trim(), out wanted)',
                   'SetHttpStatus(404)'):
        if needle not in t:
            return "l'adaptateur n'ecrit pas : " + needle
    not_found = block_after(t, "if (!detail.Found)")
    if not_found is None or "SetHttpStatus(404)" not in not_found:
        return "un sophisme introuvable n'est pas servi en 404"
    if "GetService<ToSic.Sxc.Web.IPageService>()" not in not_found:
        return "le statut 404 n'est pas mis par le service de page de 2sxc"
    return None


TEXT_CHECKS = [
    ("source", check_source),
    ("attributs", check_attributes),
    ("cascade", check_cascade),
    ("langues", check_languages),
    ("lien", check_link),
    ("balisage", check_markup),
    ("place-reservee", check_reserved),
    ("adaptateur", check_adapter),
]

# (regle, motif, remplacement) : un mutant par assertion, chacun ne doit violer que sa regle.
TEXT_MUTANTS = [
    ("source", 'App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List'),
    ("attributs", 'Localize(entity, "Link", cascade)', 'Localize(entity, "path", cascade)'),
    ("cascade", 'new[] { lang, "en" }', 'new[] { "en", lang }'),
    ("langues", '{ "fa", "مثال" }, ', ''),
    ("langues", 'public const string PageName = "Sophismes";',
     'public static readonly Dictionary<string, string> PageNames = new Dictionary<string, string>'
     ' { { "fr", "Sophismes" }, { "en", "Fallacies" } };'),
    ("lien", 'link.StartsWith("https://", StringComparison.OrdinalIgnoreCase)',
     'link.StartsWith("javascript:", StringComparison.OrdinalIgnoreCase)'),
    ("balisage", 'href="@detail.Parent.Url"', 'href="@detail.Parent.Name"'),
    ("place-reservee", ' data-reserved="2457"', ''),
    ("adaptateur", "Build(CmsContext.Culture.CurrentCode,", 'Build("fr-FR",'),
]


def run_text_checks(text, explorer_text, checks=TEXT_CHECKS):
    return [(name, why) for name, why in
            ((name, check(code(text), explorer_text)) for name, check in checks) if why]


def run_text_mutants(text, explorer_text, checks=TEXT_CHECKS):
    failures = []
    stripped = code(text)          # un mutant porte sur le CODE : un commentaire ne compte pas
    for index, (rule, old, new) in enumerate(TEXT_MUTANTS):
        label = "%s#%d" % (rule, index)
        if old not in stripped:
            failures.append("mutant %s : motif a remplacer introuvable" % label)
            continue
        broken = stripped.replace(old, new, 1)
        hit = [n for n, why in ((n, check(broken, explorer_text)) for n, check in checks) if why]
        if hit != [rule]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (label, hit, rule))
    return failures


# --------------------------------------------------------------------------------------
# Le rendu execute : fixtures, attendus, comparaison.
# --------------------------------------------------------------------------------------

def node(id_, pk, parent=0, **fields):
    values = {}
    for name, entries in fields.items():
        values[name] = [(lang, text) for lang, text in entries]
    return {"id": id_, "pk": pk, "parent": parent, "fields": values}


NODES = [
    node(1, "100",
         Name=[("fr-FR", "Faux dilemme"), ("en-US", "False dilemma")],
         Description=[("fr-FR", "Description FR <script>alert(1)</script>"), ("en-US", "Description EN")],
         Example=[("fr-FR", "Exemple FR")],
         Link=[("", "https://exemple.org/fr/foi")]),
    node(2, "200", parent=1,
         Name=[("fr-FR", "Enfant A")],
         Example=[("en-US", "Example only EN")]),
    node(3, "210", parent=1,
         Name=[("", "Enfant B (sans langue)")],
         Description=[("", "Description sans langue")]),
    node(4, "400",
         Name=[("fr-FR", "Parent FR"), ("ar-SA", "المغالطة الأم")]),
    node(5, "500", parent=4,
         Name=[("fr-FR", "Sous FR"), ("ar-SA", "فرعي")]),
    node(6, "600", parent=4,
         Name=[("fr-FR", "Dangereux")],
         Link=[("fr-FR", "javascript:alert(1)")]),
    node(7, "700", parent=1,
         Name=[("fr-FR", "Majuscule")],
         Link=[("fr-FR", "HTTPS://EXEMPLE.ORG/X")]),
    node(8, "800", parent=1,
         Name=[("fr-FR", "Data")],
         Link=[("fr-FR", "data:text/html,<script>")]),
    node(9, "900", parent=1,
         Name=[("fr-FR", "Sans lien")]),
]

NO_PK_NODES = [dict(item, pk=None) for item in NODES]

# Melange : des entites porteuses d'une cle et d'autres creees sans (cle "pk" pour toute
# l'application des qu'UNE entite porte Pk). Un noeud sans cle n'a ni page ni lien.
MIXED_NODES = [
    node(1, "100",
         Name=[("fr-FR", "Faux dilemme")]),
    node(2, "101", parent=1,
         Name=[("fr-FR", "Enfant avec cle")]),
    node(3, None, parent=1,
         Name=[("fr-FR", "Enfant sans cle")]),
    node(4, "104", parent=3,
         Name=[("fr-FR", "Petit-enfant")]),
]


def detail_url(lang, key):
    prefix = "/" if lang == "fr" else "/" + lang + "/"
    return prefix + quote(PAGE_NAME, safe="") + "/details/" + key


def map_url(lang, pk=None):
    return "/fallacies_%s.html" % lang + (("#pk=" + pk) if pk else "")


def child(key, name, lang):
    return (key, name, detail_url(lang, key))


def build_expectations():
    """Nom du scenario -> (entree, attendus). Tout attendu est ecrit a la main."""
    scenarios = []

    def add(scenario_name, culture, requested, nodes, **expected):
        scenarios.append((scenario_name, {"culture": culture, "key": requested, "nodes": nodes},
                          expected))

    add("fr-racine", "fr-FR", "100", NODES,
        found=True, id=1, key="100", keyKind="pk", requestedCulture="fr-FR", lang="fr", dir="ltr",
        name="Faux dilemme", description="Description FR <script>alert(1)</script>",
        example="Exemple FR", link="https://exemple.org/fr/foi", linkState="safe", parent=None,
        children=[child("800", "Data", "fr"), child("200", "Enfant A", "fr"),
                  child("210", "Enfant B (sans langue)", "fr"), child("700", "Majuscule", "fr"),
                  child("900", "Sans lien", "fr")],
        mindMapUrl=map_url("fr", "100"), labels=LABELS_FR)

    add("ar-rtl", "ar-SA", "400", NODES,
        found=True, lang="ar", dir="rtl", requestedCulture="ar-SA",
        name="المغالطة الأم", parent=None,
        children=[child("500", "فرعي", "ar")],
        mindMapUrl=map_url("ar", "400"), labels=LABELS_AR, linkState="none")

    add("fa-rtl", "fa-IR", "100", NODES,
        found=True, lang="fa", dir="rtl", name="False dilemma",
        children=[child("210", "Enfant B (sans langue)", "fa")],
        mindMapUrl=map_url("fa", "100"), labels=LABELS_FA)

    add("ar-repli-anglais", "ar", "100", NODES,
        found=True, lang="ar", dir="rtl", name="False dilemma",
        description="Description EN", example=None,
        children=[child("210", "Enfant B (sans langue)", "ar")])

    add("fr-enfant", "fr-FR", "200", NODES,
        found=True, lang="fr", name="Enfant A", example="Example only EN",
        parent=("100", "Faux dilemme", detail_url("fr", "100")),
        children=[], mindMapUrl=map_url("fr", "200"))

    add("ru-sans-langue", "ru-RU", "210", NODES,
        found=True, lang="ru", dir="ltr", name="Enfant B (sans langue)",
        description="Description sans langue",
        parent=("100", "False dilemma", detail_url("ru", "100")),
        mindMapUrl=map_url("ru", "210"))

    add("ru-parent-sans-nom", "ru-RU", "500", NODES,
        found=True, lang="ru", name=None, parent=None, children=[],
        mindMapUrl=map_url("ru", "500"))

    add("lien-javascript", "fr-FR", "600", NODES,
        found=True, name="Dangereux", link=None, linkState="dropped",
        parent=("400", "Parent FR", detail_url("fr", "400")))

    add("lien-majuscule", "fr-FR", "700", NODES,
        found=True, name="Majuscule", link="HTTPS://EXEMPLE.ORG/X", linkState="safe")

    add("lien-data", "fr-FR", "800", NODES,
        found=True, name="Data", link=None, linkState="dropped")

    add("sans-lien", "fr-FR", "900", NODES,
        found=True, name="Sans lien", link=None, linkState="none")

    add("inconnu", "fr-FR", "999", NODES,
        found=False, lang="fr", dir="ltr", key="999", name=None, children=[], labels=LABELS_FR)

    add("cle-non-numerique", "fr-FR", "../../web.config", NODES,
        found=False, lang="fr", key="../../web.config")

    add("cle-absente", "fr-FR", None, NODES,
        found=False, lang="fr", key=None)

    add("sans-pk", "fr-FR", "4", NO_PK_NODES,
        found=True, id=4, key="4", keyKind="id", name="Parent FR",
        children=[child("6", "Dangereux", "fr"), child("5", "Sous FR", "fr")],
        mindMapUrl=map_url("fr"))

    add("melange-cle", "fr-FR", "100", MIXED_NODES,
        found=True, keyKind="pk", key="100",
        children=[child("101", "Enfant avec cle", "fr")],
        mindMapUrl=map_url("fr", "100"))

    add("melange-cle-parent", "fr-FR", "104", MIXED_NODES,
        found=True, name="Petit-enfant", parent=None, children=[])

    add("melange-cle-sans-page", "fr-FR", "3", MIXED_NODES,
        found=False, keyKind="pk", key="3")

    add("culture-non-admise", "xx-YY", "100", NODES,
        found=True, lang="fr", dir="ltr", requestedCulture="xx-YY")

    add("culture-absente", None, "100", NODES,
        found=True, lang="fr", dir="ltr", requestedCulture=None)

    for lang in sorted(LANGUAGES):
        expected = dict(found=True, lang=lang, dir=("rtl" if lang in RTL else "ltr"),
                        mindMapUrl=map_url(lang, "100"))
        if lang == "fr":
            expected.update(name="Faux dilemme", labels=LABELS_FR)
        else:
            expected.update(name="False dilemma", labels=NON_FR,
                            children=[child("210", "Enfant B (sans langue)", lang)])
        scenarios.append(("langue-" + lang, {"culture": CULTURES[lang], "key": "100", "nodes": NODES},
                          expected))
    return scenarios


SCENARIOS = build_expectations()


def fixture(scenario):
    entities = []
    for item in scenario["nodes"]:
        fields = {}
        if item["pk"] is not None:
            fields["Pk"] = [{"langs": [], "text": item["pk"]}]
        for name, values in item["fields"].items():
            fields[name] = [{"langs": ([lang] if lang else []), "text": text} for lang, text in values]
        entities.append({"id": item["id"], "parent": item["parent"], "fields": fields})
    return {"culture": scenario["culture"], "key": scenario["key"], "entities": entities}


def compare(model, expected):
    """Les ecarts d'un modele rendu aux attendus du scenario (liste vide = conforme)."""
    bad = []
    for field, want in expected.items():
        if field == "children":
            got = [(item["key"], item["name"], item["url"]) if item else None
                   for item in model.get("children") or []]
            if got != want:
                bad.append("children = %r (attendu %r)" % (got, want))
        elif field == "parent":
            item = model.get("parent")
            got = (item["key"], item["name"], item["url"]) if item else None
            if got != want:
                bad.append("parent = %r (attendu %r)" % (got, want))
        elif field == "labels":
            got = model.get("labels") or {}
            if want == NON_FR:
                values = [got.get(key) for key in LABEL_KEYS]
                if any(not value for value in values):
                    bad.append("labels incomplets : %r" % (got,))
                elif set(values) == set(LABELS_FR.values()):
                    bad.append("labels restes en francais : %r" % (got,))
            else:
                for key in LABEL_KEYS:
                    if got.get(key) != want[key]:
                        bad.append("labels.%s = %r (attendu %r)" % (key, got.get(key), want[key]))
        else:
            if model.get(field) != want:
                bad.append("%s = %r (attendu %r)" % (field, model.get(field), want))
    return bad


PREAMBLE = "using System;\nusing System.Collections.Generic;\nusing System.Linq;\nusing ToSic.Eav.Data;\n"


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


def prepare(work):
    work.mkdir(parents=True, exist_ok=True)
    for name in ("Harness.csproj", "Stubs.cs", "Program.cs"):
        shutil.copyfile(str(HARNESS / name), str(work / name))
    (work / "global.json").write_text(GLOBAL_JSON, encoding="utf-8")


def compile_view(work, block, dotnet):
    """Ecrit le bloc de la vue et compile le banc. Rend (ok, message)."""
    with io.open(str(work / "ViewFunctions.cs"), "w", encoding="utf-8-sig", newline="\n") as handle:
        handle.write(PREAMBLE + block + "\n")
    started = time.time()
    proc = subprocess.run([dotnet, "build", str(work / "Harness.csproj"), "-c", "Debug", "-nologo",
                           "-v", "q", "-clp:NoSummary", "-nodeReuse:false",
                           "-p:UseSharedCompilation=false"],
                          cwd=str(work), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=420, env=dotnet_env())
    if proc.returncode != 0:
        tail = [line for line in ((proc.stdout or "") + (proc.stderr or "")).splitlines()
                if line.strip()][-6:]
        return False, "compilation du banc en echec : " + " | ".join(tail)
    return True, "%.1f s" % (time.time() - started)


def run_scenario(work, dotnet, scenario, tag):
    path = work / ("scenario-%s.json" % tag)
    with io.open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(fixture(scenario), handle, ensure_ascii=False)
    proc = subprocess.run([dotnet, str(work / "bin" / "Debug" / "net9.0" / "Harness.dll"), str(path)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=120, env=dotnet_env())
    if proc.returncode != 0:
        return None, "execution en echec (code %d) : %s" % (
            proc.returncode, ((proc.stderr or "") + (proc.stdout or "")).strip()[:300])
    try:
        return json.loads(proc.stdout), None
    except ValueError:
        return None, "sortie du banc illisible : %r" % (proc.stdout[:200],)


def measure(block, work, dotnet, tag, cache=None):
    """Compile le banc sur ce bloc et rend {scenario: modele}. cache : bloc -> resultats."""
    key = hash(block)
    if cache is not None and key in cache:
        return cache[key], None
    ok, message = compile_view(work, block, dotnet)
    if not ok:
        return None, message
    results = {}
    for name, scenario, _expected in SCENARIOS:
        model, error = run_scenario(work, dotnet, scenario, "%s-%s" % (tag, name))
        if error:
            return None, "%s : %s" % (name, error)
        results[name] = model
    if cache is not None:
        cache[key] = results
    return results, None


RUN_MUTANTS = [
    ("langue-ignoree",
     [("var lang = requested.Split('-')[0];", 'var lang = "fr";')],
     {"ar-rtl.lang", "fa-rtl.lang", "langue-ar.lang", "langue-zh.lang"}),
    ("lien-javascript-accepte",
     [('(link.StartsWith("http://", StringComparison.OrdinalIgnoreCase)',
       '(true || link.StartsWith("http://", StringComparison.OrdinalIgnoreCase)')],
     {"lien-javascript.link", "lien-javascript.linkState", "lien-data.link", "lien-data.linkState"}),
    ("cascade-sans-anglais",
     [('var cascade = new[] { lang, "en" };', "var cascade = new[] { lang };")],
     {"ar-repli-anglais.name", "ar-repli-anglais.description", "fr-enfant.example"}),
    ("direction-toujours-ltr",
     [('return lang == "ar" || lang == "fa";', "return false;")],
     {"ar-rtl.dir", "fa-rtl.dir", "langue-ar.dir", "langue-fa.dir"}),
    ("carte-figee-en-fr",
     [('var url = "/fallacies_" + lang + ".html";', 'var url = "/fallacies_fr.html";')],
     {"ar-rtl.mindMapUrl", "fa-rtl.mindMapUrl", "langue-ar.mindMapUrl"}),
    ("arbre-inverse",
     [('var parent = entity.Children(field: "Parent").FirstOrDefault();',
       'var parent = entity.Parents(field: "Parent").FirstOrDefault();'),
      ('foreach (var child in entity.Parents(field: "Parent"))',
       'foreach (var child in entity.Children(field: "Parent"))')],
     {"fr-enfant.parent", "fr-racine.children", "ar-rtl.children"}),
    ("lien-sans-cible-rendu",
     [('if (parentLink.Name != null && parentLink.Url != null) { page.Parent = parentLink; }',
       'if (parentLink.Name != null) { page.Parent = parentLink; }'),
      ('if (link == null || link.Name == null || link.Url == null) { continue; }',
       'if (link == null || link.Name == null) { continue; }')],
     {"melange-cle.children", "melange-cle-parent.parent"}),
]


def run_execution(text, work, dotnet, cache=None, mutants=True):
    """Rend (lignes, echecs, duree). Compare le rendu execute pour chaque scenario."""
    lines, failures = [], []
    block = extract_functions(code(text))
    if block is None:
        return lines, ["bloc @functions introuvable : aucun rendu n'est execute"], 0.0
    started = time.time()
    results, error = measure(block, work, dotnet, "sain", cache)
    if error:
        return lines, ["rendu : " + error], time.time() - started
    for name, _scenario, expected in SCENARIOS:
        for why in compare(results[name], expected):
            failures.append("%s : %s" % (name, why))
    lines.append("rendu execute : %d scenarios, %d attendus"
                 % (len(SCENARIOS), sum(len(scenario[2]) for scenario in SCENARIOS)))
    if mutants:
        for name, replacements, targets in RUN_MUTANTS:
            broken_text = code(text)
            for old, new in replacements:
                if old not in broken_text:
                    failures.append("mutant d'execution %s : motif a remplacer introuvable (%s)" % (name, old))
                    broken_text = None
                    break
                broken_text = broken_text.replace(old, new, 1)
            if broken_text is None:
                continue
            broken_block = extract_functions(broken_text)
            broken_results, broken_error = measure(broken_block, work, dotnet, name, cache)
            if broken_error:
                failures.append("mutant d'execution %s : %s" % (name, broken_error))
                continue
            hit_fields = set()
            for scenario, _scenario, expected in SCENARIOS:
                for why in compare(broken_results[scenario], expected):
                    field = why.split(" = ")[0].split(" ")[0]
                    hit_fields.add("%s.%s" % (scenario, field))
            if not (hit_fields & targets):
                failures.append("mutant d'execution %s : survit (aucun ecart sur %s ; vu %s)"
                                % (name, sorted(targets), sorted(hit_fields)[:6]))
    return lines, failures, time.time() - started


def render(model, title):
    head = "--- %s : culture demandee %r, langue %s, direction %s, cle %r (%s)" % (
        title, model.get("requestedCulture"), model.get("lang"), model.get("dir"),
        model.get("key"), model.get("keyKind"))
    out = [head]
    if not model.get("found"):
        out.append("    INTROUVABLE : " + (model.get("labels") or {}).get("notFound", ""))
        return out
    out.append("    titre       : %s" % (model.get("name") or "(aucun)"))
    out.append("    description : %s" % (model.get("description") or "(aucune)"))
    out.append("    exemple     : %s" % (model.get("example") or "(aucun)"))
    out.append("    lien        : %s (%s)" % (model.get("link") or "(aucun)", model.get("linkState")))
    parent = model.get("parent")
    out.append("    parent      : %s" % (("%s -> %s" % (parent["name"], parent["url"]))
                                        if parent else "(aucun)"))
    children = model.get("children") or []
    out.append("    enfants     : %s" % (", ".join("%s -> %s" % (item["name"], item["url"])
                                                   for item in children) or "(aucun)"))
    out.append("    carte       : %s (%s)" % (model.get("mindMapUrl"),
                                              (model.get("labels") or {}).get("mindMap")))
    return out


def verdict(text, explorer_text, work, dotnet, checks=TEXT_CHECKS, cache=None, mutants=True):
    lines, failures = [], []
    for name, why in run_text_checks(text, explorer_text, checks):
        failures.append("ECHEC %s : %s" % (name, why))
    if mutants:
        for why in run_text_mutants(text, explorer_text, checks):
            failures.append("ECHEC " + why)
    if dotnet is None:
        failures.append("ECHEC moteur : `dotnet` introuvable - le rendu n'est PAS prouve "
                        "(poser P23_70_DOTNET ou installer le SDK .NET 9)")
    else:
        exec_lines, exec_failures, seconds = run_execution(text, work, dotnet, cache, mutants)
        lines += exec_lines
        for why in exec_failures:
            failures.append("ECHEC rendu : " + why)
        lines.append("duree du rendu execute : %.1f s" % seconds)
    lines = failures + lines
    lines.append("%s : %d regles textuelles, %d mutants de texte, %d mutants d'execution"
                 % ("KO" if failures else "OK", len(checks),
                    len(TEXT_MUTANTS) if mutants else 0, len(RUN_MUTANTS) if mutants else 0))
    return lines, (1 if failures else 0)


def self_test(text, explorer_text, work, dotnet):
    """Controle inverse. Les comptes affiches sont les controles joues, jamais des constantes."""
    played, failures = 0, []
    cache = {}
    # 1. chaque regle TEXTUELLE aveuglee laisse survivre son mutant : le verdict doit rougir.
    for name, _ in TEXT_CHECKS:
        played += 1
        blinded = [(n, ((lambda _t, _e: None) if n == name else check)) for n, check in TEXT_CHECKS]
        findings = run_text_checks(text, explorer_text, blinded)
        if findings:
            failures.append("regle %s aveuglee : le controle sain rougit deja (%s)"
                            % (name, findings[0][1]))
            continue
        surviving = run_text_mutants(text, explorer_text, blinded)
        expected = ["mutant %s#%d : regles violees [] (attendu [%s])" % (rule, index, rule)
                    for index, (rule, _old, _new) in enumerate(TEXT_MUTANTS) if rule == name]
        if surviving != expected:
            failures.append("regle %s aveuglee : mutants survivants %s (attendu %s)"
                            % (name, surviving, expected))
    # 2. controle sain : le verdict complet doit etre vert.
    played += 1
    _lines, rc = verdict(text, explorer_text, work, dotnet, cache=cache)
    if rc != 0:
        failures.append("controle sain : code %d (attendu 0)" % rc)
    # 3. comparaison vivante : un attendu empoisonne rougit, et la sortie suit la fixture.
    played += 1
    block = extract_functions(code(text))
    results, error = measure(block, work, dotnet, "sonde", cache)
    if error:
        failures.append("sonde : %s" % error)
    else:
        if not compare(results["ar-rtl"], {"name": "Faux dilemme"}):
            failures.append("comparaison empoisonnee : un nom francais passe pour le rendu arabe")
        probe = {"culture": "fr-FR", "key": "100",
                 "nodes": [node(1, "100", Name=[("fr-FR", "SONDE 7f3a")])]}
        model, probe_error = run_scenario(work, dotnet, probe, "sonde-fixture")
        if probe_error or (model or {}).get("name") != "SONDE 7f3a":
            failures.append("sonde de fixture : la sortie ne suit pas l'entree (%r, %r)"
                            % (model, probe_error))
    # 4. moteur absent : le contrat ECHOUE, il ne verdit pas.
    played += 1
    _lines, rc = verdict(text, explorer_text, work, None)
    if rc != 1:
        failures.append("moteur absent : code %d (attendu 1)" % rc)
    # 5. bloc @functions absent : le contrat ECHOUE.
    played += 1
    _lines, rc = verdict(text.replace("@functions {", "// sans fonctions {", 1),
                         explorer_text, work, dotnet)
    if rc != 1:
        failures.append("bloc @functions retire : code %d (attendu 1)" % rc)
    # 6. le processus lui-meme sort en 1 sur une vue cassee (cassee dans son CODE : le
    #    premier App.Data["Fallacy"] du fichier est dans un commentaire).
    played += 1
    stripped = code(text)
    broken = stripped.replace('App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List', 1)
    if broken == stripped:
        failures.append("vue cassee : motif a remplacer introuvable")
    else:
        holder = pathlib.Path(tempfile.mkdtemp(prefix="p2370-casse-"))
        broken_view = holder / "broken.cshtml"
        broken_view.write_text(broken, encoding="utf-8")
        rc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(pathlib.Path(__file__).resolve()),
                             "--view", str(broken_view), "--work", str(work), "--no-mutants"],
                            capture_output=True).returncode
        if rc != 1:
            failures.append("processus sur la vue cassee : code %d (attendu 1)" % rc)
    # 7. le self-test a bien joue tous ses controles : un controle retire avec son compteur
    #    ne peut plus passer pour un self-test complet. Ici ont ete joues les regles textuelles
    #    et les controles 2 a 6 (le controle sain porte le numero 2 : il vient apres les regles).
    played += 1
    if played - 1 != len(TEXT_CHECKS) + 5:
        failures.append("avant ce controle, le self-test en a joue %d (attendu %d : une par regle textuelle + 5)"
                        % (played - 1, len(TEXT_CHECKS) + 5))
    # 8. le contrat n'a pas maigri : les comptes joues sont compares a des constantes
    #    ecrites une fois pour toutes, distinctes des listes qu'ils comptent.
    played += 1
    for label, counted, pinned in (
            ("regles textuelles", len(TEXT_CHECKS), 8),
            ("mutants de texte", len(TEXT_MUTANTS), 9),
            ("mutants d'execution", len(RUN_MUTANTS), 7),
            ("scenarios", len(SCENARIOS), 28),
            ("attendus", sum(len(scenario[2]) for scenario in SCENARIOS), 172)):
        if counted != pinned:
            failures.append("%s joues : %d (epingle : %d)" % (label, counted, pinned))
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
    view = VIEW
    if "--view" in argv:
        view = pathlib.Path(argv[argv.index("--view") + 1])
    if not view.is_file():
        print("vue introuvable : %s" % view)
        return 1
    if not (HARNESS / "Harness.csproj").is_file():
        print("banc introuvable : %s" % HARNESS)
        return 1
    text = io.open(str(view), encoding="utf-8").read()
    explorer_text = code(io.open(str(EXPLORER), encoding="utf-8").read()) if EXPLORER.is_file() else ""
    dotnet = dotnet_path()
    mutants = "--no-mutants" not in argv

    if "--work" in argv:
        work = pathlib.Path(argv[argv.index("--work") + 1])
        prepare(work)
        lines, rc = verdict(text, explorer_text, work, dotnet, mutants=mutants)
        print("\n".join(lines))
        return rc

    with tempfile.TemporaryDirectory(prefix="p2370-", ignore_cleanup_errors=True) as temporary:
        work = pathlib.Path(temporary)
        prepare(work)
        if "--self-test" in argv:
            return self_test(text, explorer_text, work, dotnet)
        cache = {}
        lines, rc = verdict(text, explorer_text, work, dotnet, cache=cache, mutants=mutants)
        print("\n".join(lines))
        block = extract_functions(code(text))
        if block is not None and dotnet is not None:
            results, error = measure(block, work, dotnet, "rendu", cache)
            if error is None:
                print("\nRENDU DU NOEUD FICTIF (modele de page, pas le balisage) :")
                print("\n".join(render(results["fr-racine"], "fr (ltr)")))
                print("\n".join(render(results["ar-rtl"], "ar (RTL)")))
                if "--render-out" in argv:
                    out = pathlib.Path(argv[argv.index("--render-out") + 1])
                    out.write_text("\n".join(render(results["fr-racine"], "fr (ltr)")
                                             + [""] + render(results["ar-rtl"], "ar (RTL)")) + "\n",
                                   encoding="utf-8")
        return rc


if __name__ == "__main__":
    sys.exit(main())
