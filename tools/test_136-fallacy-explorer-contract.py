#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la vue explorateur de sophismes (#136, grain P23-55) - stdlib, hors ligne.

    python tools/test_136-fallacy-explorer-contract.py
    python tools/test_136-fallacy-explorer-contract.py --self-test

Un mutant qui survit est un echec (code 1). `--self-test` est le controle inverse de
cette propriete : chaque regle aveuglee a son tour doit laisser le code a 1, et le processus
lui-meme doit sortir en 1 sur une vue cassee (il prend `--view <fichier>`).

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
  5. Le lien : aucun `href` sans garde non vide et prefixes http:// ou https://.
     Ce contrat textuel ne prouve pas le comportement du navigateur.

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
    # le marqueur doit servir : la clef est comparee au prefixe de la cascade (contre-revue po-2024)
    if "StartsWith(prefix" not in text:
        return "la cascade est declaree mais le prefixe n'est pas utilise"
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
    guard = ('if (!string.IsNullOrWhiteSpace(fallacy.Link) &&\n'
             '           (fallacy.Link.StartsWith("http://", StringComparison.OrdinalIgnoreCase) ||\n'
             '            fallacy.Link.StartsWith("https://", StringComparison.OrdinalIgnoreCase))) {')
    href = 'href="@fallacy.Link"'
    text = text.replace("\r\n", "\n")
    g = text.find(guard)
    if g < 0 or not re.match(r'\s*<a href="@fallacy\.Link"[^>]*>.*?</a>\s*}', text[g + len(guard):], re.S):
        return "le lien n'est pas directement garde par la validation http/https et la non-nullite"
    if text.count(href) != 1:
        return "la vue doit ecrire un seul lien externe garde"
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


def verdict(text, checks=CHECKS, bench_found=True):
    """(lignes, code de sortie). Un mutant qui survit est un ECHEC : le code le dit."""
    lines = []
    for name, why in ((n, f(code(text))) for n, f in checks):
        if why:
            lines.append("ECHEC %s : %s" % (name, why))
    lines += ["ECHEC " + line for line in mutants(text, checks)]
    if not bench_found:
        lines.append("ECHEC banc : introuvable %s" % BENCH)
    ko = bool(lines)
    lines.append("%s : %d regles, %d mutants" % ("KO" if ko else "OK", len(checks), 5))
    return lines, (1 if ko else 0)


def mutants(text, checks=CHECKS):
    """Un mutant par regle : il doit violer sa regle et aucune autre."""
    replace = {
        "source": ('App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List'),
        "attributs": ('loc(f, "Link")', 'loc(f, "path")'),
        "cascade": ('new[] { lang, "en" }', 'new[] { "en", lang }'),
        "langues": ('{ "fa", "بیشتر بدانید" }, ', ''),
        "lien": ('fallacy.Link.StartsWith("https://", StringComparison.OrdinalIgnoreCase)',
                 'fallacy.Link.StartsWith("javascript:", StringComparison.OrdinalIgnoreCase)'),
    }
    failures = []
    for name, (old, new) in replace.items():
        if old not in text:
            failures.append("mutant %s : motif a remplacer introuvable" % name)
            continue
        broken = [(n, why) for n, why in ((n, f(code(text.replace(old, new, 1)))) for n, f in checks) if why]
        names = [n for n, _ in broken]
        if names != [name]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (name, names, name))
    return failures


def self_test(text):
    """Controle inverse, en deux etages.

    Etage 1 (dans le processus) : une regle AVEUGLEE laisse survivre son mutant, et le verdict
    doit alors etre un echec. Etage 2 (sous-processus) : sur une vue CASSEE, le processus lui-meme
    doit sortir en 1 - un « return 0 » ou un « sys.exit(0) » ne doit pas passer (contre-revue po-2024).
    Les comptes affiches sont les comptes joues, jamais des constantes.
    """
    played, failures = 0, []
    for name, _ in CHECKS:
        played += 1
        blinded = [(n, (lambda _t: None) if n == name else f) for n, f in CHECKS]
        _, rc = verdict(text, blinded)
        if rc != 1:
            failures.append("regle %s aveuglee : le mutant survit sans faire echouer (code 0)" % name)
    played += 1
    _, rc = verdict(text)
    if rc != 0:
        failures.append("controle sain : code %d (attendu 0)" % rc)
    broken = text.replace('App.Data["Fallacy"]', 'App.Query["FallaciesFromCSV"].List', 1)
    if broken == text:
        failures.append("vue cassee : motif a remplacer introuvable")
    import subprocess, tempfile
    with tempfile.TemporaryDirectory(prefix="136-selftest-") as tmp:
        broken_view = pathlib.Path(tmp) / "broken.cshtml"
        broken_view.write_text(broken, encoding="utf-8")
        for label, target, want in (
            ("processus sur la vue saine", [str(VIEW)], 0),
            ("processus sur la vue cassee", ["--view", str(broken_view)], 1),
        ):
            played += 1
            rc = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(__file__).resolve()), *target],
                                capture_output=True).returncode
            if rc != want:
                failures.append("%s : code %d (attendu %d)" % (label, rc, want))
    for line in failures:
        print("SELF-TEST ECHEC " + line)
    print("self-test : %d controle(s), %d echec(s)" % (played, len(failures)))
    return 1 if failures else 0


def main():
    argv = sys.argv[1:]
    view = VIEW
    if "--view" in argv:
        view = pathlib.Path(argv[argv.index("--view") + 1])
    if not view.is_file():
        print("vue introuvable : %s" % view)
        return 1
    text = view.read_text(encoding="utf-8")
    lines, rc = verdict(text, CHECKS, BENCH.is_file())
    print("\n".join(lines))
    if "--self-test" in sys.argv[1:]:
        return self_test(text)
    return rc


if __name__ == "__main__":
    sys.exit(main())
