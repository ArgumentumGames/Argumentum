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
    `3kGFnTBg` 300, `nqIsIBvy` 25), tous `chkstockon = True`, `txtqtyremaining = 0`.
    Leur nom n'est pas sur la rangee PRD (`txtmodelname` y est vide) : il vit sur la
    rangee PRDLANG, et la fiche servie les nomme — « Argumentum V1 » (34 EUR),
    « Argumentum V1 lot de 10 » (300 EUR), « Argumentum V1 - sans envoi » (25 EUR),
    chacun avec « Pas de stock disponible » (mesure d'ai-01, 27/12 10:17Z, c.8117863669) ;
  - `NBrightBuyRazorTokens.ModelsDropDown` (DLL servi `NBrightBuy.dll` 4.1.11.0,
    decompilee) n'emet une `<option>` que si `NBrightBuyUtils.GetItemDisplay` rend un
    texte non vide ; les trois modeles sont hors stock : le `<select>` sort avec zero
    option, sous un libelle « a partir de » venu du meme `Models.Count`.

LE CORRECTIF (forme demandee par ai-01, c.8117781015) : garder sur le RESULTAT, pas sur
une copie de la regle du module. `ModelsDropDown` est appele une seule fois, dans le
bloc de code, quand `Models.Count >= 2` ; le `<div class="models mt-3">` n'est ecrit que
si le texte rendu contient `<option`. Il rend `IEncodedString` (mesure : signature de
`ModelsDropDown` dans la DLL servie, retour `new RawString(text)`) ; `ToEncodedString()`
donne le texte brut et `@listeModeles` l'ecrit sans l'echapper (`RawString.ToString()`
= `ToEncodedString()`). Seule la copie servie (Portals/1) est modifiee ; les deux autres
copies du gabarit (`DesktopModules/.../Bootstrap4/Default/`, `Themes/ClassicAjax/Default/`)
ne sont pas servies et restent telles quelles.

CE QUI EST EPINGLE :
  1. un seul appel a `ModelsDropDown(` dans le gabarit, dans le bloc `@{ }` qui calcule
     la variable rendue par le `<div class="models mt-3">` ;
  2. cet appel n'est fait que sous `product.Models.Count >= 2` (ternaire `... : null`) ;
  3. le `<div class="models mt-3">` n'est ecrit que sous `@if (var != null && var.ToEncodedString().Contains("<option"))` ;
  4. le garde ne recopie plus la regle du module : ni `Any(`, ni `chkstockon`, ni
     `txtqtyremaining`, ni `txtqtyminstock` dans l'appel ou dans la condition.

CE QUI N'EST PAS EPINGLE : le rendu servi, ni la compilation Razor. Une pose peut casser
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

AFFECTATION = re.compile(
    r"@\{\s*\n\s*var\s+(?P<var>\w+)\s*=\s*(?P<expr>[^\n]+?)\s*;\s*\n\s*\}"
)
BLOC = re.compile(
    r'@if\s*\((?P<cond>[^\n]+?)\)\s*\n\s*\{\s*\n\s*'
    r'<div class="models mt-3">@(?P<rendu>\w+)</div>\s*\n\s*\}'
)
RE_COMPTEUR = re.compile(
    r'@?product\.Models\.Count\s*>=\s*2\s*\?\s*ModelsDropDown\(\s*info\s*,\s*'
    r'"class=\\"custom-select\\""\s*\)\s*:\s*null'
)


def _texte(root):
    return (root / GABARIT).read_text(encoding="utf-8").replace("\r\n", "\n")


def _affectation(root):
    return AFFECTATION.search(_texte(root))


def _bloc(root):
    return BLOC.search(_texte(root))


def garde_appel_unique(root):
    """G1 : un seul ModelsDropDown(, dans l'affectation dont la variable est rendue."""
    texte = _texte(root)
    nb = texte.count("ModelsDropDown(")
    if nb != 1:
        return False, "le gabarit porte %d appel(s) a ModelsDropDown( ; un seul est attendu" % nb
    aff = _affectation(root)
    if not aff or "ModelsDropDown(" not in aff.group("expr"):
        return False, "l'appel ModelsDropDown n'est plus dans le bloc @{ } qui calcule la liste"
    bloc = _bloc(root)
    if not bloc:
        return False, "le bloc <div class=\"models mt-3\"> n'est plus lisible (%s)" % GABARIT
    if bloc.group("rendu") != aff.group("var"):
        return False, "le bloc rend @%s, l'affectation calcule %s" % (bloc.group("rendu"), aff.group("var"))
    return True, "un seul ModelsDropDown, dans l'affectation de %s, rendu par @%s" % (aff.group("var"), aff.group("var"))


def garde_compteur_minimum(root):
    """G2 : l'appel n'est fait que si product.Models.Count >= 2 (ternaire ... : null)."""
    aff = _affectation(root)
    if not aff:
        return False, "le bloc @{ } qui calcule la liste n'est plus lisible"
    expr = re.sub(r"\s+", " ", aff.group("expr")).strip()
    if not RE_COMPTEUR.search(expr):
        return False, ("l'appel ModelsDropDown n'est plus conditionne par product.Models.Count >= 2 "
                       "(ternaire `... : null`) : %r" % expr[:160])
    return True, "ModelsDropDown appele seulement si product.Models.Count >= 2"


def garde_bloc_sous_resultat(root):
    """G3 : le bloc n'est ecrit que si la liste rendue n'est pas nulle et contient <option."""
    aff = _affectation(root)
    bloc = _bloc(root)
    if not aff or not bloc:
        return False, "le bloc <div class=\"models mt-3\"> ou son affectation n'est plus lisible"
    var = aff.group("var")
    cond = bloc.group("cond").strip()
    if bloc.group("rendu") != var:
        return False, "le bloc rend @%s, l'affectation calcule %s" % (bloc.group("rendu"), var)
    if not re.search(r"\b%s\s*!=\s*null\b" % re.escape(var), cond):
        return False, "la condition ne teste plus %s != null : %r" % (var, cond[:160])
    if not re.search(r'\b%s\.ToEncodedString\(\)\.Contains\(\s*"<option"\s*\)' % re.escape(var), cond):
        return False, "la condition ne teste plus %s.ToEncodedString().Contains(\"<option\") : %r" % (var, cond[:160])
    return True, "bloc sous %s != null && %s.ToEncodedString().Contains(\"<option\")" % (var, var)


def garde_sans_copie_de_la_regle(root):
    """G4 : le garde ne recopie plus la regle du module (P2-1 de NanoClaw) : il garde sur le resultat."""
    aff = _affectation(root)
    bloc = _bloc(root)
    if not aff or not bloc:
        return False, "le garde de la liste n'est plus lisible"
    garde = aff.group("expr") + " " + bloc.group("cond")
    for motif in ("Any(", "chkstockon", "txtqtyremaining", "txtqtyminstock", "modelstatus", "IsModelInStock"):
        if motif in garde:
            return False, ("le garde lit %s : c'est une copie de la regle du module, "
                           "il doit garder sur le resultat (liste rendue, <option)" % motif)
    return True, "le garde ne lit que le resultat (%s, <option)" % aff.group("var")


GARDES = {
    "garde-appel-unique": garde_appel_unique,
    "garde-compteur-minimum": garde_compteur_minimum,
    "garde-bloc-sous-resultat": garde_bloc_sous_resultat,
    "garde-sans-copie-de-la-regle": garde_sans_copie_de_la_regle,
}

# --- les controles inverses -------------------------------------------
#
# Chaque mutation reecrit le gabarit dans une copie jetable de l'arbre ; la garde
# nommee doit alors echouer. Le motif mute doit etre unique dans le gabarit.

MUTATIONS = {
    "garde-appel-unique": [
        ('<div class="models mt-3">@listeModeles</div>',
         '<div class="models mt-3">@listeModeles</div>\n                            <div class="models">@ModelsDropDown(info)</div>'),
    ],
    "garde-compteur-minimum": [
        ("product.Models.Count >= 2 ?", "product.Models.Count >= 1 ?"),
        ('product.Models.Count >= 2 ? ModelsDropDown(info, "class=\\"custom-select\\"") : null;',
         'ModelsDropDown(info, "class=\\"custom-select\\"");'),
    ],
    "garde-bloc-sous-resultat": [
        ("listeModeles != null && ", ""),
        ('listeModeles.ToEncodedString().Contains("<option")', 'listeModeles.ToEncodedString().Contains("</option")'),
        ('@if (listeModeles != null && listeModeles.ToEncodedString().Contains("<option"))', "@if (true)"),
        ("listeModeles != null", "listeModeles == null"),
    ],
    "garde-sans-copie-de-la-regle": [
        ('listeModeles.ToEncodedString().Contains("<option")',
         'product.Models.Any(m => !m.GetXmlPropertyBool("genxml/checkbox/chkstockon"))'
         ' && listeModeles.ToEncodedString().Contains("<option")'),
        ('product.Models.Count >= 2 ?',
         'product.Models.Any(m => m.GetXmlPropertyDouble("genxml/textbox/txtqtyremaining") > 0) && product.Models.Count >= 2 ?'),
    ],
}


class TestW2109(unittest.TestCase):
    """Les gardes du correctif W2-109."""

    def test_chaque_garde_passe_sur_le_depot(self):
        for nom, garde in sorted(GARDES.items()):
            with self.subTest(garde=nom):
                ok, message = garde(REPO)
                self.assertTrue(ok, "%s : %s" % (nom, message))

    def test_chaque_controle_inverse_failit_sa_garde(self):
        for garde_nom, mutants in sorted(MUTATIONS.items()):
            garde = GARDES[garde_nom]
            for avant, apres in mutants:
                with self.subTest(garde=garde_nom, avant=avant[:50]):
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
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))
        for garde_nom, mutants in MUTATIONS.items():
            with self.subTest(garde=garde_nom):
                self.assertTrue(mutants)


if __name__ == "__main__":
    unittest.main()
