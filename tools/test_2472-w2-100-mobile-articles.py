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
     le bloc `flags` de la fiche a pour ANCETRE le bloc `image` (l'ancre CSS suppose ce
     gabarit) et la colonne `col-3` du bouton « Retour » reste l'ENFANT DIRECT de la
     chaine `.purchasing > .row > .col-3` (le selecteur CSS suppose ce gabarit).

CE QUI N'EST PAS ÉPINGLÉ : le rendu servi. Une pose peut casser sans que ce test
rouge : il faut le temoin navigateur sur `https://www.argumentum.games` apres la pose
(le temoin reste hors du depot, il ne lit pas la base).

W2-103 (#2472) : ce banc retire les commentaires AVANT de lire (CSS `/* */`,
HTML `<!-- -->` et Razor `@* *@`) et verifie l'EMBOITEMENT des blocs par la
STRUCTURE des `<div>` : le bloc `flags` dans le bloc `image`, le bouton
« Retour » dans la chaine `col-3` > `row` > `purchasing` (par l'ENFANT DIRECT,
comme le selecteur CSS). Une garde qui lit le texte brut lit des blocs morts ;
une garde qui mesure une distance lit une coincidence.

W2-111 (#2438) : pour `flags`, la garde demandait encore deux PROFONDEURS
comparees. Or le selecteur `.nbs .productdetail .image` (en `position:relative`)
ne place le ruban que si `.image` est un ANCETRE de `.flags` : un `flags` ferme
de `image` puis repose plus bas dans un bloc voisin gardait « profondeur 7 > 5 ».
La garde demande maintenant l'ancetre, et ce mutant est versionne ci-dessous.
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
    """Balises `<div>` ouvrantes du texte : (position, profondeur, classes, ancetres).

    La profondeur est le nombre de `<div>` encore ouverts au moment de la
    balise : une balise imbriquee dans une autre a une profondeur SUPERIEURE,
    `</div>` referme le dernier ouvert. Les classes sont donnees en jetons
    (`class="noimage"` ne contient pas le jeton `image`). Les ancetres sont
    donnes du plus EXTERNE au plus interne : chacun est la liste de ses propres
    jetons de classe. C'est ce qui permet de verifier un enfant DIRECT, comme
    le fait un selecteur CSS `>`.
    """
    pile = []
    classes_par_position = {}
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
        ancetres = [classes_par_position[p] for p in pile]
        sortie.append((m.start(), len(pile), classes, ancetres))
        pile.append(m.start())
        classes_par_position[m.start()] = classes
    return sortie


def _premier_div(divs, jeton):
    """Premier `<div>` dont les classes contiennent le jeton : (position, prof)."""
    for position, profondeur, classes, _ancetres in divs:
        if jeton in classes:
            return position, profondeur
    return None


def _premier_div_avec(divs, jetons):
    """Premier `<div>` dont les classes contiennent TOUS les jetons.

    Renvoie (position, profondeur, ancetres) ou None.
    """
    for position, profondeur, classes, ancetres in divs:
        if all(jeton in classes for jeton in jetons):
            return position, profondeur, ancetres
    return None


def garde_ruban_dans_le_bloc_image(root):
    """G4 : le bloc flags a pour ANCETRE un bloc de classe `image` (l'ancre CSS le suppose).

    Le selecteur qui place le ruban s'ecrit `.nbs .productdetail .image`
    (position:relative) : il ne s'applique au `flags` que si `.image` est un
    de ses ancetres. L'ancrage se verifie par cette parente, ni par la
    distance ni par la profondeur : deux blocs sans rapport ont des
    profondeurs quelconques (W2-111, ai-01 sur #2764).
    """
    texte = _texte(root, GABARIT)
    divs = _divs_imbriques(texte)
    if _premier_div(divs, "image") is None:
        return False, "le gabarit ne contient plus de bloc image"
    flags = _premier_div_avec(divs, ("flags",))
    if flags is None:
        return False, "le gabarit ne contient plus de bloc flags"
    if not any("image" in classes for classes in flags[2]):
        return False, ("le bloc flags n'a plus d'ancetre de classe `image` : "
                       "l'ancre CSS ne s'y applique plus")
    return True, "flags a pour ancetre un bloc de classe image"


def garde_colonne_retour_du_gabarit(root):
    """G5 : le bouton « Retour » est l'enfant direct de `col-3` > `row` > `purchasing`.

    Le selecteur CSS est `.nbs .productdetail .purchasing > .row > .col-3` :
    il ne s'applique que si le gabarit presente CETTE chaine, avec des enfants
    DIRECTS. Une distance de caracteres ne dit rien de l'emboitement : une
    chaine `.purchasing > .row > .col-3` posee ailleurs dans le gabarit
    ferait valider un bouton mal place.

    La garde reproduit donc le selecteur : le parent du bouton porte `col-3`,
    son grand-parent `row`, l'arriere-grand-parent `purchasing`, et les
    ancetres portent `nbs` et `productdetail`.
    """
    texte = _texte(root, GABARIT)
    divs = _divs_imbriques(texte)
    bouton = _premier_div_avec(divs, ("text-right", "return"))
    if bouton is None:
        return False, "le bouton « Retour » a disparu du gabarit"
    ancetres = bouton[2]
    proches = list(reversed(ancetres))  # du parent le plus proche au plus lointain
    for rang, jeton in enumerate(("col-3", "row", "purchasing")):
        if rang >= len(proches) or jeton not in proches[rang]:
            return False, ("le bouton « Retour » n'est plus l'enfant direct de `%s` "
                           "(chaine CSS .purchasing > .row > .col-3)" % jeton)
    for jeton in ("nbs", "productdetail"):
        if not any(jeton in classes for classes in ancetres):
            return False, "le bouton « Retour » n'est plus sous `.%s`" % jeton
    return True, ("colonne col-3 du bouton Retour sous "
                  ".nbs .productdetail .purchasing > .row > .col-3")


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

# Le SECOND controle inverse de G4 (W2-111). Celui de MUTATIONS ferme `image` avant
# `flags` : l'ancien critere de G4 (deux profondeurs comparees) le voyait deja. Ici,
# `image` est ferme avant `flags` puis `flags` est repose deux niveaux plus bas dans un
# bloc voisin : l'ancien critere y restait vert (« profondeur 7 > 5 »), le ruban n'a plus
# d'ancre. MUTATIONS garde une entree par garde ; ce mutant a son test dedie.
MUTANT_FLAGS_HORS_IMAGE = (GABARIT, '<div class="flags">',
                           '</div>\n<div class="voisin"><div class="interieur"><div class="flags">')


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

    def test_la_colonne_du_bouton_retour_est_ancragee_par_la_structure(self):
        """G5 doit mesurer l'EMBOITEMENT, pas la distance.

        Le selecteur CSS `.nbs .productdetail .purchasing > .row > .col-3`
        suppose que le bouton « Retour » est l'enfant DIRECT d'un `col-3`,
        lui-meme enfant direct d'un `row`, lui-meme enfant direct de
        `purchasing`. Une distance de caracteres ne dit rien de cet
        emboitement : une chaine `purchasing > .row > .col-3` posee a
        proximite du bouton ferait passer la garde pour un bouton mal place.

        Trois situations, chacune doit ROUGIR :
          - la vraie colonne devient `col-4` et une chaine complete est posee
            a proximite (la garde par distance la validerait encore) ;
          - le bloc `.purchasing` perd son nom ;
          - la ligne `.row` qui porte la colonne perd son nom.
        """
        # G : la vraie colonne devient col-4, une chaine purchasing/row/col-3
        #     est posee juste a cote => la garde doit rester ROUGE.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            avant = '<div class="col-3">'
            self.assertIn(avant, texte, "la colonne du bouton Retour est absente de %s" % GABARIT)
            lointaine = ('<div class="purchasing"><div class="row">'
                         '<div class="col-3">lointain</div></div></div>')
            cible.write_text(texte.replace(avant, '<div class="col-4">' + lointaine, 1),
                             encoding="utf-8")
            ok, message = garde_colonne_retour_du_gabarit(tmp)
            self.assertFalse(ok, "une chaine purchasing/row/col-3 posee a cote a suffi "
                                  "a valider le bouton : %s" % message)

        # H : le bloc `.purchasing` perd son nom => la garde doit rougir.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            avant = '<div class="purchasing entryid@(info.ItemID)">'
            self.assertIn(avant, texte, "le bloc .purchasing est absent de %s" % GABARIT)
            cible.write_text(texte.replace(avant, '<div class="purchasingX entryid@(info.ItemID)">', 1),
                             encoding="utf-8")
            ok, message = garde_colonne_retour_du_gabarit(tmp)
            self.assertFalse(ok, "un bloc .purchasing renomme a suffi a valider le bouton : %s" % message)

        # I : la ligne `.row` qui porte la colonne perd son nom => la garde doit
        #     rougir, meme si une autre ligne `.row` existe plus haut.
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / GABARIT
            texte = cible.read_text(encoding="utf-8")
            nouveau, n = re.subn(r'<div class="row">(\s*)<div class="col-9">',
                                 r'<div class="rowX">\1<div class="col-9">', texte, count=1)
            self.assertEqual(n, 1, "la ligne .row qui porte la colonne du bouton est introuvable")
            cible.write_text(nouveau, encoding="utf-8")
            ok, message = garde_colonne_retour_du_gabarit(tmp)
            self.assertFalse(ok, "une ligne .row renommee a suffi a valider le bouton : %s" % message)

    def test_le_bloc_flags_a_un_ancetre_image_et_pas_seulement_une_profondeur(self):
        """G4 doit lire l'ANCETRE, pas la profondeur (W2-111).

        Le selecteur qui place le ruban s'ecrit `.nbs .productdetail .image` en
        `position:relative` : il ne prend le `flags` que si `.image` est un de
        ses ANCETRES. Jusqu'ici G4 comparait deux profondeurs, et un bloc pose
        plus bas dans un bloc voisin les gardait dans le bon ordre.

        Le mutant ferme `image` avant `flags`, puis repose `flags` deux niveaux
        plus bas dans un bloc voisin (ai-01, #2764). Deux mesures : l'ancien
        critere y est encore VERT (le mutant discrimine bien les deux gardes),
        et la garde y est ROUGE.
        """
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            _copie_des_fichiers(tmp)
            cible = tmp / MUTANT_FLAGS_HORS_IMAGE[0]
            texte = cible.read_text(encoding="utf-8")
            _, avant, apres = MUTANT_FLAGS_HORS_IMAGE
            self.assertEqual(texte.count(avant), 2, "le gabarit porte deux blocs flags : la fiche et les produits lies")
            cible.write_text(texte.replace(avant, apres, 1), encoding="utf-8")     # celui de la fiche
            divs = _divs_imbriques(_texte(tmp, GABARIT))
            image, flags = _premier_div(divs, "image"), _premier_div_avec(divs, ("flags",))
            self.assertIsNotNone(image)
            self.assertIsNotNone(flags)
            # 1. L'ancien critere (position, puis profondeur) reste vert sur ce mutant.
            self.assertGreater(flags[0], image[0])
            self.assertGreater(flags[1], image[1],
                               "le mutant ne discrimine plus rien : profondeur %d, image %d" % (flags[1], image[1]))
            # 2. Et pourtant `flags` n'a plus d'ancetre image.
            self.assertFalse(any("image" in classes for classes in flags[2]))
            # 3. La garde le voit.
            ok, message = garde_ruban_dans_le_bloc_image(tmp)
            self.assertFalse(ok, "un flags plus profond que `image` mais hors de `image` a suffi : %s" % message)
            self.assertIn("ancetre", message)

    def test_zz_chaque_mutation_est_couverte_par_une_garde_nommee(self):
        """Chaque mutation doit viser une garde existante, et chaque garde une mutation."""
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))
        for nom, (relatif, avant, apres) in MUTATIONS.items():
            with self.subTest(gararde=nom):
                self.assertIn(relatif, (ASSETS, CSS, GABARIT))
                self.assertNotEqual(avant, apres)
        # Le second controle inverse de G4 vise la meme garde et le meme fichier.
        garde = GARDES["garde-ruban-dans-le-bloc-image"]
        self.assertIs(garde, garde_ruban_dans_le_bloc_image)
        self.assertEqual(MUTANT_FLAGS_HORS_IMAGE[0], MUTATIONS["garde-ruban-dans-le-bloc-image"][0])
        self.assertNotEqual(MUTANT_FLAGS_HORS_IMAGE[2], MUTATIONS["garde-ruban-dans-le-bloc-image"][2])


if __name__ == "__main__":
    unittest.main()
