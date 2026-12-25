#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Le pin OWLSharp dans `dependabot.yml` tient encore (grains P24-156 et P24-167, #2605 / #2625).

    python -X utf8 -I tools/test_2605-dependabot-owlsharp.py

POURQUOI CE FICHIER EXISTE. Le 24/12, P24-126 a mesure qu'OWLSharp 5.3.0 perd 3 annotations au
chargement de l'ontologie (le verbe `leverages` donne 311 assertions au lieu de 314) : la fiche
`docs/quality/2625-owlsharp-5-3-0-perte-annotations-2026-12-24.md` porte la matrice. La version
5.3.0 n'a pas ete retenue (la PR #2625 garde 5.1.0), mais rien n'empechait dependabot de la
reproposer a la semaine suivante : la regle d'ecart vit dans `.github/dependabot.yml`, et ce
fichier-la a deja ete reecrit trois fois (#942, #1809, #2259 -- chaque fois pour retirer des
entrees jugees mortes). Une regle de ce genre se perd en silence : rien ne rougit.

CE QUE LE CONTROLE GARDE :
  1. les DEUX paquets sont ignores (OWLSharp ET OWLSharp.Extensions : le second depend du premier,
     une montee du second seul resoudrait OWLSharp en 5.3.0 par transitivite) ;
  2. l'ecart porte sur la MONTEE MINEURE (5.1.0 -> 5.3.0 est un mineur) : une regle en
     `semver-major` laisserait passer 5.3.0, exactement le piege mesure sur Microsoft.Playwright
     (entree `semver-major` ineffective sur un paquet qui n'a jamais franchi son major) ;
  3. la version epinglee dans le `.csproj` est bien celle que la regle suppose (5.1.0) ;
  4. la CONTRE-EPREUVE : sans l'entree, 5.3.0 (et 6.0.0) n'est plus ignore -- le controle
     distingue donc la regle de son absence ;
  5. le LECTEUR (P24-167) : un seul bloc `package-ecosystem: nuget`, son `directory` est "/", et
     il ne retient que les entrees qui vivent SOUS la cle `ignore:` de ce bloc -- l'indentation
     decide, pas la seule presence de `- dependency-name:`. Deux blocs nuget, une cle `ignore:`
     absente ou renommee, une entree posee sous `labels:` : le controle rougit ;
  6. trois ecritures YAML EQUIVALENTES relues a l'identique : `update-types` en liste a puces,
     noms entre guillemets simples, commentaire en fin de ligne ;
  7. la CLASSIFICATION est ATTENDUE par candidat (5.1.1 -> patch, 5.2.0 / 5.3.0 / 5.4.0 ->
     minor, 6.0.0 -> major) : comparer la classe a la table qui la produit ne prouve rien ;
  8. le COMPORTEMENT annonce : 5.3.0 ET 6.0.0 sont ecartes, le correctif 5.1.1 passe.

CE QUE LE CONTROLE NE FAIT PAS. Il lit le fichier par indentation, pas avec un parseur YAML : une
forme qu'il ne connait pas (ancre, flow mapping, `ignore:` en ligne) le fait rougir ou lui fait
manquer une entree -- c'est un garde-fou, pas un validateur du fichier. Il ne dit rien du
comportement du service heberge de dependabot : la phrase sur les correctifs de securite
(`dependabot.yml`, fiche 2625, `docs/agents/dependencies.md`) cite `dependabot-core`
`common/lib/dependabot/config/ignore_condition.rb` (`ignored_versions` commence par
`return versions if security_updates_only`), une LECTURE de code, pas une mesure sur ce depot.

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
VERSION_CORRECTIF = "5.1.1"
VERSION_ROUGE = "5.3.0"      # celle que P24-126 a mesuree rouge
VERSION_MAJEURE = "6.0.0"    # meme chargeur, autre major
CLASSES_ATTENDUES = (
    ("5.1.1", "version-update:semver-patch"),
    ("5.2.0", "version-update:semver-minor"),
    ("5.3.0", "version-update:semver-minor"),
    ("5.4.0", "version-update:semver-minor"),
    ("6.0.0", "version-update:semver-major"),
)

BLOC = re.compile(r'^\s*-\s+package-ecosystem:\s*(.+?)\s*$')
DIRECTORY = re.compile(r'^\s*directory:\s*(.+?)\s*$')
CLE_IGNORE = re.compile(r'^(\s*)ignore:\s*$')
ENTREE = re.compile(r'^\s*-\s+dependency-name:\s*(.+?)\s*$')
TYPES_LIGNE = re.compile(r'^\s*update-types:\s*\[(.*)\]\s*$')
TYPES_CLE = re.compile(r'^\s*update-types:\s*$')
ELEMENT_LISTE = re.compile(r'^\s*-\s*(.+?)\s*$')

echecs = []
total = 0


def check(nom, condition, detail=""):
    global total
    total += 1
    if not condition:
        echecs.append(nom + ((" -- " + detail) if detail else ""))
    return bool(condition)


def indentation(ligne):
    return len(ligne) - len(ligne.lstrip(" "))


def sans_commentaire(ligne):
    """La ligne sans son commentaire de fin (`#` hors guillemets, precede d'un blanc ou en tete)."""
    guillemet = None
    for i, c in enumerate(ligne):
        if guillemet is not None:
            if c == guillemet:
                guillemet = None
        elif c == '"' or c == "'":
            guillemet = c
        elif c == "#" and (i == 0 or ligne[i - 1] in " \t"):
            return ligne[:i].rstrip()
    return ligne.rstrip()


def valeur_scalaire(texte):
    """Un scalaire YAML simple : guillemets doubles, guillemets simples, ou nu."""
    t = texte.strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in ('"', "'"):
        return t[1:-1]
    return t


def blocs_de(texte, ecosysteme):
    """Les blocs `- package-ecosystem: <ecosysteme>` : liste de (premiere ligne, fin exclue)."""
    lignes = texte.split("\n")
    blocs = []
    i = 0
    while i < len(lignes):
        l = sans_commentaire(lignes[i])
        m = BLOC.match(l)
        if m and valeur_scalaire(m.group(1)) == ecosysteme:
            indent = indentation(lignes[i])
            j = i + 1
            while j < len(lignes):
                s = sans_commentaire(lignes[j])
                if s.strip() and indentation(lignes[j]) <= indent:
                    break
                j += 1
            blocs.append((i, j))
            i = j
            continue
        i += 1
    return blocs


def entrees_ignore(texte):
    """Les entrees sous `ignore:` du bloc nuget de directory "/" : liste de (paquet, types ou None).

    Leve ValueError si le fichier ne porte pas exactement UN bloc nuget, si son `directory` n'est
    pas "/", ou si la cle `ignore:` du bloc est introuvable : un lecteur qui ne trouve rien ne
    doit pas rester vert.
    """
    lignes = texte.split("\n")
    blocs = blocs_de(texte, "nuget")
    if len(blocs) != 1:
        raise ValueError("blocs package-ecosystem nuget trouves: %d (attendu 1)" % len(blocs))
    debut, fin = blocs[0]
    dossier = None
    for i in range(debut + 1, fin):
        m = DIRECTORY.match(sans_commentaire(lignes[i]))
        if m:
            dossier = valeur_scalaire(m.group(1))
            break
    if dossier != "/":
        raise ValueError('bloc nuget: directory lu %r (attendu "/")' % dossier)
    depart = None
    ind_ignore = None
    for i in range(debut + 1, fin):
        l = sans_commentaire(lignes[i])
        if not l.strip():
            continue
        m = CLE_IGNORE.match(l)
        if m:
            depart = i
            ind_ignore = len(m.group(1))
            break
    if depart is None:
        raise ValueError('bloc nuget: cle "ignore:" introuvable')
    entrees = []
    paquet = None
    types = None
    dans_liste = False
    ind_cle = None
    for i in range(depart + 1, fin):
        l = sans_commentaire(lignes[i])
        if not l.strip():
            continue
        ind = indentation(l)
        if ind <= ind_ignore:
            break
        if dans_liste and ind > ind_cle and ELEMENT_LISTE.match(l):
            valeur = valeur_scalaire(ELEMENT_LISTE.match(l).group(1))
            if valeur:
                types.append(valeur)
            continue
        dans_liste = False
        m = ENTREE.match(l)
        if m:
            if paquet is not None:
                entrees.append((paquet, types))
            paquet = valeur_scalaire(m.group(1))
            types = None
            continue
        m = TYPES_LIGNE.match(l)
        if m and paquet is not None:
            types = [valeur_scalaire(x) for x in m.group(1).split(",") if x.strip()]
            continue
        m = TYPES_CLE.match(l)
        if m and paquet is not None:
            types = []
            dans_liste = True
            ind_cle = ind
            continue
    if paquet is not None:
        entrees.append((paquet, types))
    return entrees


def ignore(entrees, paquet, type_maj):
    """Le paquet est-il ecarte pour cette classe de montee ? (None = tous types ignores)"""
    for nom, types in entrees:
        if fnmatch.fnmatch(paquet, nom):
            if types is None:
                return True
            if type_maj in types:
                return True
    return False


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


def pin_csproj(paquet):
    motif = re.compile(r'<PackageReference\s+Include="%s"\s+Version="([^"]+)"\s*/>' % re.escape(paquet))
    for ligne in CSPROJ.read_text(encoding="utf-8").split("\n"):
        m = motif.search(ligne)
        if m:
            return m.group(1)
    return None


def retirer_entrees(texte, paquets):
    """Le texte sans les entrees `ignore` de ces paquets et leurs lignes filles."""
    lignes = texte.split("\n")
    gardees = []
    i = 0
    while i < len(lignes):
        m = ENTREE.match(sans_commentaire(lignes[i]))
        if m and valeur_scalaire(m.group(1)) in paquets:
            ind = indentation(lignes[i])
            i += 1
            while i < len(lignes):
                suite = sans_commentaire(lignes[i])
                if not suite.strip() or indentation(lignes[i]) <= ind:
                    break
                i += 1
            continue
        gardees.append(lignes[i])
        i += 1
    return "\n".join(gardees)


def en_liste_a_puces(texte):
    """Chaque `update-types: [a, b]` en liste a puces (meme sens YAML)."""
    sortie = []
    for ligne in texte.split("\n"):
        m = re.match(r'^(\s*)update-types:\s*\[(.*)\]\s*$', ligne)
        if m:
            ind = m.group(1)
            sortie.append(ind + "update-types:")
            for valeur in m.group(2).split(","):
                if valeur.strip():
                    sortie.append(ind + "  - " + valeur.strip())
            continue
        sortie.append(ligne)
    return "\n".join(sortie)


def en_guillemets_simples(texte):
    """Les scalaires entre guillemets doubles passent en guillemets simples (ligne par ligne)."""
    return "\n".join(re.sub(r'"([^"]*)"', r"'\1'", ligne) for ligne in texte.split("\n"))


def avec_commentaire_final(texte):
    """Un commentaire de fin de ligne sur les `- dependency-name:` et les `update-types:`."""
    sortie = []
    for ligne in texte.split("\n"):
        nue = ligne.rstrip()
        if re.match(r'^\s*-\s+dependency-name:', nue) or re.match(r'^\s*update-types:', nue):
            sortie.append(nue + "  # fin de ligne")
        else:
            sortie.append(ligne)
    return "\n".join(sortie)


def main():
    if not DEPENDABOT.exists() or not CSPROJ.exists():
        print("ECHEC: fichier absent (%s ou %s)" % (DEPENDABOT, CSPROJ))
        return 1
    texte = DEPENDABOT.read_text(encoding="utf-8")
    try:
        entrees = entrees_ignore(texte)
    except ValueError as exc:
        print("ECHEC: lecture de .github/dependabot.yml : %s" % exc)
        print("ECHECS: 1 controle de lecture rate")
        return 1

    # 1. les deux paquets sont epingles dans le csproj
    for paquet in PAQUETS:
        pin = pin_csproj(paquet)
        check("pin csproj : %s est epingle a %s" % (paquet, VERSION_EPINGLEE),
              pin == VERSION_EPINGLEE, "lu %r" % pin)

    # 2. chaque paquet a une entree d'ecart, sous `ignore:` du bloc nuget de "/", et elle porte
    #    la classe mineure ET la majeure
    for paquet in PAQUETS:
        propres = [t for nom, t in entrees if nom == paquet]
        check("entree d'ecart : %s est present sous ignore: du bloc nuget de /" % paquet,
              len(propres) == 1, "entrees trouvees: %r" % propres)
        if len(propres) != 1:
            continue
        types = propres[0]
        check("entree d'ecart : %s ecarte la montee MINEURE" % paquet,
              types is not None and "version-update:semver-minor" in types, "types: %r" % types)
        check("entree d'ecart : %s ecarte la montee MAJEURE" % paquet,
              types is not None and "version-update:semver-major" in types, "types: %r" % types)

    # 3. le comportement annonce : 5.3.0 et 6.0.0 n'arrivent plus, le correctif 5.1.1 continue
    for paquet in PAQUETS:
        check("comportement : %s ecarte %s" % (paquet, VERSION_ROUGE),
              ignore(entrees, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_ROUGE)))
        check("comportement : %s ecarte la majeure %s" % (paquet, VERSION_MAJEURE),
              ignore(entrees, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_MAJEURE)))
        check("comportement : %s laisse passer le correctif %s" % (paquet, VERSION_CORRECTIF),
              not ignore(entrees, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_CORRECTIF)))

    # 4. contre-epreuve : sans les entrees, 5.3.0 et 6.0.0 passent
    try:
        entrees_sans = entrees_ignore(retirer_entrees(texte, PAQUETS))
    except ValueError as exc:
        entrees_sans = None
        check("contre-epreuve : le texte sans les entrees reste lisible", False, str(exc))
    if entrees_sans is not None:
        for paquet in PAQUETS:
            check("contre-epreuve : sans l'entree, %s laisse passer %s" % (paquet, VERSION_ROUGE),
                  not ignore(entrees_sans, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_ROUGE)))
            check("contre-epreuve : sans l'entree, %s laisse passer la majeure %s" % (paquet, VERSION_MAJEURE),
                  not ignore(entrees_sans, paquet, type_de_monte(VERSION_EPINGLEE, VERSION_MAJEURE)))

    # 5. la classification des versions candidates, ATTENDUE par candidat
    for candidat, attendue in CLASSES_ATTENDUES:
        classe = type_de_monte(VERSION_EPINGLEE, candidat)
        check("classification : %s -> %s" % (candidat, attendue), classe == attendue,
              "classe lue %r" % classe)

    # 6. trois ecritures YAML equivalentes sont relues a l'identique
    for nom, variante in (("update-types en liste a puces", en_liste_a_puces(texte)),
                          ("scalaires en guillemets simples", en_guillemets_simples(texte)),
                          ("commentaire en fin de ligne", avec_commentaire_final(texte))):
        try:
            lues = entrees_ignore(variante)
            detail = "entrees lues: %r" % (lues,)
        except ValueError as exc:
            lues = None
            detail = str(exc)
        check("ecriture equivalente : %s relue a l'identique" % nom, lues == entrees, detail)

    if echecs:
        for ligne in echecs:
            print("ECHEC: " + ligne)
        print("ECHECS: %d/%d controles rates" % (len(echecs), total))
        return 1
    print("OK: %d controles, 0 rouge" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
