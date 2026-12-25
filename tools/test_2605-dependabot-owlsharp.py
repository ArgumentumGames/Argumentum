#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Le pin OWLSharp dans `dependabot.yml` tient encore (grain P24-156, #2605 / #2625).

    python -X utf8 -I tools/test_2605-dependabot-owlsharp.py

POURQUOI CE FICHIER EXISTE. Le 24/12, P24-126 a mesure qu'OWLSharp 5.3.0 perd 3 annotations au
chargement de l'ontologie (le verbe `leverages` donne 311 assertions au lieu de 314) : la fiche
`docs/quality/2625-owlsharp-5-3-0-perte-annotations-2026-12-24.md` porte la matrice. La version
5.3.0 n'a pas ete retenue (la PR #2625 garde 5.1.0), mais rien n'empeechait dependabot de la
reproposer a la semaine suivante : la regle d'ecart vit dans `.github/dependabot.yml`, et ce
fichier-la a deja ete reecrit trois fois (#942, #1809, #2259 -- chaque fois pour retirer des
entrees jugees mortes). Une regle de ce genre se perd en silence : rien ne rougit.

CE QUE LE CONTRROLE GARDE :
  1. les DEUX paquets sont ignores (OWLSharp ET OWLSharp.Extensions : le second depend du premier,
     une montee du second seul resoudrait OWLSharp en 5.3.0 par transitivite) ;
  2. l'ecart porte sur la MONTEE MINEURE (5.1.0 -> 5.3.0 est un mineur) : une regle en
     `semver-major` laisserait passer 5.3.0, exactement le piege mesure sur Microsoft.Playwright
     (entree `semver-major` ineffective sur un paquet qui n'a jamais franchi son major) ;
  3. la version epinglee dans le `.csproj` est bien celle que la regle suppose (5.1.0) ;
  4. la CONTRE-EPREUVE : sans l'entree, 5.3.0 n'est plus ignore -- le controle distingue donc la
     regle de son absence.

Condition d'execution : std-lib seule, hors ligne, aucun artefact. Lecture seule.
"""
import fnmatch
import pathlib
import re
import sys

RACINE = pathlib.Path(__file__).resolve().parent.parent
DEPENDABOT = RACINE / ".github" / "dependabot.yml"
CSPROJ = RACINE / "Generation" / "Converters" / "Argumentum.AssetConverter" / "Argumentum.AssetConverter.csproj"

PAQUETS = ("OWLSharp", "OWLSharp.Extensions")
VERSION_EPINGLEE = "5.1.0"
CANDIDATS = ("5.1.1", "5.2.0", "5.3.0", "5.4.0", "6.0.0")
VERSION_ROUGE = "5.3.0"      # celle que P24-126 a mesuree rouge
TYPES = ("version-update:semver-major", "version-update:semver-minor", "version-update:semver-patch")

ENTREE = re.compile(r'^\s*-\s+dependency-name:\s*"([^"]*)"\s*$')
TYPES_LIGNE = re.compile(r'^\s*update-types:\s*\[(.*)\]\s*$')
BLOC = re.compile(r'^\s*-\s+package-ecosystem:\s*"([^"]*)"\s*$')

echecs = []
total = 0


def check(nom, condition, detail=""):
    global total
    total += 1
    if not condition:
        echecs.append(nom + ((" -- " + detail) if detail else ""))
    return bool(condition)


def version_triple(texte):
    morceaux = texte.strip().split(".")
    if len(morceaux) < 2 or not all(m.isdigit() for m in morceaux[:2]):
        raise ValueError("version illisible: %r" % texte)
    while len(morceaux) < 3:
        morceaux.append("0")
    return tuple(int(m) for m in morceaux[:3])


def type_de_monte(actuelle, candidate):
    """La classe de la montee, comme dependabot la nomme."""
    a = version_triple(actuelle)
    b = version_triple(candidate)
    if b[0] != a[0]:
        return "version-update:semver-major"
    if b[1] != a[1]:
        return "version-update:semver-minor"
    return "version-update:semver-patch"


def entrees_ignore(texte):
    """Les entrees `ignore` du bloc nuget : liste de (paquet, types ignores ou None)."""
    lignes = texte.split("\n")
    debut = None
    fin = len(lignes)
    for i, ligne in enumerate(lignes):
        m = BLOC.match(ligne)
        if m and m.group(1) == "nuget":
            debut = i
        elif debut is not None and m:
            fin = i
            break
    if debut is None:
        raise ValueError("bloc nuget introuvable dans %s" % DEPENDABOT)
    trouvees = []
    paquet = None
    types = None
    for ligne in lignes[debut:fin]:
        m = ENTREE.match(ligne)
        if m:
            if paquet is not None:
                trouvees.append((paquet, types))
            paquet = m.group(1)
            types = None
            continue
        if paquet is None:
            continue
        t = TYPES_LIGNE.match(ligne)
        if t:
            types = [x.strip().strip('"').strip("'") for x in t.group(1).split(",") if x.strip()]
    if paquet is not None:
        trouvees.append((paquet, types))
    return trouvees


def ignore(entrees, paquet, type_maj):
    """Le paquet est-il ecarte pour cette classe de montee ? (None = tous types ignores)"""
    for nom, types in entrees:
        if fnmatch.fnmatch(paquet, nom):
            if types is None:
                return True
            if type_maj in types:
                return True
    return False


def pin_csproj(paquet):
    motif = re.compile(r'<PackageReference\s+Include="%s"\s+Version="([^"]+)"\s*/>' % re.escape(paquet))
    for ligne in CSPROJ.read_text(encoding="utf-8").split("\n"):
        m = motif.search(ligne)
        if m:
            return m.group(1)
    return None


def main():
    if not DEPENDABOT.exists() or not CSPROJ.exists():
        print("ECHEC: fichier absent (%s ou %s)" % (DEPENDABOT, CSPROJ))
        return 1
    texte = DEPENDABOT.read_text(encoding="utf-8")
    entrees = entrees_ignore(texte)

    # 1. les deux paquets sont epingles dans le csproj
    for paquet in PAQUETS:
        pin = pin_csproj(paquet)
        check("pin csproj : %s est epingle a %s" % (paquet, VERSION_EPINGLEE),
              pin == VERSION_EPINGLEE, "lu %r" % pin)

    # 2. chaque paquet a une entree d'ecart, et elle porte la classe mineure ET la majeure
    for paquet in PAQUETS:
        propres = [t for nom, t in entrees if nom == paquet]
        check("entree d'ecart : %s est present" % paquet, len(propres) == 1,
              "entrees trouvees: %r" % propres)
        if len(propres) != 1:
            continue
        types = propres[0]
        check("entree d'ecart : %s ecarte la montee MINEURE" % paquet,
              types is not None and "version-update:semver-minor" in types, "types: %r" % types)
        check("entree d'ecart : %s ecarte la montee MAJEURE" % paquet,
              types is not None and "version-update:semver-major" in types, "types: %r" % types)

    # 3. le comportement annonce : 5.3.0 n'arrive plus, 5.1.1 continue d'arriver
    for paquet in PAQUETS:
        check("comportement : %s ecarte %s" % (paquet, VERSION_ROUGE),
              ignore(entrees, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_ROUGE)))
        check("comportement : %s laisse passer le correctif 5.1.1" % paquet,
              not ignore(entrees, paquet, type_de_monte(VERSION_EPINGLEE, "5.1.1")))

    # 4. contre-epreuve : sans l'entree, 5.3.0 passe
    lignes = texte.split("\n")
    sans = []
    i = 0
    while i < len(lignes):
        m = ENTREE.match(lignes[i])
        if m and m.group(1) in PAQUETS:
            i += 1
            if i < len(lignes) and TYPES_LIGNE.match(lignes[i]):
                i += 1
            continue
        sans.append(lignes[i])
        i += 1
    entrees_sans = entrees_ignore("\n".join(sans))
    for paquet in PAQUETS:
        check("contre-epreuve : sans l'entree, %s laisse passer %s" % (paquet, VERSION_ROUGE),
              not ignore(entrees_sans, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_ROUGE)))

    # 5. les versions candidates classees comme dependabot les classe
    for candidat in CANDIDATS:
        classe = type_de_monte(VERSION_EPINGLEE, candidat)
        check("classification : %s -> %s" % (candidat, classe), classe in TYPES)

    if echecs:
        for ligne in echecs:
            print("ECHEC: " + ligne)
        print("ECHECS: %d/%d controles rates" % (len(echecs), total))
        return 1
    print("OK: %d controles, 0 rouge" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
