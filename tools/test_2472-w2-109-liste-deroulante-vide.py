#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde du correctif W2-109 (#2472) - stdlib, hors ligne.

    python tools/test_2472-w2-109-liste-deroulante-vide.py

POURQUOI CE FICHIER EXISTE. W2-109 est un grain de la lane web2, issu du verdict
visuel d'ai-01 sur W2-100 (#2472, commentaire 8093168174) : sous le prix de la
fiche produit, une petite liste deroulante vide (`130_ddlmodelsel`) s'affiche.

CE QU'ELLE EST (mesure du 27/12, site servi `https://www.argumentum.games`) :
  - la fiche est rendue par `Portals/1/Themes/Bootstrap4/Default/ProductDisplayDetail.cshtml`
    (le rendu servi porte `col-4` et `img-fluid`, propres a cette copie ; la copie du
    module, `DesktopModules/.../Bootstrap4/Default/ProductDisplayDetail.cshtml`, porte
    `col-6` et n'est pas celle qui sort) ;
  - le bloc `<div class="models mt-3">` etait garde par `product.Models.Count >= 2` seul ;
  - le produit 130 (`NBrightBuy`, TypeCode PRD) porte 3 modeles (`KMZM3NUr` cout 34,
    `3kGFnTBg` 300, `nqIsIBvy` 25), tous `chkstockon = True`, `txtqtyremaining = 0`, sans
    `txtmodelname` ;
  - `NBrightBuyRazorTokens.ModelsDropDown` n'emet une `<option>` que si
    `NBrightBuyUtils.GetItemDisplay` rend un texte non vide, c'est-a-dire si
    `txtqtyremaining > 0` ou `chkstockon` faux ; ici aucun modele ne passe : le `<select>`
    sort avec zero option, sous un libelle « a partir de » venu du meme `Models.Count`.

LE CORRECTIF : le bloc n'est rendu que si `ModelsDropDown` a une option a offrir — au moins
un modele affichable selon la condition du helper lui-meme. Le selecteur reste en place
pour le jour ou un modele nomme et en stock existera ; il disparait tant qu'aucun ne l'est.
Seule la copie servie (Portals/1) est modifiee.

CE QUI EST ÉPINGLÉ :
  1. le `<div class="models mt-3">` de la copie servie est sous un `@if` qui exige
     `product.Models.Count >= 2` ET `product.Models.Any(...)` ;
  2. l'expression `Any` reprend exactement la condition de `GetItemDisplay` :
     `!chkstockon` OU `txtqtyremaining > 0` (ni `>= 0`, ni `txtqtyminstock`, ni
     `modelstatus`) ;
  3. `ModelsDropDown(` n'apparait qu'une fois dans le gabarit, dans ce bloc garde : aucune
     liste deroulante de modeles n'est rendue hors du garde.

CE QUI N'EST PAS ÉPINGLÉ : le rendu servi, ni la compilation Razor. Une pose peut casser
sans que ce test rougit : il faut le temoin navigateur sur `https://www.argumentum.games`
apres la pose (la sortie HTML du gabarit est gardee par le cache NBrightBuy du module).
"""
import pathlib
import re
import shutil
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent

GABARIT = pathlib.Path("DNNPlatform/Portals/1/Themes/Bootstrap4/Default/ProductDisplayDetail.cshtml")

BLOC = re.compile(
    r'@if\s*\((?P<cond>[^\n]+?)\)\s*\n\s*\{\s*\n\s*'
    r'<div class="models mt-3">@ModelsDropDown\(info, "class=\\"custom-select\\""\)</div>\s*\n\s*\}'
)

PREDICAT = (
    '!m.GetXmlPropertyBool("genxml/checkbox/chkstockon")'
    ' || m.GetXmlPropertyDouble("genxml/textbox/txtqtyremaining") > 0'
)


def _texte(root):
    return (root / GABARIT).read_text(encoding="utf-8").replace("\r\n", "\n")


def _condition(root):
    """La condition du @if qui garde le bloc des modeles, ou None."""
    trouve = BLOC.search(_texte(root))
    if not trouve:
        return None
    return trouve.group("cond").strip()


def garde_liste_sous_condition(root):
    """G1 : le bloc des modeles n'est rendu que si la liste a des options a offrir."""
    cond = _condition(root)
    if cond is None:
        return False, "le bloc <div class=\"models mt-3\"> n'est plus sous un @if lisible (%s)" % GABARIT
    if not re.search(r"@?product\.Models\.Count\s*>=\s*2\b", cond):
        return False, "la condition ne garde plus Models.Count >= 2 : %r" % cond[:120]
    if not re.search(r"product\.Models\.Any\s*\(", cond):
        return False, "la condition n'exige aucun modele affichable (Any absent) : %r" % cond[:120]
    return True, "bloc des modeles sous Count >= 2 ET Any(modele affichable)"


def garde_predicat_du_helper(root):
    """G2 : l'expression Any reprend la condition de GetItemDisplay, pas une autre."""
    cond = _condition(root)
    if cond is None:
        return False, "le bloc <div class=\"models mt-3\"> n'est plus sous un @if lisible"
    compact = re.sub(r"\s+", " ", cond)
    if PREDICAT not in compact:
        return False, ("la condition du garde ne reprend pas la condition de GetItemDisplay "
                       "(%s) : %r" % (PREDICAT, compact[:160]))
    for champ in ("txtqtyminstock", "modelstatus", "IsModelInStock"):
        if champ in compact:
            return False, "la condition lit %s, que GetItemDisplay ne lit pas : %r" % (champ, compact[:160])
    return True, "Any : !chkstockon || txtqtyremaining > 0, la condition de GetItemDisplay"


def garde_appel_unique_sous_garde(root):
    """G3 : un seul ModelsDropDown dans le gabarit, celui du bloc garde."""
    texte = _texte(root)
    nb = texte.count("ModelsDropDown(")
    if nb != 1:
        return False, "le gabarit porte %d appel(s) a ModelsDropDown( ; un seul est attendu, dans le bloc garde" % nb
    if not BLOC.search(texte):
        return False, "l'appel ModelsDropDown n'est plus dans le bloc <div class=\"models mt-3\"> garde"
    return True, "un seul ModelsDropDown, sous le garde"


GARDES = {
    "garde-liste-sous-condition": garde_liste_sous_condition,
    "garde-predicat-du-helper": garde_predicat_du_helper,
    "garde-appel-unique-sous-garde": garde_appel_unique_sous_garde,
}

# --- les controles inverses -------------------------------------------
#
# Chaque mutation reecrit le gabarit dans une copie jetable de l'arbre ; la garde
# nommee doit alors echouer.

MUTATIONS = {
    "garde-liste-sous-condition": (
        "@product.Models.Count >= 2 && product.Models.Any(",
        "@product.Models.Count >= 1 && product.Models.Any(",
    ),
    "garde-predicat-du-helper": (
        'txtqtyremaining") > 0',
        'txtqtyremaining") >= 0',
    ),
    "garde-appel-unique-sous-garde": (
        "@if (@product.Models.Count >= 2 && product.Models.Any(",
        '<div class="models">@ModelsDropDown(info)</div>\n                            @if (@product.Models.Count >= 2 && product.Models.Any(',
    ),
}

MUTATIONS_SUPPLEMENTAIRES = {
    "garde-predicat-du-helper": [
        ('!m.GetXmlPropertyBool("genxml/checkbox/chkstockon")', 'm.GetXmlPropertyBool("genxml/checkbox/chkstockon")'),
        ('GetXmlPropertyDouble("genxml/textbox/txtqtyremaining") > 0))',
         'GetXmlPropertyDouble("genxml/textbox/txtqtyminstock") > 0))'),
    ],
    "garde-liste-sous-condition": [
        (" && product.Models.Any(m => !m.GetXmlPropertyBool(\"genxml/checkbox/chkstockon\")"
         " || m.GetXmlPropertyDouble(\"genxml/textbox/txtqtyremaining\") > 0)", ""),
    ],
}


def _mutations():
    """Toutes les mutations nommees : la principale puis les supplementaires."""
    for garde, (avant, apres) in sorted(MUTATIONS.items()):
        yield garde, avant, apres
    for garde, paires in sorted(MUTATIONS_SUPPLEMENTAIRES.items()):
        for avant, apres in paires:
            yield garde, avant, apres


class TestW2109(unittest.TestCase):
    """Les gardes du correctif W2-109."""

    def test_chaque_garde_passe_sur_le_depot(self):
        for nom, garde in sorted(GARDES.items()):
            with self.subTest(garde=nom):
                ok, message = garde(REPO)
                self.assertTrue(ok, "%s : %s" % (nom, message))

    def test_chaque_controle_inverse_failit_sa_garde(self):
        for garde_nom, avant, apres in _mutations():
            with self.subTest(garde=garde_nom, avant=avant[:50]):
                garde = GARDES[garde_nom]
                with tempfile.TemporaryDirectory() as dossier:
                    tmp = pathlib.Path(dossier)
                    cible = tmp / GABARIT
                    cible.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(REPO / GABARIT, cible)
                    texte = cible.read_text(encoding="utf-8").replace("\r\n", "\n")
                    self.assertEqual(texte.count(avant), 1, "le motif a muter doit etre unique : %r" % avant[:60])
                    with open(cible, "w", encoding="utf-8", newline="\n") as flux:
                        flux.write(texte.replace(avant, apres, 1))
                    ok, message = garde(tmp)
                    self.assertFalse(ok, "%s n'a pas vu sa mutation (%r) : %s" % (garde_nom, avant[:60], message))

    def test_zz_chaque_mutation_est_couverte_par_une_garde_nommee(self):
        for garde_nom, _, _ in _mutations():
            self.assertIn(garde_nom, GARDES)
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))


if __name__ == "__main__":
    unittest.main()
