#!/usr/bin/env python3
"""133 / W2-03 — IRI et relations d'objet entre deux documents OWL (lecture seule).

Avant de poser un document OWL a la racine du site, la question qui compte est celle du
gel (ai-01, 17/11 et 21/11) : aucune IRI deja servie ne doit disparaitre. Cet outil la
mesure entre deux fichiers, sans reseau ni artefact : le document servi et sa cible.

Format lu : le RDF/XML structurel de l'API OWL, ou les entites portent un attribut
`IRI="..."` et jamais `rdf:about`.

  · declarees   : toute IRI d'un bloc <Declaration> ;
  · referencees : toute IRI d'entite (sujet, predicat, objet d'une assertion) ;
  · sujets      : le sujet de chaque <AnnotationAssertion> — son premier <IRI> enfant ;
                  une valeur de mappage (un <IRI> qui suit) n'est pas un sujet ;
  · annotations : chaque <AnnotationAssertion> (propriete, sujet, valeur), occurrence
                  par occurrence ; la valeur est une IRI ou un litteral (texte, langue).
                  Les mappages SKOS (closeMatch, broadMatch, ...) sont ici ;
  · triplets    : chaque <ObjectPropertyAssertion> (propriete, sujet, objet), occurrence
                  par occurrence : un document peut repeter le meme axiome.

Usage :
    python tools/133-owl-iri-delta.py <servi.owl> <cible.owl>
    python tools/133-owl-iri-delta.py --self-test

Un fichier peut etre un blob git : `gitshow:<ref>:<chemin>` (depuis la racine du depot).

Codes : 0 aucune IRI perdue · 3 au moins une IRI declaree ou referenceee absente de la
cible · 2 instrument (fichier illisible, XML invalide) · 1 auto-test en echec.

Le code ne porte que sur le gel des IRI (declarees, referencees). Ce qui bouge hors gel
— annotations, triplets d'objet — est chiffre dans le rapport, et la ligne VERDICT le
nomme : un code 0 ne veut pas dire « rien ne bouge ».
"""
import argparse
import collections
import subprocess
import sys
import xml.etree.ElementTree as ET

ENTITES = ("Class", "NamedIndividual", "ObjectProperty", "DataProperty", "AnnotationProperty", "Datatype")
VERSION = "http://www.w3.org/2002/07/owl#versionInfo"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def local(tag):
    return tag.split("}")[-1]


def espace(iri):
    return iri.rsplit("#", 1)[0] + "#" if "#" in iri else iri.rsplit("/", 1)[0] + "/"


def fragment(iri):
    return iri.rsplit("#", 1)[-1].rsplit("/", 1)[-1]


def cle_annotation(prop, sujet, valeur):
    """La cle d'une assertion d'annotation : (propriete, sujet, valeur). La valeur est
    ("iri", iri) ou ("lit", texte, langue) ; jamais None, pour que la cle se trie."""
    return (prop or "", sujet or "", valeur or ("?", ""))


