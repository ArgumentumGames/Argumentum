#!/usr/bin/env python3
"""#2616 — les adresses `rdfs:seeAlso` des deux ontologies suivies sont-elles celles des CSV, de chaque nœud ?

    python tools/2616-owl-seealso-vs-csv.py                       # docs/ontology contre Cards/
    python tools/2616-owl-seealso-vs-csv.py --onto <dossier>      # une sortie de --generate-owl
    python tools/2616-owl-seealso-vs-csv.py --before <dossier>    # + ce qui change hors adresses
    python tools/2616-owl-seealso-vs-csv.py --registry <fichier>  # la table d'épinglage du générateur

Le générateur écrit un `rdfs:seeAlso` par cellule `link_fr` ou `link_en` non vide. L'attendu est lu
dans les CSV, jamais dans la sortie contrôlée : une cellule corrigée sans régénération se voit ici.
`--before` compare aussi les déclarations et les autres annotations avec une génération précédente :
une correction d'adresses ne doit rien déplacer d'autre.

DE CHAQUE NŒUD (P24-140). Deux adresses échangées entre deux nœuds laissent le décompte global
inchangé : l'égalité globale ne voit rien. Le nœud d'une ligne est donc lu dans la table d'épinglage
du générateur (`OwlIriRegistry.cs` : pk -> fragment — un libellé n'y entre pas) et, pour chaque
fragment, le multiset servi sur son IRI doit être l'union des cellules des lignes épinglées à ce
fragment : un fragment porté par plusieurs pk annote la même ressource. Une adresse servie sur une IRI
qui n'est pas celle d'un fragment épinglé est un écart, nommé ; une adresse portée par une ligne sans
épinglage est un refus : l'outil ne peut pas dire de quel nœud elle relève.

EN-TÊTE. Une colonne répétée est refusée en la nommant : `csv.DictReader` ne garderait que la
dernière et la première sortirait de la mesure. Un blanc en bord d'une cellule est refusé aussi, en
nommant la cellule (`repr`) : un tableur ne montre pas ce blanc, et une `KeyError` ne le dit pas.

Codes : 0 conforme · 1 écart · 2 instrument (fichier, colonne ou table d'épinglage illisible).
"""
import argparse
import csv
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

SEE_ALSO = "http://www.w3.org/2000/01/rdf-schema#seeAlso"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
LANGS = ("fr", "en")
PAIRS = (("argumentum.owl", "Argumentum Fallacies - Taxonomy.csv", "Fallacies"),
         ("argumentum_virtues.owl", "Argumentum Virtues - Taxonomy.csv", "Virtues"))
REGISTRY_REL = os.path.join("Generation", "Converters", "Argumentum.AssetConverter",
                             "Ontology", "OwlIriRegistry.cs")
ENTREE = re.compile(r'\["(\d+)"\] = "([^"]*)"')


class Instrument(Exception):
    """L'outil ne peut pas mesurer : le message dit ce qu'il n'a pas pu lire."""


def lire_owl(chemin):
    """Les adresses servies (par nœud et en tout), les autres annotations, les déclarations, l'IRI
    de l'ontologie."""
    par_noeud, autres, declare = defaultdict(Counter), Counter(), set()
    nom = os.path.basename(chemin)
    try:
        racine = ET.parse(chemin).getroot()
    except ET.ParseError as erreur:
        raise Instrument("%s : XML illisible (%s)" % (nom, erreur)) from erreur
    for noeud in racine:
        genre = noeud.tag.rsplit("}", 1)[-1]
        parts = [(k.tag.rsplit("}", 1)[-1], k.get("IRI") or k.text, k.get(XML_LANG)) for k in noeud]
        if genre == "Declaration":
            declare.update(parts)
        elif genre == "AnnotationAssertion":
            if len(parts) < 3:
                raise Instrument("%s : assertion sans sujet ni valeur" % nom)
            litteraux = [(langue, texte or "") for nom_, texte, langue in parts if nom_ == "Literal"]
            if parts[0][1] == SEE_ALSO and litteraux:
                par_noeud[parts[1][1]][litteraux[0]] += 1
            else:  # y compris les liens d'une ontologie vers l'autre, qui sont des IRI
                autres[tuple(parts)] += 1
    return par_noeud, autres, declare, racine.get("ontologyIRI")


