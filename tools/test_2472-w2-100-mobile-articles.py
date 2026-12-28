#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde du correctif W2-100 (#2472) - stdlib, hors ligne.

    python tools/test_2472-w2-100-mobile-articles.py

POURQUOI CE FICHIER EXISTE. W2-100 est un grain de la lane web2 : deux defauts
mesures sur le site servi (`https://www.argumentum.games`), le 25/12 :

  1. sur telephone (390 px), la fiche produit « Acheter le jeu » debordait de 27 px
     (le bouton « Retour » dans une colonne `col-3` de 33 px de contenu pour un bouton
     de 73 px) et le ruban « Pas de stock disponible » recouvrait le titre du produit
     (le ruban est en `position:absolute` alors qu'aucun ancetre de la fiche produit
     n'est positionne : il se posait sur le titre au lieu de l'image) ;
  2. sur les articles, l'agrandissement des images au clic echouait avec
     « Fancybox is not defined » : `turnOn` n'attendait que `window.appNews5`, alors que
     la bibliotheque fancybox arrive du CDN apres le script de l'app.

Ce test n'a pas besoin du site : il verifie que les DEUX fichiers corriges restent
corriges, et que le gabarit qui les rend ne bouge pas sous eux. Chaque garde a son
controle inverse (une mutation qui doit la faire echouer) : une garde qui ne sait pas
echouer ne prouve rien.