def analyser(racine):
    """Le document lu : quatre ensembles, deux multiensembles (annotations, triplets)."""
    declarees, referencees, sujets = set(), set(), set()
    annotations, triplets = collections.Counter(), collections.Counter()
    version = None
    for e in racine:
        nom = local(e.tag)
        enfants = list(e)
        if nom == "Declaration":
            for c in enfants:
                if c.get("IRI"):
                    declarees.add(c.get("IRI"))
        elif nom == "Annotation":
            # annotations de l'ontologie elle-meme (versionInfo, titre, createur) : le
            # sujet est l'ontologie, pas une entite ; seule la version est lue ici
            prop = next((c.get("IRI") for c in enfants if local(c.tag) == "AnnotationProperty"), None)
            if prop == VERSION:
                version = next((c.text for c in enfants if local(c.tag) == "Literal"), None)
        elif nom == "AnnotationAssertion":
            prop = next((c.get("IRI") for c in enfants if local(c.tag) == "AnnotationProperty"), None)
            sujet, valeur = None, None
            for c in enfants:
                cl = local(c.tag)
                if cl == "IRI":
                    if c.text:
                        iri = c.text.strip()
                        referencees.add(iri)
                        # le premier <IRI> enfant porte le sujet ; les suivants sont des
                        # valeurs (cible d'un mappage) et ne sont pas des sujets
                        if sujet is None:
                            sujet = iri
                        elif valeur is None:
                            valeur = ("iri", iri)
                elif cl == "Literal":
                    if valeur is None:
                        valeur = ("lit", c.text or "", c.get(XML_LANG) or "")
                    if prop == VERSION:
                        version = c.text
                elif c.get("IRI"):
                    referencees.add(c.get("IRI"))
            if sujet is not None:
                sujets.add(sujet)
                annotations[cle_annotation(prop, sujet, valeur)] += 1
        elif nom == "ObjectPropertyAssertion":
            prop = next((c.get("IRI") for c in enfants if local(c.tag) == "ObjectProperty"), None)
            inds = [c.get("IRI") for c in enfants if local(c.tag) == "NamedIndividual" and c.get("IRI")]
            if prop and len(inds) == 2:
                referencees.update((prop, inds[0], inds[1]))
                triplets[(prop, inds[0], inds[1])] += 1
        else:
            for c in e.iter():
                if c.get("IRI") and local(c.tag) in ENTITES:
                    referencees.add(c.get("IRI"))
    return {"version": version, "declarees": declarees, "referencees": referencees,
            "sujets": sujets, "annotations": annotations, "triplets": triplets}


def charger(path, depot):
    if path.startswith("gitshow:"):
        ref, _, chemin = path[len("gitshow:"):].partition(":")
        p = subprocess.run(["git", "-C", depot, "show", f"{ref}:{chemin}"], capture_output=True)
        if p.returncode != 0:
            raise OSError(f"git show {ref}:{chemin} -> code {p.returncode}")
        return analyser(ET.fromstring(p.stdout))
    return analyser(ET.parse(path).getroot())


def ecarts(a, b):
    """Ce qui manque a b, par lecture. Chaque valeur est une liste triee.

    Une IRI referencee peut disparaitre de deux facons : ne plus etre declaree du tout
    (l'entite n'existe plus : c'est une perte d'identite), ou n'etre plus referencee
    tout en restant declaree (l'entite existe, plus rien ne l'utilise : ce n'est pas
    une perte d'identite, c'est un changement d'usage).

    Une annotation s'absente quand la meme assertion (propriete, sujet, valeur) n'est
    plus dans b : un mappage qui change de propriete en fait partie. Un couple
    (propriete, sujet) est « sans reste » quand plus aucune de ses annotations n'est
    dans b. Ces pertes-la sont hors gel : elles ne changent pas le code."""
    ta, tb = a["triplets"], b["triplets"]
    aa, ab = a["annotations"], b["annotations"]
    perdues_ref = sorted(a["referencees"] - b["referencees"])
    couples_b = {(prop, sujet) for (prop, sujet, _) in ab}
    return {
        "declarees": sorted(a["declarees"] - b["declarees"]),
        "referencees_absentes": [i for i in perdues_ref if i not in b["declarees"]],
        "referencees_declarees": [i for i in perdues_ref if i in b["declarees"]],
        "sujets": sorted(a["sujets"] - b["sujets"]),
        "annotations": sorted(k for k in aa if ab[k] == 0),
        "couples": sorted({(prop, sujet) for (prop, sujet, _) in aa if (prop, sujet) not in couples_b}),
        "triplets": sorted(t for t in ta if tb[t] == 0),
    }


def texte_annotation(k):
    """Une assertion d'annotation en une ligne : sujet --propriete--> valeur."""
    prop, sujet, valeur = k
    if valeur[0] == "iri":
        return "%s --%s--> %s" % (fragment(sujet), fragment(prop), fragment(valeur[1]))
    texte = valeur[1]
    return "%s --%s--> %s" % (fragment(sujet), fragment(prop),
                              texte if len(texte) <= 80 else texte[:80] + "...")


