#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat du titre compose d'une page d'article (#2173, grain P23-64) - stdlib, hors ligne.

    python tools/test_2173-titre-page-articles.py
    python tools/test_2173-titre-page-articles.py --self-test

Un mutant qui survit est un echec (code 1). `--self-test` est le controle inverse de
cette propriete : chaque regle aveuglee a son tour doit laisser le code a 1, et le
processus lui-meme doit sortir en 1 sur une vue cassee (il prend `--view <fichier>`).

CE QUI EST EPINGLE, ET SUR QUOI :

  * Le skin 2shineBS5 compose le titre de la page avant le module : le controle
    `optimize-page-title.ascx` ecrit `Page.Title = "Actus | Argumentum"` (separateur
    " | ", `includePortalName = true`).
  * 2sxc `IPageService.SetTitle(valeur)` PREPEND `valeur` au titre deja compose :
    le resultat final est `valeur + "Actus | Argumentum"`. La convention des autres
    apps 2sxc du depot (Gallery7, Glossary3) est de passer une valeur terminee par
    " | " - le commentaire y est explicite : "will prepend to the existing title".
  * News5 ne le fait pas : la valeur passee s'arretait au titre de l'article, et le
    titre servi sur la production etait
    "03/11/2026 - Argumentum : du jeu de cartes au depot reproductibleActus | Argumentum"
    (mesure du 04/12/2026 sur https://www.argumentum.games/actus/details/...).

  Le contrat eprouve le TEXTE des trois vues de detail de l'app News5 (bs3, bs4, bs5),
  et EVALUE l'expression passee a `SetTitle` pour recomposer le titre final. Il ne
  prouve ni que la vue compile, ni que la production est deposee.

REGLES (3, un mutant chacune) :
  1. appel    : la vue appelle `page.SetTitle(...)` une fois, une expression non vide.
  2. date     : le titre commence par la date gregorienne courte de l'article, suivie
                de " - " (l'ordre mesure sur la production).
  3. jonction : au point de jonction entre le titre du module et le titre compose par
                le skin, un separateur " | " est present - sinon l'onglet colle au
                titre de l'article.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
APP = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "News5"
VIEWS = [APP / theme / "_Details.cshtml" for theme in ("bs3", "bs4", "bs5")]
SERVED_VIEW = APP / "bs5" / "_Details.cshtml"   # theme servi (mesure : bs5 x 12, bs4 x 0)

# Faits mesures sur la production le 04/12/2026 (lecture seule).
DATE_STR = "03/11/2026"                                     # DateShortGregorian de l'article
ARTICLE_TITLE = "Argumentum : du jeu de cartes au depot reproductible"  # sans accents (console)
EXISTING_TITLE = "Actus | Argumentum"                       # compose par optimize-page-title.ascx
SEPARATOR = " | "


class _Helpers(object):
    """Le helper 2sxc `DateShortGregorian` de la vue, borne a la date mesuree."""

    def DateShortGregorian(self, value):
        return DATE_STR


class _Article(object):
    Date = "2026-11-03"
    Title = ARTICLE_TITLE


def _namespace():
    helpers = _Helpers()
    return {"helpers": helpers, "newsHelpers": helpers, "article": _Article()}


def set_title_expr(text):
    """L'expression passee a `page.SetTitle(...)`, parenthese equilibree, ou None."""
    calls = text.count("page.SetTitle(")
    if calls != 1:
        return None
    start = text.find("page.SetTitle(") + len("page.SetTitle(")
    depth = 1
    i = start
    while i < len(text) and depth:
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
        i += 1
    if depth:
        return None
    return text[start:i - 1].strip()


def value_of(expr):
    """(valeur, erreur). L'expression est evaluee, pas lue : la regle porte sur le
    titre compose, pas sur la forme du source."""
    if expr is None:
        return None, None
    try:
        return eval(expr, {"__builtins__": {}}, _namespace()), None
    except Exception as exc:            # pragma: no cover - une expression illisible
        return None, "expression non evaluable : %s" % exc


def check_appel(text, expr):
    calls = text.count("page.SetTitle(")
    if calls != 1:
        return "la vue appelle page.SetTitle %d fois (attendu 1)" % calls
    if expr is None or not expr:
        return "l'appel a page.SetTitle ne porte aucune expression"
    return None


def check_date(text, expr):
    value, err = value_of(expr)
    if expr is None:
        return None                      # l'absence d'appel est deja un echec de la regle 1
    if err:
        return err
    if not value.startswith(DATE_STR + " - "):
        return "le titre ne commence pas par la date de l'article (%s - ) : %r" % (DATE_STR, value)
    return None


def check_jonction(text, expr):
    value, err = value_of(expr)
    if expr is None:
        return None
    if err:
        return err
    if SEPARATOR in value[-4:] or SEPARATOR in EXISTING_TITLE[:4]:
        return None
    return ("l'onglet colle le titre de l'article : pas de separateur a la jonction "
            "(titre compose : %r)" % (value + EXISTING_TITLE))


CHECKS = [
    ("appel", check_appel),
    ("date", check_date),
    ("jonction", check_jonction),
]

# Un mutant par regle, applique a la vue servie : il doit violer SA regle, et aucune
# autre. Les vues bs3/bs4 ne sont pas touchees : elles doivent rester vertes.
REPLACE = {
    "appel": ("page.SetTitle(helpers.DateShortGregorian(article.Date) + \" - \" + "
              "article.Title + \" | \");", ""),
    "date": ("helpers.DateShortGregorian(article.Date) + \" - \" + ", ""),
    "jonction": ("article.Title + \" | \"", "article.Title"),
}


def run(texts, checks=CHECKS):
    """(regle, vue, motif) violees, sur toutes les vues."""
    failures = []
    for path, text in texts.items():
        expr = set_title_expr(text)
        for name, fn in checks:
            why = fn(text, expr)
            if why:
                failures.append((name, path, why))
    return failures


def mutants(texts, checks=CHECKS):
    """Un mutant par regle, applique a la vue servie : il doit violer SA regle, et
    aucune autre. Les vues bs3/bs4 ne sont pas touchees : elles doivent rester vertes."""
    if SERVED_VIEW not in texts:
        return []                         # vue unique (--view) : pas de banc de mutants
    base = texts[SERVED_VIEW]
    failures = []
    for name, (old, new) in REPLACE.items():
        if old not in base:
            failures.append("mutant %s : motif a remplacer introuvable" % name)
            continue
        broken = dict(texts)
        broken[SERVED_VIEW] = base.replace(old, new, 1)
        names = []
        for rule, _path, _why in run(broken, checks):
            if rule not in names:
                names.append(rule)
        if names != [name]:
            failures.append("mutant %s : regles violees %s (attendu [%s])" % (name, names, name))
    return failures


def verdict(texts, checks=CHECKS):
    """(lignes, code de sortie). Un mutant qui survit est un ECHEC : le code le dit."""
    lines = []
    for name, path, why in run(texts, checks):
        lines.append("ECHEC %s [%s] : %s" % (name, path.name, why))
    for line in mutants(texts, checks):
        lines.append("ECHEC " + line)
    ko = bool(lines)
    lines.append("%s : %d regles, %d mutants, %d vues" % (
        "KO" if ko else "OK", len(checks), len(REPLACE), len(texts)))
    return lines, (1 if ko else 0)


def self_test(texts):
    """Controle inverse, en deux etages.

    Etage 1 (dans le processus) : une regle AVEUGLEE laisse survivre son mutant, et le
    verdict doit alors etre un echec. Etage 2 (sous-processus) : sur une vue CASSEE, le
    processus lui-meme doit sortir en 1 - un « return 0 » ne doit pas passer.
    Les comptes affiches sont les comptes joues, jamais des constantes.
    """
    played, failures = 0, []
    for name, _ in CHECKS:
        played += 1
        blinded = [(n, (lambda _t, _e: None) if n == name else f) for n, f in CHECKS]
        _, rc = verdict(texts, blinded)
        if rc != 1:
            failures.append("regle %s aveuglee : le mutant survit sans faire echouer (code %d)" % (name, rc))
    played += 1
    _, rc = verdict(texts)
    if rc != 0:
        failures.append("controle sain : code %d (attendu 0)" % rc)
    base = texts[SERVED_VIEW]
    broken_text = base.replace("article.Title + \" | \"", "article.Title", 1)
    if broken_text == base:
        failures.append("vue cassee : motif a remplacer introuvable")
    import subprocess, tempfile
    with tempfile.TemporaryDirectory(prefix="2173-selftest-") as tmp:
        broken_view = pathlib.Path(tmp) / "broken.cshtml"
        broken_view.write_text(broken_text, encoding="utf-8")
        for label, target, want in (
            ("processus sur la vue saine", [], 0),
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
    if "--view" in argv:
        view = pathlib.Path(argv[argv.index("--view") + 1])
        if not view.is_file():
            print("vue introuvable : %s" % view)
            return 1
        texts = {view: view.read_text(encoding="utf-8")}
    else:
        missing = [str(v) for v in VIEWS if not v.is_file()]
        if missing:
            print("vue(s) introuvable(s) : %s" % ", ".join(missing))
            return 1
        texts = {v: v.read_text(encoding="utf-8") for v in VIEWS}
    lines, rc = verdict(texts)
    print("\n".join(lines))
    if "--self-test" in argv:
        return self_test(texts)
    return rc


if __name__ == "__main__":
    sys.exit(main())
