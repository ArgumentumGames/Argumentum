#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde du correctif W2-104 (#2472) - stdlib, hors ligne.

    python tools/test_2472-w2-104-debordement-fiche-produit.py

POURQUOI CE FICHIER EXISTE. W2-104 est un grain de la lane web2, mesure sur le
site servi (`https://www.argumentum.games`), le 26/12 : la fiche produit defilait
encore de 3 px en largeur sur telephone.

  - la peau `2shineBS5` (theme.min.css) pose `.row {--bs-gutter-x: 30px}` (marges
    negatives de 15 px) alors que `.container` garde Bootstrap 5 `1.5rem` (12 px
    de padding de chaque cote) ;
  - sous 576 px le conteneur occupe toute la largeur utile : la `.row` depasse donc
    de 3 px a droite (mesure a 390 px : `scrollWidth` 378 px pour une largeur utile
    de 375 px, `.row` de -3 a 378) ;
  - au-dela de 576 px le conteneur est centre et ses marges absorbent le debordement
    (`scrollWidth` == largeur utile a 576, 768, 992, 1200, 1400 et 1440 px) ; a
    partir de 1400 px le padding du conteneur passe a 45 px.

Le correctif (bootstrap4.css du theme NBrightBuy) donne a la `.row` de la fiche
produit, sous 576 px seulement, la gouttiere du conteneur (`--bs-gutter-x: 1.5rem`) :
les marges negatives egalent alors le padding du conteneur, la ligne occupe 0..375 px
et le contenu garde son alignement a 12 px (image a gauche 12, prix a droite 363).
Il retire le debordement, il ne le masque pas (aucun `overflow-x: hidden`).

CE QUI EST ÉPINGLÉ :
  1. `DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css` :
     sous `@media (max-width:575.98px)`, `.nbs .productdetail .row` prend
     `--bs-gutter-x: 1.5rem` ;
  2. la prémisse du correctif dans la peau servie
     `DNNPlatform/Portals/_default/Skins/2shineBS5/dist/theme.min.css` : `.row` porte
     `--bs-gutter-x: 30px` et `.container` porte `--bs-gutter-x: 1.5rem` (padding
     `calc(var(--bs-gutter-x)*.5)`) ; si la peau change de gouttiere, la garde le dit ;
  3. aucun `overflow-x` (ni `overflow: hidden`) sur un selecteur `productdetail` du
     theme : le debordement est corrige, pas masque.

CE QUI N'EST PAS ÉPINGLÉ : le rendu servi. Une pose peut casser sans que ce test
rouge : il faut le temoin navigateur sur `https://www.argumentum.games` apres la pose
(cache navigateur vide : le CSS est servi avec `Cache-Control: max-age=31536000`).
"""
import pathlib
import re
import shutil
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent

CSS = pathlib.Path("DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css")
PEAU = pathlib.Path("DNNPlatform/Portals/_default/Skins/2shineBS5/dist/theme.min.css")

# --- gardes, une par invariant -----------------------------------------


def _sans_commentaires(texte):
    return re.sub(r"/\*.*?\*/", "", texte, flags=re.S)


def _blocs_media(texte, condition="575.98px"):
    """Rend le corps de chaque bloc @media (max-width: <condition>) { ... }."""
    motif = re.compile(r"@media\s*\(\s*max-width\s*:\s*" + re.escape(condition) + r"\s*\)\s*\{")
    for trouve in motif.finditer(texte):
        i = trouve.end()
        profondeur = 1
        while i < len(texte) and profondeur:
            if texte[i] == "{":
                profondeur += 1
            elif texte[i] == "}":
                profondeur -= 1
            i += 1
        if profondeur == 0:
            yield texte[trouve.end():i - 1]


def garde_ligne_gouttiere_conteneur(root):
    """G1 : sous 576 px, la row de la fiche produit prend la gouttiere du conteneur."""
    texte = _sans_commentaires((root / CSS).read_text(encoding="utf-8"))
    for corps in _blocs_media(texte):
        if re.search(r"\.nbs\s+\.productdetail\s+\.row\s*\{[^}]*--bs-gutter-x\s*:\s*1\.5rem\s*;?[^}]*\}", corps):
            return True, "row de la fiche produit a la gouttiere du conteneur sous 576 px"
    return False, ("la row de la fiche produit garde --bs-gutter-x: 30px sous 576 px : "
                   "ses marges -15 px depassent le padding 12 px du conteneur de 3 px")


def garde_gouttiere_de_la_peau(root):
    """G2 : la premisse du correctif (gouttieres de la peau) n'a pas bouge."""
    texte = (root / PEAU).read_text(encoding="utf-8")
    row = re.search(r"\.row\s*\{[^}]*--bs-gutter-x\s*:\s*([^;]+);", texte)
    conteneur = re.search(r"\.container\s*,[^{]*\{[^}]*--bs-gutter-x\s*:\s*([^;]+);", texte)
    if not row or not conteneur:
        return False, "la peau ne declare plus la gouttiere de .row ou de .container"
    if row.group(1).strip() not in ("30px",):
        return False, "la peau donne desormais a .row --bs-gutter-x: %s (la premisse du correctif a change)" % row.group(1).strip()
    if conteneur.group(1).strip() != "1.5rem":
        return False, "la peau donne desormais a .container --bs-gutter-x: %s (la premisse du correctif a change)" % conteneur.group(1).strip()
    if "padding-right:calc(var(--bs-gutter-x)*.5)" not in texte:
        return False, "la peau ne garde plus le padding du conteneur a la moitie de la gouttiere"
    return True, ".row 30px / .container 1.5rem : premisse de la peau intacte"