def compare(a, b, sortie):
    p = sortie
    p("VERSION  a %s | b %s" % (a["version"], b["version"]))
    p("DECLAREES  a %d | b %d | perdues %d | nouvelles %d"
      % (len(a["declarees"]), len(b["declarees"]),
         len(a["declarees"] - b["declarees"]), len(b["declarees"] - a["declarees"])))
    perdus = ecarts(a, b)
    for i in perdus["declarees"]:
        p("  PERDUE (declaree) %s" % i)
    for i in sorted(b["declarees"] - a["declarees"]):
        p("  NOUVELLE (declaree) %s" % i)
    p("REFERENCEES  a %d | b %d | perdues %d | nouvelles %d"
      % (len(a["referencees"]), len(b["referencees"]),
         len(a["referencees"] - b["referencees"]), len(b["referencees"] - a["referencees"])))
    for i in perdus["referencees_absentes"]:
        p("  PERDUE (referencee, absente de b) %s" % i)
    for i in perdus["referencees_declarees"]:
        p("  plus referencee (declaree en b) %s" % i)
    for i in sorted(b["referencees"] - a["referencees"]):
        p("  NOUVELLE (referencee) %s" % i)
    ca = collections.Counter(espace(i) for i in a["referencees"])
    cb = collections.Counter(espace(i) for i in b["referencees"])
    for es in sorted(set(ca) | set(cb)):
        p("  espace %-62s a %5d | b %5d | delta %+d" % (es, ca[es], cb[es], cb[es] - ca[es]))
    p("SUJETS D'ANNOTATION  a %d | b %d | perdus %d | nouveaux %d"
      % (len(a["sujets"]), len(b["sujets"]), len(perdus["sujets"]), len(b["sujets"] - a["sujets"])))
    aa, ab = a["annotations"], b["annotations"]
    ann_nouvelles = sorted(k for k in ab if aa[k] == 0)
    p("ANNOTATIONS  a %d | b %d | absentes %d | nouvelles %d"
      % (sum(aa.values()), sum(ab.values()), len(perdus["annotations"]), len(ann_nouvelles)))
    qa, qb = collections.Counter(), collections.Counter()
    for (prop, _, _), n in aa.items():
        qa[fragment(prop)] += n
    for (prop, _, _), n in ab.items():
        qb[fragment(prop)] += n
    for prop in sorted(set(qa) | set(qb)):
        if qa[prop] != qb[prop]:
            p("  %-22s a %5d | b %5d | delta %+d" % (prop, qa[prop], qb[prop], qb[prop] - qa[prop]))
    if perdus["annotations"] or ann_nouvelles:
        p("  assertions absentes de b : %d (%d occurrences) | nouvelles dans b : %d (%d occurrences)"
          % (len(perdus["annotations"]), sum(aa[k] for k in perdus["annotations"]),
             len(ann_nouvelles), sum(ab[k] for k in ann_nouvelles)))
    for k in perdus["annotations"]:
        p("    ABSENTE %s" % texte_annotation(k))
    for k in ann_nouvelles:
        p("    NOUVELLE %s" % texte_annotation(k))
    p("COUPLES (sujet, propriete) qui perdent leur derniere annotation : %d"
      % len(perdus["couples"]))
    for prop, n in sorted(collections.Counter(fragment(pr) for (pr, _) in perdus["couples"]).items()):
        p("  %-22s %4d" % (prop, n))
    ta, tb = a["triplets"], b["triplets"]
    nouveaux = sorted(t for t in tb if ta[t] == 0)
    p("RELATIONS D'OBJET  a %d | b %d | delta %+d"
      % (sum(ta.values()), sum(tb.values()), sum(tb.values()) - sum(ta.values())))
    pa, pb = collections.Counter(), collections.Counter()
    for (prop, _, _), n in ta.items():
        pa[fragment(prop)] += n
    for (prop, _, _), n in tb.items():
        pb[fragment(prop)] += n
    for prop in sorted(set(pa) | set(pb)):
        if pa[prop] != pb[prop]:
            p("  %-22s a %5d | b %5d | delta %+d" % (prop, pa[prop], pb[prop], pb[prop] - pa[prop]))
    p("  triplets absents de b : %d | nouveaux dans b : %d" % (len(perdus["triplets"]), len(nouveaux)))
    for (prop, s, o) in perdus["triplets"]:
        p("    ABSENT %s --%s--> %s" % (fragment(s), fragment(prop), fragment(o)))
    for (prop, s, o) in nouveaux:
        p("    NOUVEAU %s --%s--> %s" % (fragment(s), fragment(prop), fragment(o)))
    return 3 if perdus["declarees"] or perdus["referencees_absentes"] else 0