CE QUI EST ÉPINGLÉ :
  1. `DNNPlatform/Portals/1/2sxc/News5/bs5/_Assets.cshtml` : les attentes de `turnOn`
     contiennent `window.Fancybox` ET `window.appNews5` ;
  2. `DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css` :
     le bloc image de la fiche produit est positionne (l'ancre du ruban) ;
  3. le meme CSS : sur ecran etroit, la colonne du bouton « Retour » prend une ligne
     entiere ;
  4. `DNNPlatform/Portals/1/Themes/Bootstrap4/Default/ProductDisplayDetail.cshtml` :
     le bloc `flags` reste DANS le bloc `image` (l'ancre CSS suppose ce gabarit) et la
     colonne `col-3` du bouton « Retour » reste sous `.purchasing > .row` (le selecteur
     CSS suppose ce gabarit).

CE QUI N'EST PAS ÉPINGLÉ : le rendu servi. Une pose peut casser sans que ce test
rouge : il faut le temoin navigateur sur `https://www.argumentum.games` apres la pose
(le temoin reste hors du depot, il ne lit pas la base).

W2-103 (#2472) : ce banc retire les commentaires AVANT de lire (CSS `/* */`,
HTML `<!-- -->` et Razor `@* *@`) et verifie l'EMBOITEMENT du bloc `flags` dans
le bloc `image` par la profondeur des `<div>`, plus par la distance de
caracteres. Une garde qui lit le texte brut lit des blocs morts ; une garde qui
mesure une distance lit une coincidence.
"""
import pathlib
import re
import shutil
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent

ASSETS = pathlib.Path("DNNPlatform/Portals/1/2sxc/News5/bs5/_Assets.cshtml")
CSS = pathlib.Path("DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css")
GABARIT = pathlib.Path("DNNPlatform/Portals/1/Themes/Bootstrap4/Default/ProductDisplayDetail.cshtml")

# --- les cinq gardes, une par fichier --------------------------------
#
# Chaque garde lit UN fichier et rend (ok, message). Elles prennent la racine en
# argument pour que le controle inverse puisse les eprouver sur une copie mutee.


_RE_COMMENTAIRE_CSS = re.compile(r"/\*.*?\*/", re.S)
_RE_COMMENTAIRE_HTML = re.compile(r"<!--.*?-->", re.S)
_RE_COMMENTAIRE_RAZOR = re.compile(r"@\*.*?\*@", re.S)


def _sans_commentaires(texte):
    """Retire les commentaires CSS (`/* */`), HTML (`<!-- -->`) et Razor (`@* *@`).

    Un commentaire ne produit rien : le navigateur ne le rend pas. Le lire
    comme du balisage fait croire qu'un bloc existe (garde qui passe a tort)
    ou qu'un bloc n'existe pas (garde qui rougit a tort).

    L'HTML d'abord : un commentaire HTML peut contenir `/*` ou `@*`, que les
    deux autres passages couperaient. Le Razor ensuite : un commentaire Razor
    peut contenir `/*`, que le passage CSS couperait en laissant un `*@`
    orphelin. Les trois syntaxes ne se chevauchent dans aucun des trois
    fichiers lus (mesure : CSS 31 `/* */` et 0 `<!--` ; gabarit 13 `<!-- -->`
    et 1 `@* *@` ; `_Assets.cshtml` 1 `@* *@`).
    """
    texte = _RE_COMMENTAIRE_HTML.sub(" ", texte)
    texte = _RE_COMMENTAIRE_RAZOR.sub(" ", texte)
    return _RE_COMMENTAIRE_CSS.sub(" ", texte)


def _texte(root, relatif):
    """Lit un fichier SANS ses commentaires : c'est la seule lecture utile ici."""
    return _sans_commentaires((root / relatif).read_text(encoding="utf-8"))


def garde_attente_fancybox(root):
    """G1 : turnOn attend le global fancybox (charge par le CDN) et appNews5."""
    texte = _texte(root, ASSETS)
    trouve = re.search(r'"await"\s*:\s*\[([^\]]*)\]', texte)
    if not trouve:
        return False, "aucune liste d'attente dans le turn-on"
    attentes = re.findall(r'"([^"]+)"', trouve.group(1))
    if "window.Fancybox" not in attentes:
        return False, "turnOn n'attend pas window.Fancybox : l'erreur « Fancybox is not defined » revient"
    if "window.appNews5" not in attentes:
        return False, "turnOn n'attend plus window.appNews5"
    return True, "attentes = %s" % (attentes,)


def garde_ruban_ancre_image(root):
    """G2 : le bloc image de la fiche produit est positionne (ancre du ruban)."""
    texte = _texte(root, CSS)
    motif = re.compile(r"\.nbs\s+\.productdetail\s+\.image\s*\{[^}]*position\s*:\s*relative", re.S)
    if not motif.search(texte):
        return False, "le bloc .image de la fiche produit n'est pas positionne : le ruban retombe sur le titre"
    return True, "ancre du ruban presente"


def garde_retour_ligne_entiere(root):
    """G3 : sur ecran etroit, la colonne du bouton « Retour » prend une ligne entiere."""
    texte = _texte(root, CSS)
    media = re.findall(r"@media[^{]*\{", texte)
    if not media:
        return False, "aucune requete de media dans le CSS du theme"
    for bloc in re.finditer(r"@media\s*\(max-width\s*:\s*575\.98px\)\s*\{(.*?)\n\}", texte, re.S):
        corps = bloc.group(1)
        if re.search(r"\.purchasing\s*>\s*\.row\s*>\s*\.col-3\s*\{[^}]*width\s*:\s*100%", corps, re.S):
            return True, "colonne du bouton Retour a 100% sur ecran etroit"
    return False, "la colonne du bouton « Retour » deborde toujours sur telephone"


def _divs_imbriques(texte):
    """Balises `<div>` ouvrantes du texte : (position, profondeur, classes).

    La profondeur est le nombre de `<div>` encore ouverts au moment de la
    balise : une balise imbriquee dans une autre a une profondeur SUPERIEURE,
    `</div>` referme le dernier ouvert. Les classes sont donnees en jetons
    (`class="noimage"` ne contient pas le jeton `image`).
    """
    pile = []
    sortie = []
    for m in re.finditer(r"<(/?)div\b([^>]*)>", texte, re.I):
        if m.group(1):
            if pile:
                pile.pop()
            continue
        classes = []
        cm = re.search(r'class\s*=\s*"([^"]*)"', m.group(2))
        if cm:
            classes = cm.group(1).split()
        sortie.append((m.start(), len(pile), classes))
        pile.append(m.start())
    return sortie


def _premier_div(divs, jeton):
    """Premier `<div>` dont les classes contiennent le jeton : (position, prof)."""
    for position, profondeur, classes in divs:
        if jeton in classes:
            return position, profondeur
    return None


def garde_ruban_dans_le_bloc_image(root):
    """G4 : le bloc flags est IMBRIQUE dans le bloc image (l'ancre CSS le suppose).

    L'ancrage se verifie par la structure, pas par la distance : le bloc
    `flags` doit s'ouvrir a l'interieur du bloc `image` (profondeur
    superieure). Une distance de caracteres ne dit rien de l'emboitement.
    """
    texte = _texte(root, GABARIT)
    divs = _divs_imbriques(texte)
    image = _premier_div(divs, "image")
    if image is None:
        return False, "le gabarit ne contient plus de bloc image"
    flags = _premier_div(divs, "flags")
    if flags is None:
        return False, "le gabarit ne contient plus de bloc flags"
    if flags[0] <= image[0]:
        return False, "le bloc flags precede le bloc image : l'ancrage CSS ne peut plus s'appliquer"
    if flags[1] <= image[1]:
        return False, "le bloc flags a quitte le bloc image : l'ancre CSS ne s'y applique plus"
    return True, "flags imbrique dans image (profondeur %d > %d)" % (flags[1], image[1])


def garde_colonne_retour_du_gabarit(root):
    """G5 : le gabarit garde la colonne col-3 du bouton « Retour » sous .purchasing."""
    texte = _texte(root, GABARIT)
    if not re.search(r'class="purchasing[^"]*"[\s\S]{0,2000}?class="row"[\s\S]{0,600}?class="col-3"', texte):
        return False, "la colonne col-3 du bouton « Retour » n'est plus sous .purchasing > .row"
    if 'class="text-right return"' not in texte:
        return False, "le bouton « Retour » a disparu du gabarit"
    return True, "colonne du bouton Retour intacte"


GARDES = {
    "garde-attente-fancybox": garde_attente_fancybox,
    "garde-ruban-ancre-image": garde_ruban_ancre_image,
    "garde-retour-ligne-entiere": garde_retour_ligne_entiere,
    "garde-ruban-dans-le-bloc-image": garde_ruban_dans_le_bloc_image,
    "garde-colonne-retour-du-gabarit": garde_colonne_retour_du_gabarit,
}

# --- les controles inverses -------------------------------------------
#
# Chaque mutation reecrit UN fichier dans une copie jetable de l'arbre ; la garde
# nommee doit alors echouer. Une mutation qui laisse passer sa garde prouve que
# la garde ne regarde pas ce qu'elle pretend regarder.


def _copie_des_fichiers(tmp):
    for relatif in (ASSETS, CSS, GABARIT):
        cible = tmp / relatif
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relatif, cible)


MUTATIONS = {
    "garde-attente-fancybox": (ASSETS, '"window.appNews5", "window.Fancybox"', '"window.appNews5"'),
    "garde-ruban-ancre-image": (CSS, ".nbs .productdetail .image {position:relative;}", ".nbs .productdetail .image {position:static;}"),
    "garde-retour-ligne-entiere": (CSS, ".nbs .productdetail .purchasing > .row > .col-3 {width:100%;}", ".nbs .productdetail .purchasing > .row > .col-3 {width:25%;}"),
    "garde-ruban-dans-le-bloc-image": (GABARIT, '<div class="flags">', '</div>\n                            <div class="flags">'),
    "garde-colonne-retour-du-gabarit": (GABARIT, 'class="col-3"', 'class="col-4"'),
}


class TestW2100(unittest.TestCase):
    """Les cinq gardes du correctif W2-100, et leur lecture sans commentaires."""

    def test_chaque_garde_passe_sur_le_depot(self):
        for nom, garde in sorted(GARDES.items()):
            with self.subTest(garde=nom):
                ok, message = garde(REPO)
                self.assertTrue(ok, "%s : %s" % (nom, message))

    def test_chaque_controle_inverse_failit_sa_garde(self):
        """La mutation de chaque garde doit la faire echouer."""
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

    def test_les_commentaires_ne_font_pas_illusion(self):
        """Un commentaire est du code mort : il ne valide ni n'invalide une garde.

        Six situations, deux directions :
          - la regle REELLE commentee => la garde doit rougir (elle ne doit pas
            valider une regle qui n'est plus lue par le navigateur) ;
          - un faux bloc COMMENTE devant le vrai => la garde doit rester verte
            (le commentaire ne produit aucun bloc).
        """
        # A : l'ancre du ruban, commentee => G2 doit rougir.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / CSS
            texte = cible.read_text(encoding="utf-8")
            avant = ".nbs .productdetail .image {position:relative;}"
            self.assertIn(avant, texte, "la regle de l'ancre est absente de %s" % CSS)
            cible.write_text(texte.replace(avant, "/* %s */" % avant, 1), encoding="utf-8")
            ok, message = garde_ruban_ancre_image(tmp)
            self.assertFalse(ok, "une regle CSS commentee a suffi a valider l'ancre : %s" % message)

        # B : la colonne du bouton Retour, commentee => G3 doit rougir.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / CSS
            texte = cible.read_text(encoding="utf-8")
            avant = ".nbs .productdetail .purchasing > .row > .col-3 {width:100%;}"
            self.assertIn(avant, texte, "la regle de la colonne du bouton est absente de %s" % CSS)
            cible.write_text(texte.replace(avant, "/* %s */" % avant, 1), encoding="utf-8")
            ok, message = garde_retour_ligne_entiere(tmp)
            self.assertFalse(ok, "une regle CSS commentee a suffi a valider la colonne : %s" % message)

        # C : la liste d'attente de fancybox, commentee => G1 doit rougir.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / ASSETS
            texte = cible.read_text(encoding="utf-8")
            avant = '"await": ["window.appNews5", "window.Fancybox"],'
            self.assertIn(avant, texte, "la liste d'attente est absente de %s" % ASSETS)
            commentaire = '@* "await": ["window.appNews5", "window.Fancybox"] *@\n'
            cible.write_text(commentaire + texte.replace(avant, "", 1), encoding="utf-8")
            ok, message = garde_attente_fancybox(tmp)
            self.assertFalse(ok, "une liste d'attente commentee a suffi a valider le turn-on : %s" % message)

        # D : un faux bloc flags COMMENTE devant le vrai => G4 doit rester verte.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            avant = '<div class="image">'
            self.assertIn(avant, texte, "le bloc image est absent de %s" % GABARIT)
            faux = "@* <div class=\"flags\">faux</div> *@\n"
            cible.write_text(texte.replace(avant, faux + avant, 1), encoding="utf-8")
            ok, message = garde_ruban_dans_le_bloc_image(tmp)
            self.assertTrue(ok, "un bloc flags commente a change le verdict de l'ancrage : %s" % message)

        # E : un faux bloc flags COMMENTE EN HTML devant le vrai => G4 reste verte.
        #     Le gabarit se sert de `<!-- -->` pour ses notes de balisage (13
        #     occurrences) : sans ce passage, un bloc commente y serait lu comme
        #     du balisage et la garde rougirait a tort.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            avant = '<div class="image">'
            self.assertIn(avant, texte, "le bloc image est absent de %s" % GABARIT)
            faux = "<!-- <div class=\"flags\">faux</div> -->\n"
            cible.write_text(texte.replace(avant, faux + avant, 1), encoding="utf-8")
            ok, message = garde_ruban_dans_le_bloc_image(tmp)
            self.assertTrue(ok, "un bloc flags commente en HTML a change le verdict de l'ancrage : %s" % message)

        # F : un `</div>` commente en HTML ne doit pas decaler les profondeurs.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            reference = garde_ruban_dans_le_bloc_image(tmp)
            self.assertTrue(reference[0], reference[1])
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            avant = '<div class="image">'
            self.assertIn(avant, texte, "le bloc image est absent de %s" % GABARIT)
            cible.write_text(texte.replace(avant, "<!-- </div> -->\n" + avant, 1), encoding="utf-8")
            ok, message = garde_ruban_dans_le_bloc_image(tmp)
            self.assertTrue(ok, "un </div> commente a fait rougir l'ancrage : %s" % message)
            self.assertEqual(message, reference[1],
                             "un </div> commente a decale les profondeurs : %s" % message)

    def test_zz_chaque_mutation_est_couverte_par_une_garde_nommee(self):
        """Chaque mutation doit viser une garde existante, et chaque garde une mutation."""
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))
        for nom, (relatif, avant, apres) in MUTATIONS.items():
            with self.subTest(gararde=nom):
                self.assertIn(relatif, (ASSETS, CSS, GABARIT))
                self.assertNotEqual(avant, apres)


if __name__ == "__main__":
    unittest.main()
