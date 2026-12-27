#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde du correctif W2-108 (#2472) - stdlib, hors ligne.

    python tools/test_2472-w2-108-version-bootstrap4.py

POURQUOI CE FICHIER EXISTE. W2-108 est un grain de la lane web2, mesure le 27/12
sur le site servi (`https://www.argumentum.games`) : la feuille du theme NBrightBuy
`bootstrap4.css` est servie avec `Cache-Control: public,max-age=31536000` et son
lien, ecrit en dur dans `os_FrontOfficePageHeader.cshtml` (ligne 17), ne portait
aucun numero de version. Le navigateur garde donc l'ancienne feuille un an, meme
apres une pose qui l'a changee : W2-104 (#2754) a modifie cette feuille, personne
ne la recevrait sans vider son cache.

Le correctif ajoute au lien `?v=` suivi des huit premiers caracteres du sha256 de
`bootstrap4.css`, pris sur le blob de `master` (octets LF du depot). Une adresse
neuve = une entree de cache neuve : le navigateur qui a l'ancienne feuille en
cache demande la nouvelle sans rien vider.

CE QUI EST EPINGLE :
  1. `DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/Default/os_FrontOfficePageHeader.cshtml`
     porte UNE ligne `<link ... bootstrap4.css ...>` et son adresse porte `?v=`
     suivi de 8 caracteres hexadecimaux minuscules ;
  2. ces 8 caracteres egalent les huit premiers du sha256 de
     `DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css` :
     la prochaine correction de cette feuille rougit ce banc tant que le lien n'a
     pas suivi (c'est le controle demande par le grain) ;
  3. l'adresse du lien est bien celle de cette feuille : le chemin servi est le
     chemin du depot sous `DNNPlatform/` (racine de l'arbre servi).

L'EMPREINTE EST PRISE SUR LES OCTETS LF. Un checkout Windows (core.autocrlf=true)
rend cette feuille en CRLF : un sha256 pris tel quel vaudrait un autre nombre
(b18cb3c9... au lieu de 16073ecf... le 27/12). Le banc retire donc les CR avant de
hacher, ce qui rend le meme blob que `git show <commit>:<chemin>` — les octets que
la pose ecrit et que le site sert.

CE QUI N'EST PAS EPINGLE : le rendu servi. Le gabarit n'est pas rendu par HTTP
(404) ; sa sortie est gardee par le cache de sortie NBrightBuy (2 jours absolus,
sauf recyclage ou vidage du cache DNN). Ce banc lit le depot, il ne prouve pas
qu'une page porte la nouvelle adresse.
"""
import hashlib
import pathlib
import re
import shutil
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent

GABARIT = pathlib.Path("DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/Default/os_FrontOfficePageHeader.cshtml")
FEUILLE = pathlib.Path("DNNPlatform/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap4.css")
CHEMIN_SERVI = "/" + FEUILLE.as_posix().split("DNNPlatform/", 1)[1]
RE_BALISE = re.compile(r"<link\b[^>]*>", re.I)
RE_ATTRIBUT = re.compile(r"""([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
RE_VERSION = re.compile(r"^\?v=([0-9a-f]{8})$")


def _texte(root):
    return (root / GABARIT).read_bytes().decode("utf-8").replace("\r\n", "\n")


def _attributs(balise):
    """Les attributs d'une balise <link ...> : {nom minuscule : valeur}. L'ordre des
    attributs et le type de guillemets (double ou simple) ne changent rien a la lecture
    (P2-1 de NanoClaw : les lignes 20-21 du gabarit ecrivent `rel` avant `href`)."""
    return {
        m.group(1).lower(): (m.group(2) if m.group(2) is not None else m.group(3))
        for m in RE_ATTRIBUT.finditer(balise.group(0))
    }


def _liens_feuille(root):
    """Les adresses des balises <link ...> du gabarit qui visent bootstrap4.css
    (chemin, avec ou sans ?v=), lues quel que soit l'ordre des attributs."""
    trouves = []
    for balise in RE_BALISE.finditer(_texte(root)):
        adresse = _attributs(balise).get("href")
        if not adresse:
            continue
        chemin = adresse.split("?", 1)[0]
        if chemin == CHEMIN_SERVI or chemin.endswith("/bootstrap4.css"):
            trouves.append(adresse)
    return trouves


def empreinte_feuille(root):
    """sha256 des octets de bootstrap4.css, fins de ligne ramenees a LF (le blob du depot)."""
    brut = (root / FEUILLE).read_bytes()
    return hashlib.sha256(brut.replace(b"\r\n", b"\n")).hexdigest()


def garde_lien_unique_versionne(root):
    """G1 : le gabarit porte UN lien vers bootstrap4.css, et son adresse porte ?v=<8 hex minuscules>."""
    liens = _liens_feuille(root)
    if len(liens) != 1:
        return False, "%d lien(s) vers bootstrap4.css dans le gabarit, 1 attendu" % len(liens)
    adresse = liens[0]
    if adresse.count("?") != 1:
        return False, "adresse du lien sans numero de version (ou plusieurs « ? ») : %s" % adresse
    if not RE_VERSION.match("?" + adresse.split("?", 1)[1]):
        return False, "adresse du lien : ?v=<8 hex minuscules> attendu, lu « %s »" % ("?" + adresse.split("?", 1)[1])
    return True, "un lien, adresse versionnee %s" % adresse


def garde_version_egale_empreinte(root):
    """G2 : ?v= egale les huit premiers caracteres du sha256 de bootstrap4.css."""
    liens = _liens_feuille(root)
    if len(liens) != 1:
        return False, "%d lien(s) vers bootstrap4.css dans le gabarit, 1 attendu" % len(liens)
    adresse = liens[0]
    m = re.search(r"\?v=([0-9a-fA-F]+)$", adresse)
    if not m:
        return False, "l'adresse du lien ne porte pas ?v= : %s" % adresse
    version, empreinte = m.group(1), empreinte_feuille(root)
    if version != empreinte[:8]:
        return False, ("le lien porte ?v=%s, le sha256 de bootstrap4.css commence par %s "
                       "(empreinte %s...) : le lien n'a pas suivi la feuille" % (version, empreinte[:8], empreinte[:16]))
    return True, "lien ?v=%s = sha256(bootstrap4.css)[:8]" % version


def garde_lien_vise_la_feuille(root):
    """G3 : l'adresse du lien est le chemin servi de bootstrap4.css (depot sous DNNPlatform/)."""
    liens = _liens_feuille(root)
    if len(liens) != 1:
        return False, "%d lien(s) vers bootstrap4.css dans le gabarit, 1 attendu" % len(liens)
    chemin = liens[0].split("?", 1)[0]
    if chemin != CHEMIN_SERVI:
        return False, "le lien vise %s, la feuille est servie a %s" % (chemin, CHEMIN_SERVI)
    return True, "le lien vise %s" % CHEMIN_SERVI


GARDES = {
    "garde-lien-unique-versionne": garde_lien_unique_versionne,
    "garde-version-egale-empreinte": garde_version_egale_empreinte,
    "garde-lien-vise-la-feuille": garde_lien_vise_la_feuille,
}

# --- les controles inverses -------------------------------------------
#
# Chaque mutation reecrit UN fichier dans une copie jetable de l'arbre ; la garde
# nommee doit alors echouer. Le lien de reference est lu sur le gabarit sain : les
# mutations ne dependent pas d'une version ecrite ici en dur.

def _lien_sain(root):
    m = re.search(r'href="([^"]*bootstrap4\.css(?:\?v=[0-9a-f]+)?)"', _texte(root))
    return m.group(1)


MUTATIONS = {
    "garde-lien-unique-versionne": [
        ("gabarit-sans-version", GABARIT, lambda racine: "?v=" + empreinte_feuille(racine)[:8], ""),
        ("gabarit-version-majuscule", GABARIT,
         lambda racine: "?v=" + empreinte_feuille(racine)[:8], lambda racine: "?v=" + empreinte_feuille(racine)[:8].upper()),
        ("gabarit-lien-en-double", GABARIT,
         lambda racine: '<link href="%s" rel="stylesheet">' % _lien_sain(racine), None),
        # P2-1 de NanoClaw : l'autre ordre d'attributs et l'autre type de guillemets
        ("gabarit-lien-en-double-rel-avant-href", GABARIT,
         lambda racine: '<link href="%s" rel="stylesheet">' % _lien_sain(racine),
         lambda racine: '<link rel="stylesheet" href="%s">\n<link href="%s" rel="stylesheet">'
         % (_lien_sain(racine), _lien_sain(racine))),
        ("gabarit-lien-en-double-guillemets-simples", GABARIT,
         lambda racine: '<link href="%s" rel="stylesheet">' % _lien_sain(racine),
         lambda racine: "<link href='%s' rel='stylesheet'>\n<link href=\"%s\" rel=\"stylesheet\">"
         % (_lien_sain(racine), _lien_sain(racine))),
    ],
    "garde-version-egale-empreinte": [
        ("gabarit-version-perimee", GABARIT,
         lambda racine: "?v=" + empreinte_feuille(racine)[:8],
         lambda racine: "?v=" + ("%08x" % ((int(empreinte_feuille(racine)[:8], 16) + 1) & 0xffffffff))),
        ("feuille-changee-sans-le-lien", FEUILLE, None, None),
    ],
    "garde-lien-vise-la-feuille": [
        ("gabarit-autre-chemin", GABARIT, CHEMIN_SERVI, "/DesktopModules/NBright/NBrightBuy/Themes/Bootstrap4/css/bootstrap5.css"),
    ],
}


def _mutation(relatif, avant, apres, racine):
    """Applique la mutation sur la copie jetable ; rend l'ecart si l'ancre a disparu."""
    cible = racine / relatif
    if relatif == FEUILLE and avant is None:
        # la feuille change d'un octet, le lien reste : c'est la prochaine correction de W2-104
        brut = cible.read_bytes()
        cible.write_bytes(brut.rstrip(b"\n") + b"\n/* mutant */\n")
        return None
    donnees = cible.read_bytes()
    crlf = b"\r\n" in donnees
    texte = donnees.decode("utf-8").replace("\r\n", "\n")
    if callable(avant):
        avant = avant(racine)
    if callable(apres):
        apres = apres(racine)
    if avant not in texte:
        return "ancre absente de %s : %r" % (relatif, avant[:60])
    neuf = texte.replace(avant, apres, 1) if apres is not None else texte.replace(avant, avant + "\n" + avant, 1)
    cible.write_bytes((neuf.replace("\n", "\r\n") if crlf else neuf).encode("utf-8"))
    return None


def _copie_des_fichiers(tmp):
    for relatif in (GABARIT, FEUILLE):
        cible = tmp / relatif
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relatif, cible)


class TestW2108(unittest.TestCase):
    """Les gardes du correctif W2-108."""

    def test_chaque_garde_passe_sur_le_depot(self):
        for nom, garde in sorted(GARDES.items()):
            with self.subTest(garde=nom):
                ok, message = garde(REPO)
                self.assertTrue(ok, "%s : %s" % (nom, message))

    def test_chaque_controle_inverse_failit_sa_garde(self):
        for nom, mutants in sorted(MUTATIONS.items()):
            garde = GARDES[nom]
            for etiquette, relatif, avant, apres in mutants:
                with self.subTest(garde=nom, mutant=etiquette):
                    with tempfile.TemporaryDirectory() as dossier:
                        tmp = pathlib.Path(dossier)
                        _copie_des_fichiers(tmp)
                        ecart = _mutation(relatif, avant, apres, tmp)
                        self.assertIsNone(ecart, "%s : %s" % (etiquette, ecart))
                        ok, message = garde(tmp)
                        self.assertFalse(ok, "%s n'a pas vu sa mutation %s : %s" % (nom, etiquette, message))

    def test_octets_crlf_et_lf_donnent_la_meme_empreinte(self):
        # un checkout Windows rend cette feuille en CRLF : le sha256 doit rester celui du blob LF
        brut = (REPO / FEUILLE).read_bytes().replace(b"\r\n", b"\n")
        with tempfile.TemporaryDirectory() as dossier:
            tmp = pathlib.Path(dossier)
            cible = tmp / FEUILLE
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_bytes(brut.replace(b"\n", b"\r\n"))
            self.assertEqual(empreinte_feuille(tmp), empreinte_feuille(REPO))
            cible.write_bytes(brut)
            self.assertEqual(empreinte_feuille(tmp), empreinte_feuille(REPO))

    def test_zz_mutations_couvertes_par_des_gardes_nommees(self):
        self.assertEqual(sorted(MUTATIONS), sorted(GARDES))
        for nom, mutants in MUTATIONS.items():
            with self.subTest(garde=nom):
                self.assertTrue(mutants)
                for etiquette, relatif, _, _ in mutants:
                    self.assertIn(relatif, (GABARIT, FEUILLE))
                    self.assertTrue(etiquette)


if __name__ == "__main__":
    unittest.main()