def verdict(perdus, code):
    """La ligne de verdict : le gel des IRI d'abord, puis ce qui bouge hors gel, nomme,
    pour qu'un code 0 ne se lise pas « rien ne bouge »."""
    gel = "AUCUNE IRI PERDUE" if code == 0 else "IRI PERDUE(S) : ne pas poser"
    hors = []
    if perdus["triplets"]:
        hors.append("%d triplet(s) d'objet absent(s)" % len(perdus["triplets"]))
    if perdus["annotations"]:
        hors.append("%d annotation(s) absente(s)" % len(perdus["annotations"]))
    if not hors:
        return "VERDICT: %s" % gel
    return "VERDICT: %s — hors gel des IRI : %s (detail ci-dessus)" % (gel, ", ".join(hors))


# ---------------------------------------------------------------- auto-test

NS = "https://example.test/o.owl#"
MODELE = """<?xml version="1.0" encoding="utf-8"?>
<Ontology ontologyIRI="{ns}">
  <Annotation><AnnotationProperty IRI="{VERSION}" /><Literal>{version}</Literal></Annotation>
  <Declaration><Class IRI="{ns}A" /></Declaration>
  <Declaration><NamedIndividual IRI="{ns}{y}" /></Declaration>
  <Declaration><ObjectProperty IRI="{ns}p" /></Declaration>
  <Declaration><ObjectProperty IRI="{ns}q" /></Declaration>
  <AnnotationAssertion><AnnotationProperty IRI="http://www.w3.org/2000/01/rdf-schema#label" />
    <IRI>{ns}A</IRI><Literal>A</Literal></AnnotationAssertion>
  {annotation}
  <ObjectPropertyAssertion><ObjectProperty IRI="{ns}{p}" />
    <NamedIndividual IRI="{ns}A" /><NamedIndividual IRI="{ns}{y}" /></ObjectPropertyAssertion>
  {assertion}
</Ontology>
""".replace("{VERSION}", VERSION)

SANS_LABEL = """<?xml version="1.0" encoding="utf-8"?>
<Ontology ontologyIRI="{ns}">
  <Declaration><Class IRI="{ns}A" /></Declaration>
  <Declaration><NamedIndividual IRI="{ns}{y}" /></Declaration>
  <Declaration><ObjectProperty IRI="{ns}p" /></Declaration>
  <Declaration><ObjectProperty IRI="{ns}q" /></Declaration>
  <ObjectPropertyAssertion><ObjectProperty IRI="{ns}{p}" />
    <NamedIndividual IRI="{ns}A" /><NamedIndividual IRI="{ns}{y}" /></ObjectPropertyAssertion>
</Ontology>
"""


def document(y="x", p="p", version="1.0.0", annotation="", assertion=""):
    return analyser(ET.fromstring(MODELE.format(ns=NS, y=y, p=p, version=version,
                                                 annotation=annotation, assertion=assertion)))


def document_sans_label(y="x", p="p"):
    return analyser(ET.fromstring(SANS_LABEL.format(ns=NS, y=y, p=p)))


