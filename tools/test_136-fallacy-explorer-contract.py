#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la vue explorateur de sophismes (#136, grain P23-55) - stdlib, hors ligne.

    python tools/test_136-fallacy-explorer-contract.py

La vue `DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyExplorer_Root.cshtml` lit les
entites de l'application (`App.Data["Fallacy"]`) et non plus une requete sur CSV. Ce test
eprouve le TEXTE de la vue : il ne prouve ni qu'elle compile, ni qu'elle s'affiche. La
compilation a blanc hors ligne est `docs/dnn/136-compilation-vue-hors-ligne.ps1`.

CE QUI EST EPINGLE :
  1. La source : `App.Data["Fallacy"]`, aucune requete, aucun champ a suffixe de langue.
  2. Les attributs lus existent sur le type `Fallacy` mesure en preproduction le 30/11/2026
     (14 attributs), sauf `Link` seul, attendu de l'import multilingue - jamais recopies
     depuis l'ancienne vue (`text`, `desc`, `path`).
  3. La cascade : langue demandee, puis anglais, puis valeur sans langue, dans cet ordre.
  4. Les 8 langues : l'ensemble admis et les libelles du lien sont les memes 8 codes.
  5. Le lien : l'attribut `Link` n'existe pas sur l'import courant ; aucun `href` n'est
     ecrit sans la garde de nullite.

Chaque regle a son mutant : un texte qui la viole doit faire echouer cette regle seule.
"""
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
VIEW = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum" / "_FallacyExplorer_Root.cshtml"
BENCH = REPO / "docs" / "dnn" / "136-compilation-vue-hors-ligne.ps1"

# Mesure en lecture seule du type `Fallacy` (app 60, preprod, 30/11/2026) : 14 attributs.
MEASURED_ATTRIBUTES = frozenset([
    "Name", "Description", "Example", "Parent", "Order", "Original", "Difficulty",
    "Family", "Subfamily", "SubsubFamily", "Card", "Date", "Author", "Licence",
])
ABSENT_BY_DESIGN = frozenset(["Link"])
LANGUAGES = frozenset(["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"])


def code(text):
    """Le texte de la vue sans ses commentaires Razor (le contrat ne lit pas les commentaires)."""
    return re.sub(r"@\*.*?\*@", "", text, flags=re.S)


def read_attributes(text):
    return set(re.findall(r'\bloc\(\s*\w+\s*,\s*"([A-Za-z]+)"\s*\)', text))


def check_source(text):
    if 'App.Data["Fallacy"]' not in text:
        return "la vue ne lit pas App.Data[\"Fallacy\"]"
    for forbidden in ("App.Query", "FallaciesFromCSV", 'field + "_"'):
        if forbidden in text:
            return "la vue lit encore l'ancienne source : " + forbidden
    return None


def check_attributes(text):
    used = read_attributes(text)
    # `Link` est le seul attribut lu qui manque a l'import courant (mesure : absent des 14).
    unknown = sorted(used - MEASURED_ATTRIBUTES - ABSENT_BY_DESIGN)
    if unknown:
        return "attribut(s) absent(s) du type mesure : " + ", ".join(unknown)
    missing = sorted({"Name", "Description", "Link"} - used)
    if missing:
        return "attribut(s) attendu(s) non lu(s) : " + ", ".join(missing)
    return None


def check_cascade(text):
    marker = "var cascade = new[] { lang, \"en\" };"
    if marker not in text:
        return "la cascade n'est pas : langue demandee, puis anglais"
    loop = "foreach (var prefix in cascade)"
    tail = "if (languages == null || !languages.Any())"
    positions = [text.find(loop), text.find("return null;", text.find(loop) + 1), text.find(tail)]
    if 0 in positions or not positions[0] < positions[2] < positions[1]:
        return "la valeur sans langue n'est pas lue apres la cascade"
    return None


def check_languages(text):
    m = re.search(r"var supported = new HashSet<string> \{([^}]*)\}", text)
    if not m:
        return "ensemble de langues introuvable"
    supported = set(re.findall(r'"([a-z]{2})"', m.group(1)))
    m2 = re.search(r"var findOutMore = new Dictionary<string, string> \{(.*?)\n  \};", text, flags=re.S)
    labels = set(re.findall(r'\{\s*"([a-z]{2})"\s*,', m2.group(1))) if m2 else set()
    if supported != LANGUAGES:
        return "langues admises differentes des 8 : " + ",".join(sorted(supported))
    if labels != LANGUAGES:
        return "libelles du lien differents des 8 : " + ",".join(sorted(labels))
    return None


def check_link(text):
    guard = "if (!string.IsNullOrWhiteSpace(fallacy.Link))"
    href = 'href="@fallacy.Link"'
    if href not in text:
        return "la vue n'ecrit plus le lien externe"
    g = text.find(guard)
    if g < 0 or text.find(href) < g or text.find("</a>", g) - g > 400:
        return "un href est ecrit sans la garde de nullite sur Link"
    return None


CHECKS = [
    ("source", check_source),
    ("attributs", check_attributes),
    ("cascade", check_cascade),
    ("langues", check_languages),
    ("lien", check_link),
]


def run(text):
    """Rend la liste des (regle, motif) violees."""
    return [(name, why) for name, why in ((n, f(code(text))) for n, f in CHECKS) if why]


def mutants(text):
    """Un mutant par regle : il doit violer sa regle et aucune autre."""
    replace = {
        "source": ('App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List'),
        "attributs": ('loc(f, "Link")', 'loc(f, "path")'),
        "cascade": ('new[] { lang, "en" }', 'new[] { "en", lang }'),
        "langues": ('{ "fa", "بیشتر بدانید" }, ', ''),
        "lien": ('if (!string.IsNullOrWhiteSpace(fallacy.Link)) {', 'if (true) {'),
    }
    failures = []
    for name, (old, new) in replace.items():
        if old not in text:
            failures.append("mutant %s : motif a remplacer introuvable" % name)
            continue
        broken = run(text.replace(old, new, 1))
        names = [n for n, _ in broken]
        if names != [name]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (name, names, name))
    return failures


def main():
    if not VIEW.is_file():
        print("vue introuvable : %s" % VIEW)
        return 1
    text = VIEW.read_text(encoding="utf-8")
    bad = run(text)
    for name, why in bad:
        print("ECHEC %s : %s" % (name, why))
    for line in mutants(text):
        print("ECHEC " + line)
    if not BENCH.is_file():
        print("ECHEC banc : introuvable %s" % BENCH)
        bad = bad + [("banc", "introuvable")]
    print("%s : %d regles, %d mutants" % ("OK" if not bad else "KO", len(CHECKS), 5))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