def lire_csv(chemin):
    """L'en-tête (nommé) et les lignes d'un CSV ; refuse un en-tête qui répète une colonne ou qui
    porte un blanc en bord, et une ligne dont le nombre de champs ne colle pas."""
    nom = os.path.basename(chemin)
    try:
        with io.open(chemin, encoding="utf-8-sig", newline="") as handle:
            lecteur = csv.reader(handle)
            entete = next(lecteur, None)
            if entete is None:
                raise Instrument("%s : fichier sans en-tête" % nom)
            for colonne, fois in sorted(Counter(entete).items()):
                if fois > 1:
                    positions = ", ".join(str(i + 1) for i, c in enumerate(entete) if c == colonne)
                    raise Instrument("%s : l'en-tête répète la colonne %r (positions %s) : la première "
                                     "serait hors mesure" % (nom, colonne, positions))
            for position, colonne in enumerate(entete, 1):
                if colonne != colonne.strip():
                    raise Instrument("%s : en-tête, colonne %d : %r porte un blanc en bord"
                                     % (nom, position, colonne))
            lignes = []
            for numero, valeurs in enumerate(lecteur, 2):
                if len(valeurs) != len(entete):
                    raise Instrument("%s : ligne %d : %d champ(s) pour %d colonne(s)"
                                     % (nom, numero, len(valeurs), len(entete)))
                lignes.append(dict(zip(entete, valeurs)))
    except UnicodeDecodeError as erreur:
        raise Instrument("%s : n'est pas de l'UTF-8 (%s)" % (nom, erreur)) from erreur
    except csv.Error as erreur:
        raise Instrument("%s : CSV illisible (%s)" % (nom, erreur)) from erreur
    return entete, lignes


def colonne_pk(entete, nom_csv):
    """Le nom de la colonne de pk, quelle que soit sa casse ; refus nommé si elle manque ou se
    répète."""
    trouvees = [c for c in entete if c.lower() == "pk"]
    if not trouvees:
        raise Instrument("%s : aucune colonne 'pk' dans l'en-tête" % nom_csv)
    if len(trouvees) > 1:
        raise Instrument("%s : l'en-tête porte %d colonnes 'pk' (%s) : laquelle est la clef ?"
                         % (nom_csv, len(trouvees), ", ".join(repr(c) for c in trouvees)))
    return trouvees[0]


def exiger(entete, nom_csv, colonne):
    """Une colonne dont l'outil a besoin ; refus nommé si elle manque."""
    if colonne not in entete:
        raise Instrument("%s : la colonne %r est absente de l'en-tête" % (nom_csv, colonne))


def lire_epinglages(chemin, corpus):
    """{pk : fragment} d'un corpus, lu dans la table d'épinglage du générateur."""
    try:
        with io.open(chemin, encoding="utf-8-sig") as handle:
            texte = handle.read()
    except OSError as erreur:
        raise Instrument("table d'épinglage illisible : %s" % erreur) from erreur
    except UnicodeDecodeError as erreur:
        raise Instrument("table d'épinglage : n'est pas de l'UTF-8 (%s)" % erreur) from erreur
    marqueur = "IReadOnlyDictionary<string, string> %s = new Dictionary<string, string>" % corpus
    if texte.count(marqueur) != 1:
        raise Instrument("table d'épinglage : %d dictionnaire(s) %s, 1 attendu"
                         % (texte.count(marqueur), corpus))
    corps = texte.split(marqueur, 1)[1].split("};", 1)[0]
    return dict(ENTREE.findall(corps))


def cellules(ligne):
    """Les adresses portées par une ligne : (langue, texte), le texte brut."""
    return Counter((langue, ligne["link_" + langue]) for langue in LANGS if ligne["link_" + langue].strip())


def tri_pk(pk):
    """Un tri lisible des pk, qu'ils soient des nombres ou non."""
    return (0, int(pk), "") if pk.isdigit() else (1, 0, pk)


