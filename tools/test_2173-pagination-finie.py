#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrat de la pagination finie de l app News5 (#2173, grain P23-74) - stdlib, hors ligne.

    python tools/test_2173-pagination-finie.py
    python tools/test_2173-pagination-finie.py --self-test
    python tools/test_2173-pagination-finie.py --view <fichier.cshtml>

Un mutant qui survit est un echec (code 1). `--self-test` est le controle inverse de
cette propriete : chaque regle aveuglee a son tour doit laisser survivre ses mutants,
et le processus lui-meme doit sortir en 1 sur une vue cassee (il prend `--view`).

CE QUI EST EPINGLE, ET SUR QUOI :

  * Defaut mesure sur la preprod le 06/12/2026 (lecture seule, avant correctif ; 12
    articles, 10 par page) : sur la derniere page le pager garde un lien "suivant" vers
    la page 3, et /actus?page=3 rend une page VIDE en 200, avec un lien vers la page 4 -
    sans fin. Sur la premiere page le "precedent" liait ?page=0.
  * Le pager de l app News5 est UNE vue, shared/_List Paging.cshtml, inclue par les 8
    vues de liste (bs4 et bs5) : la correction y est faite une seule fois.
  * Decisions retenues, et EVALUEES ici telles qu ecrites dans la vue :
      - au-dela de la derniere page (page demandee > nombre de pages, et > 1 : une
        liste vide garde une page 1 reelle), la vue declare 404 et demande que sa page
        ne soit pas remplacee par la page d erreur du serveur ;
      - sur cette page le pager montre les liens de la derniere page : aucun lien du
        pager ne mene a une page qui n existe pas ;
      - pas de lien "precedent" sur la premiere page ni "suivant" sur la derniere :
        l item desactive n est pas une ancre.

  Le contrat lit le TEXTE de la vue et EVALUE ses quatre decisions sur une matrice de
  (page demandee, nombre de pages). Il ne prouve ni que la vue compile, ni le statut
  HTTP reel sous DNN et IIS, ni que la production est deposee. L execution de la vue
  hors ligne est le role du banc docs/dnn/2173-p23-74-rendu-pagination-hors-ligne.ps1
  et de son autotest (meme dossier).

REGLES (6, au moins un mutant chacune) :
  1. suivant      : l ancre "suivant" est sous `@if (hasNext)`, sa branche sans lien n en
                    porte pas et rend un element `page-link`, et l item porte `disabled`
                    quand le lien est absent ; hasNext est vrai sur une page reelle qui a
                    une suivante et faux partout ailleurs (derniere page, au-dela).
  2. precedent    : symetrique pour l ancre "precedent" ; au-dela, le lien de la
                    derniere page est garde.
  3. au-dela      : le bloc `if (beyondLast)` pose 404 et TrySkipIisCustomErrors, aucun
                    autre statut n est pose ; beyondLast est vrai exactement au-dela.
  4. liens-reels  : au-dela, la page montree par le pager est la derniere ; les deux
                    liens precedent et suivant derivent de la page montree.
  5. numeros      : le pager reste reserve aux listes de plus d une page, la boucle va
                    de 1 au nombre de pages, la marque active suit la page demandee.
  6. portee       : les 8 vues de liste incluent le pager partage, une fois chacune.

  La branche sans lien des regles 1 et 2 se lit SUR CE QU ELLE REND : un commentaire
  Razor (`@* ... *@`) ou HTML (`<!-- ... -->`) n est pas une ancre, une branche vide ou
  reduite a un commentaire n est pas un bouton. La classe `disabled` de l item de chaque
  bouton est lue dans sa forme `@(hasNext ? "" : "disabled")`, une fois, collee a son
  `@if` : elle suit alors exactement l absence de lien, evaluee sur la matrice des pages.

TEMOIN EMBARQUE : la vue d origine, octets du blob 09c6e126 (avant correctif), dont
l empreinte est verifiee a chaque self-test. Pour la rejouer sans la tirer du module :

    git show "09c6e126:DNNPlatform/Portals/1/2sxc/News5/shared/_List Paging.cshtml" > <scratch>/avant.cshtml
    python tools/test_2173-pagination-finie.py --view <scratch>/avant.cshtml