def garde_sans_masquage(root):
    """G3 : le debordement n'est pas masque par overflow sur la fiche produit."""
    texte = _sans_commentaires((root / CSS).read_text(encoding="utf-8"))
    for regle in re.finditer(r"([^{}]+)\{([^}]*)\}", texte):
        selecteur, corps = regle.group(1), regle.group(2)
        if "productdetail" not in selecteur:
            continue
        if re.search(r"overflow(-x)?\s*:", corps):
            return False, "la fiche produit masque un debordement par overflow (%s)" % selecteur.strip()[:80]
    return True, "aucun overflow sur un selecteur productdetail du theme"


GARDES = {
    "garde-ligne-gouttiere-conteneur": garde_ligne_gouttiere_conteneur,
    "garde-gouttiere-de-la-peau": garde_gouttiere_de_la_peau,
    "garde-sans-masquage": garde_sans_masquage,
}

# --- les controles inverses -------------------------------------------
#
# Chaque mutation reecrit UN fichier dans une copie jetable de l'arbre ; la garde
# nommee doit alors echouer.

MUTATIONS = {
    "garde-ligne-gouttiere-conteneur": (
        CSS,
        "  .nbs .productdetail .row {--bs-gutter-x: 1.5rem;}",
        "  .nbs .productdetail .row {--bs-gutter-x: 30px;}",
    ),
    "garde-gouttiere-de-la-peau": (
        PEAU,
        ".row{--bs-gutter-x: 30px;",
        ".row{--bs-gutter-x: 1.5rem;",
    ),
    "garde-sans-masquage": (
        CSS,
        "/* W2-104 (#2472): the skin sets",
        ".nbs .productdetail {overflow-x: hidden;}\n/* W2-104 (#2472): the skin sets",
    ),
}


def _copie_des_fichiers(tmp):
    for relatif in (CSS, PEAU):
        cible = tmp / relatif
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relatif, cible)


class TestW2104(unittest.TestCase):
    """Les gardes du correctif W2-104."""

    def test_chaque_garde_passe_sur_le_depot(self):
        for nom, garde in sorted(GARDES.items()):
            with self.subTest(garde=nom):
                ok, message = garde(REPO)
                self.assertTrue(ok, "%s : %s" % (nom, message))

    def test_chaque_controle_inverse_failit_sa_garde(self):
        for nom, (relatif, avant, apres) in sorted(MUTATIONS.items()):
            with self.subTest(garde=nom):
                garde = GARDES[nom]
                with tempfile.TemporaryDirectory() as dossier:
                    tmp = pathlib.Path(dossier)
                    _copie_des_fichiers(tmp)
                    cible = tmp / relatif
                    texte = cible.read_text(encoding="utf-8")
                    self.assertIn(avant, texte, "le motif a muter est absent de %s" % relatif)
                    cible.write_text(texte.replace(avant, apres, 1), encoding="utf-8")
                    ok, message = garde(tmp)
                    self.assertFalse(ok, "%s n'a pas vu sa mutation : %s" % (nom, message))

    def test_zz_chaque_mutation_est_couverte_par_une_garde_nommee(self):
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))
        for nom, (relatif, avant, apres) in MUTATIONS.items():
            with self.subTest(garde=nom):
                self.assertIn(relatif, (CSS, PEAU))
                self.assertNotEqual(avant, apres)


if __name__ == "__main__":
    unittest.main()