def auto_test():
    """Les lectures sur des documents ecrits ici : chacune doit voir ce qu'elle nomme,
    et une lecture qui ne verrait rien rend un echec."""
    silence = lambda *_, **__: None  # noqa: E731
    a = document()
    skos = "http://www.w3.org/2004/02/skos/core#"
    mappage = ('<AnnotationAssertion><AnnotationProperty IRI="%srelatedMatch" />'
               '<IRI>%sA</IRI><IRI>%sB</IRI></AnnotationAssertion>' % (skos, NS, NS))
    mappage_b = ('<AnnotationAssertion><AnnotationProperty IRI="%sbroadMatch" />'
                 '<IRI>%sA</IRI><IRI>%sB</IRI></AnnotationAssertion>' % (skos, NS, NS))
    mappage_a = ('<AnnotationAssertion><AnnotationProperty IRI="%srelatedMatch" />'
                 '<IRI>%sA</IRI><IRI>%sA</IRI></AnnotationAssertion>' % (skos, NS, NS))
    cas = [
        ("deux documents egaux : rien de perdu, code 0",
         lambda: compare(a, document(), silence), 0),
        ("une IRI declaree renommee est une perte (y devient y2)",
         lambda: len(ecarts(a, document(y="y2"))["declarees"]), 1),
        ("l'IRI renommee n'est plus declaree ni referencee : perte d'identite",
         lambda: len(ecarts(a, document(y="y2"))["referencees_absentes"]), 1),
        ("une IRI renommee rend le code 3 : le document ne se pose pas",
         lambda: compare(a, document(y="y2"), silence), 3),
        ("une relation qui change de propriete est un triplet absent, pas une perte d'identite",
         lambda: (len(ecarts(a, document(p="q"))["triplets"]),
                  len(ecarts(a, document(p="q"))["referencees_absentes"]),
                  len(ecarts(a, document(p="q"))["referencees_declarees"])), (1, 0, 1)),
        ("une relation qui change de propriete laisse le code 0",
         lambda: compare(a, document(p="q"), silence), 0),
        ("une IRI referencee nouvelle (un terme SKOS) n'est pas une perte : code 0",
         lambda: compare(a, document(annotation='<AnnotationAssertion>'
                                     '<AnnotationProperty IRI="http://www.w3.org/2004/02/skos/core#relatedMatch" />'
                                     '<IRI>%sA</IRI><IRI>%sA</IRI></AnnotationAssertion>' % (NS, NS)),
                         silence), 0),
        ("un sujet qui perd toutes ses annotations est vu",
         lambda: len(ecarts(a, document_sans_label())["sujets"]), 1),
        ("une annotation ajoutee au document suivant laisse les sujets intacts",
         lambda: len(ecarts(document_sans_label(), a)["sujets"]), 0),
        ("un axiome repete deux fois puis une fois n'est pas un triplet absent",
         lambda: len(ecarts(document(assertion='<ObjectPropertyAssertion><ObjectProperty IRI="%sp" />'
                                         '<NamedIndividual IRI="%sA" /><NamedIndividual IRI="%sx" />'
                                         '</ObjectPropertyAssertion>' % (NS, NS, NS)),
                            a)["triplets"]), 0),
        ("un axiome repete compte deux occurrences, pas un",
         lambda: sum(document(assertion='<ObjectPropertyAssertion><ObjectProperty IRI="%sp" />'
                                     '<NamedIndividual IRI="%sA" /><NamedIndividual IRI="%sx" />'
                                     '</ObjectPropertyAssertion>' % (NS, NS, NS))["triplets"].values()), 2),
        ("les occurrences d'un axiome repete se comparent occurrence par occurrence",
         lambda: compare(a, document(assertion='<ObjectPropertyAssertion><ObjectProperty IRI="%sp" />'
                                                 '<NamedIndividual IRI="%sA" /><NamedIndividual IRI="%sx" />'
                                                 '</ObjectPropertyAssertion>' % (NS, NS, NS)),
                         silence), 0),
        ("le sujet d'une annotation est son premier <IRI> enfant, pas la valeur",
         lambda: (len(document(annotation=mappage)["sujets"]),
                  ("%sB" % NS) in document(annotation=mappage)["sujets"]), (1, False)),
        ("une assertion d'annotation se compte par occurrence : label + mappage = 2",
         lambda: sum(document(annotation=mappage)["annotations"].values()), 2),
        ("une annotation absente de la cible est vue (le mappage retire)",
         lambda: len(ecarts(document(annotation=mappage), document())["annotations"]), 1),
        ("un mappage qui change de propriete est une annotation absente, pas un sujet perdu",
         lambda: (len(ecarts(document(annotation=mappage), document(annotation=mappage_b))["annotations"]),
                  len(ecarts(document(annotation=mappage), document(annotation=mappage_b))["sujets"])),
         (1, 0)),
        ("un couple (sujet, propriete) qui perd sa derniere annotation est vu, le sujet reste",
         lambda: (len(ecarts(document(annotation=mappage), document())["couples"]),
                  len(ecarts(document(annotation=mappage), document())["sujets"])), (1, 0)),
        ("un document identique : le verdict reste la ligne courte",
         lambda: verdict(ecarts(a, document()), 0), "VERDICT: AUCUNE IRI PERDUE"),
        ("le verdict d'une IRI perdue dit de ne pas poser",
         lambda: verdict(ecarts(a, document(y="y2")), 3).startswith("VERDICT: IRI PERDUE(S) : ne pas poser"),
         True),
        ("le verdict d'un code 0 nomme le triplet d'objet qui bouge hors gel",
         lambda: verdict(ecarts(a, document(p="q")), 0),
         "VERDICT: AUCUNE IRI PERDUE — hors gel des IRI : 1 triplet(s) d'objet absent(s) (detail ci-dessus)"),
        ("le verdict d'un code 0 nomme l'annotation absente hors gel",
         lambda: verdict(ecarts(document(y="B", annotation=mappage), document(y="B", annotation=mappage_a)),
                         compare(document(y="B", annotation=mappage), document(y="B", annotation=mappage_a),
                                 silence)),
         "VERDICT: AUCUNE IRI PERDUE — hors gel des IRI : 1 annotation(s) absente(s) (detail ci-dessus)"),
        ("deux annotations perdues d'un meme couple (sujet, propriete) ne font qu'un couple",
         lambda: (len(ecarts(document(y="B", annotation=mappage + mappage_a), document(y="B"))["couples"]),
                  len(ecarts(document(y="B", annotation=mappage + mappage_a), document(y="B"))["annotations"])),
         (1, 2)),
    ]
    echecs = 0
    for titre, lecture, attendu in cas:
        try:
            vu = lecture()
        except Exception as exc:  # noqa: BLE001 — un auto-test qui leve est un echec
            vu = "exception: %s" % exc
        ok = vu == attendu
        echecs += not ok
        print("%s %-74s attendu %s | vu %s" % ("OK  " if ok else "ECHEC", titre, attendu, vu))
    print("AUTO-TEST : %d cas, %d echec(s)" % (len(cas), echecs))
    return 1 if echecs else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("a", nargs="?", help="document servi (fichier ou gitshow:<ref>:<chemin>)")
    ap.add_argument("b", nargs="?", help="document cible")
    ap.add_argument("--depot", default=".", help="racine du depot pour gitshow:")
    ap.add_argument("--self-test", action="store_true", help="lire des documents ecrits ici, sans fichier")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(auto_test())
    if not (args.a and args.b):
        ap.error("deux documents, ou --self-test")
    try:
        doc_a, doc_b = charger(args.a, args.depot), charger(args.b, args.depot)
    except (OSError, ET.ParseError) as exc:
        print("INSTRUMENT: %s" % exc, file=sys.stderr)
        sys.exit(2)
    code = compare(doc_a, doc_b, print)
    print(verdict(ecarts(doc_a, doc_b), code))
    sys.exit(code)


if __name__ == "__main__":
    main()