def comparer_noeuds(epinglages, lignes, cle_pk, nom_csv, par_noeud, iri):
    """L'égalité de chaque nœud : le multiset servi sur son IRI contre l'union des cellules des
    lignes épinglées à ce fragment. Rend (lignes à afficher, refus)."""
    if iri is None:
        raise Instrument("%s : aucune ontologyIRI sur la racine : l'IRI d'un nœud ne peut pas être "
                         "formée" % nom_csv)
    groupes = defaultdict(list)
    for pk, fragment in epinglages.items():
        groupes[fragment].append(pk)
    par_pk, repetes = {}, Counter()
    for ligne in lignes:
        pk = ligne[cle_pk]
        repetes[pk] += 1
        par_pk[pk] = ligne
    doublons = sorted((pk for pk, fois in repetes.items() if fois > 1), key=tri_pk)
    if doublons:
        raise Instrument("%s : %d ligne(s) pour le pk %s : le nœud d'une ligne serait ambigu"
                         % (nom_csv, repetes[doublons[0]], ", ".join(doublons)))
    sans_ligne = sorted((pk for pk in epinglages if pk not in par_pk), key=tri_pk)
    sans_epinglage = sorted((pk for pk in par_pk if pk not in epinglages), key=tri_pk)
    charges = [pk for pk in sans_epinglage if cellules(par_pk[pk])]
    if charges:
        raise Instrument("%s : %d ligne(s) portent une adresse sans épinglage (pk %s) : la table "
                         "d'épinglage ne les connaît pas, l'outil ne peut pas dire de quel nœud "
                         "elles relèvent" % (nom_csv, len(charges), ", ".join(charges)))
    ecarts, manquante, en_trop = [], Counter(), Counter()
    for fragment in sorted(groupes):
        pks = sorted(groupes[fragment], key=tri_pk)
        attendu = Counter()
        for pk in pks:
            ligne = par_pk.get(pk)
            if ligne is not None:
                attendu.update(cellules(ligne))
        servi = par_noeud.get(iri + fragment, Counter())
        if servi != attendu:
            ecarts.append((fragment, pks, attendu - servi, servi - attendu))
            manquante.update(attendu - servi)
            en_trop.update(servi - attendu)
    connus = {iri + fragment for fragment in groupes}
    hors_table = sorted(sujet for sujet in par_noeud if sujet not in connus)
    for sujet in hors_table:
        en_trop.update(par_noeud[sujet])
    tailles = sorted({len(pks) for pks in groupes.values() if len(pks) > 1})
    pluriels = sum(1 for pks in groupes.values() if len(pks) > 1)
    portes = ("%d portés par %s pk" % (pluriels, " ou ".join(str(t) for t in tailles))
              if tailles else "aucun fragment partagé par plusieurs pk")
    affiche = ["  par nœud : %d fragments (%s), %d lignes, %d écart(s), %d adresse(s) "
               "sur une IRI hors table"
               % (len(groupes), portes, len(lignes), len(ecarts), len(hors_table)),
               "  sans épinglage : %d ligne(s) ; épinglage sans ligne : %d"
               % (len(sans_epinglage), len(sans_ligne))]
    for fragment, pks, manque, trop in ecarts:
        details = []
        for langue, texte in sorted(manque.elements()):
            details.append("MANQUE %s %r" % (langue, texte))
        for langue, texte in sorted(trop.elements()):
            details.append("EN TROP %s %r" % (langue, texte))
        affiche.append("  ECART  %s (pk %s) : %s" % (fragment, ", ".join(pks), " ; ".join(details)))
    for sujet in hors_table:
        for langue, texte in sorted(par_noeud[sujet].elements()):
            affiche.append("  HORS TABLE  %s : EN TROP %s %r" % (sujet, langue, texte))
    for (langue, texte) in sorted(set(manquante) & set(en_trop)):
        departs = sorted(f for f, _p, m, _t in ecarts if (langue, texte) in m)
        arrivees = sorted(f for f, _p, _m, t in ecarts if (langue, texte) in t)
        affiche.append("  DEPLACE  %s %r : de %s vers %s"
                       % (langue, texte, ", ".join(departs), ", ".join(arrivees)))
    return affiche, len(ecarts) + len(hors_table)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    racine = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    parser.add_argument("--onto", default=os.path.join(racine, "docs", "ontology"))
    parser.add_argument("--csv", default=os.path.join(racine, "Cards", "Fallacies"))
    parser.add_argument("--before", help="dossier d'une génération précédente")
    parser.add_argument("--registry", default=os.path.join(racine, REGISTRY_REL))
    args = parser.parse_args(argv)
    statut = 0
    for owl, source, corpus in PAIRS:
        nom_csv = source
        try:
            par_noeud, autres, declare, iri = lire_owl(os.path.join(args.onto, owl))
            entete, lignes = lire_csv(os.path.join(args.csv, source))
            cle_pk = colonne_pk(entete, nom_csv)
            for colonne in ("link_fr", "link_en"):
                exiger(entete, nom_csv, colonne)
            epinglages = lire_epinglages(args.registry, corpus)
            avant = lire_owl(os.path.join(args.before, owl)) if args.before else None
        except Instrument as refus:
            print("INSTRUMENT %s : %s" % (owl, refus))
            return 2
        except OSError as erreur:
            print("INSTRUMENT %s : %s %s" % (owl, type(erreur).__name__, erreur))
            return 2
        except KeyError as erreur:
            print("INSTRUMENT %s : KeyError %r" % (owl, erreur.args[0]))
            return 2
        attendu = Counter()
        for ligne in lignes:
            attendu.update(cellules(ligne))
        servi = sum(par_noeud.values(), Counter())
        manquante, en_trop = attendu - servi, servi - attendu
        blancs = [texte for _, texte in servi.elements() if any(c.isspace() for c in texte)]
        print("%s : %d adresses, %d cellules CSV, %d manquante(s), %d en trop, %d avec un blanc"
              % (owl, sum(servi.values()), sum(attendu.values()), sum(manquante.values()),
                 sum(en_trop.values()), len(blancs)))
        for libelle, sac in (("MANQUE ", manquante), ("EN TROP", en_trop)):
            for langue, texte in sorted(sac.elements()):
                print("  %s %s %r" % (libelle, langue, texte))
        if manquante or en_trop or blancs:
            statut = 1
        try:
            affiche, problemes = comparer_noeuds(epinglages, lignes, cle_pk, nom_csv, par_noeud, iri)
        except Instrument as refus:
            print("INSTRUMENT %s : %s" % (owl, refus))
            return 2
        for ligne in affiche:
            print(ligne)
        if problemes:
            statut = 1
        if avant:
            identique = declare == avant[2] and autres == avant[1]
            print("  hors adresses : %d déclarations et %d annotations, %s"
                  % (len(declare), sum(autres.values()),
                     "identiques" if identique else "DIFFÉRENTES"))
            if not identique:
                statut = 1
    return statut


if __name__ == "__main__":
    sys.exit(main())