Elle rougit sur les regles 1 a 4 ; les regles 5 et 6 restent vertes : leur texte n a
pas change.
"""
import hashlib
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
APP = REPO / "DNNPlatform" / "Portals" / "1" / "2sxc" / "News5"
PAGER = APP / "shared" / "_List Paging.cshtml"
LIST_NAMES = ("_List.cshtml", "_List Columns.cshtml", "_List Columns without images.cshtml",
              "_List archive.cshtml")
LISTS = [APP / theme / name for theme in ("bs4", "bs5") for name in LIST_NAMES]
INCLUDE = '@Html.Partial("../shared/_List Paging.cshtml")'

WITNESS_COMMIT = "09c6e126"
WITNESS_SHA256 = "8a1414fc6e0bd4f5049fcbdb64b7e3c79cd5b33d76635aab13551cd621d563ef"
# La vue d origine, avant correctif : les octets du blob (fins de ligne LF).
AVANT = '''@inherits Custom.Hybrid.Razor12
@using ToSic.Razor.Blade;
@{
  var pages = AsList(Data["Paging"]).FirstOrDefault();
  int pageNumber = (int)pages.PageNumber;
}

@if(pages.PageCount > 1) {
  <nav>
    <ul class="pagination justify-content-center">
      @* Show previous button *@
      <li class='page-item @(pageNumber == 1 ? "disabled" : "")'>
        <a class="page-link" href="@LinkToPageNumber(pageNumber - 1)">
          <span aria-hidden="true">&laquo;</span>
        </a>
      </li>

      @* Show button for every page *@
      @for (int i = 1; i <= pages.PageCount; i++) {
        <li class='page-item @(i == pageNumber ? "active" : "")'>
          <a class="page-link" href="@LinkToPageNumber(i)">@i</a>
        </li>
      }

      @* Show next button *@
      <li class='page-item @(pageNumber == pages.PageCount ? "disabled" : "")'>
        <a class="page-link" href="@LinkToPageNumber(pageNumber + 1)">
          <span aria-hidden="true">&raquo;</span>
        </a>
      </li>
    </ul>
  </nav>
}

@functions {
  /**
  * Generate a paging-link, preserving current category parameters
  */
  public dynamic LinkToPageNumber(int pageNumber){
    var filteredCategory = AsList(Data["Category"]).FirstOrDefault();

    var categoryParam = filteredCategory != null
      ? "category=" + filteredCategory.UrlKey + "&"
      : "";

    return Link.To(parameters: categoryParam + "page=" + pageNumber);
  }
}'''

DECISIONS = ("beyondLast", "shown", "hasPrevious", "hasNext")
COUNTS = (0, 1, 2, 7)                              # liste vide, une page, deux, sept
ASKED = (1, 2, 3, 6, 7, 8, 999999)                 # pages demandees jouees sur chacune


def load(path):
    """Le texte d une vue, ses fins de ligne ramenees a LF."""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def declarations(text):
    """{nom: expression} des quatre decisions du pager, chacune lue UNE fois.
    Absente, ou declaree deux fois : None."""
    found = {}
    for name in DECISIONS:
        exprs = re.findall(r"^[ \t]*(?:bool|int) " + name + r" = ([^;\n]+);[ \t]*$", text, re.M)
        found[name] = exprs[0].strip() if len(exprs) == 1 else None
    return found


def to_python(expr):
    """Une decision ecrite en C#, dans le sous-ensemble commun aux deux langues, en
    Python. Tout ce qui sort de ce sous-ensemble est refuse : une expression qu on ne
    saurait pas traduire ne s evalue pas, elle se declare illisible."""
    if not re.fullmatch(r"[\w\s?<>=!&|():+*/%-]+", expr):
        raise ValueError("hors du sous-ensemble evaluable")
    ternary = re.fullmatch(r"(.+?)\?(.+?):(.+)", expr)
    if ternary:
        expr = "(%s if %s else %s)" % (ternary.group(2).strip(), ternary.group(1).strip(),
                                       ternary.group(3).strip())
    return expr.replace("&&", " and ").replace("||", " or ")


def decide(dec, page, count):
    """{nom: valeur} des quatre decisions de la vue pour une page demandee et un nombre
    de pages, ou None si une declaration manque ou ne s evalue pas."""
    ns = {"pageNumber": page, "pageCount": count}
    try:
        for name in DECISIONS:
            value = eval(to_python(dec[name]), {"__builtins__": {}}, dict(ns))
            if isinstance(value, bool) != (name != "shown"):
                return None
            ns[name] = value
    except Exception:
        return None
    return ns


def evaluated(dec, name):
    """(valeurs, motif). `valeurs` : {cas: valeur} de la decision sur toute la matrice.
    `motif` : une declaration manque ou une expression ne s evalue pas."""
    if dec[name] is None:
        return None, "declaration %s absente ou en double" % name
    values = {}
    for count in COUNTS:
        for page in ASKED:
            ns = decide(dec, page, count)
            if ns is None:
                return None, "decision non evaluable (page %d, %d page(s))" % (page, count)
            values[(page, count)] = ns[name]
    return values, None


def beyond(page, count):
    """Oracle, independant de la vue : la page demandee est au-dela de la derniere."""
    return page > count and page > 1


def balanced_end(text, open_brace):
    """Index du `}` qui ferme l accolade ouverte a `open_brace`, ou None si le bloc n est
    pas equilibre. Les accolades sont comptees : un `} else {` IMBRIQUE ne peut pas passer
    pour la sortie du bloc.
    """
    depth = 0
    for i in range(open_brace, len(text)):
        char = text[i]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return i
    return None


ELSE_TAIL = re.compile(r"\s*else\s*\{")


def disabled_branch(text, name):
    """Le texte de la branche sans lien de `@if (name) { ... } else { ... }`, ou None si
    l ancre conditionnelle n est pas trouvee une fois, ou si elle n est pas suivie de SA
    branche `else`.

    L appariement se fait par equilibrage des accolades depuis l ancre, jamais en
    prenant le premier `} else {` venu : deux `@if` du meme fichier portent chacun le
    leur, et le premier d entre eux n appartient pas forcement a l ancre cherchee. Un
    appariement au premier venu laissait retirer le `else` du bouton precedent sans
    qu aucune regle ne rougisse - la regle lisait alors la branche sans lien du bouton
    SUIVANT, qui ne porte pas d ancre elle non plus, et rendait vert (contre-revue
    po-2024 du 06/12, constat F1, #2528).
    """
    marker = "@if (%s) {" % name
    if text.count(marker) != 1:
        return None
    at = text.index(marker)
    close = balanced_end(text, at + len(marker) - 1)
    if close is None:
        return None
    tail = ELSE_TAIL.match(text, close + 1)
    if not tail:
        return None
    end = balanced_end(text, tail.end() - 1)
    if end is None:
        return None
    return text[tail.end():end]


# Ce qu une branche donne a rendre : un commentaire Razor est retire par le serveur, un
# commentaire HTML n est pas un element pour le navigateur. Ni l un ni l autre n est une ancre.
RAZOR_COMMENT = re.compile(r"@\*.*?\*@", re.S)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def disabled_button(branch, which, page):
    """Motif si la branche sans lien n est pas un bouton sans lien, None si elle est saine.

    Deux defauts de la lecture precedente, releves par la contre-revue po-2024 du 06/12
    (#2528) : une branche `else` VIDE passait pour saine (pas d ancre, donc rien a dire -
    et la page perdait son bouton), et le texte brut etait lu : un `@* <a ...> *@` dans la
    branche la faisait rougir. Et la clause "la branche porte encore une ancre" n etait
    tenue par aucun mutant : sur la tete 8fa45a61, retiree, la suite restait verte
    (26 controles, 0 echec).
    """
    button = HTML_COMMENT.sub("", RAZOR_COMMENT.sub("", branch))
    if re.search(r"<a\b", button):
        return "la branche sans lien %s porte encore une ancre" % which
    if "page-link" not in button:
        return ("la branche sans lien %s ne rend aucun element `page-link` : %s perd son "
                "bouton" % (which, page))
    return None


def item_disabled(text, name, which):
    """Motif si l item du bouton ne porte pas `disabled` quand le lien est absent, None sinon.

    La forme attendue est lue UNE fois et COLLEE a son `@if`. Ce nit de la contre-revue
    po-2024 (06/12, #2528) n etait tenu par aucun instrument : retirer le conditionnel
    restait vert, ici comme dans les deux bancs PowerShell.
    """
    motif = re.compile(r"<li class='page-item @\(%s \? \"\" : \"disabled\"\)'>\s*@if \(%s\) \{"
                       % (name, name))
    if len(motif.findall(text)) != 1:
        return ("l item du bouton %s ne porte pas la classe `disabled` quand le lien est "
                "absent (attendu, une fois, colle a son `@if` : `@(%s ? \"\" : \"disabled\")`)"
                % (which, name))
    return None


def check_suivant(texts):
    if PAGER not in texts:
        return "vue du pager absente"
    text, dec = texts[PAGER], declarations(texts[PAGER])
    branch = disabled_branch(text, "hasNext")
    if branch is None:
        if "@if (hasNext) {" in text:
            return ("l ancre `@if (hasNext) { ... }` n est pas suivie de SA branche `else { ... }` : "
                    "la derniere page n a plus de bouton sans lien")
        if re.search(r'<a[^>]*href="@LinkToPageNumber\([^)]*\+\s*1\)">', text):
            return "un lien suivant est rendu sans garde : la derniere page en porte un"
        return "l ancre suivante n est pas sous `@if (hasNext) { ... } else { ... }`"
    why = disabled_button(branch, "suivant", "la derniere page")
    if why:
        return why
    why = item_disabled(text, "hasNext", "suivant")
    if why:
        return why
    values, err = evaluated(dec, "hasNext")
    if err:
        return err
    for page, count in sorted(values):
        if count < 2:
            continue    # liste vide ou d une seule page : le pager n est pas rendu, rien n y est a lier
        if values[(page, count)] != (page < count):
            if values[(page, count)]:
                return "un lien suivant est rendu sur la page %d d une liste de %d page(s)" % (page, count)
            return "la page reelle %d d une liste de %d page(s) n a plus de lien suivant" % (page, count)
    return None


def check_precedent(texts):
    if PAGER not in texts:
        return "vue du pager absente"
    text, dec = texts[PAGER], declarations(texts[PAGER])
    branch = disabled_branch(text, "hasPrevious")
    if branch is None:
        if "@if (hasPrevious) {" in text:
            return ("l ancre `@if (hasPrevious) { ... }` n est pas suivie de SA branche `else { ... }` : "
                    "la page 1 n a plus de bouton sans lien")
        if re.search(r'<a[^>]*href="@LinkToPageNumber\([^)]*-\s*1\)">', text):
            return "un lien precedent est rendu sans garde : la page 1 en porte un"
        return "l ancre precedente n est pas sous `@if (hasPrevious) { ... } else { ... }`"
    why = disabled_button(branch, "precedent", "la page 1")
    if why:
        return why
    why = item_disabled(text, "hasPrevious", "precedent")
    if why:
        return why
    values, err = evaluated(dec, "hasPrevious")
    if err:
        return err
    for page, count in sorted(values):
        if count < 2:
            continue    # liste vide ou d une seule page : le pager n est pas rendu, rien n y est a lier
        # sur plus d une page, tout ce qui n est pas la page 1 a un precedent - la page au-dela de
        # la derniere montre les liens de la derniere page, qui en a un
        if values[(page, count)] != (page > 1):
            if values[(page, count)]:
                return "un lien precedent est rendu sur la page 1 d une liste de %d page(s)" % count
            return "la page %d d une liste de %d page(s) n a plus de lien precedent" % (page, count)
    return None


BLOCK = re.compile(r"^[ \t]*if \(beyondLast\) \{[ \t]*\n((?:.*\n)*?)[ \t]*\}[ \t]*$", re.M)


def check_au_dela(texts):
    if PAGER not in texts:
        return "vue du pager absente"
    text, dec = texts[PAGER], declarations(texts[PAGER])
    blocks = BLOCK.findall(text)
    if len(blocks) != 1:
        return "le bloc `if (beyondLast) { ... }` n est pas present une seule fois (%d)" % len(blocks)
    if ".StatusCode = 404;" not in blocks[0]:
        return "la page au-dela de la derniere ne declare pas 404"
    if ".TrySkipIisCustomErrors = true;" not in blocks[0]:
        return "la vue ne demande pas a garder sa page plutot que la page d erreur du serveur"
    others = [m.group(1) for m in re.finditer(r"StatusCode = (\d+);", text) if m.group(1) != "404"]
    if others:
        return "un autre statut est pose dans la vue : %s" % ", ".join(others)
    values, err = evaluated(dec, "beyondLast")
    if err:
        return err
    for case in sorted(values):
        if values[case] != beyond(*case):
            page, count = case
            if values[case]:
                return "la page reelle %d d une liste de %d page(s) est declaree au-dela de la derniere" % (page, count)
            return "la page %d d une liste de %d page(s), au-dela de la derniere, n est pas reconnue" % (page, count)
    return None


def check_liens_reels(texts):
    if PAGER not in texts:
        return "vue du pager absente"
    text, dec = texts[PAGER], declarations(texts[PAGER])
    shown, err = evaluated(dec, "shown")
    if err:
        return err
    for case in sorted(shown):
        ns = decide(dec, *case)
        # la page montree suit ce que la VUE croit etre au-dela : un defaut de beyondLast
        # est vu par la regle au-dela, pas ici
        wanted = case[1] if ns["beyondLast"] else case[0]
        if ns["shown"] != wanted:
            return ("au-dela de la derniere page, le pager montre la page demandee (%d d une liste de "
                    "%d page(s)) au lieu de la derniere" % case)
    for motif in ('href="@LinkToPageNumber(shown - 1)"', 'href="@LinkToPageNumber(shown + 1)"'):
        if text.count(motif) != 1:
            return "un lien precedent ou suivant ne derive pas de la page montree (%s : %d fois)" % (
                motif, text.count(motif))
    return None


def check_numeros(texts):
    if PAGER not in texts:
        return "vue du pager absente"
    text = texts[PAGER]
    for motif, why in (
        ("@if(pages.PageCount > 1) {", "le pager n est plus reserve aux listes de plus d une page"),
        ("@for (int i = 1; i <= pages.PageCount; i++) {", "la boucle des numeros ne va plus de 1 au nombre de pages"),
        ('href="@LinkToPageNumber(i)">@i</a>', "un numero ne pointe plus vers sa propre page"),
        ('(i == pageNumber ? "active" : "")', "la marque active ne suit plus la seule page demandee"),
    ):
        if text.count(motif) != 1:
            return "%s (%d fois)" % (why, text.count(motif))
    return None


def check_portee(texts):
    missing = ["%s/%s" % (path.parent.name, path.name) for path in LISTS
               if texts.get(path, "").count(INCLUDE) != 1]
    if missing:
        return "vues de liste qui n incluent pas le pager partage une fois : %s" % ", ".join(missing)
    return None


CHECKS = [
    ("suivant", check_suivant),
    ("precedent", check_precedent),
    ("au-dela", check_au_dela),
    ("liens-reels", check_liens_reels),
    ("numeros", check_numeros),
    ("portee", check_portee),
]

# (regle, vue, motif, remplacement) : chaque mutant doit violer SA regle, et aucune autre.
MUTANTS = [
    ("suivant", PAGER, "bool hasNext = shown < pageCount;", "bool hasNext = shown <= pageCount;"),
    ("suivant", PAGER, "@if (hasNext) {", "@if (true) {"),
    # F1 de la contre-revue po-2024 (06/12) : le bouton suivant perd sa branche sans lien.
    # Un appariement au premier `} else {` venu lisait alors la branche du bouton PRECEDENT
    # (qui ne porte pas d ancre non plus) et rendait vert : ce mutant ne rougissait pas.
    ("suivant", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>',
     '        }\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>'),
    # Contre-revue po-2024 du delta (06/12) : une branche `else` VIDE restait verte, et la
    # clause "la branche sans lien ne porte pas d ancre" n etait tenue par aucun mutant.
    ("suivant", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>\n          </span>\n        }',
     '        } else {\n        }'),
    ("suivant", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>',
     '        } else {\n          <a class="page-link" href="#">ici</a>\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&raquo;</span>'),
    # Nit de la premiere contre-revue po-2024 (06/12) : retirer le conditionnel de la classe
    # `disabled` de l item restait vert, et aucun instrument ne le tenait. Deux sens, un par
    # bouton.
    ("suivant", PAGER, '@(hasNext ? "" : "disabled")', '@("")'),
    # B2 de la contre-revue du delta : un `@if ... } else {` IMBRIQUE dans la branche de
    # l ancre, et le `else` de l ancre retire. C est l equilibrage des accolades qui ferme
    # ce trou, pas la forme particuliere du mutant F1.
    ("suivant", PAGER,
     '        @if (hasNext) {\n          <a class="page-link" href="@LinkToPageNumber(shown + 1)">\n'
     '            <span aria-hidden="true">&raquo;</span>\n          </a>\n        } else {',
     '        @if (hasNext) {\n          @if (shown > 2) {\n            <span>avant</span>\n'
     '          } else {\n            <span>apres</span>\n          }\n'
     '          <a class="page-link" href="@LinkToPageNumber(shown + 1)">\n'
     '            <span aria-hidden="true">&raquo;</span>\n          </a>\n        }'),
    ("precedent", PAGER, "bool hasPrevious = shown > 1;", "bool hasPrevious = shown >= 1;"),
    ("precedent", PAGER, "@if (hasPrevious) {", "@if (true) {"),
    ("precedent", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>',
     '        }\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>'),
    ("precedent", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>\n          </span>\n        }',
     '        } else {\n        }'),
    ("precedent", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>',
     '        } else {\n          <a class="page-link" href="#">ici</a>\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&laquo;</span>'),
    ("precedent", PAGER, '@(hasPrevious ? "" : "disabled")', '@("disabled")'),
    ("au-dela", PAGER, "if (beyondLast) {", "if (false) {"),
    ("au-dela", PAGER, "httpResponse.TrySkipIisCustomErrors = true;",
     "httpResponse.TrySkipIisCustomErrors = false;"),
    ("au-dela", PAGER, "pageNumber > pageCount && pageNumber > 1;",
     "pageNumber >= pageCount && pageNumber > 1;"),
    ("liens-reels", PAGER, "int shown = beyondLast ? pageCount : pageNumber;", "int shown = pageNumber;"),
    ("liens-reels", PAGER, 'href="@LinkToPageNumber(shown - 1)"', 'href="@LinkToPageNumber(pageNumber - 1)"'),
    ("numeros", PAGER, "i <= pages.PageCount; i++", "i <= pages.PageCount + 1; i++"),
    ("numeros", PAGER, '(i == pageNumber ? "active" : "")', '(i <= pageNumber ? "active" : "")'),
    ("portee", APP / "bs5" / "_List.cshtml", INCLUDE, ""),
]
WITNESS_RED = ["suivant", "precedent", "au-dela", "liens-reels"]   # regles que la vue d origine rougit
WITNESS_GREEN = ["numeros", "portee"]                              # regles dont le texte n a pas change

# (regle, vue, motif, remplacement) : des variantes SAINES. Aucune regle ne doit les rougir -
# ce que le navigateur ne rend pas n est pas une ancre. Un lecteur du texte brut y voyait
# une ancre et refusait une vue correcte.
HEALTHY = [
    ("suivant", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>',
     '        } else {\n'
     '          @* pas de lien vers la page suivante : <a class="page-link"> n est pas rendu *@\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&raquo;</span>'),
    ("suivant", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&raquo;</span>',
     '        } else {\n          <!-- <a class="page-link" href="#">ici</a> -->\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&raquo;</span>'),
    ("precedent", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>',
     '        } else {\n'
     '          @* pas de lien vers la page precedente : <a class="page-link"> n est pas rendu *@\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&laquo;</span>'),
    ("precedent", PAGER,
     '        } else {\n          <span class="page-link">\n'
     '            <span aria-hidden="true">&laquo;</span>',
     '        } else {\n          <!-- <a class="page-link" href="#">ici</a> -->\n'
     '          <span class="page-link">\n            <span aria-hidden="true">&laquo;</span>'),
    # B1 de la contre-revue du delta : un `@if ... } else {` IMBRIQUE dans la branche de
    # l ancre du suivant, l ancre gardant SON `else`. La vue est correcte ; un lecteur qui
    # la rougit sur-refuse (un appariement au premier `}` suivant le faisait).
    ("suivant", PAGER,
     '        @if (hasNext) {\n          <a class="page-link" href="@LinkToPageNumber(shown + 1)">\n'
     '            <span aria-hidden="true">&raquo;</span>\n          </a>\n        } else {',
     '        @if (hasNext) {\n          @if (shown > 2) {\n            <span>avant</span>\n'
     '          } else {\n            <span>apres</span>\n          }\n'
     '          <a class="page-link" href="@LinkToPageNumber(shown + 1)">\n'
     '            <span aria-hidden="true">&raquo;</span>\n          </a>\n        } else {'),
]


def run(texts, checks=CHECKS):
    """(regle, motif) violees."""
    failures = []
    for name, fn in checks:
        why = fn(texts)
        if why:
            failures.append((name, why))
    return failures


def broken_of(texts, mutant):
    """Les memes vues, le mutant applique une fois ; None si son motif n y est pas."""
    _rule, target, old, new = mutant
    if target not in texts or old not in texts[target]:
        return None
    broken = dict(texts)
    broken[target] = texts[target].replace(old, new, 1)
    return broken


def mutants(texts, checks=CHECKS, solo=False):
    """Un mutant par regle au moins, applique aux vues saines : chacun doit violer SA
    regle, et aucune autre. Vue unique (--view) : pas de banc de mutants - la promesse
    d isolement n a de sens que sur une vue saine."""
    if solo or PAGER not in texts or any(path not in texts for path in LISTS):
        return []
    failures = []
    for rule, target, old, _new in MUTANTS:
        broken = broken_of(texts, (rule, target, old, _new))
        if broken is None:
            failures.append("mutant %s (%s) : motif a remplacer introuvable" % (rule, target.name))
            continue
        names = []
        for violated, _why in run(broken, checks):
            if violated not in names:
                names.append(violated)
        if names != [rule]:
            failures.append("mutant %s (%s) : regles violees %s (attendu [%s])" % (
                rule, target.name, names, rule))
    return failures


def verdict(texts, checks=CHECKS, solo=False):
    """(lignes, code de sortie). Un mutant qui survit est un ECHEC : le code le dit."""
    lines = []
    for name, why in run(texts, checks):
        lines.append("ECHEC %s : %s" % (name, why))
    for line in mutants(texts, checks, solo):
        lines.append("ECHEC " + line)
    ko = bool(lines)
    lines.append("%s : %d regles, %d mutants, %d vues%s" % (
        "KO" if ko else "OK", len(checks), 0 if solo else len(MUTANTS), len(texts),
        " (vue unique : banc de mutants non joue)" if solo else ""))
    return lines, (1 if ko else 0)


def self_test(texts):
    """Controle inverse, en cinq etages.

    Etage 1 (dans le processus) : une regle AVEUGLEE laisse survivre ses mutants, sans
    qu une autre regle les voie, et le verdict reste un echec. Etage 2 : le controle
    sain est vert. Etage 3 : des VARIANTES SAINES de la vue - un commentaire la ou un
    lecteur du texte brut voit une ancre - ne rougissent sous aucune regle. Etage 4 : le
    temoin embarque - la vue d origine, verifiee par son empreinte - rougit sur les regles
    attendues, et elles seules. Etage 5 (sous-processus) : sur une vue CASSEE, le processus
    lui-meme doit sortir en 1.
    Les comptes affiches sont les comptes joues, jamais des constantes.
    """
    played, failures = 0, []
    for name, _fn in CHECKS:
        blinded = [(n, (lambda _t: None) if n == name else f) for n, f in CHECKS]
        played += 1
        _, rc = verdict(texts, blinded)
        if rc != 1:
            failures.append("regle %s aveuglee : ses mutants survivent sans faire echouer (code %d)" % (name, rc))
        for mutant in MUTANTS:
            if mutant[0] != name:
                continue
            broken = broken_of(texts, mutant)
            played += 1
            if broken is not None and run(broken, blinded):
                failures.append("regle %s aveuglee : son mutant est encore vu (%s)" % (
                    name, [rule for rule, _why in run(broken, blinded)]))
    played += 1
    _, rc = verdict(texts)
    if rc != 0:
        failures.append("controle sain : code %d (attendu 0)" % rc)
    for rule, target, old, new in HEALTHY:
        played += 1
        variant = broken_of(texts, (rule, target, old, new))
        seen = ["motif a remplacer introuvable"] if variant is None else run(variant)
        if seen:
            failures.append("variante saine (%s) : regles rouges %s" % (rule, seen))
    played += 1
    digest = hashlib.sha256(AVANT.encode("utf-8")).hexdigest()
    if digest != WITNESS_SHA256:
        failures.append("temoin embarque : empreinte %s (attendue celle du blob %s)" % (digest, WITNESS_COMMIT))
    witness = dict(texts)
    witness[PAGER] = AVANT
    played += 1
    red = [rule for rule, _why in run(witness)]
    green = [name for name, _fn in CHECKS if name not in red]
    if red != WITNESS_RED or green != WITNESS_GREEN:
        failures.append("temoin embarque : regles rouges %s, vertes %s" % (red, green))
    import subprocess, tempfile
    base = texts[PAGER]
    broken_text = base.replace("@if (hasNext) {", "@if (true) {", 1)
    if broken_text == base:
        failures.append("vue cassee : motif a remplacer introuvable")
    with tempfile.TemporaryDirectory(prefix="2173-pagination-") as tmp:
        broken_view = pathlib.Path(tmp) / "broken.cshtml"
        broken_view.write_text(broken_text, encoding="utf-8")
        witness_view = pathlib.Path(tmp) / "avant.cshtml"
        witness_view.write_text(AVANT, encoding="utf-8")
        for label, target, want in (
            ("processus sur la vue saine", [], 0),
            ("processus sur la vue cassee", ["--view", str(broken_view)], 1),
            ("processus sur la vue d origine", ["--view", str(witness_view)], 1),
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
    missing_lists = [str(v) for v in LISTS if not v.is_file()]
    if missing_lists:
        print("vue(s) de liste introuvable(s) : %s" % ", ".join(missing_lists))
        return 1
    texts = {path: load(path) for path in LISTS}
    if "--view" in argv:
        view = pathlib.Path(argv[argv.index("--view") + 1])
        if not view.is_file():
            print("vue introuvable : %s" % view)
            return 1
        texts[PAGER] = load(view)
    else:
        if not PAGER.is_file():
            print("vue du pager introuvable : %s" % PAGER)
            return 1
        texts[PAGER] = load(PAGER)
    lines, rc = verdict(texts, solo="--view" in argv)
    print("\n".join(lines))
    if "--self-test" in argv:
        return self_test(texts)
    return rc


if __name__ == "__main__":
    sys.exit(main())
