#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Census des auto-liens de l'ontologie publiee (P24-201, #2802).

Un « auto-lien » est une assertion dont la source et la cible portent le meme IRI.
L'ontologie des fallacies en portait 77 sur 867 relations (mesure du 29/12, artefact
commite) : la garde du generateur (`targetFallacy == fallacy`, OwlGeneratorConfig.cs)
compare des OBJETS, alors que l'IRI d'un concept est le fragment epingle sur le PK --
et 89 fragments sur 1408 PK sont portes par 2 ou 3 PK distincts (la meme fallacie
listee a deux endroits de la taxonomie). L'arete entre deux de ces occurrences
sortait, et le concept se reliait a lui-meme.

Ce script compte, dans un .owl donne :
  - les assertions de propriete dont sujet et objet ont le meme IRI ;
  - les annotations d'annotation-property dont sujet et valeur ont le meme IRI ;
  - le total des assertions lues (temoin de non-vacuite : un zero serait un
    instrument aveugle, pas une absence d'auto-lien).

Sortie : un tableau sur stdout, et le code de retour 1 si un auto-lien est trouve
(le script peut donc servir de controle dans une chaine).

Usage : python -I tools/2802-auto-liens-ontologie.py <fichier.owl> [...]
"""
import collections
import sys
import xml.etree.ElementTree as ET

RDF_RESOURCE = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource"


def valeur(enfant):
    """IRI ou litteral porté par l'élément enfant, quel que soit son attribut."""
    return (
        enfant.get("IRI")
        or enfant.get(RDF_RESOURCE)
        or (enfant.text or "").strip()
    )


def parcourir(racine):
    """Relit les blocs d'assertion d'un .owl produit par OWLSharp.

    Structure relue sur la source : le fichier est du RDF/XML ou chaque relation est

        <ObjectPropertyAssertion>
          <ObjectProperty IRI="...#prop" />
          <NamedIndividual IRI="...#sujet" />
          <NamedIndividual IRI="...#objet" />
        </ObjectPropertyAssertion>

    et chaque annotation est

        <AnnotationAssertion>
          <AnnotationProperty IRI="...#prop" />
          <IRI>...#sujet</IRI>
          <IRI>...#valeur</IRI>
        </AnnotationAssertion>

    (le sujet et la valeur d'une annotation sont des elements <IRI>, non des
    <NamedIndividual> : les deux formes sont acceptees ici.)

    Les elements ne portent pas de namespace par defaut : la correspondance se fait
    sur le nom local de la balise.
    """
    relations = []
    annotations = []
    for bloc in racine:
        nom = bloc.tag.rsplit("}", 1)[-1]
        if nom not in ("ObjectPropertyAssertion", "AnnotationAssertion"):
            continue
        propriete = sujet = cible = None
        for enfant in bloc:
            nom_enfant = enfant.tag.rsplit("}", 1)[-1]
            if nom_enfant in ("ObjectProperty", "AnnotationProperty"):
                propriete = (valeur(enfant) or "").rsplit("#", 1)[-1]
            elif nom_enfant in ("NamedIndividual", "AnonymousIndividual", "IRI"):
                if sujet is None:
                    sujet = (valeur(enfant) or "").rsplit("#", 1)[-1]
                else:
                    cible = (valeur(enfant) or "").rsplit("#", 1)[-1]
        if propriete is None or sujet is None:
            continue
        if nom == "ObjectPropertyAssertion":
            relations.append((propriete, sujet, cible))
        else:
            annotations.append((propriete, sujet, cible))
    return relations, annotations


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    auto_total = 0
    for chemin in argv:
        racine = ET.parse(chemin).getroot()
        relations, annotations = parcourir(racine)
        auto_rel = [(p, s) for (p, s, c) in relations if c is not None and s == c]
        auto_ann = [(p, s) for (p, s, c) in annotations if c is not None and s == c]
        print("fichier : %s" % chemin)
        print("  relations lues      : %d" % len(relations))
        print("  auto-liens (assertion)  : %d" % len(auto_rel))
        print("  annotations lues    : %d" % len(annotations))
        print("  auto-liens (annotation) : %d" % len(auto_ann))
        if relations or annotations:
            print("  TEMOIN de non-vacuite : OK (%d assertions lues)" % len(relations))
        else:
            print("  TEMOIN de non-vacuite : AVEUGLE (0 assertion lue)")
        for libelle, liste in (("assertion", auto_rel), ("annotation", auto_ann)):
            if liste:
                par_propriete = collections.Counter(p for (p, _s) in liste)
                print("  -- auto-liens %s par propriete --" % libelle)
                for propriete, n in par_propriete.most_common():
                    print("       %-28s %d" % (propriete, n))
                echantillon = sorted({s for (_p, s) in liste})
                print("  -- IRI concernees (%d) --" % len(echantillon))
                for iri in echantillon:
                    print("       %s" % iri)
        auto_total += len(auto_rel) + len(auto_ann)
        print()
    print("TOTAL auto-liens : %d" % auto_total)
    return 1 if auto_total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
